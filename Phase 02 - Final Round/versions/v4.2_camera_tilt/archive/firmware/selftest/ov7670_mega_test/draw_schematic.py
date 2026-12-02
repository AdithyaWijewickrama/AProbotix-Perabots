"""draw_schematic.py - wiring schematic of the OV7670 test on Mega 2 -> docs/images/ov7670_mega_test_schematic.png
Checks every connection against the pin list in ov7670_mega_test.ino before drawing."""
import os
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "docs", "images", "ov7670_mega_test_schematic.png")

# camera pin, other names, Mega pin (None = local symbol), y position, colour, extra part
ROWS = [
    ("3V3", "VCC", "3.3V", 0.0, "#d62728", None),
    ("GND", "", "GND", -1.0, "#222222", None),
    ("SIOC", "SCL", "D21", -3.4, "#2ca02c", "pullup_up"),
    ("SIOD", "SDA", "D20", -4.6, "#c9a400", "pullup_down"),
    ("VSYNC", "VS", "D35", -7.0, "#1f77b4", None),
    ("HREF", "HS", "D36", -8.0, "#1f77b4", None),
    ("PCLK", "PLK", "D37", -9.0, "#1f77b4", None),
    ("XCLK", "MCLK", "D11", -10.6, "#9467bd", "divider"),
] + [("D%d" % b, "", "D%d" % (22 + b), -12.8 - (7 - b), "#17becf", None) for b in range(7, -1, -1)] + [
    ("RESET", "RST", None, -21.0, "#d62728", "to3v3"),
    ("PWDN", "PWR", None, -22.0, "#222222", "togn"),
]


def check():
    src = open(os.path.join(HERE, "ov7670_mega_test.ino")).read()
    head = src[:src.index("#include")]
    want = {"SIOD": "D20", "SIOC": "D21", "XCLK": "D11", "PCLK": "D37", "HREF": "D36", "VSYNC": "D35"}
    for cam, mega in want.items():
        assert re.search(r"%s\s*(->|<-)\s*%s" % (cam, mega), head), "sketch header disagrees: %s %s" % (cam, mega)
    assert "D0..D7 -> D22..D29" in head
    assert "PCLK_BIT  _BV(0)" in src and "HREF_BIT  _BV(1)" in src and "VSYNC_BIT _BV(2)" in src   # PC0 PC1 PC2
    assert "TCCR1A = _BV(COM1A0)" in src                       # OC1A = D11
    assert "1.8k" in head and "3.3k" in head and "4.7k to 3.3V" in head
    for cam, _, mega, *_ in ROWS:
        if cam in want:
            assert want[cam] == mega


def resistor(ax, x0, y0, x1, y1, label, col="k"):
    """Zig-zag resistor between two points (straight horizontal or vertical)."""
    import numpy as np
    L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -uy, ux
    lead = 0.25 * L
    pts = [(x0, y0), (x0 + ux * lead, y0 + uy * lead)]
    n = 6
    for k in range(1, n + 1):
        t = lead + (L - 2 * lead) * (k - 0.5) / n
        s = 0.18 * (1 if k % 2 else -1)
        pts.append((x0 + ux * t + nx * s, y0 + uy * t + ny * s))
    pts += [(x1 - ux * lead, y1 - uy * lead), (x1, y1)]
    ax.plot(*zip(*pts), color=col, lw=1.6)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if uy:                                   # vertical: label on the right
        ax.text(mx + 0.45, my, label, fontsize=10, weight="bold", ha="left", va="center", color="#333")
    else:                                    # horizontal: label below
        ax.text(mx, my - 0.5, label, fontsize=10, weight="bold", ha="center", va="center", color="#333")


def vcc(ax, x, y, up=True):
    d = 0.35 if up else -0.35
    ax.plot([x - 0.3, x + 0.3], [y, y], color="#d62728", lw=2)
    ax.text(x, y + d, "3.3V", ha="center", va="center", fontsize=9, color="#d62728", weight="bold")


def gnd(ax, x, y):
    for k, w in enumerate((0.35, 0.22, 0.1)):
        ax.plot([x - w, x + w], [y - k * 0.12, y - k * 0.12], color="#222", lw=1.8)


def dot(ax, x, y, c):
    ax.plot(x, y, "o", ms=6, color=c)


def draw():
    fig, ax = plt.subplots(figsize=(13, 16))
    ax.set_xlim(-1, 21)
    ax.set_ylim(-26.1, 3.2)
    ax.set_aspect("equal")
    ax.axis("off")
    CX, MX = 2.0, 15.5                       # camera pin x, Mega pin x
    ax.add_patch(plt.Rectangle((-0.6, -22.6), 2.6, 23.3, fc="#eef3fb", ec="#1f4e9c", lw=2))
    ax.text(0.7, 1.2, "OV7670\ncamera", ha="center", fontsize=13, weight="bold", color="#1f4e9c")
    ax.add_patch(plt.Rectangle((MX, -20.3), 3.6, 21.0, fc="#eefaf0", ec="#1b7d3a", lw=2))
    ax.text(MX + 1.8, 1.2, "Arduino Mega 2\n(5 V board)", ha="center", fontsize=13, weight="bold", color="#1b7d3a")
    for cam, alt, mega, y, col, extra in ROWS:
        ax.text(CX - 0.15, y, cam + ("  (%s)" % alt if alt else ""), ha="right", va="center", fontsize=9.5,
                weight="bold")
        ax.plot(CX, y, "s", ms=6, color="#1f4e9c")
        if mega:
            if extra == "divider":                       # D11 -> 1.8k -> node -> camera; node -> 3.3k -> GND
                node = 6.0
                ax.plot([CX, node], [y, y], color=col, lw=2)
                resistor(ax, node, y, node + 4.0, y, "1.8 k", col)
                ax.plot([node + 4.0, MX], [y, y], color=col, lw=2)
                dot(ax, node, y, col)
                resistor(ax, node, y, node, y - 1.5, "3.3 k", "#222")
                gnd(ax, node, y - 1.5)
                ax.text(node + 2.0, y + 0.5, "8 MHz clock: 5 V → about 3.2 V", ha="center", fontsize=8.5,
                        color="#555")
            else:
                ax.plot([CX, MX], [y, y], color=col, lw=2)
            ax.plot(MX, y, "s", ms=6, color="#1b7d3a")
            ax.text(MX + 0.2, y, mega + {"D21": "  (SCL)", "D20": "  (SDA)", "D11": "  (OC1A)",
                                         "3.3V": "  pin", "D35": "  (PC2)", "D36": "  (PC1)", "D37": "  (PC0)"}.get(mega, ""),
                    ha="left", va="center", fontsize=9.5, weight="bold")
            if extra in ("pullup_up", "pullup_down"):
                px = 9.0 if extra == "pullup_up" else 11.0
                d = 1.3 if extra == "pullup_up" else -1.6
                dot(ax, px, y, col)
                resistor(ax, px, y, px, y + d, "4.7 k", "#d62728")
                vcc(ax, px, y + d, up=extra == "pullup_up")
        elif extra == "to3v3":
            ax.plot([CX, 4.0], [y, y], color=col, lw=2)
            ax.plot([4.0, 4.0], [y, y + 0.5], color=col, lw=2)
            vcc(ax, 4.0, y + 0.5)
        elif extra == "togn":
            ax.plot([CX, 4.0], [y, y], color=col, lw=2)
            ax.plot([4.0, 4.0], [y, y - 0.4], color="#222", lw=2)
            gnd(ax, 4.0, y - 0.4)
    ax.text(10.5, -17.1, "D0..D7 = PORTA\n(D22..D29)", ha="center", fontsize=9, color="#17becf",
            bbox=dict(fc="w", ec="none"))
    ax.text(10.5, 2.4, "GuardianBot v4.2 – OV7670 test on Mega 2 (ov7670_mega_test)", ha="center", fontsize=15,
            weight="bold")
    notes = ["3V3 goes to the Mega's 3.3V pin – NEVER to 5V.  Nothing on Mega 2 may put 5 V on a camera pin.",
             "The sketch switches off the Mega's own 5 V pull-ups on D20/D21: only the two 4.7 k to 3.3 V pull up the bus.",
             "Dupont leads under 15 cm (XCLK and PCLK most of all). Mega 2 only, no other module connected.",
             "Every 3.3V symbol = the Mega's 3.3V pin; every ground symbol = Mega GND (join them on a breadboard row).",
             "Parts: 2 × 4.7 k, 1 × 1.8 k, 1 × 3.3 k.   Guide: sensor test guide, section A12."]
    for i, t in enumerate(notes):
        ax.text(-0.6, -23.6 - i * 0.55, t, fontsize=10, color="#b00" if i == 0 else "#222",
                weight="bold" if i == 0 else "normal")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=110, bbox_inches="tight")
    print("written", os.path.normpath(OUT))


if __name__ == "__main__":
    check()
    draw()
