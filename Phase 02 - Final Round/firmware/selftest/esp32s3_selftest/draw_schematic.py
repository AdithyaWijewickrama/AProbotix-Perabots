"""draw_schematic.py - ESP32-S3 bench wiring (Phase S) -> docs/images/esp32s3_selftest_schematic.png
Pins are read from cam_ov7670.h and esp32s3_selftest.ino and checked before drawing."""
import os, re, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "docs", "images", "esp32s3_selftest_schematic.png")
cam = {k: int(v) for k, v in re.findall(r"#define CAM_PIN_(\w+)\s+(\d+)", open(os.path.join(HERE, "cam_ov7670.h")).read())}
ino = open(os.path.join(HERE, "esp32s3_selftest.ino")).read()
assert cam == dict(D0=11, D1=9, D2=8, D3=10, D4=12, D5=18, D6=17, D7=16, PCLK=13, VSYNC=6, HREF=7, XCLK=15, SIOD=4, SIOC=5), cam
assert "#define LINK_RX_PIN 41" in ino and "#define LINK_TX_PIN 42" in ino and "#define TILT_PIN 21" in ino

fig, ax = plt.subplots(figsize=(15, 10.5)); ax.set_xlim(0, 150); ax.set_ylim(-14, 100); ax.set_aspect("equal"); ax.axis("off")
RED, BLK, BLU, ORG, GRN, PUR = "#d62728", "#222", "#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd"
def box(x, y, w, h, t, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6", fc=fc, ec=ec, lw=2)); ax.text(x + w / 2, y + h + 2, t, ha="center", fontsize=12, weight="bold", color=ec)
def pin(x, y, n, side):
    ax.plot(x, y, "s", ms=5, color="#333"); ax.text(x + (1.2 if side == "r" else -1.2), y, n, ha="left" if side == "r" else "right", va="center", fontsize=8.5, weight="bold")
def wire(pts, c, lw=1.8, lab=None, at=None):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw)
    if lab: ax.text(at[0], at[1], lab, fontsize=7.5, color=c, ha="center", va="bottom", bbox=dict(fc="white", ec="none", pad=0.3))
ax.text(75, 97, "GuardianBot v4.2 – ESP32-S3 N16R8 bench test (esp32s3_selftest, test bench, brain)", ha="center", fontsize=15, weight="bold")

# OV7670 (left), S3 (middle)
box(4, 22, 20, 66, "OV7670 (18 pins)", "#eef3fb", "#1f4e9c")
box(58, 10, 22, 80, "ESP32-S3 N16R8", "#eefaf0", "#1b7d3a")
order = ["3V3", "GND", "SIOC", "SIOD", "VSYNC", "HREF", "PCLK", "XCLK", "D7", "D6", "D5", "D4", "D3", "D2", "D1", "D0", "RESET", "PWDN"]
ys = {n: 86 - i * 3.6 for i, n in enumerate(order)}
for n in order: pin(24, ys[n], n, "l")
for n in order[2:16]:
    g = cam[n]; y = ys[n]; pin(58, y, f"GPIO{g}", "r")
    c = PUR if n in ("SIOC", "SIOD") else (ORG if n in ("PCLK", "XCLK", "VSYNC", "HREF") else BLU)
    wire([(24, y), (58, y)], c)
wire([(24, ys["3V3"]), (58, ys["3V3"])], RED, 2.2, "3V3 (S3 3V3 pin)", (31, ys["3V3"] + 0.2)); pin(58, ys["3V3"], "3V3", "r")
wire([(24, ys["GND"]), (58, ys["GND"])], BLK, 2.2); pin(58, ys["GND"], "GND", "r")
# pull-ups
for n, x in (("SIOC", 44), ("SIOD", 50)):
    ax.add_patch(Rectangle((x - 0.9, ys["3V3"] - 6.6 + (0 if n == "SIOC" else 0)), 1.8, 4, fc="white", ec=PUR, lw=1.5))
    ax.plot([x, x], [ys["3V3"], ys["3V3"] - 2.6], color=RED, lw=1.4); ax.plot([x, x], [ys["3V3"] - 6.6, ys[n]], color=PUR, lw=1.4)
    ax.plot(x, ys[n], "o", ms=4, color=PUR); ax.plot(x, ys["3V3"], "o", ms=4, color=RED)
ax.text(47, ys["3V3"] + 1.6, "2 × 4.7k pull-ups", fontsize=7.5, color=PUR, ha="center")
wire([(24, ys["RESET"]), (30, ys["RESET"]), (30, ys["3V3"] - 1), (24, ys["3V3"] - 1)], RED, 1.2)
ax.text(31, ys["RESET"] + 1.5, "RESET → 3V3", fontsize=7.5, color=RED)
wire([(24, ys["PWDN"]), (32, ys["PWDN"]), (32, 16), (58, 16)], BLK, 1.2, "PWDN → GND", (38, 16.2)); pin(58, 16, "GND", "r")

# right side of S3: tilt servo, link
pin(80, 70, "GPIO21", "l"); pin(80, 48, "GPIO41 (RX)", "l"); pin(80, 40, "GPIO42 (TX)", "l"); pin(80, 24, "GND", "l"); pin(80, 80, "5V (USB)", "l")
box(118, 66, 22, 14, "SG90 tilt servo", "#fff6e8", "#b36b00")
for n, y in (("signal (orange)", 76), ("+ (red)", 72), ("− (brown)", 68)): pin(118, y, n, "r")
wire([(80, 70), (100, 70), (100, 76), (118, 76)], ORG, 2, "GPIO21 → signal", (100, 76.3))
wire([(118, 72), (108, 72), (108, 86), (138, 86)], RED, 1.6); ax.text(123, 87, "+5.5 V servo rail (or a 5 V\nsupply ≥1 A; not the S3 5V pin)", fontsize=7.5, color=RED, ha="center")
wire([(118, 68), (104, 68), (104, 24)], BLK, 1.6)
box(118, 22, 22, 32, "Arduino Mega 1\n(mega_body or mega_selftest)", "#eefaf0", "#1b7d3a")
pin(118, 48, "TX2 (D16)", "r"); pin(118, 40, "RX2 (D17)", "r"); pin(118, 28, "GND", "r")
# divider on Mega TX2 -> GPIO41
wire([(118, 48), (106, 48)], GRN, 2)
ax.add_patch(Rectangle((98, 47.1), 8, 1.8, fc="white", ec=GRN, lw=1.5)); ax.text(102, 50, "1k8", fontsize=8, ha="center", color=GRN)
wire([(98, 48), (80, 48)], GRN, 2); ax.plot(92, 48, "o", ms=4, color=GRN)
ax.add_patch(Rectangle((91.1, 41.5 - 8), 1.8, 6, fc="white", ec=GRN, lw=1.5)); ax.text(89.5, 36.5, "3k3", fontsize=8, ha="right", color=GRN)
ax.plot([92, 92], [48, 39.5], color=GRN, lw=1.5); ax.plot([92, 92], [33.5, 24], color=BLK, lw=1.5)
ax.text(84, 53, "5 V → 3.2 V divider (must have!)", fontsize=7.5, color=GRN)
wire([(80, 40), (91, 40)], BLU, 2); wire([(93, 40), (118, 40)], BLU, 2, "GPIO42 → RX2 (3.3 V is OK)", (105, 40.3))
wire([(80, 24), (118, 24), (118, 28)], BLK, 2, "common GND", (99, 24.3))
ax.text(129, 18, "loopback test (key l):\njumper GPIO42 → GPIO41,\nMega not connected", fontsize=8, ha="center", color="#555", va="top")

notes = ["OV7670: 3V3 only (never 5 V). Keep the camera leads short (≤10 cm, flat ribbon). Stripes in the picture → CAM_XCLK_HZ 8 MHz.",
         "The S3's pins are 3.3 V: the Mega's TX2 must go through the 1k8 / 3k3 divider. On the robot the PCB deck has the divider and the shifter.",
         "Do not use GPIO 35/36/37 (PSRAM), 19/20 (USB), 0/3/45/46 (strapping). Pins checked against cam_ov7670.h and esp32s3_selftest.ino.",
         "Plug the USB cable into the port marked USB (or COM for upload if USB doesn't show up). Guide: sensor test guide, Phase S."]
for i, t in enumerate(notes): ax.text(4, -3 - i * 2.6, t, fontsize=9.5, color="#b00" if i < 2 else "#222")
os.makedirs(os.path.dirname(OUT), exist_ok=True); fig.savefig(OUT, dpi=105, bbox_inches="tight"); print("written", os.path.normpath(OUT))
