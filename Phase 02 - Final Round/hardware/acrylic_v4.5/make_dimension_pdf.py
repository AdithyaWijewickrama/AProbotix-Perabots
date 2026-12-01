"""make_dimension_pdf.py - dimensioned drawings of every GuardianBot v4.5 acrylic part (A4 landscape, one part per page,
claw parts excluded: see docs/GuardianBot_v4.3_claw_guide.md). Same geometry as the cut file (make_full_acrylic.py).

Every page: the part with its overall dimensions and a datum (+), every hole numbered (H1..) and every cut-out / notch /
slot lettered (C1..), and tables with their exact positions. Units mm.
Decks: datum = robot centre (wheel axle), +X = robot forward, +Y = robot left (top view, top side up).
Small parts: datum = lower-left corner of the part's bounding box, X right, Y up, as drawn.
Run:  python make_dimension_pdf.py   ->  GuardianBot_v4.5_acrylic_DIMENSIONS.pdf
"""
import math
import os
import sys

os.environ.setdefault("REPO_HW", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from shapely.geometry import MultiPolygon, Point, Polygon, box  # noqa: E402
from shapely import affinity  # noqa: E402

import make_full_acrylic as M  # noqa: E402

PW, PH = 297.0, 210.0
TITLES = {
    "BASE": "BASE deck - top side up (engraving on top)", "TOP": "TOP deck - top side up", "MID": "MID deck (under the perfboard)",
    "P40": "ToF upright (board standing), sensor 40 mm above floor", "P58": "ToF upright (board sideways), sensor 58 mm above floor",
    "G40": "ToF gusset for P40", "G58": "ToF gusset for P58",     "USH": "HC-SR04 hanger (front; 2nd = spare)", "BTH": "Back ToF hanger", "MAST": "Camera mast plate",
    "RIB": "Camera mast rib", "FOOT": "Camera mast foot", "ARM": "Camera tilt arm", "CAM": "Camera (OV7670) plate",
    "TRAY": "Battery tray (3S 110 x 35 x 25)", "FE": "Battery tray end fence", "FS": "Battery tray side fence",
    "CS": "Ball-caster spacer", "W": "M3 spacer washer",
}


DECK_NOTES = {
    "BASE": [
        "Outline: circle dia 150.0 at 0,0, minus:",
        "  rear pocket notch  X -75 .. -8.0,  Y -31.0 .. +31.0",
        "  wheel notches      X -23.5 .. +23.5,  |Y| >= 51.0",
        "  N20 bracket U-slots (open into the wheel notch): width 2.40,",
        "    centre lines X = -9.0 and +9.0, from |Y| 37.0 (round end) to the notch",
        "Engraved: motor outline X -6..+6, |Y| 27.0..51.5; centre line X 0, |Y| 20..36",
        "Wheel inner face at |Y| 53.0 (2.0 from the notch edge), track 124",
    ],
    "TOP": ["Outline: circle dia 150.0 at 0,0 (no notches)."],
    "TRAY": ["Outline: rectangle 124.0 x 48.0 with a step cut out of the lower-right",
             "  corner: X 90.0 .. 124.0, Y 0 .. 3.5 (clears the camera plate);",
             "  all corners rounded R 2.0.  Engraved: battery outline X 7..117, Y 7.5..42.5",
             "  (robot frame: tray X -52..72, Y 21..69; battery X -45..65, Y 28.5..63.5)",
             "  v4.5b: side-fence slots are open notches; strap slots 3 mm in from the inner edge"],
    "ARM": ["Hub: circle R 9.0 round H (centre hole, dia 6.4 = SG90 horn boss).",
            "  v4.5b: no pre-cut horn screw holes: lay the horn along the engraved",
            "  bar centre line and drill 1.2 mm through ITS holes.  Tab (3.05 deep,",
            "  11 wide) goes into the CAM plate slot.  Curved outline: from the DXF."],
    "MID": ["Outline: circle dia 144.0 at 0,0 (repo deck_mid_perf.dxf), minus:",
            "  back-ToF notch  X -72 .. -57.5,  Y -10.0 .. +10.0",
            "  v4.5b: wire-bundle slots 14 x 6 at (-52, +-36) + tie points at (-52, +-24)"],
}


def rings(g):
    return list(g.geoms) if isinstance(g, MultiPolygon) else [g]


def feature(poly):
    """Describe a cut-out polygon: centre, length x width, angle, kind."""
    mrr = poly.minimum_rotated_rectangle
    pts = list(mrr.exterior.coords)[:4]
    e1 = math.dist(pts[0], pts[1])
    e2 = math.dist(pts[1], pts[2])
    if e1 >= e2:
        L, W, a = e1, e2, math.degrees(math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))
    else:
        L, W, a = e2, e1, math.degrees(math.atan2(pts[2][1] - pts[1][1], pts[2][0] - pts[1][0]))
    a = (a + 180) % 180
    if a > 90.05:
        a -= 180
    if abs(a) < 0.05:
        a = 0.0
    kind = "slot (round ends)" if poly.area < 0.97 * mrr.area and W > 0 and abs(poly.area - (L - W) * W - math.pi * W * W / 4) < 0.08 * poly.area \
        else ("rect" if poly.area > 0.99 * mrr.area else "shape")
    c = mrr.centroid
    return c.x, c.y, L, W, a, kind, poly


def part_features(p, deck):
    """Holes (circles) + cut-outs: interiors, and (decks) the notches = reference circle minus the outline."""
    holes = sorted(p.holes, key=lambda h: (-round(h[1], 1), round(h[0], 1)))
    cuts = []
    for g in rings(p.body):
        for r in g.interiors:
            cuts.append(feature(Polygon(r)))
    if deck:
        R = 72.0 if p.pid == "MID" else 75.0
        ref = Point(0, 0).buffer(R, 512)
        outer = Polygon(rings(p.body)[0].exterior)
        diff = ref.difference(outer)
        for g in rings(diff):
            if g.area > 2.0:
                cuts.append(feature(g))
    cuts.sort(key=lambda c: (-round(c[1], 1), round(c[0], 1)))
    return holes, cuts


def dimline(ax, x0, y0, x1, y1, text, off, fs=6, vertical=False):
    if vertical:
        xo = x0 + off
        ax.plot([x0, xo + math.copysign(1.5, off)], [y0, y0], color="0.5", lw=0.3)
        ax.plot([x1, xo + math.copysign(1.5, off)], [y1, y1], color="0.5", lw=0.3)
        ax.annotate("", (xo, y0), (xo, y1), arrowprops=dict(arrowstyle="<->", lw=0.5, color="k", shrinkA=0, shrinkB=0))
        ax.text(xo - math.copysign(1.0, off), (y0 + y1) / 2, text, fontsize=fs, rotation=90, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.4))
    else:
        yo = y0 + off
        ax.plot([x0, x0], [y0, yo + math.copysign(1.5, off)], color="0.5", lw=0.3)
        ax.plot([x1, x1], [y1, yo + math.copysign(1.5, off)], color="0.5", lw=0.3)
        ax.annotate("", (x0, yo), (x1, yo), arrowprops=dict(arrowstyle="<->", lw=0.5, color="k", shrinkA=0, shrinkB=0))
        ax.text((x0 + x1) / 2, yo, text, fontsize=fs, ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.4))


def page(pdf, p, qty, note):
    deck = p.pid in ("BASE", "TOP", "MID")
    q = p
    if not deck:                                   # datum = lower-left of the bounding box
        b = p.body.bounds
        q = p.transformed(-b[0], -b[1], 0)
        q.pid = p.pid
    holes, cuts = part_features(q, deck)
    b = q.body.bounds
    w, h = b[2] - b[0], b[3] - b[1]
    # drawing area: left 175 x 175 mm of the page
    fig = plt.figure(figsize=(PW / 25.4, PH / 25.4))
    area_w, area_h = 165.0, 160.0
    scale = min((area_w - 24) / w, (area_h - 24) / h, 4.0)          # leave room for the dimension lines
    nice = [s for s in (4, 3, 2.5, 2, 1.5, 1, 0.75, 0.5) if s <= scale + 1e-9][0]
    ax = fig.add_axes([12 / PW, 16 / PH, area_w / PW, area_h / PH])
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    half_w, half_h = area_w / nice / 2, area_h / nice / 2
    ax.set_xlim(cx - half_w, cx + half_w)
    ax.set_ylim(cy - half_h, cy + half_h)
    ax.set_aspect("equal")
    ax.axis("off")
    for g in rings(q.body):
        ax.plot(*g.exterior.xy, color="red", lw=0.7)
        for r in g.interiors:
            ax.plot(*r.xy, color="red", lw=0.6)
    for x, y, d in q.holes:
        ax.add_patch(plt.Circle((x, y), d / 2, fill=False, color="red", lw=0.6))
    for e in q.engrave:
        ax.plot(*e.xy, color="blue", lw=0.6)
    # datum
    dx, dy = (0, 0)
    ax.plot([dx - 4, dx + 4], [dy, dy], "k-", lw=0.6)
    ax.plot([dx, dx], [dy - 4, dy + 4], "k-", lw=0.6)
    ax.text(dx + 1, dy + 1, "0,0", fontsize=5.5, color="k")
    if deck:
        ax.annotate("", (dx + 22, dy), (dx + 5, dy), arrowprops=dict(arrowstyle="->", lw=0.5))
        ax.text(dx + 23, dy - 1.5, "+X fwd", fontsize=5.5)
        ax.annotate("", (dx, dy + 22), (dx, dy + 5), arrowprops=dict(arrowstyle="->", lw=0.5))
        ax.text(dx + 1, dy + 23, "+Y left", fontsize=5.5)
    # labels
    for i, (x, y, d) in enumerate(holes):
        ax.text(x + d / 2 + 0.6, y + d / 2 + 0.3, "H%d" % (i + 1), fontsize=5, color="darkgreen")
    for i, c in enumerate(cuts):
        ax.text(c[0], c[1], "C%d" % (i + 1), fontsize=5, color="purple", ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.2, alpha=0.7))
    # overall dimensions
    pad = 6.0 / nice * 2
    dimline(ax, b[0], b[3], b[2], b[3], "%.1f" % w, pad + 3, vertical=False)
    dimline(ax, b[0], b[1], b[0], b[3], "%.1f" % h, -pad - 3, vertical=True)
    if not deck:
        for g in rings(q.body):          # tab / notch steps along the bottom and top edges
            pass
    # scale bar 20 mm
    sx, sy = cx - half_w + 4 / nice, cy - half_h + 3 / nice
    ax.plot([sx, sx + 20], [sy, sy], "k-", lw=1.0)
    ax.text(sx, sy + 1.5 / nice * 2, "20 mm (drawing scale %g : 1)" % nice, fontsize=5.5)
    # text + tables on the right
    tx = 185 / PW
    fig.text(12 / PW, 1 - 9 / PH, "%s   x%d   -   %s" % (p.pid, qty, TITLES.get(p.pid, "")), fontsize=11, weight="bold")
    fig.text(12 / PW, 1 - 14 / PH, "3 mm acrylic.  Overall %.1f x %.1f mm.  %s" % (w, h, note), fontsize=6.5)
    fig.text(12 / PW, 8 / PH, ("Datum 0,0 = robot centre on the wheel axle, +X forward, +Y left (top view)." if deck else
                               "Datum 0,0 = lower-left corner of the part's bounding box, X right, Y up (as drawn).") +
             "  Red = cut, blue = engrave.  Not to be scaled for cutting: cut from the DXF.", fontsize=6)
    lines = ["HOLES (centre X, Y  /  diameter)"]
    for i, (x, y, d) in enumerate(holes):
        lines.append("H%-3d X %7.2f   Y %7.2f   dia %5.2f" % (i + 1, x, y, d))
    if not holes:
        lines.append("  none")
    lines.append("")
    lines.append("CUT-OUTS / NOTCHES / SLOTS (centre X, Y / length x width / angle)")
    for i, (x, y, L, W, a, kind, poly) in enumerate(cuts):
        lines.append("C%-3d X %7.2f  Y %7.2f  %6.2f x %5.2f  %6.1f deg  %s" % (i + 1, x, y, L, W, a, kind))
    if not cuts:
        lines.append("  none")
    if not deck:
        lines.append("")
        lines.append("OUTLINE CORNERS (X, Y), anticlockwise")
        ext = rings(q.body)[0].exterior.simplify(0.02)
        pts = list(ext.coords)[:-1]
        if len(pts) <= 40:
            for k in range(0, len(pts), 2):
                row = "   ".join("(%6.2f, %6.2f)" % pts[j] for j in range(k, min(k + 2, len(pts))))
                lines.append("  " + row)
        else:
            lines.append("  curved outline (%d points) - see the DXF" % len(pts))
    if p.pid in DECK_NOTES:  # also TRAY / ARM
        lines += ["", "DESIGN DEFINITION (exact)"] + ["  " + t for t in DECK_NOTES[p.pid]]
    fs = 6.5 if len(lines) <= 45 else max(3.6, 6.5 * 45 / len(lines))
    fig.text(tx, 1 - 20 / PH, "\n".join(lines), fontsize=fs, family="monospace", va="top")
    pdf.savefig(fig)
    plt.close(fig)


def cover(pdf, parts):
    fig = plt.figure(figsize=(PW / 25.4, PH / 25.4))
    fig.text(0.04, 0.93, "GuardianBot v4.5 - acrylic parts: DIMENSIONS", fontsize=16, weight="bold")
    t = [
        "All parts 3 mm acrylic.  The cut file is GuardianBot_v4.5_acrylic_600x400.dxf - these pages are for checking and",
        "measuring, not for cutting.  Claw parts: hardware/acrylic/claw_parts_3mm.dxf and docs/GuardianBot_v4.3_claw_guide.md.",
        "",
        "Fits:  tab slots 3.20 mm wide (3 mm tabs, glued; sheets 2.8-3.2), tab length 3.0, slot ends +0.05.  M3 holes 3.3,  M2 2.2,",
        "       M2.5 2.7, claw rods 3.0, LED 5.1, HC-SR04 cans 17.0 (26 mm apart).",
        "",
        "Key heights (from the floor):  wheel axle 21.5 (43 mm wheels)  |  base top 16.5 (motor shaft 5.0 above the base)",
        "   mid-deck underside = base top + 54.5  |  top-deck underside = base top + 89.5  |  tray underside = top-deck top + 24",
        "   ToF 40 / 58, front HC-SR04 93, back ToF 81, camera lens 141, battery top 161, mast top 167",
        "",
        "Key positions (robot frame, mm): N20 bracket screws x = +-9.0 in U-slots |y| 37.0 .. notch; wheel notch x +-23.5, |y| >= 51",
        "   wheel inner face |y| = 53 (track 124); ToF faces: front (68, 0), fl/fr (50, +-46) 45 deg, sides (30 / -36, +-64)",
        "   VNH5019 outlines on TOP: L x -12..26.1 y 37.5..65.4, R x -19..19.1 y -65.4..-37.5; claw rods (14, +-17.8); rods base-mid (60, +-30) (-30, +-55); rods mid-top (+-40, +-50)",
        "   tray columns (-40, 50) (40, 50) (-40, 30) (38, 30); battery x -45..65, y 28.5..63.5",
        "   v4.5b: S3 carrier holes (-5.5, +-32.5), board x -30.5..19.5; OLED x 24..62, y -34..-22; wire slots: VNH L (-19, 56), VNH R (-23, -47),",
        "   battery 18 x 9 at (-30, 42), S3 (-14, 0), tilt servo (27.6, 9.5), OLED (18, -28).  Every web >= 3 mm (see checks.txt).",
        "",
        "Pages:",
    ]
    for i, p in enumerate(parts):
        t.append("   %2d  %-5s x%-2d  %s" % (i + 2, p.pid, p.qty, TITLES.get(p.pid, "")))
    fig.text(0.04, 0.88, "\n".join(t), fontsize=7.2, family="monospace", va="top")
    pdf.savefig(fig)
    plt.close(fig)


if __name__ == "__main__":
    parts = M.build()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "GuardianBot_v4.5_acrylic_DIMENSIONS.pdf")
    with PdfPages(out) as pdf:
        cover(pdf, parts)
        for p in parts:
            page(pdf, p, p.qty, p.note)
    print("written", out)
