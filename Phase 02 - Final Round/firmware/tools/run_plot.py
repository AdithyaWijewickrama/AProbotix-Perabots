#!/usr/bin/env python3
"""Draw a robot run (s1_run_logger.py output) as one HTML page with SVG pictures:
Section 2 = the maze map the robot built (walls, tiles, which tiles counted) + its path in the maze,
Section 3 = its path in the arena + the board it saw + the move it made.
    python run_plot.py docs/runs/<name>      (reads <name>.log and <name>.track.csv, writes <name>.html)
Needs a v4.6x3+ log (maze rows "r4 B#oo# ..." after "explored")."""
import csv, re, sys, html

MX0, MY0, CELL, COLS, ROWS = 0.095, 1.33, 0.25, 9, 4
base = sys.argv[1]
log = open(base + '.log', encoding='utf-8', errors='replace').read().splitlines()
track = []
try:
    for r in csv.DictReader(open(base + '.track.csv')):
        track.append((float(r['t']), float(r['x']), float(r['y'])))
except FileNotFoundError:
    pass

rows, ignored, tiles_seen, board, s3, events = {}, set(), [], [], [], []
t_maze_done = None
for ln in log:
    m = re.match(r'\[\s*([\d.]+)\]\s*(.*)', ln)
    if not m: continue
    t, msg = float(m.group(1)), m.group(2)
    mr = re.match(r'r(\d) ((?:[BG.?][#o-]{4} ?)+)$', msg)
    if mr: rows[int(mr.group(1))] = mr.group(2).split()
    mi = re.match(r'tile at c(\d) r(\d) ignored', msg)
    if mi: ignored.add((int(mi.group(1)), int(mi.group(2))))
    mt = re.match(r'tile (BLUE|GREEN) at c(\d) r(\d)', msg)
    if mt: tiles_seen.append((t, mt.group(1), int(mt.group(2)), int(mt.group(3))))
    if 'section 2 maze done' in msg and t_maze_done is None: t_maze_done = t
    if re.match(r'^[.GB] [.GB] [.GB] ?$', msg.strip()): board.append(msg.split())
    if msg.startswith('[S3]') or 'explored.' in msg or 'MISSION' in msg: s3.append((t, msg))
    if any(k in msg for k in ('wiggle', 'slipped', 'link lost', 'BROWN', 'REJECTED', 'stuck')): events.append((t, msg))

S = 90  # px per cell
def maze_svg():
    W, H = COLS * S + 40, ROWS * S + 40
    o = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="11">']
    for r in range(1, ROWS + 1):
        cells = rows.get(r, [])
        for c in range(1, COLS + 1):
            x, y = 20 + (c - 1) * S, 20 + (ROWS - r) * S
            code = cells[c - 1] if c - 1 < len(cells) else '?----'
            col, walls = code[0], code[1:]
            fill = {'B': '#3b5bdb', 'G': '#2f9e44'}.get(col, '#f1f3f5' if col == '.' else '#fff')
            dead = walls.count('#') >= 3
            counted = col in 'BG' and (c, r) not in ignored
            op = '1' if counted else ('0.25' if col in 'BG' else '1')
            o.append(f'<rect x="{x}" y="{y}" width="{S}" height="{S}" fill="{fill}" fill-opacity="{op}" stroke="#dee2e6"/>')
            if col in 'BG' and not counted:
                o.append(f'<text x="{x+S/2}" y="{y+S/2+4}" text-anchor="middle" fill="#495057">ignored</text>')
            if counted:
                o.append(f'<text x="{x+S/2}" y="{y+S/2+4}" text-anchor="middle" fill="#fff" font-weight="bold">{"BLUE" if col=="B" else "GREEN"}</text>')
            if dead: o.append(f'<text x="{x+4}" y="{y+S-5}" fill="#868e96">dead end</text>')
            o.append(f'<text x="{x+4}" y="{y+12}" fill="#868e96">c{c} r{r}</text>')
            seg = [((x, y), (x + S, y)), ((x + S, y), (x + S, y + S)), ((x, y + S), (x + S, y + S)), ((x, y), (x, y + S))]
            for k, w in enumerate(walls):
                (a, b), (cc, d) = seg[k]
                if w == '#': o.append(f'<line x1="{a}" y1="{b}" x2="{cc}" y2="{d}" stroke="#7a4b18" stroke-width="5"/>')
                elif w == '-': o.append(f'<line x1="{a}" y1="{b}" x2="{cc}" y2="{d}" stroke="#adb5bd" stroke-dasharray="4 4"/>')
    pts = [(20 + (x - MX0) / CELL * S, 20 + (ROWS - (y - MY0) / CELL) * S) for t, x, y in track
           if (t_maze_done is None or t <= t_maze_done) and MY0 - 0.05 <= y <= MY0 + ROWS * CELL + 0.02]
    if pts: o.append('<polyline fill="none" stroke="#e8590c" stroke-width="2" points="' + ' '.join(f'{a:.0f},{b:.0f}' for a, b in pts) + '"/>')
    o.append('</svg>')
    return '\n'.join(o)

def arena_svg():
    pts = [(x, y) for t, x, y in track if t_maze_done is not None and t > t_maze_done]
    if not pts: return '<p>no Section 3 track</p>'
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs) - 0.1, max(xs) + 0.1, min(ys) - 0.1, max(ys) + 0.1
    k = 420 / max(x1 - x0, y1 - y0)
    W, H = (x1 - x0) * k + 20, (y1 - y0) * k + 20
    P = lambda x, y: (10 + (x - x0) * k, 10 + (y1 - y) * k)
    o = [f'<svg width="{W:.0f}" height="{H:.0f}" font-family="sans-serif" font-size="11"><rect width="100%" height="100%" fill="#f8f9fa"/>']
    o.append('<polyline fill="none" stroke="#1971c2" stroke-width="2" points="' + ' '.join('%.0f,%.0f' % P(x, y) for x, y in pts) + '"/>')
    a, b = P(*pts[0]); o.append(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="5" fill="#2f9e44"/><text x="{a+7:.0f}" y="{b:.0f}">start S3</text>')
    a, b = P(*pts[-1]); o.append(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="5" fill="#e03131"/><text x="{a+7:.0f}" y="{b:.0f}">end</text>')
    o.append('</svg>')
    return '\n'.join(o)

def board_html():
    if not board: return '<p>no board seen</p>'
    b = board[-3:]
    cell = lambda v: f'<td style="width:40px;height:40px;text-align:center;border:1px solid #888;background:{ {"B":"#3b5bdb","G":"#2f9e44"}.get(v,"#fff")};color:#fff;font-weight:bold">{v if v!="." else ""}</td>'
    return '<table style="border-collapse:collapse">' + ''.join('<tr>' + ''.join(cell(v) for v in r) + '</tr>' for r in b) + '</table>'

name = base.replace('\\', '/').split('/')[-1]
counted = [(c, r, rows[r][c - 1][0]) for r in rows for c in range(1, COLS + 1) if rows[r][c - 1][0] in 'BG' and (c, r) not in ignored]
out = f'''<!doctype html><meta charset="utf-8"><title>{name}</title>
<body style="font-family:sans-serif;max-width:1000px;margin:20px auto;color:#212529">
<h2>{html.escape(name)}</h2>
<h3>Section 2 – maze map the robot built</h3>
<p>Brown = wall, dashed = not sure, white = open. Solid colour = tile it counted; faded "ignored" = tile reading thrown out
(not a dead end). Orange = robot path (its own position estimate).</p>
{maze_svg()}
<p><b>Counted tiles:</b> {', '.join(f"{'BLUE' if v=='B' else 'GREEN'} c{c} r{r}" for c, r, v in counted) or 'none'}
&nbsp; | &nbsp;tile readings: {len(tiles_seen)}, ignored: {len(ignored)}</p>
<h3>Section 3 – path and board</h3>
<div style="display:flex;gap:30px;align-items:flex-start">{arena_svg()}<div><b>Board it saw</b>{board_html()}</div></div>
<h3>Key lines</h3><pre style="background:#f1f3f5;padding:8px;white-space:pre-wrap">{html.escape(chr(10).join(f"[{t:6.1f}] {m}" for t, m in s3 + events))}</pre>
'''
open(base + '.html', 'w', encoding='utf-8').write(out)
print('wrote', base + '.html', '| counted', counted, '| ignored', len(ignored))
