"""
make_schematics.py - GuardianBot v4.6 wiring schematics (every part of the robot's electronics), 5 sheets.

Net names are the same as on the perfboard drawings (perf_deck_v46.py, s3_carrier.py): a flag with the same
name on two sheets is the same wire. Pin numbers are read from the firmware and checked:
  firmware/mega_body/pins.h, firmware/esp32s3_brain/cam_ov7670.h, firmware/esp32s3_brain/config.h
Writes: schematic_1_power.png ... schematic_5_s3_camera.png and GuardianBot_v4.6_schematics.pdf
Run: python make_schematics.py   (pip install matplotlib)
"""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.patches as mp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.join(HERE, "..", "..", "firmware")

COL = {"GND": "#222222", "+5V": "#d62728", "+5V5": "#ff7f0e", "VBAT": "#9467bd", "VMOT": "#8c564b",
       "+3V3": "#e377c2", "SDA": "#b38f00", "SCL": "#2ca02c"}


def col(n):
    return COL.get(n, "#1f62a8")


# ------------------------------------------------------------------ firmware pins (checked, not typed twice)
def mega_pins():
    src = open(os.path.join(FW, "mega_body", "pins.h")).read()
    d = dict(re.findall(r"#define (PIN_\w+)\s+(A?\d+)\b", src))
    arr = {a: [x.strip() for x in b.split(",")] for a, b in re.findall(r"(PIN_\w+)\[\d+\] = \{([^}]*)\}", src)}

    def p(v):
        return v if v.startswith("A") else "D" + v
    out = {
        p(d["PIN_ML_PWM"]): "ML_PWM", p(d["PIN_ML_INA"]): "ML_INA", p(d["PIN_ML_INB"]): "ML_INB",
        p(d["PIN_ML_CS"]): "ML_CS",
        p(d["PIN_MR_PWM"]): "MR_PWM", p(d["PIN_MR_INA"]): "MR_INA", p(d["PIN_MR_INB"]): "MR_INB",
        p(d["PIN_MR_CS"]): "MR_CS",
        p(d["PIN_ENC_L_A"]): "ENC_LA", p(d["PIN_ENC_L_B"]): "ENC_LB", p(d["PIN_ENC_R_A"]): "ENC_RA",
        p(d["PIN_ENC_R_B"]): "ENC_RB",
        "D20": "SDA", "D21": "SCL", "D16": "MEGA_TX2", "D17": "MEGA_RX2",
        p(d["PIN_QTR_LEDON"]): "QTR_LED",
        p(d["PIN_US_F_TRIG"]): "TRIG_F", p(d["PIN_US_F_ECHO"]): "ECHO_F",
        p(d["PIN_TCS_S2"]): "TCS_S2", p(d["PIN_TCS_S3"]): "TCS_S3",
        p(d["PIN_TCS_FLOOR_OUT"]): "TCS_OUT_FLOOR",   # D43 (PIN_TCS_FLOOR_LED): not wired, the board has OE
        p(d["PIN_SERVO_L"]): "SERVO_L", p(d["PIN_SERVO_R"]): "SERVO_R",
        p(d["PIN_LED_BLUE"]): "LED_B", p(d["PIN_LED_GREEN"]): "LED_G", p(d["PIN_BUZZER"]): "BUZ",
        p(d["PIN_VBAT"]): "VDIV",
    }
    for i, v in enumerate(arr["PIN_XSHUT"]):
        out["D" + v] = "XS_" + ["F", "FL", "FR", "LF", "LR", "RF", "RR", "B"][i]
    for i, v in enumerate(arr["PIN_KEY"]):
        out["D" + v] = "KEY%d" % (i + 1)
    for i in range(8):                                  # QTR on PORTA = D22..D29 (pins.h comment)
        out["D%d" % (22 + i)] = "QTR%d" % (i + 1)
    if "LINK_BAUD" not in src or "250000" not in src:
        sys.exit("pins.h: link baud changed?")
    return out


def s3_pins():
    cam = open(os.path.join(FW, "esp32s3_brain", "cam_ov7670.h")).read()
    cfg = open(os.path.join(FW, "esp32s3_brain", "config.h")).read()
    g = {}
    for name, val in re.findall(r"#define CAM_PIN_(\w+)\s+(\d+)", cam):
        g[int(val)] = "CAM_" + name
    g[int(re.search(r"#define LINK_RX_PIN (\d+)", cfg).group(1))] = "ESP_RX"
    g[int(re.search(r"#define LINK_TX_PIN (\d+)", cfg).group(1))] = "ESP_TX"
    g[int(re.search(r"#define TILT_PIN (\d+)", cfg).group(1))] = "TILT_SIG"
    return g


MEGA = mega_pins()
S3 = s3_pins()




# ------------------------------------------------------------------ drawing kit (A3 sheet, 1 unit = 1 mm)
class Sheet:
    def __init__(self, n, ttl, sub):
        self.fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
        ax = self.ax = self.fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 420)
        ax.set_ylim(0, 297)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.add_patch(mp.Rectangle((5, 5), 410, 287, fill=False, ec="#888", lw=0.8))
        ax.text(12, 284, "GuardianBot v4.6 - " + ttl, fontsize=17, weight="bold", va="top")
        ax.text(12, 275, "Sheet %d of 5.  %s" % (n, sub), fontsize=9.5, va="top", color="#444")
        ax.text(412, 7, "AProbotix - PeraBots 2026 University final round - net names = perfboard drawings "
                "(hardware/electronics_v4.6) - drawn by make_schematics.py from the firmware pin files",
                fontsize=6.5, ha="right", va="bottom", color="#777")

    def save(self, path, pdf=None):
        self.fig.savefig(path, dpi=150)
        if pdf is not None:
            pdf.savefig(self.fig)
        plt.close(self.fig)

    def line(self, pts, net=None, lw=1.1):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=col(net) if net else "#222", lw=lw, solid_capstyle="round",
                     solid_joinstyle="round", zorder=2)

    def dot(self, xy, net=None):
        self.ax.add_patch(mp.Circle(xy, 0.9, fc=col(net) if net else "#222", ec="none", zorder=4))

    def text(self, xy, s, fs=7.5, ha="left", va="top", color="#222", weight="normal", rot=0):
        self.ax.text(xy[0], xy[1], s, fontsize=fs, ha=ha, va=va, color=color, weight=weight, rotation=rot,
                     zorder=6, linespacing=1.35)

    def flag(self, xy, d, net, fs=6.5):
        """net flag whose point touches xy; it extends in direction d (L R U D)"""
        c = col(net)
        w = 1.42 * len(net) * fs / 6.5 + 4.2
        h = 4.0
        x, y = xy
        base = [(0, 0), (1.8, h / 2), (w, h / 2), (w, -h / 2), (1.8, -h / 2)]
        rot = {"R": lambda a, b: (x + a, y + b), "L": lambda a, b: (x - a, y + b),
               "U": lambda a, b: (x + b, y + a), "D": lambda a, b: (x + b, y - a)}[d]
        self.ax.add_patch(mp.Polygon([rot(a, b) for a, b in base], closed=True, fc="white", ec=c, lw=0.9, zorder=5))
        cx, cy = rot(1.8 + (w - 1.8) / 2, 0)
        self.ax.text(cx, cy, net, fontsize=fs, ha="center", va="center", color=c, zorder=6,
                     rotation=90 if d in "UD" else 0)
        return w

    def wflag(self, p, d, net, lead=4.0, fs=6.5):
        dx, dy = {"R": (lead, 0), "L": (-lead, 0), "U": (0, lead), "D": (0, -lead)}[d]
        q = (p[0] + dx, p[1] + dy)
        self.line([p, q], net)
        self.flag(q, d, net, fs)
        return q

    def block(self, x, ytop, w, name, left=(), right=(), pitch=5.0, note=None, fs=6.5, lead=4.0, fill="#f6f3e8",
              namefs=7.5):
        n = max(len(left), len(right), 1)
        h = (n + 0.6) * pitch
        ax = self.ax
        ax.add_patch(mp.Rectangle((x, ytop - h), w, h, fc=fill, ec="#222", lw=1.0, zorder=3))
        ax.text(x + w / 2, ytop + 1.2, name, fontsize=namefs, ha="center", va="bottom", weight="bold", zorder=6)
        pins = {}
        for side, lst in (("L", left), ("R", right)):
            for i, (pn, net) in enumerate(lst):
                y = ytop - pitch * (i + 0.8)
                px = x if side == "L" else x + w
                ax.text(px + (1.2 if side == "L" else -1.2), y, pn, fontsize=fs, ha="left" if side == "L" else "right",
                        va="center", zorder=6)
                if net is None:
                    q = (px - lead if side == "L" else px + lead, y)
                    self.line([(px, y), q])
                    pins[pn] = q
                else:
                    pins[pn] = self.wflag((px, y), side, net, lead=lead, fs=fs)
        if note:
            ax.text(x + w / 2, ytop - h - 1.5, note, fontsize=fs - 0.5, ha="center", va="top", color="#555",
                    zorder=6, linespacing=1.3)
        return pins, (x, ytop - h, w, h)

    # --- symbols between two axis-aligned points a, b
    def _frame(self, a, b):
        (x0, y0), (x1, y1) = a, b
        L = abs(x1 - x0) + abs(y1 - y0)
        ux, uy = ((x1 - x0) / L, (y1 - y0) / L)
        return L, ux, uy, -uy, ux          # length, along, perpendicular

    def res(self, a, b, label="", net=None, body=10.0, side=1):
        L, ux, uy, vx, vy = self._frame(a, b)
        s = (L - body) / 2
        p0 = (a[0] + ux * s, a[1] + uy * s)
        p1 = (a[0] + ux * (s + body), a[1] + uy * (s + body))
        self.line([a, p0], net)
        self.line([p1, b], net)
        pts = [p0]
        for k in range(1, 7):
            t = s + body * (k - 0.5) / 6
            amp = 1.6 * (1 if k % 2 else -1)
            pts.append((a[0] + ux * t + vx * amp, a[1] + uy * t + vy * amp))
        pts.append(p1)
        self.line(pts, None, lw=1.1)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        self.text((mx + vx * 3.2 * side, my + vy * 3.2 * side), label, fs=7,
                  ha="center" if abs(vx) < 0.5 else ("left" if vx * side > 0 else "right"),
                  va="center" if abs(vy) < 0.5 else ("bottom" if vy * side > 0 else "top"))

    def cap(self, a, b, label="", net=None, polar=False, side=1):
        L, ux, uy, vx, vy = self._frame(a, b)
        m = L / 2
        g = 0.8
        p0 = (a[0] + ux * (m - g), a[1] + uy * (m - g))
        p1 = (a[0] + ux * (m + g), a[1] + uy * (m + g))
        self.line([a, p0], net)
        self.line([p1, b])
        for p in (p0, p1):
            self.line([(p[0] - vx * 3, p[1] - vy * 3), (p[0] + vx * 3, p[1] + vy * 3)], None, lw=1.6)
        if polar:
            self.text((p0[0] - vx * 4 - ux * 1.8, p0[1] - vy * 4 - uy * 1.8), "+", fs=8, ha="center", va="center")
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        self.text((mx + vx * 4.5 * side, my + vy * 4.5 * side), label, fs=7,
                  ha="center" if abs(vx) < 0.5 else ("left" if vx * side > 0 else "right"), va="center")

    def gnd(self, p):
        x, y = p
        self.line([p, (x, y - 2.5)], "GND")
        for i, w in enumerate((6, 4, 2)):
            self.line([(x - w / 2, y - 2.5 - i * 1.1), (x + w / 2, y - 2.5 - i * 1.1)], None, lw=1.2)

    def fuse(self, a, b, label=""):
        self.line([a, b], "VBAT")
        mx = (a[0] + b[0]) / 2
        self.ax.add_patch(mp.Rectangle((mx - 5, a[1] - 1.6), 10, 3.2, fc="white", ec="#222", lw=1, zorder=3))
        self.line([(mx - 5, a[1]), (mx + 5, a[1])], None, lw=0.8)
        self.text((mx, a[1] + 3), label, fs=7, ha="center", va="bottom")

    def switch(self, a, b, label=""):
        x0, x1, y = a[0], b[0], a[1]
        self.line([a, (x0 + 3, y)], "VBAT")
        self.line([(x1 - 3, y), b], "VBAT")
        for xx in (x0 + 3, x1 - 3):
            self.ax.add_patch(mp.Circle((xx, y), 0.8, fc="white", ec="#222", lw=1, zorder=4))
        self.line([(x0 + 3.6, y + 0.4), (x1 - 3.4, y + 3.2)], None, lw=1.2)
        self.text(((x0 + x1) / 2, y + 4.5), label, fs=7, ha="center", va="bottom")

    def battery(self, bottom, top, label=""):
        x = bottom[0]
        m = (bottom[1] + top[1]) / 2
        self.line([top, (x, m + 3.0)], "VBAT")
        self.line([bottom, (x, m - 3.0)], "GND")
        for i, yy in enumerate((m + 3.0, m + 1.0, m - 1.0, m - 3.0)):
            w = 7 if i % 2 == 0 else 3.5
            self.line([(x - w / 2, yy), (x + w / 2, yy)], None, lw=1.6 if i % 2 == 0 else 2.4)
        self.text((x - 4.2, m + 4.5), "+", fs=9, ha="center", va="center")
        self.text((x + 6, m), label, fs=7.5, ha="left", va="center")

    def led(self, a, b, label=""):
        x0, x1, y = a[0], b[0], a[1]
        mx = (x0 + x1) / 2
        self.line([a, (mx - 2.5, y)])
        self.line([(mx + 2.5, y), b])
        self.ax.add_patch(mp.Polygon([(mx - 2.5, y + 2.5), (mx - 2.5, y - 2.5), (mx + 2.5, y)], closed=True,
                                     fc="white", ec="#222", lw=1.1, zorder=3))
        self.line([(mx + 2.5, y + 2.5), (mx + 2.5, y - 2.5)], None, lw=1.4)
        for dx in (-0.5, 1.8):
            self.ax.annotate("", xy=(mx + dx + 2.2, y + 6.2), xytext=(mx + dx, y + 3.4),
                             arrowprops=dict(arrowstyle="-|>", lw=0.7, color="#222", mutation_scale=6))
        self.text((mx, y - 4), label, fs=7, ha="center", va="top")

    def motor(self, c, label=""):
        self.ax.add_patch(mp.Circle(c, 4.5, fc="white", ec="#222", lw=1.1, zorder=3))
        self.text(c, "M", fs=9, ha="center", va="center", weight="bold")
        self.text((c[0] + 6, c[1]), label, fs=6.5, ha="left", va="center")

    def npn(self, b):
        """base terminal at b; returns (collector top, emitter bottom)"""
        x, y = b
        cx = x + 6
        self.ax.add_patch(mp.Circle((cx, y), 5, fc="white", ec="#222", lw=1, zorder=1))
        self.line([b, (x + 3.5, y)])
        self.line([(x + 3.5, y - 3), (x + 3.5, y + 3)], None, lw=1.8)
        self.line([(x + 3.5, y + 1.2), (x + 8, y + 4)])
        self.line([(x + 8, y + 4), (x + 8, y + 8)])
        self.line([(x + 3.5, y - 1.2), (x + 8, y - 4)])
        self.ax.annotate("", xy=(x + 8, y - 4), xytext=(x + 5.5, y - 2.45),
                         arrowprops=dict(arrowstyle="-|>", lw=0.9, color="#222", mutation_scale=7))
        self.line([(x + 8, y - 4), (x + 8, y - 8)])
        return (x + 8, y + 8), (x + 8, y - 8)

    def npn_cb(self, c):
        """NPN drawn for COMMON BASE: base plate horizontal with the base lead UP, emitter to the LEFT (arrow out),
        collector to the RIGHT. Returns (emitter end, base top, collector end)."""
        x, y = c
        self.ax.add_patch(mp.Circle((x, y - 1.2), 5.2, fc="white", ec="#222", lw=1, zorder=1))
        self.line([(x - 3.2, y), (x + 3.2, y)], None, lw=1.8)            # base plate
        self.line([(x, y), (x, y + 7)])                                   # base lead
        self.line([(x - 1.4, y), (x - 4.2, y - 3.6)])                     # emitter
        self.ax.annotate("", xy=(x - 4.2, y - 3.6), xytext=(x - 2.6, y - 1.6),
                         arrowprops=dict(arrowstyle="-|>", lw=0.9, color="#222", mutation_scale=7))
        self.line([(x - 4.2, y - 3.6), (x - 9, y - 3.6)])
        self.line([(x + 1.4, y), (x + 4.2, y - 3.6), (x + 9, y - 3.6)])  # collector
        self.text((x - 6, y - 5.2), "E", fs=6, ha="center", va="top", color="#555")
        self.text((x + 6, y - 5.2), "C", fs=6, ha="center", va="top", color="#555")
        self.text((x + 1.2, y + 4.5), "B", fs=6, ha="left", va="center", color="#555")
        return (x - 9, y - 3.6), (x, y + 7), (x + 9, y - 3.6)

    def nmos(self, c):
        """N-channel MOSFET, channel horizontal at c; returns (source left end, gate top, drain right end)"""
        x, y = c
        self.line([(x - 4, y), (x + 4, y)], None, lw=1.8)
        self.line([(x - 4, y + 1.8), (x + 4, y + 1.8)], None, lw=1.4)
        self.line([(x, y + 1.8), (x, y + 6)])
        self.line([(x - 3, y), (x - 3, y - 3), (x - 9, y - 3)])
        self.line([(x + 3, y), (x + 3, y - 3), (x + 9, y - 3)])
        self.ax.annotate("", xy=(x - 3, y - 0.2), xytext=(x - 3, y - 2.6),
                         arrowprops=dict(arrowstyle="-|>", lw=0.8, color="#222", mutation_scale=6))
        self.text((x - 3, y - 4), "S", fs=6, ha="center", va="top", color="#555")
        self.text((x + 3, y - 4), "D", fs=6, ha="center", va="top", color="#555")
        self.text((x + 1.2, y + 4.5), "G", fs=6, ha="left", va="center", color="#555")
        return (x - 9, y - 3), (x, y + 6), (x + 9, y - 3)


# ------------------------------------------------------------------ sheet 1: power
def sheet_power(pdf):
    S = Sheet(1, "power: 3S LiPo, two buck converters, battery sense",
              "Fuse and switch first. All grounds are ONE ground: battery -, every buck IN- / OUT-, Mega, S3, "
              "both VNH5019s and every sensor.")
    VB, G = 205.0, 135.0
    S.battery((25, 152), (25, 186), "3S LiPo\n11.1 V nominal\n12.6 V full")
    S.line([(25, 186), (25, VB), (35, VB)], "VBAT")
    S.line([(25, 152), (25, G)], "GND")
    S.fuse((35, VB), (58, VB), "5 A fuse")
    S.switch((58, VB), (76, VB), "power switch")
    S.line([(76, VB), (386, VB)], "VBAT")
    S.line([(310, VB), (310, 186)], "VBAT")
    S.dot((310, VB), "VBAT")
    S.flag((310, 186), "D", "VBAT", fs=7)
    S.text((314, 190), "VBAT straight to both VNH5019 VIN\n(deck headers VNHP_L / VNHP_R, sheet 3)", fs=7, va="bottom",
           color=col("VBAT"))
    S.line([(25, G), (402, G)], "GND")
    S.dot((76, VB), "VBAT")
    S.text((79, VB + 2), "VBAT  (deck header BAT pin 1)", fs=7.5, va="bottom", color=col("VBAT"))
    S.dot((25, G))
    S.text((28, G - 2), "GND  (BAT pin 2)", fs=7.5)
    bucks = [(110, "LM2596 #1", "5.00 V", "+5V", "C1 470 uF 16 V", True, "BK5in / BK5out"),
             (200, "HW-319", "5.50 V", "+5V5", "C2 470 uF 16 V", True, "BK6in / BK6out")]
    for bx, nm, v, net, cl, pol, hdr in bucks:
        S.ax.add_patch(mp.Rectangle((bx, 152), 40, 28, fc="#eef3fb", ec="#222", lw=1.1, zorder=3))
        S.text((bx + 20, 181.5), nm, fs=8, ha="center", va="bottom", weight="bold")
        S.text((bx + 20, 166), "set OUT to %s\nwith a meter BEFORE\nconnecting anything" % v, fs=6.8, ha="center",
               va="center", color="#b00000")
        for t, yy, side in (("IN+", 174, "L"), ("IN-", 158, "L"), ("OUT+", 174, "R"), ("OUT-", 158, "R")):
            S.text((bx + 1.2 if side == "L" else bx + 38.8, yy), t, fs=6.3, ha="left" if side == "L" else "right",
                   va="center")
        S.line([(bx, 174), (bx - 8, 174), (bx - 8, VB)], "VBAT")
        S.dot((bx - 8, VB), "VBAT")
        S.line([(bx, 158), (bx - 8, 158), (bx - 8, G)], "GND")
        S.dot((bx - 8, G))
        S.line([(bx + 40, 158), (bx + 46, 158), (bx + 46, G)], "GND")
        S.dot((bx + 46, G))
        S.line([(bx + 40, 174), (bx + 60, 174)], net)
        S.cap((bx + 54, 174), (bx + 54, G), cl, net=net, polar=pol, side=1)
        S.dot((bx + 54, 174), net)
        S.dot((bx + 54, G))
        S.flag((bx + 60, 174), "R", net, fs=7)
        S.text((bx + 20, 149), "deck headers " + hdr, fs=6.5, ha="center", color="#555")
    loads = [(102, "+5V", "+5V logic rail feeds:",
              ["Arduino Mega 5V pin (never DC jack / VIN)", "ESP32-S3 5V (deck S3PWR -> carrier PWR)",
               "8 x VL53L0X, GY-50 gyro, OLED", "HC-SR04 front, QTR-8RC", "TCS3200 floor (VCC and S0)",
               "2 x N20 encoders, buzzer", "2 x VNH5019 VDD (logic)", "link pull-up R6 10 k (sheet 4)"]),
             (192, "+5V5", "+5V5 servo rail feeds:",
              ["claw GRIP SG90 (signal Mega D45)", "claw LIFT SG90 (signal Mega D46)",
               "camera TILT SG90 (signal S3 GPIO21)", "nothing else"]),
             (282, "VBAT", "VBAT (3S, 9.6-12.6 V) feeds:",
              ["LM2596 + HW-319 inputs", "2 x VNH5019 VIN (5.5-24 V, 12 V N20s)",
               "battery sense R1 / R2", "v4.5: no motor buck, no VMOT rail"])]
    for x, net, t, items in loads:
        S.text((x, 124), t, fs=8, weight="bold", color=col(net))
        for i, s in enumerate(items):
            S.text((x, 117 - 5.2 * i), "-  " + s, fs=7)
    # battery sense
    x = 386
    S.line([(x, VB), (x, 196)], "VBAT")
    S.dot((x, VB), "VBAT")
    S.res((x, 196), (x, 172), "R1\n20 k", side=-1)
    S.line([(x, 172), (x, 168)])
    S.dot((x, 168))
    S.res((x, 168), (x, 144), "R2\n10 k", side=-1)
    S.line([(x, 144), (x, G)], "GND")
    S.dot((x, G))
    S.line([(x, 168), (398, 168)])
    S.cap((398, 168), (398, G), "C4\n100 nF", side=1)
    S.dot((398, G))
    S.dot((398, 168))
    S.line([(398, 168), (401, 168)])
    S.flag((401, 168), "R", "VDIV", fs=6.5)
    S.text((x + 4, 214), "battery sense -> Mega A0\n12.6 V -> 4.2 V (safe)", fs=7, ha="center", va="bottom")
    S.text((14, 74),
           "Notes\n"
           "-  +3V3 is made by the ESP32-S3 board's own regulator; there is no 3.3 V regulator on the deck. "
           "It feeds the OV7670 and its two 4.7 k pull-ups (sheet 5),\n   the BC547 shifter's base resistor R5 and C5 (sheet 4).\n"
           "-  Mount the bucks under the mid deck with foam tape. Solder C1 / C2 straight onto the buck OUTPUT terminals. "
           "Put a 100 uF 25 V (or more) across each VNH5019 VIN / GND (the carrier only has small ceramics).\n"
           "-  On the deck the Mega's 5V pin IS the +5V rail (no diode). With the battery switched on, connect a PC only with the "
           "DATA-ONLY USB cable (red wire cut).\n"
           "-  The same applies to the S3: unplug the PWR 5V lead before you plug its USB in.\n"
           "-  Low-battery warning: mega_body.ino has VBAT_LOW_MV = 10200 (3S, 3.4 V per cell under load).\n"
           "-  Charge the 3S only with a balance charger. Wire: 20 AWG battery -> fuse -> switch -> BAT; 22 AWG to the bucks "
           "and the two VNH5019s.", fs=7.3)
    S.save(os.path.join(HERE, "schematic_1_power.png"), pdf)


# ------------------------------------------------------------------ sheet 2: the Mega
def sheet_mega(pdf):
    S = Sheet(2, "Arduino Mega 2560 (body): every pin that is used",
              "The Mega sits UPSIDE-DOWN on the perfboard deck. Pin numbers come from firmware/mega_body/pins.h. "
              "A flag is a wire to every flag with the same name (sheets 1, 3, 4, 5).")
    left = [("5V", "+5V"), ("GND", "GND"), ("A0", MEGA["A0"]), ("A1", MEGA["A1"]), ("A2", MEGA["A2"]),
            ("A3", MEGA["A3"]), ("A4", MEGA["A4"]),
            ("D2  INT4", MEGA["D2"]), ("D3  INT5", MEGA["D3"]), ("D4", MEGA["D4"]), ("D5  OC3A", MEGA["D5"]),
            ("D6  OC4A", MEGA["D6"]), ("D7", MEGA["D7"]), ("D8", MEGA["D8"]), ("D9", MEGA["D9"]),
            ("D10 PCINT4", MEGA["D10"]), ("D16 TX2", MEGA["D16"]),
            ("D17 RX2", MEGA["D17"]), ("D18 INT3", MEGA["D18"]), ("D19 INT2", MEGA["D19"]), ("D20 SDA", MEGA["D20"]),
            ("D21 SCL", MEGA["D21"])]
    right = []
    for n in range(22, 54):
        p = "D%d" % n
        if p in MEGA:
            right.append((p + (" PCINT" if p == "D50" else ""), MEGA[p]))
    S.block(165, 258, 58, "Arduino Mega 2560", left=left, right=right, pitch=7.2, fs=7.2, lead=5, namefs=10,
            note="Power: +5V into the 5V pin only, never the DC jack or VIN.  GND: several GND pins.\n"
                 "XSHUT D30-D37 are open-drain: INPUT = sensor on, OUTPUT LOW = off, never driven HIGH.\n"
                 "QTR D22-D29 = PORTA (read together).  D8-D10 hang through the deck's slot.")
    groups = [("Drive (sheet 3)", "ML_PWM ML_INA ML_INB ML_CS -> left VNH5019\nMR_PWM MR_INA MR_INB MR_CS -> right VNH5019\n"
               "ENC_LA ENC_LB ENC_RA ENC_RB -> N20 encoders"),
              ("I2C bus (sheet 3)", "SDA SCL -> 8 x VL53L0X, GY-50 (0x69), OLED (0x3C)\nXS_F ... XS_B -> ToF XSHUT"),
              ("Floor and range sensors (sheet 3)", "QTR1-8, QTR_LED -> QTR-8RC\nTRIG_F ECHO_F -> HC-SR04 front\n"
               "TCS_S2 TCS_S3 TCS_OUT_FLOOR -> floor TCS3200 (D43 not used)"),
              ("Claw servos (sheet 3)", "SERVO_L -> GRIP SG90\nSERVO_R -> LIFT SG90"),
              ("User interface (sheets 3, 4)", "KEY1-4 -> keypad\nLED_B LED_G -> 330 R -> LEDs\nBUZ -> 1 k -> BC547 -> buzzer"),
              ("Battery (sheet 1)", "VDIV -> 20 k / 10 k divider"),
              ("Link to the S3 (sheet 4)", "MEGA_TX2 -> 1k8 / 3k3 -> ESP_RX\nMEGA_RX2 <- BC547 (common base) <- ESP_TX\n250000 baud 8N1")]
    S.text((300, 250), "What the flags go to", fs=10, weight="bold")
    y = 241
    for g, s in groups:
        S.text((300, y), g, fs=8, weight="bold", color="#1f62a8")
        S.text((300, y - 5), s, fs=7.3)
        y -= 7 + 5.2 * (s.count("\n") + 1)
    S.text((14, 250), "Mega pins that are NOT used\n(left free):", fs=8, weight="bold")
    used = {p for p in MEGA} | {"D20", "D21"}
    free = ["D%d" % n for n in range(0, 54) if "D%d" % n not in used and n not in (0, 1)] + \
           ["A%d" % n for n in range(5, 16)]
    S.text((14, 238), "\n".join(", ".join(free[i:i + 6]) for i in range(0, len(free), 6)) +
           "\nD0 / D1 = USB serial (debug log)", fs=7)
    S.save(os.path.join(HERE, "schematic_2_mega.png"), pdf)


# ------------------------------------------------------------------ sheet 3: modules on the Mega
def sheet_modules(pdf):
    S = Sheet(3, "modules wired to the Mega (Dupont leads to the deck headers)",
              "[Deck header]. VCC/VIN and GND go to the 5V/GND bus on the BASE deck (fed by deck header BUS); "
              "deck headers carry signals only. Flags: Mega pins sheet 2, rails sheet 1.")
    tof = [("front", "F", "XSHUT 1"), ("front-left 45", "FL", "XSHUT 2"), ("front-right 45", "FR", "XSHUT 3"),
           ("left-front", "LF", "XSHUT 4"), ("left-rear", "LR", "XSHUT 5"), ("right-front", "RF", "XSHUT 6"),
           ("right-rear", "RR", "XSHUT 7"), ("back", "B", "XSHUT 8")]
    for i, (nm, s, h) in enumerate(tof):
        S.block(27 + i * 49.5, 256, 20, "VL53L0X %s\n[%s]" % (nm, h),
                left=[("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_" + s)],
                namefs=7)
    S.text((14, 228), "SDA / SCL of every ToF, the gyro and the OLED plug into the deck's SDA row and SCL row "
                      "(R1 / R2, C11-C20, any pin; each row is joined by solder bridges).", fs=7, color="#555")
    S.text((14, 222), "8 x VL53L0X on one I2C bus: the Mega wakes them one by one with XSHUT and gives each a new "
                      "address (0x30-0x37). Sensor heights (v4.6): front three 58 mm, sides 40 mm, back 81 mm (hangs from the top deck).",
           fs=7, color="#555")
    row2 = [("GY-50 L3G4200D\n[SDA/SCL rows]", [("VCC", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL")],
             "0x69 (SDO high)\nflat, chip up"),
            ("OLED 128x32\n[SDA/SCL rows]", [("VCC", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL")], "SSD1306, 0x3C"),
            ("HC-SR04 front\n[US_F]", [("VCC", "+5V"), ("TRIG", "TRIG_F"), ("ECHO", "ECHO_F"), ("GND", "GND")], None),
            ("N20 encoder left\n[ENC_L]", [("VCC", "+5V"), ("GND", "GND"), ("A", "ENC_LA"), ("B", "ENC_LB")],
             "wheel forward =\ncount up"),
            ("N20 encoder right\n[ENC_R]", [("VCC", "+5V"), ("GND", "GND"), ("A", "ENC_RA"), ("B", "ENC_RB")],
             "A/B swapped in firmware\n(mirrored motor)"),
            ("SG90 claw GRIP\n[GRIP]", [("brown", "GND"), ("red", "+5V5"), ("orange", "SERVO_L")], "Mega D45"),
            ("SG90 claw LIFT\n[LIFT]", [("brown", "GND"), ("red", "+5V5"), ("orange", "SERVO_R")],
             "Mega D46\nnever past LIFT_UP")]
    for i, (nm, pins, note) in enumerate(row2):
        S.block(31 + i * 49.5, 198, 20, nm, left=pins, note=note, namefs=7)
    S.block(30, 140, 20, "Pololu QTR-8RC\n[QTR]",
            left=[("VCC", "+5V"), ("GND", "GND"), ("LEDON", "QTR_LED")] + [(str(i), "QTR%d" % i) for i in range(1, 9)],
            note="sensor 1 = right-most\n(seen from behind)\n3-6 mm above the floor", namefs=7)
    for i, (nm, w_, h) in enumerate((("floor", "FLOOR", "TCS_FLOOR"),)):
        S.block(98 + i * 64, 140, 20, "TCS3200 %s\n[%s]" % (nm, h),
                left=[("VCC", "+5V"), ("GND", "GND"), ("S0", "+5V"), ("S1", "GND"), ("S2", "TCS_S2"),
                      ("S3", "TCS_S3"), ("OUT", "TCS_OUT_" + w_), ("OE", "GND")],
                note="S0 high + S1 low = 20 % scale\nOE low = output on (no LED pin)", namefs=7)
    import math
    for i, (sd, nm, hl, hp) in enumerate((("ML", "left", "VNH_L", "VNHP_L"), ("MR", "right", "VNH_R", "VNHP_R"))):
        pins, (bx, by, bw, bh) = S.block(170 + i * 92, 140, 30, "Pololu VNH5019 %s\n[%s + %s]" % (nm, hl, hp),
                                         left=[("VDD", "+5V"), ("GND", "GND"), ("INA", sd + "_INA"),
                                               ("INB", sd + "_INB"), ("PWM", sd + "_PWM"), ("CS", sd + "_CS"),
                                               ("VIN", "VBAT"), ("GND", "GND")],
                                         right=[("OUTA", None), ("OUTB", None)],
                                         note="EN/DIAG A, B: leave open\n(pulled up on the carrier)\n"
                                              "100 uF 25 V on VIN / GND", namefs=7)
        a, b = pins["OUTA"], pins["OUTB"]
        nm = "%s N20 12 V" % nm
        cy, cx, r = (a[1] + b[1]) / 2, bx + bw + 16.0, 4.0
        dx = math.sqrt(r * r - ((a[1] - b[1]) / 2) ** 2)
        S.line([a, (cx - dx, a[1])])
        S.line([b, (cx - dx, b[1])])
        S.ax.add_patch(mp.Circle((cx, cy), r, fc="white", ec="#222", lw=1.1, zorder=3))
        S.text((cx, cy), "M", fs=8, ha="center", va="center", weight="bold")
        S.text((cx - 4, cy - 7), nm, fs=6.5, va="top")
    S.text((170, 74), "INA 1 / INB 0 = forward, INA 0 / INB 1 = reverse, both 0 = brake. PWM 19.6 kHz (Timer3 / Timer4).\n"
                      "CS = 0.14 V per A -> Mega A3 / A4.  A wheel turns backwards: swap its OUTA and OUTB wires.",
           fs=6.5, color="#555")
    S.block(380, 140, 22, "1x4 keypad\n[KEYPAD]", left=[("COM", "GND"), ("K1 GO", "KEY1"), ("K2 MAZE", "KEY2"),
                                                      ("K3 S3", "KEY3"), ("K4 CAL", "KEY4")],
            note="internal pull-ups,\nno resistors", namefs=7)
    S.text((14, 40), "Not on this sheet: the camera TILT SG90 (sheet 5: brown GND, red +5V5, orange TILT_SIG from the "
                     "S3's GPIO21), the LEDs and the buzzer (sheet 4), the battery sense (sheet 1).\n"
                     "Every module is powered from +5V except the three SG90s (+5V5) and the two VNH5019 VIN (VBAT, 3S).",
           fs=7.5)
    S.save(os.path.join(HERE, "schematic_3_modules.png"), pdf)


# ------------------------------------------------------------------ sheet 4: small circuits on the deck
def sheet_circuits(pdf):
    S = Sheet(4, "small circuits on the perfboard deck",
              "Link level shifting (5 V Mega <-> 3.3 V S3), buzzer driver, status LEDs. Part names R3 ... R9, Q1, Q2, C5 "
              "= the perfboard drawings.")
    # Mega TX2 -> S3 RX divider
    S.text((20, 255), "Mega TX2 -> ESP32-S3 RX (5 V -> 3.2 V divider)", fs=10, weight="bold")
    S.line([(48, 225), (52, 225)])
    S.flag((48, 225), "L", "MEGA_TX2", fs=7)
    S.res((52, 225), (82, 225), "R3  1.8 k")
    S.dot((82, 225))
    S.res((82, 225), (82, 197), "R4  3.3 k", side=-1)
    S.gnd((82, 197))
    S.line([(82, 225), (100, 225)])
    S.flag((100, 225), "R", "ESP_RX", fs=7)
    S.text((20, 180), "ESP_RX -> LINK pin 3 -> S3 GPIO41\n5.0 V x 3.3 / (1.8 + 3.3) = 3.24 V", fs=7.5, color="#555")
    # S3 TX -> Mega RX: BC547, common base (the 2N7000 was not available, 7 Dec 2026)
    S.text((165, 255), "ESP32-S3 TX -> Mega RX2 (BC547 common-base level shifter)", fs=10, weight="bold")
    e, b, cc = S.npn_cb((230, 207))
    S.line([e, (200, e[1])])
    S.flag((200, e[1]), "L", "ESP_TX", fs=7)
    S.res(b, (230, 236), "R5\n10 k", side=-1)
    S.text((226, 217), "Q1_B", fs=6, ha="right", color="#555")
    S.flag((230, 236), "U", "+3V3", fs=7)
    S.line([cc, (250, cc[1])])
    S.dot((250, cc[1]))
    S.res((250, cc[1]), (250, 230), "R6\n10 k", side=1)
    S.flag((250, 230), "U", "+5V", fs=7)
    S.line([(250, cc[1]), (266, cc[1])])
    S.flag((266, cc[1]), "R", "MEGA_RX2", fs=7)
    S.text((230, 192), "Q1  BC547", fs=7.5, ha="center")
    S.text((165, 180), "ESP_TX = LINK pin 4 = S3 GPIO42.  +3V3 = LINK pin 5 (from the S3's regulator).\n"
                       "S3 sends 0: base-emitter conducts, Q1 on, RX2 pulled to about 0.2 V.  S3 sends 1 (3.3 V): Vbe = 0, Q1 off, "
                       "R6 pulls RX2 to 5 V.\nNot inverted. S3 off / resetting: TX floats, no emitter current, RX2 idles high.\n"
                       "BC547 legs, flat side towards you: C B E. On the deck: FLAT SIDE TO THE BACK edge (C in C29, E in C31).\n"
                       "2N2222 / S8050 are E B C: flat side to the front.",
           fs=7.5, color="#555")
    S.flag((350, 238), "U", "+3V3", fs=7)
    S.cap((350, 238), (350, 205), "C5  100 nF", side=1)
    S.gnd((350, 205))
    S.text((335, 190), "C5 right next to the\nLINK header", fs=7, color="#555")
    # buzzer
    S.text((20, 150), "Buzzer driver (active 5 V buzzer)", fs=10, weight="bold")
    S.flag((40, 100), "L", "BUZ", fs=7)
    S.line([(40, 100), (44, 100)])
    S.res((44, 100), (70, 100), "R9  1 k")
    c, e = S.npn((70, 100))
    S.gnd(e)
    S.line([c, (c[0], 116)])
    S.dot((c[0], 116))
    S.text((c[0] + 3, 116), "BUZ_K  =  BUZZ pin 2  (buzzer -)", fs=7, va="center")
    S.line([(c[0], 116), (c[0], 122)])
    S.ax.add_patch(mp.Rectangle((c[0] - 4, 122), 8, 7, fc="white", ec="#222", lw=1.1, zorder=3))
    S.text((c[0], 125.5), "BZ", fs=6.5, ha="center", va="center")
    S.line([(c[0], 129), (c[0], 135)])
    S.flag((c[0], 135), "U", "+5V", fs=7)
    S.text((c[0] + 6, 131), "buzzer +  =  BUZZ pin 1", fs=7, va="center")
    S.text((86, 100), "Q2  BC547", fs=7.5, va="center")
    S.text((20, 72), "BC547 legs, flat side towards you: C B E. On the deck: FLAT SIDE TO THE BACK edge (C in C20).\n2N2222 / S8050 also work, but their legs are E B C: put those flat side to the FRONT.", fs=7.5,
           color="#555")
    # LEDs
    S.text((165, 150), "Status LEDs (clan colour)", fs=10, weight="bold")
    for i, (net, ra, rn, cname) in enumerate((("LED_B", "LED_BA", "R7", "blue"), ("LED_G", "LED_GA", "R8", "green"))):
        y = 125 - 26 * i
        S.flag((185, y), "L", net, fs=7)
        S.line([(185, y), (189, y)])
        S.res((189, y), (215, y), "%s  330 R" % rn)
        S.dot((215, y))
        S.text((215, y - 3), ra, fs=6.3, ha="center", color="#555")
        S.line([(215, y), (222, y)])
        S.led((222, y), (240, y), "%s LED" % cname)
        S.line([(240, y), (248, y)])
        S.gnd((248, y))
    S.text((165, 64), "[LEDS] header: pin 1 = blue +, pin 2 = green +;\ncommon - to the GND bus on the base deck. The resistors are on the deck.",
           fs=7.5, color="#555")
    # also on the deck
    S.text((300, 150), "Also on the deck", fs=10, weight="bold")
    S.text((300, 140),
           "-  BUS: +5V GND +5V GND +5V GND -> the 5V/GND bus on the\n   base deck (every module's VCC and GND plug in there)\n"
           "-  TCS3200 S0 -> +5V, S1 -> GND (on the base-deck bus)\n"
           "-  T21 (1 pin) is joined to TILT pin 3; one Dupont lead\n   goes to the S3 carrier's T21 pin (GPIO21)\n"
           "-  S3PWR (5V, GND) -> 2-wire lead -> carrier PWR\n"
           "-  LINK pin 1 (5V) stays empty; pins 2-5 -> carrier LINK\n"
           "-  battery sense R1 / R2 / C4: sheet 1\n"
           "-  bucks, C1-C2 and the two VNH5019s are off the board,\n   on headers (sheet 1)", fs=7.5)
    S.save(os.path.join(HERE, "schematic_4_deck_circuits.png"), pdf)


# ------------------------------------------------------------------ sheet 5: S3 + camera + tilt
def sheet_s3(pdf):
    S = Sheet(5, "ESP32-S3 N16R8 (brain) + OV7670 camera + camera tilt servo",
              "The S3 plugs face-up into the 5 x 7 cm carrier (s3_carrier.py). Every S3 pin is 3.3 V only. "
              "GPIO numbers from cam_ov7670.h and config.h.")
    inv = {v: k for k, v in S3.items()}
    cam_order = ["SIOD", "SIOC", "VSYNC", "HREF", "PCLK", "XCLK", "D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7"]
    left = [("5V", "+5V"), ("GND", "GND"), ("3V3 (out)", "+3V3")] + \
           [("GPIO%d" % inv["CAM_" + s], "CAM_" + s) for s in cam_order]
    right = [("GPIO%d  RX" % inv["ESP_RX"], "ESP_RX"), ("GPIO%d  TX" % inv["ESP_TX"], "ESP_TX"),
             ("GPIO%d" % inv["TILT_SIG"], "TILT_SIG")]
    S.block(95, 250, 45, "ESP32-S3-DevKitC-1  N16R8", left=left, right=right, pitch=7, fs=7.2, lead=5, namefs=9,
            note="never use GPIO 35/36/37 (octal PSRAM), 19/20 (USB),\n0/3/45/46 (boot straps), 43/44 (log port)")
    cam = [("3V3", "+3V3"), ("GND", "GND"), ("SIOC", "CAM_SIOC"), ("SIOD", "CAM_SIOD"), ("VSYNC", "CAM_VSYNC"),
           ("HREF", "CAM_HREF"), ("PCLK", "CAM_PCLK"), ("XCLK", "CAM_XCLK"), ("D7", "CAM_D7"), ("D6", "CAM_D6"),
           ("D5", "CAM_D5"), ("D4", "CAM_D4"), ("D3", "CAM_D3"), ("D2", "CAM_D2"), ("D1", "CAM_D1"),
           ("D0", "CAM_D0"), ("RESET", "+3V3"), ("PWDN", "GND")]
    S.block(285, 250, 32, "OV7670 (18-pin, no FIFO)", left=cam, pitch=7, fs=7.2, lead=5, namefs=9,
            note="upright on the camera mast, right-angle 2 x 9 header (plugs stand UP);\n18-wire Dupont ribbon to the carrier's CAM header, pin 1 ... 18 = this order")
    for i, (rn, net) in enumerate((("R10", "CAM_SIOC"), ("R11", "CAM_SIOD"))):
        x = 360 + 22 * i
        S.flag((x, 240), "U", "+3V3", fs=7)
        S.res((x, 240), (x, 212), "%s\n4.7 k" % rn, side=1)
        S.flag((x, 212), "D", net, fs=7)
    S.text((356, 180), "camera bus pull-ups,\nsoldered on the S3 carrier", fs=7, color="#555")
    S.block(200, 92, 22, "SG90 camera TILT\n[TILT on the deck]", left=[("brown", "GND"), ("red", "+5V5"),
                                                                    ("orange", "TILT_SIG")],
            note="power from the deck's TILT header (+5V5)\nsignal: deck T21 <- Dupont <- carrier T21", namefs=7.5)
    S.text((255, 92),
           "Cables between the S3 carrier and the deck\n"
           "-  LINK, 5 wires, straight: pin 1 empty, 2 GND, 3 ESP_RX (GPIO41),\n   4 ESP_TX (GPIO42), 5 +3V3\n"
           "-  PWR, 2 wires: deck S3PWR (5V, GND) -> carrier PWR\n"
           "-  T21, 1 wire: carrier T21 (GPIO21) -> deck T21 -> TILT pin 3\n\n"
           "Unplug the PWR 5V lead while the S3 is on USB.\n"
           "Competition firmware (esp32s3_brain): no Wi-Fi, no Bluetooth (rule 4.2).\n"
           "Camera settings found on the bench: CAM_SWAP_BYTES, CAM_VFLIP, CAM_HMIRROR\n"
           "in cam_ov7670.h (all three copies).", fs=7.5)
    S.save(os.path.join(HERE, "schematic_5_s3_camera.png"), pdf)


def main():
    for p in ("D20", "D21", "D16", "D17", "A0"):
        if p not in MEGA:
            sys.exit("missing " + p)
    need = {"CAM_" + s for s in ("D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "PCLK", "VSYNC", "HREF", "XCLK",
                                 "SIOD", "SIOC")} | {"ESP_RX", "ESP_TX", "TILT_SIG"}
    if set(S3.values()) != need:
        sys.exit("S3 pin set changed: %s" % (set(S3.values()) ^ need))
    from matplotlib.backends.backend_pdf import PdfPages
    out = os.path.join(HERE, "GuardianBot_v4.6_schematics.pdf")
    with PdfPages(out) as pdf:
        for fn in (sheet_power, sheet_mega, sheet_modules, sheet_circuits, sheet_s3):
            fn(pdf)
    print("written", out, "+ 5 PNG sheets | Mega pins used: %d | S3 GPIO used: %d" % (len(MEGA), len(S3)))


if __name__ == "__main__":
    main()
