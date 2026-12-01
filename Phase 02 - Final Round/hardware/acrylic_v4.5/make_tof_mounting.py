"""make_tof_mounting.py - v4.5c: how a VL53L0/1XV2 (25 x 10 mm, 6 pins along one 25 mm edge, sensor at the centre)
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
# ---- P40 front view (board standing, pin edge on the -l side for s = +1; flip the upright for s = -1)
p, h = M.tof_upright(40.0, "P40", 1)
ax = axs[0]
poly(ax, p.body, fc="#cfe8ff", ec="#1f62a8", lw=1.2)
ax.add_patch(mp.Rectangle((-5, h - 25), 10, 25, fc="#6a3d9a", alpha=0.55, ec="k"))
ax.add_patch(mp.Rectangle((-5, h - 12.5 - 7.62), 2.55, 15.24, fc="#111", alpha=0.8))
for k in range(6):
    ax.add_patch(mp.Circle((-3.73, h - 12.5 - 6.35 + k * 2.54), 0.45, fc="#d4af37"))
ax.add_patch(mp.Rectangle((-1.6, h - 12.5 - 1.2), 3.2, 2.4, fc="k"))
ax.annotate("sensor\n(board centre,\n40 mm above floor)", (0, h - 12.5), (8, h - 6), fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.annotate("6 pins: header soldered\non the BACK, pins point\ninto the robot beside\nthe upright", (-3.7, h - 20),
            (-17, h - 33), fontsize=7, arrowprops=dict(arrowstyle="->"))
ax.set_title("P40 (4 side sensors)\nfront view, board STANDING, glued", fontsize=9)
# ---- P40 side view
ax = axs[1]
ax.add_patch(mp.Rectangle((0, 0), 3, h, fc="#cfe8ff", ec="#1f62a8"))
ax.add_patch(mp.Rectangle((-1.6, h - 25), 1.6, 25, fc="#6a3d9a", alpha=0.6, ec="k"))
ax.add_patch(mp.Rectangle((0, h - 12.5 - 7.62), 2.5, 15.24, fc="#111"))
ax.add_patch(mp.Rectangle((2.5, h - 12.5 - 7.7), 14, 15.4, fc="#444", alpha=0.6))
ax.text(9.5, h - 12.5, "Dupont\nplugs", color="w", ha="center", va="center", fontsize=7)
ax.plot([-8, 20], [0, 0], "k", lw=2)
ax.text(-7, 1, "base", fontsize=7)
ax.text(-8, h + 2, "outside | inside", fontsize=7)
ax.set_title("P40 side view\n(header strip beside the upright)", fontsize=9)
# ---- P58 front view (board sideways)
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
fig.suptitle("GuardianBot v4.5c - VL53L0/1XV2 ToF mounting (25 x 10 mm board, 6 pins along a 25 mm edge, sensor at the centre). "
             "Back sensor: sideways like P58, on the BTH hanger, pins under the hanger, sensor 81 mm.", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "tof_mounting.png"), dpi=130)
print("tof_mounting.png written")
