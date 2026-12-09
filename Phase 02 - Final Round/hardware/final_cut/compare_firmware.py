"""
compare_firmware.py - the chassis as the team cut it (hand drawn acrylic/Latest Cut 2 (as cut).dxf, team 9 Dec 2026)
against the robot geometry in firmware/esp32s3_brain/config.h.

Writes chassis_vs_firmware.png and prints every number used in chassis_vs_firmware.md.
Robot frame: mm, origin = axle centre = base circle centre (the N20 bracket holes sit at x +-9 around it),
+x forward (front ToF stand), +y left. Run from this folder: python compare_firmware.py  (ezdxf, shapely, matplotlib)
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

HERE = os.path.dirname(os.path.abspath(__file__))
HAND = os.path.join(HERE, "..", "hand drawn acrylic", "Latest Cut 2 (as cut).dxf")
FACE_OUT = 4.0        # hand stand (H23): 3 mm slot, board on the outer face -> sensor face 4 mm out from the slot centre
# firmware config.h SENS[] (mm, heading deg) - edit if config.h changes
FW = {"tof_front": (68, 0, 0), "tof_fl": (50, 46, 45), "tof_fr": (50, -46, -45), "tof_lf": (30, 62, 90),
      "tof_lr": (-38, 62, 90), "tof_rf": (30, -62, -90), "tof_rr": (-38, -62, -90), "tof_back": (-66, 0, 180)}
FW_TOP = {"us_front": (75, 0), "us_back": (-75, 0), "CAM_X": (62, 0), "TILT_PX": (36, 0)}


def parts():
    loops = []
    for e in ezdxf.readfile(HAND).modelspace():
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
    out = []
    for g in loops:
        for pr in out:
            if pr[0].contains(g.representative_point()):
                pr[1].append(g)
                break
        else:
            out.append([g, []])
    return out


def centre(outer, r=75.0):
    o = np.array(outer.exterior.coords)

    def fit(pts):
        c = np.linalg.lstsq(np.c_[2 * pts, np.ones(len(pts))], (pts ** 2).sum(1), rcond=None)[0]
        return c[:2]
    c = fit(o)
    for _ in range(6):
        c = fit(o[np.abs(np.linalg.norm(o - c, axis=1) - r) < 1.0])
    return c


def decks():
    ps = [pr for pr in parts() if pr[0].area > 12000]
    base = [pr for pr in ps if pr[0].bounds[2] - pr[0].bounds[0] < 145][0]
    circ = [pr for pr in ps if pr is not base]

    def has(pr, pt):
        c = centre(pr[0])
        return any(math.dist((h.centroid.x - c[0], h.centroid.y - c[1]), pt) < 1.5 for h in pr[1])
    mid = [pr for pr in circ if has(pr, (27.0, 50.9))][0]          # the base's rod holes are on the mid deck
    top = [pr for pr in circ if pr is not mid][0]
    return base, mid, top


def stands(base):
    c = centre(base[0])   # (any deck: the 4 x 3 mm hand-stand slot pairs)
    S = []
    for h in base[1]:
        xs = list(h.minimum_rotated_rectangle.exterior.coords)
        e1, e2 = np.subtract(xs[1], xs[0]), np.subtract(xs[2], xs[1])
        l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
        if sorted((round(l1, 1), round(l2, 1))) == [3.0, 4.0]:
            t = e1 / l1 if l1 < l2 else e2 / l2
            p = np.array([h.centroid.x - c[0], h.centroid.y - c[1]])
            S.append((p, t if np.dot(t, p) > 0 else -t))
    used, out = set(), []
    for i, (p, t) in enumerate(S):
        if i in used:
            continue
        j = min((k for k in range(len(S)) if k != i and k not in used), key=lambda k: np.linalg.norm(p - S[k][0]))
        used |= {i, j}
        f1, f2 = p + FACE_OUT * t, S[j][0] + FACE_OUT * t
        out.append(dict(ang=round(math.degrees(math.atan2(t[1], t[0]))), cand=(f1, f2), mid=(f1 + f2) / 2))
    return sorted(out, key=lambda d: d["ang"])


def draw(base, mid, top, st, path):
    R = lambda p: (-p[1], p[0])

    def deck(ax, pr, title):
        c = centre(pr[0])
        for g, col, lw in [(pr[0], "k", 1.0)] + [(h, "#444", 0.6) for h in pr[1]]:
            q = np.array(g.exterior.coords) - c
            ax.plot(-q[:, 1], q[:, 0], color=col, lw=lw)
        ax.plot([0], [0], "k+", ms=12)
        ax.set_aspect("equal"); ax.set_title(title, fontsize=11); ax.grid(lw=0.25)
        ax.set_xlim(-95, 95); ax.set_ylim(-95, 95)
        ax.set_xlabel("-y mm (robot right ->)"); ax.set_ylabel("x mm (front ^)")
    fig, axs = plt.subplots(1, 3, figsize=(22, 8))
    deck(axs[0], base, "BASE (H3) as cut: 9 ToF stands")
    for s in st:
        a = math.radians(s["ang"])
        for f in s["cand"]:
            axs[0].plot(*R(f), "o", color="#1060d0", ms=5)
        u, v = R(s["mid"])
        axs[0].annotate("", xy=(u - 9 * math.sin(a), v + 9 * math.cos(a)), xytext=(u, v),
                        arrowprops=dict(arrowstyle="->", color="#1060d0"))
    for n, (x, y, a) in FW.items():
        u, v = R((x, y))
        axs[0].plot(u, v, "s", color="#d02020", ms=6); axs[0].text(u + 2, v + 2, n[4:], color="#d02020", fontsize=8)
    for s, col, ht in ((1, "#d02020", 62.0), (-1, "#d02020", 62.0), (1, "#1060d0", 64.7), (-1, "#1060d0", 64.7)):
        axs[0].add_patch(plt.Rectangle((-s * ht - 9, -21.5), 18, 43, fill=False, color=col, lw=0.8, ls=":"))
    axs[0].add_patch(plt.Circle((0, 0), 85, fill=False, ls="--", color="#888", lw=0.7))
    axs[0].plot([], [], "o", color="#1060d0", label="cut: sensor face, board centre on one of the 2 dots (pin side)")
    axs[0].plot([], [], "s", color="#d02020", label="firmware config.h SENS[]")
    axs[0].plot([], [], ":", color="#d02020", label="wheel at HALF_TRACK 62 (firmware)")
    axs[0].plot([], [], ":", color="#1060d0", label="wheel 18 mm wide, 1 mm inside the notch (64.7)")
    axs[0].plot([], [], "--", color="#888", label="R_BODY 85 mm (brain)")
    axs[0].legend(loc="lower left", fontsize=7)
    deck(axs[1], mid, "MID (H1) as cut: back ToF stand, flat front")
    for s in stands(mid):
        for f in s["cand"]:
            axs[1].plot(*R(f), "o", color="#1060d0", ms=5)
        u, v = R(s["mid"]); a = math.radians(s["ang"])
        axs[1].annotate("", xy=(u - 9 * math.sin(a), v + 9 * math.cos(a)), xytext=(u, v),
                        arrowprops=dict(arrowstyle="->", color="#1060d0"))
    u, v = R(FW["tof_back"][:2])
    axs[1].plot(u, v, "s", color="#d02020", ms=6); axs[1].text(u + 2, v + 2, "back (fw)", color="#d02020", fontsize=8)
    deck(axs[2], top, "TOP (H2) as cut: no sonar hanger slots")
    for n, p in FW_TOP.items():
        u, v = R(p)
        axs[2].plot(u, v, "s", color="#d02020", ms=6); axs[2].text(u + 2, v + 2, n, color="#d02020", fontsize=8)
    fig.suptitle("GuardianBot as cut (Latest Cut 2 (as cut).dxf) vs firmware config.h - origin = axle centre = base circle "
                 "centre, +x forward, +y left", fontsize=12)
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


if __name__ == "__main__":
    base, mid, top = decks()
    st = stands(base)
    print("mid-deck stands:", [(s["ang"], [tuple(np.round(f, 1)) for f in s["cand"]]) for s in stands(mid)])
    cm = centre(mid[0]); om = np.array(mid[0].exterior.coords) - cm
    print("mid deck: x %.1f .. %.1f" % (om[:, 0].min(), om[:, 0].max()))
    c = centre(base[0])
    o = np.array(base[0].exterior.coords) - c
    print("base: r 75 circle, x %.1f .. %.1f, y +-%.1f" % (o[:, 0].min(), o[:, 0].max(), o[:, 1].max()))
    print("stands (face 4 mm out of the slot centre):")
    for s in st:
        print("  %4d deg  mid (%.1f, %.1f)  board centre (%.1f, %.1f) or (%.1f, %.1f)" %
              (s["ang"], *s["mid"], *s["cand"][0], *s["cand"][1]))
    draw(base, mid, top, st, os.path.join(HERE, "chassis_vs_firmware.png"))
    print("wrote chassis_vs_firmware.png")
