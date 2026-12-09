"""
make_as_built.py - GuardianBot as built (user measurements 9 Dec 2026 + the cut 'Latest Cut 2 (as cut).dxf').
These are the robot's official dimensions: firmware/esp32s3_brain/config.h (non-SIL) and the test bench use them.

Writes  as_built_views.png       top view (sensor positions) + side view (heights)
        as_built_dimensions.pdf  both pictures + the calculation page
Every number is in MEASURED (team, ruler / calipers) or DERIVED (worked out below) or ASSUMED (not measured yet).
Robot frame: mm, origin = axle centre on the floor (x forward, y left, z up).
Run: python render3d.py (3-D pictures, needs pyvista + mapbox_earcut), then python make_as_built.py (views + PDF).
"""
import math
import os

import ezdxf
import matplotlib
import numpy as np
from ezdxf import path as EP
from shapely.geometry import Polygon

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DXF = os.path.join(HERE, "..", "hand drawn acrylic", "Latest Cut 2 (as cut).dxf")

# ------------------------------------------------------------------ MEASURED (team, 9 Dec 2026)
M_WHEEL_D = 44.1          # wheel diameter
M_WHEEL_EDGES = 147.0     # outer edge to outer edge of the two wheels
M_LF_X, M_LR_X = 40.0, 40.0   # left front / left back ToF: 40 from the wheel centre (axle line)
M_LEFT_PAIR = 78.0        # left front ToF to left back ToF
M_SIDE_ACROSS = 123.15    # left ToF to right ToF (front pair and back pair)
M_FRONT_DIAG = 98.0       # front-left 45 deg ToF to front-right 45 deg ToF
M_MID_TOP, M_TOP_TOP = 77.5, 128.7   # deck top surfaces above the floor
M_US_BOTTOM = 62.7        # HC-SR04 board bottom above the floor (front only, hanging in the mid-deck slot; 57 was a first guess)
M_TOF_Z = {"front": 42.55, "back": 88.0, "other": 30.1}   # ToF heights above the floor
M_TCS = (26.0, -19.0)     # colour sensor: 26 ahead, 19 to the right (user's frame: y forward, x right; both +)
M_LINE_X = 67.0           # line array 67 ahead of the axle, centred (user)
M_FRONT_TOF_X = 72.0      # front ToF 72 ahead, on the centre line (user)
M_BACK_TOF_X = -72.0      # back ToF 22 behind the rear long edge (x -50) of the mid deck's cut-out (user)
M_WEIGHT_G = 917.0        # robot weight (user)
M_TILT_ABOVE_TOP = 43.4   # tilt-servo axis above the top-deck top surface
M_TILT_TO_CAM = 31.9      # tilt axis to the camera surface
M_CAM_TO_LEFT = 83.0      # camera chip to the left-most tangent of the robot

# ------------------------------------------------------------------ ASSUMED (please check)
T = 3.0                   # acrylic thickness
A_WHEEL_W = 18.0          # wheel width (147 edges and the 54.7 notch allow at most 18.8; part list said 19)
A_SHAFT_ABOVE_BASE = 5.0  # N20 shaft centre above the base top (v4.6 design)
A_US_PCB = (45.0, 20.0, 1.6)  # HC-SR04 board, cans 16 dia x 12, centres 26 apart
A_US_CAN = (16.0, 12.0, 26.0)
A_SERVO_CUT = (38.0, 10.8)    # the top deck's 12.1 x 24.4 SG90 cut-out (tilt servo lying on its side, shaft along y)
A_PITCH_MAZE = 0.50      # rad down in the maze view (firmware CAM_PITCH; servo 108 vs level 79 = 29 deg). 31.9 holds at any angle.

# ------------------------------------------------------------------ DERIVED
R_NOM = M_WHEEL_D / 2                                   # 22.05
AXLE_Z = R_NOM
HALF_TRACK = M_WHEEL_EDGES / 2 - A_WHEEL_W / 2          # 64.5
BASE_TOP = AXLE_Z - A_SHAFT_ABOVE_BASE                  # 17.05
SIDE_Y = M_SIDE_ACROSS / 2                              # 61.575
LF_X = M_LF_X                                           # 40
LR_X = M_LF_X - M_LEFT_PAIR                             # -38  (78 apart; the 'back 40' is 2 mm off)
DIAG_Y = M_FRONT_DIAG / 2                               # 49
DIAG_X = 54.7                                           # the cut's 45 deg stand: face (54.7, 48.7) is the slot that gives y 49
FRONT = (M_FRONT_TOF_X, 0.0)                            # measured
BACK = (M_BACK_TOF_X, 0.0)                              # measured: -50 - 22
BACK_Z = M_TOF_Z["back"]                                # 88 (measured)
US_X = 56.1 + A_US_PCB[2] / 2 + A_US_CAN[1]             # board centred in the slot (x 56.1), cans 12 forward -> 68.9
US_Z = M_US_BOTTOM + A_US_PCB[1] / 2                    # 67
TILT_X = A_SERVO_CUT[0]
TILT_Z = M_TOP_TOP + M_TILT_ABOVE_TOP                   # 172.1
CAM_Y = 75.0 - M_CAM_TO_LEFT                            # -8 (left tangent = deck edge y 75)
PITCH = A_PITCH_MAZE
CAM_X = TILT_X + M_TILT_TO_CAM * math.cos(PITCH)        # 65.9
CAM_Z = TILT_Z - M_TILT_TO_CAM * math.sin(PITCH)        # 156.6
GROUND_HIT = CAM_X + CAM_Z / math.tan(PITCH)            # optical axis meets the floor

ZO = M_TOF_Z["other"]
TOF = {"front": (*FRONT, M_TOF_Z["front"], 0), "fl": (DIAG_X, DIAG_Y, ZO, 45), "fr": (DIAG_X, -DIAG_Y, ZO, -45),
       "lf": (LF_X, SIDE_Y, ZO, 90), "lr": (LR_X, SIDE_Y, ZO, 90),
       "rf": (LF_X, -SIDE_Y, ZO, -90), "rr": (LR_X, -SIDE_Y, ZO, -90), "back": (*BACK, BACK_Z, 180)}
FW = {"front": (68, 0), "fl": (50, 46), "fr": (50, -46), "lf": (30, 62), "lr": (-38, 62), "rf": (30, -62),
      "rr": (-38, -62), "back": (-66, 0)}


# ------------------------------------------------------------------ decks from the cut file
def decks():
    loops = []
    for e in ezdxf.readfile(DXF).modelspace():
        try:
            p = EP.make_path(e)
        except Exception:
            continue
        for sp in p.sub_paths():
            pts = [(v.x, v.y) for v in sp.flattening(0.01)]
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
    big = [pr for pr in parts if pr[0].area > 12000]

    def centre(g, r=75.0):
        o = np.array(g.exterior.coords)
        fit = lambda P: np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)[0][:2]
        c = fit(o)
        for _ in range(6):
            c = fit(o[np.abs(np.linalg.norm(o - c, axis=1) - r) < 1.0])
        return c
    out = {}
    for pr in big:
        c = centre(pr[0])
        rel = lambda g: np.array(g.simplify(0.05).exterior.coords) - c
        holes = [rel(h) for h in pr[1]]
        if pr[0].bounds[2] - pr[0].bounds[0] < 145:
            key = "base"
        elif any(math.dist(h.mean(0), (27.0, 50.9)) < 1.5 for h in holes):
            key = "mid"
        else:
            key = "top"
        out[key] = (rel(pr[0]), holes)
    return out


DECK_Z = {"base": BASE_TOP - T, "mid": M_MID_TOP - T, "top": M_TOP_TOP - T}
DECK_C = {"base": "#7fb8e6", "mid": "#9fd0f2", "top": "#bfe0f7"}


def box(ax, c, size, col, alpha=0.9, rot=0.0):
    cx, cy, cz = c
    sx, sy, sz = size
    a = math.radians(rot)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    pts = []
    for dz in (-sz / 2, sz / 2):
        for dx, dy in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)):
            u = R @ [dx, dy]
            pts.append((cx + u[0], cy + u[1], cz + dz))
    f = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    ax.add_collection3d(Poly3DCollection([[pts[i] for i in q] for q in f], facecolor=col, edgecolor="#333",
                                         lw=0.3, alpha=alpha))


def cyl(ax, c, r, h, axis, col, n=28, alpha=0.9):
    t = np.linspace(0, 2 * math.pi, n)
    a, b = r * np.cos(t), r * np.sin(t)
    if axis == "y":
        P0 = np.c_[c[0] + a, np.full(n, c[1] - h / 2), c[2] + b]
        P1 = np.c_[c[0] + a, np.full(n, c[1] + h / 2), c[2] + b]
    else:  # along x
        P0 = np.c_[np.full(n, c[0]), c[1] + a, c[2] + b]
        P1 = np.c_[np.full(n, c[0] + h), c[1] + a, c[2] + b]
    side = [[P0[i], P0[i + 1], P1[i + 1], P1[i]] for i in range(n - 1)]
    ax.add_collection3d(Poly3DCollection(side + [list(P0), list(P1)], facecolor=col, edgecolor="none", alpha=alpha))


def view3d(path, D):
    fig = plt.figure(figsize=(16, 12))
    ax = fig.add_subplot(111, projection="3d")
    for k, (o, holes) in D.items():
        z0 = DECK_Z[k]
        for z in (z0, z0 + T):
            ax.add_collection3d(Poly3DCollection([np.c_[o, np.full(len(o), z)]], facecolor=DECK_C[k],
                                                 edgecolor="#2a5a80", lw=0.5, alpha=0.35))
        for h in holes:
            ax.plot(h[:, 0], h[:, 1], z0 + T, color="#2a5a80", lw=0.4)
    for s in (1, -1):                                             # wheels
        cyl(ax, (0, s * HALF_TRACK, AXLE_Z), R_NOM, A_WHEEL_W, "y", "#333333")
    for rx, ry in ((27.0, 50.5), (-26.6, 49.6), (27.4, -47.3), (-26.7, -47.8)):   # base -> mid rods
        ax.plot([rx, rx], [ry, ry], [BASE_TOP, M_MID_TOP - T], color="#888", lw=1.5)
    for rx, ry in ((37, 55.5), (31.4, -61), (-25.1, -61.6), (-30.5, 61.1)):       # mid -> top standoffs
        ax.plot([rx, rx], [ry, ry], [M_MID_TOP, M_TOP_TOP - T], color="#888", lw=1.5)
    for n, (x, y, z, h) in TOF.items():                            # ToF boards (25 x 10) + beam stub
        box(ax, (x - 1.0 * math.cos(math.radians(h)), y - 1.0 * math.sin(math.radians(h)), z), (2.0, 25.0, 10.0),
            "#7b2cbf", rot=h)
        ax.plot([x, x + 25 * math.cos(math.radians(h))], [y, y + 25 * math.sin(math.radians(h))], [z, z], color="#7b2cbf", lw=1)
        ax.text(x + 30 * math.cos(math.radians(h)), y + 30 * math.sin(math.radians(h)), z, n, color="#7b2cbf", fontsize=8)
    pcb_x = US_X - A_US_CAN[1] - A_US_PCB[2] / 2                   # HC-SR04
    box(ax, (pcb_x, 0, US_Z), (A_US_PCB[2], A_US_PCB[0], A_US_PCB[1]), "#2a7de1")
    for s in (1, -1):
        cyl(ax, (pcb_x + A_US_PCB[2] / 2, s * A_US_CAN[2] / 2, US_Z), A_US_CAN[0] / 2, A_US_CAN[1], "x", "#c0c0c0")
    ax.text(US_X + 5, 0, US_Z + 12, "HC-SR04", color="#2a7de1", fontsize=8)
    box(ax, (TILT_X, CAM_Y + 14, TILT_Z - 6), (12.2, 22.7, 22.8), "#1f77b4", alpha=0.8)       # tilt SG90 (lying)
    ax.plot([TILT_X, TILT_X], [CAM_Y - 20, CAM_Y + 30], [TILT_Z, TILT_Z], "r--", lw=1)        # tilt axis
    cx, cz = CAM_X, CAM_Z                                                                    # camera board 34 x 34
    u = np.array([math.cos(PITCH), 0, -math.sin(PITCH)])
    v = np.array([math.sin(PITCH), 0, math.cos(PITCH)])
    w = np.array([0, 1, 0])
    C = np.array([cx, CAM_Y, cz])
    sq = [C - u * 2 + s1 * 17 * v + s2 * 17 * w for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ax.add_collection3d(Poly3DCollection([sq], facecolor="#2ca02c", edgecolor="#333", alpha=0.85))
    ax.plot([TILT_X, cx], [CAM_Y, CAM_Y], [TILT_Z, cz], color="#d62728", lw=1.5)
    ax.plot([cx, GROUND_HIT], [CAM_Y, CAM_Y], [cz, 0], color="#2ca02c", lw=0.8, ls=":")
    ax.text(cx + 5, CAM_Y, cz + 8, "camera (maze view, 29 deg down)", color="#2ca02c", fontsize=8)
    # dimension labels
    lab = [((0, 0, M_TOP_TOP + 3), f"top deck top {M_TOP_TOP}"), ((0, 0, M_MID_TOP + 3), f"mid deck top {M_MID_TOP}"),
           ((0, 0, BASE_TOP + 3), f"base top ~{BASE_TOP:.1f} (assumed)"),
           ((0, HALF_TRACK + 14, AXLE_Z), f"wheel D {M_WHEEL_D}, centres +-{HALF_TRACK}"),
           ((TILT_X, CAM_Y - 25, TILT_Z + 6), f"tilt axis z {TILT_Z:.1f}"),
           ((US_X, -30, US_Z - 14), f"sonar z {US_Z:.0f}, face x {US_X:.1f}")]
    for p, s in lab:
        ax.text(*p, s, fontsize=8, color="#222")
    ax.plot([0, 0], [-M_WHEEL_EDGES / 2, M_WHEEL_EDGES / 2], [0, 0], color="#d62728", lw=1)
    ax.text(0, 0, -8, f"wheel edges {M_WHEEL_EDGES}", color="#d62728", fontsize=8, ha="center")
    ax.set_xlim(-90, 110); ax.set_ylim(-100, 100); ax.set_zlim(0, 200)
    ax.set_box_aspect((200, 200, 200))
    ax.set_xlabel("x forward (mm)"); ax.set_ylabel("y left (mm)"); ax.set_zlabel("z up (mm)")
    ax.view_init(elev=22, azim=-58)
    ax.set_title("GuardianBot as built - 3-D (decks from 'Latest Cut 2 (as cut).dxf', team measurements 9 Dec 2026)",
                 fontsize=12)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    return fig


def dim(ax, p0, p1, text, off=0.0, col="#d62728", fs=8):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    nrm = np.array([-d[1], d[0]]) / (np.linalg.norm(d) or 1)
    a, b = p0 + nrm * off, p1 + nrm * off
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<->", color=col, lw=0.8))
    m = (a + b) / 2
    ax.text(m[0], m[1], text, color=col, fontsize=fs, ha="center", va="center",
            bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.85))


def views(path, D):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(22, 10), gridspec_kw=dict(width_ratios=[1, 1.1]))
    # top view: robot x up, y left -> drawing (-y, x)
    R = lambda x, y: (-y, x)
    for k in ("base", "mid", "top"):
        o, holes = D[k]
        a1.plot(-o[:, 1], o[:, 0], color={"base": "k", "mid": "#2a7de1", "top": "#999"}[k],
                lw={"base": 1.2, "mid": 0.8, "top": 0.6}[k], label=f"{k} deck")
    for s in (1, -1):
        a1.add_patch(plt.Rectangle((-s * HALF_TRACK - A_WHEEL_W / 2, -R_NOM), A_WHEEL_W, 2 * R_NOM, color="#444", alpha=0.6))
    for n, (x, y, z, h) in TOF.items():
        u, v = R(x, y)
        a1.plot(u, v, "o", color="#7b2cbf", ms=6)
        a1.annotate("", xy=R(x + 14 * math.cos(math.radians(h)), y + 14 * math.sin(math.radians(h))), xytext=(u, v),
                    arrowprops=dict(arrowstyle="->", color="#7b2cbf"))
        a1.text(u + 3, v - 6, f"{n}\n({x:.1f}, {y:.1f})", color="#7b2cbf", fontsize=7)
        fu, fv = R(*FW[n])
        a1.plot(fu, fv, "s", color="#d02020", ms=4, alpha=0.7)
    a1.plot([], [], "s", color="#d02020", ms=4, label="old firmware ToF")
    a1.plot(*R(US_X, 0), "D", color="#2a7de1", ms=6); a1.text(*R(US_X - 6, -4), f"sonar ({US_X:.1f}, 0)", color="#2a7de1", fontsize=7)
    a1.plot(*R(CAM_X, CAM_Y), "*", color="#2ca02c", ms=12); a1.text(*R(CAM_X + 5, CAM_Y - 3), f"camera ({CAM_X:.1f}, {CAM_Y:.1f})", color="#2ca02c", fontsize=7)
    a1.plot(*R(*M_TCS), "h", color="#e69138", ms=9); a1.text(*R(M_TCS[0] - 7, M_TCS[1] + 4), f"colour sensor {M_TCS}", color="#e69138", fontsize=7)
    a1.plot([R(M_LINE_X, 37.5)[0], R(M_LINE_X, -37.5)[0]], [M_LINE_X, M_LINE_X], color="#444", lw=3, alpha=0.6)
    a1.text(*R(M_LINE_X + 3, 36), f"line array x {M_LINE_X:.0f}", color="#444", fontsize=7)
    a1.plot(*R(TILT_X, CAM_Y), "x", color="#d62728", ms=8); a1.text(*R(TILT_X - 6, CAM_Y - 3), f"tilt axis x {TILT_X}", color="#d62728", fontsize=7)
    dim(a1, R(-30, M_WHEEL_EDGES / 2), R(-30, -M_WHEEL_EDGES / 2), f"wheel edges {M_WHEEL_EDGES}")
    dim(a1, R(LF_X, SIDE_Y + 14), R(LR_X, SIDE_Y + 14), f"left pair {M_LEFT_PAIR}", off=0)
    dim(a1, R(LF_X, SIDE_Y), R(LF_X, -SIDE_Y), f"across {M_SIDE_ACROSS}", off=0)
    dim(a1, R(DIAG_X, DIAG_Y), R(DIAG_X, -DIAG_Y), f"diagonals {M_FRONT_DIAG}", off=0)
    dim(a1, R(CAM_X + 12, 75), R(CAM_X + 12, CAM_Y), f"cam to left tangent {M_CAM_TO_LEFT}", off=0, col="#2ca02c")
    a1.plot(*zip(R(CAM_X + 4, 75), R(CAM_X + 16, 75)), color="#2ca02c", lw=0.6)
    a1.axhline(0, color="#ccc", lw=0.5); a1.axvline(0, color="#ccc", lw=0.5)
    a1.set_aspect("equal"); a1.set_xlim(-100, 100); a1.set_ylim(-95, 105); a1.grid(lw=0.25)
    a1.set_xlabel("-y mm (robot right ->)"); a1.set_ylabel("x mm (front ^)")
    a1.set_title("TOP VIEW - sensor faces (purple = as built, red = old firmware)", fontsize=11)
    a1.legend(loc="lower left", fontsize=8)
    # side view from the left: x right, z up
    for k in ("base", "mid", "top"):
        o, _ = D[k]
        a2.add_patch(plt.Rectangle((o[:, 0].min(), DECK_Z[k]), o[:, 0].max() - o[:, 0].min(), T, color=DECK_C[k], ec="#2a5a80"))
    a2.add_patch(plt.Circle((0, AXLE_Z), R_NOM, color="#444", alpha=0.6))
    a2.plot([-100, 120], [0, 0], color="k", lw=1)
    for n in ("front", "lf", "lr", "back"):
        x, y, z, h = TOF[n]
        a2.add_patch(plt.Rectangle((x - 2, z - 5), 2, 10, color="#7b2cbf"))
        a2.text(x, z + 7, n, color="#7b2cbf", fontsize=7, ha="center")
    pcb_x = US_X - A_US_CAN[1] - A_US_PCB[2]
    a2.add_patch(plt.Rectangle((pcb_x, M_US_BOTTOM), A_US_PCB[2], A_US_PCB[1], color="#2a7de1"))
    a2.add_patch(plt.Rectangle((pcb_x + A_US_PCB[2], US_Z - 8), A_US_CAN[1], 16, color="#c0c0c0", ec="#666"))
    a2.plot(TILT_X, TILT_Z, "o", color="#d62728")
    a2.plot([TILT_X, CAM_X], [TILT_Z, CAM_Z], color="#d62728", lw=1.5)
    u = np.array([math.sin(PITCH), math.cos(PITCH)])
    a2.plot([CAM_X - 17 * u[0], CAM_X + 17 * u[0]], [CAM_Z - 17 * u[1], CAM_Z + 17 * u[1]], color="#2ca02c", lw=4)
    a2.plot([CAM_X, CAM_X + 70 * math.cos(PITCH)], [CAM_Z, CAM_Z - 70 * math.sin(PITCH)], color="#2ca02c", ls=":")
    for z, t in ((M_TOP_TOP, f"top deck top {M_TOP_TOP}"), (M_MID_TOP, f"mid deck top {M_MID_TOP}"),
                 (TILT_Z, f"tilt axis {TILT_Z:.1f} = {M_TOP_TOP} + {M_TILT_ABOVE_TOP}"), (US_Z, f"sonar centre {US_Z:.1f} = {M_US_BOTTOM} + 10"),
                 (M_US_BOTTOM, f"sonar bottom {M_US_BOTTOM}"), (AXLE_Z, f"axle {AXLE_Z:.2f} = {M_WHEEL_D}/2"),
                 (ZO, f"side + diagonal ToFs {ZO}"), (M_TOF_Z["front"], f"front ToF {M_TOF_Z['front']}"),
                 (BACK_Z, f"back ToF {BACK_Z:.0f}"),
                 (100, "box / maze wall top 100")):
        a2.plot([-95, 115], [z, z], color="#bbb", lw=0.5, ls="--")
        a2.text(-93, z + 1, t, fontsize=7.5, color="#333")
    dim(a2, (TILT_X, TILT_Z), (CAM_X, CAM_Z), f"{M_TILT_TO_CAM}", off=6, col="#d62728")
    a2.text(CAM_X + 4, CAM_Z + 14, f"camera ({CAM_X:.1f}, z {CAM_Z:.1f}) at 0.50 rad down", color="#2ca02c", fontsize=8)
    a2.set_aspect("equal"); a2.set_xlim(-100, 120); a2.set_ylim(-5, 200); a2.grid(lw=0.25)
    a2.set_xlabel("x mm (front ->)"); a2.set_ylabel("z mm above the floor")
    a2.set_title("SIDE VIEW (from the left) - heights", fontsize=11)
    fig.tight_layout(); fig.savefig(path, dpi=110)
    return fig


CALC = [
    ("Source", "user measurements 9 Dec 2026 (the robot's official dimensions) + the cut decks; firmware config.h (non-SIL) uses them"),
    ("Wheels", ""),
    ("Nominal radius", f"44.1 / 2 = {R_NOM:.2f} mm (firmware R_WHEEL 21.5)"),
    ("Effective radius", "keep R_WHEEL 0.0215: ENC_CPR 613 was counted by hand (one wheel turn = 619 / 607) and the 1 m drive "
                         "reads ~1000 mm with 21.5, so the tyre rolls at 21.5 (0.55 mm squashed, -2.5 %)."),
    ("Wheel centres", f"147 / 2 - {A_WHEEL_W:.0f} / 2 = {HALF_TRACK:.1f} mm -> HALF_TRACK 0.0645 (was 0.062; test bench "
                      "spin-360 measured 65). Turns asked at w spun at 62 / 64.5 = 0.96 w before."),
    ("ToFs", ""),
    ("Side y", f"123.15 / 2 = {SIDE_Y:.2f} mm (was 62)"),
    ("Side x", f"front pair 40 (measured); back pair = 40 - 78 = {LR_X:.0f} (78 apart measured)"),
    ("SIDE_PAIR_DX", "0.078 (was 0.068): the wall angle atan((d_back - d_front) / DX) was 78 / 68 = 1.15 x too big "
                     "(a 5.0 deg tilt read as 5.7 deg)"),
    ("Front diagonals", f"98 / 2 = {DIAG_Y:.0f} mm -> the cut's 45 deg stand face with y 48.7 has x 54.7 -> (54.7, +-49), "
                        f"r = {math.hypot(DIAG_X, DIAG_Y):.1f} (was (50, +-46))"),
    ("Front / back", "front 72 ahead (measured), back -50 - 22 = -72 (22 behind the mid deck cut-out's rear edge), both on the "
                     "centre line (was 68 / -66)"),
    ("Heights", f"front {M_TOF_Z['front']}, back {M_TOF_Z['back']}, the other six {M_TOF_Z['other']} (measured): all under the "
                "100 mm box / wall tops"),
    ("Sonar", f"one HC-SR04 (front), board centred in the mid-deck slot (x 56.1): can faces x = 56.1 + 0.8 + 12 = {US_X:.1f}; "
              f"bottom 62.7 -> centre z = 62.7 + 20 / 2 = {US_Z:.1f}. No back sonar (the Mega sends 2500 mm for it)."),
    ("Camera", ""),
    ("Tilt axis", f"z = 128.7 + 43.4 = {TILT_Z:.1f}; x = {TILT_X:.0f} (assumed: centre of the top deck's SG90 cut-out)"),
    ("Lens (maze view)", f"0.50 rad down (servo 108, level 79); 31.9 from the axis at any angle: x = 38 + 31.9 cos 0.5 = "
                         f"{CAM_X:.1f}, z = 172.1 - 31.9 sin 0.5 = {CAM_Z:.1f}; y = 75 - 83 = {CAM_Y:.0f} (8 mm right)"),
    ("Was", "CAM_X 62, CAM_Z 152.5, TILT_PX 36, TILT_PZ 163.5, on the centre line. New CAM_Y -0.008 in the camera floor map."),
    ("Floor hit", f"optical axis reaches the floor {GROUND_HIT:.0f} mm ahead of the axle (old numbers: "
                  f"{62 + 152.5 / math.tan(0.50):.0f})"),
    ("Floor sensors", "colour sensor 26 ahead, 19 right -> (26, -19) (was 21, -1; its pin slots in the cut are at y -22); "
                      "line array 67 ahead, centred -> LINE_X 0.067 (was 0.045)"),
    ("Weight", "917 g (user)"),
    ("Decks", f"mid deck top 77.5 (v4.6 design 74.0), top deck top 128.7 (design 121.5); base top ~{BASE_TOP:.1f} (assumed)"),
    ("Not measured", "tilt axis x (38), wheel width (18), left back ToF (40 vs 78 -> -38)"),
]


def calc_page(pdf):
    fig = plt.figure(figsize=(16.5, 11.7))
    fig.text(0.04, 0.95, "GuardianBot as built - calculations (mm, robot frame: axle centre, x forward, y left, z up)",
             fontsize=14, weight="bold")
    y = 0.90
    import textwrap
    for k, v in CALC:
        if not v:
            fig.text(0.04, y, k, fontsize=12, weight="bold"); y -= 0.032; continue
        lines = textwrap.wrap(v, 130)
        fig.text(0.06, y, k, fontsize=9.5, weight="bold")
        for i, ln in enumerate(lines):
            fig.text(0.21, y - i * 0.022, ln, fontsize=9.5)
        y -= 0.022 * len(lines) + 0.012
    pdf.savefig(fig); plt.close(fig)


def image_page(pdf, png, title):
    if not os.path.exists(png):
        return
    fig = plt.figure(figsize=(16.5, 12.4))
    ax = fig.add_axes([0, 0, 1, 0.96]); ax.imshow(plt.imread(png)); ax.axis("off")
    fig.text(0.02, 0.975, title, fontsize=13, weight="bold")
    pdf.savefig(fig); plt.close(fig)


if __name__ == "__main__":
    D = decks()
    with PdfPages(os.path.join(HERE, "as_built_dimensions.pdf")) as pdf:
        # 3-D pictures come from render3d.py (pyvista); run it first. Without them, a matplotlib 3-D sketch is used.
        if os.path.exists(os.path.join(HERE, "as_built_3d.png")):
            image_page(pdf, os.path.join(HERE, "as_built_3d.png"), "3-D, front right")
            image_page(pdf, os.path.join(HERE, "as_built_3d_rear.png"), "3-D, rear left")
        else:
            f = view3d(os.path.join(HERE, "as_built_3d_sketch.png"), D); pdf.savefig(f); plt.close(f)
        f = views(os.path.join(HERE, "as_built_views.png"), D); pdf.savefig(f); plt.close(f)
        calc_page(pdf)
    for k, v in CALC:
        print(k, "-", v)
