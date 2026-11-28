"""draw_schematic.py - wiring schematics of the N20 motor tester:
  DRV8833 -> docs/images/n20_motor_tester_schematic.png
  MC33926 -> docs/images/n20_motor_tester_mc33926_schematic.png
Checks the Mega pins against pins.h (the same file the sketch uses) before drawing."""
import os
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "docs", "images", "n20_motor_tester_schematic.png")


def pins():
    src = open(os.path.join(HERE, "pins.h")).read()
    d = dict(re.findall(r"#define (PIN_\w+)\s+(\d+)", src))
    return {k: int(v) for k, v in d.items()}


P = pins()
assert (P["PIN_DRV_SLEEP"], P["PIN_AIN1"], P["PIN_AIN2"], P["PIN_BIN1"], P["PIN_BIN2"]) == (4, 5, 6, 7, 8)
assert (P["PIN_ENC_L_A"], P["PIN_ENC_L_B"], P["PIN_ENC_R_A"], P["PIN_ENC_R_B"]) == (2, 3, 18, 19)
ino = open(os.path.join(HERE, "n20_motor_test.ino")).read()
assert "PIN_FB[2] = {A3, A4}, PIN_SF[2] = {12, 11}" in ino and "442" in ino
assert "isrA" in ino and "PIN_AIN1" in ino and "500" in ino          # sketch uses these pins, 0.5 s safety stop

fig, ax = plt.subplots(figsize=(15, 9.6))
ax.set_xlim(0, 148)
ax.set_ylim(0, 96)
ax.set_aspect("equal")
ax.axis("off")
RED, BLK, BLU, PUR, ORG, GRN, GRY = "#d62728", "#222222", "#1f77b4", "#9467bd", "#ff7f0e", "#2ca02c", "#888888"


def box(x, y, w, h, title, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6", fc=fc, ec=ec, lw=2))
    ax.text(x + w / 2, y + h + 2.2, title, ha="center", fontsize=12, weight="bold", color=ec)


def pin(x, y, name, side, col="#333"):
    ax.plot(x, y, "s", ms=6, color=col)
    ax.text(x + (1.2 if side == "r" else -1.2), y, name, ha="left" if side == "r" else "right", va="center",
            fontsize=9, weight="bold")


def wire(pts, col, lw=2.2, label=None, lpos=None):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=col, lw=lw, solid_capstyle="round")
    if label:
        lx, ly = lpos
        ax.text(lx, ly, label, fontsize=8, color=col, ha="center", va="bottom", bbox=dict(fc="white", ec="none", pad=0.5))


def dot(x, y, col):
    ax.add_patch(Circle((x, y), 0.6, color=col))


ax.text(75, 93.5, "GuardianBot v4.2 – N20 motor tester wiring (n20_motor_test + n20_tester_gui.py)",
        ha="center", fontsize=15, weight="bold")

# ---------------- Arduino Mega
box(4, 8, 24, 70, "Arduino Mega 1", "#eefaf0", "#1b7d3a")
mega = {"5V": 74, "GND": 70, "D2 (INT4)": 62, "D3 (INT5)": 58, "D4": 50, "D5 (PWM)": 46, "D6 (PWM)": 42,
        "D7 (PWM)": 34, "D8 (PWM)": 30, "D18 (INT3)": 22, "D19 (INT2)": 18, "GND ": 12}
for n, y in mega.items():
    pin(28, y, n, "l")
ax.text(1, 43, "USB \u2192 PC\n(n20_tester_gui.py)", ha="center", fontsize=8.5, color="#1b7d3a", rotation=90, va="center")

# ---------------- DRV8833
box(62, 18, 22, 36, "DRV8833 carrier", "#fff6e8", "#b36b00")
drv_l = {"SLP (nSLEEP)": 50, "AIN1": 46, "AIN2": 42, "BIN1": 34, "BIN2": 30}
drv_r = {"AOUT1": 50, "AOUT2": 46, "BOUT1": 38, "BOUT2": 34, "VM": 26, "GND": 22}
for n, y in drv_l.items():
    pin(62, y, n, "r")
for n, y in drv_r.items():
    pin(84, y, n, "l")

# ---------------- N20 motor (channel A): encoder pins on top, motor pins in line with AOUT1/AOUT2
box(114, 42, 26, 32, "N20 motor + encoder (6 wires)", "#eef3fb", "#1f4e9c")
mot = {"VCC": 70, "GND": 66, "A": 62, "B": 58, "M1 (red)": 50, "M2 (white)": 46}
for n, y in mot.items():
    pin(114, y, n, "r")

# ---------------- battery / fuse / switch
box(112, 4, 28, 14, "", "#f6efff", "#6a3d9a")
ax.text(126, 7.5, "2S LiPo 7.4 V", fontsize=12, color="#6a3d9a", ha="center", va="center", weight="bold")
ax.text(120, 14, "+", fontsize=16, color=RED, ha="center", va="center", weight="bold")
ax.text(135, 14, "\u2212", fontsize=16, color=BLK, ha="center", va="center", weight="bold")

# encoder: lanes over the top
wire([(28, 74), (40, 74), (40, 84), (110, 84), (110, 70), (114, 70)], RED, label="encoder VCC = Mega 5 V", lpos=(75, 84.4))
wire([(28, 70), (44, 70), (44, 81), (108, 81), (108, 66), (114, 66)], BLK, label="encoder GND", lpos=(75, 81.4))
wire([(28, 62), (48, 62), (48, 78), (106, 78), (106, 62), (114, 62)], BLU, label="encoder A \u2192 D2", lpos=(75, 78.4))
wire([(28, 58), (52, 58), (52, 75), (104, 75), (104, 58), (114, 58)], BLU, label="encoder B \u2192 D3", lpos=(75, 75.4))
# motor power, straight; optional ammeter in M1
wire([(84, 50), (114, 50)], ORG)
wire([(84, 46), (114, 46)], ORG)
ax.add_patch(Circle((99, 50), 2.3, fc="white", ec=GRY, lw=1.5, ls="--"))
ax.text(99, 50, "A", ha="center", va="center", fontsize=10, color=GRY, weight="bold")
ax.text(99, 53.2, "multimeter 10 A (optional)", ha="center", fontsize=7.5, color=GRY)
# logic to the DRV
wire([(28, 50), (62, 50)], GRN, label="SLP", lpos=(45, 50.3))
wire([(28, 46), (62, 46)], GRN, label="AIN1", lpos=(45, 46.3))
wire([(28, 42), (62, 42)], GRN, label="AIN2", lpos=(45, 42.3))
wire([(28, 34), (62, 34)], GRN, lw=1.4, label="BIN1 (channel B)", lpos=(45, 34.3))
wire([(28, 30), (62, 30)], GRN, lw=1.4, label="BIN2 (channel B)", lpos=(45, 30.3))
ax.text(88, 36, "BOUT1/2 \u2192 2nd motor\n(channel B: encoder\nA \u2192 D18, B \u2192 D19)", fontsize=7.5, color="#555",
        va="center")
# battery + -> switch -> fuse -> VM ; battery - -> DRV GND and Mega GND
wire([(120, 18), (120, 26), (84, 26)], PUR)
ax.text(86, 27.6, "battery +", fontsize=8, color=PUR)
ax.add_patch(plt.Rectangle((105, 24.8), 6, 2.4, fc="white", ec=PUR, lw=1.5, zorder=3))
ax.text(108, 22.6, "fuse 5 A", fontsize=8, ha="center", color=PUR)
ax.plot([93, 95.5], [26, 27.8], color=PUR, lw=2.2, zorder=3)
ax.add_patch(plt.Rectangle((92.6, 25.4), 1.2, 1.2, fc="white", ec="white", zorder=2))
ax.text(94.5, 22.6, "switch", fontsize=8, ha="center", color=PUR)
wire([(132, 18), (132, 22), (84, 22)], BLK)
dot(132, 22, BLK)
wire([(132, 22), (144, 22), (144, 1), (32, 1), (32, 12), (28, 12)], BLK, label="battery \u2212 = GND, joined to the Mega GND", lpos=(80, 1.4))

notes = [
    "Channel A (default in the GUI): motor on AOUT1/AOUT2, encoder A → D2, B → D3.  Channel B: BOUT1/BOUT2, encoder D18/D19.",
    "Motor power comes from the battery through the 5 A fuse and the switch – never from the Mega's 5V.  Encoder VCC = Mega 5V.",
    "Join battery −, DRV8833 GND and Mega GND.  The motor stops 0.5 s after the PC goes quiet; STOP / Space in the GUI.",
    "Pins checked against firmware/mega_body/pins.h.  Guide: sensor test guide, sections A7, A8 and A13.",
]
for i, t in enumerate(notes):
    ax.text(4, -2.5 - i * 2.4, t, fontsize=10, color="#b00" if i == 1 else "#222")
ax.set_ylim(-11, 96)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
fig.savefig(OUT, dpi=110, bbox_inches="tight")
print("written", os.path.normpath(OUT))


# ============================================================ MC33926 version
OUT2 = os.path.join(HERE, "..", "..", "..", "docs", "images", "n20_motor_tester_mc33926_schematic.png")
fig, ax = plt.subplots(figsize=(15, 10.4))
ax.set_xlim(0, 148)
ax.set_aspect("equal")
ax.axis("off")
ax.text(75, 93.5, "GuardianBot v4.2 – N20 motor tester with the MC33926 dual carrier (current sense)",
        ha="center", fontsize=15, weight="bold")

box(4, 6, 24, 74, "Arduino Mega 1", "#eefaf0", "#1b7d3a")
mega = {"5V": 76, "GND": 72, "D2 (INT4)": 64, "D3 (INT5)": 60, "D4": 52, "D5 (PWM)": 48, "D6 (PWM)": 44,
        "A3": 36, "D12": 32, "GND ": 10}
for n, y in mega.items():
    pin(28, y, n, "l")
ax.text(1, 43, "USB → PC\n(n20_tester_gui.py, Driver = MC33926)", ha="center", fontsize=8.5, color="#1b7d3a",
        rotation=90, va="center")

box(62, 14, 24, 46, "MC33926 dual carrier", "#fff6e8", "#b36b00")
mc_l = {"EN": 56, "M1IN1": 52, "M1IN2": 48, "M1FB": 36, "M1nSF": 32, "M1D1": 26, "M1nD2": 22, "VDD": 18}
mc_r = {"M1OUT1": 52, "M1OUT2": 48, "VIN": 28, "GND": 24, "GND (logic)": 18}
for n, y in mc_l.items():
    pin(62, y, n, "r")
for n, y in mc_r.items():
    pin(86, y, n, "l")

box(114, 42, 26, 32, "N20 motor + encoder (6 wires)", "#eef3fb", "#1f4e9c")
mot = {"VCC": 70, "GND": 66, "A": 62, "B": 58, "M1 (red)": 52, "M2 (white)": 48}
for n, y in mot.items():
    pin(114, y, n, "r")

box(112, 2, 28, 14, "", "#f6efff", "#6a3d9a")
ax.text(126, 5.5, "2S LiPo 7.4 V", fontsize=12, color="#6a3d9a", ha="center", va="center", weight="bold")
ax.text(120, 12, "+", fontsize=16, color=RED, ha="center", va="center", weight="bold")
ax.text(135, 12, "−", fontsize=16, color=BLK, ha="center", va="center", weight="bold")

# 5 V and GND rails from the Mega (top lanes) to the encoder; 5 V also to VDD / nD2, GND to D1 / logic GND
wire([(28, 76), (40, 76), (40, 86), (110, 86), (110, 70), (114, 70)], RED, label="encoder VCC = Mega 5 V", lpos=(78, 86.4))
wire([(28, 72), (44, 72), (44, 83), (108, 83), (108, 66), (114, 66)], BLK, label="encoder GND", lpos=(78, 83.4))
wire([(28, 64), (48, 64), (48, 80), (106, 80), (106, 62), (114, 62)], BLU, label="encoder A → D2", lpos=(78, 80.4))
wire([(28, 60), (52, 60), (52, 77), (104, 77), (104, 58), (114, 58)], BLU, label="encoder B → D3", lpos=(78, 77.4))
# logic
wire([(28, 52), (36, 52), (36, 56), (62, 56)], GRN, label="D4 → EN (high = on)", lpos=(49, 56.3))
wire([(28, 48), (38, 48), (38, 52), (62, 52)], GRN, label="D5 → IN1 (PWM)", lpos=(50, 52.3))
wire([(28, 44), (40, 44), (40, 48), (62, 48)], GRN, label="D6 → IN2 (PWM)", lpos=(51, 48.3))
wire([(28, 36), (62, 36)], ORG, label="M1FB → A3 (0.525 V per A)", lpos=(45, 36.3))
wire([(28, 32), (62, 32)], PUR, label="M1nSF → D12 (low = fault)", lpos=(45, 32.3))
# 5 V tap for VDD and nD2 (from the Mega 5V rail at x=40)
dot(34, 76, RED)
wire([(34, 76), (34, 68), (56, 68), (56, 22), (62, 22)], RED, lw=1.6)
wire([(56, 18), (62, 18)], RED, lw=1.6)
wire([(56, 22), (56, 18)], RED, lw=1.6)
dot(56, 22, RED)
ax.text(57, 66.5, "5 V → VDD and M1nD2", fontsize=7.5, color=RED)
# GND tap for D1 and logic GND
wire([(28, 10), (58, 10), (58, 26), (62, 26)], BLK, lw=1.6)
dot(58, 10, BLK)
ax.text(46, 11.2, "GND → M1D1", fontsize=7.5, color=BLK)
wire([(86, 18), (92, 18), (92, 10), (58, 10)], BLK, lw=1.6)
dot(92, 10, BLK)
# motor outputs
wire([(86, 52), (114, 52)], ORG)
wire([(86, 48), (114, 48)], ORG)
ax.text(100, 54.5, "motor M1 / M2", fontsize=8, ha="center", color=ORG)
# battery + -> switch -> fuse -> VIN ; battery - -> GND -> Mega GND
wire([(120, 16), (120, 28), (86, 28)], PUR)
ax.text(88, 29.6, "battery +", fontsize=8, color=PUR)
ax.add_patch(plt.Rectangle((106, 26.8), 6, 2.4, fc="white", ec=PUR, lw=1.5, zorder=3))
ax.text(109, 24.6, "fuse 5 A", fontsize=8, ha="center", color=PUR)
ax.plot([95, 97.5], [28, 29.8], color=PUR, lw=2.2, zorder=3)
ax.add_patch(plt.Rectangle((94.6, 27.4), 1.2, 1.2, fc="white", ec="white", zorder=2))
ax.text(96.5, 24.6, "switch", fontsize=8, ha="center", color=PUR)
wire([(132, 16), (132, 24), (86, 24)], BLK)
wire([(92, 24), (92, 18)], BLK, lw=1.6)
dot(92, 24, BLK)
dot(92, 18, BLK)
ax.text(75, 7.2, "battery −, carrier GND and Mega GND all joined", fontsize=8, ha="center", color=BLK,
        bbox=dict(fc="white", ec="none", pad=0.5))
ax.text(89, 40, "M2 side (channel B):\nM2IN1 ← D7, M2IN2 ← D8\nM2FB → A4, M2nSF → D11\nM2D1 → GND, M2nD2 → 5 V\nencoder D18 / D19",
        fontsize=7.5, color="#555", va="center")

notes = [
    "Channel A: motor on M1OUT1/M1OUT2, encoder A → D2, B → D3.  Pick “MC33926 (current sense)” in the GUI's Driver box.",
    "Motor power comes from the battery through the 5 A fuse and the switch into VIN – never from the Mega's 5V.",
    "D1 → GND and nD2 → 5 V (else the outputs stay off).  Leave INV, SLEW unconnected.  PWM 18 kHz (MC33926 max 20 kHz).",
    "FB reads the motor current while the PWM is on: the GUI shows motor A, battery A (≈ motor A × duty) and power.",
    "Pins checked against pins.h and n20_motor_test.ino.  Guide: sensor test guide, section A13.",
]
for i, t in enumerate(notes):
    ax.text(4, -3.5 - i * 2.4, t, fontsize=10, color="#b00" if i in (1, 2) else "#222")
ax.set_ylim(-16, 96)
fig.savefig(OUT2, dpi=110, bbox_inches="tight")
print("written", os.path.normpath(OUT2))
