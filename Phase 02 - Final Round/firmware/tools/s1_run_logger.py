#!/usr/bin/env python3
"""Record a robot Section 1 run from the brain's web page (web builds only, PC on the same Wi-Fi).

    python s1_run_logger.py [--start] [--ip 192.168.1.24] [--out docs/runs/<name>]

Reads /api/s every 3 s and keeps every log line (the page only shows the newest ones), and saves /api/map every
15 s, so an S3 restart does not lose the map. Stops when the run ends or the S3 restarts (its clock goes back),
or after 10 min. Writes <out>.log (all log lines in order), <out>.map (last map before the end) and
<out>.track.csv (t, x, y, heading, lowest free stack / heap from the status). --start also starts Section 1 (s1only=1)."""
import argparse
import json
import time
import urllib.request


def get(url, timeout=4):
    try:
        return urllib.request.urlopen(url, timeout=timeout).read().decode('utf-8', 'replace')
    except Exception:
        return None


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--ip', default='192.168.1.24')
    a.add_argument('--out', default='s1_run')
    a.add_argument('--start', action='store_true')
    a.add_argument('--full', action='store_true', help='with --start: do not stop after Section 1, go on into the maze')
    a.add_argument('--tmax', type=float, default=600)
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
                if d['running'] and time.time() - last_map > 15:
                    m = get(base + '/api/map', 8)
                    if m:
                        open(o.out + '.map', 'w').write(m)
                    last_map = time.time()
        time.sleep(3)
    if end == 'run ended':
        m = get(base + '/api/map', 8)
        if m:
            open(o.out + '.map', 'w').write(m)
    open(o.out + '.log', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    with open(o.out + '.track.csv', 'w') as f:
        f.write('t,x,y,h,stack_free,heap_free_min,heap_block,web_max_us\n' + ''.join('%s,%s,%s,%s,%s,%s,%s,%s\n' % p for p in track))
    print('%s after %.0f s: %d log lines -> %s.log' % (end, time.time() - t0, len(lines), o.out))


if __name__ == '__main__':
    main()
