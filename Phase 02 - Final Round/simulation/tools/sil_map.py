#!/usr/bin/env python3
"""Compare the SIL brain's Section 1 map (sil_runs/<tag>.map, written by firmware/sil/main.cpp) with the true boxes.

    python simulation/tools/sil_map.py <tag> <layout>        e.g. sil_map.py seed17_robot seed17

Per box: found (>= 3 blocked cells within 3 cm of its outline), cells, how far the blocked cells sit from the true
outline (median / max = position error), and blocked cells further than 4 cm from every box and wall (ghosts).
Writes sil_runs/<tag>_map.svg (grey = walls / blocker marks, orange = sensed, squares = true boxes)."""
import math
import os
import sys

import sil_s1

NX, NY, G = 122, 68, 0.02          # must match esp32s3_brain.ino
W, H, GAP = 2.44, 1.22, (0.101, 0.339)


def boxes_of(layout):
    b = [] if any(o[0] == 'clear' for o in sil_s1.LAYOUTS[layout]) else [(x, y) for _, x, y in sil_s1.read_boxes()]
    b += [(x, y) for op, _, x, y, *d in sil_s1.LAYOUTS[layout] if op == 'add']
    return b


def dist_box(x, y, bx, by, h=0.05):  # distance from a point to the outline / inside of a 10 cm box
    dx, dy = max(abs(x - bx) - h, 0), max(abs(y - by) - h, 0)
    return math.hypot(dx, dy)


def dist_wall(x, y):              # distance to the nearest wall line (the north wall has the exit gap)
    north = abs(y - H) if not (GAP[0] < x < GAP[1]) else math.hypot(min(x - GAP[0], GAP[1] - x), y - H)
    return min(x, W - x, y, north)


def main():
    tag, layout = sys.argv[1], sys.argv[2]
    raw = open(os.path.join(sil_s1.RUNS, tag + '.map'), 'rb').read()
    occ, wall = raw[:NX * NY], raw[NX * NY:2 * NX * NY]
    cells = [((k % NX + .5) * G, (k // NX + .5) * G, wall[k]) for k in range(NX * NY) if occ[k] or wall[k] == 2]
    cells = [c for c in cells if c[1] < H]
    boxes = boxes_of(layout)
    print('box |   x     y   | found | cells | outline err median / max (mm)')
    found = 0
    for i, (bx, by) in enumerate(boxes):
        d = sorted(dist_box(x, y, bx, by) for x, y, _ in cells if dist_box(x, y, bx, by) < 0.03)
        ok = len(d) >= 3
        found += ok
        print('%3d | %.3f %.3f | %-5s | %5d | %s' % (i + 1, bx, by, 'yes' if ok else 'MISS', len(d),
              '%3.0f / %3.0f' % (1000 * d[len(d) // 2], 1000 * d[-1]) if d else '-'))
    ghosts = [(x, y, w) for x, y, w in cells if min([dist_box(x, y, a, b) for a, b in boxes] + [9]) > 0.04
              and dist_wall(x, y) > 0.04]
    print('found %d / %d boxes; ghost cells %d (blocker marks %d); blocked cells %d' %
          (found, len(boxes), len(ghosts), sum(1 for g in ghosts if g[2] == 2), len(cells)))
    for x, y, w in ghosts[:20]:
        print('  ghost at %.2f %.2f%s' % (x, y, ' (blocker mark)' if w == 2 else ''))
    # how close the true path came to each missed box (S1 map range: ToF 45 cm)
    import csv
    path = [(float(r['true_x']), float(r['true_y'])) for r in csv.DictReader(open(os.path.join(sil_s1.RUNS, tag + '.csv')))]
    for i, (bx, by) in enumerate(boxes):
        dmin = min(dist_box(x, y, bx, by) for x, y in path)
        if dmin > 0.40:
            print('  box %d: the robot never came closer than %.0f cm' % (i + 1, dmin * 100))
    # picture: SVG (no matplotlib on the team PC); 1 px = 2.5 mm
    s = 400
    X = lambda x: 20 + x * s
    Y = lambda y: 20 + (H + .05 - y) * s
    e = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="sans-serif" font-size="12">'
         % (W * s + 40, (H + .05) * s + 60), '<rect width="100%" height="100%" fill="white"/>']
    for x, y, w in cells:
        e.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' %
                 (X(x - G / 2), Y(y + G / 2), G * s, G * s, '#9aa0a6' if w == 2 else '#f08a24'))
    for i, (bx, by) in enumerate(boxes):
        e.append('<rect x="%.1f" y="%.1f" width="40" height="40" fill="none" stroke="black" stroke-width="2"/>'
                 '<text x="%.1f" y="%.1f">%d</text>' % (X(bx - .05), Y(by + .05), X(bx - .02), Y(by - .01), i + 1))
    e.append('<polyline fill="none" stroke="#2a78d6" stroke-width="1" points="%s"/>' %
             ' '.join('%.1f,%.1f' % (X(x), Y(y)) for x, y in path[::3]))
    for x, y, w in ghosts:
        e.append('<text x="%.1f" y="%.1f" fill="red" font-size="16">x</text>' % (X(x) - 4, Y(y) + 5))
    e.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f M%.1f,%.1f L%.1f,%.1f" fill="none" '
             'stroke="black" stroke-width="3"/>' % (X(GAP[0]), Y(H), X(0), Y(H), X(0), Y(0), X(W), Y(0), X(W), Y(H),
                                                   X(W), Y(H), X(GAP[1]), Y(H)))
    e.append('<text x="20" y="%.1f">%s: brain map (orange sensed, grey blocker marks) vs true boxes (black), '
             'true path (blue), ghosts (red x)</text></svg>' % ((H + .05) * s + 45, tag))
    out = os.path.join(sil_s1.RUNS, tag + '_map.svg')
    open(out, 'w').write(chr(10).join(e))
    print('picture', out)

if __name__ == '__main__':
    main()
