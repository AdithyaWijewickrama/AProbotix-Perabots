"""
make_full_acrylic.py - GuardianBot v4.5: EVERY made part of the robot in 3 mm acrylic, on one 600 x 400 mm sheet.

v4.4 = v4.3 (claw) with no 3-D printing at all, Pololu-style N20 brackets (18 mm hole pitch), the perfboard mid deck,
and the 3S 110 x 35 x 25 mm LiPo on a raised tray on the top deck.
v4.5 = v4.4 with two Pololu VNH5019 carriers (one per 12 V N20, VIN straight from the 3S) instead of the DRV8833 and
the 7.4 V motor buck, and without the back HC-SR04 and the front TCS3200:
  - top deck: the two VNH5019s lie flat on foam tape (outlines engraved, wire slot beside each): LEFT one under the
    battery tray (+y), RIGHT one on the -y side behind the S3 carrier. The back sonar hanger slots are gone.
  - back ToF moved to the back centre (y 0): BTH slots in the top deck and the mid-deck notch moved with it.
  - base: the front TCS wall / gusset tabs are gone.  Parts TCSW / TCSG removed; USH qty 1 + 1 spare.

Outputs (folder of this script):
  GuardianBot_v4.5_acrylic_600x400.dxf   the cut file. Layers: CUT (red, cut through), ENGRAVE (blue, score only),
                                         NOTES (green, part IDs + sheet frame, DO NOT CUT)
  parts/<ID>.dxf                         every part on its own (CUT + ENGRAVE), for re-cutting one part
  sheet_preview.png                      what the sheet looks like (not to scale)
  checks.txt                             the automatic checks (overlaps, thin webs, sheet fit)

Units mm. Deck frame (top view): origin = robot centre on the wheel axle, +x = robot FORWARD, +y = robot LEFT.
Heights z are from the FLOOR. With the motor lying in a Pololu bracket its shaft is 5.0 mm above the base top
(the repo design had 6.0 with a 1 mm shim), so the base top is at 16.5 mm (43 mm wheels). Parts standing on the
base are sized for that, so the sensors keep the heights of guardianbot_geometry.py. Everything carried by the top
deck is 1 mm higher than in the repo (inside the +-2 mm sensor tolerance).

Run:  python make_full_acrylic.py          (pip install ezdxf shapely matplotlib numpy)
Needs claw_geometry.py (repo hardware/cad) and the repo DXFs claw_parts_3mm.dxf and deck_mid_perf.dxf.
"""
import math
import os
import sys

import ezdxf
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_HW = os.environ.get("REPO_HW", os.path.join(HERE, ".."))          # .../Phase 02 - Final Round/hardware
sys.path.insert(0, os.path.join(REPO_HW, "cad"))
import claw_geometry as CLAW  # noqa: E402

# ------------------------------------------------------------------ material + fits
T = 3.0                 # acrylic thickness
SLOT = 3.2              # v4.5b: slot width for a 3 mm tab (sheets run 2.8-3.2 mm; glue fills the rest)
TABCL = 0.05            # extra slot length each end
M2, M25, M3 = 2.2, 2.7, 3.3      # v4.5b: M3 clearance 3.3
MIN_WEB = 3.0           # v4.5b: no strip of acrylic narrower than 3 mm (see thin_spots)
RES = 48                # segments per circle in polygons (circles that are plain holes are written as CIRCLE)

# ------------------------------------------------------------------ robot heights (floor = 0)
WHEEL_R = 21.5
SHAFT_ABOVE_BASE = 5.0                    # N20 in its bracket, lying on the 12 mm face
BASE_TOP = WHEEL_R - SHAFT_ABOVE_BASE + T - T + 0.0   # = 16.5
BASE_TOP = WHEEL_R - SHAFT_ABOVE_BASE     # 16.5 (base 13.5 .. 16.5)
MID_UNDER = BASE_TOP + 54.5               # rods: mid-deck underside 54.5 above the base top (prototype guide)
TOP_UNDER = BASE_TOP + 89.5               # rods: top-deck underside 89.5 above the base top
TOP_TOP = TOP_UNDER + T

R_BODY = 75.0


# ------------------------------------------------------------------ geometry helpers
def circ(x, y, d):
    return Point(x, y).buffer(d / 2, RES // 4)


def slot2d(x, y, length, width, ang_deg=0.0):
    """Rounded slot, overall length `length` (like cadquery slot2D), centred at (x, y)."""
    a = math.radians(ang_deg)
    h = (length - width) / 2
    ls = LineString([(x - h * math.cos(a), y - h * math.sin(a)), (x + h * math.cos(a), y + h * math.sin(a))])
    return ls.buffer(width / 2, RES // 4)


def rect(x0, y0, x1, y1):
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def rbox(cx, cy, w, h):
    return box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def local_rect(px, py, head, u0, u1, l0, l1):
    """Rectangle in a sensor frame: u = distance BEHIND the point along -heading, l = lateral (to the left of heading)."""
    c, s = math.cos(head), math.sin(head)
    pts = []
    for u, l in ((u0, l0), (u1, l0), (u1, l1), (u0, l1)):
        pts.append((px - u * c - l * s, py - u * s + l * c))
    return Polygon(pts)


class Part:
    """A flat part: `body` polygon (outline minus non-circular cut-outs), `holes` = list of (x, y, d) round holes
    (written as true circles), `engrave` = list of LineStrings. `pid` = label, `qty` = copies on the sheet."""

    def __init__(self, pid, body, qty=1, note=""):
        self.pid, self.body, self.qty, self.note = pid, body, qty, note
        self.holes, self.engrave = [], []

    def cut(self, shape):
        self.body = self.body.difference(shape)

    def hole(self, x, y, d):
        self.holes.append((x, y, d))

    def solid(self):
        g = self.body
        for x, y, d in self.holes:
            g = g.difference(circ(x, y, d))
        return g

    def transformed(self, dx, dy, rot):
        p = Part(self.pid, affinity.translate(affinity.rotate(self.body, rot, origin=(0, 0)), dx, dy), self.qty, self.note)
        for x, y, d in self.holes:
            q = affinity.translate(affinity.rotate(Point(x, y), rot, origin=(0, 0)), dx, dy)
            p.holes.append((q.x, q.y, d))
        p.engrave = [affinity.translate(affinity.rotate(e, rot, origin=(0, 0)), dx, dy) for e in self.engrave]
        return p


def tie(p, x, y, ang_deg):
    """v4.5b: cable-tie point = two 4 x 2 mm slots 4 mm apart (web 4 mm), for 2.5 mm ties, across direction ang."""
    a = math.radians(ang_deg)
    for k in (-3.0, 3.0):
        p.cut(slot2d(x - k * math.sin(a), y + k * math.cos(a), 4.0, 2.0, ang_deg))
    TIES.append((p.pid, x, y))


TIES = []
CHECK = []


def check(ok, msg):
    CHECK.append(("OK  " if ok else "FAIL") + "  " + msg)
    return ok


def min_web(part, name=""):
    """Smallest solid width around every hole / cut-out: erode the solid by w/2 and see if it stays one piece."""
    s = part.solid()
    for w in (1.5, 1.2):
        er = s.buffer(-w / 2, RES // 4)
        n = len(er.geoms) if isinstance(er, MultiPolygon) else 1
        if n == 1:
            return w
    return 0.0


# =================================================================== BASE DECK
TOF_W, TOF_H = 10.0, 25.0                 # VL53L0/1XV2 (user-measured 25 x 10): sensor at the board centre, 6 header pins
                                           # along one 25 mm edge, 2 x M3 holes at the short ends (not used: glued)
PIN_ROW = 2.55                             # header strip: 2.5 mm plastic along the pin edge (pins 1.27 in from it)
PIN_S = {"tof_lf": 1, "tof_lr": -1, "tof_rf": 1, "tof_rr": 1}   # rear pair: plugs point away from the (-30, +-55) rods   # standing (side) boards only
LAND = ("tof_front", "tof_fl", "tof_fr")   # v4.5c: these 3 boards lie SIDEWAYS (25 wide x 10 tall), pins at the bottom
LAND_W = TOF_H + 2.0                       #        through a window in a 27 mm upright
LAND_WIN = (8.0, 0.25, 0.55)               #        window half-length, clearance below / above the 2.55 mm strip
#   v4.5c: pin edge of each standing board at lateral l = -5 * s; the pins point into the robot beside the upright
UP_SPAN = (-2.0, 6.0)                     # v4.5c: upright lateral span for s = +1 (mirror for -1): covers the board except
                                           #        its header strip (l -5 .. -2.45), 1 mm past the other edge
UP_W = UP_SPAN[1] - UP_SPAN[0]
UP_TAB = (-2.0, 2.8)                       # one 5 mm tab (for s = +1), at the inner edge: 3 mm webs to the caster slot and wheel notch
TOF = {  # name: (x, y, z, heading)  -- guardianbot_geometry.TOF in mm
    "tof_front": (68.0, 0.0, 58.0, 0.0),           # v4.5c: 58 (was 60): sideways board, plugs under the bucks
    "tof_fl": (50.0, 46.0, 58.0, math.pi / 4),
    "tof_fr": (50.0, -46.0, 58.0, -math.pi / 4),
    "tof_lf": (30.0, 64.0, 40.0, math.pi / 2),
    "tof_lr": (-36.0, 64.0, 40.0, math.pi / 2),
    "tof_rf": (30.0, -64.0, 40.0, -math.pi / 2),
    "tof_rr": (-36.0, -64.0, 40.0, -math.pi / 2),
}
TOF_BACK = (-66.0, 0.0, 81.0, math.pi)          # v4.5c: back centre, sensor z 81 (board sideways; was z 90, y 30)
UP_U = (2.5, 5.5)                          # upright between 2.5 and 5.5 mm behind the sensor face (board on its front)
UP_TABS = [UP_TAB]                        # (kept for older references; per-post spans come from up_span / up_tab)
GUS_L = 12.0                               # gusset length behind the upright
GUS_TAB = (9.0, 14.0)                      # gusset tab, u span (v4.5b: 3.4 mm web behind the upright slot)
TCS_X0 = 69.0                              # front TCS3200 wall: x 69..72 (board on the front face), lens z 28
TCS_LENS_Z = 34.0                          # v4.4b: was 28 - a 33.5 mm GY-31 board centred at 28 reached below the base top
TCS_BOARD = 33.5
TCS_HALF_W = 18.0
TCS_TABS = [(-15.0, -9.0), (9.0, 15.0)]
TCS_GUS_Y = (15.0, 18.0)
TCS_GUS_X = (63.0, 69.0)

# v4.5: Pololu VNH5019 carrier #1451: 38.1 x 27.9 mm (1.5 x 1.1 in), 7.6 mm tall (Pololu drawing 0J1076);
# long side along x, flat on the top deck on foam tape
VNH_L, VNH_W, VNH_H = 38.1, 27.9, 7.6
VNH = {"L": (-12.0, 37.5), "R": (-19.0, -37.5 - 27.9)}        # (x0, y0) of each outline, x0..x0+38.1, y0..y0+27.9
VNH_SLOTS = {"L": (-19.0, 56.0), "R": (-23.0, -47.0)}   # v4.5b: both at the rear, near the mid-deck bundle slots           # wire slots (along y) beside each carrier
VNH_SLOT = (14.0, 6.0)
TILT_SLOT = (27.6, 9.5)                   # v4.5b: tilt-servo cable, +y side of the mast plate, between rib and foot
BAT_SLOT = (-30.0, 42.0, 18.0, 9.0)        # v4.5b: 18 x 9 so the XT60 plug (15.8 x 8.1) passes                     # v4.5b: 14 x 6 mm: motor pair + 2 x 22 AWG + 6 Dupont leads, one plug at a time

BRACKET_PITCH = 18.0                       # N20 bracket screw pitch (user-measured)
BRACKET_SLOT_W = 2.4                       # #2-56 / M2
BRACKET_SLOT_Y0 = 37.0                     # slot runs from |y| 37 out into the wheel notch (open slot)
WHEEL_W, TRACK_HALF = 18.0, 62.0
NOTCH_Y0 = TRACK_HALF - WHEEL_W / 2 - 2.0  # 51
NOTCH_X = WHEEL_R + 2.0                    # 23.5
GEARBOX_FACE_Y = 51.5                      # gearbox face (shaft side) of the N20


GUS_OFF = {"tof_fl": 4.5, "tof_fr": -4.5, "tof_lr": 0.5, "tof_rr": -0.5}   # v4.5c: rear pair 0.5 (clear of the pin strip)     # v4.5b: these gussets sit 4.5 mm to the side, clear of the QTR slot
OPEN_POSTS = ("tof_lf", "tof_lr", "tof_rf", "tof_rr")   # their slot ran 1.6 mm from the rim


def tof_post_slots(name):
    x, y, z, a = TOF[name]
    out = []
    u_out = -20.0 if name in OPEN_POSTS else UP_U[0] - TABCL      # v4.5b: side posts: slot open to the rim
    l0, l1 = up_tab(name)
    out.append(local_rect(x, y, a, u_out, UP_U[1] + TABCL, l0 - TABCL, l1 + TABCL))
    g = GUS_OFF.get(name, 0.0)
    out.append(local_rect(x, y, a, GUS_TAB[0] - TABCL, GUS_TAB[1] + TABCL, g - SLOT / 2, g + SLOT / 2))
    return out


def up_span(name):
    if name in LAND:
        return (-LAND_W / 2, LAND_W / 2)
    s = PIN_S.get(name, 1)
    return (UP_SPAN[0], UP_SPAN[1]) if s > 0 else (-UP_SPAN[1], -UP_SPAN[0])


def up_tab(name):
    if name in LAND:
        return (-2.5, 2.5)
    s = PIN_S.get(name, 1)
    return UP_TAB if s > 0 else (-UP_TAB[1], -UP_TAB[0])


def plug_zone(name):
    """Header strip + Dupont housings behind the board's pin edge (u 2.5 .. 19.5), for the overlap checks."""
    x, y, z, a = TOF[name]
    if name in LAND:                                              # through the window, 14 mm housings behind it
        return local_rect(x, y, a, UP_U[0], UP_U[0] + 2.5 + 14.0, -7.75, 7.75)
    s = PIN_S.get(name, 1)
    l0, l1 = sorted((-5.0 * s, -5.0 * s + s * 2.6))
    return local_rect(x, y, a, UP_U[0], UP_U[0] + 2.5 + 14.5, l0, l1)


def tof_post_footprint(name):
    x, y, z, a = TOF[name]
    span = (-6.5, 6.5) if name in LAND else up_span(name)        # v4.5c: LAND uprights are relieved over the nuts
    if name in LAND:                                              # sideways board is 53 mm up: not on the base
        return unary_union([local_rect(x, y, a, UP_U[0], UP_U[1], *span),
                            local_rect(x, y, a, UP_U[1], UP_U[1] + GUS_L, GUS_OFF.get(name, 0) - 1.5, GUS_OFF.get(name, 0) + 1.5)])
    return unary_union([local_rect(x, y, a, UP_U[0], UP_U[1], *span),
                        local_rect(x, y, a, UP_U[1], UP_U[1] + GUS_L, GUS_OFF.get(name, 0) - 1.5, GUS_OFF.get(name, 0) + 1.5),
                        local_rect(x, y, a, 0.0, UP_U[0], *((-TOF_H / 2, TOF_H / 2) if name in LAND else (-TOF_W / 2, TOF_W / 2)))])


def base_deck():
    p = Part("BASE", Point(0, 0).buffer(R_BODY, 256), 1, "base deck, top side up (engraving on top)")
    p.cut(rect(-80.0, -31.0, -8.0, 31.0))                                   # rear pocket notch (POCKET_X -8, HW 31)
    for s in (1, -1):
        p.cut(rect(-NOTCH_X, s * NOTCH_Y0, NOTCH_X, s * 81.0))             # wheel notches
    p.body = p.body.buffer(-2.0, 64).buffer(2.0, 64)                       # v4.5b: 2 mm round on the outline corners
    for x, y in ((60, 30), (60, -30), (-30, 55), (-30, -55)):
        p.hole(x, y, M3)                                                    # M3 threaded rods to the mid deck
    # N20 brackets: open U-slots at x = +-9 from |y| 37 into the wheel notch (any hole-to-face distance 0.5 .. 14.5)
    for s in (1, -1):
        for x in (-BRACKET_PITCH / 2, BRACKET_PITCH / 2):
            p.cut(unary_union([circ(x, s * BRACKET_SLOT_Y0, BRACKET_SLOT_W),
                               rect(x - BRACKET_SLOT_W / 2, s * BRACKET_SLOT_Y0, x + BRACKET_SLOT_W / 2, s * (NOTCH_Y0 + 1))]))
        p.cut(slot2d(0, s * 26.0, 8.0, 4.0))                                # encoder cable
    for s in (1, -1):
        p.cut(slot2d(60.0, s * 9.5, 7.0, M25, 90))                          # ball caster (14-24 mm hole spacing)
        p.cut(slot2d(45.0, s * 34.9, 4.0, 2.4, 90))                         # QTR-8RC end holes (Pololu: 2.75 in apart)
    # v4.5c: QTR-8RC straight 11-pin header (on the board's rear long edge, x 39.9) - the 11 Dupont plugs come up
    #        through this slot (replaces the old 14 x 5 cable slot)
    p.cut(rect(QTR_ROW_X - QTR_SLOT[1] / 2, -QTR_SLOT[0] / 2, QTR_ROW_X + QTR_SLOT[1] / 2, QTR_SLOT[0] / 2))
    th, tw, ts = tcs_cuts()
    for x, y in th:
        p.hole(x, y, M3)                                                    # floor TCS3200 (under the base)
    p.cut(tw)                                                               # lens window (v4.5b: 5 tall, 3 mm web)
    # v4.5c: floor TCS3200 = 2 rows of 4 pins on 2 opposite edges, pins up: their Dupont plugs come up through these slots
    for sl in ts:
        p.cut(sl)
    for name in TOF:
        for s_ in tof_post_slots(name):
            p.cut(s_)                                                       # 7 ToF posts (tabs, glued)
    for x, y in CLAW.RODS:
        p.hole(x, y, CLAW.ROD_D)                                            # claw guide rods (glued, flush underneath)
    hy0, hy1 = CLAW.HOLDER_Y
    hx0, hx1 = CLAW.HOLDER_TABS_X[0][0], CLAW.HOLDER_TABS_X[-1][1]
    p.cut(rect(hx0 - 0.1, hy0 - 0.1, hx1 + 0.1, hy1 + 0.1))               # lift-servo holder: both tabs in ONE slot (v4.5b)
    for s in (1, -1):
        p.cut(slot2d(-46.0, s * 45.0, 10.0, 6.0))                           # cables up to the mid deck
        tie(p, -46.0, s * 34.0, 0)                                          # v4.5b: tie point for that bundle
    # engraving: motor centre line, gearbox outline, wheel line, FRONT arrow
    for s in (1, -1):
        p.engrave.append(LineString([(0, s * 20.0), (0, s * 36.0)]))
        p.engrave.append(LineString([(-6, s * GEARBOX_FACE_Y), (-6, s * 27.0), (6, s * 27.0), (6, s * GEARBOX_FACE_Y)]))
    p.engrave.append(LineString([(-30, 0), (-12, 0)]))
    p.engrave.append(LineString([(-17, 3), (-12, 0), (-17, -3)]))
    return p


# =================================================================== TOP DECK
US = {"us_front": (75.0, 0.0, 0.0)}           # v4.5: back sonar removed
US_PLATE_U = (4.0, 7.0)                    # hanger plate 4..7 mm inside the rim (front face 71 from the centre)
US_TABS = [(-11.0, -7.0), (-3.0, 3.0), (7.0, 11.0)]   # v4.5b: outer tabs 3 mm in (they were 1 mm from the rim)
US_DROP = 13.0                             # transducer centres 13 mm under the top deck (92 / 93 mm above the floor)
US_HOLE = 17.0                             # 16 mm cans, centres 26 mm apart (hole fits 25..27 mm)
US_PITCH = 26.0
BT_X = (-63.5, -60.5)                      # back ToF hanger plate (board on its -x face, sensor face x -66)
BT_W = TOF_H + 4.0                           # v4.5c: 29 wide: the 25 mm sideways board + 2 mm each side
BT_TABS = [(-4.0, 4.0)]                   # v4.5b: one tab (two left a 1.2 mm web)
BT_BOARD_TOP = TOP_UNDER - (TOF_BACK[2] + TOF_W / 2)   # v4.5c: 20 mm from the top-deck underside to the board top
BT_HGT = TOP_UNDER - (TOF_BACK[2] - TOF_W / 2 + PIN_ROW + 0.3)   # v4.5c: hanger to 0.3 above the pin strip
BT_EXTRA = 3.0                             # v4.5b: hanger 3 mm longer than the board (3 mm web under the M2/M3 slot); board top 9 mm under the deck -> sensor z 91
S3C = (-5.5, 32.5)                         # v4.5b: ESP32-S3 5 x 7 cm carrier holes (-5.5, +-32.5): 11 mm further
S3C_BOX = (-30.5, 19.5, -35.0, 35.0)       #       back, so it clears the camera mast (deck x >= 19.7)
OLED = (43.0, -28.0)                       # v4.5b: OLED centre, moved to the front right (the carrier now covers the old spot)
OLED_BOX = (24.0, 62.0, -34.0, -22.0)
TRAY_X = (-52.0, 72.0)                     # battery tray (on 4 M3 columns, 24 mm above the top deck)
TRAY_Y = (21.0, 69.0)                      # inner edge stepped to y 24.5 where the camera plate passes (x > 38)
BAT = (110.0, 35.0, 25.0)
BAT_X0 = -45.0                             # battery x -45 .. 65, y 28.5 .. 63.5 (v4.5b: 2 mm out, room for the straps)
BAT_Y0 = 28.5
TRAY_LIFT = 24.0
FS_TABS = [(-42.0, -27.0), (40.0, 55.0)]     # outer side fence tabs (the straps pass at x -5 and +25)
STRAP_X = (-8.0, 20.0)                     # v4.5b: clear of the tray step
TRAY_COLS = [(-40.0, 50.0), (40.0, 50.0), (-40.0, 30.0), (38.0, 30.0)]   # (-+40, 50) = the deck rods, continued up


def us_plate_slots():
    out = []
    for name, (x, y, a) in US.items():
        for l0, l1 in US_TABS:
            out.append(local_rect(x, y, a, US_PLATE_U[0] - TABCL, US_PLATE_U[1] + TABCL, l0 - TABCL, l1 + TABCL))
    return out


def top_deck():
    p = Part("TOP", Point(0, 0).buffer(R_BODY, 256), 1, "top deck, top side up")
    for x, y in ((40, 50), (40, -50), (-40, 50), (-40, -50)):
        p.hole(x, y, M3)                                                    # M3 rods (the two +y ones carry the tray)
    for s in (1, -1):
        p.hole(44.0, s * 10.0, M3)                                          # camera mast foot (2 x M3, as v4.1/4.2)
        p.hole(S3C[0], s * S3C[1], M3)                                      # ESP32-S3 carrier (v4.5b: 11 mm back)
        p.hole(-30.0, s * 58.0, 5.1)                                        # clan LEDs
    # v4.5b: the v4.2 spare holes (old printed hangers, servo cradle) are gone
    ox, oy = OLED
    for dx in (-17.0, 17.0):
        for dy in (-4.0, 4.0):
            p.hole(ox + dx, oy + dy, M2)                                    # OLED M2 corner holes (v4.5b: front right)
    p.cut(slot2d(OLED_BOX[0] - 6.0, oy, 10.0, 4.0, 90))                    # OLED cable, at its pin end
    p.cut(slot2d(-50.0 + 12.0, -22.0, 10.0, 3.0, 90))                      # keypad ribbon
    p.cut(slot2d(-14.0, 0.0, 16.0, 6.0, 90))                               # v4.5b: S3 carrier wires (link, 5 V, servo) down,
                                                                            #       straight under the carrier
    p.cut(slot2d(TILT_SLOT[0], TILT_SLOT[1], 10.0, 4.0, 90))                                # v4.5b: tilt-servo + camera-side wires (between the
                                                                            #       rib and the foot; was under the foot)
    for k, (x0, y0) in VNH.items():
        p.engrave.append(rect(x0, y0, x0 + VNH_L, y0 + VNH_W).exterior)    # v4.5: VNH5019 outlines (foam tape)
        p.cut(slot2d(VNH_SLOTS[k][0], VNH_SLOTS[k][1], VNH_SLOT[0], VNH_SLOT[1], 90))   # its wires down (v4.5b: 14 x 6)
    for s_ in us_plate_slots():
        p.cut(s_)                                                           # sonar hanger tabs
    bx, by, bz, ba = TOF_BACK
    for l0, l1 in BT_TABS:
        p.cut(rect(BT_X[0] - (SLOT - T) / 2 - TABCL, by + l0 - TABCL, BT_X[1] + (SLOT - T) / 2 + TABCL, by + l1 + TABCL))
    for x, y in TRAY_COLS[2:]:
        p.hole(x, y, M3)                                                    # 2 new battery-tray columns
    p.cut(slot2d(*BAT_SLOT))                     # battery lead (XT60 + balance) down (v4.5b: 8 mm back)
    p.engrave.append(rect(*[S3C_BOX[i] for i in (0, 2, 1, 3)]).exterior)   # v4.5b: carrier outline
    p.engrave.append(rect(OLED_BOX[0], OLED_BOX[2], OLED_BOX[1], OLED_BOX[3]).exterior)
    p.engrave.append(LineString([(-70, -50), (-52, -50)]))
    p.engrave.append(LineString([(-57, -47), (-52, -50), (-57, -53)]))     # FRONT arrow (v4.5b: moved off the OLED)
    return p


# =================================================================== MID DECK (perfboard version, from the repo)
def mid_deck():
    d = ezdxf.readfile(os.path.join(REPO_HW, "prototype", "deck_mid_perf.dxf"))
    body = None
    holes, cuts = [], []
    for e in d.modelspace():
        if e.dxftype() == "CIRCLE":
            c, r = e.dxf.center, e.dxf.radius
            if r > 50:
                body = Point(c.x, c.y).buffer(r, 256)
            else:
                holes.append((c.x, c.y, 2 * r))
        elif e.dxftype() == "LWPOLYLINE":
            cuts.append(Polygon([(q[0], q[1]) for q in e.get_points()]))
    p = Part("MID", body, 1, "mid deck under the 9 x 15 cm perfboard (repo deck_mid_perf.dxf + back-centre ToF notch)")
    for c in cuts:
        p.cut(c)
    for h in holes:
        p.hole(h[0], h[1], M3 if abs(h[2] - 3.2) < 0.05 else h[2])     # v4.5b: M3 clearance 3.3
    p.holes = [h for h in p.holes if not (abs(h[0] + 60.0) < 0.1 and abs(abs(h[1]) - 34.5) < 0.1)]   # old v4.2 hub holes (both)
    for s in (1, -1):
        p.cut(slot2d(-52.0, s * 36.0, 14.0, 6.0, 90))      # v4.5b: motor + encoder + side-ToF bundle, outside the perfboard
        tie(p, -52.0, s * 24.0, 90)
    p.cut(rect(-80.0, -10.0, -57.5, 10.0))      # v4.5 notch at the back centre (joins the repo cable slot x -62..-54)
    return p


# =================================================================== SMALL PARTS (drawn flat: x = width, y = height)
def tof_upright_land(z, pid, qty):
    """v4.5c: upright for a SIDEWAYS board (front three): 27 wide, board top flush with the upright top, the header
    strip at the board bottom passes through a 16 x 3.35 window, Dupont plugs behind. Bottom corners relieved for the
    caster nuts / rod nuts on the base."""
    h = z - BASE_TOP + TOF_W / 2
    body = rect(-LAND_W / 2, 0, LAND_W / 2, h).union(rect(-2.5, -T, 2.5, 0))
    for sgn in (1, -1):
        body = body.difference(rect(sgn * 6.5 if sgn > 0 else -LAND_W / 2 - 1, -1.0, LAND_W / 2 + 1 if sgn > 0 else -6.5, 5.0))
    p = Part(pid, body, qty, "ToF upright (board SIDEWAYS), sensor centre %.0f mm above the floor; board glued on the front face" % z)
    wl, cb, ca = LAND_WIN
    yb = h - TOF_W                                                  # board bottom
    p.cut(rect(-wl, yb - cb, wl, yb + PIN_ROW + ca))               # header strip window (pins point into the robot)
    zs = h - TOF_W / 2
    p.engrave.append(LineString([(-LAND_W / 2, zs), (-LAND_W / 2 + 2.5, zs)]))
    p.engrave.append(LineString([(LAND_W / 2 - 2.5, zs), (LAND_W / 2, zs)]))
    for xx in (-TOF_H / 2, TOF_H / 2):                               # board end marks
        p.engrave.append(LineString([(xx, h - 2.0), (xx, h)]))
    return p, h


def tof_upright(z, pid, qty):
    h = z - BASE_TOP + TOF_H / 2              # v4.5c: board top flush with the upright top, sensor at the board centre
    body = rect(UP_SPAN[0], 0, UP_SPAN[1], h)                                  # drawn for s = +1; flip it for s = -1
    body = body.union(rect(UP_TAB[0], -T, UP_TAB[1], 0))                        # tab into the base
    p = Part(pid, body, qty, "ToF upright, sensor centre %.0f mm above the floor; board on the front face" % z)
    # v4.5c: no hole - the board is glued on (epoxy / hot glue / VHB), its pin strip passes beside the upright edge
    p.engrave.append(LineString([(UP_SPAN[0], h - TOF_H / 2), (UP_SPAN[0] + 2.5, h - TOF_H / 2)]))   # sensor-centre tick
    p.engrave.append(LineString([(UP_SPAN[1] - 2.5, h - TOF_H / 2), (UP_SPAN[1], h - TOF_H / 2)]))
    return p, h


def tof_gusset(h, pid, qty):
    g = 0.45 * h
    body = Polygon([(0, 0), (GUS_L, 0), (GUS_L, 3.0), (3.0, g), (0, g)])       # v4.5b: tips cut off flat (3 mm)
    body = body.union(rect(GUS_TAB[0] - UP_U[1], -T, GUS_TAB[1] - UP_U[1], 0))   # tab into the base
    return Part(pid, body, qty, "ToF gusset (vertical edge glued to the upright's back)")


def tcs_wall():
    zc = TCS_LENS_Z - BASE_TOP                # 11.5 above the base top
    h = zc + 17.0
    body = rect(-TCS_HALF_W, 0, TCS_HALF_W, h)
    for l0, l1 in TCS_TABS:
        body = body.union(rect(l0, -T, l1, 0))
    p = Part("TCSW", body, 1, "front TCS3200 wall (board on the front face, lens through the 12 mm hole)")
    p.hole(0, zc, 12.0)
    for s in (1, -1):
        p.hole(s * 12.0, zc, M3)
    return p


def tcs_gusset():
    L = TCS_GUS_X[1] - TCS_GUS_X[0]
    body = Polygon([(0, 0), (L, 0), (0, 15.0)]).union(rect(69.0 - 68.0, -T, 69.0 - 64.0, 0))
    return Part("TCSG", body, 3, "front TCS wall gusset")


def us_hanger():
    w, hgt = 50.0, US_DROP + 12.0
    body = rect(-w / 2, -hgt, w / 2, 0)
    for l0, l1 in US_TABS:
        body = body.union(rect(l0, 0, l1, T))                                   # tabs UP into the top deck
    p = Part("USH", body, 2, "HC-SR04 hanger (front only in v4.5, 1 spare); cans through the holes, PCB behind")
    for s in (1, -1):
        p.hole(s * US_PITCH / 2, -US_DROP, US_HOLE)
    return p


def back_tof_hanger():
    """v4.5c: the back board lies SIDEWAYS (25 wide x 10 tall), sensor z 81, glued on the hanger's rear face; the
    hanger stops just above the header strip so the pins point into the robot under it."""
    hgt = BT_HGT
    body = rect(-BT_W / 2, -hgt, BT_W / 2, 0)
    for l0, l1 in BT_TABS:
        body = body.union(rect(l0, 0, l1, T))
    p = Part("BTH", body, 1, "back ToF hanger (under the top deck), board lying sideways on the REAR face, glued")
    zs = -(TOP_UNDER - TOF_BACK[2])                                           # sensor centre
    p.engrave.append(LineString([(-BT_W / 2, zs), (-BT_W / 2 + 2.5, zs)]))
    p.engrave.append(LineString([(BT_W / 2 - 2.5, zs), (BT_W / 2, zs)]))
    for xx in (-TOF_H / 2, TOF_H / 2):                                         # board end marks
        p.engrave.append(LineString([(xx, -hgt), (xx, -hgt + 2.0)]))
    return p


def caster_spacer():
    p = Part("CS", rect(-5, -17, 5, 17), 4, "caster spacer (stack to level the robot)")
    for k in (-9.5, 9.5):
        p.cut(slot2d(0, k, 7.0, M25, 90))
    return p


def washer():
    p = Part("W", Point(0, 0).buffer(4.8, RES // 2), 8, "M3 spacer washer 3 mm (floor TCS3200 height)")
    p.hole(0, 0, M3)
    return p


# ------------------------------------------------------------------ camera mast (from the v4.2 printed camera_mast, archived)
# mast frame: x = forward from the lens x (62), z up from the top-deck surface. Values from guardianbot_geometry.
CAM_X, CAM_PITCH = 62.0, 0.50
SG_L, SG_W = 22.8, 12.2
SG_TAB_LEN, SG_TAB_Z, SG_PITCH, SG_SHAFT_END, SG_Y0 = 32.2, 15.9, 27.8, 5.9, -14.0
PX, PZ = 36.0 - CAM_X, 151.0 - 108.0       # tilt axis (-26, 43) in the mast frame (repo top surface 108)
ZL = 140.0 - 108.0                          # lens height above the deck surface
TAIL_DEG, TAIL_R, PIN_R = 150.0, 13.0, 1.75     # v4.5b: tail 13 (was 12): 3 mm between the upper pin and the window
STOPS = (-2.0, 29.0)


def stop_pins():
    out = []
    for k, ang in enumerate(STOPS):
        f = math.radians(TAIL_DEG + ang)
        t = (math.cos(f), math.sin(f))
        n = (math.sin(f), -math.cos(f)) if k == 0 else (-math.sin(f), math.cos(f))
        out.append((PX + TAIL_R * t[0] + (2 + PIN_R) * n[0], PZ + TAIL_R * t[1] + (2 + PIN_R) * n[1]))
    return out


PINS = stop_pins()
Z_TOP = PZ + SG_SHAFT_END
Z_BOT = Z_TOP - SG_L
MAST_X0 = min(c[0] for c in PINS) - PIN_R - 1             # as the printed mast (rib here, clears the S3 carrier)
MAST_X0_HI = MAST_X0 - 2.2                                 # above z 30: 1.5 mm more meat behind the lower stop pin
MAST_X1 = PX + SG_W / 2 + 3.6                 # v4.5b: 3.3 mm beside the servo window (was 2.7)
MAST_TOP = max(Z_TOP + (SG_TAB_LEN - SG_L) / 2, max(c[1] for c in PINS) + PIN_R) + 3.0   # v4.5b: 3 mm over the pin
RIB_H = MAST_TOP - 4
RIB_TOP = 36.0                              # v4.4b: rib ends under the lower stop-pin screw (z 39.5 - 1.75)
FOOT = (-31.0, -7.0, -18.0, 18.0)          # foot plate x0, x1, y0, y1 (mast frame x, deck y)
Y_TAB = SG_Y0 + SG_TAB_Z                    # 1.9: the plate is y -1.1 .. 1.9


def mast_plate():
    body = rect(MAST_X0, 0, MAST_X1, MAST_TOP).union(rect(MAST_X0_HI, 30.0, MAST_X0 + 1, MAST_TOP))
    body = body.difference(rect(PX - (SG_W + 0.6) / 2, Z_BOT - 0.3, PX + (SG_W + 0.6) / 2, Z_BOT - 0.3 + SG_L + 0.6))  # servo window
    body = body.difference(rect(PX + 4.2, 3.0, MAST_X1 + 5, Z_BOT - 0.3))      # notch (camera plate swings past; v4.5b
                                                                                # starts 3.2 mm past the lower tab hole)
    body = body.difference(rect(MAST_X0 - 0.05, -1, MAST_X0 + T + 0.05, RIB_H / 2))   # halving slot for the rib (from below)
    # the plate's lower 3 mm sits in the foot's slot from x -31 forward; behind the foot it stands on the deck
    p = Part("MAST", body, 1, "camera mast plate (SG90 tilt): stands in the foot slot, rib at the back")
    zc = (Z_TOP + Z_BOT) / 2
    for dz in (-SG_PITCH / 2, SG_PITCH / 2):                                   # SG90 tab screws (M2 + nut). v4.5b: U-slots
        zw = Z_BOT - 0.3 if dz < 0 else Z_BOT - 0.3 + SG_L + 0.6               # open into the window, so there is no
        p.cut(circ(PX, zc + dz, 2.2).union(rect(PX - 1.1, zc + dz, PX + 1.1, zw)))   # 1.2 mm web to snap
    for cx, cz in PINS:
        p.hole(cx, cz, M3)                                                     # stop pins: M3 x 20 + 3.5 mm sleeve
    return p


def mast_rib():
    # rib in the deck's y-z plane, centred on the plate (y 0.4); halving slot from the top down to half height
    yc = Y_TAB - 1.5
    body = rect(yc - 8, 0, yc + 8, RIB_TOP)
    body = body.difference(rect(yc - SLOT / 2, RIB_H / 2, yc + SLOT / 2, RIB_TOP + 1))
    p = Part("RIB", body, 1, "mast rib (cross-halving with the mast plate, stands on the deck)")
    return affinity_part(p, -yc, 0)


def affinity_part(p, dx, dy):
    q = p.transformed(dx, dy, 0)
    q.pid, q.qty, q.note = p.pid, p.qty, p.note
    return q


def mast_foot():
    x0, x1, y0, y1 = FOOT
    body = rect(x0, y0, x1, y1).difference(rect(x0 - 1, Y_TAB - T - 0.075, MAST_X1 + 0.05, Y_TAB + 0.075))
    p = Part("FOOT", body, 1, "mast foot: 2 x M3 into the top deck at (44, +-10); the plate stands in its slot")
    for s in (1, -1):
        p.hole(-18.0, s * 10.0, M3)
    return p


def plate_frame_pt(u, v):
    """Camera-plate local (u = along the lens axis, 0 = front face; v = up in the plate) -> mast frame (x, z)."""
    c, s = math.cos(CAM_PITCH), math.sin(CAM_PITCH)
    x, z = u * c + v * s, -u * s + v * c
    return (x - 8.5, z + ZL)


BW, BH = 34.0, 34.0                           # OV7670 board
CP_W, CP_H = BW + 8.0, BH + 3.0               # camera plate 42 x 37 (v4.5b: 3 mm round the M2 holes) (wider than the repo's 38: room for the slot)
Y_HORN = SG_Y0 + 22.7 + 4.0 + 1.5             # 14.2: arm plane starts at the horn face
ARM_TAB_V = 5.5
CP_BOT = -17.0 + 5.1 + 0.6                      # v4.5c: plate top edge at -CP_BOT = 11.3, 0.6 under the (upside-down) header
QTR_ROW_X, QTR_SLOT = 45.0 - 6.35 + 1.27, (29.5, 3.4)   # v4.5c: QTR header row x 39.92; slot 29.5 x 3.4 (11 plugs)
TCS_C = (21.0, -1.0)                         # v4.5d: floor TCS3200 centre (v4.5c 27, 31 cut into the claw-rod hole, the fl ToF
                                             # tab slot and the QTR screw slot; v4.5b 12, 30 had a pin row under the left N20).
                                             # Needs the claw 4 mm further back (claw_geometry.DX): its plugs stand 1.2 mm in
                                             # front of the carrier; the board edge is 0.9 mm from the QTR plugs.
TCS_ROT = 90.0                               # v4.5d: board turned 90 deg: pin rows at its LEFT / RIGHT edges (y -16.5 / +14.5);
                                             # 2 x M3 x 12 COUNTERSUNK from the top (flush: the claw comes down over them)
TCS_SLOT = (11.0, 3.0)                       # v4.5c: pin-row slots 11 x 3.0 (2.54 plugs)
TCS_ROW_U = 15.48                            # pin rows 15.48 mm either side of the centre (along the board's u axis)
TCS_HOLES_UV = ((-11.0, -11.0), (11.0, 11.0))   # 2 x M3 on a diagonal, 22 mm x 22 mm (board frame u, v)


def tcs_xy(u, v, c=None, rot=None):
    """Floor TCS3200 board frame (u, v) -> robot (x, y)."""
    c = TCS_C if c is None else c
    a = math.radians(TCS_ROT if rot is None else rot)
    return c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a)


def tcs_cuts(c=None, rot=None):
    """(holes [(x, y)], lens window, 2 pin-row slots) of the floor TCS3200 in the base."""
    c = TCS_C if c is None else c
    r = TCS_ROT if rot is None else rot
    holes = [tcs_xy(u, v, c, r) for u, v in TCS_HOLES_UV]
    win = affinity.rotate(rbox(c[0], c[1], 10.0, 5.0), r, origin=c)
    slots = [affinity.rotate(rbox(*tcs_xy(su * TCS_ROW_U, 0, c, r), TCS_SLOT[1], TCS_SLOT[0]), r, origin=tcs_xy(su * TCS_ROW_U, 0, c, r))
             for su in (-1, 1)]
    return holes, win, slots


def tilt_arm():
    hub = Point(PX, PZ).buffer(9.0, RES)
    pc = plate_frame_pt(-1.5, 0)
    ang = math.atan2(pc[1] - PZ, pc[0] - PX)
    ln = math.hypot(pc[0] - PX, pc[1] - PZ)
    bar = affinity.rotate(rbox((PX + pc[0]) / 2, (PZ + pc[1]) / 2, ln, 12.0), math.degrees(ang),
                          origin=((PX + pc[0]) / 2, (PZ + pc[1]) / 2))
    f = math.radians(TAIL_DEG)
    tail = affinity.rotate(rect(PX, PZ - 2, PX + TAIL_R + 3, PZ + 2), TAIL_DEG, origin=(PX, PZ))
    arm = unary_union([hub, bar, tail])
    plate = Polygon([plate_frame_pt(u, v) for u, v in ((-3, -CP_H / 2), (0, -CP_H / 2), (0, CP_H / 2), (-3, CP_H / 2))])
    arm = arm.difference(plate.buffer(0.0))
    front = Polygon([plate_frame_pt(u, v) for u, v in ((-3.2, -40), (40, -40), (40, 40), (-3.2, 40))])
    arm = arm.difference(front)                                               # nothing of the bar past the plate back
    tab = Polygon([plate_frame_pt(u, v) for u, v in ((-3.05, -ARM_TAB_V), (0, -ARM_TAB_V), (0, ARM_TAB_V), (-3.05, ARM_TAB_V))])
    arm = unary_union([arm, tab])
    if isinstance(arm, MultiPolygon):
        arm = max(arm.geoms, key=lambda g: g.area)
    p = Part("ARM", arm, 2, "camera tilt arm: SG90 horn on the hub (centre 6.4 mm, horn screws 7 mm out), tab into the camera plate")
    p.hole(PX, PZ, 6.4)
    # v4.5b: horn screw holes are drilled to YOUR horn along the bar's centre line (engraved, r 6..16 mm): the old
    # 1.8 mm holes at r 7 across the hub left 1.1 mm of acrylic, and the hub cannot grow (stop pins at r 10.8)
    p.engrave.append(LineString([(PX + 6.0 * math.cos(ang), PZ + 6.0 * math.sin(ang)),
                                 (PX + 16.0 * math.cos(ang), PZ + 16.0 * math.sin(ang))]))
    return p


def camera_plate():
    # v4.5c: the OV7670 is mounted UPSIDE DOWN: its 2 x 9 header (out of the BACK) runs along the top (v 11.9 .. 17),
    #        the plate stops at v 11.3 and the Dupont plugs go on above it, clear of the tilt servo. The board sits on
    #        its 2 lower M2 screws (+ glue). The firmware flips the picture (OV7670 MVFP register).
    p = Part("CAM", rect(-CP_W / 2, -CP_H / 2, CP_W / 2, -CP_BOT), 2,
             "camera plate: OV7670 UPSIDE DOWN on the front (2 x M2 at the bottom, 28 mm apart; its header passes over "
             "the plate), arm tab in the slot at +y")
    p.cut(rbox(0, 0, 16.0, 16.0))
    for dy in (-14.0, 14.0):
        p.hole(dy, -14.0, M2)
    yc = Y_HORN + T / 2                                                        # 15.7: arm mid-plane, plate +y side
    p.cut(rbox(yc, 0, SLOT, 2 * ARM_TAB_V + 2 * TABCL))
    return p


# ------------------------------------------------------------------ battery tray
def battery_tray():
    x0, x1 = TRAY_X
    y0, y1 = TRAY_Y
    body = rect(x0, y0, x1, y1).difference(rect(38.0, y0 - 1, x1 + 1, 24.5))  # step: camera plate is at |y| <= 21, x 43..61
    body = body.buffer(-2.0, join_style=1).buffer(2.0, join_style=1)            # round the outer corners
    body = body.buffer(2.0, join_style=1).buffer(-2.0, join_style=1)            # and the inner step corner
    p = Part("TRAY", body, 1, "battery tray: 24 mm above the top deck on 4 M3 columns, fences glued in")
    for x, y in TRAY_COLS:
        p.hole(x, y, M3)
    bx0, bx1 = BAT_X0, BAT_X0 + BAT[0]
    by0, by1 = BAT_Y0, BAT_Y0 + BAT[1]
    for xs in ((bx0 - SLOT - 0.5, bx0 - 0.5), (bx1 + 0.5, bx1 + SLOT + 0.5)):  # end fences (stop the pack in x)
        for yy in ((by0 + 5, by0 + 13), (by1 - 13, by1 - 5)):
            p.cut(rect(xs[0] - TABCL, yy[0] - TABCL, xs[1] + TABCL, yy[1] + TABCL))
    for xx in FS_TABS:                                                          # outer side fence: v4.5b open notches
        p.cut(rect(xx[0] - TABCL, by1 + 0.5 - TABCL, xx[1] + TABCL, y1 + 1.0))  # (the slot left 1 mm to the edge)
    for x in STRAP_X:
        p.cut(slot2d(x, y0 + 3.0 + 1.6, 22.0, 3.2))                                  # 20 mm velcro strap: up through here, over
                                                                                # the pack, round the tray's outer edge
    p.engrave.append(LineString([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1), (bx0, by0)]))   # pack outline
    return p


def tray_end_fence():
    body = rect(0, 0, BAT[1] + 1.0, 10.0)
    for yy in ((5, 13), (BAT[1] - 13, BAT[1] - 5)):
        body = body.union(rect(yy[0] + 0.5, -T, yy[1] + 0.5, 0))
    return Part("FE", body, 2, "tray end fence (10 mm high)")


def tray_side_fence():
    body = rect(FS_TABS[0][0] - 2, 0, FS_TABS[1][1] + 2, 10.0)
    for xx in FS_TABS:
        body = body.union(rect(xx[0], -T, xx[1], 0))
    return Part("FS", body, 1, "tray outer side fence (10 mm high)")


# =================================================================== CLAW (repo claw_parts_3mm.dxf, unchanged)
def claw_block():
    d = ezdxf.readfile(os.path.join(REPO_HW, "acrylic", "claw_parts_3mm.dxf"))
    cut, info = [], []
    for e in d.modelspace():
        if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == "CUT":
            cut.append([(q[0], q[1]) for q in e.get_points()])
        elif e.dxftype() == "TEXT":
            info.append((e.dxf.text, e.dxf.insert.x, e.dxf.insert.y, e.dxf.height))
    return cut, info


# =================================================================== CHECKS
def deck_checks(base, top, mid):
    # base: everything standing on the base top must not overlap
    items = {n: tof_post_footprint(n) for n in TOF}
    for s, side in ((1, "L"), (-1, "R")):
        items["motor_" + side] = rect(-6, s * 20.0, 6, s * GEARBOX_FACE_Y)
        items["bracket_" + side] = rect(-12, s * (GEARBOX_FACE_Y - 11.0), 12, s * GEARBOX_FACE_Y)
        items["wheel_" + side] = rect(-WHEEL_R, s * (TRACK_HALF - WHEEL_W / 2), WHEEL_R, s * (TRACK_HALF + WHEEL_W / 2))
    items["claw_rods"] = unary_union([circ(x, y, 7.0) for x, y in CLAW.RODS])
    items["base_nuts"] = unary_union([circ(x, y, 6.4) for x, y in ((60, 30), (60, -30), (-30, 55), (-30, -55), (60, 9.5), (60, -9.5))])
    items["lift_holder"] = rect(4.0, CLAW.HOLDER_Y[0], 24.5, CLAW.HOLDER_Y[1])
    names = list(items)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = items[names[i]], items[names[j]]
            pair = {names[i], names[j]}
            if pair in ({"motor_L", "bracket_L"}, {"motor_R", "bracket_R"}):
                continue                                   # the bracket wraps the motor
            if pair == {"motor_R", "lift_holder"}:
                # plan overlap only: the holder spine is at z >= 29 (claw_geometry +1 mm), the motor top at base + 10
                check(BASE_TOP + 10.0 < 28.0 + 1.0, "base: lift holder spine passes %.1f mm above the right N20"
                      % (29.0 - BASE_TOP - 10.0))
                continue
            if a.intersects(b) and a.intersection(b).area > 0.01:
                check(False, "base: %s overlaps %s (%.1f mm2)" % (names[i], names[j], a.intersection(b).area))
    check(True, "base: %d parts standing on the base checked for overlaps" % len(names))
    circle = Point(0, 0).buffer(R_BODY + 0.05, 256)
    for n in TOF:
        x, y, z, a = TOF[n]
        acrylic = unary_union([local_rect(x, y, a, UP_U[0], UP_U[1], *up_span(n)),
                               local_rect(x, y, a, UP_U[1], UP_U[1] + GUS_L, GUS_OFF.get(n, 0) - 1.5, GUS_OFF.get(n, 0) + 1.5)])
        out = tof_post_footprint(n).difference(circle).area
        check(circle.contains(acrylic), "base: %s acrylic inside the 150 mm circle%s" % (
            n, "" if out < 0.01 else " (the sensor board sticks out %.1f mm, as in the repo design)"
            % (tof_post_footprint(n).hausdorff_distance(tof_post_footprint(n).intersection(circle)))))
    # webs
    # top deck: hangers, mast foot, tray columns vs each other and the deck holes
    tops = {}
    for name, (x, y, a) in US.items():
        tops[name] = unary_union([local_rect(x, y, a, US_PLATE_U[0], US_PLATE_U[1], -25, 25),
                                  local_rect(x, y, a, US_PLATE_U[1], US_PLATE_U[1] + 6, -22.5, 22.5)])   # + HC-SR04 PCB
    tops["back_tof"] = rect(-66.0, TOF_BACK[1] - BT_W / 2, BT_X[1], TOF_BACK[1] + BT_W / 2)
    fx0, fx1, fy0, fy1 = FOOT
    tops["mast_foot"] = rect(CAM_X + fx0, fy0, CAM_X + fx1, fy1)
    tops["mast_plate"] = rect(CAM_X + MAST_X0, Y_TAB - T, CAM_X + MAST_X1, Y_TAB)   # (the part above z 30 reaches 1.5 mm further back, over the S3)
    tops["mast_rib"] = rect(CAM_X + MAST_X0, Y_TAB - 1.5 - 8, CAM_X + MAST_X0 + T, Y_TAB - 1.5 + 8)
    tops["s3_carrier"] = rect(S3C_BOX[0], S3C_BOX[2], S3C_BOX[1], S3C_BOX[3])     # v4.5b: the real 50 x 70 board
    tops["oled"] = rect(OLED_BOX[0], OLED_BOX[2], OLED_BOX[1], OLED_BOX[3])
    tops["tilt_slot"] = slot2d(TILT_SLOT[0], TILT_SLOT[1], 10.0, 4.0, 90)
    tops["s3_wire_slot"] = slot2d(-14.0, 0.0, 16.0, 6.0, 90)
    tops["oled_slot"] = slot2d(OLED_BOX[0] - 6.0, OLED[1], 10.0, 4.0, 90)
    tops["keypad"] = rect(-60, -42, -40, -2)
    for k, (x0, y0) in VNH.items():
        tops["vnh_" + k] = rect(x0, y0, x0 + VNH_L, y0 + VNH_W)
        tops["vnh_slot_" + k] = slot2d(VNH_SLOTS[k][0], VNH_SLOTS[k][1], VNH_SLOT[0], VNH_SLOT[1], 90).buffer(0.5)
    tops["battery_lead_slot"] = slot2d(*BAT_SLOT)
    tops["led_L"], tops["led_R"] = circ(-30.0, 58.0, 5.1), circ(-30.0, -58.0, 5.1)
    tops["rod_holes"] = unary_union([circ(x, y, 6.5) for x, y in ((40, -50), (-40, -50))])
    for i, (x, y) in enumerate(TRAY_COLS):
        tops["tray_col%d" % i] = circ(x, y, 6.5)
    n = list(tops)
    for i in range(len(n)):
        for j in range(i + 1, len(n)):
            a, b = tops[n[i]], tops[n[j]]
            if {n[i], n[j]} in ({"mast_foot", "mast_plate"}, {"mast_plate", "mast_rib"}):
                continue                                   # joints: plate in the foot slot, cross-halving with the rib
            if {n[i], n[j]} in ({"s3_carrier", "s3_wire_slot"}, {"s3_carrier", "oled_slot"}):
                continue                                   # the carrier is 6 mm up on standoffs: wires pass under it
            if a.intersects(b) and a.intersection(b).area > 0.01:
                check(False, "top: %s overlaps %s" % (n[i], n[j]))
    check(True, "top: %d items under / on the top deck checked for overlaps" % len(n))
    # battery vs camera plate (y), tray inside the 20 cm cube
    check(BAT_Y0 > CP_W / 2 + 3, "battery inner side y %.1f clears the camera plate (y <= %.1f) by %.1f mm"
          % (BAT_Y0, CP_W / 2, BAT_Y0 - CP_W / 2))
    check(TRAY_X[1] + 0.0 <= 100 and TRAY_Y[1] <= 100, "tray inside the 200 x 200 footprint")
    hz = TOP_TOP + TRAY_LIFT + T + BAT[2]
    check(hz < 200 and TOP_TOP + MAST_TOP < 200, "height: battery top %.1f mm, mast top %.1f mm (< 200)" % (hz, TOP_TOP + MAST_TOP))
    # v4.5: VNH5019s inside the deck circle; the left one fits under the battery tray (24 mm)
    for k, (x0, y0) in VNH.items():
        r = rect(x0, y0, x0 + VNH_L, y0 + VNH_W)
        check(Point(0, 0).buffer(R_BODY - 1.0, 256).contains(r), "top: VNH5019 %s inside the deck (1 mm margin)" % k)
    check(VNH_H + 1.0 + 5.0 <= TRAY_LIFT, "top: left VNH5019 (%.1f mm with tape) under the battery tray (%.0f mm), "
          "%.1f mm for the wires" % (VNH_H + 1.0, TRAY_LIFT, TRAY_LIFT - VNH_H - 1.0))
    pin_low = min(c[1] for c in PINS if c[0] - PIN_R < MAST_X0 + T) - PIN_R
    check(RIB_TOP <= pin_low - 1.0, "mast rib top %.1f under the lower stop pin (%.1f)" % (RIB_TOP, pin_low))
    # v4.5c: back ToF board (sideways) and its Dupont plugs stay above the mid deck and above a held piece
    bb = TOF_BACK[2] - TOF_W / 2
    check(bb >= MID_UNDER + T + 1.5, "back ToF: board bottom %.1f and its Dupont plugs above the mid deck top %.1f"
          % (bb, MID_UNDER + T))
    check(bb >= 66.0 + 5.0, "back ToF: board bottom %.1f clears a held piece (top ~66)" % bb)
    check(TOP_UNDER - BT_HGT >= bb + PIN_ROW + 0.25, "back ToF: hanger ends %.2f mm above the header strip"
          % (TOP_UNDER - BT_HGT - bb - PIN_ROW))
    # v4.5c: base sensors - header strip + Dupont plugs behind each board clear the uprights, gussets and each other
    for n in TOF:
        if n in LAND:
            continue                                   # sideways boards: plugs at z 53-56, far above the gussets (3-D check)
        pz = plug_zone(n)
        for m in TOF:
            x, y, z, a = TOF[m]
            g = GUS_OFF.get(m, 0.0)
            solid = unary_union([local_rect(x, y, a, UP_U[0], UP_U[1], *up_span(m)),
                                 local_rect(x, y, a, UP_U[1], UP_U[1] + GUS_L, g - 1.5, g + 1.5)])
            hit = pz.intersection(solid).area
            check(hit < 0.01, "base: %s Dupont plugs clear the %s upright / gusset%s" % (n, m, "" if hit < 0.01 else " (%.1f mm2)" % hit))
    # camera arm tab inside the camera plate slot
    check(SLOT > T and Y_HORN + T < CP_W / 2 - 1.5, "camera plate: arm slot web %.2f mm" % (CP_W / 2 - Y_HORN - T))


# =================================================================== SHEET
SHEET_W, SHEET_H, MARGIN, GAP = 600.0, 400.0, 6.0, 3.0


def build():
    base, top, mid = base_deck(), top_deck(), mid_deck()
    parts = [base, top, mid]
    up40, h40 = tof_upright(40.0, "P40", 5)         # quantities include 1 spare of each small glued part
    up60, h60 = tof_upright_land(58.0, "P58", 4)   # v4.5c: front three, boards sideways
    parts += [up40, up60, tof_gusset(h40, "G40", 5), tof_gusset(h60, "G58", 4), us_hanger(),
              back_tof_hanger(), mast_plate(), mast_rib(), mast_foot(), tilt_arm(), camera_plate(), battery_tray(),
              tray_end_fence(), tray_side_fence(), caster_spacer(), washer()]
    deck_checks(base, top, mid)
    rule_3mm(parts)
    return parts


def rule_3mm(parts):
    """v4.5b: no strip of acrylic under MIN_WEB (3 mm) anywhere: decks, small parts and the claw."""
    from web_check import thin_spots, webs
    for p in parts:
        s = p.solid()
        bad = webs(s, MIN_WEB - 0.05) + [t[:3] for t in thin_spots(s, MIN_WEB) if t[2] < MIN_WEB - 0.05]
        check(not bad, "%s: every web and neck >= %.1f mm%s" % (p.pid, MIN_WEB, "" if not bad else "  -> " + str(bad)))
        # v4.5d: two cuts that overlap merge into one hole and leave no web to measure, so count them: every round
        # hole and every cut-out must still be its own hole, and none may open into the outline
        gs = list(s.geoms) if hasattr(s, "geoms") else [s]
        bg = list(p.body.geoms) if hasattr(p.body, "geoms") else [p.body]
        n_cut = sum(len(g.interiors) for g in gs)
        n_want = sum(len(g.interiors) for g in bg) + len(p.holes)
        ext_ok = all(Polygon(g.exterior).buffer(-MIN_WEB + 0.05).contains(Point(x, y).buffer(d / 2)) for x, y, d in p.holes
                     for g in bg[:1]) if p.holes else True
        check(len(gs) == len(bg) and n_cut == n_want and ext_ok,
              "%s: no hole or cut-out overlaps another or the edge (%d of %d separate)" % (p.pid, n_cut, n_want))
    import claw_acrylic as CA                                     # the claw parts (hardware/cad)
    for cp in CA.parts():
        s = cp.shape
        bad = webs(s, MIN_WEB - 0.05) + [t[:3] for t in thin_spots(s, MIN_WEB) if t[2] < MIN_WEB - 0.05]
        if cp.name.startswith("claw_arm"):                        # gear (module 1, 12 teeth): teeth and root are
            px, py = CLAW.PIVOTS["left" if "left" in cp.name else "right"]   # thinner by nature, allowed
            ra = CLAW.GEAR_M * CLAW.GEAR_Z / 2 + CLAW.GEAR_M
            bad = [b for b in bad if math.hypot(b[0] - px, b[1] - py) > ra + 0.5]
        check(not bad, "claw %s: every web and neck >= %.1f mm (gear teeth excepted)%s" % (cp.name, MIN_WEB, "" if not bad else "  -> " + str(bad)))


def place(parts, claw):
    """Fixed spots for the decks and the claw block, simple shelf packing for the rest."""
    placed = []
    spots = {"BASE": (6 + 75, 400 - 6 - 75), "TOP": (6 + 150 + 4 + 75, 400 - 6 - 75), "MID": (6 + 2 * 154 + 72, 400 - 6 - 75)}
    for p in parts:
        if p.pid in spots:
            placed.append(p.transformed(spots[p.pid][0], spots[p.pid][1], 0))
    # claw block (210.8 x 114.6) bottom-left
    cxmin = min(x for poly in claw[0] for x, _ in poly)
    cymin = min(y for poly in claw[0] for _, y in poly)
    claw_off = (6 - cxmin, 6 - cymin)
    claw_w = max(x for poly in claw[0] for x, _ in poly) - cxmin
    claw_h = max(y for poly in claw[0] for _, y in poly) - cymin
    occupied = [rect(0, 400 - 6 - 152, 6 + 3 * 154, 400)]                     # decks band
    occupied.append(rect(0, 0, 6 + claw_w + GAP, 6 + claw_h + GAP))
    items = []
    for p in parts:
        if p.pid in spots:
            continue
        for k in range(p.qty):
            items.append(p)
    # largest first
    items.sort(key=lambda p: -(p.body.bounds[2] - p.body.bounds[0]) * (p.body.bounds[3] - p.body.bounds[1]))
    free_region = rect(MARGIN, MARGIN, SHEET_W - MARGIN, SHEET_H - MARGIN)
    used = unary_union(occupied)
    for p in items:
        ok = False
        for rot in (0, 90):
            q0 = p.transformed(0, 0, rot)
            g = Polygon(q0.body.exterior).buffer(GAP / 2)                   # solid outline: never nest inside a cut-out
            bx0, by0, bx1, by1 = g.bounds
            y = MARGIN
            while y + (by1 - by0) <= SHEET_H - MARGIN and not ok:
                x = MARGIN
                while x + (bx1 - bx0) <= SHEET_W - MARGIN:
                    gg = affinity.translate(g, x - bx0, y - by0)
                    if free_region.contains(gg) and not gg.intersects(used):
                        q = q0.transformed(x - bx0, y - by0, 0)
                        q.pid, q.qty, q.note = p.pid, p.qty, p.note
                        placed.append(q)
                        used = used.union(gg)
                        ok = True
                        break
                    x += 1.0
                y += 1.0
            if ok:
                break
        check(ok, "sheet: placed %s" % p.pid)
    return placed, claw_off


def write(placed, claw, claw_off, path):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=1)
    doc.layers.add("ENGRAVE", color=5)
    doc.layers.add("NOTES", color=3)
    msp = doc.modelspace()

    def poly(m, coords, layer):
        m.add_lwpolyline(list(coords), close=True, dxfattribs={"layer": layer})

    def emit(m, p, labels=True):
        g = p.body
        for gg in (g.geoms if isinstance(g, MultiPolygon) else [g]):
            poly(m, gg.exterior.coords[:-1], "CUT")
            for r in gg.interiors:
                poly(m, r.coords[:-1], "CUT")
        for x, y, d in p.holes:
            m.add_circle((x, y), d / 2, dxfattribs={"layer": "CUT"})
        for e in p.engrave:
            m.add_lwpolyline(list(e.coords), dxfattribs={"layer": "ENGRAVE"})
        if labels:
            c = p.body.representative_point()
            m.add_text(p.pid, height=3.0, dxfattribs={"layer": "NOTES", "insert": (c.x, c.y)})

    for p in placed:
        emit(msp, p)
    for poly_ in claw[0]:
        poly(msp, [(x + claw_off[0], y + claw_off[1]) for x, y in poly_], "CUT")
    for t, x, y, h in claw[1]:
        msp.add_text(t, height=h, dxfattribs={"layer": "NOTES", "insert": (x + claw_off[0], y + claw_off[1])})
    msp.add_lwpolyline([(0, 0), (SHEET_W, 0), (SHEET_W, SHEET_H), (0, SHEET_H)], close=True, dxfattribs={"layer": "NOTES"})
    doc.saveas(path)
    # one file per part (at its own origin)
    os.makedirs(os.path.join(HERE, "parts"), exist_ok=True)
    return emit


def write_parts(parts, emit):
    for p in parts:
        d = ezdxf.new("R2010", setup=True)
        d.units = ezdxf.units.MM
        d.layers.add("CUT", color=1)
        d.layers.add("ENGRAVE", color=5)
        d.layers.add("NOTES", color=3)
        emit(d.modelspace(), p, labels=False)
        d.saveas(os.path.join(HERE, "parts", "%s_x%d.dxf" % (p.pid, p.qty)))


def preview(placed, claw, claw_off, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(15, 10), dpi=110)
    ax.add_patch(plt.Rectangle((0, 0), SHEET_W, SHEET_H, fill=False, color="green", lw=0.8))
    for p in placed:
        g = p.body
        for gg in (g.geoms if isinstance(g, MultiPolygon) else [g]):
            ax.plot(*gg.exterior.xy, color="red", lw=0.5)
            for r in gg.interiors:
                ax.plot(*r.xy, color="red", lw=0.5)
        for x, y, d in p.holes:
            ax.add_patch(plt.Circle((x, y), d / 2, fill=False, color="red", lw=0.5))
        for e in p.engrave:
            ax.plot(*e.xy, color="blue", lw=0.6)
        c = p.body.representative_point()
        ax.text(c.x, c.y, p.pid, fontsize=6, color="green", ha="center", va="center")
    for poly_ in claw[0]:
        xs = [x + claw_off[0] for x, _ in poly_] + [poly_[0][0] + claw_off[0]]
        ys = [y + claw_off[1] for _, y in poly_] + [poly_[0][1] + claw_off[1]]
        ax.plot(xs, ys, color="red", lw=0.5)
    ax.text(60, 120, "CLAW (repo claw_parts_3mm.dxf)", fontsize=7, color="green")
    ax.set_xlim(-5, SHEET_W + 5)
    ax.set_ylim(-5, SHEET_H + 5)
    ax.set_aspect("equal")
    ax.set_title("GuardianBot v4.5 - all acrylic parts, 3 mm, 600 x 400 mm   (red = cut, blue = engrave, green = labels)")
    fig.tight_layout()
    fig.savefig(path)


if __name__ == "__main__":
    parts = build()
    claw = claw_block()
    placed, claw_off = place(parts, claw)
    out = os.path.join(HERE, "GuardianBot_v4.5_acrylic_600x400.dxf")
    emit = write(placed, claw, claw_off, out)
    write_parts(parts, emit)
    preview(placed, claw, claw_off, os.path.join(HERE, "sheet_preview.png"))
    with open(os.path.join(HERE, "checks.txt"), "w") as f:
        f.write("\n".join(CHECK) + "\n")
    print("\n".join(CHECK))
    print("FAILS:", sum(1 for c in CHECK if c.startswith("FAIL")))
