"""
s3_carrier.py - GuardianBot v4.6 ESP32-S3 carrier on a 5 x 7 cm single-dot perfboard (18 x 24 holes).
(v4.6: the same board as v4.4 / v4.5; top-deck holes at (-5.5, +-32.5). The OV7670 now stands upright on a
 right-angle 2 x 9 header, so the ribbon is plain female-female Dupont at both ends.)

The ESP32-S3-DevKitC-1 (N16R8) plugs FACE-UP into two 1x22 female headers (rows 25.4 mm = 10 holes apart, Espressif
drawing). The carrier sits flat on the top deck behind the camera mast on two M3 nylon spacers (deck holes
x = +5.5 mm, y = +-32.5 mm). USB-C end = robot's LEFT, antenna end = robot's RIGHT, J1 row = FRONT.
  * CAM (1x18 male, front edge): 18-wire female-female ribbon to the OV7670 on the mast, + the 2 x 4.7 k pull-ups
  * LINK (1x5 male, rear edge): 5-wire cable to the deck's LINK header (same pin order; pin 1 = 5 V is left empty)
  * PWR (1x2 male, rear edge): 5V / GND lead from the deck's S3PWR header (powers the S3)
  * T21 (1 pin, rear edge): Dupont to the deck's T21 pin (camera tilt SG90 signal, GPIO21)
Pins = firmware/esp32s3_brain/cam_ov7670.h, config.h (checked below).
Writes: s3_carrier_top.png, s3_carrier_bottom_all.png, s3_carrier_step1..3.png, GuardianBot_v4.6_S3_carrier.pdf,
        s3_carrier_wires.md
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import perfroute as PR  # noqa: E402

FW = os.path.join(HERE, "..", "..", "firmware", "esp32s3_brain")

# DevKitC-1 headers, pin 1 at the antenna end (Espressif user guide, J1 / J3 tables)
J1 = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13",
      "14", "5V", "G"]
J3 = ["G", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20",
      "19", "G", "G"]
# OV7670 18-pin module header, read pair by pair (3V3 GND / SIOC SIOD / VSYNC HREF / PCLK XCLK / D7 D6 / D5 D4 /
# D3 D2 / D1 D0 / RESET PWDN) = the order of the 1x18 header and of the ribbon
CAM = ["3V3", "GND", "SIOC", "SIOD", "VSYNC", "HREF", "PCLK", "XCLK", "D7", "D6", "D5", "D4", "D3", "D2", "D1", "D0",
       "RESET", "PWDN"]


def firmware_pins():
    cam = open(os.path.join(FW, "cam_ov7670.h")).read()
    cfg = open(os.path.join(FW, "config.h")).read()
    gp = {}
    for name, val in re.findall(r"#define CAM_PIN_(\w+)\s+(\d+)", cam):
        gp[name] = val
    gp["LINK_RX"] = re.search(r"#define LINK_RX_PIN (\d+)", cfg).group(1)
    gp["LINK_TX"] = re.search(r"#define LINK_TX_PIN (\d+)", cfg).group(1)
    gp["TILT"] = re.search(r"#define TILT_PIN (\d+)", cfg).group(1)
    return gp


def nets_for_gpio():
    gp = firmware_pins()
    out = {}
    for sig in ("D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "PCLK", "VSYNC", "HREF", "XCLK", "SIOD", "SIOC"):
        out[gp[sig]] = "CAM_" + sig
    out[gp["LINK_RX"]] = "ESP_RX"
    out[gp["LINK_TX"]] = "ESP_TX"
    out[gp["TILT"]] = "TILT_SIG"
    return out


class Carrier:
    P = 2.54
    OX, OY = -11.5 * 2.54, -8.5 * 2.54      # board centre = page (0, 0)
    U = (0, 23)                            # u: column, page left (robot left, USB end) -> right (antenna end)
    V = (0, 17)                            # v: row, rear (0) -> front (17)
    W, H = 70.0, 50.0
    HOLES = ((-32.5, 0.0), (32.5, 0.0))    # M3 nylon spacers (deck holes y = +-32.5)
    steps = [("power: 5 V, 3.3 V, GND, camera RESET and PWDN", ["+5V", "+3V3", "GND"]),
             ("camera bus: D0-D7, PCLK, VSYNC, HREF, XCLK, SIOD, SIOC",
              ["CAM_" + s for s in ("D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "PCLK", "VSYNC", "HREF", "XCLK",
                                    "SIOD", "SIOC")]),
             ("link to the Mega deck, tilt servo signal", ["ESP_RX", "ESP_TX", "TILT_SIG"])]

    def __init__(self):
        g = nets_for_gpio()
        self.pin_names = {}

        def sock_net(name, row, i):
            if name == "G":
                return "GND"
            if name == "3V3":
                return "+3V3"
            if name == "5V":
                return "+5V"
            return g.get(name, "nc_%s_%d" % (row, i))
        j1 = [(22 - i, 13, sock_net(n, "J1", i)) for i, n in enumerate(J1)]
        j3 = [(22 - i, 3, sock_net(n, "J3", i)) for i, n in enumerate(J3)]
        for i, n in enumerate(J1):
            self.pin_names[(22 - i, 13)] = n if not n.isdigit() else "IO" + n
        for i, n in enumerate(J3):
            self.pin_names[(22 - i, 3)] = n if not n.isdigit() else "IO" + n
        camnet = {"3V3": "+3V3", "GND": "GND", "RESET": "+3V3", "PWDN": "GND"}
        cam = [(3 + i, 16, camnet.get(n, "CAM_" + n)) for i, n in enumerate(CAM)]
        for i, n in enumerate(CAM):
            self.pin_names[(3 + i, 16)] = n
        link = [(13 + i, 1, n) for i, n in enumerate(["nc_link1", "GND", "ESP_RX", "ESP_TX", "+3V3"])]
        for (u, v, n), t in zip(link, ["(empty)", "GND", "IO41", "IO42", "3V3"]):
            self.pin_names[(u, v)] = t
        pwr = [(20, 1, "+5V"), (21, 1, "GND")]
        self.pin_names[(20, 1)], self.pin_names[(21, 1)] = "5V", "GND"
        self.pin_names[(5, 1)] = "IO21"
        # pull-up resistors lie in row 14, just behind the camera header, between its SIOC/SIOD pins and 3V3
        sioc_u = 3 + CAM.index("SIOC")
        siod_u = 3 + CAM.index("SIOD")
        self.parts = [
            ("J1", "sock", j1, "1x22 female (S3 left row = FRONT)"),
            ("J3", "sock", j3, "1x22 female (S3 right row = REAR)"),
            ("CAM", "hdr", cam, "1x18 male: ribbon to the OV7670 (3V3 GND SIOC SIOD VSYNC HREF PCLK XCLK D7..D0 RESET PWDN)"),
            ("R10", "res", [(sioc_u, 14, "CAM_SIOC"), (sioc_u - 4, 14, "+3V3")], "4.7k: SIOC pull-up"),
            ("R11", "res", [(siod_u, 15, "CAM_SIOD"), (siod_u + 4, 15, "+3V3")], "4.7k: SIOD pull-up"),
            ("LINK", "hdr", link, "1x5 male: (empty) GND GPIO41(RX) GPIO42(TX) 3V3 -> deck LINK"),
            ("PWR", "hdr", pwr, "1x2 male: 5V GND <- deck S3PWR"),
            ("T21", "pin", [(5, 1, "TILT_SIG")], "1 pin: GPIO21 -> deck T21 (tilt servo)"),
        ]
        self.fixed = []
        from shapely.geometry import Point, box
        o = box(-self.W / 2 + 1.0, -self.H / 2 + 1.0, self.W / 2 - 1.0, self.H / 2 - 1.0)
        for c in self.HOLES:
            o = o.difference(Point(*c).buffer(3.0))
        self._ok, self._Point = o, Point
        self._check(g)

    def _check(self, g):
        need = {"CAM_" + s for s in ("D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "PCLK", "VSYNC", "HREF", "XCLK",
                                     "SIOD", "SIOC")} | {"ESP_RX", "ESP_TX", "TILT_SIG"}
        onj = {n for r, k, ps, _ in self.parts if r in ("J1", "J3") for _, _, n in ps}
        miss = need - onj
        if miss:
            sys.exit("GPIO not on the DevKitC-1 headers: %s" % miss)
        bad = [p for p in g if p in ("35", "36", "37", "19", "20", "0", "3", "45", "46", "43", "44")]
        if bad:
            sys.exit("firmware uses a forbidden S3 pin: %s" % bad)

    def allowed(self, px, py):
        return self._ok.contains(self._Point(px, py))

    def hole_name(self, u, v):
        return "R%dC%d" % (18 - v, u + 1)

    def draw_outline(self, ax, pg):
        import matplotlib.patches as mp
        w, h = self.W / 2, self.H / 2
        ax.add_patch(mp.Polygon([pg(-w, -h), pg(w, -h), pg(w, h), pg(-w, h)], closed=True, fc="#fbfaf5", ec="k",
                                lw=0.9))
        for c in self.HOLES:
            ax.add_patch(mp.Circle(pg(*c), 1.6, fc="white", ec="#c00", lw=0.7))
        # the S3 board itself (above the sockets), USB end left, antenna right
        x0, x1 = self.OX + 0.0 * self.P - 4.0, self.OX + 23 * self.P + 4.5
        y0, y1 = self.OY + 3 * self.P - 1.3, self.OY + 13 * self.P + 1.3
        ax.add_patch(mp.Polygon([pg(x0, y0), pg(x1, y0), pg(x1, y1), pg(x0, y1)], closed=True, fill=False, ec="#999",
                                lw=0.7, ls="--"))
        ax.text(*pg((x0 + x1) / 2, (y0 + y1) / 2 + 2.5), "ESP32-S3-DevKitC-1 plugs in FACE-UP here",
                ha="center", va="center", fontsize=6.5, color="#888")
        ax.text(*pg((x0 + x1) / 2, (y0 + y1) / 2 - 2.5), "USB-C end = robot's LEFT      antenna end = robot's RIGHT",
                ha="center", va="center", fontsize=5.5, color="#888")
        ax.annotate("", xy=pg(0, h + 7), xytext=pg(0, h + 2), arrowprops=dict(arrowstyle="-|>", lw=0.8))
        ax.text(*pg(0, h + 7.5), "FRONT (camera mast)", fontsize=6, ha="center", va="bottom", weight="bold")

    def draw_fixed(self, ax, pg, upg, labels):
        if not labels:
            return
        for (u, v), t in self.pin_names.items():
            px, py = upg(u, v)
            if v in (13, 3):
                ax.text(px, py + (-1.6 if v == 13 else 1.6), t, fontsize=3.4, ha="center",
                        va="top" if v == 13 else "bottom", rotation=90, color="#333", zorder=7)
            else:
                ax.text(px, py + (1.6 if v == 16 else -1.6), t, fontsize=3.4, ha="center",
                        va="bottom" if v == 16 else "top", rotation=90, color="#333", zorder=7)


def render(board, wires):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    nets_used = {w["net"] for w in wires}
    pages = [("top", None, "TOP VIEW (parts side)",
              "Sockets, headers and the two 4.7 k resistors go on this side; the S3 plugs in face-up. "
              "Red square = pin 1. Pin names = DevKitC-1 / OV7670 labels.")]
    pages.append(("bottom", None, "BOTTOM VIEW, all wires",
                  "Board turned over (left and right swapped). Numbers = s3_carrier_wires.md."))
    for i, (t, ns) in enumerate(board.steps):
        nw = sum(1 for w in wires if w["step"] == i and w["kind"] == "wire")
        nb = sum(1 for w in wires if w["step"] == i and w["kind"] == "bridge")
        pages.append(("bottom", i, "BOTTOM VIEW, step %d of %d: %s" % (i + 1, len(board.steps), t),
                      "Solder these %d wires%s (bold, numbered). Grey = earlier steps." %
                      (nw, " and %d solder bridge%s" % (nb, "s" if nb > 1 else "") if nb else "")))
    names = ["s3_carrier_top.png", "s3_carrier_bottom_all.png"] + ["s3_carrier_step%d.png" % (i + 1)
                                                                   for i in range(len(board.steps))]
    out_pdf = os.path.join(HERE, "GuardianBot_v4.6_S3_carrier.pdf")
    with PdfPages(out_pdf) as pdf:
        for (side, st, title, sub), name in zip(pages, names):
            fig = plt.figure(figsize=(13.0, 10.0))
            ax = fig.add_axes([0.02, 0.07, 0.96, 0.83])
            ax.set_aspect("equal")
            ax.axis("off")
            PR.draw_board(ax, board, side, wires, hi_step=st)
            ax.set_xlim(-40, 40)
            ax.set_ylim(-29, 35)
            fig.text(0.02, 0.955, "GuardianBot v4.6 ESP32-S3 carrier (5 x 7 cm, single-dot) - " + title, fontsize=14,
                     weight="bold")
            fig.text(0.02, 0.925, sub, fontsize=9.5)
            lax = fig.add_axes([0.02, 0.01, 0.96, 0.05])
            lax.axis("off")
            lax.set_xlim(0, 300)
            lax.set_ylim(-3, 3)
            PR.legend(lax, 2, 0, nets_used, dx=34)
            fig.savefig(os.path.join(HERE, name), dpi=130)
            pdf.savefig(fig)
            plt.close(fig)
        fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
        for i, side in enumerate(("top", "bottom")):
            ax = fig.add_axes([0, 0.5 - 0.5 * i, 1, 0.5])
            ax.set_xlim(-105, 105)
            ax.set_ylim(-74, 74)
            ax.set_aspect("equal")
            ax.axis("off")
            PR.draw_board(ax, board, side, wires, hi_step=None, numbers=False)
            ax.text(-95, 60, "1:1 %s view (print at 100 %%)" % side, fontsize=9, weight="bold")
        ax.plot([-95, 5], [-60, -60], color="k", lw=0.8)
        ax.text(8, -61, "100 mm (measure it)", fontsize=7)
        pdf.savefig(fig)
        plt.close(fig)
    return out_pdf, names


def main():
    board = Carrier()
    wires = PR.build_wires(board)
    parent = {}

    def f(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x
    for w in wires:
        parent[f(w["a"])] = f(w["b"])
    for n, pts in PR.collect(board).items():
        if len(pts) > 1 and len({f(lab) for _, _, lab in pts}) != 1:
            sys.exit("net %s not joined" % n)
    nw = sum(1 for w in wires if w["kind"] == "wire")
    print("S3 carrier: %d wires + %d bridges, all nets joined, pins match the firmware" % (nw, len(wires) - nw))
    PR.write_list(os.path.join(HERE, "s3_carrier_wires.md"), board, wires,
                  "GuardianBot v4.6 ESP32-S3 carrier – every wire, in soldering order",
                  ["Made by `s3_carrier.py`. GPIO numbers are read from `firmware/esp32s3_brain/cam_ov7670.h` "
                   "and `config.h`; the DevKitC-1 header order is Espressif's (J1 / J3, pin 1 at the antenna end).",
                   "",
                   "- Board: 5 × 7 cm single-dot perfboard (18 × 24 holes). **R** = row from the FRONT edge, "
                   "**C** = column from the LEFT edge, counted on the **top** side. Work from the step pictures "
                   "(`s3_carrier_step1.png` …), drawn as seen from below.",
                   "- Parts: 2 × 1×22 female headers (J1 front, J3 rear, **10 holes apart**: lay the S3 on them before "
                   "soldering), 1×18 male (CAM), 1×5 male (LINK), 1 male pin (T21), 2 × 4.7 kΩ (R10 SIOC, R11 SIOD).",
                   "- Drill the two M3 holes in the end margins, on the middle row (65 mm apart), for the nylon spacers.",
                   "- The camera ribbon keeps its order: CAM pin 1 (3V3) goes to the OV7670 3V3 pin, pin 2 to GND, "
                   "pin 3 SIOC, pin 4 SIOD … pin 17 RESET, pin 18 PWDN (the module's 2 × 9 header read pair by pair).",
                   "- The LINK header has the same pin order as the deck's LINK header, so the cable is straight: "
                   "pin 2 = GND, 3 = GPIO41 (RX), 4 = GPIO42 (TX), 5 = 3V3. **Pin 1 stays empty** on both ends, "
                   "as in `hardware/electronics_v4.6/README.md`: the S3 gets its 5 V on **PWR** from the deck's S3PWR header.",
                   "- **Unplug the PWR 5V lead while the S3 is on USB** (the deck's 5 V and the PC's 5 V must never meet)."])
    pdf, names = render(board, wires)
    print("written", pdf, ", ".join(names))


if __name__ == "__main__":
    main()
