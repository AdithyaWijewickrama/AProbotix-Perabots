"""make_tof_mounting.py - v4.6 (S40 hand-drawn stands; v4.5c P58): how a VL53L0/1XV2 (25 x 10 mm, 6 pins along one 25 mm edge, sensor at the centre)
goes on its acrylic upright. Draws P40 (board standing, pins beside the upright) and P58 (board sideways, pins through
the window), front view (from outside the robot) and side view. Writes tof_mounting.png."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp
import make_full_acrylic as M

HERE = os.path.dirname(os.path.abspath(__file__))


def poly(ax, g, **kw):
    for gg in (g.geoms if hasattr(g, "geoms") else [g]):
        ax.add_patch(mp.Polygon(list(gg.exterior.coords), closed=True, **kw))
        for r in gg.interiors:
            ax.add_patch(mp.Polygon(list(r.coords), closed=True, fc="white", ec=kw.get("ec", "k"), lw=kw.get("lw", 1)))


fig, axs = plt.subplots(1, 4, figsize=(16, 6.2), gridspec_kw={"width_ratios": [1, 0.8, 1.6, 0.8]})
# ---- v4.6: S40 front view: the hand-drawn stand, board screwed on (2 x M3), pins through the open notch
body, holes = M.hand_stand_poly(40.0 - M.BASE_TOP)
ax = axs[0]
poly(ax, body, fc="#cfe8ff", ec="#1f62a8", lw=1)
for x, y in holes:
    ax.add_patch(mp.Circle((x, y), M.HS_HOLE_D / 2, fc="white", ec="#1f62a8", lw=0.8))
hc = holes[0][1] + 10.0
ax.add_patch(mp.Rectangle((M.HS_HOLE_X - 5, hc - 12.5), 10, 25, fc="#6a3d9a", alpha=0.45, ec="k"))
for k in range(6):
    ax.add_patch(mp.Circle((M.HS_HOLE_X + 3.73, hc - 6.35 + k * 2.54), 0.45, fc="#d4af37"))
ax.add_patch(mp.Rectangle((M.HS_HOLE_X - 1.2, hc - 1.6), 2.4, 3.2, fc="k"))
ax.plot([-3, 18], [M.HS_TAB_H, M.HS_TAB_H], "k", lw=2)
ax.annotate("2 tabs 4 x 4 into\n4.0 x 3.0 base slots", (3.4, 2), (10, -3), fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.annotate("pins through the open notch,\nplugs behind the stand", (M.HS_HOLE_X + 3.73, hc), (10, hc + 14), fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.annotate("sensor 40 mm\nabove the floor", (M.HS_HOLE_X, hc), (-9, hc + 16), fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.set_title("S40 (4 side sensors) - hand-drawn stand, as drawn\nfront view, board STANDING, 2 x M3 (holes 20 mm apart)", fontsize=9)
# ---- S40 side view
ax = axs[1]
top = body.bounds[3]
ax.add_patch(mp.Rectangle((0, 0), 3, top, fc="#cfe8ff", ec="#1f62a8"))
ax.add_patch(mp.Rectangle((-1.6, hc - 12.5), 1.6, 25, fc="#6a3d9a", alpha=0.6, ec="k"))
ax.add_patch(mp.Rectangle((0, hc - 7.7), 3, 15.4, fc="#111"))
ax.add_patch(mp.Rectangle((3, hc - 7.7), 14, 15.4, fc="#444", alpha=0.6))
ax.text(10, hc + 10, "Dupont plugs", ha="center", fontsize=7)
ax.plot([-8, 20], [M.HS_TAB_H, M.HS_TAB_H], "k", lw=2)
ax.set_title("S40 side view\n(header through the notch)", fontsize=9)
p, h = M.tof_upright_land(58.0, "P58", 1)
ax = axs[2]
poly(ax, p.body, fc="#cfe8ff", ec="#1f62a8", lw=1.2)
yb = h - 10
ax.add_patch(mp.Rectangle((-12.5, yb), 25, 10, fc="#6a3d9a", alpha=0.55, ec="k"))
for k in range(6):
    ax.add_patch(mp.Circle((-6.35 + k * 2.54, yb + 1.27), 0.45, fc="#d4af37"))
ax.add_patch(mp.Rectangle((-1.6, yb + 5 - 1.2), 3.2, 2.4, fc="k"))
for xx in (-10, 10):
    ax.add_patch(mp.Circle((xx, yb + 5), 1.5, fc="white", ec="k", lw=0.6))
ax.annotate("window 16 x 3.35: the header strip\nsits in it, pins point into the robot", (0, yb + 1.3), (-13, yb - 18),
            fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.annotate("sensor 58 mm\nabove the floor", (0, yb + 5), (6, yb + 14), fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.annotate("notches clear the\ncaster / rod nuts", (11, 2), (16, 14), fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.set_title("P58 (front, front-left, front-right)\nfront view, board SIDEWAYS, glued (M3 holes unused)", fontsize=9)
# ---- P58 side view
ax = axs[3]
ax.add_patch(mp.Rectangle((0, 0), 3, yb - 0.25, fc="#cfe8ff", ec="#1f62a8"))
ax.add_patch(mp.Rectangle((0, yb + 3.1), 3, h - yb - 3.1, fc="#cfe8ff", ec="#1f62a8"))
ax.add_patch(mp.Rectangle((-1.6, yb), 1.6, 10, fc="#6a3d9a", alpha=0.6, ec="k"))
ax.add_patch(mp.Rectangle((0, yb), 2.5, 2.55, fc="#111"))
ax.add_patch(mp.Rectangle((2.5, yb), 14, 2.6, fc="#444", alpha=0.6))
ax.text(9.5, yb - 3, "Dupont plugs", ha="center", fontsize=7)
ax.plot([-8, 20], [0, 0], "k", lw=2)
ax.set_title("P58 side view\n(strip through the window)", fontsize=9)
for ax in axs:
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.margins(0.15)
    ax.tick_params(labelsize=6)
fig.suptitle("GuardianBot v4.6 - VL53L0/1XV2 ToF mounting (25 x 10 mm board, 6 pins along a 25 mm edge, sensor at the centre). "
             "Back sensor: upright on SBK (the same hand-drawn stand, hanging from the top deck), sensor 81 mm.", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "tof_mounting.png"), dpi=130)
print("tof_mounting.png written")
