"""
perf_deck_v46.py - GuardianBot v4.6 perfboard mid deck (9 x 15 cm single-dot board, one pad per hole),
with every wire routed between the pad rows and split into 5 soldering steps.

Placement = hardware/prototype/perf_layout.py (v4.2, checked against firmware/mega_body/pins.h), with the v4.5 changes:
  * v4.5: two Pololu VNH5019 carriers (one per 12 V N20 motor) replace the DRV8833 and the 7.4 V motor buck.
    Logic headers VNH_L (old DRV_C place) and VNH_R (old front-TCS place): VDD GND INA INB PWM CS.
    Power headers VNHP_L / VNHP_R: VIN GND straight from VBAT (3S after the fuse + switch; VNH VIN is 5.5-24 V).
  * v4.5: back HC-SR04 (US_B) and front TCS3200 removed; Mega D11, D44, D51 unused.
  * v4.3 claw: the two servo headers are GRIP (D45, was SV_L) and LIFT (D46, was SV_R), both SG90s on +5V5.
  * v4.6: the rear base-to-mid rods moved from (-30, +-55) to (-30, +-50) (hardware/acrylic_v4.6, ROD_R), so the
    two rear rod holes in the board move with them, and ENC_L moves one hole right (R29C11-14) to clear the left one.
    The circuit is the same as v4.5.
Writes (into this folder):
  deck_v46_top.png, deck_v46_bottom_all.png, deck_v46_step1..5.png, GuardianBot_v4.6_perfboard_deck.pdf
  deck_v46_wires.md (numbered wire list with cut lengths)
Run: python perf_deck_v46.py   (needs matplotlib, shapely)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "prototype"))
import perf_layout as PL  # noqa: E402  (also loads hardware/cad/deck_v4/deck_design.py)
import perfroute as PR  # noqa: E402

# ------------------------------------------------------------------ v4.5 changes to the v4.2 placement
# v4.4: claw servo names, 3S battery.  v4.5: two Pololu VNH5019 carriers (#1451, one per 12 V N20) replace the
# DRV8833 + 7.4 V motor buck; their VIN comes straight from VBAT (3S, after the 5 A fuse + switch).
# The back HC-SR04 (US_B) and the front TCS3200 (TCS_FRONT) are removed.
VNH = ["+5V", "GND", "%s_INA", "%s_INB", "%s_PWM", "%s_CS"]
_new = []
for ref, kind, pins, note in PL.PARTS:
    if ref in ("TCS_FRONT", "US_B", "DRV_C", "DRV_P"):
        continue
    if ref == "BAT":
        note = "from the 5 A fuse + switch (3S LiPo, 12.6 V full)"
    elif ref == "TCS_FLOOR":
        note = "floor TCS3200: VCC GND S0 S1 S2 S3 OUT (the only colour sensor; OE to GND, no LED pin)"
    elif ref == "SV_L":
        ref, note = "GRIP", "claw grip SG90: brown red orange (Mega D45)"
    elif ref == "SV_R":
        ref, note = "LIFT", "claw lift SG90: brown red orange (Mega D46)"
    elif ref == "TILT":
        note = "camera tilt SG90: brown red orange (signal from S3 GPIO21 via T21)"
    _new.append((ref, kind, pins, note))
# left VNH on the old DRV8833 control header, right VNH on the old front-TCS header
_new.append(("VNH_L", "hdr", [(5, -15 - i, n.replace("%s", "ML")) for i, n in enumerate(VNH)],
             "LEFT VNH5019 logic: VDD GND INA INB PWM CS (EN/DIAG left open)"))
_new.append(("VNH_R", "hdr", [(5, -1 - i, n.replace("%s", "MR")) for i, n in enumerate(VNH)],
             "RIGHT VNH5019 logic: VDD GND INA INB PWM CS (EN/DIAG left open)"))
_new.append(("VNHP_L", "hdr", [(5, -22, "VBAT"), (5, -23, "GND")], "LEFT VNH5019 VIN GND (3S, 22 AWG)"))
_new.append(("VNHP_R", "hdr", [(5, -25, "VBAT"), (5, -26, "GND")], "RIGHT VNH5019 VIN GND (3S, 22 AWG)"))
PL.PARTS[:] = _new

for pin in ("D11", "D44", "D51"):
    PL.MEGA_NET.pop(pin, None)
PL.MEGA_NET.update({"D4": "MR_INA", "D5": "ML_PWM", "D6": "MR_PWM", "D7": "ML_INA", "D8": "ML_INB",
                    "D40": "MR_INB", "A3": "ML_CS", "A4": "MR_CS"})
# D11 (was ECHO_B) is no longer wired: only D8, D9, D10 hang down through the slot
PL.SLOT_PINS = ("D8", "D9", "D10")
PL.MEGA_ROWS[:] = [n for n in PL.MEGA if n not in PL.OFFGRID] + list(PL.SLOT_PINS)

# the firmware cross-check in perf_layout.check(), with the v4.5 pin names
import inspect  # noqa: E402
_src = inspect.getsource(PL.check)
_a = _src.index("    expect = {")
_b = _src.index("    for p, net in expect.items():")
_src = _src[:_a] + """    expect = {"PIN_ML_PWM": "ML_PWM", "PIN_ML_INA": "ML_INA", "PIN_ML_INB": "ML_INB", "PIN_ML_CS": "ML_CS",
              "PIN_MR_PWM": "MR_PWM", "PIN_MR_INA": "MR_INA", "PIN_MR_INB": "MR_INB", "PIN_MR_CS": "MR_CS",
              "PIN_ENC_L_A": "ENC_LA", "PIN_ENC_L_B": "ENC_LB", "PIN_ENC_R_A": "ENC_RA", "PIN_ENC_R_B": "ENC_RB",
              "PIN_QTR_LEDON": "QTR_LED", "PIN_US_F_TRIG": "TRIG_F", "PIN_US_F_ECHO": "ECHO_F",
              "PIN_TCS_S2": "TCS_S2", "PIN_TCS_S3": "TCS_S3", "PIN_TCS_FLOOR_OUT": "TCS_OUT_FLOOR",
              "PIN_SERVO_L": "SERVO_L", "PIN_SERVO_R": "SERVO_R",
              "PIN_LED_BLUE": "LED_B", "PIN_LED_GREEN": "LED_G", "PIN_BUZZER": "BUZ", "PIN_VBAT": "VDIV"}
    for _gone in ("PIN_US_B_TRIG", "PIN_US_B_ECHO", "PIN_TCS_FRONT_OUT", "PIN_TCS_FRONT_LED", "PIN_DRV_SLEEP",
                  "PIN_AIN1", "PIN_AIN2", "PIN_BIN1", "PIN_BIN2"):
        if _gone in fw:
            errs.append("pins.h still defines %s (removed in v4.5)" % _gone)
""" + _src[_b:]
exec(compile(_src, PL.__file__, "exec"), PL.__dict__)

# ------------------------------------------------------------------ v4.6: rod holes where the v4.6 mid deck has them
ROD_R = (-30.0, 50.0)          # hardware/acrylic_v4.6/make_full_acrylic.py ROD_R


def _keepouts_v46():
    ko = [((x, y), 4.8, "deck rod") for x, y in ((40.0, 50.0), (40.0, -50.0), (ROD_R[0], ROD_R[1]),
                                                 (ROD_R[0], -ROD_R[1]))]
    # the other rods of the v4.6 mid deck, (60, +-30) and (-40, +-50), are outside the board outline
    ko += [((x, y), 3.6, "Mega M3 spacer") for x, y in PL.DD.MEGA_HOLES]
    return ko


PL.keepouts = _keepouts_v46     # perf_layout.check() and the drawings look it up at call time

# the left rear rod now sits 4.4 mm from ENC_L pin 1 (needs 4.8): move ENC_L one hole towards the centre,
# R29C11-C14 (was C10-C13); it then stands right next to TLF (R29C15)
PL.PARTS[:] = [(r, k, [(kk, m - 1, n) for kk, m, n in pins] if r == "ENC_L" else pins, note)
               for r, k, pins, note in PL.PARTS]


# ------------------------------------------------------------------ transistors: two BC547 (7 Dec 2026)
# The 2N7000 was not available, so Q1 (S3 TX -> Mega RX2 level shifter) is a BC547 too, wired COMMON-BASE:
#   emitter = ESP_TX (S3 GPIO42), base = Q1_B -> R5 10 k -> +3V3, collector = MEGA_RX2 (R6 10 k pull-up to +5V).
#   S3 sends 0 -> base-emitter conducts -> transistor on -> RX2 pulled low (about 0.2 V).
#   S3 sends 1 (3.3 V) -> Vbe = 0 -> off -> R6 pulls RX2 to 5 V. Not inverted; fast enough for 250000 baud.
#   While the S3 is off or resetting its TX floats: no emitter current, the transistor stays off, RX2 idles high,
#   so the old ESP_TX pull-up is not needed and R5 becomes the base resistor (same holes, same part count).
# Both BC547s: C B E in the left / middle / right hole (top view), so the FLAT SIDE FACES THE BACK EDGE.
#   Q1: C = C29 (MEGA_RX2), B = C30, E = C31 (ESP_TX).   Q2: C = C20 (BUZ_K), B = C21, E = C22 (GND).
#   (2N2222 / S8050 are E B C: flat side to the front.)
def _q1_bc547(r, k, pins, note):
    if r == "Q1":
        (k1, m1, _), (k2, m2, _), (k3, m3, _) = pins
        return (r, k, [(k1, m1, "MEGA_RX2"), (k2, m2, "Q1_B"), (k3, m3, "ESP_TX")],
                "BC547 (common base): C B E = C29 C30 C31 (FLAT SIDE TO THE BACK edge; 2N2222 / S8050 are E B C: flat side to the front)")
    if r == "R5":
        (k1, m1, _), (k2, m2, n2) = pins
        return (r, k, [(k1, m1, "Q1_B"), (k2, m2, n2)], "10k: Q1 base resistor to +3V3")
    if r == "Q2":
        return (r, k, pins, "BC547: C B E = C20 C21 C22 (FLAT SIDE TO THE BACK edge; 2N2222 / S8050 are E B C: flat side to the front)")
    return (r, k, pins, note)


PL.PARTS[:] = [_q1_bc547(*p) for p in PL.PARTS]


# ------------------------------------------------------------------ 5 V / GND bus on the base deck (4 Dec 2026)
# Every module's 5 V and GND are joined in parallel on a bus on the BASE deck, so the module headers on this board
# carry only their signal pins. The bus is fed from this board by ONE 6-pin header, BUS: +5V GND +5V GND +5V GND
# (3 pairs of Dupont leads, so no single lead carries all the current). Headers on other supplies keep their power
# pins: BAT, the bucks (BK5in/out, BK6in/out), VNHP_L/R (VBAT for the motor drivers), the servo headers (+5V5 rail),
# and the two leads to the ESP32-S3 carrier (S3PWR, LINK), whose GND is the UART reference.
BUS_REFS = ("TFL", "TF", "TFR", "US_F", "QTR", "TCS_FLOOR", "GYRO", "VNH_L", "VNH_R", "ENC_L", "ENC_R",
            "TLF", "TLR", "TRF", "TRR", "TB", "OLED", "BUZZ", "KEYPAD", "LEDS")
BUS_NOTES = {
    "TFL": "ToF front-left: SDA SCL XSHUT", "TF": "ToF front: SDA SCL XSHUT", "TFR": "ToF front-right: SDA SCL XSHUT",
    "TLF": "ToF left-front: SDA SCL XSHUT", "TLR": "ToF left-rear: SDA SCL XSHUT",
    "TRF": "ToF right-front: SDA SCL XSHUT", "TRR": "ToF right-rear: SDA SCL XSHUT", "TB": "ToF back: SDA SCL XSHUT",
    "US_F": "HC-SR04 front: TRIG ECHO", "QTR": "QTR-8RC: LEDON 1..8",
    "TCS_FLOOR": "floor TCS3200: S2 S3 OUT (S0 to 5V, S1 and OE to GND on the base bus; the board has no LED pin)",
    "GYRO": "GY-50: SDA SCL", "VNH_L": "LEFT VNH5019 logic: INA INB PWM CS (EN/DIAG left open)",
    "VNH_R": "RIGHT VNH5019 logic: INA INB PWM CS (EN/DIAG left open)",
    "ENC_L": "left encoder: A B", "ENC_R": "right encoder: A B", "OLED": "OLED: SDA SCL",
    "BUZZ": "active buzzer -: BUZ_K (buzzer + to the 5V bus)", "KEYPAD": "keypad: K1 K2 K3 K4 (COM to the GND bus)",
    "LEDS": "blue LED +, green LED + (common - to the GND bus)"}
for _r in BUS_REFS:
    if _r not in [p[0] for p in PL.PARTS]:
        raise SystemExit("bus: no header %s" % _r)
# The team's TCS3200 board has no LED pin, only OE (output enable, active LOW): OE goes to GND on the base bus, so the
# floor TCS header loses its LED pin and Mega D43 (pins.h PIN_TCS_FLOOR_LED) is not wired. The firmware still drives
# D43; with nothing on it that is harmless.
PL.MEGA_NET.pop("D43", None)
PL.PARTS[:] = [(r, k, [p for p in pins if p[2] != "TCS_LED_FLOOR"], note) for r, k, pins, note in PL.PARTS]
PL.PARTS[:] = [(r, k, [p for p in pins if p[2] not in ("+5V", "GND")], BUS_NOTES[r]) if r in BUS_REFS
               else (r, k, pins, note) for r, k, pins, note in PL.PARTS]
BUS_K, BUS_M0 = 5, 9         # second front row, where the floor TCS header's 5V/GND pins were; one hole further
#                               left would be too close to the front-left deck rod
# the floor TCS header's 4 signal pins move two holes right, leaving one free hole each side (the right VNH header's
# first 2 holes are free now)
PL.PARTS[:] = [(r, k, [(kk, m - 2, n) for kk, m, n in pins] if r == "TCS_FLOOR" else pins, note)
               for r, k, pins, note in PL.PARTS]
PL.PARTS.append(("BUS", "hdr", [(BUS_K, BUS_M0 - i, n) for i, n in enumerate(["+5V", "GND"] * 3)],
                 "to the BASE-deck 5V/GND bus: +5V GND +5V GND +5V GND (3 pairs, 22 AWG or doubled Dupont)"))


# ------------------------------------------------------------------ one I2C block (6 Dec 2026)
# All SDA and SCL leads plug into ONE block at the front: a row of 10 SDA pins and, right behind it, a row of 10 SCL
# pins (8 ToF + gyro + OLED; any device into any pin). On the solder side each row is joined by solder bridges
# between neighbouring pads, plus one wire from each row to the Mega (D20 SDA, D21 SCL). The 8 ToF XSHUT pins sit in
# one row right next to the SDA row (XSHUT block), so a ToF's 3 signal leads plug in side by side. The ToF headers at the edges,
# and the SDA/SCL pins of GYRO and OLED, are gone (GYRO and OLED had nothing else, so those headers go too).
I2C_K, I2C_M0, I2C_N = 7, 8, 10         # SDA row: front row, from the old TFL pin 1 (one hole further left is too
#                                         close to the front-left deck rod); SCL row one row behind
XS_ORDER = ("F", "FL", "FR", "LF", "LR", "RF", "RR", "B")
XS_K, XS_M0 = 7, -2                     # XSHUT row: front row, right after the SDA row; one free hole before US_F
TOF_REFS = ("TFL", "TF", "TFR", "TLF", "TLR", "TRF", "TRR", "TB")
PL.PARTS[:] = [(r, k, [p for p in pins if p[2] not in ("SDA", "SCL")], note) for r, k, pins, note in PL.PARTS
               if r not in TOF_REFS]
PL.PARTS[:] = [p for p in PL.PARTS if p[2]]          # GYRO and OLED are empty now
PL.PARTS += [("SDA", "hdr", [(I2C_K, I2C_M0 - i, "SDA") for i in range(I2C_N)],
              "I2C SDA block: 10 x SDA, joined by solder bridges (8 ToF, gyro, OLED: any pin)"),
             ("SCL", "hdr", [(I2C_K - 1, I2C_M0 - i, "SCL") for i in range(I2C_N)],
              "I2C SCL block: 10 x SCL, joined by solder bridges (8 ToF, gyro, OLED: any pin)"),
             ("XSHUT", "hdr", [(XS_K, XS_M0 - i, "XS_" + s) for i, s in enumerate(XS_ORDER)],
              "ToF XSHUT: F FL FR LF LR RF RR B (front, front-left, front-right, left-front, left-rear, right-front, "
              "right-rear, back)")]

STEPS = [
    ("power: battery (also the two VNH5019 VIN), 5 V, 5.5 V servo rail, 3.3 V, GND",
     ["VBAT", "GND", "+5V", "+5V5", "+3V3"]),
    ("I2C bus (SDA, SCL) and the 8 ToF XSHUT lines",
     ["SDA", "SCL"] + ["XS_" + s for s in ("F", "FL", "FR", "LF", "LR", "RF", "RR", "B")]),
    ("two VNH5019 motor drivers and wheel encoders",
     ["ML_INA", "ML_INB", "ML_PWM", "ML_CS", "MR_INA", "MR_INB", "MR_PWM", "MR_CS",
      "ENC_LA", "ENC_LB", "ENC_RA", "ENC_RB"]),
    ("line array, front sonar, floor colour sensor",
     ["QTR%d" % i for i in range(1, 9)] + ["QTR_LED", "TRIG_F", "ECHO_F", "TCS_S2", "TCS_S3",
                                           "TCS_OUT_FLOOR"]),
    ("keypad, LEDs, buzzer, battery sense, servos, link to the S3",
     ["KEY1", "KEY2", "KEY3", "KEY4", "LED_B", "LED_BA", "LED_G", "LED_GA", "BUZ", "BUZ_B", "BUZ_K", "VDIV",
      "SERVO_L", "SERVO_R", "TILT_SIG", "MEGA_TX2", "MEGA_RX2", "ESP_RX", "ESP_TX", "Q1_B"]),
]


class Deck:
    P = PL.P
    OX, OY = -PL.Y0, PL.X0                       # page (top view) = (-y, x) of the robot frame
    U = (-PL.M_MAX, -PL.M_MIN)
    V = (PL.K_MIN, PL.K_MAX)
    steps = STEPS

    def __init__(self):
        self.parts = [(r, k, [(-m, kk, n) for kk, m, n in pins], note) for r, k, pins, note in PL.PARTS]
        self.fixed = [(-PL.MEGA[p][1], PL.MEGA[p][0], n, "Mega " + p) for p, n in PL.MEGA_NET.items()]
        self.mech = [(-PL.MEGA[p][1], PL.MEGA[p][0]) for p in PL.MEGA_ROWS
                     if p not in PL.MEGA_NET and p not in PL.OFFGRID]
        from shapely.geometry import Point, box
        o = PL.outline().buffer(-1.0)
        for x0, y0, x1, y1 in PL.CUTOUTS:
            o = o.difference(box(x0, y0, x1, y1).buffer(0.9))
        x0, x1, y0, y1 = PL.SLOT
        o = o.difference(box(x0, y0, x1, y1).buffer(0.6))
        for (cx, cy), r, what in PL.keepouts():
            o = o.difference(Point(cx, cy).buffer(2.7))
        self._ok = o
        self._Point = Point

    def allowed(self, px, py):
        return self._ok.contains(self._Point(py, -px))

    def hole_name(self, u, v):
        return PL.hole_name(v, -u)

    def draw_outline(self, ax, pg):
        import matplotlib.patches as mp

        def rp(x, y):                   # robot -> page (top) -> side
            return pg(-y, x)
        ax.add_patch(mp.Polygon([rp(x, y) for x, y in PL.outline().exterior.coords], closed=True, fc="#fbfaf5",
                                ec="k", lw=0.9))
        for x0, y0, x1, y1 in PL.CUTOUTS:
            ax.add_patch(mp.Polygon([rp(x0, y0), rp(x1, y0), rp(x1, y1), rp(x0, y1)], closed=True, fc="#f3d6d6",
                                    ec="#c00", lw=0.6, hatch="////"))
        x0, x1, y0, y1 = PL.SLOT
        ax.add_patch(mp.Polygon([rp(x0, y0), rp(x1, y0), rp(x1, y1), rp(x0, y1)], closed=True, fc="#f3d6d6",
                                ec="#c00", lw=0.6))
        for (cx, cy), r, what in PL.keepouts():
            ax.add_patch(mp.Circle(rp(cx, cy), 1.6, fc="white", ec="#c00", lw=0.7))
        c = [rp(-PL.MEGA_X, -PL.MEGA_Y), rp(PL.MEGA_X, -PL.MEGA_Y), rp(PL.MEGA_X, PL.MEGA_Y), rp(-PL.MEGA_X, PL.MEGA_Y)]
        ax.add_patch(mp.Polygon(c, closed=True, fill=False, ec="#999", lw=0.6, ls="--"))
        ax.text(*rp(-6, 0), "Arduino Mega sits here\nUPSIDE-DOWN, 11 mm above\n(USB end = robot's LEFT)",
                ha="center", va="center", fontsize=5.5, color="#999")
        ax.annotate("", xy=rp(52, 0), xytext=rp(44, 0), arrowprops=dict(arrowstyle="-|>", lw=0.8))
        ax.text(*rp(53, 0), "FRONT", fontsize=6, ha="center", va="bottom", weight="bold")

    def draw_fixed(self, ax, pg, upg, labels):
        import matplotlib.patches as mp
        for p in PL.MEGA_ROWS:
            k, m = PL.MEGA[p]
            px, py = upg(-m, k)
            usedp = p in PL.MEGA_NET
            if p in PL.SLOT_PINS:
                ax.add_patch(mp.Circle((px, py), 0.6, fc=PR.net_colour(PL.MEGA_NET[p]), ec="k", lw=0.4, zorder=5))
            else:
                ax.add_patch(mp.Rectangle((px - 0.85, py - 0.85), 1.7, 1.7, fc="#444" if usedp else "#bbb",
                                          ec="none", zorder=4))
                if usedp:
                    ax.add_patch(mp.Circle((px, py), 0.45, fc=PR.net_colour(PL.MEGA_NET[p]), ec="none", zorder=5))
            if labels and usedp:
                vert = k > -10 or k < -20
                ax.text(px, py + (1.25 if k > -10 else -1.25), p.replace("GND", "G"), fontsize=3.6,
                        ha="center", va="bottom" if k > -10 else "top", color="#333", rotation=90 if vert else 0,
                        zorder=6)
                if not vert:
                    pass


def render(board, wires):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    nets_used = {w["net"] for w in wires}
    pages = [("top", None, "TOP VIEW (parts side)",
              "Parts and headers go on this side. Red square = pin 1 of a header. Dark squares = Mega pins that are "
              "used, grey = soldered for strength only. Red = cut out / drill 3.2 mm.")]
    pages.append(("bottom", None, "BOTTOM VIEW, all wires",
                  "Board turned over (left and right swapped): this is what you see while soldering. "
                  "Every wire runs between the pad rows. Numbers = deck_v46_wires.md."))
    for i, (t, ns) in enumerate(board.steps):
        nw = sum(1 for w in wires if w["step"] == i and w["kind"] == "wire")
        nb = sum(1 for w in wires if w["step"] == i and w["kind"] == "bridge")
        pages.append(("bottom", i, "BOTTOM VIEW, step %d of %d: %s" % (i + 1, len(board.steps), t),
                      "Solder these %d wires%s (bold, numbered). Grey = wires from the earlier steps, already done. "
                      "Tick them off in deck_v46_wires.md." % (nw, " and %d solder bridge%s" % (nb, "s" if nb > 1 else "") if nb else "")))
    out_pdf = os.path.join(HERE, "GuardianBot_v4.6_perfboard_deck.pdf")
    names = ["deck_v46_top.png", "deck_v46_bottom_all.png"] + ["deck_v46_step%d.png" % (i + 1)
                                                               for i in range(len(board.steps))]
    with PdfPages(out_pdf) as pdf:
        for (side, st, title, sub), name in zip(pages, names):
            fig = plt.figure(figsize=(16.5, 11.7))
            ax = fig.add_axes([0.01, 0.06, 0.98, 0.86])
            ax.set_aspect("equal")
            ax.axis("off")
            PR.draw_board(ax, board, side, wires, hi_step=st)
            ax.set_xlim(-76, 76)
            ax.set_ylim(-48, 58)
            fig.text(0.015, 0.965, "GuardianBot v4.6 perfboard deck (9 x 15 cm, single-dot) - " + title, fontsize=15,
                     weight="bold")
            fig.text(0.015, 0.94, sub, fontsize=9.5)
            lax = fig.add_axes([0.015, 0.01, 0.97, 0.04])
            lax.axis("off")
            lax.set_xlim(0, 300)
            lax.set_ylim(-3, 3)
            PR.legend(lax, 2, 0, nets_used)
            fig.savefig(os.path.join(HERE, name), dpi=130)
            pdf.savefig(fig)
            plt.close(fig)
        for side in ("top", "bottom"):        # 1:1 on A4 portrait
            fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.set_xlim(-105, 105)
            ax.set_ylim(-160, 137)
            ax.set_aspect("equal")
            ax.axis("off")
            PR.draw_board(ax, board, side, wires, hi_step=None, numbers=False)
            ax.text(-95, 125, "1:1 %s view - print at 100 %% ('actual size'), lay the perfboard on it" % side,
                    fontsize=9, weight="bold")
            ax.plot([-95, 5], [-140, -140], color="k", lw=0.8)
            ax.text(8, -141, "100 mm (measure it)", fontsize=7)
            pdf.savefig(fig)
            plt.close(fig)
    return out_pdf, names


def main():
    errs, nets = PL.check()
    errs = [e for e in errs if "SERVO_L" not in e and "SERVO_R" not in e]
    for e in errs:
        print("ERROR", e)
    if errs:
        sys.exit(1)
    if "VMOT" in nets or any(r.startswith(("DRV", "BK7", "US_B", "TCS_FRONT")) for r, _, _, _ in PL.PARTS):
        sys.exit("v4.5 has no DRV8833, no 7.4 V buck, no back sonar, no front TCS")
    for side in ("ML", "MR"):
        for sig in ("INA", "INB", "PWM", "CS"):
            if len(nets.get("%s_%s" % (side, sig), [])) != 2:
                sys.exit("%s_%s must join one Mega pin to one VNH header pin" % (side, sig))
    board = Deck()
    wires = PR.build_wires(board)
    nw = sum(1 for w in wires if w["kind"] == "wire")
    nb = len(wires) - nw
    # every net must end up connected: check with union-find over the wires
    parent = {}

    def f(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x
    for w in wires:
        parent[f(w["a"])] = f(w["b"])
    for n, pts in PR.collect(board).items():
        roots = {f(lab) for _, _, lab in pts}
        if len(pts) > 1 and len(roots) != 1:
            sys.exit("net %s not fully joined" % n)
    print("deck: %d parts, %d nets, %d wires + %d bridges, all nets joined, checks OK"
          % (len(board.parts), len(nets), nw, nb))
    PR.write_list(os.path.join(HERE, "deck_v46_wires.md"), board, wires,
                  "GuardianBot v4.6 perfboard deck – every wire, in soldering order",
                  ["Made by `perf_deck_v46.py` from the v4.2 placement (`hardware/prototype/perf_layout.py`, checked "
                   "against `firmware/mega_body/pins.h`) plus the v4.5 changes: two **Pololu VNH5019** carriers, "
                   "one per motor (logic headers **VNH_L** / **VNH_R**: VDD GND INA INB PWM CS; power headers "
                   "**VNHP_L** / **VNHP_R**: VIN GND from the 3S VBAT), no DRV8833, no 7.4 V buck, no back sonar, "
                   "no front TCS3200; claw servo headers **GRIP** (D45) and **LIFT** (D46). **4 Dec 2026:** every module's 5 V "
                   "and GND come from the 5V/GND bus on the BASE deck, so the module headers carry signals only; the bus is "
                   "fed by header **BUS** (+5V GND +5V GND +5V GND).",
                   "",
                   "- Holes: **R** = row from the FRONT edge, **C** = column from the LEFT edge, both counted on the "
                   "**top** (parts side). On the solder side left and right are swapped: work from the step pictures "
                   "`deck_v46_step1.png` … `deck_v46_step5.png`, they are drawn as seen from below.",
                   "- `slot` = one of the Mega pins D8–D10 that hang down through the slot: solder the wire onto "
                   "the pin itself.",
                   "- Every wire runs in the gaps between the pad rows, so it never touches another pad. Use insulated "
                   "wire (0.5 mm solid core / 24 AWG; 22 AWG for VBAT, GND, +5V, +5V5). Cut length = route + "
                   "6 mm stripped at each end.",
                   "- After each step: beep-test every wire of that step, and check that VBAT, +5V, +5V5 and "
                   "+3V3 are **not** shorted to GND or to each other."])
    pdf, names = render(board, wires)
    print("written", pdf, ", ".join(names))
    return board, wires


if __name__ == "__main__":
    main()
