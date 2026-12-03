"""
make_wiring_routes.py - GuardianBot v4.5b: where every wire bundle goes between the decks (top views + side view).
Reads the deck outlines from make_full_acrylic.py, so the slots drawn are the slots that get cut.
Output: wiring_routes.png (folder of this script).   Run: python make_wiring_routes.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from shapely.geometry import MultiPolygon  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_full_acrylic as M  # noqa: E402

C = {"power": "#d62728", "motor": "#ff7f0e", "logic": "#1f77b4", "sensor": "#2ca02c", "servo": "#9467bd"}


def deck(ax, part, title):
    s = part.solid()
    for g in (s.geoms if isinstance(s, MultiPolygon) else [s]):
        ax.fill(*g.exterior.xy, color="#e8f1fb", ec="#555", lw=0.6)
        for r in g.interiors:
            ax.fill(*r.xy, color="white", ec="#555", lw=0.6)
    for e in part.engrave:
        ax.plot(*e.xy, color="#99b", lw=0.5)
    ax.set_title(title, fontsize=10)
    ax.set_aspect("equal")
    ax.set_xlim(-80, 80)
    ax.set_ylim(-80, 80)
    ax.axis("off")
    ax.annotate("", xy=(78, -76), xytext=(58, -76), arrowprops=dict(arrowstyle="->", color="k"))
    ax.text(58, -73, "front", fontsize=7)


def route(ax, pts, kind, label=None, lx=None, ly=None):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=C[kind], lw=2.2, alpha=0.85, solid_capstyle="round")
    ax.plot(xs[-1], ys[-1], "o", color=C[kind], ms=4)
    if label:
        ax.text(lx if lx is not None else xs[0], ly if ly is not None else ys[0], label, fontsize=6.3, color=C[kind],
                ha="center", va="center", bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.5))


def main():
    fig = plt.figure(figsize=(18, 11.5), dpi=110)
    a1 = fig.add_axes([0.00, 0.30, 0.33, 0.66])
    a2 = fig.add_axes([0.335, 0.30, 0.33, 0.66])
    a3 = fig.add_axes([0.67, 0.30, 0.33, 0.66])
    a4 = fig.add_axes([0.03, 0.02, 0.94, 0.26])

    # ---------------- TOP deck
    deck(a1, M.top_deck(), "TOP deck (top view) - what goes DOWN through it")
    vl, vr = M.VNH_SLOTS["L"], M.VNH_SLOTS["R"]
    route(a1, [(-12, 51), vl], "motor", "VNH L: motor pair +\nVIN/GND 22 AWG + 6 logic", -40, 66)
    route(a1, [(-19, -51), vr], "motor", "VNH R: same bundle", -45, -66)
    a1.add_patch(plt.Rectangle((M.BAT_X0, M.BAT_Y0), M.BAT[0], M.BAT[1], fill=False, ec=C["power"], lw=1.2, ls="--"))
    a1.text(0, M.BAT_Y0 + M.BAT[1] / 2, "3S pack UNDER this deck (velcro);\nlead goes straight down at its back end", fontsize=6, ha="center", color=C["power"])
    route(a1, [(-5, 10), (-14, -1)], "logic", "S3 carrier: link TX/RX/GND,\n5 V, camera power", -14, -14)
    route(a1, [(36, 14), M.TILT_SLOT], "servo", "tilt SG90 lead", 45, 25)
    route(a1, [(M.OLED_BOX[0] + 3, M.OLED[1]), (M.OLED_BOX[0] - 6, M.OLED[1])], "logic", "OLED I2C (4)", 43, -40)
    route(a1, [(-50, -30), (-38, -22)], "logic", "keypad ribbon", -55, -40)
    a1.text(-62, 8, "back ToF\n(hangs under)", fontsize=6, ha="center", color=C["sensor"])
    a1.text(70, 20, "front sonar\n(hangs under)", fontsize=6, ha="center", color=C["sensor"])

    # ---------------- MID deck
    deck(a2, M.mid_deck(), "MID deck + perfboard (|x| <= 45) - what passes it")
    a2.add_patch(plt.Rectangle((-45, -70), 90, 140, fill=False, ec="#b08030", lw=1.0, ls="--"))
    a2.text(0, 0, "perfboard 9 x 15 cm\n(Mega upside-down on top,\n17 mm free above it for wires)", fontsize=7,
            ha="center", color="#b08030")
    for s, n in ((1, "L"), (-1, "R")):
        route(a2, [(M.VNH_SLOTS[n][0], M.VNH_SLOTS[n][1]), (-45, s * 40), (-52, s * 36)], "motor",
              "motor %s pair: on the perfboard to\nthe bundle slot, then down" % n, -20, s * 60)
        route(a2, [(-62, s * 36), (-52, s * 36)], "sensor")
        a2.text(-66, s * 47, "encoder %s (4) +\nside ToF (2 x 4)\ncome UP here" % n, fontsize=6, color=C["sensor"], ha="center")
    route(a2, [(50, 0), (62, 0)], "sensor", "front ToF x3, QTR,\nfloor TCS, claw servos\n(front slot)", 50, 20)
    route(a2, [(-55, 0), (-64, 0)], "sensor", "back ToF\n(notch)", -62, -14)
    for x, y in ((-52, 24), (-52, -24)):
        a2.plot(x, y, "s", color="k", ms=3)
    a2.text(-38, 24, "tie", fontsize=6)
    a2.text(-38, -24, "tie", fontsize=6)

    # ---------------- BASE deck
    deck(a3, M.base_deck(), "BASE deck - bundles up from the motors / under-base sensors")
    for s in (1, -1):
        route(a3, [(0, s * 28), (-36, s * 37), (-46, s * 45)], "motor", None)
        a3.text(-25, s * 26, "N20 + encoder %s:\n6 wires up to the\nmid-deck slot" % ("L" if s > 0 else "R"),
                fontsize=6, color=C["motor"], ha="center")
        route(a3, [(-46, s * 45), (-36, s * 37)], "sensor")
    route(a3, [(M.QTR_ROW_X, 0), (M.QTR_ROW_X + 6, 10), (62, 10)], "sensor", "QTR: 11 Dupont plugs up\nthrough the 29.5 x 3.4 slot", 48, -15)
    for su in (-1, 1):                                                 # v4.5c: floor TCS plugs up through 2 slots
        px, py = M.tcs_xy(su * M.TCS_ROW_U, 0)
        route(a3, [(px, py), (px + 10, py), (52, 12)], "sensor", None)
    a3.text(M.TCS_C[0] - 4, M.TCS_C[1] + 4, "floor TCS\n(turned 90):\n2 x 4 plugs up\nthrough 2 slots", fontsize=5.5, color=C["sensor"], ha="right",
            bbox=dict(fc="white", ec="none", pad=0.3, alpha=0.8))
    route(a3, [(14, -30), (30, -40), (62, -10)], "servo", "lift + grip SG90:\nleave a 25 mm slack\nloop (lift moves 15)", 34, -56)

    # ---------------- side view
    a4.set_xlim(-80, 80)
    a4.set_ylim(0, 190)
    a4.set_aspect("auto")
    a4.axis("off")
    zb, zm, zt = M.BASE_TOP, M.MID_UNDER, M.TOP_UNDER
    for z0, n in ((zb - 3, "BASE"), (zm, "MID"), (zt, "TOP")):
        x0, x1 = (-75, 75)
        a4.add_patch(plt.Rectangle((x0, z0), x1 - x0, 3, color="#9cc9ef"))
        a4.text(-79, z0 + 1, n, fontsize=7, ha="right", va="center")
    zp = zm + 3 + 1.6
    a4.add_patch(plt.Rectangle((-45, zm + 3), 90, 1.6, color="#c8a050"))
    a4.add_patch(plt.Rectangle((-26.7, zp + 11), 53.3, 1.6, color="#00607a"))
    a4.text(0, zp + 14, "Mega (upside-down)", fontsize=6, ha="center")
    a4.text(30, zp + 2.5, "Dupont plugs 14 mm", fontsize=6)
    a4.add_patch(plt.Rectangle((M.BAT_X0, M.BAT_Z0), M.BAT[0], M.BAT[2], color="#203a8f", alpha=0.6))
    a4.text(0, (M.BAT_Z0 + M.BAT_Z1) / 2, "3S pack (v4.6: between mid and top decks, foam on the Mega, velcro to the deck)", fontsize=6, ha="center", va="center", color="white")
    a4.add_patch(plt.Rectangle((-12, zt + 3), 38.1, 8.6, color="#1a7a3a"))
    a4.text(7, zt + 13.5, "VNH L on the top deck", fontsize=6, ha="center")
    for x, z0, z1, k in ((M.VNH_SLOTS["L"][0], zp, zt + 3, "motor"), (-52, zb, zm + 3, "motor"), (M.BAT_X0 - 3.5, zp, M.BAT_Z0 + 6, "power")):
        a4.plot([x, x], [z0, z1], color=C[k], lw=2.2)
    a4.plot([M.VNH_SLOTS["L"][0], -52], [zp + 1, zp + 1], color=C["motor"], lw=2.2)
    a4.text(-75, 160, "Side view (left side, not to scale in y).  Rules used: every slot fits its plugs one at a time; "
            "no wire crosses the wheels (|y| 53-71), the claw rods (10, +-17.8) or the lift horn; moving parts get a slack loop.",
            fontsize=7)
    for i, (k, v) in enumerate(C.items()):
        a4.plot([-70 + 22 * i, -64 + 22 * i], [145, 145], color=v, lw=3)
        a4.text(-63 + 22 * i, 145, k, fontsize=7, va="center")
    fig.suptitle("GuardianBot v4.6 - wiring routes and pass-throughs", fontsize=13)
    out = os.path.join(HERE, "wiring_routes.png")
    fig.savefig(out)
    print("written", out)


if __name__ == "__main__":
    main()
