"""
make_templates.py - GuardianBot v4.2 prototype: 1:1 cutting templates for plastic sheet (no 3-D printer).

Writes cutting_templates.pdf (A4 portrait, 1:1) and deck_mid_proto.dxf into this folder, plus a PNG preview of
every page (templates_p1.png ...). Print the PDF at "Actual size" / 100 % (NOT "fit to page"), check the 100 mm
scale bar on page 1, glue the paper on the plastic with a glue stick, cut, drill, peel the paper off.

Pages
  1  how to use + scale check + parts list
  2  base deck  (from ../acrylic/deck_base_3mm.dxf)  + placement marks
  3  mid deck   (perfboard version, under the perfboard deck of perf_layout.py; also deck_mid_perf.dxf)
  4  top deck   (from ../acrylic/deck_top_3mm.dxf)   + placement marks
  5  camera mast (SG90 tilt) + tilt arm + camera plate  (sections of the v4.2 CAD, exact)
  6  ToF posts, back ToF hanger, front TCS bracket, caster spacer
  7  HC-SR04 hangers, rear pocket, gripper arms
  8  (old option) mid deck for the two vero boards A and B (deck_mid_proto.dxf)

Decks: top view, robot FORWARD = page UP, robot LEFT = page LEFT. Origin (+) = robot centre (wheel axle).
Every number comes from ../cad/guardianbot_geometry.py and ../cad/make_printed_parts.py (same as the simulation).
Run:  python make_templates.py      (needs: pip install matplotlib ezdxf cadquery)
"""
import math
import os
import sys

import ezdxf
import ezdxf.path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle, FancyArrow  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad"))
import guardianbot_geometry as G  # noqa: E402

MM = 1000.0
PW, PH = 210.0, 297.0
M2, M25, M3 = 2.2, 2.7, 3.2
CUT, MARK, FOLD, TXT = "black", "#1f6fd1", "#d12f1f", "#333333"

# prototype mid deck: the Mega right-side-up, moved 3 mm back so board A fits in front of it
MEGA_DX = -3.0
MEGA_W, MEGA_L = 53.34, 101.6
MEGA_HOLES_UV = [(13.97, 2.54), (15.24, 50.8), (90.17, 50.8), (96.52, 2.54)]   # u along the board, v across
BOARD_A = (24.65 + 15.5, 0.0, 31.0, 84.0)      # centre x, y, size x (12 strips), size y (33 holes)
BOARD_B = (-62.65 + 15.5, 0.0, 31.0, 46.0)


def mega_xy(u, v):
    """Mega right-side-up, USB end to the robot's LEFT (+y): u (board length) -> -y, v (board width) -> +x."""
    return v - MEGA_W / 2 + MEGA_DX, MEGA_L / 2 - u


# ------------------------------------------------------------------ page helpers
def new_page(title, sub=""):
    fig = plt.figure(figsize=(PW / 25.4, PH / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, PW)
    ax.set_ylim(0, PH)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.text(10, PH - 12, title, fontsize=13, weight="bold", color=TXT)
    if sub:
        ax.text(10, PH - 18, sub, fontsize=7.5, color=TXT)
    ax.text(PW - 10, 6, "GuardianBot v4.2 prototype - print at 100 % (actual size)", fontsize=6, ha="right", color="#777")
    scale_bar(ax, 10, 6, 50)
    return fig, ax


def scale_bar(ax, x, y, length):
    ax.plot([x, x + length], [y, y], color="k", lw=0.8)
    for k in range(0, int(length) + 1, 10):
        ax.plot([x + k, x + k], [y, y + (2.5 if k % 50 == 0 else 1.5)], color="k", lw=0.5)
    ax.text(x + length + 2, y - 1, "%d mm" % length, fontsize=6)


def hole(ax, x, y, d, color=CUT, label=None, fs=4.5):
    ax.add_patch(Circle((x, y), d / 2, fill=False, ec=color, lw=0.5))
    c = max(d / 2 + 1.0, 2.0)
    ax.plot([x - c, x + c], [y, y], color=color, lw=0.2)
    ax.plot([x, x], [y - c, y + c], color=color, lw=0.2)
    if label:
        ax.text(x + c + 0.5, y + 0.5, label, fontsize=fs, color=color)


def rect(ax, x0, y0, w, h, color=CUT, lw=0.6, ls="-", fill=None, alpha=1.0):
    ax.add_patch(Rectangle((x0, y0), w, h, fill=fill is not None, fc=fill or "none", ec=color, lw=lw, ls=ls,
                           alpha=alpha))


def poly(ax, pts, color=CUT, lw=0.6, ls="-", closed=True):
    ax.add_patch(Polygon(pts, closed=closed, fill=False, ec=color, lw=lw, ls=ls))


def dim(ax, x0, y0, x1, y1, text, off=3.0, fs=5):
    """Dimension line with the value, offset to the left of the direction (x0,y0)->(x1,y1)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * off, dx / L * off
    ax.annotate("", xy=(x1 + nx, y1 + ny), xytext=(x0 + nx, y0 + ny),
                arrowprops=dict(arrowstyle="<->", lw=0.35, color="#555", shrinkA=0, shrinkB=0))
    ang = math.degrees(math.atan2(dy, dx))
    if ang > 90 or ang < -90:
        ang += 180
    ax.text((x0 + x1) / 2 + nx * 1.6, (y0 + y1) / 2 + ny * 1.6, text, fontsize=fs, ha="center", va="center",
            rotation=ang, color="#555")


def label(ax, x, y, text, fs=6, color=TXT, **kw):
    ax.text(x, y, text, fontsize=fs, color=color, **kw)


# ------------------------------------------------------------------ deck pages
def deck_to_page(cx, cy):
    """Robot (x fwd, y left) in mm -> page mm, page centre (cx, cy): forward = up, left = left."""
    return lambda x, y: (cx - y, cy + x)


def draw_dxf(ax, path, P):
    for e in ezdxf.readfile(path).modelspace():
        try:
            pts = [P(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(0.05)]
        except Exception:
            continue
        if len(pts) > 1:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=CUT, lw=0.55)


def centre_mark(ax, P, r=75):
    x, y = P(0, 0)
    ax.plot([x - 4, x + 4], [y, y], color=MARK, lw=0.3)
    ax.plot([x, x], [y - 4, y + 4], color=MARK, lw=0.3)
    ax.annotate("", xy=P(r + 14, 0), xytext=P(r + 3, 0), arrowprops=dict(arrowstyle="-|>", color=MARK, lw=0.6))
    label(ax, *P(r + 15, 2), "FORWARD", color=MARK, fs=6)
    label(ax, *P(-2, r + 12), "LEFT", color=MARK, fs=6, ha="right")


def box_mark(ax, P, x, y, sx, sy, text, ls="--", color=MARK, fs=4.8, ang=0.0):
    """Outline of a module (robot frame, centre x y, size sx along x, sy along y, rotated ang about z)."""
    c, s = math.cos(ang), math.sin(ang)
    pts = []
    for u, v in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)):
        pts.append(P(x + u * c - v * s, y + u * s + v * c))
    poly(ax, pts, color=color, lw=0.45, ls=ls)
    if text:
        px, py = P(x, y)
        label(ax, px, py, text, color=color, fs=fs, ha="center", va="center")


def tof_arrow(ax, P, name, color=MARK):
    x, y, z, a = G.TOF[name]
    x, y = x * MM, y * MM
    p0, p1 = P(x, y), P(x + 9 * math.cos(a), y + 9 * math.sin(a))
    ax.add_patch(FancyArrow(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], width=0.4, head_width=2.2,
                            head_length=2.2, color=color, length_includes_head=True))
    tx, ty = P(x - 7 * math.cos(a), y - 7 * math.sin(a))
    label(ax, tx, ty, "%s\nz%d" % (name.replace("tof_", "ToF "), round(z * MM)), fs=4.2, color=color, ha="center",
          va="center")


def page_base(pdf):
    fig, ax = new_page("2  BASE deck (3 mm plastic) - top side up",
                       "black = cut / drill.  blue = where parts go (dashed = under the deck).  "
                       "Arrows = ToF viewing direction, z = sensor height above the FLOOR in mm.")
    P = deck_to_page(105, 160)
    draw_dxf(ax, os.path.join(HERE, "..", "acrylic", "deck_base_3mm.dxf"), P)
    centre_mark(ax, P)
    th = G.TRACK_HALF * MM
    for s in (1, -1):
        box_mark(ax, P, 0, s * th, 2 * G.WHEEL_R * MM, G.WHEEL_W * MM, "wheel", ls="-.")
        box_mark(ax, P, 0, s * 41.0, 12, 24, "N20 + gearbox\n(zip-tie through\nthe 2 holes)", fs=3.8)
    box_mark(ax, P, G.CASTER_X * MM, 0, 12, 30, "caster\n(under)", fs=4)
    lb = G.LINE_BOARD
    box_mark(ax, P, G.LINE_X * MM, 0, lb[0] * MM, lb[1] * MM, "", ls="--")
    label(ax, *P(G.LINE_X * MM + 9, -36), "QTR-8RC (under, 5 mm off the floor)", fs=4.2, color=MARK)
    (bx, by), (bl, bw, bh) = G.BATTERY
    box_mark(ax, P, bx * MM, by * MM, bl * MM, bw * MM, "2S LiPo\n(on top, velcro)", ls=":", fs=4.5)
    tx, ty, tz = G.TCS_FLOOR
    box_mark(ax, P, tx * MM, ty * MM, 28, 28, "floor TCS3200\n(under, lens\n8 mm off floor)", fs=3.6)
    box_mark(ax, P, G.TCS_FRONT[0] * MM - 6.0, 0, 12, 40, "", ls="--")
    label(ax, *P(G.TCS_FRONT[0] * MM + 6, 22), "front TCS bracket (p.6)", fs=4.2, color=MARK)
    for name in ("tof_front", "tof_fl", "tof_fr", "tof_lf", "tof_lr", "tof_rf", "tof_rr"):
        tof_arrow(ax, P, name)
    # pocket walls (p.7)
    px, ihw, fx, mhw = G.POCKET_X * MM, G.POCKET_IN_HW * MM, G.POCKET_FLARE_X * MM, G.POCKET_MOUTH_HW * MM
    hx = G.HINGE_X * MM + 6.0
    for s in (1, -1):
        ax.plot(*zip(P(px, s * ihw), P(fx, s * ihw), P(hx, s * mhw)), color=MARK, lw=0.5, ls="--")
    ax.plot(*zip(P(px, ihw), P(px, -ihw)), color=MARK, lw=0.5, ls="--")
    label(ax, *P(-30, 0), "rear pocket\n(p.7)", fs=4.5, color=MARK, ha="center", va="center")
    for x, y in G.BASE_STANDOFFS:
        label(ax, *P(x * MM + 4, y * MM), "rod", fs=3.8, color=MARK)
    notes = [
        "Base deck: 3 mm plastic (PVC foam / acrylic / doubled coroplast with the flutes crossed). Corrugated board alone",
        "bends too much here - the wheels, caster and QTR heights depend on it staying flat.",
        "Holes: 3.2 mm for M3, 2.7 mm for M2.5. Drill small first, then open up. The 7 ToF posts each use the 2 holes on",
        "their arrow line (front hole optional, see p.6). Deck spacing: M3 threaded rod at the 4 'rod' holes, nuts above and",
        "below each deck: mid-deck UNDERSIDE 54.5 mm above the base TOP surface, top-deck underside 89.5 mm above it.",
        "Measure with a ruler at all 4 rods - this sets the sensor heights, not the plastic thickness.",
    ]
    for i, t in enumerate(notes):
        label(ax, 10, 64 - i * 4.2, t, fs=6)
    pdf.savefig(fig)
    return fig


def page_mid(pdf):
    sys.path.insert(0, os.path.join(HERE, "..", "cad", "deck_v4"))
    import deck_design as DD
    fig, ax = new_page("8  (old option) MID deck for two VERO boards A and B - use page 3 instead",
                       "Replaces deck_mid_3mm_vero_fallback.dxf for the prototype.  Same outline, servo hubs and rods; "
                       "Mega moved 3 mm back so board A fits.")
    P = deck_to_page(105, 160)
    R = DD.R_DECK
    holes = [(hx, hy, DD.HUB_D, "servo shaft") for hx, hy in DD.HUBS]
    holes += [(x, y, M3, "rod") for x, y in DD.STANDOFFS]
    holes += [(*mega_xy(u, v), M3, None) for u, v in MEGA_HOLES_UV]
    slots = [(-6.0, 58.0, 6.0, 14.0), (-6.0, -58.0, 6.0, 14.0), (62.0, 0.0, 8.0, 10.0),
             (30.0, 48.0, 8.0, 6.0), (30.0, -48.0, 8.0, 6.0)]           # x, y, size x, size y
    ax.add_patch(Circle(P(0, 0), R, fill=False, ec=CUT, lw=0.6))
    for x, y, d, t in holes:
        hole(ax, *P(x, y), d)
        if t:
            label(ax, *P(x - 4.5, y), t, fs=3.8, color=MARK, ha="center")
    for x, y, sx, sy in slots:
        box_mark(ax, P, x, y, sx, sy, "", ls="-", color=CUT)
    centre_mark(ax, P, R)
    # Mega
    box_mark(ax, P, MEGA_DX, 0, MEGA_W, MEGA_L, "", ls="-.")
    label(ax, *P(MEGA_DX + 8, 0), "Arduino Mega 2560\nright-side-up on 4 x M3 x 6 spacers\n"
                                  "(4 holes = its 4 outer holes;\nthe 2 middle ones are not used)",
          fs=4.8, color=MARK, ha="center", va="center")
    label(ax, *P(MEGA_DX, MEGA_L / 2 - 6), "USB / DC jack end -> LEFT", fs=4.3, color=MARK, ha="center")
    label(ax, *P(MEGA_DX, -MEGA_L / 2 + 6), "D22-D53 double header", fs=4.3, color=MARK, ha="center")
    for (cx, cy, sx, sy), nm in ((BOARD_A, "A"), (BOARD_B, "B")):
        box_mark(ax, P, cx, cy, sx, sy, "", ls="-.")
        label(ax, *P(cx + 3, cy), "vero %s\n%d x %d mm\nfoam tape" % (nm, sx, sy), fs=5, color=MARK, ha="center",
              va="center")
        label(ax, *P(cx - 11, cy), "<-  strips run left-right  ->", fs=3.8, color=MARK, ha="center", va="center")
    # servos (on top), under-deck modules
    L, W = G.SERVO_BODY[0] * MM, G.SERVO_BODY[1] * MM
    for s in (1, -1):
        scx = G.HINGE_X * MM + L / 2 - 7.0
        box_mark(ax, P, scx, s * G.HINGE_Y * MM, L, W, "M0170", ls="-.", fs=4)
    for nm, (x, y), (sx, sy) in (("buck 5.0 V", (36.0, 22.0), (43.0, 21.0)), ("buck 5.5 V", (36.0, -22.0), (43.0, 21.0)),
                                 ("MPU6050\n(flat)", (-10.0, -14.0), (16.0, 22.0)),
                                 ("DRV8833", (-10.0, 14.0), (12.7, 20.3))):
        box_mark(ax, P, x, y, sx, sy, nm + "\n(under)", ls=":", fs=3.8)
    notes = [
        "Dash-dot = on top of this deck; dotted = stuck UNDER this deck (double-sided foam tape).",
        "Vero boards: strips run left-right (across the robot); board A's strip 1 (VBAT) is the FRONT edge, board B's",
        "strip 1 (+5V) is the edge next to the Mega. Insulating foam tape under each board (no metal under the copper).",
        "Slots: wires down to the base (front sensors / QTR / TCS) and up to the top deck. Round off the slot ends.",
        "The bucks, gyro and DRV8833 hang under this deck; the gyro must be flat and away from the motor wires.",
        "Also written as deck_mid_proto.dxf (same folder) if you can get it laser-cut.",
    ]
    for i, t in enumerate(notes):
        label(ax, 10, 64 - i * 4.2, t, fs=6)
    pdf.savefig(fig)
    write_mid_dxf(R, holes, slots)
    return fig


def write_mid_dxf(R, holes, slots, name="deck_mid_proto.dxf"):
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    msp.add_circle((0, 0), R)
    for x, y, d, _ in holes:
        msp.add_circle((x, y), d / 2)
    for x, y, sx, sy in slots:
        msp.add_lwpolyline([(x - sx / 2, y - sy / 2), (x + sx / 2, y - sy / 2), (x + sx / 2, y + sy / 2),
                            (x - sx / 2, y + sy / 2)], close=True)
    doc.saveas(os.path.join(HERE, name))


def page_mid_perf(pdf):
    sys.path.insert(0, os.path.join(HERE, "..", "cad", "deck_v4"))
    import deck_design as DD
    import perf_layout as PL
    fig, ax = new_page("3  MID deck - PERFBOARD version (plastic, under the 9 x 15 cm perfboard)",
                       "Perfboard (perf_layout.pdf) on 3-5 mm nuts on this deck; Mega upside-down on the perfboard; "
                       "wires down through the slots.")
    P = deck_to_page(105, 160)
    R = DD.R_DECK
    holes = [(hx, hy, DD.HUB_D, "servo shaft") for hx, hy in DD.HUBS]
    holes += [(x, y, M3, "rod") for x, y in DD.STANDOFFS]
    slots = [(62.0, 0.0, 6.0, 24.0), (0.0, 66.0, 20.0, 4.0), (0.0, -66.0, 20.0, 4.0), (-58.0, 0.0, 8.0, 20.0)]
    ax.add_patch(Circle(P(0, 0), R, fill=False, ec=CUT, lw=0.6))
    for x, y, d, t in holes:
        hole(ax, *P(x, y), d)
        if t:
            label(ax, *P(x - 4.5, y), t, fs=3.8, color=MARK, ha="center")
    for x, y, sx, sy in slots:
        box_mark(ax, P, x, y, sx, sy, "", ls="-", color=CUT)
    centre_mark(ax, P, R)
    ol = PL.outline()
    ax.plot(*zip(*[P(x, y) for x, y in ol.exterior.coords]), color=MARK, lw=0.6, ls="-.")
    label(ax, *P(10, 0), "perfboard outline\n(cut the 9 x 15 cm board to this;\nholes + cut-outs: perf_layout.pdf)",
          fs=5, color=MARK, ha="center", va="center")
    box_mark(ax, P, 0, 0, 2 * PL.MEGA_X, 2 * PL.MEGA_Y, "", ls=":")
    label(ax, *P(-12, 0), "Mega above, upside-down", fs=4.5, color=MARK, ha="center")
    L, W = G.SERVO_BODY[0] * MM, G.SERVO_BODY[1] * MM
    for s in (1, -1):
        scx = G.HINGE_X * MM + L / 2 - 7.0
        box_mark(ax, P, scx, s * G.HINGE_Y * MM, L, W, "M0170", ls="-.", fs=4)
    for nm, (x, y), (sx, sy) in (("buck 5.0 V", (36.0, 22.0), (43.0, 21.0)), ("buck 5.5 V", (36.0, -22.0), (43.0, 21.0)),
                                 ("MPU / GY-50\n(flat)", (-10.0, -14.0), (16.0, 22.0)),
                                 ("DRV8833", (-10.0, 14.0), (12.7, 20.3))):
        box_mark(ax, P, x, y, sx, sy, nm + "\n(under)", ls=":", fs=3.8)
    notes = [
        "Dash-dot = sits on top of this deck; dotted = stuck UNDER this deck (foam tape): bucks, gyro, DRV8833.",
        "The perfboard is held by the 4 rods that pass through it (front pair and rear pair, 3.2 mm holes drilled in",
        "the perfboard), on 3-5 mm of nuts so the wires under it are not squashed. Not higher: the Dupont plugs must",
        "clear the top deck. The gripper servos stand on this deck in the perfboard's two rear notches.",
        "Slots: front = QTR, front ToF, front TCS, bucks; sides = side ToF, encoders; rear = back sensors.",
        "Also written as deck_mid_perf.dxf (same folder).",
    ]
    for i, t in enumerate(notes):
        label(ax, 10, 64 - i * 4.2, t, fs=6)
    pdf.savefig(fig)
    write_mid_dxf(R, holes, slots, "deck_mid_perf.dxf")
    return fig


def page_top(pdf):
    fig, ax = new_page("4  TOP deck (3 mm plastic) - top side up",
                       "black = cut / drill.  blue = where parts go (dashed = hangs under the deck).")
    P = deck_to_page(105, 160)
    draw_dxf(ax, os.path.join(HERE, "..", "acrylic", "deck_top_3mm.dxf"), P)
    centre_mark(ax, P)
    cx = G.CAM_X * MM
    label(ax, *P(cx - 18, 0), "camera mast\nfoot (p.5)", fs=4.5, color=MARK, ha="center", va="center")
    sx, sy, sw, sl = G.S3_CARRIER
    box_mark(ax, P, sx * MM, sy * MM, sw * MM, sl * MM, "ESP32-S3\n(flat, on 6 mm\nspacers)", ls="-.", fs=4.2)
    for name, (x, y, z, a) in G.US.items():
        r = math.hypot(x, y) * MM - 14.0
        box_mark(ax, P, r * math.cos(a) + 2 * math.cos(a), r * math.sin(a), 16, 34, "", ang=a)
        label(ax, *P(r * math.cos(a), -30), "HC-SR04\nhanger (p.7)", fs=4.2, color=MARK, ha="center",
              va="center")
    x, y, z, a = G.TOF["tof_back"]
    box_mark(ax, P, x * MM + 8, y * MM, 16, 18, "", ang=0)
    label(ax, *P(x * MM + 8, y * MM + 13), "back ToF\nhanger (p.6)", fs=4.2, color=MARK, ha="center", va="center")
    (ox, oy), (ol, ow, oh), _ = G.MODULES["oled"]
    box_mark(ax, P, ox * MM, oy * MM, ol * MM, ow * MM, "OLED", ls="-.", fs=4.5)
    (kx, ky), (kl, kw, kh), _ = G.MODULES["keypad"]
    box_mark(ax, P, kx * MM, ky * MM, kl * MM, kw * MM, "keypad\n(stick)", ls="-.", fs=4.2)
    for nm, (x, y) in G.TOP_LEDS.items():
        label(ax, *P(x * MM - 5, y * MM), nm.replace("led_", "LED "), fs=4.2, color=MARK, ha="center")
    for x, y in G.SERVO_TOP_HOLES:
        label(ax, *P(x * MM + 5, y * MM), "servo cap", fs=4, color=MARK, ha="center")
    for x, y in G.TOP_STANDOFFS:
        label(ax, *P(x * MM + 4, y * MM), "rod", fs=3.8, color=MARK)
    notes = [
        "Top deck: 3 mm plastic. The camera mast foot and the two HC-SR04 hangers must be square to the deck edge",
        "(sonar beams straight forward / back) - line them up on the printed marks before the glue sets.",
        "OLED holes: check them against your module before drilling (modules differ). LEDs: 5 mm holes.",
        "Servo caps: a 33 mm stack of plastic squares glued on each gripper servo, one screw up into this deck.",
    ]
    for i, t in enumerate(notes):
        label(ax, 10, 64 - i * 4.2, t, fs=6)
    pdf.savefig(fig)
    return fig


# ------------------------------------------------------------------ CAD sections (camera mast / tilt arm)
def xz_section(shape, y0):
    """Outline polylines of a solid cut by the plane y = y0, as (x, z) lists."""
    import cadquery as cq
    s = shape.rotate((0, 0, 0), (1, 0, 0), 90)            # (x, y, z) -> (x, -z, y)
    sec = cq.Workplane("XY").add(s.vals()).section(y0)
    out = []
    for w in sec.wires().vals():
        segs = []
        for e in w.Edges():
            n = 1 if e.geomType() == "LINE" else 24
            segs.append([(p.x, -p.y) for p in (e.positionAt(i / n) for i in range(n + 1))])
        pts = segs.pop(0)                                  # chain the edges end to end (their order / direction
        while segs:                                        # in the wire is not guaranteed)
            end = pts[-1]
            k = min(range(len(segs)), key=lambda j: min(math.dist(end, segs[j][0]), math.dist(end, segs[j][-1])))
            sg = segs.pop(k)
            if math.dist(end, sg[-1]) < math.dist(end, sg[0]):
                sg = sg[::-1]
            pts += sg[1:]
        out.append(pts)
    return out


def tilt_frame():
    px, pz = G.TILT_PIVOT[0] * MM - G.CAM_X * MM, G.TILT_PIVOT[1] * MM - G.TOP_Z1 * MM
    return (px, pz), G.CAM_Z * MM - G.TOP_Z1 * MM


def page_camera(pdf):
    import cadquery as cq
    import make_printed_parts as MP
    fig, ax = new_page("5  CAMERA MAST (SG90 tilt) + TILT ARM + CAMERA PLATE  - stiff plastic, 3 mm",
                       "Use PVC foam board / acrylic / polystyrene sheet here (NOT corrugated): the camera angle "
                       "must not sag.  Side view: robot forward = page RIGHT.")
    (px, pz), zl = tilt_frame()
    L, W, H = (v * MM for v in G.SG90_BODY)
    tab_len, tab_t, tab_z, pitch = (v * MM for v in G.SG90_TABS)
    y_tab = G.SG90_Y0 * MM + tab_z
    mast = prototype_mast(MP, px, y_tab, L, pz)
    pins = MP._stop_pins()
    # mast plate: section through the middle of the plate
    ox, oy = 95, 200                                        # page position of the lens-x / deck-surface point
    for pts in xz_section(mast, y_tab - 1.5):
        poly(ax, [(ox + x, oy + z) for x, z in pts])
    ax.plot([ox - 70, ox + 30], [oy, oy], color=MARK, lw=0.4, ls="--")
    label(ax, ox - 70, oy - 3.5, "top deck surface (plate stands on the deck)", fs=4.5, color=MARK)
    for cx, cz in pins:
        hole(ax, ox + cx, oy + cz, M3, label="stop pin", fs=4)
    z_top = pz + G.SG90_SHAFT_END * MM
    zc = z_top - L / 2
    for dz in (-pitch / 2, pitch / 2):
        hole(ax, ox + px, oy + zc + dz, 1.6, label="M2 tab", fs=4)
    hole(ax, ox + px, oy + pz, 0.8, color=MARK, label="tilt axis (servo shaft)", fs=4.5)
    label(ax, ox + px, oy + zc, "SG90\nwindow", fs=4.5, color=MARK, ha="center", va="center")
    ax.plot([ox, ox], [oy - 3, oy + 48], color=MARK, lw=0.3, ls=":")
    label(ax, ox + 1, oy + 49, "lens x", fs=4, color=MARK)
    xs = [p[0] for w in xz_section(mast, y_tab - 1.5) for p in w]
    zs = [p[1] for w in xz_section(mast, y_tab - 1.5) for p in w]
    dim(ax, ox + min(xs), oy + max(zs), ox + max(xs), oy + max(zs), "%.1f" % (max(xs) - min(xs)), off=4)
    dim(ax, ox + min(xs), oy, ox + min(xs), oy + max(zs), "%.1f" % max(zs), off=-4)
    label(ax, ox - 72, oy + 52, "MAST PLATE  x1", fs=7, weight="bold")
    # foot halves and rib halves (the plate is 3 mm thick and stands between them)
    fy = 140
    ft = foot_pieces(y_tab)
    for i, (w, hy, side) in enumerate(ft):
        x0 = 15 + i * 34
        rect(ax, x0, fy, 24, w)
        hole(ax, x0 + 13, fy + hy, M3)                     # foot hole 18 mm behind the lens x, foot from -31 to -7
        dim(ax, x0, fy, x0 + 24, fy, "24", off=-3)
        dim(ax, x0 + 24, fy, x0 + 24, fy + w, "%.1f" % w, off=-3)
        label(ax, x0, fy + w + 2, "FOOT %s x1" % side, fs=4.5, weight="bold")
        label(ax, x0, fy - 7, "bottom edge -> plate", fs=3.8, color=FOLD)
    rib_h = max(zs) - 4
    for i in range(2):
        x0 = 88 + i * 12
        rect(ax, x0, fy, 6.5, rib_h)
        label(ax, x0, fy - 4, "RIB x2" if i == 0 else "", fs=4.5, weight="bold")
    dim(ax, 100, fy, 106.5, fy, "6.5", off=-3)
    dim(ax, 106.5, fy, 106.5, fy + rib_h, "%.1f" % rib_h, off=-3)
    # tilt arm: section through the arm minus the camera plate
    br = MP.camera_tilt_bracket()
    bw, bh, bt = (v * MM for v in G.OV7670_BOARD)
    y_horn = G.SG90_Y0 * MM + G.SG90_BODY[2] * MM + 4.0 + 1.5
    plate = cam_plate_solid(cq, MP, bw, bh, zl)
    arm = br.cut(plate)
    ax0, ay0 = 160, 150
    wires = xz_section(arm, y_horn + 1.5)
    wires.sort(key=lambda w: -len(w))
    for pts in wires:
        poly(ax, [(ax0 + x - px, ay0 + z - pz) for x, z in pts])
    for pts in xz_section(plate, y_horn + 1.5):
        poly(ax, [(ax0 + x - px, ay0 + z - pz) for x, z in pts], color=FOLD, ls="--", lw=0.5)
    hole(ax, ax0, ay0, 6.4, label=None)
    for dx in (-7, 7):
        hole(ax, ax0 + dx, ay0, 1.8)
    label(ax, ax0 - 32, ay0 + 40, "TILT ARM  x1", fs=7, weight="bold")
    label(ax, ax0 - 32, ay0 + 36, "centre hole: horn boss; 2 small holes:", fs=4.5)
    label(ax, ax0 - 32, ay0 + 32.5, "horn screws 7 mm from the axis", fs=4.5)
    label(ax, ax0 - 32, ay0 - 24, "red dashed = edge of the camera plate:", fs=4.5, color=FOLD)
    label(ax, ax0 - 32, ay0 - 27.5, "glue the plate's BACK face along it", fs=4.5, color=FOLD)
    label(ax, ax0 - 32, ay0 - 31, "short tail = hits the stop pins", fs=4.5)
    # camera plate
    cw, ch = bw + 4, bh + 2
    c0x, c0y = 20, 82
    rect(ax, c0x, c0y, cw, ch)
    rect(ax, c0x + cw / 2 - 8, c0y + ch / 2 - 8, 16, 16)
    for dy in (-14, 14):
        for dz in (-14, 14):
            hole(ax, c0x + cw / 2 + dy, c0y + ch / 2 + dz, M2)
    dim(ax, c0x, c0y, c0x + cw, c0y, "%.0f" % cw, off=-3)
    dim(ax, c0x + cw, c0y, c0x + cw, c0y + ch, "%.0f" % ch, off=-3)
    label(ax, c0x, c0y + ch + 3, "CAMERA PLATE x1 (OV7670, 4 x M2, 28 mm)", fs=5, weight="bold")
    label(ax, c0x + cw - 3, c0y + ch / 2, "<- arm\n   side", fs=4, color=FOLD)
    notes = [
        "Assembly: SG90 through the window, its tabs screwed (2 x M2 self-tapper) to the +y face of the plate, shaft",
        "pointing +y (to the robot's left). Feet glued either side of the plate bottom; ribs glued behind the plate's rear",
        "edge on both sides; 2 x M3 through the feet into the top deck. Stop pins: M3 x 20 screws through the plate, head",
        "on the -y side, nut on the +y face, a 3.5 mm sleeve (heat-shrink) on each. Centre the servo BEFORE fitting the arm:",
        "power up with the BRAIN firmware (it holds the servo at TILT_DEG_MAZE = maze view), push the arm on the spline",
        "with the camera 29 deg down (camera plate face 61 deg from the deck - protractor) and the tail ~1 mm above the LOW",
        "pin, then fit the horn screw. The servo must not buzz against a pin in the maze view.",
    ]
    for i, t in enumerate(notes):
        label(ax, 10, 70 - i * 4.2, t, fs=6)
    pdf.savefig(fig)
    return fig


def prototype_mast(MP, px, y_tab, L, pz):
    """camera_mast() with 2.5 mm of plate put back at the front of the notch: in the v4.2 CAD the notch edge runs
    through the centre of the lower SG90 tab hole. The camera plate still clears it by 2.8 mm at -2 deg."""
    z_bot = pz + G.SG90_SHAFT_END * MM - L
    fill = MP.box(2.5, 3, z_bot - 0.3, at=(px + 1.25, y_tab - 1.5, 0))
    return MP.camera_mast().union(fill)


def foot_pieces(y_tab):
    """Two foot halves either side of the 3 mm plate (plate spans y_tab-3 .. y_tab); foot is y -18..18, holes at y +-10."""
    w_pos = 18.0 - y_tab                  # +y half: y_tab .. 18
    w_neg = 18.0 + (y_tab - 3.0)          # -y half: -18 .. y_tab - 3
    return [(w_pos, 10.0 - y_tab, "+y"), (w_neg, y_tab + 7.0, "-y")]   # hole distance from the plate edge


def cam_plate_solid(cq, MP, bw, bh, zl):
    plate = MP.box(3, bw + 4, bh + 2, at=(0, 0, -(bh + 2) / 2))
    return plate.translate((-1.5, 0, 0)).rotate((0, 0, 0), (0, 1, 0), math.degrees(G.CAM_PITCH)).translate((-8.5, 0, zl))


# ------------------------------------------------------------------ small brackets
BASE_TOP = G.BASE_Z1 * MM
TOP_BOT = G.TOP_Z0 * MM
TOF_W, TOF_H = 10.7, 25.0


def l_bracket(ax, x0, y0, foot_l, width, up_h, holes_from_front, sensor_from_top, title, qty, extra=None):
    """Flat pieces of an L-bracket: foot (width x foot_l) + upright (width x up_h) + gusset."""
    rect(ax, x0, y0, width, foot_l)
    for k in holes_from_front:
        hole(ax, x0 + width / 2, y0 + foot_l - k, M3)
    ax.plot([x0, x0 + width], [y0 + foot_l - 3, y0 + foot_l - 3], color=FOLD, lw=0.4, ls="--")
    dim(ax, x0, y0, x0 + width, y0, "%.1f" % width, off=-2.5, fs=4.5)
    dim(ax, x0, y0, x0, y0 + foot_l, "%.1f" % foot_l, off=2.5, fs=4.5)
    label(ax, x0, y0 - 6.5, "foot", fs=4.5)
    ux = x0 + width + 6
    rect(ax, ux, y0, width, up_h)
    if sensor_from_top is not None:
        zc = y0 + up_h - sensor_from_top
        ax.plot([ux - 1, ux + width + 1], [zc, zc], color=MARK, lw=0.4)
        label(ax, ux + width + 1.5, zc - 1, "sensor\ncentre", fs=3.8, color=MARK)
    dim(ax, ux, y0 + up_h, ux, y0, "%.1f" % up_h, off=2.5, fs=4.5)
    label(ax, ux, y0 - 6.5, "upright", fs=4.5)
    if extra:
        extra(ux, y0)
    label(ax, x0, y0 + max(foot_l, up_h) + 3, "%s  x%d" % (title, qty), fs=5.5, weight="bold")


def tof_post_page_items(ax):
    """ToF posts: the board's sensor face is 2.5 mm in front of the upright; foot holes 6.5 / 14 mm behind the face."""
    for i, (z, qty) in enumerate(((40, 4), (60, 3))):
        h = z - BASE_TOP + 6.0                      # upright top above the base top (as the printed post)
        up = h - 3.0                                # stands on the 3 mm foot
        x0, y0 = 12 + i * 52, 175
        # foot: front edge = upright front face (2.5 mm behind the sensor face), 17 mm long
        l_bracket(ax, x0, y0, 17.0, TOF_W + 4, up, (14.0 - 2.5,), 6.0, "ToF POST z%d" % z, qty)
        gx = x0 + 2 * (TOF_W + 4) + 12
        g = 0.45 * h
        poly(ax, [(gx, y0), (gx + 10, y0), (gx, y0 + g)])
        label(ax, gx, y0 - 6.5, "gusset", fs=4.5)
    label(ax, 12, 166, "Upright glued ON the foot's front edge (red line), gusset behind it. Board (GY-VL53L0XV2) glued on "
                       "the upright's front,", fs=5)
    label(ax, 12, 162, "chip centre on the blue line. Post = M3 screw + nut through the foot's REAR hole into the base "
                       "(front base hole unused).", fs=5)
    label(ax, 12, 158, "Check: chip centre 40 / 60 mm above the FLOOR (+-1), facing exactly along the arrow on p.2.",
          fs=5)


def back_hanger_items(ax):
    drop = TOP_BOT - G.TOF["tof_back"][2] * MM      # 15 mm: chip centre below the top-deck underside
    x0, y0 = 120, 175
    w, fl = TOF_W + 4, 15.0
    rect(ax, x0, y0, 18, fl)
    for k in (-6, 6):
        hole(ax, x0 + 9 + k, y0 + fl - 9.5, M3)
    ax.plot([x0, x0 + 18], [y0 + fl, y0 + fl], color=FOLD, lw=1.2)
    dim(ax, x0, y0, x0 + 18, y0, "18", off=-2.5, fs=4.5)
    dim(ax, x0, y0, x0, y0 + fl, "%.0f" % fl, off=2.5, fs=4.5)
    label(ax, x0, y0 - 6.5, "flange (red edge = plate)", fs=4.5)
    ux, up = x0 + 24, drop + 7.0
    rect(ax, ux, y0, w, up)
    ax.plot([ux, ux + w], [y0 + up, y0 + up], color=FOLD, lw=1.2)
    zc = y0 + up - drop
    ax.plot([ux - 1, ux + w + 1], [zc, zc], color=MARK, lw=0.4)
    label(ax, ux + w + 1.5, zc - 1, "sensor\ncentre", fs=3.8, color=MARK)
    dim(ax, ux, y0 + up, ux, y0, "%.0f" % up, off=2.5, fs=4.5)
    label(ax, ux, y0 - 6.5, "plate (red top flush)", fs=4.5)
    label(ax, x0, y0 + 30, "BACK ToF HANGER  x1", fs=5.5, weight="bold")
    label(ax, x0, y0 + 26.5, "under the top deck, plate butt-glued at the", fs=4.3)
    label(ax, x0, y0 + 23.5, "red edge; board on the plate's REAR face", fs=4.3)


def tcs_front_items(ax):
    zc = G.TCS_FRONT[2] * MM - BASE_TOP              # 12.5
    x0, y0 = 12, 105
    rect(ax, x0, y0, 40, 12)
    for s in (1, -1):
        hole(ax, x0 + 20 + s * 15, y0 + 6, M3)
    dim(ax, x0, y0, x0 + 40, y0, "40", off=-2.5, fs=4.5)
    dim(ax, x0, y0, x0, y0 + 12, "12", off=2.5, fs=4.5)
    label(ax, x0, y0 - 6.5, "foot (wall stands at its FRONT edge)", fs=4.5)
    wx, wh = x0 + 48, zc + 17
    rect(ax, wx, y0, 36, wh)
    hole(ax, wx + 18, y0 + zc, 12.0)
    for s in (1, -1):
        hole(ax, wx + 18 + s * 12, y0 + zc, M3)
    dim(ax, wx, y0, wx + 36, y0, "36", off=-2.5, fs=4.5)
    dim(ax, wx + 36, y0, wx + 36, y0 + wh, "%.1f" % wh, off=-2.5, fs=4.5)
    label(ax, wx, y0 + wh + 2, "wall: lens window 12 mm, lens 28 mm off FLOOR", fs=4.5)
    label(ax, x0, y0 + 36, "FRONT TCS3200 BRACKET  x1  (GY-31 faces forward, 2 x M3)", fs=5.5, weight="bold")


def caster_items(ax):
    x0, y0 = 150, 105
    rect(ax, x0, y0, 10, 30)
    for k in (-9.5, 9.5):
        rect(ax, x0 + 5 - M25 / 2, y0 + 15 + k - 3.5, M25, 7.0)
    label(ax, x0 - 2, y0 + 33, "CASTER SPACER x1-3", fs=5.5, weight="bold")
    label(ax, x0 + 13, y0 + 20, "stack until the\nrobot sits level", fs=4.5)


def page_small(pdf):
    fig, ax = new_page("6  ToF POSTS, BACK ToF HANGER, FRONT TCS BRACKET, CASTER SPACER",
                       "Any 3 mm plastic.  Cut, glue with super glue / plastic cement + hot glue fillet.  "
                       "Red dashed = where the other piece is glued.")
    tof_post_page_items(ax)
    back_hanger_items(ax)
    tcs_front_items(ax)
    caster_items(ax)
    notes = [
        "Floor TCS3200: no bracket - 2 x M3 through the base with nuts as spacers so the lens is 8 mm above the floor.",
        "N20 motors: no clamp - each motor on a 1 mm shim, 2 zip-ties through the clamp holes (p.2) + a hot-glue bead.",
        "The axle must be 21.5 mm above the floor and both axles in one line (lay a ruler across both shafts).",
    ]
    for i, t in enumerate(notes):
        label(ax, 10, 70 - i * 4.2, t, fs=6)
    pdf.savefig(fig)
    return fig


def hcsr04_items(ax):
    zc = TOP_BOT - G.US["us_front"][2] * MM          # 13: transducer centre below the top-deck underside
    x0, y0 = 12, 200
    rect(ax, x0, y0, 34, 13)
    for k in (-12, 12):
        hole(ax, x0 + 17 + k, y0 + 13 - 7, M3)
    ax.plot([x0, x0 + 34], [y0 + 13, y0 + 13], color=FOLD, lw=1.2)
    dim(ax, x0, y0 + 13, x0 + 34, y0 + 13, "34", off=3, fs=4.5)
    dim(ax, x0, y0, x0, y0 + 13, "13", off=2.5, fs=4.5)
    label(ax, x0, y0 - 6, "flange: red edge = plate glued here", fs=4.5)
    px, ph = x0 + 42, zc + 12
    rect(ax, px, y0, 47, ph)
    for k in (-13, 13):
        hole(ax, px + 23.5 + k, y0 + ph - zc, 16.6)
    ax.plot([px, px + 47], [y0 + ph, y0 + ph], color=FOLD, lw=1.2)
    dim(ax, px, y0, px + 47, y0, "47", off=-2.5, fs=4.5)
    dim(ax, px + 47, y0, px + 47, y0 + ph, "%.0f" % ph, off=-2.5, fs=4.5)
    label(ax, px, y0 + ph + 2, "plate: red top edge flush with the flange top (= under the deck)", fs=4.5)
    label(ax, x0, y0 + 36, "HC-SR04 HANGER  x2  (front + back; transducers 92 mm off floor, 26 mm apart)", fs=5.5,
          weight="bold")
    label(ax, x0, y0 + 32, "Plate butt-glued to the flange's red edge, outside it. Transducers poke out through the "
                           "holes, PCB behind the plate (hot glue).", fs=4.5)


def pocket_items(ax):
    t = G.POCKET_WALL_T * MM
    ihw, fx, mhw, px = G.POCKET_IN_HW * MM, G.POCKET_FLARE_X * MM, G.POCKET_MOUTH_HW * MM, G.POCKET_X * MM
    hx = G.HINGE_X * MM + 6.0
    z0, z1 = 6.0, BASE_TOP + 20.0
    h = z1 - z0
    x0, y0 = 12, 128
    bw = 2 * (ihw + t)
    rect(ax, x0, y0, bw, h)
    ax.plot([x0, x0 + bw], [y0 + BASE_TOP - z0, y0 + BASE_TOP - z0], color=MARK, lw=0.4, ls="--")
    dim(ax, x0, y0, x0 + bw, y0, "%.0f" % bw, off=-2.5, fs=4.5)
    dim(ax, x0, y0, x0, y0 + h, "%.1f" % h, off=2.5, fs=4.5)
    label(ax, x0, y0 + h + 2, "BACK WALL x1", fs=5.5, weight="bold")
    straight, flare = px - fx, math.hypot(fx - hx, mhw - ihw)
    sx = x0 + bw + 8
    rect(ax, sx, y0, straight + flare, h)
    ax.plot([sx + straight, sx + straight], [y0, y0 + h], color=FOLD, lw=0.4, ls="--")
    ax.plot([sx, sx + straight + flare], [y0 + BASE_TOP - z0, y0 + BASE_TOP - z0], color=MARK, lw=0.4, ls="--")
    tab0 = px - (-16.0)                                   # tab runs x -16 .. -52, the wall starts at the back wall
    rect(ax, sx + tab0, y0 + BASE_TOP - z0, 36, 3, color=MARK, lw=0.4, ls=":")
    label(ax, sx + tab0 + 1, y0 + BASE_TOP - z0 + 4, "tab here (outer face)", fs=4, color=MARK)
    dim(ax, sx, y0, sx + straight, y0, "%.0f" % straight, off=-2.5, fs=4.5)
    dim(ax, sx + straight, y0, sx + straight + flare, y0, "%.1f" % flare, off=-2.5, fs=4.5)
    label(ax, sx, y0 + h + 2, "SIDE WALL x2  (score + bend %.0f deg outward at the red line)"
          % math.degrees(math.atan2(mhw - ihw, fx - hx)), fs=5.5, weight="bold")
    tx = sx + straight + flare + 8
    tw = 40.0 + 6.0 - ihw - t
    rect(ax, tx, y0, 36, tw)
    for k in (4.0, 32.0):
        hole(ax, tx + k, y0 + tw - 6, M25)
    dim(ax, tx, y0, tx + 36, y0, "36", off=-2.5, fs=4.5)
    dim(ax, tx + 36, y0, tx + 36, y0 + tw, "%.1f" % tw, off=-2.5, fs=4.5)
    label(ax, tx, y0 + tw + 2, "TAB x2", fs=5.5, weight="bold")
    label(ax, x0, y0 - 7, "Walls go down through the base notch to 6 mm above the floor. Blue dashed = base top: the tabs "
                          "sit on the base and are", fs=4.6)
    label(ax, x0, y0 - 10.5, "glued to the side walls' outer faces (dotted box, 8 mm from the back-wall end; trim the tab's inner corner",
          fs=4.6)
    label(ax, x0, y0 - 14, "where the flare crosses it). Tab: its long edge nearer the holes is away from the wall; "
                           "2 x M2.5 each into the base. Smooth inside faces.", fs=4.6)


def gripper_items(ax):
    hub_h = G.MID_Z0 * MM - 8.0                       # 62
    al = G.ARM_L * MM
    x0, y0 = 20, 22
    for i in range(2):
        ox = x0 + i * 62
        pts = [(ox, y0), (ox + al + 6, y0), (ox + al + 6, y0 + hub_h), (ox + al - 6, y0 + hub_h), (ox + al - 6, y0 + 34),
               (ox, y0 + 34)]
        poly(ax, pts)
        dim(ax, ox, y0, ox + al + 6, y0, "%.0f" % (al + 6), off=-2.5, fs=4.5)
        dim(ax, ox + al + 6, y0, ox + al + 6, y0 + hub_h, "%.0f" % hub_h, off=-2.5, fs=4.5)
        dim(ax, ox, y0, ox, y0 + 34, "34", off=2.5, fs=4.5)
        ax.plot([ox + al, ox + al], [y0 + 34, y0 + hub_h], color=MARK, lw=0.3, ls=":")
        label(ax, ox, y0 + hub_h + 2, "GRIPPER ARM x2 (double layer)", fs=5, weight="bold")
    hx = x0 + 128
    rect(ax, hx, y0 + 40, 22, 12)
    hole(ax, hx + 5, y0 + 46, 5.5, color=MARK)           # shaft / horn screw clearance (= arm axis)
    for k in (12.0, 17.0):
        hole(ax, hx + k, y0 + 46, 1.6)                   # horn arm holes 7 / 12 mm from the axis (check your horn)
    label(ax, hx, y0 + 55, "HORN TAB x2", fs=5, weight="bold")
    label(ax, hx - 2, y0 + 14, "Tab glued square on top of\nthe arm's 12 mm upright, big\nhole over the blue dotted\naxis; "
                               "horn screwed to it\n(2 small holes). Trim the\nupright so the blade bottom\nis 8 mm off the floor.\n"
                               "Rubber strip on the inner\nface of the 32 x 34 blade.",
          fs=4.5)


def page_hanger_pocket(pdf):
    fig, ax = new_page("7  HC-SR04 HANGERS, REAR POCKET, GRIPPER ARMS",
                       "Gripper arms + pocket take knocks: use 2 layers of 3 mm (glued) or 5 mm PVC foam.  "
                       "Arm blade bottom 8 mm above the floor.")
    hcsr04_items(ax)
    pocket_items(ax)
    gripper_items(ax)
    pdf.savefig(fig)
    return fig


def page_cover(pdf):
    fig, ax = new_page("GuardianBot v4.2 - PROTOTYPE CUTTING TEMPLATES (plastic, no 3-D printer)",
                       "1:1 on A4. Print with 'Actual size' / 100 %. Measure the scale squares below BEFORE cutting.")
    scale_bar(ax, 20, 230, 100)
    label(ax, 20, 236, "SCALE CHECK: this bar must measure exactly 100 mm", fs=7, weight="bold")
    rect(ax, 140, 205, 50, 50)
    label(ax, 140, 258, "50 x 50 mm square", fs=6)
    lines = [
        ("Material", True),
        ("decks: 3 mm PVC foam board / acrylic / hard plastic sheet (or 2 layers of corrugated plastic, flutes crossed)", False),
        ("camera mast + tilt arm: stiff 3 mm sheet only (PVC foam, acrylic, polystyrene) - must not sag", False),
        ("brackets: any 3 mm plastic; pocket + gripper arms: 2 glued layers", False),
        ("M3 threaded rod 4 x 100 mm + nuts/washers (deck spacing), M3 x 6..20 screws, M2 / M2.5 self-tappers, zip ties", False),
        ("How to cut", True),
        ("1. Print, check the scale.  2. Glue stick on the back of the paper, press onto the plastic.", False),
        ("3. Centre-punch every hole cross with a pin; drill 1.5 mm pilot, then the final size (3.2 = M3, 2.7 = M2.5).", False),
        ("4. Score along the black lines with a sharp knife + steel ruler, 3-4 passes, snap or keep cutting.", False),
        ("5. Blue marks show where parts go - transfer them with a marker before you peel the paper off.", False),
        ("6. Sand edges. Dry-fit everything before gluing. Measure sensor heights from the FLOOR, not from the deck.", False),
        ("Pages", True),
        ("2 base deck   3 mid deck (perfboard)   4 top deck   5 camera mast + tilt arm   6 ToF posts / TCS bracket", False),
        ("7 HC-SR04 hangers / pocket / gripper arms   8 old vero-board mid deck.  Perfboard: perf_layout.pdf", False),
        ("After building, measure every sensor position and update config.h - see docs/GuardianBot_v4.2_prototype_guide.md", False),
    ]
    y = 185
    for t, head in lines:
        label(ax, 15 if head else 18, y, t, fs=7.5 if head else 6.2, weight="bold" if head else "normal")
        y -= 6.5 if head else 5.2
    parts = [
        ("deck_base / mid / top", 1, "p.2-4"), ("camera mast plate + 2 feet + 2 ribs", 1, "p.5"),
        ("tilt arm + camera plate", 1, "p.5"), ("ToF post z40 (foot, upright, gusset)", 4, "p.6"),
        ("ToF post z60", 3, "p.6"), ("back ToF hanger", 1, "p.6"), ("front TCS bracket", 1, "p.6"),
        ("caster spacer", "1-3", "p.6"), ("HC-SR04 hanger", 2, "p.7"), ("pocket (wall, 2 sides, 2 tabs)", 1, "p.7"),
        ("gripper arm (2 layers) + horn tab", 2, "p.7"),
    ]
    label(ax, 15, y - 2, "Parts", fs=7.5, weight="bold")
    y -= 8
    for nm, q, pg in parts:
        label(ax, 18, y, "%-42s x%-4s %s" % (nm, q, pg), fs=6, family="monospace")
        y -= 4.6
    pdf.savefig(fig)
    return fig


def main():
    out = os.path.join(HERE, "cutting_templates.pdf")
    pages = [page_cover, page_base, page_mid_perf, page_top, page_camera, page_small, page_hanger_pocket, page_mid]
    with PdfPages(out) as pdf:
        for i, fn in enumerate(pages, 1):
            fig = fn(pdf)
            fig.savefig(os.path.join(HERE, "templates_p%d.png" % i), dpi=110)
            plt.close(fig)
            print("page", i, fn.__name__)
    print("written", out)


if __name__ == "__main__":
    main()
