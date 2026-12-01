"""make_check_pdf.py - 1:1 A4 check prints of the v4.5 acrylic parts. Print at 100 % / "Actual size",
measure the 100 mm bar, then lay the real parts (bracket + N20, sensors, SG90, battery) on the paper BEFORE cutting."""
import os, sys
os.environ.setdefault("REPO_HW", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from shapely.geometry import MultiPolygon
import make_full_acrylic as M

W, H = 210.0, 297.0


def page(pdf, title, items, notes=()):
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect("equal"); ax.axis("off")
    ax.text(10, H - 10, title, fontsize=9, weight="bold")
    ax.plot([10, 110], [12, 12], "k-", lw=1.2); ax.text(10, 14, "100 mm - measure this", fontsize=6)
    for i, t in enumerate(notes):
        ax.text(10, H - 16 - 4 * i, t, fontsize=5.5)
    for p, (ox, oy), label in items:
        q = p.transformed(ox, oy, 0)
        g = q.body
        for gg in (g.geoms if isinstance(g, MultiPolygon) else [g]):
            ax.plot(*gg.exterior.xy, color="red", lw=0.4)
            for r in gg.interiors:
                ax.plot(*r.xy, color="red", lw=0.4)
        for x, y, d in q.holes:
            ax.add_patch(plt.Circle((x, y), d / 2, fill=False, color="red", lw=0.4))
            ax.plot([x - 0.6, x + 0.6], [y, y], "k-", lw=0.2); ax.plot([x, x], [y - 0.6, y + 0.6], "k-", lw=0.2)
        for e in q.engrave:
            ax.plot(*e.xy, color="blue", lw=0.4)
        b = q.body.bounds
        ax.text(b[0], b[3] + 1.5, label, fontsize=5.5, color="green")
    pdf.savefig(fig); plt.close(fig)


parts = {p.pid: p for p in M.build()}
with PdfPages(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_prints_1to1_A4.pdf")) as pdf:
    page(pdf, "1  BASE deck 1:1 (top side up, robot forward = page RIGHT)", [(parts["BASE"], (105, 150), "BASE")],
         ["Lay a motor in its bracket on the blue outline: shaft on the blue centre line, gearbox face at the notch edge,",
          "both screws inside the red U-slots (x = +-9 mm). Check the floor TCS3200 holes, caster slots and QTR slots too."])
    page(pdf, "2  TOP deck 1:1 (top side up, robot forward = page RIGHT)", [(parts["TOP"], (105, 150), "TOP")],
         ["Lay the S3 carrier (5 x 7 cm) and the OLED on their engraved outlines; check their holes, the LED holes and the tray columns.",
          "Lay each VNH5019 (38.1 x 27.9) on its engraved outline; its wires go down the 14 x 6 slot behind it (v4.5b)."])
    page(pdf, "3  MID deck 1:1 (perfboard version + back-ToF notch)", [(parts["MID"], (105, 150), "MID")],
         ["The 9 x 15 cm perfboard sits on top of this plate. Rod holes must line up with BASE and TOP."])
    page(pdf, "4  Camera mast, arm, camera plate, foot, rib, sonar hangers, back ToF hanger",
         [(parts["MAST"], (60, 200), "MAST (x = mm from the lens, z = above the top deck)"),
          (parts["RIB"], (120, 205), "RIB"), (parts["FOOT"], (175, 225), "FOOT"),
          (parts["ARM"], (75, 120), "ARM"), (parts["CAM"], (160, 135), "CAM plate"),
          (parts["USH"], (50, 60), "USH (+1 spare)"), (parts["BTH"], (120, 70), "BTH")],
         ["SG90 check: push the servo through the MAST window, both tab holes must sit on the 2 small holes (27.8 mm).",
          "HC-SR04 check: both cans must drop through the 17 mm holes of USH (26 mm apart). OV7670: 4 holes 28 mm apart."])
    page(pdf, "5  ToF uprights + gussets, battery tray + fences, caster spacers",
         [(parts["P40"], (20, 230), "P40 (z 40)"), (parts["P58"], (45, 220), "P58 (z 58, sideways)"),
          (parts["G40"], (70, 240), "G40"), (parts["G58"], (95, 240), "G58"),
          (parts["CS"], (150, 245), "CS"), (parts["W"], (175, 245), "W"),
          (parts["TRAY"], (95, 120), "TRAY (battery outline engraved)"), (parts["FE"], (30, 60), "FE"),
          (parts["FS"], (120, 60), "FS")],
         ["Lay the 3S pack on the engraved outline of TRAY (110 x 35 mm). VL53L0/1XV2 25 x 10: standing on P40 (pins beside it), sideways on P58 (pins through the window)."])
print("check_prints_1to1_A4.pdf written")
