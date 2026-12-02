"""
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.

perf_layout.py - GuardianBot v4.2 prototype, PERFBOARD version (9 x 15 cm, 2.54 mm pads, no strips).

The perfboard does the job of the PCB deck: it lies on the plastic mid deck and the Arduino Mega plugs onto it
UPSIDE-DOWN on long-pin male headers, 11 mm above it, exactly as on the PCB (hardware/cad/deck_v4/deck_design.py).
76 of the Mega's 86 header pins are on the 2.54 mm grid. The off-grid 10-pin header (D8..D13, GND, AREF, SDA, SCL)
is not: a 4-pin long header goes into its D8..D11 sockets and its pins drop through a slot cut in the perfboard,
and the wires are soldered to them underneath. Every sensor / servo / power plug is a straight male header
standing in front of or behind the Mega (Dupont leads to the modules).

Hole names: R1..R34 from the FRONT edge, C1..C55 from the LEFT edge (robot frame, top view).
Writes: perf_layout_top.png / perf_layout_bottom.png (enlarged), perf_layout.pdf (1:1 top + bottom + enlarged),
        perf_netlist.md (every wire, net by net).
Run:  python perf_layout.py   (checks every pin, net and clearance first; stops on any error)
"""
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.

import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad", "deck_v4"))
import deck_design as DD  # noqa: E402

P = 2.54
X0, Y0 = 24.13, 22.86          # hole (k=0, m=0) = the Mega's NC pin, upside-down (robot frame, mm)
K_MIN, K_MAX, M_MIN, M_MAX = -26, 7, -36, 18
R_BOARD = 70.0                 # cut the board to this circle (deck is 72) and to |x| <= 45
MEGA_X, MEGA_Y = 26.67, 50.8   # Mega outline half sizes (upside-down, long side along y)


def xy(k, m):
    return X0 + P * k, Y0 + P * m


def hole_name(k, m):
    if abs(m - round(m)) > 1e-6:
        return "slot"
    return "R%dC%d" % (8 - k, 19 - int(round(m)))


# ------------------------------------------------------------------ the Mega's pins on the board
def mega_pins():
    """
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.
name -> (k, m); off-grid pins get fractional m."""
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.

    out = {}
    for n, (u, v) in DD.MEGA_UV.items():
        x, y = 26.67 - v, 50.8 - u                     # upside-down mapping used by the PCB
        out[n] = ((x - X0) / P, (y - Y0) / P)
    return out


MEGA = mega_pins()
OFFGRID = {n for n, (k, m) in MEGA.items() if abs(m - round(m)) > 1e-6}
SLOT_PINS = ("D8", "D9", "D10", "D11")

# Mega pin -> net (only the pins the robot uses)
MEGA_NET = {
    "5V1": "+5V", "GND2": "GND", "GND3": "GND", "GND5": "GND", "GND6": "GND",
    "A0": "VDIV", "A1": "LED_B", "A2": "LED_G",
    "D2": "ENC_LA", "D3": "ENC_LB", "D4": "DRV_SLP", "D5": "AIN1", "D6": "AIN2", "D7": "BIN1",
    "D8": "BIN2", "D9": "BUZ", "D10": "ECHO_F", "D11": "ECHO_B",
    "D16": "MEGA_TX2", "D17": "MEGA_RX2", "D18": "ENC_RA", "D19": "ENC_RB", "D20": "SDA", "D21": "SCL",
    "D22": "QTR1", "D23": "QTR2", "D24": "QTR3", "D25": "QTR4", "D26": "QTR5", "D27": "QTR6", "D28": "QTR7",
    "D29": "QTR8", "D30": "XS_F", "D31": "XS_FL", "D32": "XS_FR", "D33": "XS_LF", "D34": "XS_LR", "D35": "XS_RF",
    "D36": "XS_RR", "D37": "XS_B", "D38": "QTR_LED", "D39": "TRIG_F", "D40": "TRIG_B", "D41": "TCS_S2",
    "D42": "TCS_S3", "D43": "TCS_LED_FLOOR", "D44": "TCS_LED_FRONT", "D45": "SERVO_L", "D46": "SERVO_R",
    "D47": "KEY1", "D48": "KEY2", "D49": "KEY3", "D50": "TCS_OUT_FLOOR", "D51": "TCS_OUT_FRONT", "D53": "KEY4",
}

# ------------------------------------------------------------------ parts: (ref, kind, [(k, m, net)], note)
PARTS = []


def hdr(ref, k, m0, nets, note, along="m"):
    """
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.
Straight male header. along='m': pins left -> right (m decreasing); along='k': front -> back (k decreasing)."""
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.

    pins = [(k, m0 - i, n) if along == "m" else (k - i, m0, n) for i, n in enumerate(nets)]
    PARTS.append((ref, "hdr", pins, note))


def part(ref, kind, pins, note):
    PARTS.append((ref, kind, pins, note))


TOF = ["+5V", "GND", "SDA", "SCL"]
# ---- FRONT (in front of the Mega, x 29..42 mm)
hdr("TFL", 7, 8, TOF + ["XS_FL"], "ToF front-left: VIN GND SDA SCL XSHUT")
hdr("TF", 7, 2, TOF + ["XS_F"], "ToF front")
hdr("TFR", 7, -4, TOF + ["XS_FR"], "ToF front-right")
hdr("US_F", 7, -10, ["+5V", "TRIG_F", "ECHO_F", "GND"], "HC-SR04 front: VCC TRIG ECHO GND")
hdr("QTR", 7, -15, ["+5V", "GND", "QTR_LED"] + ["QTR%d" % i for i in range(1, 9)], "QTR-8RC: VCC GND LEDON 1..8")
hdr("TCS_FLOOR", 5, 8, ["+5V", "GND", "+5V", "GND", "TCS_S2", "TCS_S3", "TCS_OUT_FLOOR", "TCS_LED_FLOOR"],
    "floor TCS3200: VCC GND S0 S1 S2 S3 OUT LED")
hdr("TCS_FRONT", 5, -1, ["+5V", "GND", "+5V", "GND", "TCS_S2", "TCS_S3", "TCS_OUT_FRONT", "TCS_LED_FRONT"],
    "front TCS3200: VCC GND S0 S1 S2 S3 OUT LED")
hdr("GYRO", 5, -10, ["+5V", "GND", "SDA", "SCL"], "GY-50: VCC GND SDA SCL")
hdr("DRV_C", 5, -15, ["DRV_SLP", "AIN1", "AIN2", "BIN1", "BIN2", "GND"], "DRV8833: SLP AIN1 AIN2 BIN1 BIN2 GND")
hdr("DRV_P", 5, -22, ["VBAT", "GND"], "DRV8833: VIN GND")
hdr("BAT", 3, 14, ["VBAT", "GND"], "from the fuse + switch (2S LiPo)")
hdr("BK5in", 3, 11, ["VBAT", "GND"], "LM2596 IN+ IN-")
hdr("BK6in", 3, 8, ["VBAT", "GND"], "HW-319 IN+ IN-")
hdr("BK5out", 3, 5, ["+5V", "GND"], "LM2596 OUT+ OUT- (set to 5.0 V first)")
hdr("BK6out", 3, 2, ["+5V5", "GND"], "HW-319 OUT+ OUT- (set to 5.5 V first)")
part("R1", "res", [(3, -1, "VBAT"), (3, -4, "VDIV")], "20k")
part("R2", "res", [(3, -5, "VDIV"), (3, -8, "GND")], "10k")
part("C4", "cer", [(2, -5, "VDIV"), (2, -6, "GND")], "100nF")
part("R7", "res", [(3, -10, "LED_B"), (3, -13, "LED_BA")], "330R")
part("R8", "res", [(2, -11, "LED_G"), (2, -14, "LED_GA")], "330R")
hdr("LEDS", 3, -15, ["LED_BA", "LED_GA", "GND"], "blue LED +, green LED +, common -")
hdr("OLED", 3, -19, ["+5V", "GND", "SDA", "SCL"], "OLED: VCC GND SDA SCL")
hdr("S3PWR", 3, -24, ["+5V", "GND"], "ESP32-S3 5V / GND (unplug while the S3 is on USB)")
# ---- REAR (behind the Mega, x -29..-42 mm; rows -24..-26 only between the gripper servos)
hdr("ENC_L", -21, 9, ["+5V", "GND", "ENC_LA", "ENC_LB"], "left encoder: VCC GND A B")
hdr("TLF", -21, 4, TOF + ["XS_LF"], "ToF left-front")
hdr("TLR", -21, -2, TOF + ["XS_LR"], "ToF left-rear")
hdr("SV_L", -21, -8, ["GND", "+5V5", "SERVO_L"], "left gripper servo: brown red orange")
hdr("TILT", -21, -12, ["GND", "+5V5", "TILT_SIG"], "SG90 tilt servo: brown red orange")
hdr("T21", -21, -15, ["TILT_SIG"], "1 pin: Dupont to ESP32-S3 GPIO21")
hdr("SV_R", -21, -17, ["GND", "+5V5", "SERVO_R"], "right gripper servo: brown red orange")
hdr("ENC_R", -21, -21, ["+5V", "GND", "ENC_RA", "ENC_RB"], "right encoder: VCC GND A B")
hdr("US_B", -21, -25, ["+5V", "TRIG_B", "ECHO_B", "GND"], "HC-SR04 back: VCC TRIG ECHO GND")
hdr("TB", -9, -31, TOF + ["XS_B"], "ToF back", along="k")
hdr("KEYPAD", -23, -2, ["GND", "KEY1", "KEY2", "KEY3", "KEY4"], "keypad: COM K1 K2 K3 K4")
hdr("BUZZ", -23, -8, ["+5V", "BUZ_K"], "active buzzer + -")
hdr("LINK", -23, -11, ["+5V", "GND", "ESP_RX", "ESP_TX", "+3V3"], "to the S3: 5V GND GPIO41(RX) GPIO42(TX) 3V3")
part("R9", "res", [(-24, -1, "BUZ"), (-24, -4, "BUZ_B")], "1k")
part("Q2", "to92", [(-25, -1, "BUZ_K"), (-25, -2, "BUZ_B"), (-25, -3, "GND")], "BC547: C B E (flat side to the front)")
part("R3", "res", [(-25, -5, "MEGA_TX2"), (-25, -8, "ESP_RX")], "1.8k")
part("R4", "res", [(-26, -5, "ESP_RX"), (-26, -8, "GND")], "3.3k")
part("Q1", "to92", [(-25, -10, "ESP_TX"), (-25, -11, "+3V3"), (-25, -12, "MEGA_RX2")], "2N7000: S G D (flat side to the front)")
part("R5", "res", [(-26, -10, "ESP_TX"), (-26, -13, "+3V3")], "10k")
part("R6", "res", [(-24, -13, "MEGA_RX2"), (-24, -16, "+5V")], "10k")
part("C5", "cer", [(-26, -15, "+3V3"), (-26, -16, "GND")], "100nF")
# ---- RIGHT END (beyond the Mega's double header), headers run front -> back
hdr("TRF", 3, -31, TOF + ["XS_RF"], "ToF right-front", along="k")
hdr("TRR", -3, -31, TOF + ["XS_RR"], "ToF right-rear", along="k")

# the Mega header pins soldered into the board: full on-grid rows (mechanical) + the 4 slot pins
MEGA_ROWS = [n for n in MEGA if n not in OFFGRID] + list(SLOT_PINS)


# ------------------------------------------------------------------ checks
def keepouts():
    ko = [((x, y), 4.8, "deck rod") for x, y in ((40.0, 50.0), (40.0, -50.0), (-30.0, 55.0), (-30.0, -55.0))]
    # (the other deck rods, (60, +-30) and (-40, +-50), are outside the board)
    ko += [((x, y), 3.6, "Mega M3 spacer") for x, y in DD.MEGA_HOLES]
    return ko


CUTOUTS = DD.CUTOUTS          # under the Mega's USB-B and DC jack: cut these out of the perfboard
SLOT = (-24.13 - 1.6, -24.13 + 1.6, Y0 + P * -6.2, Y0 + P * -1.8)   # x0, x1, y0, y1 of the slot


def outline():
    """
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.
Board shape: circle R_BOARD, |x| <= 45, |y| <= 62 (wires pass down beside it), notched for the gripper
    servos (they stand on the plastic deck at x < -35, |y| > 23)."""
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.

    from shapely.geometry import Point, box
    b = Point(0, 0).buffer(R_BOARD, 256).intersection(box(-45, -62, 45, 62))
    for s in (1, -1):
        b = b.difference(box(-80, min(s * 23, s * 80), -35, max(s * 23, s * 80)))
    return b


_OUT = None


def in_board(x, y):
    global _OUT
    from shapely.geometry import Point
    if _OUT is None:
        _OUT = outline().buffer(-1.4)
    return _OUT.contains(Point(x, y))


def check():
    errs = []
    used = {}
    for ref, kind, pins, note in PARTS:
        for k, m, n in pins:
            x, y = xy(k, m)
            key = (k, m)
            if key in used:
                errs.append("%s %s: hole already used by %s" % (ref, hole_name(k, m), used[key]))
            used[key] = ref
            if not in_board(x, y):
                errs.append("%s %s: outside the board" % (ref, hole_name(k, m)))
            for (cx, cy), r, what in keepouts():
                if math.hypot(x - cx, y - cy) < r:
                    errs.append("%s %s: too close to %s" % (ref, hole_name(k, m), what))
            if kind == "hdr" and abs(x) < MEGA_X + 1.6 and abs(y) < MEGA_Y + 1.6:
                errs.append("%s %s: plug under the Mega" % (ref, hole_name(k, m)))
    for n in MEGA_ROWS:
        k, m = MEGA[n]
        if (k, m) in used:
            errs.append("Mega pin %s hole used by %s" % (n, used[(k, m)]))
        for (cx, cy), r, what in keepouts():
            if what == "deck rod" and math.hypot(xy(k, m)[0] - cx, xy(k, m)[1] - cy) < r:
                errs.append("Mega pin %s near %s" % (n, what))
    # firmware cross-check
    src = open(os.path.join(HERE, "..", "..", "firmware", "mega_body", "pins.h")).read()
    fw = {}
    for name, val in re.findall(r"#define (PIN_\w+)\s+(A?\d+)\b", src):
        fw[name] = val
    arr = {a: b.split(",") for a, b in re.findall(r"(PIN_\w+)\[\d+\] = \{([^}]*)\}", src)}
    expect = {"PIN_AIN1": "AIN1", "PIN_AIN2": "AIN2", "PIN_BIN1": "BIN1", "PIN_BIN2": "BIN2", "PIN_DRV_SLEEP": "DRV_SLP",
              "PIN_ENC_L_A": "ENC_LA", "PIN_ENC_L_B": "ENC_LB", "PIN_ENC_R_A": "ENC_RA", "PIN_ENC_R_B": "ENC_RB",
              "PIN_QTR_LEDON": "QTR_LED", "PIN_US_F_TRIG": "TRIG_F", "PIN_US_B_TRIG": "TRIG_B", "PIN_US_F_ECHO": "ECHO_F",
              "PIN_US_B_ECHO": "ECHO_B", "PIN_TCS_S2": "TCS_S2", "PIN_TCS_S3": "TCS_S3",
              "PIN_TCS_FLOOR_OUT": "TCS_OUT_FLOOR", "PIN_TCS_FRONT_OUT": "TCS_OUT_FRONT",
              "PIN_TCS_FLOOR_LED": "TCS_LED_FLOOR", "PIN_TCS_FRONT_LED": "TCS_LED_FRONT", "PIN_SERVO_L": "SERVO_L",
              "PIN_SERVO_R": "SERVO_R", "PIN_LED_BLUE": "LED_B", "PIN_LED_GREEN": "LED_G", "PIN_BUZZER": "BUZ",
              "PIN_VBAT": "VDIV"}
    for p, net in expect.items():
        v = fw.get(p)
        pin = v if v.startswith("A") else "D" + v
        if MEGA_NET.get(pin) != net:
            errs.append("firmware %s = %s but the board puts %s there" % (p, pin, MEGA_NET.get(pin)))
    for i, v in enumerate(arr["PIN_XSHUT"]):
        want = ["XS_F", "XS_FL", "XS_FR", "XS_LF", "XS_LR", "XS_RF", "XS_RR", "XS_B"][i]
        if MEGA_NET.get("D" + v.strip()) != want:
            errs.append("XSHUT %d: D%s is not %s" % (i, v.strip(), want))
    for i, v in enumerate(arr["PIN_KEY"]):
        if MEGA_NET.get("D" + v.strip()) != "KEY%d" % (i + 1):
            errs.append("key %d: D%s" % (i + 1, v.strip()))
    for i in range(8):
        if MEGA_NET.get("D%d" % (22 + i)) != "QTR%d" % (i + 1):
            errs.append("QTR %d" % (i + 1))
    # nets: every net needs 2+ points
    nets = netlist()
    for n, pts in nets.items():
        if len(pts) < 2 and n != "TILT_SIG":
            errs.append("net %s has only %d point" % (n, len(pts)))
    return errs, nets


def netlist():
    nets = {}
    for ref, kind, pins, note in PARTS:
        for i, (k, m, n) in enumerate(pins):
            nets.setdefault(n, []).append((k, m, "%s.%d" % (ref, i + 1)))
    for pin, n in MEGA_NET.items():
        k, m = MEGA[pin]
        nets.setdefault(n, []).append((k, m, "Mega " + pin))
    return nets


def mst(pts):
    """
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.
Prim's minimum spanning tree (Manhattan) -> list of (i, j)."""
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.

    if len(pts) < 2:
        return []
    inn, edges = {0}, []
    while len(inn) < len(pts):
        best = None
        for i in inn:
            for j in range(len(pts)):
                if j in inn:
                    continue
                d = abs(pts[i][0] - pts[j][0]) + abs(pts[i][1] - pts[j][1])
                if best is None or d < best[0]:
                    best = (d, i, j)
        inn.add(best[2])
        edges.append((best[1], best[2]))
    return edges


# ------------------------------------------------------------------ drawing
COL = {"GND": "#222222", "+5V": "#d62728", "+5V5": "#ff7f0e", "VBAT": "#9467bd", "+3V3": "#e377c2",
       "SDA": "#c9a400", "SCL": "#2ca02c"}


def net_colour(n):
    return COL.get(n, "#1f77b4")


def draw(ax, side, scale_text=True, labels=True):
    """
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.
side 'top' (seen from above) or 'bottom' (board flipped left-right: what you see when soldering)."""
v4.5: this is now a LIBRARY. hardware/electronics_v4.5/perf_deck_v45.py imports its header placement (PARTS, MEGA_NET,
check) and applies the v4.5 changes. Run on its own it still draws the old v4.2 board; those outputs (perf_layout.pdf,
perf_netlist.md, ...) are archived in versions/v4.2_camera_tilt/archive/hardware/prototype/.

    import matplotlib.patches as mp
    s = -1 if side == "bottom" else 1

    def pg(x, y):                     # robot (x fwd, y left) -> page (x right, y up); bottom view mirrored
        return (-y * s, x)

    # board outline
    pts = [pg(x, y) for x, y in outline().exterior.coords]
    ax.add_patch(mp.Polygon(pts, closed=True, fill=False, ec="k", lw=0.8))
    # cut-outs (USB-B / DC jack) and the slot
    for x0, y0, x1, y1 in CUTOUTS:
        c = [pg(x0, y0), pg(x1, y0), pg(x1, y1), pg(x0, y1)]
        ax.add_patch(mp.Polygon(c, closed=True, fc="#f3d6d6", ec="#c00", lw=0.6, hatch="////"))
    x0, x1, y0, y1 = SLOT
    ax.add_patch(mp.Polygon([pg(x0, y0), pg(x1, y0), pg(x1, y1), pg(x0, y1)], closed=True, fc="#f3d6d6", ec="#c00",
                            lw=0.6))
    for (cx, cy), r, what in keepouts():
        ax.add_patch(mp.Circle(pg(cx, cy), 1.6, fill=False, ec="#c00", lw=0.6))
    # grid of pads
    for k in range(K_MIN, K_MAX + 1):
        for m in range(M_MIN, M_MAX + 1):
            x, y = xy(k, m)
            if in_board(x, y):
                ax.add_patch(mp.Circle(pg(x, y), 0.35, fc="#ddd", ec="none"))
    # Mega outline (upside-down) + its header pins
    c = [pg(-MEGA_X, -MEGA_Y), pg(MEGA_X, -MEGA_Y), pg(MEGA_X, MEGA_Y), pg(-MEGA_X, MEGA_Y)]
    ax.add_patch(mp.Polygon(c, closed=True, fill=False, ec="#888", lw=0.6, ls="--"))
    if labels:
        ax.text(*pg(-8, 0), "Arduino Mega\nUPSIDE-DOWN\n11 mm above\n(USB end = LEFT)", ha="center", va="center",
                fontsize=5, color="#888")
    for n in MEGA_ROWS:
        k, m = MEGA[n]
        x, y = xy(k, m)
        used = n in MEGA_NET
        ax.add_patch(mp.Rectangle((pg(x, y)[0] - 0.8, pg(x, y)[1] - 0.8), 1.6, 1.6,
                                  fc="#444" if used else "#bbb", ec="none"))
        if labels and used:
            px, py = pg(x, y)
            ax.text(px, py + (1.3 if k > -10 else -2.4), n.replace("GND", "G"), fontsize=2.6, ha="center",
                    color="#444", rotation=90 if abs(m) < 100 else 0)
    # wires (bottom view only)
    nets = netlist()
    if side == "bottom":
        for n, p in nets.items():
            for i, j in mst([(xy(a, b)) for a, b, _ in p]):
                (xa, ya), (xb, yb) = xy(p[i][0], p[i][1]), xy(p[j][0], p[j][1])
                ax.plot(*zip(pg(xa, ya), pg(xb, yb)), color=net_colour(n), lw=0.7 if n in COL else 0.45,
                        solid_capstyle="round", alpha=0.9)
    # parts
    for ref, kind, pins, note in PARTS:
        ps = [pg(*xy(k, m)) for k, m, _ in pins]
        if kind == "hdr":
            for (px, py), (k, m, n) in zip(ps, pins):
                ax.add_patch(mp.Rectangle((px - 1.2, py - 1.2), 2.4, 2.4, fc="#f7f7f7", ec="k", lw=0.4))
                ax.add_patch(mp.Circle((px, py), 0.45, fc=net_colour(n)))
            xs, ys = [p[0] for p in ps], [p[1] for p in ps]
            if labels:
                if max(ys) - min(ys) > 1:       # vertical header
                    ax.text(max(xs) + 1.8, (max(ys) + min(ys)) / 2, ref, fontsize=4, va="center", rotation=90)
                else:
                    ax.text((max(xs) + min(xs)) / 2, max(ys) + 1.6, ref, fontsize=4, ha="center")
        else:
            (ax_, ay_), (bx_, by_) = ps[0], ps[-1]
            fc = {"res": "#e8d3a8", "cer": "#f0c060", "to92": "#333"}[kind]
            ax.plot([ax_, bx_], [ay_, by_], color="#777", lw=0.5)
            mx_, my_ = (ax_ + bx_) / 2, (ay_ + by_) / 2
            w = abs(bx_ - ax_) * (0.62 if kind == "res" else 1.1) + 1.0
            ax.add_patch(mp.FancyBboxPatch((mx_ - w / 2, my_ - 0.9), w, 1.8, boxstyle="round,pad=0.2", fc=fc,
                                           ec="k", lw=0.4))
            for (px, py), (k, m, n) in zip(ps, pins):
                ax.add_patch(mp.Circle((px, py), 0.45, fc=net_colour(n)))
            if labels:
                ax.text(mx_, my_, ref, fontsize=3.4, ha="center", va="center", color="w" if kind == "to92" else "k")
    # slot pins
    for n in SLOT_PINS:
        k, m = MEGA[n]
        px, py = pg(*xy(k, m))
        ax.add_patch(mp.Circle((px, py), 0.55, fc="#444"))
        if labels:
            ax.text(px, py - 2.4, n, fontsize=2.8, ha="center", color="#c00", rotation=90)
    ax.annotate("", xy=pg(52, 0), xytext=pg(44, 0), arrowprops=dict(arrowstyle="-|>", lw=0.6))
    ax.text(*pg(53, 0), "FRONT", fontsize=5, ha="center", va="bottom")


def legend(ax, x, y, fs=5):
    items = [("GND", "GND"), ("+5V", "+5V"), ("+5V5", "+5V5 servos"), ("VBAT", "battery"), ("+3V3", "+3V3 (S3)"),
             ("SDA", "SDA"), ("SCL", "SCL"), ("x", "signal")]
    for i, (n, t) in enumerate(items):
        ax.plot([x + i * 22, x + i * 22 + 5], [y, y], color=net_colour(n), lw=1.4)
        ax.text(x + i * 22 + 6, y - 1, t, fontsize=fs)


def render():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    out_pdf = os.path.join(HERE, "perf_layout.pdf")
    with PdfPages(out_pdf) as pdf:
        for side in ("top", "bottom"):
            # enlarged PNG (and a PDF page) for reading
            fig = plt.figure(figsize=(16.5, 11.7))
            ax = fig.add_axes([0.02, 0.06, 0.96, 0.86])
            ax.set_aspect("equal")
            ax.axis("off")
            draw(ax, side)
            ax.set_xlim(-78, 78)
            ax.set_ylim(-50, 62)
            fig.text(0.02, 0.96, "GuardianBot v4.2 prototype - perfboard deck, %s VIEW" % side.upper(), fontsize=14,
                     weight="bold")
            sub = ("Parts go on this side. Grey squares = Mega header pins (dark = used). Red = cut out / drill 3.2 mm."
                   if side == "top" else
                   "Board turned over (left and right swapped). Lines = wires to solder, colour = net. "
                   "Exact list: perf_netlist.md")
            fig.text(0.02, 0.93, sub, fontsize=9)
            lax = fig.add_axes([0.02, 0.01, 0.96, 0.04])
            lax.axis("off")
            lax.set_xlim(0, 300)
            lax.set_ylim(-3, 3)
            legend(lax, 2, 0, fs=8)
            fig.savefig(os.path.join(HERE, "perf_layout_%s.png" % side), dpi=110)
            pdf.savefig(fig)
            plt.close(fig)
        for side in ("top", "bottom"):        # 1:1 A4 portrait
            fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.set_xlim(-105, 105)
            ax.set_ylim(-160, 137)
            ax.set_aspect("equal")
            ax.axis("off")
            draw(ax, side, labels=True)
            ax.text(-95, 125, "1:1 %s view - print at 100 %%, lay the perfboard on it" % side, fontsize=9,
                    weight="bold")
            ax.plot([-95, 5], [-140, -140], color="k", lw=0.8)
            ax.text(8, -141, "100 mm (check)", fontsize=7)
            pdf.savefig(fig)
            plt.close(fig)
    return out_pdf


def write_netlist(nets):
    lines = ["# GuardianBot v4.2 prototype – perfboard deck: every wire",
             "",
             "Made by `perf_layout.py` (it checked every pin against `firmware/mega_body/pins.h`).",
             "Holes: **R** = row from the FRONT edge (R1 … R34), **C** = column from the LEFT edge (C1 … C55), counted on",
             "the **top** (parts side). Under the board left and right are swapped: use `perf_layout_bottom.png`.",
             "`slot` = one of the 4 Mega pins (D8–D11) that drop through the slot: solder the wire onto the pin itself.",
             "",
             "One line = one wire, the shortest set that joins the net. Power nets (VBAT, GND, +5V, +5V5): 22–24 AWG.",
             "Tick each wire off as you solder it.",
             ""]
    order = ["VBAT", "GND", "+5V", "+5V5", "+3V3", "SDA", "SCL"]
    total = 0
    for n in order + sorted(k for k in nets if k not in order):
        p = nets[n]
        if len(p) < 2:
            continue
        edges = mst([xy(a, b) for a, b, _ in p])
        lines.append("### %s (%d wire%s)" % (n, len(edges), "s" if len(edges) > 1 else ""))
        lines.append("")
        for i, j in edges:
            total += 1
            lines.append("- [ ] %s **%s** → %s **%s**" % (p[i][2], hole_name(p[i][0], p[i][1]), p[j][2],
                                                           hole_name(p[j][0], p[j][1])))
        lines.append("")
    lines += ["TILT_SIG: the 1-pin header T21 gets one Dupont lead to ESP32-S3 GPIO21 (T21 is joined to TILT pin 3).",
              "", "Total: %d wires." % total, ""]
    with open(os.path.join(HERE, "perf_netlist.md"), "w") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    errs, nets = check()
    for e in errs:
        print("ERROR", e)
    if errs:
        sys.exit(1)
    n_parts = len(PARTS)
    n_wires = sum(max(0, len(p) - 1) for p in nets.values())
    print("perfboard: %d parts, %d Mega pins soldered (%d used), %d nets, %d wires - checks OK"
          % (n_parts, len(MEGA_ROWS), len(MEGA_NET), len(nets), n_wires))
    write_netlist(nets)
    print("written", render())
