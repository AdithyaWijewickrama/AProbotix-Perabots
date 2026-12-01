"""draw_s5_link.py - S5 full bench wiring (ESP32-S3 <-> Arduino Mega 1 + test parts) -> docs/images/esp32s3_s5_link_wiring.png
Pins are checked against esp32s3_selftest.ino and firmware/mega_body (pins.h, Serial2 = TX2 D16 / RX2 D17)."""
import os, re, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Arc, Polygon
HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.join(HERE, "..", "..")
OUT = os.path.join(FW, "..", "docs", "images", "esp32s3_s5_link_wiring.png")
ino = open(os.path.join(HERE, "esp32s3_selftest.ino")).read()
assert "#define LINK_RX_PIN 41" in ino and "#define LINK_TX_PIN 42" in ino and "LINK_BAUD 250000" in ino
assert "Serial2.begin(LINK_BAUD)" in open(os.path.join(FW, "mega_body", "mega_body.ino")).read()
P = open(os.path.join(FW, "mega_body", "pins.h")).read()
assert re.search(r"#define PIN_LED_BLUE\s+A1", P) and "PIN_KEY[4] = {47, 48, 49, 53}" in P
assert re.search(r"#define PIN_ENC_L_A\s+2\b", P) and re.search(r"#define PIN_ENC_L_B\s+3\b", P) and "SDA 20, SCL 21" in P

fig, ax = plt.subplots(figsize=(18, 11)); ax.set_xlim(0, 180); ax.set_ylim(-20, 104); ax.set_aspect("equal"); ax.axis("off")
RED, BLK, GRN, BLU, GRY, PUR, ORG = "#d62728", "#222", "#2ca02c", "#1f77b4", "#888", "#9467bd", "#ff7f0e"
def box(x, y, w, h, t, fc, ec, fs=12.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6", fc=fc, ec=ec, lw=2))
    ax.text(x + w / 2, y + h + 2, t, ha="center", fontsize=fs, weight="bold", color=ec)
def pin(x, y, n, side, fs=10):
    ax.plot(x, y, "s", ms=6, color="#333")
    ax.text(x + (1.3 if side == "r" else -1.3), y, n, ha="left" if side == "r" else "right", va="center", fontsize=fs, weight="bold")
def res(x, y, label, vertical=False, col=GRN):
    if vertical: ax.add_patch(Rectangle((x - 1, y - 3.5), 2, 7, fc="white", ec=col, lw=1.8, zorder=3))
    else: ax.add_patch(Rectangle((x - 3.5, y - 1), 7, 2, fc="white", ec=col, lw=1.8, zorder=3))
    ax.text(x + (2 if vertical else 0), y + (0 if vertical else 1.8), label, fontsize=10, color=col, weight="bold",
            ha="left" if vertical else "center", va="center" if vertical else "bottom")
def wire(pts, c, lw=2.2):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round")

ax.text(90, 101, "S5 – full bench wiring: ESP32-S3 ↔ Arduino Mega 1 (link test, key m)", ha="center", fontsize=16, weight="bold")

# ESP32-S3
box(4, 40, 22, 40, "ESP32-S3 N16R8\n(esp32s3_selftest)", "#eefaf0", "#1b7d3a")
pin(26, 72, "GPIO41 (RX)", "l"); pin(26, 60, "GPIO42 (TX)", "l"); pin(26, 46, "GND", "l")
ax.text(15, 36, "USB → PC (port marked USB)\nmonitor: l, then m", ha="center", va="top", fontsize=9, color=GRY)

# Mega
box(88, 10, 30, 76, "Arduino Mega 1\n(running mega_body)", "#eef3fb", "#1f4e9c")
L = {"TX2 (D16)": 72, "RX2 (D17)": 60, "GND": 46}
for n, y in L.items(): pin(88, y, n, "r")
R = {"5V": 82, "GND ": 78, "A1": 70, "D47 (K1)": 62, "D48 (K2)": 58, "D49 (K3)": 54, "D53 (K4)": 50,
     "D2 (enc A)": 40, "D3 (enc B)": 36, "D20 (SDA)": 24, "D21 (SCL)": 20}
for n, y in R.items(): pin(118, y, n, "l", fs=9.5)
ax.text(103, 6, "USB → PC (power + upload)", ha="center", fontsize=9, color=GRY)

# link: TX2 -> 1k -> node -> GPIO41 ; node -> 2.2k -> GND
wire([(88, 72), (66, 72)], GRN, 2.5); res(62, 72, "1k  (top)"); wire([(58.5, 72), (26, 72)], GRN, 2.5)
ax.plot(46, 72, "o", ms=6, color=GRN); wire([(46, 72), (46, 70)], GRN, 2); res(46, 66.5, "", vertical=True)
ax.text(44.5, 66.5, "2.2k (bottom)\nor 2 × 1k\nin series", fontsize=9.5, color=GRN, weight="bold", ha="right", va="center")
wire([(46, 63), (46, 61.2)], BLK, 2); wire([(46, 58.8), (46, 46)], BLK, 2); ax.plot(46, 46, "o", ms=6, color=BLK)
ax.text(57, 78, "divider: Mega 5 V → ~3.4 V (required – S3 pins are 3.3 V only)\nmeasure the middle point first: must be ≤ 3.5 V",
        fontsize=9.5, color=GRN, ha="center")
wire([(26, 60), (44.8, 60)], BLU, 2.5); wire([(47.2, 60), (88, 60)], BLU, 2.5)
ax.add_patch(Arc((46, 60), 2.4, 2.4, theta1=0, theta2=180, color=BLU, lw=2.5))
ax.text(70, 61.2, "GPIO42 → RX2 direct", fontsize=9.5, color=BLU, ha="center")
wire([(26, 46), (88, 46)], BLK, 3); ax.text(68, 47.2, "common GND (must be connected)", fontsize=9.5, ha="center")

# 5V / GND rails on the right
wire([(118, 82), (176, 82)], RED, 2); wire([(118, 78), (174, 78)], BLK, 2)
ax.text(150, 83.2, "5V rail", fontsize=9, color=RED); ax.text(150, 79.2, "GND rail", fontsize=9)

# blue LED: A1 -> 330R -> LED -> GND
wire([(118, 70), (128, 70)], BLU); res(132, 70, "330 Ω–1k", col=BLU); wire([(135.5, 70), (140, 70)], BLU)
ax.add_patch(Polygon([(140, 72), (140, 68), (144, 70)], fc="#3a7bd5", ec="#1f4e9c", zorder=3)); wire([(144, 72), (144, 68)], "#1f4e9c", 2)
ax.text(139, 73.2, "+ long leg", fontsize=8); wire([(144, 70), (148, 70), (148, 78)], BLK, 1.6); ax.plot(148, 78, "o", ms=5, color=BLK)
ax.text(151, 71.5, "blue LED: blinks twice a second = S3 → Mega works", fontsize=8.5, va="center", color="#1f4e9c")

# keypad
box(152, 48, 18, 16, "keypad 1×4", "#fff6e8", "#b36b00", fs=10.5)
for i, (k, y) in enumerate((("K1", 62), ("K2", 58), ("K3", 54), ("K4", 50))):
    wire([(118, y), (152, y)], ORG, 1.6); ax.text(154, y, k, fontsize=9, va="center", weight="bold")
ax.text(161, 55.5, "common\n→ GND", fontsize=8.5, va="center")
wire([(170.6, 55), (174, 55), (174, 78)], BLK, 1.6); ax.plot(174, 78, "o", ms=5, color=BLK)

# encoder
box(152, 31, 18, 11, "left N20 encoder (turn by hand)", "#eef3fb", "#1f4e9c", fs=9.5)
wire([(118, 40), (152, 40)], PUR, 1.6); wire([(118, 36), (152, 36)], PUR, 1.6)
ax.text(154, 40, "A", fontsize=9, va="center", weight="bold"); ax.text(154, 36, "B", fontsize=9, va="center", weight="bold")
ax.text(153.5, 32.8, "VCC → 5V rail, GND → GND rail", fontsize=7.5, color=GRY)
ax.text(136, 41.2, "motor power not needed", fontsize=8, color=GRY, ha="center")

# OLED
box(152, 14, 18, 11, "OLED (optional)", "#f6efff", "#6a3d9a", fs=10)
wire([(118, 24), (152, 24)], PUR, 1.6); wire([(118, 20), (152, 20)], PUR, 1.6)
ax.text(154, 24, "SDA", fontsize=9, va="center", weight="bold"); ax.text(154, 20, "SCL", fontsize=9, va="center", weight="bold")
ax.text(153.5, 15.8, "VCC → 5V, GND → GND", fontsize=7.5, color=GRY); ax.text(161, 11, "shows \"S3 LINK OK\"", fontsize=8.5, color="#6a3d9a", ha="center")

# loopback inset
box(32, 14, 26, 13, "Step 1: loopback (key l) – Mega NOT connected", "#fff6e8", "#b36b00", fs=10.5)
ax.text(36, 23.5, "GPIO42", fontsize=10, weight="bold"); ax.text(36, 17, "GPIO41", fontsize=10, weight="bold")
wire([(48, 24), (52, 24), (52, 17.5), (48, 17.5)], PUR, 3); ax.text(53.5, 20.8, "jumper", fontsize=9, color=PUR, va="center")

notes = ["Order: 1) upload mega_body to the Mega  2) upload esp32s3_selftest to the S3  3) l with the jumper  4) wire as shown, measure the divider middle point  5) m.",
         "During m (10 s): press K1..K4, turn the wheel.  Pass: ~50 msg/s, 0 bad, ≤ 2 lost, all keys 'yes', wheel turned 'yes', blue LED blinks.",
         "Not needed for S5: battery, motors, motor driver, ToF, gyro (battery reads ~0 mV, gyro / ToF show '--': expected).",
         "Pins checked against esp32s3_selftest.ino (GPIO41/42, 250 000 baud) and mega_body/pins.h (A1, D47-49/53, D2/D3, D20/21, Serial2 D16/D17)."]
for i, t in enumerate(notes): ax.text(2, -5 - i * 3.6, t, fontsize=10.5, color="#b00" if i == 1 else "#222")
os.makedirs(os.path.dirname(OUT), exist_ok=True); fig.savefig(OUT, dpi=100, bbox_inches="tight"); print("written", os.path.normpath(OUT))
