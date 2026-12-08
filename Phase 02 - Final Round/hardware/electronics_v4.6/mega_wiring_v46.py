"""GuardianBot v4.6 - Tinkercad-style wiring picture of everything on the Arduino Mega 2560.
Pins from firmware/mega_body/pins.h (v4.6). Output: mega_wiring_v46.png / .pdf"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon
import matplotlib.patheffects as pe

W, H = 640, 500
fig = plt.figure(figsize=(W / 26.6, H / 26.6), dpi=150)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect("equal"); ax.axis("off")
fig.patch.set_facecolor("#eef1f4")

# ------------------------------------------------------------------ colours (Tinkercad-ish)
C = dict(red="#e8282b", black="#222222", orange="#f39c12", yellow="#f4d03f", green="#27ae60", blue="#2e86de",
         purple="#8e44ad", brown="#8b5a2b", grey="#95a5a6", white="#ecf0f1", cyan="#17c0eb", pink="#ff6fae",
         teal="#16a085", lime="#9acd32", navy="#1f3a93")
Z_WIRE, Z_MOD, Z_TXT = 5, 3, 8


def txt(x, y, s, size=6, color="#111", ha="center", va="center", weight="normal", rot=0, z=Z_TXT, **kw):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, fontweight=weight, rotation=rot, zorder=z,
            family="DejaVu Sans", **kw)


def ortho(pts):
    out = [pts[0]]
    for q in pts[1:]:
        p = out[-1]
        if abs(p[0] - q[0]) > 1e-6 and abs(p[1] - q[1]) > 1e-6:
            prev = out[-2] if len(out) >= 2 else None
            vertical_prev = prev is not None and abs(prev[0] - p[0]) < 1e-6
            out.append((q[0], p[1]) if vertical_prev else (p[0], q[1]))
        out.append(q)
    return out


def draw_path(pts, color, lw=2.3):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, solid_joinstyle="round", solid_capstyle="round", zorder=Z_WIRE,
            path_effects=[pe.Stroke(linewidth=lw + 1.3, foreground="#00000055"), pe.Normal()])


def wire(p, lane, q, color, vias=(), stub=5):
    (p0, d0), (q0, d1) = p, q
    a = (p0[0] + d0[0] * lane, p0[1] + d0[1] * lane)
    b = (q0[0] + d1[0] * stub, q0[1] + d1[1] * stub)
    draw_path(ortho([p0, a, *vias, b, q0]), color)
    names = [k for k, v in MP.items() if v == p]
    if names:
        tag(q0[0] + d1[0] * 8.5, q0[1] + d1[1] * 8.5, names[0])


def tag(x, y, s):
    ax.text(x, y, s, fontsize=3.6, ha="center", va="center", zorder=Z_TXT + 1, family="DejaVu Sans",
            fontweight="bold", color="#111",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#888", lw=0.3))


def dot(x, y, color):
    ax.add_patch(Circle((x, y), 1.6, color=color, zorder=Z_WIRE + 1, ec="#000", lw=0.4))


# ------------------------------------------------------------------ generic module
def module(x, y, w, h, title, pins, face="#1e5aa8", tcol="white", sub=None, tsize=6.5):
    """pins: list of (name, side, pos 0..1). Returns {name: ((x, y), outward dir)}."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=2.5", fc=face, ec="#0b0b0b",
                                lw=0.9, zorder=Z_MOD))
    txt(x + w / 2, y + h / 2 + (2.6 if sub else 0), title, tsize, tcol, weight="bold")
    if sub:
        txt(x + w / 2, y + h / 2 - 3.2, sub, 4.6, tcol)
    out = {}
    for name, side, t in pins:
        if side == "B":
            px, py, d, lx, ly, r = x + t * w, y, (0, -1), x + t * w, y + 3.6, 90
        elif side == "T":
            px, py, d, lx, ly, r = x + t * w, y + h, (0, 1), x + t * w, y + h - 3.6, 90
        elif side == "L":
            px, py, d, lx, ly, r = x, y + t * h, (-1, 0), x + 2.8, y + t * h, 0
        else:
            px, py, d, lx, ly, r = x + w, y + t * h, (1, 0), x + w - 2.8, y + t * h, 0
        ax.add_patch(Rectangle((px - 1.3, py - 1.3), 2.6, 2.6, fc="#d4af37", ec="#5a4500", lw=0.4, zorder=Z_MOD + 1))
        ha = "left" if side == "L" else "right" if side == "R" else "center"
        txt(lx, ly, name, 3.9, tcol, ha=ha, rot=r if side in "TB" else 0,
            va="bottom" if side == "B" else "top" if side == "T" else "center")
        out[name] = ((px, py), d)
    return out


def power_stub(pin, kind):
    """Short lead from a module power pin to a labelled flag (= goes to that bus)."""
    (x, y), d = pin
    col = {"5V": C["red"], "GND": C["black"], "5V5": C["orange"], "3V3": C["pink"], "VBAT": C["purple"]}[kind]
    L = 7
    ex, ey = x + d[0] * L, y + d[1] * L
    draw_path([(x, y), (ex, ey)], col, lw=1.8)
    ax.add_patch(Circle((ex + d[0] * 2.6, ey + d[1] * 2.6), 2.6, fc=col, ec="#000", lw=0.4, zorder=Z_WIRE + 1))
    txt(ex + d[0] * 2.6, ey + d[1] * 2.6, {"5V": "5V", "GND": "G", "5V5": "5.5", "3V3": "3V3", "VBAT": "BAT"}[kind],
        2.9 if kind in ("3V3", "VBAT", "5V5") else 3.4, "white", weight="bold")


def resistor(x, y, value, vertical=False, bands=("#8b4513", "#000", "#e8282b")):
    w, h = (4.2, 11) if vertical else (11, 4.2)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=1.8",
                                fc="#e9d3a5", ec="#6e5a33", lw=0.5, zorder=Z_WIRE + 2))
    for i, bc in enumerate(bands):
        o = -2.8 + i * 2.2
        if vertical:
            ax.add_patch(Rectangle((x - w / 2, y + o - 0.5), w, 1.0, color=bc, zorder=Z_WIRE + 3))
        else:
            ax.add_patch(Rectangle((x + o - 0.5, y - h / 2), 1.0, h, color=bc, zorder=Z_WIRE + 3))
    if vertical:
        txt(x + 3.4, y, value, 4.2, "#222", ha="left")
    else:
        txt(x, y + 4.2, value, 4.2, "#222")


def transistor(x, y, label):
    ax.add_patch(Polygon([(x - 4, y - 3), (x + 4, y - 3), (x + 4, y + 1.5), (x, y + 4), (x - 4, y + 1.5)],
                         closed=True, fc="#2b2b2b", ec="#000", lw=0.5, zorder=Z_WIRE + 2))
    txt(x, y, label, 3.4, "white", weight="bold")


# ------------------------------------------------------------------ the Mega
MX, MY, S = 196, 172, 1.85
MW, MH = 101.6 * S, 53.3 * S


def mxy(px, py):
    return MX + px * S, MY + py * S


ax.add_patch(FancyBboxPatch((MX, MY), MW, MH, boxstyle="round,pad=0,rounding_size=3", fc="#00878f", ec="#004d52",
                            lw=1.4, zorder=Z_MOD))
ax.add_patch(Rectangle((MX - 6, MY + 32 * S), 22, 12 * S, fc="#b8bcc0", ec="#555", lw=0.8, zorder=Z_MOD + 1))
txt(MX + 5, MY + 38 * S, "USB", 4.5, "#333")
ax.add_patch(Rectangle((MX - 3, MY + 3 * S), 16, 9 * S, fc="#111", ec="#555", lw=0.8, zorder=Z_MOD + 1))
ax.add_patch(Rectangle((MX + 45 * S, MY + 20 * S), 16 * S, 16 * S, fc="#1c1c1c", ec="#444", lw=0.8, zorder=Z_MOD + 1))
txt(MX + 53 * S, MY + 28 * S, "ATmega\n2560", 5, "#ddd")
txt(MX + 50 * S, MY + 14 * S, "ARDUINO  MEGA 2560", 8.5, "white", weight="bold")
txt(MX + 50 * S, MY + 10 * S, "top view of the board (it sits upside-down on the deck)", 4.6, "#cfeff1")

MP = {}


def hdr_pin(name, px, py, d, label_side):
    x, y = mxy(px, py)
    ax.add_patch(Rectangle((x - 1.5, y - 1.5), 3.0, 3.0, fc="#111", ec="#444", lw=0.3, zorder=Z_MOD + 1))
    ax.add_patch(Rectangle((x - 0.6, y - 0.6), 1.2, 1.2, fc="#777", zorder=Z_MOD + 2))
    lab = name.replace("D", "") if name[0] == "D" and name[1:].isdigit() else ("GND" if name.startswith("GND") else name.rstrip("_"))
    if label_side == "below":
        txt(x, y - 3.2, lab, 3.4, "white", va="top", rot=90)
    elif label_side == "above":
        txt(x, y + 3.2, lab, 3.4, "white", va="bottom", rot=90)
    elif label_side == "left":
        txt(x - 3.0, y, lab, 3.4, "white", ha="right")
    MP[name] = ((x, y), d)


P = 2.54
for i, n in enumerate(["SCL_", "SDA_", "AREF", "GND_T", "D13", "D12", "D11", "D10", "D9", "D8"]):
    hdr_pin(n, 17.3 + i * P, 50.8, (0, 1), "below")
for i, n in enumerate(["D7", "D6", "D5", "D4", "D3", "D2", "D1", "D0"]):
    hdr_pin(n, 44.3 + i * P, 50.8, (0, 1), "below")
for i, n in enumerate(["D14", "D15", "D16", "D17", "D18", "D19", "D20", "D21"]):
    hdr_pin(n, 66.4 + i * P, 50.8, (0, 1), "below")
for i, n in enumerate(["NC", "IOREF", "RST", "3V3", "5V", "GND1", "GND2", "VIN"]):
    hdr_pin(n, 27.9 + i * P, 2.54, (0, -1), "above")
for i in range(16):
    hdr_pin(f"A{i}", (50.8 if i < 8 else 73.7 - 8 * P) + i * P, 2.54, (0, -1), "above")
for r in range(16):
    y = 45.72 - r * P
    hdr_pin(f"D{22 + 2 * r}", 93.6, y, (1, 0), "left")
    hdr_pin(f"D{23 + 2 * r}", 96.14, y, (1, 0), None)
for nm, yy in (("5V", 48.26), ("GND", 5.08)):
    for xx in (93.6, 96.14):
        x, y = mxy(xx, yy)
        ax.add_patch(Rectangle((x - 1.5, y - 1.5), 3.0, 3.0, fc="#111", ec="#444", lw=0.3, zorder=Z_MOD + 1))
    txt(mxy(93.6, yy)[0] - 3, mxy(93.6, yy)[1], nm, 3.4, "white", ha="right")
txt(MX + 30 * S, MY + 46 * S, "PWM / COMMUNICATION", 3.8, "#cfeff1")
txt(MX + 33 * S, MY + 6.8 * S, "POWER", 3.8, "#cfeff1")
txt(MX + 66 * S, MY + 6.8 * S, "ANALOG IN", 3.8, "#cfeff1")


def X(n):
    return MP[n][0][0]


def Y(n):
    return MP[n][0][1]


def flag(x, y, kind):
    col = {"5V": C["red"], "GND": C["black"], "5V5": C["orange"], "3V3": C["pink"], "VBAT": C["purple"]}[kind]
    ax.add_patch(Circle((x, y), 2.6, fc=col, ec="#000", lw=0.4, zorder=Z_WIRE + 1))
    txt(x, y, {"5V": "5V", "GND": "G", "5V5": "5.5", "3V3": "3V3", "VBAT": "BAT"}[kind], 3.0, "white", weight="bold")


# ------------------------------------------------------------------ power rails
RAIL = {"5V": 34, "GND": 24}
ax.add_patch(Rectangle((12, 18), W - 24, 22, fc="#f8f8f8", ec="#999", lw=0.8, zorder=1))
for k, y in RAIL.items():
    ax.plot([16, W - 16], [y, y], color=C["red"] if k == "5V" else C["black"], lw=3.2, zorder=2)
txt(W / 2, 11, "5V / GND bus on the base deck (fed from the LM2596 at 5.00 V through deck header BUS). Every red \"5V\" "
    "and black \"G\" flag on a module plugs into this bus.  Orange \"5.5\" = the deck's +5V5 servo rail (HW-319, 5.50 V).",
    4.8, "#333")
txt(22, RAIL["5V"] + 3.2, "+5V bus", 5, C["red"], ha="left", weight="bold")
txt(22, RAIL["GND"] + 3.2, "GND bus", 5, C["black"], ha="left", weight="bold")
draw_path([MP["5V"][0], (X("5V"), RAIL["5V"])], C["red"], 2.6); dot(X("5V"), RAIL["5V"], C["red"])
draw_path([MP["GND1"][0], (X("GND1"), RAIL["GND"])], C["black"], 2.6); dot(X("GND1"), RAIL["GND"], C["black"])
txt(X("GND1") + 4, 52, "Mega 5V + GND\n← from the deck bus", 3.8, "#333", ha="left")

# ------------------------------------------------------------------ top row modules (pins on the bottom edge)
TOPY = 412
vnhL = module(10, TOPY, 66, 42, "VNH5019 LEFT", [("INA", "B", .12), ("INB", "B", .27), ("PWM", "B", .42),
              ("CS", "B", .57), ("VDD", "B", .74), ("GND", "B", .88)], face="#2a2a72",
              sub="VIN/GND → VNHP_L · OUTA/B → left N20")
vnhR = module(84, TOPY, 66, 42, "VNH5019 RIGHT", [("INA", "B", .12), ("INB", "B", .27), ("PWM", "B", .42),
              ("CS", "B", .57), ("VDD", "B", .74), ("GND", "B", .88)], face="#2a2a72",
              sub="VIN/GND → VNHP_R · OUTA/B → right N20")
buzz = module(160, TOPY + 6, 44, 30, "BUZZER", [("−", "B", .2), ("+", "B", .7)], face="#111", sub="active 5 V")
encL = module(232, TOPY + 6, 36, 30, "ENC L", [("A", "B", .2), ("B", "B", .42), ("5V", "B", .66), ("GND", "B", .88)],
              face="#444", sub="left N20")
encR = module(276, TOPY + 6, 36, 30, "ENC R", [("A", "B", .2), ("B", "B", .42), ("5V", "B", .66), ("GND", "B", .88)],
              face="#444", sub="right N20")
s3 = module(330, TOPY, 76, 44, "ESP32-S3 N16R8", [("GPIO41 RX", "B", .15), ("GPIO42 TX", "B", .4),
            ("3V3", "B", .66), ("GND", "B", .88)], face="#1b1b1b", sub="on its carrier · LINK cable")
gyro = module(422, TOPY + 6, 42, 30, "GY-50 gyro", [("VCC", "B", .14), ("GND", "B", .34), ("SCL", "B", .6),
              ("SDA", "B", .82)], face="#6b2fa0", sub="L3G4200D 0x69 · flat")
oled = module(472, TOPY + 6, 46, 30, "OLED 128×32", [("GND", "B", .14), ("VCC", "B", .34), ("SCL", "B", .6),
              ("SDA", "B", .82)], face="#101820", sub="SSD1306 0x3C")

for m, a, b in ((vnhL, "VDD", "GND"), (vnhR, "VDD", "GND"), (encL, "5V", "GND"), (encR, "5V", "GND"),
                (gyro, "VCC", "GND"), (oled, "VCC", "GND")):
    power_stub(m[a], "5V"); power_stub(m[b], "GND")
power_stub(buzz["+"], "5V"); power_stub(s3["GND"], "GND")

# lanes above the Mega
wire(MP["D8"], 10, vnhL["INB"], C["green"])
wire(MP["D7"], 14, vnhL["INA"], C["yellow"])
wire(MP["D6"], 18, vnhR["PWM"], C["blue"])
wire(MP["D5"], 22, vnhL["PWM"], C["blue"])
wire(MP["D4"], 26, vnhR["INA"], C["yellow"])
wire(MP["D3"], 34, encL["B"], C["green"])
wire(MP["D2"], 38, encL["A"], C["yellow"])
wire(MP["D18"], 30, encR["A"], C["yellow"])
wire(MP["D19"], 26, encR["B"], C["green"])

# right driver INB from D40 and the two CS lines from A3 / A4: under the Mega, up the left side
wire(MP["D40"], 82, vnhR["INB"], C["green"], vias=[(X("D40") + 82, 140), (vnhR["INB"][0][0], 140)])
wire(MP["A3"], 26, vnhL["CS"], C["white"], vias=[(X("A3"), MY - 26), (vnhL["CS"][0][0], MY - 26)])
wire(MP["A4"], 20, vnhR["CS"], C["grey"], vias=[(X("A4"), MY - 20), (vnhR["CS"][0][0], MY - 20)])

# --- buzzer driver on the deck: D9 -> R9 1k -> Q2 base; C -> buzzer −; E -> GND
bx, by = 185, 362
ax.add_patch(FancyBboxPatch((150, 340), 62, 44, boxstyle="round,pad=0,rounding_size=2", fc="#fffbe6", ec="#c9b458",
                            lw=0.6, zorder=2))
txt(181, 380, "on the deck", 3.6, "#8a7a20")
transistor(bx + 8, by, "Q2")
txt(bx + 14, by - 6, "BC547\nflat side\nto BACK", 3.2, "#333", ha="left")
resistor(bx - 8, by + 0.5, "R9 1k")
draw_path(ortho([MP["D9"][0], (X("D9"), 300), (160, 300), (160, by + 0.5), (bx - 13.5, by + 0.5)]), C["orange"])
draw_path([(bx - 2.5, by + 0.5), (bx + 4, by + 0.5)], C["orange"])
draw_path(ortho([(bx + 8, by + 4), (bx + 8, 400), buzz["−"][0]]), C["brown"])
draw_path([(bx + 9, by - 3), (bx + 9, by - 10)], C["black"], 1.8)
flag(bx + 9, by - 12.6, "GND")
txt(bx + 4, by + 9, "C → buzzer −", 3.4, "#333", ha="right")

# --- link circuit on the deck
ax.add_patch(FancyBboxPatch((318, 316), 98, 76, boxstyle="round,pad=0,rounding_size=2", fc="#e8f6fb", ec="#5aa9c4",
                            lw=0.6, zorder=2))
txt(367, 388, "LINK level shifting, on the deck (250000 baud)", 3.8, "#0a5d74", weight="bold")
lx = 342
resistor(lx, 368, "R3 1.8k", vertical=True)
resistor(lx + 14, 340, "R4 3.3k", vertical=True)
draw_path(ortho([MP["D16"][0], (X("D16"), 318), (lx, 318), (lx, 362.5)]), C["cyan"])
txt(lx - 2, 322, "TX2 D16", 3.4, "#0a5d74", ha="right")
draw_path([(lx, 373.5), (lx, 402)] + [s3["GPIO41 RX"][0]], C["cyan"])
draw_path(ortho([(lx, 352), (lx + 14, 352), (lx + 14, 345.5)]), C["cyan"]); dot(lx, 352, C["cyan"])
draw_path([(lx + 14, 334.5), (lx + 14, 328)], C["black"], 1.8); flag(lx + 14, 325.4, "GND")
qx, qy = 388, 352
transistor(qx, qy, "Q1")
txt(qx + 6, qy - 13, "BC547 common base,\nflat side to BACK", 3.2, "#333", ha="left")
resistor(qx + 14, qy + 18, "R5 10k", vertical=True)
draw_path(ortho([(qx, qy + 4), (qx, qy + 8), (qx + 14, qy + 8), (qx + 14, qy + 12.5)]), C["pink"], 1.8)
draw_path(ortho([(qx + 14, qy + 23.5), (qx + 14, 404), s3["3V3"][0]]), C["pink"])
txt(qx + 2, qy + 11, "B", 3.4, "#333")
draw_path(ortho([s3["GPIO42 TX"][0], (s3["GPIO42 TX"][0][0], 396), (qx - 9, 396), (qx - 9, qy), (qx - 4, qy)]),
          C["purple"])
txt(qx - 6, qy + 2.5, "E", 3.4, "#333")
draw_path(ortho([(qx + 4, qy - 1), (qx + 4, 330), (X("D17") + 0, 330), MP["D17"][0]]), C["lime"])
txt(qx + 6, 333, "C → RX2 D17", 3.4, "#333", ha="left")
resistor(qx + 22, 338, "R6 10k", vertical=True)
draw_path(ortho([(qx + 4, 330), (qx + 22, 330), (qx + 22, 332.5)]), C["lime"], 1.8); dot(qx + 4, 330, C["lime"])
draw_path([(qx + 22, 343.5), (qx + 22, 348)], C["red"], 1.8); flag(qx + 22, 350.6, "5V")

# --- I2C bus: D20 SDA, D21 SCL -> gyro, OLED and the 8 ToF
SDA_Y, SCL_Y, SDA_X, SCL_X = 398, 403, 604, 612
draw_path([MP["D20"][0], (X("D20"), 310), (414, 310), (414, SDA_Y), (SDA_X, SDA_Y), (SDA_X, 158)], C["blue"], 2.6)
draw_path([MP["D21"][0], (X("D21"), 306), (418, 306), (418, SCL_Y), (SCL_X, SCL_Y), (SCL_X, 158)], C["yellow"], 2.6)
txt(624, 300, "I2C bus\nSDA blue = D20\nSCL yellow = D21\n(deck rows\nR1 / R2,\nC11–C20)", 4, "#333", ha="center")
for m in (gyro, oled):
    (x, y), _ = m["SDA"]; draw_path([(x, y), (x, SDA_Y)], C["blue"]); dot(x, SDA_Y, C["blue"])
    (x, y), _ = m["SCL"]; draw_path([(x, y), (x, SCL_Y)], C["yellow"]); dot(x, SCL_Y, C["yellow"])

# ------------------------------------------------------------------ right column
RX = 480
sonar = module(RX, 360, 80, 26, "HC-SR04 front", [("TRIG", "L", .7), ("ECHO", "L", .3), ("VCC", "R", .7),
               ("GND", "R", .3)], face="#1f6fb2")
qtr = module(RX, 286, 80, 64, "QTR-8RC", [("LEDON", "L", .94)] + [(f"S{i}", "L", .83 - (i - 1) * .1) for i in range(1, 9)]
             + [("VCC", "R", .7), ("GND", "R", .3)], face="#3c3c3c", sub="sensor 1 = right-most")
power_stub(sonar["VCC"], "5V"); power_stub(sonar["GND"], "GND")
power_stub(qtr["VCC"], "5V"); power_stub(qtr["GND"], "GND")
TOF = ["front", "front-left", "front-right", "left-front", "left-rear", "right-front", "right-rear", "back"]
tofs = []
for i, nm in enumerate(TOF):
    y = 262 - i * 15
    tofs.append(module(RX + 14, y, 86, 12, f"VL53L0X {i + 1}: {nm}", [("XSHUT", "L", .5), ("SDA", "R", .72),
                       ("SCL", "R", .28)], face="#7a1f6e", tsize=4.4))
txt(RX + 57, 278, "8 × VL53L0X: VIN → 5V bus, GND → GND bus (not drawn)", 3.8, "#333")
for t in tofs:
    (x, y), _ = t["SDA"]; draw_path([(x, y), (SDA_X, y)], C["blue"]); dot(SDA_X, y, C["blue"])
    (x, y), _ = t["SCL"]; draw_path([(x, y), (SCL_X, y)], C["yellow"]); dot(SCL_X, y, C["yellow"])

wire(MP["D39"], 74, sonar["TRIG"], C["orange"])
wire(MP["D10"], 46, sonar["ECHO"], C["green"], vias=[(X("D10"), 314), (468, 314)])
qcols = [C["white"], C["grey"], C["purple"], C["blue"], C["green"], C["yellow"], C["orange"], C["red"]]
for i in range(8):  # D22..D29 = S1..S8 (two rows of the double header)
    wire(MP[f"D{22 + i}"], 70 - i * 3.4, qtr[f"S{i + 1}"], qcols[i])
wire(MP["D38"], 78, qtr["LEDON"], C["brown"])
tcols = [C["pink"], C["cyan"], C["lime"], C["teal"], C["pink"], C["cyan"], C["lime"], C["teal"]]
for i in range(8):  # XSHUT D30..D37
    wire(MP[f"D{30 + i}"], 40 - i * 2.8, tofs[i]["XSHUT"], tcols[i])

# ------------------------------------------------------------------ bottom right: TCS3200, servos, keypad (pins on top)
tcs = module(408, 62, 58, 32, "TCS3200 floor", [("S2", "T", .18), ("S3", "T", .42), ("OUT", "T", .66),
             ("S0", "B", .12), ("S1", "B", .32), ("OE", "B", .52), ("VCC", "B", .72), ("GND", "B", .9)],
             face="#2e5e2e", sub="GY-31, OE, no LED pin", tsize=5)
srv = module(476, 62, 46, 32, "SG90 ×2 (claw)", [("GRIP", "T", .28), ("LIFT", "T", .72)], face="#2f6dc0",
             sub="GRIP 0–35 · LIFT 0–20", tsize=5)
key = module(534, 62, 56, 32, "KEYPAD 1×4", [("K1", "T", .14), ("K2", "T", .38), ("K3", "T", .62), ("K4", "T", .86),
             ("COM", "B", .5)], face="#c0392b", tsize=5.5)
for nm, k in (("S0", "5V"), ("S1", "GND"), ("OE", "GND"), ("VCC", "5V"), ("GND", "GND")):
    power_stub(tcs[nm], k)
power_stub(key["COM"], "GND")
for nm in ("GRIP", "LIFT"):
    pass
txt(499, 54, "each SG90: brown → GND, red → +5V5 rail (GRIP / LIFT header)", 3.4, "#333")


def down(pin, lane, tgt, y, col):
    wire(MP[pin], lane, tgt, col, vias=[(X(pin) + lane, y)])


down("D41", 12, tcs["S2"], 152, C["purple"])
down("D42", 16, tcs["S3"], 148, C["blue"])
down("D50", 8, tcs["OUT"], 144, C["green"])
down("D45", 24, srv["GRIP"], 136, C["orange"])
down("D46", 28, srv["LIFT"], 132, C["yellow"])
down("D47", 36, key["K1"], 128, C["red"])
down("D48", 44, key["K2"], 124, C["orange"])
down("D49", 52, key["K3"], 120, C["yellow"])
down("D53", 60, key["K4"], 116, C["green"])

# ------------------------------------------------------------------ bottom: battery divider and LEDs
vx = 228
ax.add_patch(FancyBboxPatch((204, 48), 182, 76, boxstyle="round,pad=0,rounding_size=2", fc="#fffbe6", ec="#c9b458",
                            lw=0.6, zorder=1.5))
txt(311, 120, "on the deck", 3.6, "#8a7a20")
resistor(vx, 96, "R1 20k", vertical=True)
resistor(vx, 70, "R2 10k", vertical=True)
draw_path([(vx, 101.5), (vx, 108)], C["purple"], 1.8); flag(vx, 110.6, "VBAT")
txt(vx - 4, 110.6, "switched 3S", 3.6, "#333", ha="right")
draw_path([(vx, 90.5), (vx, 75.5)], C["purple"])
draw_path(ortho([MP["A0"][0], (X("A0"), 84), (vx, 84)]), C["purple"]); dot(vx, 84, C["purple"])
draw_path([(vx, 64.5), (vx, RAIL["GND"])], C["black"], 1.8); dot(vx, RAIL["GND"], C["black"])
txt(vx - 4, 82, "A0 = battery ÷ 3\n(+ C4 100 nF)", 3.6, "#333", ha="right")
for k, (pin, col, name) in enumerate((("A1", C["blue"], "blue LED"), ("A2", C["green"], "green LED"))):
    x = 336 + k * 26
    draw_path(ortho([MP[pin][0], (X(pin), 106 - k * 6), (x, 106 - k * 6), (x, 92)]), col)
    resistor(x, 86.5, "330R", vertical=True)
    ax.add_patch(Circle((x, 68), 4.2, fc=col, ec="#000", lw=0.6, zorder=Z_WIRE + 2))
    draw_path([(x, 81), (x, 72.2)], col, 1.8)
    txt(x, 58, name, 3.8, "#333")
    draw_path([(x + 3, 64.5), (x + 3, RAIL["GND"])], C["black"], 1.6); dot(x + 3, RAIL["GND"], C["black"])

for nm, x, y in (("D9", 160, 330), ("D16", X("D16"), 300), ("D17", X("D17"), 300), ("D20", X("D20"), 290),
                 ("D21", X("D21"), 285), ("A0", X("A0"), 120), ("A1", X("A1"), 128), ("A2", X("A2"), 135)):
    tag(x, y, nm)
# ------------------------------------------------------------------ title + notes
txt(12, H - 10, "GuardianBot v4.6 — Arduino Mega 2560 wiring (Tinkercad-style)", 11, "#111", ha="left", weight="bold")
txt(12, H - 20, "Each coloured wire = one signal from a Mega pin to a module pin (pins from firmware/mega_body/pins.h). "
    "Round flags = power leads: red 5V and black G go to the base-deck bus, orange 5.5 = servo rail, pink 3V3, purple BAT.",
    5.0, "#333", ha="left")
txt(12, H - 28, "Not drawn: VNH5019 VIN/GND (battery → deck VNHP_L / VNHP_R), motor leads, both bucks, the S3's PWR lead, "
    "T21 tilt servo, ToF power. D43 (TCS LED) is not wired; D11, D44, D51 are free.", 5.0, "#333", ha="left")

fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mega_wiring_v46.png"), dpi=150, facecolor=fig.get_facecolor())
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mega_wiring_v46.pdf"), facecolor=fig.get_facecolor())
print("ok")
