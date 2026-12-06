"""
make_final_cut.py - the final cut sheet: the team's final hand-drawn cut (hand drawn acrylic/Latest Cut final.dxf,
35 parts, decks exactly as drawn) plus the parts it does not have, nested tightly on the 610 x 457 mm (2 x 1.5 ft)
3 mm sheet the same way as v4.6 (nest.py: true shapes, 2 mm between cut lines, packed to the left).

Added to the hand drawing:
  - top deck (H2): the sonar hanger tab slots at the FRONT (us_front, x 75) and the BACK (us_back, x -75), the two
    sonar positions in firmware/esp32s3_brain/config.h. Same 3-tab slots as v4.6 (4 x 3.3, 6 x 3.3, 4 x 3.3).
  - USH x 2: the v4.6 HC-SR04 hanger (front + back), transducer centres 25.5 mm under the top deck.
  - (the v4.3 claw can be added back with INCLUDE_CLAW = True)

Run from this folder:  python make_final_cut.py   (pip install ezdxf shapely matplotlib numpy scipy pillow)
"""
import math
import os
import sys

import ezdxf
from shapely.geometry import MultiPolygon, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
V46 = os.path.join(HERE, "..", "acrylic_v4.6")
sys.path.insert(0, V46)
sys.path.insert(0, os.path.join(HERE, "..", "acrylic_v4.6_hand"))
import make_full_acrylic as M  # noqa: E402
import make_hand_decks as HD  # noqa: E402
import nest  # noqa: E402

FINAL_DXF = os.path.join(HERE, "..", "hand drawn acrylic", "Latest Cut final.dxf")
OLD_DXF = os.path.join(HERE, "..", "hand drawn acrylic", "Latest Cut.dxf")
SHEET_W, SHEET_H, MARGIN, GAP = 609.6, 457.2, 5.0, 2.0
INCLUDE_CLAW = False      # removed from the sheet on request (the team uses its own gripper)
US_FB = {"us_front": (75.0, 0.0, 0.0), "us_back": (-75.0, 0.0, math.pi)}
lines = []


def note(ok, msg):
    lines.append(("OK    " if ok else "FAIL  ") + msg)


def hand_set():
    """Every part of the final hand drawing as a Part (outline, cut-outs; round holes as true circles), at its own
    origin. The top deck (H2) is centred on its 150 mm circle so the sonar slots go in robot coordinates."""
    HD.HAND_DXF = FINAL_DXF
    raw = HD.hand_parts()
    decks = [pr for pr in raw if pr[0].area > 12000]
    base = [pr for pr in decks if pr[0].bounds[2] - pr[0].bounds[0] < 145][0]
    rods = [(-27.0, 50.0), (27.0, 51.0), (-27.0, -48.0), (27.0, -47.0)]

    def rod_hits(pr):
        c = HD.circle_centre(pr[0])
        pp = HD.to_part("x", pr[0], pr[1], c, "")
        return sum(min(math.dist((g[0], g[1]), r) for k, g in pp.hand if k == "round") < 1.5 for r in rods)
    circles = sorted([pr for pr in decks if pr is not base], key=rod_hits)
    top = circles[0]                                  # the circle deck WITHOUT the base's 4 rod holes = H2 top
    # labels: the H numbers of the first hand drawing (Latest Cut.dxf, see hand_ids.png) - each part takes the number of
    # the old part of the same size at the same place in the drawing; parts that are new in the final drawing are NEW1..
    HD.HAND_DXF = OLD_DXF
    old = HD.hand_parts()
    HD.HAND_DXF = FINAL_DXF
    used, out, nnew = set(), [], 0
    for k, pr in enumerate(raw):
        b = pr[0].bounds
        dims = sorted((b[2] - b[0], b[3] - b[1]))
        cand = [(pr[0].centroid.distance(o[0].centroid), j) for j, o in enumerate(old) if j not in used
                and all(abs(a - c) < 1.0 for a, c in zip(dims, sorted((o[0].bounds[2] - o[0].bounds[0], o[0].bounds[3] - o[0].bounds[1]))))]
        if cand:
            j = min(cand)[1]
            used.add(j)
            hn = "H%d" % (j + 1)
        else:
            nnew += 1
            hn = "NEW%d" % nnew
        if pr is top:
            c = HD.circle_centre(pr[0])
            pid = hn + "_TOP"
        else:
            c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
            pid = hn + ("_BASE" if pr is base else ("_MID" if pr in circles else ""))
        p = HD.to_part(pid, pr[0], pr[1], c, "hand-drawn (final), as drawn")
        for kind, g in p.hand:
            if kind == "round":
                p.hole(*g)
            else:
                p.cut(g)
        out.append(p)
    return out


def add_sonar_slots(top):
    M.US = US_FB
    slots = M.us_plate_slots()
    hand = [s for s in (top.body.interiors if isinstance(top.body, Polygon) else [])]
    holes = [M.circ(x, y, d) for x, y, d in top.holes]
    for s in slots:
        d = min([Polygon(r).distance(s) for r in hand] + [h.distance(s) for h in holes] + [top.body.exterior.distance(s)])
        note(d >= 3.0, "top deck: sonar slot at (%.1f, %.1f) is %.1f mm from the nearest hand-drawn cut / the rim"
             % (s.centroid.x, s.centroid.y, d))
        top.cut(s)


def preview(placed, used, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(15, 11.5), dpi=110)
    ax.add_patch(plt.Rectangle((0, 0), SHEET_W, SHEET_H, fill=False, color="green", lw=0.8))
    ax.axvline(used, color="green", ls="--", lw=0.6)
    for p in placed:
        g = p.body
        for gg in (g.geoms if isinstance(g, MultiPolygon) else [g]):
            ax.plot(*gg.exterior.xy, color="red", lw=0.5)
            for r in gg.interiors:
                ax.plot(*r.xy, color="red", lw=0.5)
        for x, y, d in p.holes:
            ax.add_patch(plt.Circle((x, y), d / 2, fill=False, color="red", lw=0.5))
        c = p.body.representative_point()
        ax.text(c.x, c.y, p.pid, fontsize=5, color="green", ha="center", va="center")
    ax.text(used + 10, SHEET_H / 2, "left over\n%.0f x %.0f mm" % (SHEET_W - used - GAP, SHEET_H), color="green", fontsize=10)
    ax.set_xlim(-5, SHEET_W + 5)
    ax.set_ylim(-5, SHEET_H + 5)
    ax.set_aspect("equal")
    ax.set_title("GuardianBot final cut - team's final drawing + 2 sonar hangers, 3 mm, 610 x 457 mm (2 x 1.5 ft)")
    fig.tight_layout()
    fig.savefig(path)


def main():
    parts = hand_set()
    top = [p for p in parts if p.pid.endswith("_TOP")][0]
    add_sonar_slots(top)
    ush = M.us_hanger()
    ush.qty = 2
    ush.note = "HC-SR04 hanger, front + back"
    claw = M.claw_parts_from_block(M.claw_block()) if INCLUDE_CLAW else []
    items, srcs = [], []
    for p in parts + [ush]:
        for k in range(p.qty):
            items.append(("%s.%d" % (p.pid, k + 1), p.solid()))
            srcs.append(p)
    for cp in claw:
        items.append((cp.pid, cp.solid()))
        srcs.append(cp)
    res, used = nest.nest(items, SHEET_W, SHEET_H, MARGIN, GAP)
    placed = []
    for i, rot, dx, dy in res:
        p = srcs[i]
        q = p.transformed(0, 0, rot).transformed(dx, dy, 0)
        q.pid, q.qty, q.note = p.pid, p.qty, p.note
        placed.append(q)
    note(len(placed) == len(items), "sheet: all %d pieces nested on %.0f x %.0f, %.0f mm apart (%d hand, %d sonar hangers, "
         "%d claw)" % (len(items), SHEET_W, SHEET_H, GAP, len(parts), ush.qty, len(claw)))
    note(True, "sheet: parts use x 0..%.0f; a %.0f x %.0f mm strip on the right is left over" % (used, SHEET_W - used - GAP, SHEET_H))
    # exact re-check: no two pieces closer than the gap, all inside the sheet
    sol = [q.solid() for q in placed]
    bad = sum(1 for i in range(len(sol)) for j in range(i + 1, len(sol)) if sol[i].distance(sol[j]) < GAP - 0.05)
    inside = all(MARGIN - 0.05 <= s.bounds[0] and s.bounds[2] <= SHEET_W - MARGIN + 0.05 and MARGIN - 0.05 <= s.bounds[1]
                 and s.bounds[3] <= SHEET_H - MARGIN + 0.05 for s in sol)
    note(bad == 0 and inside, "sheet: exact check - %d pairs closer than %.0f mm, all inside the margin: %s" % (bad, GAP, inside))

    M.SHEET_W, M.SHEET_H = SHEET_W, SHEET_H
    emit = M.write(placed, None, None, os.path.join(HERE, "GuardianBot_final_cut_610x457.dxf"))
    M.HERE = HERE
    os.makedirs(os.path.join(HERE, "parts"), exist_ok=True)
    M.write_parts(parts + [ush] + claw, emit)
    preview(placed, used, os.path.join(HERE, "sheet_preview.png"))
    rep = "\n".join(lines)
    print(rep)
    open(os.path.join(HERE, "checks.txt"), "w").write(rep + "\n")


if __name__ == "__main__":
    main()
