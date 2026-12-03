"""
make_hand_decks.py - the team's hand-drawn decks (hardware/hand drawn acrylic/Latest Cut.dxf: H3 base, H1 mid,
H2 top) with every sensor mount moved to where the firmware expects the sensor (firmware/esp32s3_brain/config.h).

What it does, deck by deck (robot frame: mm from the axle centre, +x forward, +y left):
  BASE (H3)  - removes the hand-drawn ToF stand slots (all 3.0 x 4.0 tab slots: front, 4 diagonals, 2 sides);
             - adds 2 tab slots (4.0 x 3.0, exactly the stand's tabs) for each of the 7 base ToF stands, so each board
               face is at its firmware SENS[] point: front (68, 0), fl/fr (50, +-46) at +-45 deg,
               lf/rf (30, +-62), lr/rr (-38, +-62);
             - adds the floor TCS3200 (TCS_FLOOR 21, -1: 2 x M3, lens window, 2 plug slots) and the QTR-8RC line
               array (LINE_X 45: 2 end holes + the 11-pin plug slot), as in v4.6.
  MID (H1)   - adds the back-ToF notch (x -80..-45, y -14..6) so the back board (-66, 0) hangs through it.
  TOP (H2)   - adds the front sonar hanger slots (us_front at 75, 0), the camera mast foot + tilt-servo wire slot
               (CAM_X 62, TILT_PX 36) and the 2 back-ToF hanger tab slots, all as in v4.6.
Every hand-drawn cut that a new cut would overlap (or leave < 1.5 mm from) is removed and listed in the report.
Untested: no 3-D clash check and no simulation (as asked). Heights are the v4.6 standard ones.

Run from this folder:  python make_hand_decks.py
"""
import json
import math
import os
import sys

import ezdxf
from ezdxf import path as EP
from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "acrylic_v4.6"))
import make_full_acrylic as M  # noqa: E402

HAND_DXF = os.path.join(HERE, "..", "hand drawn acrylic", "Latest Cut.dxf")
KEEP = 1.5           # mm: a hand cut closer than this to a new cut goes


# ------------------------------------------------------------------ read the hand drawing
def hand_parts():
    d = ezdxf.readfile(HAND_DXF)
    loops = []
    for e in d.modelspace():
        try:
            p = EP.make_path(e)
        except Exception:
            continue
        for sp in p.sub_paths():
            pts = [(v.x, v.y) for v in sp.flattening(0.0005)]
            if len(pts) > 3 and math.dist(pts[0], pts[-1]) < 0.05:
                g = Polygon(pts)
                loops.append(g if g.is_valid else g.buffer(0))
    loops.sort(key=lambda g: -g.area)
    parts = []
    for g in loops:
        for pr in parts:
            if pr[0].contains(g.representative_point()):
                pr[1].append(g)
                break
        else:
            parts.append([g, []])
    return parts


def circle_centre(outer, r=75.0):
    import numpy as np
    o = np.array(outer.exterior.coords)

    def fit(pts):
        A = np.c_[2 * pts, np.ones(len(pts))]
        b = (pts ** 2).sum(1)
        c = np.linalg.lstsq(A, b, rcond=None)[0]
        return c[:2]
    c = fit(o)
    for _ in range(6):
        sel = o[np.abs(np.linalg.norm(o - c, axis=1) - r) < 1.0]
        c = fit(sel)
    return c


def is_round(h):
    r = math.sqrt(h.area / math.pi)
    return abs(h.length - 2 * math.pi * r) / h.length < 0.01, r


def to_part(pid, outer, holes, c, note):
    from shapely import affinity
    sh = lambda g: affinity.translate(g, -c[0], -c[1])
    p = M.Part(pid, sh(outer), 1, note)
    p.hand = []                                   # the hand-drawn cuts, as shapes (for removal)
    for h in holes:
        h = sh(h)
        rnd, r = is_round(h)
        p.hand.append(("round", (h.centroid.x, h.centroid.y, round(2 * r, 2))) if rnd else ("cut", h))
    return p


def rect_dims(h):
    mr = h.minimum_rotated_rectangle
    xs = list(mr.exterior.coords)
    return sorted((math.dist(xs[0], xs[1]), math.dist(xs[1], xs[2])))


def finish(p, new_cuts, new_holes, drop=lambda kind, g: False):
    """Apply: drop hand cuts that clash with new ones (or match `drop`), then cut everything."""
    new = unary_union(list(new_cuts) + [M.circ(x, y, d) for x, y, d in new_holes]) if (new_cuts or new_holes) else None
    removed = []
    for kind, g in p.hand:
        shape = M.circ(*g) if kind == "round" else g
        if drop(kind, shape) or (new is not None and shape.distance(new) < KEEP):
            removed.append(shape)
            continue
        if kind == "round":
            p.hole(*g)
        else:
            p.cut(g)
    for s in new_cuts:
        p.cut(s)
    for h in new_holes:
        p.hole(*h)
    p.removed, p.added = removed, list(new_cuts) + [M.circ(x, y, d) for x, y, d in new_holes]
    return p


# ------------------------------------------------------------------ the three decks
def build():
    parts = hand_parts()
    decks = [pr for pr in parts if pr[0].area > 12000]
    base = [pr for pr in decks if pr[0].bounds[2] - pr[0].bounds[0] < 145][0]
    circles = [pr for pr in decks if pr is not base]
    cb = circle_centre(base[0])
    B = to_part("H3_BASE", base[0], base[1], cb, "hand base H3, sensors moved to the firmware positions")
    # the mid deck (H1) has the base's 4 rod holes (+-27, ~+-49); the top (H2) does not
    rods = [(-27.0, 50.0), (27.0, 51.0), (-27.0, -48.0), (27.0, -47.0)]

    def score(pr):
        c = circle_centre(pr[0])
        pp = to_part("x", pr[0], pr[1], c, "")
        rh = [g for k, g in pp.hand if k == "round"]
        return sum(min(math.dist((x, y), r) for x, y, _ in rh) < 1.5 for r in rods), c, pp
    sc = sorted((score(pr) for pr in circles), key=lambda t: -t[0])
    MID, TOP = sc[0][2], sc[1][2]
    MID.pid, MID.note = "H1_MID", "hand mid deck H1 + back-ToF notch"
    TOP.pid, TOP.note = "H2_TOP", "hand top deck H2 + sonar, camera mast and back-ToF hanger slots"

    # BASE: hand ToF tab slots out, firmware stands in
    M.HAND = tuple(M.TOF)                                    # every base ToF on a hand stand
    for n in M.TOF:
        M.PIN_S.setdefault(n, 1)
    tof = [s for n in M.TOF for s in M.tof_post_slots(n)]
    th, tw, ts = M.tcs_cuts()
    qtr = [M.rect(M.QTR_ROW_X - M.QTR_SLOT[1] / 2, -M.QTR_SLOT[0] / 2, M.QTR_ROW_X + M.QTR_SLOT[1] / 2, M.QTR_SLOT[0] / 2)]
    qtr += [M.slot2d(45.0, s * 34.9, 4.0, 2.4, 90) for s in (1, -1)]
    old_tof = lambda kind, g: kind == "cut" and all(abs(a - b) < 0.2 for a, b in zip(rect_dims(g), (3.0, 4.0)))
    finish(B, tof + [tw] + list(ts) + qtr, [(x, y, M.M3) for x, y in th], old_tof)

    # MID: back-ToF notch
    finish(MID, [M.rect(-80.0, -14.0, -45.0, 6.0)], [])

    # TOP: the v4.6 top deck's sonar, mast and back-ToF cuts
    t46 = M.top_deck()
    fx0, fx1, fy0, fy1 = M.FOOT
    zone = unary_union([
        unary_union([M.local_rect(x, y, a, M.US_PLATE_U[0] - 2, M.US_PLATE_U[1] + 2, -27, 27) for x, y, a in M.US.values()]),
        M.rect(M.CAM_X + fx0 - 1, fy0 - 1, M.CAM_X + fx1 + 1, fy1 + 1),          # mast foot slots
        M.slot2d(M.TILT_SLOT[0], M.TILT_SLOT[1], 10.0, 4.0, 90).buffer(0.5),
        M.rect(M.BT_X[0] - 1, -20, M.BT_X[1] + 1, 20)])                          # back-ToF hanger tabs
    cuts = [Polygon(r) for r in (t46.body.interiors if isinstance(t46.body, Polygon) else []) if zone.intersects(Polygon(r))]
    holes = [h for h in t46.holes if zone.contains(Point(h[0], h[1])) or math.dist(h[:2], (44.0, 10.0)) < 0.1
             or math.dist(h[:2], (44.0, -10.0)) < 0.1]
    finish(TOP, cuts, holes)
    return B, MID, TOP


def report(decks):
    lines = []
    for p in decks:
        lines.append("%s: %d cuts added, %d hand-drawn cuts removed" % (p.pid, len(p.added), len(p.removed)))
        for r in p.removed:
            b = r.bounds
            lines.append("    removed: %.1f x %.1f at (%.1f, %.1f)" % (b[2] - b[0], b[3] - b[1], (b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
        s = p.solid()
        n = len(s.geoms) if isinstance(s, MultiPolygon) else 1
        lines.append("    %s" % ("one piece" if n == 1 else "WARNING: %d pieces - a cut opens into the edge" % n))
    return "\n".join(lines)


def write(decks, path):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for n, c in (("CUT", 1), ("NOTES", 3)):
        doc.layers.add(n, color=c)
    msp = doc.modelspace()
    for k, p in enumerate(decks):
        ox = k * 160.0 + 80.0
        g = p.body
        for gg in (g.geoms if isinstance(g, MultiPolygon) else [g]):
            for ring in [gg.exterior] + list(gg.interiors):
                msp.add_lwpolyline([(x + ox, y + 80) for x, y in ring.coords[:-1]], close=True, dxfattribs={"layer": "CUT"})
        for x, y, d in p.holes:
            msp.add_circle((x + ox, y + 80), d / 2, dxfattribs={"layer": "CUT"})
        msp.add_text(p.pid, height=4, dxfattribs={"layer": "NOTES", "insert": (ox - 15, 162)})
        sd = ezdxf.new("R2010", setup=True)
        sd.units = ezdxf.units.MM
        sd.layers.add("CUT", color=1)
        sm = sd.modelspace()
        for gg in (g.geoms if isinstance(g, MultiPolygon) else [g]):
            for ring in [gg.exterior] + list(gg.interiors):
                sm.add_lwpolyline(list(ring.coords[:-1]), close=True, dxfattribs={"layer": "CUT"})
        for x, y, d in p.holes:
            sm.add_circle((x, y), d / 2, dxfattribs={"layer": "CUT"})
        sd.saveas(os.path.join(HERE, "%s.dxf" % p.pid))
    doc.saveas(path)


def preview(decks, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(21, 7.6))
    for ax, p in zip(axs, decks):
        s = p.solid()
        for gg in (s.geoms if isinstance(s, MultiPolygon) else [s]):
            ax.fill(*gg.exterior.xy, fc="#e8ecf4", ec="k", lw=0.7)
            for r in gg.interiors:
                ax.fill(*r.xy, fc="white", ec="k", lw=0.5)
        for r in p.removed:
            ax.plot(*r.exterior.xy, color="#999", lw=0.8, ls="--")
        for a in p.added:
            ax.fill(*a.exterior.xy, fc="#2a2", ec="#060", lw=0.6, alpha=0.8)
        if p.pid.startswith("H3"):
            for n, (x, y, z, a) in M.TOF.items():
                ax.annotate("", (x + 8 * math.cos(a), y + 8 * math.sin(a)), (x, y), arrowprops=dict(arrowstyle="->", color="r"))
                ax.text(x - 6 * math.cos(a), y - 6 * math.sin(a), n.replace("tof_", ""), color="r", fontsize=7, ha="center")
            ax.plot(*M.TCS_C, "m+")
        ax.set_title("%s  (green = new, dashed grey = hand cut removed)" % p.pid, fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlim(-82, 82)
        ax.set_ylim(-82, 82)
        ax.grid(alpha=0.25)
        ax.text(60, -78, "FRONT +x ->", fontsize=8)
    plt.tight_layout()
    plt.savefig(path, dpi=110)


if __name__ == "__main__":
    decks = build()
    rep = report(decks)
    print(rep)
    open(os.path.join(HERE, "report.txt"), "w").write(rep + "\n")
    write(decks, os.path.join(HERE, "hand_decks_firmware_positions.dxf"))
    preview(decks, os.path.join(HERE, "hand_decks_firmware_positions.png"))
