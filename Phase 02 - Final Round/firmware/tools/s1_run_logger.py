#!/usr/bin/env python3
"""Record a robot Section 1 run from the brain's web page (web builds only, PC on the same Wi-Fi).

    python s1_run_logger.py [--start] [--full] [--live] [--ip 192.168.1.24] [--out docs/runs/<name>]

--live (10 Dec 2026): a live text view in the terminal every 2 s (maze map with walls, tiles, robot, route + the
newest log lines), from the small /api/maze (~400 bytes). Use it instead of the web page during a run: the page's
live camera pictures ran the S3 out of memory (watchdog restarts).

Reads /api/s every 3 s and keeps every log line (the page only shows the newest ones), and saves /api/map every
15 s, so an S3 restart does not lose the map. Stops when the run ends or the S3 restarts (its clock goes back),
or after 10 min. Writes <out>.log (all log lines in order), <out>.map (last map before the end) and
<out>.track.csv (t, x, y, heading, lowest free stack / heap from the status). --start also starts Section 1 (s1only=1)."""
import argparse
import json
from section2_clues import extract
import time
import urllib.request


def get(url, timeout=4):
    try:
        return urllib.request.urlopen(url, timeout=timeout).read().decode('utf-8', 'replace')
    except Exception:
        return None


HEAD = '^>v<'   # heading 0 +r (up), 1 +c (right), 2 -r (down), 3 -c (left)


def maze_text(m, d):
    """ASCII maze: top row first. '#' wall, '.' unknown edge, ' ' open. Cell: B / G tile, '.' floor, ' ' not decided,
    robot = ^ > v <, '*' = planned route, E = END."""
    C, R, cell, x0, y0 = m['cols'], m['rows'], m['cell'], m['x0'], m['y0']
    rc = int((d['x'] - x0) // cell) if d else -9
    rr = int((d['y'] - y0) // cell) if d else -9
    hd = int(round(((d['h'] if d else 0) % 360) / 90.0)) % 4
    hd = (1 - hd) % 4          # yaw 0 deg = +x (right, heading 1); 90 deg = +y (up, heading 0)
    path = set(tuple(p) for p in m.get('path', []))
    get = lambda c, r: m['cells'][r * C + c]
    ed = lambda s: '#' if s == '#' else (' ' if s == 'o' else '.')
    out = []
    for r in range(R - 1, -1, -1):
        top, mid = '+', ''
        for c in range(C):
            e = get(c, r)
            top += ed(e[1]) * 3 + '+'
            w = ed(e[4])
            ch = {'B': 'B', 'G': 'G', '.': '.'}.get(e[0], ' ')
            if (c, r) == (rc, rr):
                ch = HEAD[hd]
            elif (c, r) in path:
                ch = '*' if ch == ' ' else ch
            if (c, r) == (m['endc'], m['endr']) and ch in ' *':
                ch = 'E'
            mid += w + ' ' + ch + ' '
        mid += ed(get(C - 1, r)[2]) + '  r%d' % (r + 1)
        out += [top, mid]
    out.append('+' + ''.join(ed(get(c, 0)[3]) * 3 + '+' for c in range(C)))
    out.append(' ' + ''.join(' c%d ' % (c + 1) for c in range(C)))
    return chr(10).join(out)


def cam_cells_text(m):
    """Per cell: the camera's last mean colour as hue/saturation (what decides blue / green), '-' = not seen."""
    import colorsys
    C, R = m['cols'], m['rows']
    out = ['camera mean per cell: hue deg / saturation %  (blue tile ~215-280, green ~135-185, need sat >= 20)']
    for r in range(R - 1, -1, -1):
        row = 'r%d ' % (r + 1)
        for c in range(C):
            cm = m.get('cm', [])
            v = cm[r * C + c] if len(cm) > r * C + c else [0, 0, 0, 0]
            if not v[3]:
                row += '    -    '
                continue
            h, sa, va = colorsys.rgb_to_hsv(v[0] / 255.0, v[1] / 255.0, v[2] / 255.0)
            row += ' %3d/%2d%% ' % (h * 360, sa * 100)
        out.append(row)
    return chr(10).join(out)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--ip', default='192.168.1.24')
    a.add_argument('--out', default='s1_run')
    a.add_argument('--start', action='store_true')
    a.add_argument('--full', action='store_true', help='with --start: do not stop after Section 1, go on into the maze')
    a.add_argument('--tmax', type=float, default=600)
    a.add_argument('--live', action='store_true', help='live maze map + log in the terminal every 2 s')
    a.add_argument('--cam', action='store_true', help='with --live: also the 48 x 32 camera picture as text '
                   '(B / G = classified tile pixel, else brightness " .:-=+*#%%@") and the per-cell camera colours')
    o = a.parse_args()
    base = 'http://%s' % o.ip
    if o.start:
        print('start:', get(base + '/api/start?s1only=%d' % (0 if o.full else 1), 10))
    lines, track, last_t, last_map, t0, seen_run, seq = [], [], -1, 0, time.time(), False, 0
    end = 'time limit'
    while time.time() - t0 < o.tmax:
        r = get(base + '/api/s?since=%d' % seq)   # v4.6t light page: only new log lines
        if r:
            try:
                d = json.loads(r, strict=False)
            except ValueError:
                d = None
            if d:
                seq = d.get('seq', 0)           # after an S3 restart it starts again from 0
                for x in d.get('log', []):
                    if x not in lines[-80:]:
                        lines.append(x)
                track.append((d['t'], d['x'], d['y'], d['h'], d.get('stk', ''), d.get('heap', ''), d.get('blk', ''), d.get('wmax', '')))
                # an S3 restart (or the end) leaves the robot not running; a clock drop while still running is
                # just the run starting (its clock restarts at 0)
                if seen_run and not d['running']:
                    end = 'S3 restarted' if d['t'] < last_t - 1 else 'run ended'
                    break
                last_t = d['t']
                seen_run = seen_run or d['running']
                if o.live:
                    mz = get(base + '/api/maze', 4)
                    try:
                        mz = json.loads(mz) if mz else None
                    except ValueError:
                        mz = None
                    print(chr(27) + '[2J' + chr(27) + '[H', end='')
                    print('%s  t %.1f s  x %.2f y %.2f  heading %.0f  battery %.2f V  %s' % (
                        d.get('state', ''), d['t'], d['x'], d['y'], d['h'], d.get('vbat', 0) / 1000.0,
                        'link ok' if d.get('link') else 'LINK LOST'))
                    if mz:
                        print(maze_text(mz, d))
                    if o.cam:
                        ct = get(base + '/api/camtxt', 4)
                        if ct:
                            print('camera (B / G = tile colour, " .:-=+*#%@" = dark -> bright):')
                            print(chr(10).join('|' + ln + '|' for ln in ct.rstrip().split(chr(10))))
                        if mz:
                            print(cam_cells_text(mz))
                    print('B/G = tile, . = floor, # = wall, robot = ^ > v <, * = route, E = END')
                    print(chr(10).join(lines[-12:]))
                if d['running'] and time.time() - last_map > 15:
                    m = get(base + '/api/map', 8)
                    if m:
                        open(o.out + '.map', 'w').write(m)
                    last_map = time.time()
        time.sleep(2 if o.live else 3)
    if end == 'run ended':
        m = get(base + '/api/map', 8)
        if m:
            open(o.out + '.map', 'w').write(m)
    text = '\n'.join(lines) + '\n'
    open(o.out + '.log', 'w', encoding='utf-8').write(text)
    with open(o.out + '.section2.json', 'w', encoding='utf-8') as clues:
        json.dump(extract(text), clues, indent=2)
    with open(o.out + '.track.csv', 'w') as f:
        f.write('t,x,y,h,stack_free,heap_free_min,heap_block,web_max_us\n' + ''.join('%s,%s,%s,%s,%s,%s,%s,%s\n' % p for p in track))
    print('%s after %.0f s: %d log lines -> %s.log' % (end, time.time() - t0, len(lines), o.out))


if __name__ == '__main__':
    main()
