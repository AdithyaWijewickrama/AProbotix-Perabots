"""
draw_claw.py - drawings of the v4.3 claw + lift in the robot (mm, to scale):
  ../../docs/images/claw_v43_views.png  side down/open, side up/closed, top, rear
  ../../docs/images/claw_v43_iso_*.png  3-D view of the printed parts + servos in the robot outline
It is a drawing, not a physics simulation: the parts are placed at a lift height and jaw angle and drawn.
  python draw_claw.py --show [lift_mm jaw_deg]   opens a window you can rotate with the mouse
  python draw_claw.py --step                     also writes assembly STEP files (FreeCAD / Fusion / 3dviewer.net)
Uses the same prisms as claw_check.py (side/top/rear) and the CadQuery parts (3-D).
"""
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claw_geometry as G
import claw_check as C
import claw_acrylic as A
from shapely import affinity

VERT = ("fin", "holder", "ledge")          # vertical plates: drawn from their real outline, not the check slices


def vertical_outlines(h, a, view):
    """[(colour, [(u, v)...])] of the vertical plates in a side ('xz') or rear ('yz') view."""
    out = []
    for p in A.parts():
        if p.plane == "xy":
            continue
        for c in range(p.qty):
            off, shp = A.placed(p, c)
            dz = h if p.group != "fixed" else 0.0
            if p.plane == "xz":
                if view == "xz":
                    g = shp
                    if p.group.startswith("jaw"):          # turned jaw: x shrinks by cos(a) about the pivot (side view)
                        side = p.group[4:]
                        pv = G.PIVOTS[side]
                        g = affinity.scale(shp, math.cos(math.radians(a)), 1, origin=(pv[0], 0))
                    out.append((colour(p.name), [(x, z + dz) for x, z in g.exterior.coords]))
                else:
                    x0, z0, x1, z1 = shp.bounds
                    out.append((colour(p.name), [(off, z0 + dz), (off + G.T, z0 + dz), (off + G.T, z1 + dz), (off, z1 + dz)]))
            else:   # yz
                if view == "yz":
                    out.append((colour(p.name), [(y, z + dz) for y, z in shp.exterior.coords]))
                else:
                    y0, z0, y1, z1 = shp.bounds
                    out.append((colour(p.name), [(off, z0 + dz), (off + G.T, z0 + dz), (off + G.T, z1 + dz), (off, z1 + dz)]))
    return out

IMG = os.environ.get("CLAW_IMG", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "images"))

COL = {"pad": "#222222", "arm": "#f2c200", "fin": "#f2c200", "carrier standoff": "#c8a040", "pivot standoff": "#c8a040",
       "carrier": "#ff7f0e", "ledge": "#ff7f0e", "grip SG90": "#1f77b4", "lift SG90": "#1f77b4", "rod": "#555555",
       "stop_ring": "#9467bd", "bridge": "#9467bd", "holder": "#9467bd", "horn": "#111111", "pin": "#d62728",
       "piece": "#2ca02c"}


def colour(name):
    for k, c in COL.items():
        if k in name:
            return c
    return "#bbb"


def parts(h, a, theta):
    mv = C.jaw_parts("left", a, h) + C.jaw_parts("right", a, h) + C.carrier_parts(h)
    fx = C.lift_fixed_parts(theta)
    pc = C.piece(h)
    return mv, fx, pc


def draw_side(ax, h, a, title):
    theta = G.theta_for_lift(h)
    mv, fx, pc = parts(h, a, theta)
    rob = C.robot_fixed()
    ax.set_title(title, weight="bold")
    ax.plot([-80, 80], [0, 0], color="#888", lw=2)
    for n, poly, z0, z1 in rob:
        if any(k in n for k in ("base deck", "PCB", "LiPo", "buck", "wheel +1", "N20 clamp +1", "N20 motor+encoder +1")):
            x0, _, x1, _ = poly.bounds
            ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc="#e6e6e6", ec="#999", lw=0.8, zorder=1))
            ax.text((x0 + x1) / 2, (z0 + z1) / 2, n.replace(" +1", "").replace(" (+3 mm solder/wire allowance)", ""),
                    fontsize=6.5, ha="center", va="center", color="#777", zorder=1)
    for n, poly, z0, z1 in pc + fx + mv:
        if any(k in n for k in VERT):
            continue
        x0, _, x1, _ = poly.bounds
        alpha = 0.35 if "piece" in n else 0.9
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=colour(n), ec="k", lw=0.4, alpha=alpha, zorder=3))
    for c, pts in vertical_outlines(h, a, "xz"):
        ax.add_patch(MPoly(pts, fc=c, ec="k", lw=0.5, alpha=0.9, zorder=4))
    ax.axhline(70, color="#2a7", lw=1.2); ax.text(-78, 71.5, "PCB mid deck (70)", fontsize=7, color="#2a7")
    ax.axhline(G.CLEAR_UNDER_DECK, color="#2a7", lw=0.8, ls=":")
    ax.set_xlim(-80, 60); ax.set_ylim(-4, 76); ax.set_aspect("equal"); ax.grid(alpha=.2)
    ax.set_xlabel("x mm (rear <-  -> front)"); ax.set_ylabel("z mm")


def draw_top(ax):
    ax.set_title("Top view: jaws closed on the piece (solid) and open 15 deg (dashed)", weight="bold")
    ax.add_patch(Circle((0, 0), 75, fc="#f7f7f7", ec="k", lw=1.2, zorder=0))
    rob = C.robot_fixed()
    for n, poly, z0, z1 in rob:
        if n.startswith("base deck") or n.startswith("PCB"):
            continue
        ax.add_patch(MPoly(list(poly.exterior.coords), fc="#e3e3e3", ec="#999", lw=0.6, zorder=1))
    mv, fx, pc = parts(0, 0, G.theta_for_lift(0))
    for n, poly, z0, z1 in pc:
        ax.add_patch(MPoly(list(poly.exterior.coords), fc=COL["piece"], alpha=0.3, ec="k", zorder=2))
    from shapely.ops import unary_union
    merged = {}
    for n, poly, z0, z1 in fx + mv:
        if poly.geom_type != "Polygon":
            continue
        if any(k in n for k in VERT):
            merged.setdefault(n, []).append(poly)
            continue
        ax.add_patch(MPoly(list(poly.exterior.coords), fc=colour(n), ec="k", lw=0.4, alpha=0.85, zorder=3))
    for n, polys in merged.items():
        u = unary_union([q.buffer(0.01) for q in polys])
        for g in getattr(u, "geoms", [u]):
            ax.add_patch(MPoly(list(g.exterior.coords), fc=colour(n), ec="k", lw=0.4, alpha=0.85, zorder=3))
    for side in ("left", "right"):
        fins = [poly for n, poly, z0, z1 in C.jaw_parts(side, G.JAW_OPEN_DEG, 0) if "fin" in n]
        u = unary_union([q.buffer(0.01) for q in fins])
        ax.add_patch(MPoly(list(u.exterior.coords), fc="none", ec="#b08800", lw=1.2, ls="--", zorder=4))
    ax.annotate("grip SG90 (under the plate,\nshaft = left jaw pivot)", (8, 6), (30, 60), fontsize=7.5,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("lift SG90 + holder", (14, -38), (30, -66), fontsize=7.5, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("2 x 3 mm guide rods", (14, 18.5), (35, 30), fontsize=7.5, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_xlim(-80, 80); ax.set_ylim(-80, 80); ax.set_aspect("equal"); ax.grid(alpha=.2)
    ax.set_xlabel("x mm"); ax.set_ylabel("y mm")


def draw_rear(ax, h):
    theta = G.theta_for_lift(h)
    mv, fx, pc = parts(h, 0, theta)
    ax.set_title("Rear view (looking forward into the pocket), lifted %.0f mm" % h, weight="bold")
    ax.plot([-80, 80], [0, 0], color="#888", lw=2)
    for n, poly, z0, z1 in C.robot_fixed():
        if any(k in n for k in ("wheel", "LiPo", "buck", "N20 motor")):
            _, y0, _, y1 = poly.bounds
            ax.add_patch(Rectangle((y0, z0), y1 - y0, z1 - z0, fc="#e6e6e6", ec="#999", lw=0.6, zorder=1))
    order = sorted(pc + fx + mv, key=lambda p: -p[1].bounds[0])      # far (front) parts first
    for c, pts in vertical_outlines(h, 0.0, "yz"):
        ax.add_patch(MPoly(pts, fc=c, ec="k", lw=0.5, alpha=0.9, zorder=2))
    for n, poly, z0, z1 in order:
        if any(k in n for k in VERT):
            continue
        _, y0, _, y1 = poly.bounds
        alpha = 0.45 if "piece" in n else 0.9
        ax.add_patch(Rectangle((y0, z0), y1 - y0, z1 - z0, fc=colour(n), ec="k", lw=0.4, alpha=alpha, zorder=3))
    ax.axhline(70, color="#2a7", lw=1.2)
    ax.set_xlim(-80, 80); ax.set_ylim(-4, 76); ax.set_aspect("equal"); ax.grid(alpha=.2)
    ax.set_xlabel("y mm (right <-  -> left)"); ax.set_ylabel("z mm")


def views():
    fig, axs = plt.subplots(2, 2, figsize=(16, 12))
    draw_side(axs[0, 0], 0.0, G.JAW_OPEN_DEG, "1  Side: down, jaws open (backing onto the piece)")
    draw_side(axs[0, 1], G.LIFT, 0.0, "2  Side: gripped and lifted %.0f mm" % G.LIFT)
    draw_top(axs[1, 0])
    draw_rear(axs[1, 1], G.LIFT)
    fig.suptitle("GuardianBot v4.3: acrylic geared claw (1 x SG90) + rod lift (1 x SG90), to scale - no 3-D printed parts",
                 fontsize=15, weight="bold")
    fig.tight_layout()
    os.makedirs(IMG, exist_ok=True)
    out = os.path.join(IMG, "claw_v43_views.png")
    fig.savefig(out, dpi=90)
    print("written", os.path.normpath(out))


# ---------------------------------------------------------------- 3-D view of the real parts
def posed_parts(h=0.0, a=G.JAW_OPEN_DEG):
    """[(name, solid, colour)] of the acrylic parts + bought parts in place, and grey context boxes."""
    import make_claw_parts as P
    items = P.posed_parts(h, a)
    ctx = []
    for n, poly, z0, z1 in C.robot_fixed():
        if any(k in n for k in ("LiPo", "buck", "wheel", "N20 motor")):
            x0, y0, x1, y1 = poly.bounds
            ctx.append((n.replace(" ", "_"), P.cq_box(x0, x1, y0, y1, z0, z1), "#cfcfcf"))
    return items, ctx


def iso(h=0.0, a=G.JAW_OPEN_DEG, name="claw_v43_iso.png", title="", show=False):
    import numpy as np
    import cadquery as cq
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import make_claw_parts as P

    def mesh(shape, tol=0.4):
        v, f = shape.val().tessellate(tol)
        v = np.array([(p.x, p.y, p.z) for p in v])
        return v[np.array(f)]

    def rot_about(shape, pivot, deg):
        return shape.rotate((pivot[0], pivot[1], 0), (pivot[0], pivot[1], 1), deg)

    items, ctx = posed_parts(h, a)
    items = [(shp, c, 0.35 if n == "piece_50mm" else 1.0) for n, shp, c in items]
    ctx = [(shp, c, 0.25) for n, shp, c in ctx]
    fig = plt.figure(figsize=(12, 10))
    ax = fig.add_subplot(111, projection="3d")
    for shape, c, al in ctx + items:
        tri = mesh(shape)
        pc = Poly3DCollection(tri, facecolor=c, edgecolor=(0, 0, 0, 0.08), linewidths=0.2, alpha=al)
        ax.add_collection3d(pc)
    t = np.linspace(0, 2 * np.pi, 100)
    for z in (12.5, 15.5):
        ax.plot(75 * np.cos(t), 75 * np.sin(t), z, color="#777", lw=0.8)
    ax.plot(72 * np.cos(t), 72 * np.sin(t), 70, color="#2a7", lw=0.8)
    ax.set_xlim(-75, 45); ax.set_ylim(-60, 60); ax.set_zlim(0, 80)
    ax.set_box_aspect((120, 120, 80))
    ax.view_init(elev=24, azim=-142)
    ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
    ax.set_title(title or "v4.3 claw + lift (decks hidden; grey = LiPo, bucks, motors, wheels)", weight="bold")
    out = os.path.join(IMG, name)
    fig.tight_layout(); fig.savefig(out, dpi=90)
    print("written", os.path.normpath(out))
    if show:
        plt.show()          # a window you can turn with the mouse (left-drag = rotate, right-drag = zoom)
    plt.close(fig)


if __name__ == "__main__":
    # python draw_claw.py                 -> the 3 pictures in docs/images
    # python draw_claw.py --show          -> also open the "up, closed" 3-D view in a window you can rotate
    # python draw_claw.py --show 7 5      -> window at lift 7 mm and jaws open 5 deg (lift 0..15, jaw -2..15)
    # python draw_claw.py --step          -> also write ../acrylic/claw_3d/claw_v43_assembly_*.step
    args = sys.argv[1:]
    if "--show" in args:
        nums = [float(v) for v in args[args.index("--show") + 1:] if v.replace(".", "", 1).lstrip("-").isdigit()]
        h, a = (nums + [G.LIFT, 0.0][len(nums):])[:2] if nums else (G.LIFT, 0.0)
        matplotlib.use("TkAgg", force=True)
        import matplotlib.pyplot as plt  # noqa: F811  (re-import after switching to a window backend)
        globals()["plt"] = plt
        iso(h, a, "claw_v43_iso_custom.png", "Lift %.1f mm, jaws open %.1f deg" % (h, a), show=True)
    else:
        views()
        iso(0.0, G.JAW_OPEN_DEG, "claw_v43_iso_down_open.png", "Down, jaws open: back onto the piece")
        iso(G.LIFT, 0.0, "claw_v43_iso_up_closed.png", "Gripped and lifted %.0f mm" % G.LIFT)
    if "--step" in args:
        import make_claw_parts as P
        d = os.path.join(os.environ.get("CLAW_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "acrylic")), "claw_3d")
        os.makedirs(d, exist_ok=True)
        P.export_assembly(0.0, G.JAW_OPEN_DEG, os.path.join(d, "claw_v43_assembly_down_open.step"))
        P.export_assembly(G.LIFT, 0.0, os.path.join(d, "claw_v43_assembly_up_closed.step"))
