#!/usr/bin/env python3
"""Compare a robot Section 1 map (/api/map, saved by s1_run_logger.py) with the real box layout.

    python s1_map_check.py docs/runs/<run>.map [--layout seed17] [--json out.json]

Map: "NX,NY,<cells>" with 2 cm cells from (0, 0) = inner corner of the left wall and the START wall; '2' = obstacle
the robot sensed, '1' = arena wall. Layout seed17 = docs/sim/seed17_placement.svg (A = left wall inner face to the box
left edge, B = START wall inner face to the box near edge, cm; boxes 10 x 10 cm). Prints, per box, how many sensed
cells lie on / near it and their offset, and every sensed cell more than 4 cm from any box (= ghost)."""
import argparse
import json
import math

G = 0.02
WALL = 0.006                       # half of the 12 mm wall: map x = A + 0.6 cm (matches the hw test log, box 7 0.658)
SEED17 = [(121.2, 85.5), (174.9, 75.4), (151.9, 17.2), (12.3, 44.0), (116.8, 37.5), (94.8, 104.2), (65.2, 83.5),
          (34.9, 70.9), (83.0, 52.2), (217.6, 64.2), (61.7, 21.2), (184.8, 11.2), (22.9, 14.7), (200.2, 100.2),
          (191.0, 49.1), (92.6, 17.1), (144.8, 104.2)]


def boxes(layout):
    assert layout == 'seed17'
    return [(WALL + a / 100, WALL + b / 100, WALL + a / 100 + 0.10, WALL + b / 100 + 0.10) for a, b in SEED17]


def dist_box(x, y, b):
    dx = max(b[0] - x, 0, x - b[2])
    dy = max(b[1] - y, 0, y - b[3])
    return math.hypot(dx, dy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('map')
    ap.add_argument('--layout', default='seed17')
    ap.add_argument('--json', default='')
    ap.add_argument('--skip', default='', help='boxes not placed this run, e.g. 10 or 3,10')
    o = ap.parse_args()
    nx, ny, cells = open(o.map).read().strip().split(',', 2)
    nx, ny = int(nx), int(ny)
    occ = [((k % nx + 0.5) * G, (k // nx + 0.5) * G) for k, c in enumerate(cells) if c == '2']
    B = boxes(o.layout)
    skip = {int(x) for x in o.skip.split(',') if x.strip()}
    B = [b if i + 1 not in skip else (9, 9, 9, 9) for i, b in enumerate(B)]   # far away = not placed
    per = [[] for _ in B]
    ghosts = []
    for x, y in occ:
        d = [dist_box(x, y, b) for b in B]
        i = min(range(len(B)), key=lambda j: d[j])
        if d[i] <= 0.04:
            per[i].append((x, y, d[i]))
        else:
            ghosts.append((round(x, 3), round(y, 3), round(d[i] * 100, 1), i + 1))
    print('%d sensed cells, %d on/near a box (<= 4 cm), %d ghosts' % (len(occ), len(occ) - len(ghosts), len(ghosts)))
    out = []
    for i, (b, p) in enumerate(zip(B, per)):
        if p:
            cx = sum(q[0] for q in p) / len(p) - (b[0] + b[2]) / 2
            cy = sum(q[1] for q in p) / len(p) - (b[1] + b[3]) / 2
            md = sorted(q[2] for q in p)[len(p) // 2] * 100
            print('box %2d (%.2f-%.2f, %.2f-%.2f): %3d cells, median %.1f cm from the outline, max %.1f' %
                  (i + 1, b[0], b[2], b[1], b[3], len(p), md, max(q[2] for q in p) * 100))
        elif i + 1 in skip:
            print('box %2d: not placed' % (i + 1))
        else:
            print('box %2d (%.2f-%.2f, %.2f-%.2f): not mapped' % (i + 1, b[0], b[2], b[1], b[3]))
        out.append(dict(box=i + 1, cells=len(p), median_cm=round(md, 1) if p else None))
    near_wall = [g for g in ghosts if min(g[0], g[1], 2.44 - g[0], 1.22 - g[1]) < 0.06]
    print('ghosts within 6 cm of an arena wall: %d (wall seen slightly off, or the pose off)' % len(near_wall))
    for g in [g for g in ghosts if g not in near_wall][:30]:
        print('ghost cell at (%.3f, %.3f): %.1f cm from box %d' % g)
    if o.json:
        json.dump(dict(boxes=out, ghosts=ghosts, sensed=len(occ)), open(o.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
