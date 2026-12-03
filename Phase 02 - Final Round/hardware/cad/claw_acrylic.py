"""
claw_acrylic.py - the v4.3 claw + lift as flat 3 mm acrylic parts (no 3-D printing).

Every part is a 2-D outline (shapely, mm) in the plane it sits in, in ROBOT coordinates of that plane:
  plane "xy": outline in (x, y), sheet from z0 to z0 + 3
  plane "xz": outline in (x, z), sheet from y0 to y0 + 3
  plane "yz": outline in (y, z), sheet from x0 to x0 + 3
group: "carrier" (moves with the lift), "jaw_left" / "jaw_right" (move with the lift and turn about their pivot),
       "fixed" (on the base deck).
Used by claw_check.py (clearances), make_claw_parts.py (DXF for the laser cutter + STL/STEP), draw_claw.py and
simulation/make_guardianbot.py.
"""
import math
from dataclasses import dataclass

from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union
from shapely import affinity

import claw_geometry as G

T = G.T
KERF_NOTE = "Outlines are nominal: tell the laser shop to keep holes/slots to size (kerf compensation on)."


@dataclass
class Part:
    name: str
    qty: int
    plane: str            # "xy", "xz" or "yz"
    offset: float         # z0 (xy), y0 (xz), x0 (yz) of the sheet
    shape: object         # shapely Polygon (may have holes)
    group: str
    note: str = ""


def circle(x, y, r, n=48):
    return Point(x, y).buffer(r, n)


def hole(x, y, d):
    return circle(x, y, d / 2, 32)


# ---------------------------------------------------------------- gears
def gear_points(m, z, backlash=0.2, pa_deg=20.0, n_inv=8):
    """Involute spur gear outline (tooth 0 centred on +x)."""
    rp = m * z / 2
    rb = rp * math.cos(math.radians(pa_deg))
    ra = rp + m
    rf = rp - 1.25 * m
    inv = lambda a: math.tan(a) - a
    half = math.pi / (2 * z) - backlash / (2 * rp)
    a_p = math.acos(rb / rp)
    half_at = lambda r: half + inv(a_p) - inv(math.acos(rb / max(r, rb)))
    radii = [rb + (ra - rb) * i / n_inv for i in range(n_inv + 1)]
    pts = []
    for k in range(z):
        c = 2 * math.pi * k / z
        hb = half_at(rb)
        pts.append((rf * math.cos(c - hb), rf * math.sin(c - hb)))
        for r in radii:
            t = c - half_at(r)
            pts.append((r * math.cos(t), r * math.sin(t)))
        for r in reversed(radii):
            t = c + half_at(r)
            pts.append((r * math.cos(t), r * math.sin(t)))
        pts.append((rf * math.cos(c + hb), rf * math.sin(c + hb)))
        gm = c + math.pi / z
        pts.append((rf * math.cos(gm), rf * math.sin(gm)))
    return pts


def gear(cx, cy, phase_deg):
    ph = math.radians(phase_deg)
    pts = [(cx + x * math.cos(ph) - y * math.sin(ph), cy + x * math.sin(ph) + y * math.cos(ph))
           for x, y in gear_points(G.GEAR_M, G.GEAR_Z)]
    return Polygon(pts).buffer(0)


def mirror_y(g):
    return affinity.scale(g, 1, -1, origin=(0, 0))


# ---------------------------------------------------------------- jaws
def arm(side):
    """Gear + arm plate (cut 2 per jaw, glued = 6 mm). Left one: the SG90 horn screws to it from below."""
    px, py = G.PIVOTS["left"]
    PD = G.DX + G.PX                                                   # v4.6: the jaws moved back with the piece
    f0, f1 = G.FIN_PLATE_Y
    hub = circle(px, py, G.ROOT_HUB_R)
    front = box(-9.0 + PD, f0 - 2.0, -6.0 + PD, G.ROOT_PAD_OUT)            # front block: inner lip in front of the piece
    outer = box(G.ROOT_PAD_X[0], f1, -6.0 + PD, G.ROOT_PAD_OUT)        # outer strip along the fin
    lip = box(-6.0 + PD, f0 - 2.0, -3.0 + PD, G.ROOT_PAD_OUT)                 # v4.3d: 3 mm past the fin slot (was a 1.85 mm neck)
    body = unary_union([MultiPoint(list(hub.exterior.coords) + list(front.exterior.coords)).convex_hull, outer, lip])
    body = body.difference(box(G.ROOT_PAD_X[0] - 1, f0, -6.0 + PD, f1))   # slot: the fin plate is glued in here
    if side == "left":
        a = body.union(gear(px, py, -90.0))
        a = a.difference(hole(px, py, 5.6))                          # reach the horn's centre screw
        ang = math.atan2((f0 + f1) / 2 - py, -7.5 + PD - px)
        r = 8.0                                                        # v4.3d: ONE 1.2 mm pilot for the horn's own self-
        a = a.difference(hole(px + r * math.cos(ang), py + r * math.sin(ang), 1.2))   # tapping screw (+ the centre screw)
        return a
    rx, ry = G.PIVOTS["right"]
    a = mirror_y(body).union(gear(rx, ry, 90.0 + 180.0 / G.GEAR_Z))  # half a tooth turned so the gears mesh
    return a.difference(hole(rx, ry, 3.3))


def fin():
    """Vertical fin plate (x, z), the same for both jaws; the pad strip is glued on its inner face."""
    z0, z1 = G.FIN_Z
    pts = [(G.FIN_X[0] + 3, z0), (G.FIN_LOW_X, z0), (G.FIN_LOW_X, G.FIN_HIGH_Z0), (G.FIN_X[1], G.FIN_HIGH_Z0),
           (G.FIN_X[1], z1), (G.FIN_X[0], z1), (G.FIN_X[0], z0 + 3)]
    return Polygon(pts)


# ---------------------------------------------------------------- carrier
def carrier_upper():
    cx, cy = G.GRIP_CASE_X, G.GRIP_CASE_Y
    p = box(G.PLATE_X[0], G.PLATE_Y[0], G.PLATE_X[1], G.PLATE_Y[1])
    p = p.union(box(G.PLATE_X[1] - 1, cy[0], G.TAB_EAR_X1, cy[1]))                    # ear over the front servo tab
    p = p.difference(box(G.PLATE_X[0] - 1, cy[0] - 0.2, cx[1] + 0.2, cy[1] + 0.2))     # the case top comes through
                                                                                        # (v4.3d: open to the rear, the
                                                                                        # 1.9 mm strip behind it is gone)
    tx, ty = G.GRIP_TAB_HOLE                                                          # v4.3d: SG90 tab hole as a U-slot
    p = p.difference(hole(tx, ty, 2.2).union(box(G.GRIP_CASE_X[1], ty - 1.1, tx, ty + 1.1)))   # open into the case cut-out
    for (x, y) in G.RODS:
        p = p.difference(hole(x, y, G.ROD_D + 0.3))
    for (x, y), d in zip(G.STANDOFFS, G.STANDOFF_D):
        p = p.difference(hole(x, y, d))
    p = p.difference(hole(*G.PIVOTS["right"], 3.3))
    for (x0, x1) in G.LEDGE_PLATES_X:                                                   # ledge plate tabs
        p = p.difference(box(x0 - 0.1, G.LEDGE_POST_Y[0], x1 + 0.1, G.LEDGE_POST_Y[1]))
    return p


def carrier_lower():
    cx, cy = G.GRIP_CASE_X, G.GRIP_CASE_Y
    # narrower in front of x 8 so it clears the N20 encoders (|y| >= 22)
    # v4.5d: with the claw 4 mm back the rods sit at x 10, so the plate is rounded round each rod (3 mm of acrylic
    # round the hole) instead of widening before x 8 - the corners stay clear of the N20 encoders
    rod_r = (G.ROD_D + 0.3) / 2 + 3.0
    p = unary_union([box(G.PLATE_X[0], -21.0, G.PLATE_X[1], 21.0), box(8.0, G.PLATE_Y[0], G.PLATE_X[1], G.PLATE_Y[1])] +
                    [circle(x, y, rod_r).intersection(box(G.PLATE_X[0], G.PLATE_Y[0], G.PLATE_X[1], G.PLATE_Y[1]))
                     for x, y in G.RODS])
    p = p.difference(box(G.PLATE_X[0] - 1, cy[0] - 0.3, cx[1] + 0.3, cy[1] + 0.3))   # servo passes (open to the rear)
    for (x, y) in G.RODS:
        p = p.difference(hole(x, y, G.ROD_D + 0.3))
    for (x, y), d in zip(G.STANDOFFS, G.STANDOFF_D):
        p = p.difference(hole(x, y, d))
    return p


def ledge():
    """L-plate in (y, z): stands in a slot of the upper plate; the lift pin pushes up under its top."""
    zt = G.PLATE_Z0                     # tab goes through the 3 mm upper plate
    y0, y1 = G.LEDGE_Y
    p0, p1 = G.LEDGE_POST_Y
    pts = [(p0, zt), (p1, zt), (p1, G.LEDGE_Z0 + G.LEDGE_T), (y0, G.LEDGE_Z0 + G.LEDGE_T), (y0, G.LEDGE_Z0),
           (p0, G.LEDGE_Z0)]
    return Polygon(pts)


# ---------------------------------------------------------------- fixed frame
def holder():
    """Lift-servo holder (x, z) in the servo's tab plane; goes round the servo on the -x side."""
    cz = G.LIFT_CASE_Z
    parts = [box(G.HOLDER_X[0], 15.5, G.HOLDER_X[1], G.HOLDER_BAR_Z[1]),                  # under the servo
             box(G.HOLDER_SPINE_X[0], G.HOLDER_BAR_Z[0], G.HOLDER_X[1], G.HOLDER_BAR_Z[1]),
             box(G.HOLDER_SPINE_X[0], G.HOLDER_BAR_Z[0], G.HOLDER_SPINE_X[1], G.HOLDER_TOP_Z),
             box(G.HOLDER_TOP_X[0], cz[1] + 0.4, G.HOLDER_TOP_X[1], G.HOLDER_TOP_Z),
             box(G.HOLDER_TAB_TOP_X[0], G.HOLDER_TOP_Z - 0.01, G.HOLDER_TAB_TOP_X[1], G.HOLDER_TOP_Z + T)]   # tab into the bridge
                                                                                          # (v4.3d: wider, over the tab hole)
    for (x0, x1) in G.HOLDER_TABS_X:
        parts.append(box(x0, 12.5, x1, 15.51))                                           # tabs into the base deck
    p = unary_union(parts)
    sx = G.LIFT_SHAFT[0]
    for z in G.LIFT_TAB_HOLES_Z:                                    # v4.3d: SG90 tab holes as U-slots open into the
        zc = G.LIFT_CASE_Z[0] if z < G.LIFT_CASE_Z[0] else G.LIFT_CASE_Z[1]   # servo cut-out (no 1 mm web to snap)
        p = p.difference(hole(sx, z, 2.2).union(box(sx - 1.1, min(z, zc), sx + 1.1, max(z, zc))))
    return p


def bridge():
    """Ties the rod tops; its leg reaches the lift holder, whose top tab sits in a CLOSED slot.
    v4.3c: the leg was 17.99..24.5 with an open-ended notch, leaving 0.9 / 1.4 mm prongs that snap in 3 mm acrylic.
    Now the leg is wider and goes BRIDGE_END past the holder, so every wall round the slot is >= 3 mm."""
    hy0, hy1 = G.HOLDER_Y
    sx0, sx1 = G.HOLDER_TAB_TOP_X[0] - 0.1, G.HOLDER_TAB_TOP_X[1] + 0.1   # slot for the holder tab
    lx0, lx1 = sx0 - G.BRIDGE_WALL, sx1 + G.BRIDGE_WALL                   # leg: >= 3 mm each side of the slot
    p = unary_union([box(9.5 + G.DX, -22.5, 18.5 + G.DX, 22.5), box(lx0, hy0 - 0.1 - G.BRIDGE_WALL, lx1, -22.5),      # v4.3d: bar 9 wide,
                     box(lx0, -22.5 - 0.01, 18.5 + G.DX, -22.5 + 3.0)])                             # 3 mm round the rods                 # fillet strip joining leg and bar
    for (x, y) in G.RODS:
        p = p.difference(hole(x, y, G.ROD_D))
    return p.difference(box(sx0, hy0 - 0.1, sx1, hy1 + 0.1))


def stop_ring(x, y):
    return circle(x, y, 4.6).difference(hole(x, y, G.ROD_D + 0.1))      # v4.3d: OD 9.2 (3 mm wall)


def parts():
    f0, f1 = G.FIN_PLATE_Y
    out = [
        Part("claw_arm_left", 2, "xy", G.GEAR_Z0, arm("left"), "jaw_left", "glue the two together; SG90 horn below"),
        Part("claw_arm_right", 2, "xy", G.GEAR_Z0, arm("right"), "jaw_right", "glue the two together; M3 pivot"),
        Part("claw_fin_left", 1, "xz", f0, fin(), "jaw_left", "glue into the arm slot; rubber pad inside"),
        Part("claw_fin_right", 1, "xz", -f1, fin(), "jaw_right", "same outline as the left fin"),
        Part("claw_carrier_upper", 1, "xy", G.PLATE_Z0, carrier_upper(), "carrier"),
        Part("claw_carrier_lower", 1, "xy", G.LOWER_PLATE_Z[0], carrier_lower(), "carrier"),
        Part("claw_ledge", 2, "yz", G.LEDGE_PLATES_X[0][0], ledge(), "carrier", "2 identical, side by side at x 3.5 and 6.5: glue together"),
        Part("lift_holder", 1, "xz", G.HOLDER_Y[0], holder(), "fixed", "tabs into the base deck slots"),
        Part("lift_bridge", 1, "xy", G.BRIDGE_Z[0], bridge(), "fixed", "rod tops glued in"),
        Part("lift_stop_ring", 2, "xy", G.SOCKET_Z[0], stop_ring(*G.RODS[0]), "fixed", "glued round each rod on the base"),
    ]
    return out


def placed(p, copy=0):
    """Extra placements for parts with qty > 1 that sit in different places: (plane offset, shape)."""
    if p.name == "claw_arm_left" or p.name == "claw_arm_right":
        return p.offset + T * copy, p.shape
    if p.name == "claw_ledge":
        return G.LEDGE_PLATES_X[copy][0], p.shape
    if p.name == "lift_stop_ring":
        return p.offset, stop_ring(*G.RODS[copy])
    return p.offset, p.shape


# ---------------------------------------------------------------- 3-D boxes for the clearance check
def to_prisms(p, h=0.0, jaw_deg=0.0, step=0.5):
    """List of (name, xy polygon, z0, z1) for one part, lifted by h and (jaws) turned by jaw_deg (+ = open)."""
    out = []
    for c in range(p.qty):
        off, shp = placed(p, c)
        if p.plane == "xy":
            pr = [(p.name, shp, off, off + T)]
        else:
            pr = []
            x0, z0, x1, z1 = shp.bounds
            u = x0
            from shapely.geometry import LineString
            while u < x1 - 1e-6:                      # slice the vertical plate into thin columns: z spans at the centre
                u1 = min(u + step, x1)
                cut = shp.intersection(LineString([((u + u1) / 2, z0 - 1), ((u + u1) / 2, z1 + 1)]))
                for g in getattr(cut, "geoms", [cut]):
                    if g.is_empty or g.length == 0:
                        continue
                    b, d = g.bounds[1], g.bounds[3]
                    if p.plane == "xz":
                        pr.append((p.name, box(u, off, u1, off + T), b, d))
                    else:
                        pr.append((p.name, box(off, u, off + T, u1), b, d))
                u = u1
        if p.group != "fixed":
            pr = [(n, g, a + h, b + h) for (n, g, a, b) in pr]
        if p.group.startswith("jaw"):
            side = p.group[4:]
            s = 1 if side == "left" else -1
            pv = G.PIVOTS[side]
            pr = [(n, affinity.rotate(g, -s * jaw_deg, origin=pv), a, b) for (n, g, a, b) in pr]
        out += pr
    return out
