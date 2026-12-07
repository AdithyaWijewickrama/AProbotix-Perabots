"""
breadboard_v46.py - the Mega circuit on a breadboard, for testing before (or instead of) soldering the perfboard deck.

One full-size breadboard (830 points: columns 1..63, rows a-e and f-j, two power rails on each side) carries only
what is shared: the 5 V and 5.5 V rails, GND, the I2C bus (SDA, SCL) and the small deck circuits (battery divider,
LED resistors, buzzer transistor, the Mega <-> ESP32-S3 level shifting). Every other module lead is a female-male
Dupont lead straight to its Mega pin; its VCC / GND go to the rails.

Everything is checked against the perfboard netlist (perf_deck_v46.py -> prototype/perf_layout.py, generated from
firmware/mega_body/pins.h): every deck part sits with each leg in a strip of the right net, every Mega pin that the
deck uses is either jumpered to its strip or has a module lead, and no strip holds two nets. The script stops with an
error if anything doesn't match.

Run:  python breadboard_v46.py   -> breadboard_v46.png, breadboard_v46.pdf, breadboard_v46.md
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "perf_deck_v46.py"), encoding="utf-8").read().split("\nclass Deck")[0]
_g = {"__file__": os.path.join(HERE, "perf_deck_v46.py"), "__name__": "perf_deck_v46_parts"}
exec(compile(_src, "perf_deck_v46.py", "exec"), _g)
PL = _g["PL"]

NCOL = 63
# ------------------------------------------------------------------ rails
RAILS = {"T+": "+5V", "T-": "GND", "B+": "+5V5", "B-": "GND"}
RAIL_TXT = {"T+": "top + rail", "T-": "top - rail", "B+": "bottom + rail", "B-": "bottom - rail"}

# ------------------------------------------------------------------ strips: (half, column) -> net. half 'T' = a-e, 'B' = f-j
STRIPS = {}


def strip(half, cols, net):
    for c in cols:
        STRIPS[(half, c)] = net


strip("T", range(1, 5), "SDA")         # 4 strips joined by 3 jumpers: 20 holes - 6 = 14 free (11 needed)
strip("T", range(6, 10), "SCL")
strip("T", [14], "BUZ")
strip("T", [18], "BUZ_K")
strip("T", [19], "BUZ_B")
strip("T", [20], "GND")                # Q2 emitter -> jumper to the top - rail
strip("T", [25], "MEGA_TX2")
strip("T", [29], "ESP_RX")
strip("T", [33], "MEGA_RX2")          # Q1 BC547 collector (+ R6 pull-up to 5 V)
strip("T", [34], "Q1_B")              # Q1 base (R5 10 k to 3.3 V)
strip("T", [35], "ESP_TX")            # Q1 emitter <- S3 TX (GPIO42)
strip("T", [37], "+3V3")
strip("B", [3], "VBAT")
strip("B", [7], "VDIV")
strip("B", [12], "LED_B")
strip("B", [16], "LED_BA")
strip("B", [20], "LED_G")
strip("B", [24], "LED_GA")

# links between strips of one net (jumper wires on the breadboard)
LINKS = [(("T", 1), ("T", 2)), (("T", 2), ("T", 3)), (("T", 3), ("T", 4)),
         (("T", 6), ("T", 7)), (("T", 7), ("T", 8)), (("T", 8), ("T", 9)),
         (("T", 20), "T-"), ("T-", "B-")]

# deck parts: ref -> list of hole places, one per leg, in the order of the perfboard part's pins
PLACE = {
    "R9": [("T", 14), ("T", 19)],
    "Q2": [("T", 18), ("T", 19), ("T", 20)],            # BC547 C B E, flat side facing row e (you)
    "R3": [("T", 25), ("T", 29)],
    "R4": [("T", 29), "T-"],
    "Q1": [("T", 33), ("T", 34), ("T", 35)],            # BC547 C B E (common base), flat side facing row e (you)
    "R5": [("T", 34), ("T", 37)],                        # 10 k base resistor: Q1 base -> 3.3 V strip
    "R6": [("T", 33), "T+"],
    "C5": [("T", 37), "T-"],
    "R1": [("B", 3), ("B", 7)],
    "R2": [("B", 7), "B-"],
    "C4": [("B", 7), "B-"],
    "R7": [("B", 12), ("B", 16)],
    "R8": [("B", 20), ("B", 24)],
}

# Mega pin -> where its jumper goes (only pins whose net lives on the breadboard)
MEGA_JUMP = {"5V1": "T+", "GND2": "T-", "GND3": "B-", "D20": ("T", 1), "D21": ("T", 6), "D9": ("T", 14),
             "D16": ("T", 25), "D17": ("T", 33), "A0": ("B", 7), "A1": ("B", 12), "A2": ("B", 20)}

# modules: (name, [(module pin, net)]) - a net on the breadboard plugs in there, any other net goes to its Mega pin
MODULES = [
    ("VL53L0X front", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_F")]),
    ("VL53L0X front-left", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_FL")]),
    ("VL53L0X front-right", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_FR")]),
    ("VL53L0X left-front", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_LF")]),
    ("VL53L0X left-rear", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_LR")]),
    ("VL53L0X right-front", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_RF")]),
    ("VL53L0X right-rear", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_RR")]),
    ("VL53L0X back", [("VIN", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL"), ("XSHUT", "XS_B")]),
    ("GY-50 gyro", [("VCC", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL")]),
    ("OLED 128x32", [("VCC", "+5V"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL")]),
    ("HC-SR04 front", [("VCC", "+5V"), ("TRIG", "TRIG_F"), ("ECHO", "ECHO_F"), ("GND", "GND")]),
    ("QTR-8RC", [("VCC", "+5V"), ("GND", "GND"), ("LEDON", "QTR_LED")] + [(str(i), "QTR%d" % i) for i in range(1, 9)]),
    ("TCS3200 floor", [("VCC", "+5V"), ("GND", "GND"), ("S0", "+5V"), ("S1", "GND"), ("S2", "TCS_S2"),
                       ("S3", "TCS_S3"), ("OUT", "TCS_OUT_FLOOR"), ("OE", "GND")]),
    ("N20 encoder left", [("VCC", "+5V"), ("GND", "GND"), ("A", "ENC_LA"), ("B", "ENC_LB")]),
    ("N20 encoder right", [("VCC", "+5V"), ("GND", "GND"), ("A", "ENC_RA"), ("B", "ENC_RB")]),
    ("VNH5019 left (logic)", [("VDD", "+5V"), ("GND", "GND"), ("INA", "ML_INA"), ("INB", "ML_INB"),
                              ("PWM", "ML_PWM"), ("CS", "ML_CS")]),
    ("VNH5019 right (logic)", [("VDD", "+5V"), ("GND", "GND"), ("INA", "MR_INA"), ("INB", "MR_INB"),
                               ("PWM", "MR_PWM"), ("CS", "MR_CS")]),
    ("SG90 claw GRIP", [("brown", "GND"), ("red", "+5V5"), ("orange", "SERVO_L")]),
    ("SG90 claw LIFT", [("brown", "GND"), ("red", "+5V5"), ("orange", "SERVO_R")]),
    ("1x4 keypad", [("COM", "GND"), ("K1", "KEY1"), ("K2", "KEY2"), ("K3", "KEY3"), ("K4", "KEY4")]),
    ("blue LED", [("+ (long leg)", "LED_BA"), ("- (short leg)", "GND")]),
    ("green LED", [("+ (long leg)", "LED_GA"), ("- (short leg)", "GND")]),
    ("active buzzer", [("+", "+5V"), ("-", "BUZ_K")]),
    ("ESP32-S3 carrier (LINK)", [("RX (GPIO41)", "ESP_RX"), ("TX (GPIO42)", "ESP_TX"), ("3V3", "+3V3"),
                                 ("GND", "GND")]),
    ("battery sense (battery +)", [("+", "VBAT")]),
]


def die(msg):
    raise SystemExit("ERROR " + msg)


def net_at(p):
    return RAILS[p] if isinstance(p, str) else STRIPS.get(p)


def where(p):
    if isinstance(p, str):
        return RAIL_TXT[p]
    return "column %d, row %s" % (p[1], "a-e" if p[0] == "T" else "f-j")


def check():
    deck = {r: (kind, pins) for r, kind, pins, note in PL.PARTS}
    # deck parts
    for ref, (kind, pins) in deck.items():
        if kind == "hdr":
            continue
        if ref not in PLACE:
            die("deck part %s is not placed on the breadboard" % ref)
        if len(PLACE[ref]) != len(pins):
            die("%s: %d legs placed, part has %d" % (ref, len(PLACE[ref]), len(pins)))
        for (k, m, n), p in zip(pins, PLACE[ref]):
            if net_at(p) != n:
                die("%s leg net %s placed in %s (%s)" % (ref, n, where(p), net_at(p)))
    for ref in PLACE:
        if ref not in deck:
            die("placed part %s is not on the deck" % ref)
    # links join equal nets
    for a, b in LINKS:
        if net_at(a) != net_at(b):
            die("link %s - %s joins %s and %s" % (where(a), where(b), net_at(a), net_at(b)))
    # every net on the breadboard: all its strips joined (strips of one net must be linked or be one column)
    nets = {}
    for p, n in STRIPS.items():
        nets.setdefault(n, []).append(p)
    for n, ps in nets.items():
        if n in RAILS.values():
            if not any((a in ps and net_at(b) == n) or (b in ps and net_at(a) == n) for a, b in LINKS):
                die("%s strip is not linked to its rail" % n)
            continue
        groups = [{p} for p in ps]
        for a, b in LINKS:
            ga = [g for g in groups if a in g]
            gb = [g for g in groups if b in g]
            if ga and gb and ga[0] is not gb[0]:
                ga[0] |= gb[0]
                groups.remove(gb[0])
        if len(groups) != 1:
            die("net %s is in %d separate places" % (n, len(groups)))
    # Mega pins
    for pin, n in PL.MEGA_NET.items():
        if pin in MEGA_JUMP:
            if net_at(MEGA_JUMP[pin]) != n:
                die("Mega %s (%s) jumpered to %s (%s)" % (pin, n, where(MEGA_JUMP[pin]), net_at(MEGA_JUMP[pin])))
    on_board = set(STRIPS.values()) | set(RAILS.values())
    module_nets = {n for _, pins in MODULES for _, n in pins}
    for pin, n in PL.MEGA_NET.items():
        if n in on_board and pin not in MEGA_JUMP and n not in ("+5V", "GND"):
            die("Mega %s (%s): its net is on the breadboard but it has no jumper" % (pin, n))
        if n not in on_board and n not in module_nets:
            die("Mega %s (%s): no module lead goes to it" % (pin, n))
    mega_of = {n: p for p, n in PL.MEGA_NET.items()}
    for name, pins in MODULES:
        for mp, n in pins:
            if n not in on_board and n not in mega_of:
                die("%s %s: net %s is neither on the breadboard nor a Mega pin" % (name, mp, n))
    # every net of the deck circuits that is not a header-only net is covered
    deck_nets = {n for r, (kind, pins) in deck.items() for _, _, n in pins}
    missing = sorted(n for n in deck_nets if n not in on_board and n not in mega_of and n not in module_nets
                     and n not in ("SERVO_L", "SERVO_R", "TILT_SIG", "+5V5", "VBAT", "+3V3", "S3_5V"))
    if missing:
        die("deck nets with no place on the breadboard: %s" % ", ".join(missing))
    return mega_of


def lead_target(n, mega_of):
    hole = None
    for p, nn in STRIPS.items():
        if nn == n:
            hole = p
            break
    if n in RAILS.values() and n != "GND" or n == "GND":
        rail = [k for k, v in RAILS.items() if v == n][0]
        return RAIL_TXT[rail]
    if hole:
        return "breadboard " + where(hole)
    return "Mega **%s**" % mega_of[n]


def write_md(mega_of, path):
    L = ["# GuardianBot v4.6 – Mega circuit on a breadboard (test version)", "",
         "The perfboard deck's circuit (`perf_deck_v46.py`) on one **full-size breadboard (830 points)**, to test the "
         "Mega, the modules and the firmware before soldering. Generated and checked against the deck netlist by "
         "`breadboard_v46.py`; the picture is `breadboard_v46.png` / `.pdf`.", "",
         "Only shared things go on the breadboard: the rails, the I2C bus and the small deck circuits. Every other "
         "module lead is a **female–male Dupont lead straight to its Mega pin**.", "",
         "## Power (read first)", "",
         "| Rail | Net | Feed it from |", "|---|---|---|",
         "| top + | **+5V** | the Mega's **5V** pin (Mega on USB), or the LM2596 set to 5.00 V (Mega on battery: then **no USB**) |",
         "| top − / bottom − | **GND** | the Mega's GND pins; the two − rails are joined by a jumper |",
         "| bottom + | **+5V5** (servos only) | the HW-319 set to 5.50 V, or 4 × AA. Its − goes to the bottom − rail. **Never** to +5V |", "",
         "- On USB the Mega gives about 500 mA in total. That runs everything except the servos and the motors. "
         "Add the servo rail only with its own supply.",
         "- **Motors:** the VNH5019 VIN / GND go **straight to the battery**, never through the breadboard (up to "
         "several amps). Join the battery − to the breadboard GND once.",
         "- Beep +5V to GND and +5V5 to GND before powering: no beep.", "",
         "## 1. Jumpers on the breadboard", "", "| From | To | Why |", "|---|---|---|"]
    for a, b in LINKS:
        L.append("| %s | %s | join %s |" % (where(a), where(b), net_at(a)))
    L += ["", "## 2. Parts (deck values)", "", "| Part | Value | Legs |", "|---|---|---|"]
    notes = {r: note for r, kind, pins, note in PL.PARTS}
    deck = {r: pins for r, kind, pins, note in PL.PARTS}
    for ref, places in PLACE.items():
        legs = ", ".join("%s → %s" % (n, where(p)) for (k, m, n), p in zip(deck[ref], places))
        val = notes[ref].split(":")[0].split(" (")[0]
        L.append("| %s | %s | %s |" % (ref, val, legs))
    L += ["", "- Q1 and Q2 are both **BC547**: **flat side facing you (row e)**, legs C B E left → right as listed. "
          "A 2N2222 / S8050 is E B C: turn those round.",
          "- R5 lies flat from column 34 (Q1 base) to column 37 (3.3 V strip).", "",
          "## 3. Mega → breadboard jumpers", "", "| Mega pin | Net | To |", "|---|---|---|"]
    nice = {"5V1": "5V (power header)", "GND2": "GND (power header)", "GND3": "GND (power header, 2nd)"}
    for pin, p in MEGA_JUMP.items():
        L.append("| %s | %s | %s |" % (nice.get(pin, pin), net_at(p), where(p)))
    L += ["", "## 4. Modules", "",
          "Plug each module's leads as listed. \"Mega Dxx\" = a lead straight to that Mega header pin.", ""]
    for name, pins in MODULES:
        L.append("**%s:** " % name + "; ".join("%s → %s" % (mp, lead_target(n, mega_of)) for mp, n in pins))
        L.append("")
    L += ["The camera tilt SG90 and the camera stay on the ESP32-S3 carrier (`s3_carrier_wires.md`).", "",
          "## Checks before the firmware", "",
          "1. USB only, no modules: the Mega's power LED is on; +5V rail reads 4.8–5.1 V.",
          "2. Add the I2C devices one at a time and run `firmware/selftest/mega_selftest` (I2C scan): the gyro (0x69), "
          "the OLED (0x3C) and every ToF (0x29 one at a time via XSHUT) must show up.",
          "3. Battery sense: with the battery on the VBAT column, A0 reads about VBAT / 3.",
          "4. Motors only with the wheels in the air (self-test 9)."]
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


COLS = {"+5V": "#d62728", "GND": "#222222", "+5V5": "#ff7f0e", "+3V3": "#e377c2", "VBAT": "#9467bd",
        "SDA": "#c9a400", "SCL": "#2ca02c"}


def draw(mega_of, png, pdf):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    P = 2.54
    rows = {"a": 4, "b": 5, "c": 6, "d": 7, "e": 8, "f": 11, "g": 12, "h": 13, "i": 14, "j": 15}
    rail_y = {"T+": 1, "T-": 2, "B-": 18, "B+": 19}

    def xy(col, row):
        return col * P, -rows[row] * P

    fig, ax = plt.subplots(figsize=(23.4, 11.7))
    ax.add_patch(plt.Rectangle((0, -20.2 * P), 64.5 * P, 20 * P, fc="#f4f1ea", ec="#999"))
    for rk, y in rail_y.items():
        c = COLS[RAILS[rk]]
        ax.plot([1 * P, 63 * P], [-y * P - 0.9] * 2, color=c, lw=1.2)
        ax.text(0.3 * P, -y * P, "+" if "+" in rk else "-", color=c, fontsize=11, va="center", weight="bold")
        ax.text(64 * P, -y * P, RAILS[rk], color=c, fontsize=8, va="center")
        for col in range(1, NCOL + 1):
            if col % 6:
                ax.add_patch(plt.Circle((col * P, -y * P), 0.35, color="#bbb"))
    for col in range(1, NCOL + 1):
        for r in rows:
            x, y = xy(col, r)
            ax.add_patch(plt.Circle((x, y), 0.35, color="#bbb"))
        if col % 5 == 0 or col == 1:
            ax.text(col * P, -2.9 * P, str(col), ha="center", fontsize=6, color="#666")
            ax.text(col * P, -16.5 * P, str(col), ha="center", fontsize=6, color="#666")
    for r, yy in rows.items():
        ax.text(0.2 * P, -yy * P, r, fontsize=6, color="#666", va="center")
    # strips
    for (half, col), n in STRIPS.items():
        y0, y1 = (rows["a"], rows["e"]) if half == "T" else (rows["f"], rows["j"])
        c = COLS.get(n, "#1f77b4")
        ax.add_patch(plt.Rectangle((col * P - 1.0, -y1 * P - 1.0), 2.0, (y1 - y0) * P + 2.0, fc=c, alpha=0.18, ec=c))
        ly = -(y0 - 0.9) * P if half == "T" else -(y1 + 0.9) * P
        ax.text(col * P, ly, n, ha="center", va="center", fontsize=5.5, color=c, rotation=90 if len(n) > 3 else 0)

    def hole(p, row):
        if isinstance(p, str):
            return p_rail(p, None)
        return xy(p[1], row)

    def p_rail(rk, col):
        return (col or 1) * P, -rail_y[rk] * P

    # links
    for i, (a, b) in enumerate(LINKS):
        if isinstance(a, str) and isinstance(b, str):
            pa, pb = (62 * P, -rail_y[a] * P), (62 * P, -rail_y[b] * P)
        elif isinstance(b, str):
            pa = xy(a[1], "a" if a[0] == "T" else "j")
            pb = (a[1] * P, -rail_y[b] * P)
        else:
            pa, pb = xy(a[1], "e" if a[0] == "T" else "f"), xy(b[1], "e" if b[0] == "T" else "f")
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color=COLS.get(net_at(a), "#1f77b4"), lw=2.2)
    # parts
    deck = {r: pins for r, kind, pins, note in PL.PARTS}
    notes = {r: note for r, kind, pins, note in PL.PARTS}
    for ref, places in PLACE.items():
        half = places[0][0] if not isinstance(places[0], str) else places[1][0]
        row = "c" if half == "T" else "h"
        pts = []
        for p in places:
            if isinstance(p, str):
                col = [q for q in places if not isinstance(q, str)][0][1]
                pts.append((col * P + (1.2 if ref in ("C4", "C5") else -0.6), -rail_y[p] * P))
            else:
                pts.append(xy(p[1], row if len(places) == 2 else "d"))
        if len(places) == 3:
            ax.plot([q[0] for q in pts], [q[1] for q in pts], color="k", lw=4, solid_capstyle="round")
            ax.text(pts[1][0], pts[1][1] - 2.2, ref + "\n" + notes[ref].split(":")[0], ha="center", va="top", fontsize=6)
        else:
            ax.plot([pts[0][0], pts[1][0]], [pts[0][1], pts[1][1]], color="#8c564b", lw=1.6)
            mx, my = (pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2
            if any(isinstance(p, str) for p in places):              # leg to a rail: label beside the leg
                mx += {"C4": 3.2, "C5": -3.2, "R2": -3.2, "R4": 3.2, "R6": 3.2}.get(ref, 0)
            ax.text(mx, my + 0.8, "%s %s" % (ref, notes[ref].split(" ")[0]), fontsize=5.5, ha="center",
                    bbox=dict(fc="#e8d7b0", ec="#8c564b", lw=0.4, pad=0.6))
    # Mega jumpers
    for pin, p in MEGA_JUMP.items():
        if isinstance(p, str):
            x, y = {"5V1": 63, "GND2": 61, "GND3": 61}[pin] * P, -rail_y[p] * P
        else:
            x, y = xy(p[1], "b" if p[0] == "T" else "i")
        ax.annotate("Mega %s" % {"5V1": "5V", "GND2": "GND", "GND3": "GND"}.get(pin, pin), (x, y), (x + 1.5, y + (3.5 if (isinstance(p, str) and "T" in p) or
                                                            (not isinstance(p, str) and p[0] == "T") else -3.5)),
                    fontsize=6.5, color="#1f4fa0", weight="bold",
                    arrowprops=dict(arrowstyle="-", color="#1f4fa0", lw=0.8))
    # module plug-in spots
    for n, (half, col) in (("SDA", ("T", 1)), ("SCL", ("T", 6))):
        ax.text(col * P + 4.5, -10.0 * P + 0.5, "%s: 8 ToF + gyro + OLED\nplug in any free hole of columns %d-%d"
                % (n, col, col + 3), fontsize=6.5, color=COLS[n])
    ax.text(33 * P, -9.6 * P, "S3 RX (GPIO41) → col 29   S3 TX (GPIO42) → col 35   S3 3V3 → col 37", fontsize=6.5, color="#e377c2")
    ax.text(18 * P, -9.6 * P, "buzzer − → col 18, + → top + rail", fontsize=6.5)
    ax.text(3 * P, -16.9 * P, "battery + → col 3", fontsize=6.5, color=COLS["VBAT"])
    ax.text(16 * P, -16.9 * P, "blue LED + → col 16, − → bottom − rail     green LED + → col 24, − → bottom − rail",
            fontsize=6.5)
    ax.set_title("GuardianBot v4.6 – Mega circuit on a full-size breadboard (test version). Only shared nets and the "
                 "deck circuits are here; every other module lead goes straight to its Mega pin (breadboard_v46.md)",
                 fontsize=10, loc="left")
    ax.set_xlim(-2, 68 * P)
    ax.set_ylim(-21 * P, 1 * P)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(png, dpi=130, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")


if __name__ == "__main__":
    mega_of = check()
    write_md(mega_of, os.path.join(HERE, "breadboard_v46.md"))
    draw(mega_of, os.path.join(HERE, "breadboard_v46.png"), os.path.join(HERE, "breadboard_v46.pdf"))
    print("breadboard: %d strips, %d parts, %d Mega jumpers, %d modules - checks OK"
          % (len(STRIPS), len(PLACE), len(MEGA_JUMP), len(MODULES)))
