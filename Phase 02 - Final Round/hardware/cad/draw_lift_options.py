"""Concept sketch of 3 gripper-lift options -> docs/images/gripper_lift_options.png (side views, not to scale)."""
import os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "images", "gripper_lift_options.png")
fig, axs = plt.subplots(1, 3, figsize=(15, 4.4))
def base(ax, title):
    ax.set_xlim(-10, 150); ax.set_ylim(-12, 78); ax.set_aspect("equal"); ax.axis("off")
    ax.plot([-10, 150], [0, 0], color="#888", lw=2)                       # floor
    ax.add_patch(Rectangle((60, 8), 85, 10, fc="#ccc", ec="k"))            # base deck
    ax.add_patch(Rectangle((60, 40), 85, 5, fc="#ccc", ec="k"))            # top deck
    for x in (85, 125): ax.add_patch(Circle((x, 10), 10, fc="#444"))       # wheels
    ax.text(102, 28, "robot\n(front →)", ha="center", va="center", fontsize=9)
    ax.set_title(title, fontsize=13, weight="bold")
def servo(ax, x, y): ax.add_patch(Rectangle((x - 6, y - 5), 12, 10, fc="#1f77b4", ec="k")); ax.text(x, y - 9, "servo", ha="center", fontsize=8, color="#1f77b4")
def piece(ax, x, y, ang=0, col="#2ca02c", alpha=1):
    ax.add_patch(Rectangle((x, y), 25, 25, angle=ang, fc=col, ec="k", alpha=alpha)); 
def arrow(ax, a, b): ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=18, color="#d62728", lw=2.5))
# A parallelogram
ax = axs[0]; base(ax, "A. Parallelogram lift (recommended)")
piece(ax, 18, 1, alpha=.25); piece(ax, 18, 33)
for y0, y1 in ((22, 52), (34, 64)): ax.plot([60, 43], [y0, y1], "k", lw=3); ax.plot([60, 43], [y0, y1], "o", color="k")
ax.plot([43, 43], [45, 70], color="#ff7f0e", lw=4); ax.text(14, 62, "arms", fontsize=8, color="#ff7f0e")
servo(ax, 66, 28); arrow(ax, (30, 4), (30, 30))
ax.text(70, -10, "lifts 25–35 mm, piece stays level", ha="center", fontsize=10)
# B pivot
ax = axs[1]; base(ax, "B. Single pivot arm")
piece(ax, 18, 1, alpha=.25); piece(ax, 22, 28, ang=-20)
ax.plot([60, 40], [28, 50], "k", lw=3); ax.plot(60, 28, "o", color="k"); servo(ax, 66, 28)
ax.add_patch(FancyArrowPatch((28, 6), (30, 36), connectionstyle="arc3,rad=-0.4", arrowstyle="-|>", mutation_scale=18, color="#d62728", lw=2.5))
ax.text(70, -10, "lifts ~30 mm, piece tilts (cylinder may slip)", ha="center", fontsize=10)
# C scoop
ax = axs[2]; base(ax, "C. Scoop floor")
ax.add_patch(Polygon([(60, 6), (18, 1), (18, 4), (60, 9)], fc="#9467bd", ec="k", alpha=.25))
ax.add_patch(Polygon([(60, 6), (16, 13), (16, 16), (60, 9)], fc="#9467bd", ec="k"))
piece(ax, 20, 15, ang=9); ax.plot(60, 7.5, "o", color="k"); servo(ax, 66, 28)
ax.plot([66, 60], [23, 9], "k--", lw=1.5); arrow(ax, (12, 2), (12, 14))
ax.text(10, 50, "hinged plate\nunder the piece", fontsize=8, color="#9467bd")
ax.text(70, -10, "lifts 5–10 mm only, smallest change", ha="center", fontsize=10)
fig.suptitle("GuardianBot v4.2 – gripper lift options (side view, rear pocket on the left, not to scale)", fontsize=14, weight="bold")
fig.tight_layout(); fig.savefig(OUT, dpi=100); print("written", os.path.normpath(OUT))

# ======================= Option A, 4 views (mm, roughly to scale, from guardianbot_geometry.py)
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guardianbot_geometry import R_BODY, POCKET_X, POCKET_IN_HW, MID_Z0, TOP_Z0, BASE_Z0, BASE_Z1, WHEEL_R, SERVO_TOP_HOLES
R, PX, PHW, MZ, TZ = R_BODY * 1e3, POCKET_X * 1e3, POCKET_IN_HW * 1e3, MID_Z0 * 1e3, TOP_Z0 * 1e3
SX, SY = SERVO_TOP_HOLES[0][0] * 1e3, SERVO_TOP_HOLES[0][1] * 1e3
LIFT, CUBE, LINK = 12.0, 50.0, 30.0
OUT2 = OUT.replace("gripper_lift_options", "gripper_lift_A_views")
fig, axs = plt.subplots(2, 2, figsize=(14, 11))
GRY, BLU, ORG, GRN, RED, PUR = "#ccc", "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"

def side(ax, up, title):
    dz = LIFT if up else 0.0
    ax.set_xlim(-95, 80); ax.set_ylim(-8, 118); ax.set_aspect("equal"); ax.grid(alpha=.25)
    ax.set_title(title, weight="bold"); ax.set_xlabel("x mm (rear ←  → front)"); ax.set_ylabel("z mm")
    ax.plot([-95, 80], [0, 0], color="#888", lw=2)
    ax.add_patch(Rectangle((PX, BASE_Z0 * 1e3), R - PX, 3, fc=GRY, ec="k"))           # base (notched at the pocket)
    ax.add_patch(Rectangle((-R, MZ), 2 * R, 1.6, fc="#7a7", ec="k"))                     # PCB mid deck
    ax.add_patch(Rectangle((-R, TZ), 2 * R, 3, fc=GRY, ec="k"))                          # top deck
    ax.add_patch(Circle((0, WHEEL_R * 1e3), WHEEL_R * 1e3, fc="#444", alpha=.6))
    ax.text(30, 88, "top deck", fontsize=8); ax.text(30, 74, "PCB mid deck", fontsize=8)
    # fixed link brackets hang from the mid deck at the pocket back wall
    ax.add_patch(Rectangle((PX - 2, 26), 5, MZ - 26, fc="#bbb", ec="k"))
    pz = (30.0, 50.0)                                                                    # fixed pivots
    cx = SX                                                                              # carrier pivots above the servo line
    for z in pz:
        import math
        a = math.asin((dz - 0.0) / LINK) if up else 0.0
        x2, z2 = PX - LINK * math.cos(a), z + LINK * math.sin(a)
        ax.plot([PX, x2], [z, z2], "k", lw=4, solid_capstyle="round"); ax.plot([PX, x2], [z, z2], "o", color="w", mec="k")
    xc = PX - LINK * math.cos(math.asin(dz / LINK)) if up else PX - LINK
    # carrier (orange) with the M0170 servo (blue) and the arm (orange) down to the piece
    ax.add_patch(Rectangle((xc - 15.5 - CUBE / 2, dz), CUBE, CUBE, fc=GRN, ec="k", alpha=.55))
    ax.add_patch(Rectangle((xc - 31, 26 + dz), 31, 31, fc="none", ec=ORG, lw=3))
    ax.add_patch(Rectangle((xc - 29, 28 + dz), 27, 27, fc=BLU, ec="k", alpha=.8)); ax.text(xc - 15.5, 41 + dz, "M0170\n(beside\nthe piece)", fontsize=7, color="w", ha="center", va="center")
    ax.text(xc - 15.5, 12 + dz, "50 mm piece", ha="center", fontsize=8, color="w")
    # lift servo on the bracket drives the lower link
    ax.add_patch(Rectangle((PX + 3, 36), 12, 23, fc=PUR, ec="k")); ax.text(PX + 9, 47.5, "lift\nservo", fontsize=7, color="w", ha="center", va="center")
    if up:
        ax.annotate("", (xc - 15.5 - 30, LIFT), (xc - 15.5 - 30, 0), arrowprops=dict(arrowstyle="<->", color=RED, lw=2))
        ax.text(xc - 15.5 - 33, LIFT / 2, f"{LIFT:.0f} mm", color=RED, ha="right", va="center", weight="bold")
        ax.annotate("", (xc - 15.5 - 30, MZ), (xc - 15.5 - 30, CUBE + LIFT), arrowprops=dict(arrowstyle="<->", color=PUR, lw=1.5))
        ax.text(xc - 15.5 - 33, (MZ + CUBE + LIFT) / 2, "gap to\ndeck", color=PUR, ha="right", va="center", fontsize=8)
    else:
        ax.text(PX - LINK / 2 - 8, 62, f"links {LINK:.0f} mm, pivots 20 mm apart", fontsize=8, ha="center")

side(axs[0, 0], False, "1  Side – down (open, grab at floor level)")
side(axs[0, 1], True, f"2  Side – up (gripped, lifted {LIFT:.0f} mm)")

# 3 top view
ax = axs[1, 0]; ax.set_xlim(-90, 90); ax.set_ylim(-90, 90); ax.set_aspect("equal"); ax.grid(alpha=.25)
ax.set_title("3  Top view (top deck removed)", weight="bold"); ax.set_xlabel("x mm"); ax.set_ylabel("y mm")
ax.add_patch(Circle((0, 0), R, fc="#eee", ec="k", lw=2)); ax.text(0, -R - 7, "150 mm body circle", ha="center", fontsize=8)
ax.add_patch(Rectangle((-R - 2, -PHW), R + 2 + PX, 2 * PHW, fc="white", ec="k", ls="--")); ax.text(-40, -PHW + 3, "55 mm pocket", fontsize=8, ha="center")
ax.add_patch(Rectangle((PX - LINK - 31, -PHW - 16), 31, 2 * PHW + 32, fc="none", ec=ORG, lw=3)); ax.text(-60, -60, "carrier frame (orange)", fontsize=8, color=ORG, ha="center")
for s in (1, -1):
    ax.add_patch(Rectangle((PX - LINK - 29, s * (PHW + 7.5) - 6.5), 27, 13, fc=BLU, ec="k"))
    ax.plot([PX - LINK - 15, PX - LINK - 15], [s * (PHW + 1), s * (CUBE / 2)], color=ORG, lw=3)
    ax.plot([PX, PX - LINK], [s * (PHW + 12), s * (PHW + 12)], "k", lw=4)
ax.add_patch(Rectangle((PX - LINK - 15 - CUBE / 2, -CUBE / 2), CUBE, CUBE, fc=GRN, alpha=.5, ec="k"))
ax.text(PX - LINK / 2, PHW + 16, "links", fontsize=8, ha="center")
ax.add_patch(Rectangle((PX + 2, -8), 12, 16, fc=PUR, ec="k")); ax.text(PX + 16, 0, "lift servo", fontsize=8, va="center")
ax.text(5, 50, "front →", fontsize=10)

# 4 rear view
ax = axs[1, 1]; ax.set_xlim(-90, 90); ax.set_ylim(-8, 118); ax.set_aspect("equal"); ax.grid(alpha=.25)
ax.set_title("4  Rear view (looking into the pocket, lifted)", weight="bold"); ax.set_xlabel("y mm"); ax.set_ylabel("z mm")
ax.plot([-90, 90], [0, 0], color="#888", lw=2)
ax.add_patch(Rectangle((-R, MZ), 2 * R, 1.6, fc="#7a7", ec="k")); ax.add_patch(Rectangle((-R, TZ), 2 * R, 3, fc=GRY, ec="k"))
for s in (1, -1):
    ax.add_patch(Rectangle((s * PHW - (3 if s > 0 else 0), BASE_Z0 * 1e3), 3 * s if s > 0 else -3, 0, fc="k"))
    ax.add_patch(Rectangle((s * (PHW + 12) - 3, 30 + LIFT - 2), 6, 24, fc="k"))                     # link pair (end on)
    ax.add_patch(Rectangle((s * (PHW + 7.5) - 6.5, 28 + LIFT), 13, 27, fc=BLU, ec="k"))
    ax.add_patch(Circle((s * (WHEEL_R * 1e3 + 40), WHEEL_R * 1e3), WHEEL_R * 1e3, fc="#444", alpha=.5))
ax.add_patch(Rectangle((-PHW - 16, 54 + LIFT), 2 * PHW + 32, 3, fc=ORG, ec="k"))
for s in (1, -1): ax.plot([s * (PHW + 1), s * (CUBE / 2)], [30 + LIFT, 30 + LIFT], color=ORG, lw=4)
ax.add_patch(Rectangle((-CUBE / 2, LIFT), CUBE, CUBE, fc=GRN, ec="k", alpha=.85))
ax.plot([-PHW, -PHW], [0, MZ], "k--", lw=1); ax.plot([PHW, PHW], [0, MZ], "k--", lw=1); ax.text(0, MZ - 5.5, "55 mm pocket", ha="center", fontsize=8)

fig.suptitle("Option A – parallelogram lift, first-guess sizes\n"
             f"Limit: the PCB mid deck is at {MZ:.0f} mm, so a 50 mm piece can rise only ~{LIFT:.0f} mm under it. "
             "For ~30 mm the mid deck needs a rear notch over the pocket.", fontsize=12, weight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(OUT2, dpi=95); print("written", os.path.normpath(OUT2))
