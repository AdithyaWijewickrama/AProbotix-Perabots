"""
vero_layout.py - GuardianBot v4.2 prototype: two small vero boards (stripboard) that replace the PCB deck.

The prototype has no PCB. The Arduino Mega sits right-side-up in the middle of the mid deck; these two boards sit
beside it on the same deck (see the mid-deck cutting template):
  board A "front" (12 strips x 33 holes, 31 x 84 mm): battery in, both bucks, servo headers (2 gripper + SG90 tilt),
          the I2C bus with the 8 ToF, gyro and OLED headers, and the battery divider;
  board B "rear"  (12 strips x 18 holes, 31 x 46 mm): +5 V headers for the other modules, the shared TCS S2/S3 lines,
          the buzzer driver and the Mega <-> ESP32-S3 link (5 V / 3.3 V level shifting).
Signal wires go straight from each module to the Mega with Dupont leads (wiring_table.md).
Same circuit as the PCB deck (hardware/cad/deck_v4/deck_design.py, firmware/mega_body/pins.h).

Strips run left-right (across the robot, along y); holes are named strip/hole, e.g. A 9/7. 0.1 in pitch.
Run:  python vero_layout.py   -> checks every connection of both boards, then draws vero_layout.png / .pdf (1:1, A4)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BOARDS = {}


class Board:
    def __init__(self, name, rows, cols, title):
        self.name, self.rows, self.cols, self.title = name, rows, cols, title
        self.rails, self.cuts, self.links, self.parts = {}, [], [], []
        BOARDS[name] = self

    def hdr(self, ref, col, row0, nets, note):
        self.parts.append((ref, [(row0 + i, col, n) for i, n in enumerate(nets)], note))

    def pin(self, ref, row, col, net, to):
        self.parts.append((ref, [(row, col, net)], "Dupont to " + to))

    def part(self, ref, pins, note):
        self.parts.append((ref, pins, note))


# ================================================================ board A (front)
A = Board("A", 12, 33, "A - front: power in, bucks, servos, I2C bus + 8 ToF, battery divider")
A.rails = {1: "VBAT", 2: "GND", 3: "+5V5", 5: "+5V", 6: "GND", 7: "SDA", 8: "SCL"}
A.cuts = [(4, c) for c in (9, 12, 15, 18)]                                 # one signal segment per servo
A.cuts += [(9, c) for c in (5, 8, 11, 14, 17, 20, 23, 26, 29)]             # one XSHUT segment per ToF
A.cuts += [(10, 29), (11, 25), (12, 25)]                                    # battery divider segments
A.links = [((2, 1), (6, 1), "GND"), ((1, 33), (10, 33), "VBAT"), ((6, 29), (12, 29), "GND")]
A.hdr("BAT", 2, 1, ["VBAT", "GND"], "from the fuse + switch (2S LiPo)")
A.hdr("BK5in", 3, 1, ["VBAT", "GND"], "LM2596 IN+ IN-")
A.hdr("BK6in", 4, 1, ["VBAT", "GND"], "HW-319 IN+ IN-")
A.hdr("DRV", 5, 1, ["VBAT", "GND"], "DRV8833 VIN GND")
A.part("C3", [(1, 6, "VBAT"), (2, 6, "GND")], "100uF, + on strip 1")
A.hdr("BK6out", 7, 2, ["GND", "+5V5"], "HW-319 OUT- OUT+ (set to 5.5 V first)")
A.part("C2", [(3, 8, "+5V5"), (2, 8, "GND")], "470uF, + on strip 3")
A.hdr("BK5out", 2, 5, ["+5V", "GND"], "LM2596 OUT+ OUT- (set to 5.0 V first)")
A.part("C1", [(5, 3, "+5V"), (6, 3, "GND")], "470uF, + on strip 5")
A.hdr("toB", 4, 5, ["+5V", "GND"], "2 wires to board B strip 1 / 2")
for ref, c, sig, to in (("SV_L", 11, "SERVO_L", "Mega D45"), ("SV_R", 14, "SERVO_R", "Mega D46"),
                        ("TILT", 17, "TILT", "ESP32-S3 GPIO21")):
    A.hdr(ref, c, 2, ["GND", "+5V5", sig], "servo plug: brown strip 2, red 3, orange 4")
    A.pin(ref + "s", 4, c - 1, sig, to)
XS = [("F", "D30"), ("FL", "D31"), ("FR", "D32"), ("LF", "D33"), ("LR", "D34"), ("RF", "D35"), ("RR", "D36"), ("B", "D37")]
for k, (t, d) in enumerate(XS):
    c = 6 + 3 * k
    A.hdr("T" + t, c, 5, ["+5V", "GND", "SDA", "SCL", "XS_" + t], "VL53L0X %s: VIN GND SDA SCL XSHUT" % t)
    A.pin("x" + t, 9, c + 1, "XS_" + t, "Mega " + d)
A.pin("SDA", 7, 30, "SDA", "Mega D20 (SDA)")
A.pin("SCL", 8, 30, "SCL", "Mega D21 (SCL)")
A.hdr("GYRO", 31, 5, ["+5V", "GND", "SDA", "SCL"], "GY-50: VCC GND SDA SCL")
A.hdr("OLED", 32, 5, ["+5V", "GND", "SDA", "SCL"], "OLED: VCC GND SDA SCL")
A.part("R1", [(10, 32, "VBAT"), (11, 32, "VBAT_DIV")], "20k, stand it upright")
A.part("R2", [(11, 31, "VBAT_DIV"), (12, 31, "GND")], "10k, stand it upright")
A.part("C4", [(11, 30, "VBAT_DIV"), (12, 30, "GND")], "100nF")
A.pin("A0", 11, 27, "VBAT_DIV", "Mega A0")

# ================================================================ board B (rear)
B = Board("B", 12, 18, "B - rear: +5 V headers, TCS S2/S3, buzzer driver, Mega <-> ESP32-S3 link")
B.rails = {1: "+5V", 2: "GND", 8: "ESP_TX", 9: "+3V3", 10: "MEGA_RX2", 11: "ESP_RX", 12: "MEGA_TX2"}
B.cuts = [(r, 8) for r in (3, 4, 5, 6, 7)]
B.links = [((1, 17), (4, 17), "+5V"), ((2, 15), (7, 15), "GND")]
B.hdr("fromA", 1, 1, ["+5V", "GND"], "2 wires from board A 'toB'")
for k, name in enumerate(["US_F", "US_B", "QTR", "TCS_FL", "TCS_FR", "ENC_L", "ENC_R", "MEGA"]):
    B.hdr(name, 2 + 2 * k, 1, ["+5V", "GND"], name + " VCC / GND")
B.hdr("S3pwr", 18, 1, ["+5V", "GND"], "ESP32-S3 5V / GND (unplug while the S3 is on USB)")
B.hdr("TCSfl", 2, 3, ["TCS_S2", "TCS_S3"], "floor TCS3200 S2 S3")
B.hdr("TCSfr", 4, 3, ["TCS_S2", "TCS_S3"], "front TCS3200 S2 S3")
B.hdr("TCSm", 6, 3, ["TCS_S2", "TCS_S3"], "Dupont to Mega D41 (S2) / D42 (S3)")
B.pin("BUZ", 3, 10, "BUZ", "Mega D9")
B.part("R9", [(3, 12, "BUZ"), (6, 12, "BUZ_B")], "1k")
B.part("Q2", [(5, 14, "BUZ_K"), (6, 14, "BUZ_B"), (7, 14, "GND")], "BC547: C B E")
B.hdr("BUZZ", 16, 4, ["+5V", "BUZ_K"], "active buzzer: + on strip 4")
B.part("Q1", [(8, 6, "ESP_TX"), (9, 6, "+3V3"), (10, 6, "MEGA_RX2")], "2N7000: S G D")
B.part("R5", [(8, 8, "ESP_TX"), (9, 8, "+3V3")], "10k, stand it upright")
B.part("R3", [(11, 8, "ESP_RX"), (12, 8, "MEGA_TX2")], "1.8k, stand it upright")
B.part("R6", [(10, 10, "MEGA_RX2"), (4, 10, "+5V")], "10k")
B.part("R4", [(11, 11, "ESP_RX"), (7, 11, "GND")], "3.3k")
B.part("C5", [(9, 13, "+3V3"), (7, 13, "GND")], "100nF")
for r, net, to in ((8, "ESP_TX", "ESP32-S3 GPIO42 (TX)"), (9, "+3V3", "ESP32-S3 3V3"), (10, "MEGA_RX2", "Mega D17 (RX2)"),
                   (11, "ESP_RX", "ESP32-S3 GPIO41 (RX)"), (12, "MEGA_TX2", "Mega D16 (TX2)")):
    B.pin("L%d" % r, r, 2, net, to)


def check(b):
    parent = {}
    def f(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    cut = set(b.cuts)
    for r in range(1, b.rows + 1):
        for c in range(1, b.cols):
            if (r, c) not in cut and (r, c + 1) not in cut:
                parent[f((r, c))] = f((r, c + 1))
    used, errors, expect = {}, [], {}
    def use(h, who):
        if not (1 <= h[0] <= b.rows and 1 <= h[1] <= b.cols):
            errors.append("%s off the board %s" % (who, h))
        if h in cut:
            errors.append("%s on a cut %s" % (who, h))
        if h in used:
            errors.append("%s uses %s, already used by %s" % (who, h, used[h]))
        used[h] = who
    for a, c, net in b.links:
        use(a, "link"); use(c, "link")
        parent[f(a)] = f(c)
    for ref, pins, note in b.parts:
        for r, c, net in pins:
            use((r, c), ref)
            root = f((r, c))
            if root in expect and expect[root] != net:
                errors.append("SHORT: %s %s/%s (%s) joined to %s" % (ref, r, c, net, expect[root]))
            expect.setdefault(root, net)
    for a, c, net in b.links:
        if expect.get(f(a), net) != net:
            errors.append("link %s-%s (%s) joins %s" % (a, c, net, expect[f(a)]))
    for r, name in b.rails.items():
        if expect.get(f((r, 1)), name) != name:
            errors.append("strip %d (%s) carries %s" % (r, name, expect[f((r, 1))]))
    pieces = {}
    for root, net in expect.items():
        pieces.setdefault(net, set()).add(root)
    for net, roots in pieces.items():
        if len(roots) > 1:
            errors.append("OPEN: %s is in %d pieces" % (net, len(roots)))
    return errors, used


def _board(ax, b, ox, top, p, fs):
    import matplotlib.pyplot as plt
    W, H = b.cols * p, b.rows * p
    oy = top - H
    X = lambda c: ox + (c - 0.5) * p
    Y = lambda r: oy + H - (r - 0.5) * p
    ax.text(ox, top + 4.5 * fs, b.title, fontsize=7 * fs, weight="bold")
    ax.add_patch(plt.Rectangle((ox, oy), W, H, fc="#efe0c0", ec="k", lw=0.8))
    for r in range(1, b.rows + 1):
        ax.add_patch(plt.Rectangle((ox + 0.3, Y(r) - 0.36 * p), W - 0.6, 0.72 * p, fc="#e8b77a", ec="none"))
        ax.text(ox - 1.0, Y(r), str(r), ha="right", va="center", fontsize=5 * fs)
        if r in b.rails:
            ax.text(ox + W + 1.0, Y(r), b.rails[r], ha="left", va="center", fontsize=5 * fs, weight="bold")
    for c in range(1, b.cols + 1):
        if c == 1 or c % 5 == 0:
            ax.text(X(c), oy - 1.0, str(c), ha="center", va="top", fontsize=4.6 * fs)
        for r in range(1, b.rows + 1):
            ax.plot(X(c), Y(r), "o", ms=0.35 * p, color="#7a5a2a")
    for r, c in b.cuts:
        ax.plot(X(c), Y(r), "x", ms=2.0 * p, mew=0.5 * p, color="red")
    for a, c, net in b.links:
        ax.plot([X(a[1]), X(c[1])], [Y(a[0]), Y(c[0])], "-", lw=0.6 * p,
                color={"GND": "black", "+5V": "red", "VBAT": "#a000a0"}.get(net, "blue"), alpha=0.85)
    labels = []
    for ref, pins, note in b.parts:
        xs = [X(c) for r, c, n in pins]; ys = [Y(r) for r, c, n in pins]
        is_hdr = len(pins) >= 2 and all(c == pins[0][1] for r, c, n in pins) and not __import__("re").match(r"^[RCQ]\d", ref)
        if len(pins) == 1:
            ax.add_patch(plt.Rectangle((xs[0] - 0.4 * p, ys[0] - 0.4 * p), 0.8 * p, 0.8 * p, fc="#333"))
            labels.append(note.replace("Dupont to ", "").replace("ESP32-S3 ", "S3 ").replace("Mega ", "Mega "))
            ax.text(xs[0] + 0.45 * p, ys[0] + 0.45 * p, str(len(labels)), fontsize=4.2 * fs, ha="left", va="bottom",
                    color="#0000b0", weight="bold")
        elif is_hdr:
            ax.add_patch(plt.Rectangle((min(xs) - 0.45 * p, min(ys) - 0.45 * p), 0.9 * p, max(ys) - min(ys) + 0.9 * p, fc="#222"))
            ax.text(xs[0], max(ys) + 0.55 * p, ref, fontsize=3.8 * fs, ha="center", va="bottom", rotation=90, color="#202020")
        else:
            ax.plot(xs, ys, "-", lw=0.95 * p, color="#2a2a2a" if ref.startswith("Q") else "#3a6ea5", solid_capstyle="round")
            ax.text(max(xs) + 0.35 * p, (min(ys) + max(ys)) / 2, ref, fontsize=4.4 * fs, ha="left", va="center", color="#103060")
        for x, y in zip(xs, ys):
            ax.plot(x, y, "o", ms=0.5 * p, color="gold")
    return labels, oy


def draw(path_png, path_pdf):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    pages = []
    # page 1: enlarged 2.5 x for reading and soldering
    fig = plt.figure(figsize=(297 / 25.4, 210 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 297); ax.set_ylim(0, 210); ax.axis("off")
    ax.text(12, 202, "GuardianBot v4.2 prototype - vero boards A and B, COMPONENT SIDE, enlarged 2.5 x (page 2 is 1:1)",
            fontsize=9, weight="bold")
    ax.text(12, 196.5, "Copper strips run left-right underneath. Holes are strip/hole, e.g. A 9/7 = board A, strip 9, hole 7.",
            fontsize=6.5)
    la, oya = _board(ax, A, 18, 186, 6.35, 1.0)
    lb, oyb = _board(ax, B, 18, 98, 6.35, 1.0)
    for lab, ox, oy in ((la, 18, oya), (lb, 18, oyb)):
        pass
    tx = 152
    ax.text(tx, 92, "Single pins (blue numbers) -> Dupont lead to:", fontsize=6.5, weight="bold")
    for i, t in enumerate(la):
        ax.text(tx + (i // 7) * 38, 87 - 4.0 * (i % 7), "A%-2d  %s" % (i + 1, t), fontsize=5.8)
    for i, t in enumerate(lb):
        ax.text(tx + (i // 7) * 38, 55 - 4.0 * (i % 7), "B%-2d  %s" % (i + 1, t), fontsize=5.8)
    notes = ["red X = cut the strip at that hole (twist a 4 mm drill bit by hand): A has %d, B has %d" % (len(A.cuts), len(B.cuts)),
             "lines = wire links on top: black GND, red +5V, purple VBAT; black bars = male pin headers",
             "blue = resistor / capacitor (stand it upright where its holes are next to each other)",
             "C1 C2 C3 electrolytic: + on the strip named VBAT / +5V / +5V5. Q1 2N7000 legs S G D, Q2 BC547 legs C B E, top to bottom",
             "before power: meter between A strips 1 (VBAT), 2 (GND), 3 (+5V5), 5 (+5V): all must read open",
             "A goes on the mid deck in front of the Mega, B behind it between the gripper servos (mid-deck template)"]
    for i, n in enumerate(notes):
        ax.text(tx, 24 - 3.6 * i, "- " + n, fontsize=4.9)
    pages.append(fig)
    fig.savefig(path_png, dpi=200)
    # page 2: 1:1
    fig2 = plt.figure(figsize=(297 / 25.4, 210 / 25.4))
    ax2 = fig2.add_axes([0, 0, 1, 1]); ax2.set_xlim(0, 297); ax2.set_ylim(0, 210); ax2.axis("off")
    ax2.text(12, 200, "Vero boards 1:1 - print at 100 % ('actual size'), glue on the board as a drilling / cutting guide",
             fontsize=9, weight="bold")
    _board(ax2, A, 25, 170, 2.54, 0.6)
    _board(ax2, B, 150, 170, 2.54, 0.6)
    ax2.plot([25, 75], [100, 100], "k-", lw=1); ax2.text(50, 102, "50 mm: check the print scale", ha="center", fontsize=7)
    pages.append(fig2)
    with PdfPages(path_pdf) as pdf:
        for f in pages:
            pdf.savefig(f)
            plt.close(f)


if __name__ == "__main__":
    ok = True
    for b in BOARDS.values():
        errs, used = check(b)
        for e in errs:
            print("board %s ERROR %s" % (b.name, e))
        ok &= not errs
        print("board %s: %d parts, %d links, %d cuts, %d holes used - %s" % (
            b.name, len(b.parts), len(b.links), len(b.cuts), len(used), "connections OK" if not errs else "ERRORS"))
    draw(os.path.join(HERE, "vero_layout.png"), os.path.join(HERE, "vero_layout.pdf"))
    raise SystemExit(0 if ok else 1)
