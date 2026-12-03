"""
make_robot_3d.py - GuardianBot v4.6 (merged) full 3-D assembly (CadQuery).

Every acrylic part comes from make_full_acrylic.py (the same outlines as the cut file), extruded 3 mm and put in its
place. The claw is the repo's own v4.3 model (hardware/cad/make_claw_parts.posed_parts, lifted and closed on a piece).
Bought parts (motors, wheels, brackets, boards, sensors, servos, battery, rods) are simple bodies with their real
outside dimensions. Robot frame, mm: origin on the floor under the axle centre, +x forward, +y left, +z up.

Outputs (folder of this script, sub-folder 3d/):
  GuardianBot_v4.6_assembly.step   colour STEP assembly, every part named (open in FreeCAD / Fusion / Onshape)
  GuardianBot_v4.6.glb             the same for the web viewer / Windows 3D Viewer / Blender
  render_*.png                     iso, front, side, top views
  interference.txt                 every pair of solids that overlaps by more than 1 mm^3
Run:  python make_robot_3d.py      (pip install cadquery trimesh shapely ezdxf matplotlib)
"""
import math
import os
import sys

import cadquery as cq
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Trsf


def xform(shape, A, B, N, O):
    """Rigid transform: local x -> A, y -> B, z -> N, origin -> O (A, B, N orthonormal, right-handed)."""
    t = gp_Trsf()
    t.SetValues(A[0], B[0], N[0], O[0], A[1], B[1], N[1], O[1], A[2], B[2], N[2], O[2])
    return cq.Shape.cast(BRepBuilderAPI_Transform(shape.wrapped, t, True).Shape())

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("REPO_HW", os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import make_full_acrylic as M  # noqa: E402

sys.path.insert(0, os.path.join(os.environ["REPO_HW"], "cad"))
import make_claw_parts as CP  # noqa: E402
import claw_geometry as CG  # noqa: E402

OUT = os.path.join(HERE, "3d")
T = M.T
BT, MU, TU = M.BASE_TOP, M.MID_UNDER, M.TOP_UNDER          # 16.5, 71.0, 106.0
TT = TU + T                                                # top-deck top surface 109
CLAW_DZ = BT - 15.5                                        # the claw model has the base top at 15.5

PARTS = []        # (name, cq.Workplane / Shape, "#rrggbb", group)

ACRYLIC = "#cfe8ff"      # clear acrylic (tinted so it shows)
ACRYLIC_D = "#9cc9ef"


def add(name, shape, colour, group):
    PARTS.append((name, shape, colour, group))


# ------------------------------------------------------------------ 2-D part -> 3-D plate
def plate(part, A, B, O, holes=True):
    """Extrude a make_full_acrylic Part (2-D, drawn x/y) 3 mm and map drawn (x, y, w) -> O + x*A + y*B + w*(A x B)."""
    g = part.body
    if holes:
        for x, y, d in part.holes:
            g = g.difference(M.circ(x, y, d))
    geoms = list(g.geoms) if hasattr(g, "geoms") else [g]
    solids = []
    for gg in geoms:
        def wire(ring):
            pts = list(ring.coords)[:-1]
            return cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in pts], close=True)
        face = cq.Face.makeFromWires(wire(gg.exterior), [wire(r) for r in gg.interiors])
        solids.append(cq.Solid.extrudeLinear(face, cq.Vector(0, 0, T)))
    shp = solids[0] if len(solids) == 1 else cq.Compound.makeCompound(solids)
    N = (A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0])
    return cq.Workplane("XY").add(xform(shp, A, B, N, O))


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_z(x, y, r, z0, z1):
    return cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((x, y, z0))


def cyl_y(x, z, r, y0, y1):
    return cq.Workplane("XZ").circle(r).extrude(-(y1 - y0)).translate((x, y0, z))


def framed_box(O, A, B, a0, a1, b0, b1, w0, w1):
    """Box in a local frame (A, B, N = A x B) at origin O."""
    N = (A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0])
    return cq.Workplane("XY").add(xform(box(a0, a1, b0, b1, w0, w1).val(), A, B, N, O))


def hexnut(x, y, z0, t=2.4):
    return cq.Workplane("XY").polygon(6, 5.5 / 0.866).extrude(t).translate((x, y, z0))


# =================================================================== acrylic
def acrylic():
    Z = (0, 0, 1)
    add("deck_base", plate(M.base_deck(), (1, 0, 0), (0, 1, 0), (0, 0, BT - T)), ACRYLIC_D, "acrylic")
    add("deck_mid", plate(M.mid_deck(), (1, 0, 0), (0, 1, 0), (0, 0, MU)), ACRYLIC_D, "acrylic")
    add("deck_top", plate(M.top_deck(), (1, 0, 0), (0, 1, 0), (0, 0, TU)), ACRYLIC_D, "acrylic")
    up = {}
    for name, (x, y, z, a) in M.TOF.items():
        if name in M.HAND:                                        # v4.6: hand-drawn stand, board screwed on its front
            H = (math.cos(a), math.sin(a), 0)
            L = (-math.sin(a), math.cos(a), 0)
            sg = M.PIN_S.get(name, 1)
            st = M.hand_stand(z - BT, "S40", 1, "")
            A = (-sg * L[0], -sg * L[1], 0)                       # stand x -> lateral -(x - 3.234) * s
            u0 = M.UP_U[0] if sg > 0 else M.UP_U[1]               # plate thickness runs along A x Z = -s H
            O = (x - u0 * H[0] + M.HS_HOLE_X * sg * L[0], y - u0 * H[1] + M.HS_HOLE_X * sg * L[1], BT - M.HS_TAB_H)
            add("tof_stand_" + name, plate(st, A, Z, O), ACRYLIC, "acrylic")
            add("VL53L0X_" + name, framed_box((x - 2.5 * H[0], y - 2.5 * H[1], BT), L, Z, -M.TOF_W / 2, M.TOF_W / 2,
                                              z - BT - M.TOF_H / 2, z - BT + M.TOF_H / 2, 0, 1.6), "#6a3d9a", "sensors")
            add("VL53L0X_chip_" + name, framed_box((x - 0.9 * H[0], y - 0.9 * H[1], BT), L, Z, -2.5, 2.5, z - BT - 1.5, z - BT + 1.5, 0, 0.9),
                "#111111", "sensors")
            pb = (x - M.UP_U[0] * H[0], y - M.UP_U[0] * H[1], BT)
            la, lb = sorted((-5.0 * sg, -5.0 * sg + 2.55 * sg))
            zc = z - BT
            add("VL53L0X_header_" + name, framed_box(pb, L, Z, la, lb, zc - 7.62, zc + 7.62, -3.0, 0), "#111111", "sensors")
            add("Dupont_" + name, framed_box(pb, L, Z, la - 0.05, lb + 0.05, zc - 7.7, zc + 7.7, -17.0, -3.0), "#202020", "wiring")
            for dz in (-10.0, 10.0):                              # M3 x 8 screws: pan head in front, nut behind
                add("tof_screw_%s_%+d" % (name, dz), framed_box((x - 0.9 * H[0], y - 0.9 * H[1], BT), L, Z, -2.75, 2.75,
                                                               zc + dz - 2.75, zc + dz + 2.75, 0.0, 1.8), "#777777", "hardware")
                add("tof_nut_%s_%+d" % (name, dz), framed_box((x - M.UP_U[1] * H[0], y - M.UP_U[1] * H[1], BT), L, Z, -2.75, 2.75,
                                                             zc + dz - 2.75, zc + dz + 2.75, -2.4, 0.0), "#777777", "hardware")
            continue
        land = name in M.LAND
        if (z, land) not in up:
            up[(z, land)] = M.tof_upright_land(z, "P58", 1) if land else M.tof_upright(z, "P40", 1)
        p, h = up[(z, land)]
        H = (math.cos(a), math.sin(a), 0)
        L = (-math.sin(a), math.cos(a), 0)
        sg = M.PIN_S.get(name, 1)
        if land or sg > 0:
            O = (x - M.UP_U[1] * H[0], y - M.UP_U[1] * H[1], BT)
            add("tof_upright_" + name, plate(p, L, Z, O), ACRYLIC, "acrylic")
        else:                                                     # v4.5c: the same upright flipped over (mirror)
            O = (x - M.UP_U[0] * H[0], y - M.UP_U[0] * H[1], BT)
            add("tof_upright_" + name, plate(p, (-L[0], -L[1], 0), Z, O), ACRYLIC, "acrylic")
        g = M.tof_gusset(h, "G", 1)
        go = M.GUS_OFF.get(name, 0.0) - 1.5                       # v4.5b: fl / fr gussets sit 4.5 mm to the side
        O2 = (x - M.UP_U[1] * H[0] + go * L[0], y - M.UP_U[1] * H[1] + go * L[1], BT)
        add("tof_gusset_" + name, plate(g, (-H[0], -H[1], 0), Z, O2), ACRYLIC, "acrylic")
        # sensor board on the upright's front face (u 0 .. 2.5)
        bw, bh = (M.TOF_H, M.TOF_W) if land else (M.TOF_W, M.TOF_H)   # v4.5c: front three lie sideways
        add("VL53L0X_" + name, framed_box((x - 2.5 * H[0], y - 2.5 * H[1], BT), L, Z, -bw / 2, bw / 2,
                                          h - bh, h, 0, 1.6), "#6a3d9a", "sensors")
        zc = h - bh / 2                                           # v4.5c: sensor at the board centre
        add("VL53L0X_chip_" + name, framed_box((x - 0.9 * H[0], y - 0.9 * H[1], BT), L, Z, -2.5, 2.5, zc - 1.5, zc + 1.5, 0, 0.9),
            "#111111", "sensors")
        # v4.5c: header strip on the back of the pin edge + 6 Dupont housings (14 mm) pointing into the robot
        pb = (x - M.UP_U[0] * H[0], y - M.UP_U[0] * H[1], BT)   # frame A = L, B = Z, N = H: w < 0 is behind the board
        if land:                                                  # strip along the bottom edge, through the window
            zb = h - bh
            add("VL53L0X_header_" + name, framed_box(pb, L, Z, -7.62, 7.62, zb, zb + 2.55, -2.5, 0), "#111111", "sensors")
            add("Dupont_" + name, framed_box(pb, L, Z, -7.7, 7.7, zb, zb + 2.6, -16.5, -2.5), "#202020", "wiring")
        else:                                                     # strip up one long edge, beside the narrow upright
            la, lb = sorted((-5.0 * sg, -5.0 * sg + 2.55 * sg))
            add("VL53L0X_header_" + name, framed_box(pb, L, Z, la, lb, zc - 7.62, zc + 7.62, -2.5, 0), "#111111", "sensors")
            add("Dupont_" + name, framed_box(pb, L, Z, la - 0.05, lb + 0.05, zc - 7.7, zc + 7.7, -16.5, -2.5), "#202020", "wiring")
    for name, (x, y, a) in M.US.items():
        H = (math.cos(a), math.sin(a), 0)
        L = (-math.sin(a), math.cos(a), 0)
        R = math.hypot(x, y)
        O = ((R - M.US_PLATE_U[1]) * H[0], (R - M.US_PLATE_U[1]) * H[1], TU)
        add("sonar_hanger_" + name, plate(M.us_hanger(), L, Z, O), ACRYLIC, "acrylic")
        # HC-SR04: PCB behind the plate, cans out through the holes
        ob = ((R - M.US_PLATE_U[1] - 1.6) * H[0], (R - M.US_PLATE_U[1] - 1.6) * H[1], TU)
        add("HC-SR04_" + name, framed_box(ob, L, Z, -22.5, 22.5, -M.US_DROP - 10, -M.US_DROP + 10, 0, 1.6), "#1f4fa0", "sensors")
        for k in (-1, 1):
            c = (ob[0] + 1.6 * H[0] + k * 13 * L[0], ob[1] + 1.6 * H[1] + k * 13 * L[1], TU - M.US_DROP)
            can = cq.Workplane("XY").circle(8.0).extrude(12.0).val()
            ang = math.degrees(a)
            can = can.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
            add("HC-SR04_can_%s_%d" % (name, k), cq.Workplane("XY").add(can.translate(cq.Vector(*c))), "#bbbbbb", "sensors")
        # v4.5c: its 4 pins (bottom edge, centre) bent 90 deg into the robot; plugs lie flat behind the PCB
        zp = TU - M.US_DROP - 10.0 + 1.5                         # pins 1.5 mm above the PCB bottom edge
        add("Dupont_" + name, framed_box(ob, L, Z, -5.1, 5.1, zp - 1.3 - TU, zp + 1.3 - TU, -19.0 - 5.0, -1.0), "#202020", "wiring")
    # v4.6: back ToF: hand-style hanger from the top deck, board upright on its rear face, through the mid-deck notch
    bs = M.BACK_S
    sbk = M.back_tof_hanger()
    yb, zb = M.TOF_BACK[1], M.TOF_BACK[2]
    # stand x -> lateral l = -(x - 3.234) * s; heading pi: L = (0, -1) -> y = -l; stand y -> down from the deck
    add("back_tof_hanger", plate(sbk, (0, bs, 0), (0, 0, -1), (M.BT_X[0], yb - M.HS_HOLE_X * bs, TU + M.HS_TAB_H)), ACRYLIC, "acrylic")
    add("VL53L0X_back", box(-66.0, -64.4, yb - M.TOF_W / 2, yb + M.TOF_W / 2, zb - M.TOF_H / 2, zb + M.TOF_H / 2), "#6a3d9a", "sensors")
    add("VL53L0X_back_chip", box(-66.9, -66.0, yb - 2.5, yb + 2.5, zb - 1.5, zb + 1.5), "#111111", "sensors")
    ya, yb2 = sorted((yb + 5.0 * bs, yb + 5.0 * bs - 2.55 * bs))
    add("VL53L0X_back_header", box(-63.5, -60.5, ya, yb2, zb - 7.62, zb + 7.62), "#111111", "sensors")
    add("Dupont_back", box(-60.5, -46.5, ya - 0.05, yb2 + 0.05, zb - 7.7, zb + 7.7), "#202020", "wiring")
    # camera mast, foot, rib, tilt arm, camera plate
    add("mast_plate", plate(M.mast_plate(), (1, 0, 0), Z, (M.CAM_X, M.Y_TAB, TT)), ACRYLIC, "acrylic")
    add("mast_foot", plate(M.mast_foot(), (1, 0, 0), (0, 1, 0), (M.CAM_X, 0, TT)), ACRYLIC, "acrylic")
    add("mast_rib", plate(M.mast_rib(), (0, 1, 0), Z, (M.CAM_X + M.MAST_X0, M.Y_TAB - 1.5, TT)), ACRYLIC, "acrylic")
    add("tilt_arm", plate(M.tilt_arm(), (1, 0, 0), Z, (M.CAM_X, M.Y_HORN + T, TT)), ACRYLIC, "acrylic")
    th = M.CAM_PITCH
    V = (math.sin(th), 0, math.cos(th))
    xm, zm = M.plate_frame_pt(-3.0, 0.0)
    add("camera_plate", plate(M.camera_plate(), (0, 1, 0), V, (M.CAM_X + xm, 0, TT + zm)), ACRYLIC, "acrylic")
    xf, zf = M.plate_frame_pt(0.0, 0.0)
    of = (M.CAM_X + xf, 0, TT + zf)
    add("OV7670_board", framed_box(of, (0, 1, 0), V, -17, 17, -17, 17, 0, 1.6), "#1a1a1a", "electronics")
    add("OV7670_lens", framed_box(of, (0, 1, 0), V, -7, 7, -7, 7, 1.6, 17.6), "#333333", "electronics")
    # v4.6: camera UPRIGHT on the hand-drawn plate; its 2 x 9 header goes back through the plate window and is a
    #       RIGHT-ANGLE header (or the pins bent up): the Dupont plugs stand UP behind the plate. Straight-back plugs
    #       hit the mast plate and the tilt SG90 at every tilt angle; upright plugs are clear from -29 to +2 deg.
    v0, v1 = M.CAMH_HDR_V
    add("OV7670_header", framed_box(of, (0, 1, 0), V, -11.45, 11.45, v0, v1, -5.6, 0), "#111111", "electronics")
    add("Dupont_OV7670", framed_box(of, (0, 1, 0), V, -11.5, 11.5, v1, v1 + 20.0, -8.4, -3.0), "#202020", "wiring")
    # SG90 tilt servo (case in the mast window, tabs on the plate's +y face, shaft along +y)
    zc = (M.Z_TOP + M.Z_BOT) / 2
    add("SG90_tilt", box(M.CAM_X + M.PX - M.SG_W / 2, M.CAM_X + M.PX + M.SG_W / 2, M.SG_Y0, M.SG_Y0 + 22.7,
                         TT + M.Z_BOT, TT + M.Z_TOP), "#1f77b4", "servos")
    add("SG90_tilt_tabs", box(M.CAM_X + M.PX - M.SG_W / 2, M.CAM_X + M.PX + M.SG_W / 2, M.Y_TAB, M.Y_TAB + 2.5,
                              TT + zc - 16.1, TT + zc + 16.1), "#1f77b4", "servos")
    add("SG90_tilt_horn", cyl_y(M.CAM_X + M.PX, TT + M.PZ, 3.5, M.SG_Y0 + 22.7, M.Y_HORN), "#eeeeee", "servos")
    for i, (cx, cz) in enumerate(M.PINS):
        add("stop_pin_%d" % i, cyl_y(M.CAM_X + cx, TT + cz, M.PIN_R, M.Y_TAB - T - 2.5, M.Y_TAB + 16), "#888888", "hardware")
    # v4.6: 3S pack UNDER the top deck, clamped between a velcro pad (deck) and a 3 mm foam pad (on the Mega)
    bx0, bx1 = M.BAT_X0, M.BAT_X0 + M.BAT[0]
    by0, by1 = M.BAT_Y0, M.BAT_Y0 + M.BAT[1]
    add("LiPo_3S_110x35x25", box(bx0, bx1, by0, by1, M.BAT_Z0, M.BAT_Z1), "#203a8f", "power")
    add("velcro_pad", box(bx0 + 10, bx1 - 10, by0 + 5, by1 - 5, M.BAT_Z1, TU), "#444444", "hardware")
    add("foam_pad", box(bx0 + 5, bx1 - 5, by0 + 2, by1 - 2, 88.2, M.BAT_Z0), "#d0d0d0", "hardware")   # 3 mm foam on the Mega


# =================================================================== drive, base underside, power
def tcs_parts(c=None, rot=None):
    """Floor TCS3200 (GY-31, 33.5 sq, 2 rows of 4 pins up, 2 x M3 on a diagonal) with its spacers, screws, nuts and
    Dupont plugs, at M.TCS_C turned by M.TCS_ROT (built in the board frame, then placed)."""
    c = M.TCS_C if c is None else c
    rot = M.TCS_ROT if rot is None else rot
    loc = [("TCS3200_floor", box(-16.75, 16.75, -16.75, 16.75, 9.4, 11.0), "#1f4fa0", "sensors"),
           ("TCS3200_floor_lens", cyl_z(0, 0, 3.0, 7.9, 9.4), "#222222", "sensors")]
    for k, su in enumerate((-1, 1)):
        rx = su * M.TCS_ROW_U
        loc.append(("TCS_header_%d" % k, box(rx - 1.27, rx + 1.27, -5.08, 5.08, 11.0, BT - T), "#111111", "sensors"))
        loc.append(("Dupont_TCS_%d" % k, box(rx - 1.3, rx + 1.3, -5.1, 5.1, BT - T, BT - T + 6.0 + 14.0 + 5.0), "#202020", "wiring"))
    for k, (u, v) in enumerate(M.TCS_HOLES_UV):
        loc.append(("TCS_spacer_%d" % k, cyl_z(u, v, 4.8, 11.0, BT - T), "#c8a040", "hardware"))     # W acrylic washers (OD 9.6)
        # v4.5d: M3 x 12 COUNTERSUNK screw from the top, flush with the base (the claw carrier comes down over it),
        # nut under the board
        loc.append(("TCS_nut_%d" % k, cyl_z(u, v, 3.2, 7.0, 9.4), "#777777", "hardware"))
        loc.append(("TCS_cskhead_%d" % k, cyl_z(u, v, 3.0, BT - 1.7, BT), "#777777", "hardware"))
    return [(n, sh.rotate((0, 0, 0), (0, 0, 1), rot).translate((c[0], c[1], 0)), col, g) for n, sh, col, g in loc]


def drive():
    for s in (1, -1):
        side = "L" if s > 0 else "R"
        y_face = s * M.GEARBOX_FACE_Y
        # N20: gearbox 9 mm + motor 15 mm + encoder 5 mm, 12 wide (x) x 10 high (z), shaft 5 mm above the base
        zc = BT + M.SHAFT_ABOVE_BASE
        g0, g1 = sorted((y_face, y_face - s * 9.0))
        add("N20_gearbox_" + side, box(-6, 6, g0, g1, BT, BT + 10), "#c0c0c0", "drive")
        m0, m1 = sorted((y_face - s * 9.0, y_face - s * 24.0))
        add("N20_motor_" + side, box(-6, 6, m0, m1, BT, BT + 10).edges("|Y").fillet(2.5), "#d4d4d4", "drive")
        e0, e1 = sorted((y_face - s * 24.0, y_face - s * 29.5))
        add("N20_encoder_" + side, box(-7, 7, e0, e1, BT, BT + 13), "#2a7a2a", "drive")
        add("N20_shaft_" + side, cyl_y(0, zc, 1.5, *sorted((y_face, y_face + s * 10.0))), "#888888", "drive")
        # Pololu bracket around the gearbox (holes 18 mm apart, at the U-slots)
        b0, b1 = sorted((y_face - s * 0.5, y_face - s * 9.5))
        brk = box(-7, 7, b0, b1, BT, BT + 11).cut(box(-6.05, 6.05, b0 - 1, b1 + 1, BT - 1, BT + 10.05))
        brk = brk.union(box(-11.5, -7, b0, b1, BT, BT + 2.5)).union(box(7, 11.5, b0, b1, BT, BT + 2.5))
        for x in (-9.0, 9.0):
            brk = brk.cut(cyl_z(x, (b0 + b1) / 2, 1.1, BT - 1, BT + 4))
        add("bracket_" + side, brk, "#222222", "drive")
        for x in (-9.0, 9.0):
            add("bracket_screw_%s_%+d" % (side, int(x)), cyl_z(x, (b0 + b1) / 2, 1.0, BT - T - 1.5, BT + 2.5), "#777777", "hardware")
        # 43 x 18 wheel, inner face 2 mm outside the notch edge
        w0, w1 = sorted((s * (M.TRACK_HALF - M.WHEEL_W / 2), s * (M.TRACK_HALF + M.WHEEL_W / 2)))
        tyre = cyl_y(0, zc, M.WHEEL_R, w0, w1).cut(cyl_y(0, zc, M.WHEEL_R - 4, w0 - 1, w1 + 1))
        add("wheel_tyre_" + side, tyre, "#1a1a1a", "drive")
        add("wheel_hub_" + side, cyl_y(0, zc, M.WHEEL_R - 4, w0 + 1, w1 - 1), "#f0f0f0", "drive")
    # ball caster under the front (ball touches the floor; spacers fill to the base underside)
    add("caster_ball", cq.Workplane("XY").sphere(6.35).translate((60, 0, 6.35)), "#b0b0b0", "drive")
    # 13.5 mm from the floor to the base underside: caster housing (shown 9..10.5) + one 3 mm CS spacer
    add("caster_housing", box(53, 67, -12, 12, 9.0, BT - T).cut(cq.Workplane("XY").sphere(6.6).translate((60, 0, 6.35))),
        "#333333", "drive")                                   # 13.5 mm floor -> base underside; CS spacers if yours is lower
    # QTR-8RC under the base, floor TCS3200 under the base, washers
    add("QTR-8RC", box(45 - 6.35, 45 + 6.35, -37.5, 37.5, 5.0, 6.6), "#1a1a1a", "sensors")
    for k in range(8):
        add("QTR_sensor_%d" % k, box(45 - 2, 45 + 2, -33.3 + k * 9.525 - 1.5, -33.3 + k * 9.525 + 1.5, 3.8, 5.0), "#444444", "sensors")
    for n, shp, col, grp in tcs_parts():
        add(n, shp, col, grp)
    for s in (1, -1):                                      # QTR-8RC: M2 hex standoffs (base underside .. board) + nuts
        add("QTR_spacer_%+d" % s, cyl_z(45.0, s * 34.925, 2.3, 6.6, BT - T), "#c8a040", "hardware")
        add("QTR_nut_%+d" % s, cyl_z(45.0, s * 34.925, 2.5, BT, BT + 1.6), "#777777", "hardware")
    # v4.5c Dupont plugs (2.54 x 2.54 x 14 housings on 6 mm pins, + 5 mm of wire before it bends):
    #   QTR-8RC straight 11-pin header on its rear long edge, plugs up through the base slot
    qx = M.QTR_ROW_X
    add("QTR_header", box(qx - 1.27, qx + 1.27, -13.97, 13.97, 6.6, 9.1), "#111111", "sensors")
    add("Dupont_QTR", box(qx - 1.3, qx + 1.3, -14.0, 14.0, 9.1, 9.1 + 6.0 + 14.0 + 5.0), "#202020", "wiring")
    # v4.5: no front TCS3200, no 7.4 V motor buck (the VNH5019s run from the 3S directly, on the top deck)


# =================================================================== decks: rods, perfboard, Mega, top deck electronics
def decks():
    for i, (x, y) in enumerate(((60, 30), (60, -30), (M.ROD_R[0], M.ROD_R[1]), (M.ROD_R[0], -M.ROD_R[1]))):
        add("rod_base_mid_%d" % i, cyl_z(x, y, 1.5, BT - T - 3, MU + T + 3), "#999999", "hardware")
        on_perf = abs(x) <= 45 and math.hypot(x, y) <= 70
        for zz in (BT - T - 2.4, BT, MU - 2.4, MU + T + (1.6 if on_perf else 0)):
            add("nut_bm_%d_%d" % (i, int(zz * 10)), hexnut(x, y, zz), "#999999", "hardware")
    for i, (x, y) in enumerate(((40, 50), (40, -50), (-40, 50), (-40, -50))):
        top = TT + 3                                      # v4.6: no tray standoffs, all 4 rods end in a nut
        add("rod_mid_top_%d" % i, cyl_z(x, y, 1.5, MU - 3, top), "#999999", "hardware")
        for zz in (MU - 2.4, MU + T + 1.6, TU - 2.4, TT):
            add("nut_mt_%d_%d" % (i, int(zz * 10)), hexnut(x, y, zz), "#999999", "hardware")
    # perfboard (9 x 15 cm cut to r 70, |x| <= 45) on the mid deck, Mega upside-down 11 mm above it
    perf = cyl_z(0, 0, 70.0, MU + T, MU + T + 1.6).intersect(box(-45, 45, -75, 75, MU, MU + 10))
    for x, y in ((60, 30), (60, -30), (M.ROD_R[0], M.ROD_R[1]), (M.ROD_R[0], -M.ROD_R[1]), (40, 50), (40, -50), (-40, 50), (-40, -50)):
        perf = perf.cut(cyl_z(x, y, 1.6, MU, MU + 10))               # rod holes drilled (electronics_v4.5 README)
    add("perfboard_deck", perf, "#c8a050", "electronics")
    zp = MU + T + 1.6
    add("Arduino_Mega_upside_down", box(-26.67, 26.67, -50.8, 50.8, zp + 11.0, zp + 12.6), "#00607a", "electronics")
    add("Mega_headers", box(-24, 24, -48, 48, zp, zp + 11.0).cut(box(-20, 20, -44, 44, zp - 1, zp + 12)), "#111111", "electronics")
    add("Mega_USB_B", box(-14, -2, 46, 62, zp + 12.6 - 11, zp + 12.6 - 0.1), "#cccccc", "electronics")
    # bucks under the mid deck (5.0 V logic, 5.5 V servos), gyro on the perfboard (v4.5: no DRV8833)
    add("LM2596_5V0", box(26, 47, -4, 39, MU - 14, MU), "#2050c0", "power")   # v4.4b: moved clear of the claw lift bridge
    add("HW-319_5V5", box(39 - 11, 39 + 11, -22 - 8.5, -22 + 8.5, MU - 6, MU), "#2050c0", "power")   # v4.5b: 3 mm forward, clear of the wider lift-bridge leg
    add("GY-50_gyro", box(49 - 8, 49 + 8, -22 - 11, -22 + 11, zp, zp + 3), "#1f4fa0", "electronics")
    # top deck: ESP32-S3 on its 5 x 7 cm carrier, OLED, keypad, LEDs
    cx = M.S3C[0]                                     # v4.5b: carrier 11 mm further back (clears the camera mast)
    add("S3_carrier_5x7", box(cx - 25, cx + 25, -35, 35, TT + 6, TT + 7.6), "#c8a050", "electronics")
    for i, y in enumerate((-M.S3C[1], M.S3C[1])):
        add("S3_carrier_spacer_%d" % i, cyl_z(cx, y, 2.5, TT, TT + 6), "#eeeeee", "hardware")
    add("S3_headers", box(cx - 14, cx + 14, -28, 28, TT + 7.6, TT + 16.1).cut(box(cx - 11, cx + 11, -29, 29, TT + 7, TT + 17)),
        "#111111", "electronics")
    add("ESP32-S3-DevKitC-1", box(cx - 12.75, cx + 12.75, -31.5, 31.5, TT + 16.1, TT + 17.7), "#1a1a1a", "electronics")
    add("ESP32-S3_module", box(cx - 9, cx + 9, -31.5, -6, TT + 17.7, TT + 20.9), "#b8b8b8", "electronics")
    ox0, ox1, oy0, oy1 = M.OLED_BOX                   # v4.5b: OLED at the front right
    add("OLED_128x32", box(ox0, ox1, oy0, oy1, TT + 1, TT + 2.6), "#1a1a1a", "electronics")
    add("OLED_screen", box(ox0 + 5, ox1 - 5, oy0 + 2, oy1 - 2, TT + 2.6, TT + 3.6), "#2a5aff", "electronics")
    add("keypad_1x4", box(-60, -40, -42, -2, TT, TT + 1), "#2a2a2a", "electronics")
    for k in range(4):
        add("key_%d" % (k + 1), cyl_z(-50, -37 + 10 * k, 4, TT + 1, TT + 1.6), "#3a7bd5", "electronics")
    add("LED_blue", cyl_z(-30, 58, 2.5, TT, TT + 8.6), "#2050ff", "electronics")
    add("LED_green", cyl_z(-30, -58, 2.5, TT, TT + 8.6), "#20c040", "electronics")
    # v4.5: two Pololu VNH5019 carriers on 1 mm foam tape
    for k, (x0, y0) in M.VNH.items():
        add("VNH5019_%s_pcb" % k, box(x0, x0 + M.VNH_L, y0, y0 + M.VNH_W, TT + 1.0, TT + 2.6), "#1a7a3a", "electronics")
        add("VNH5019_%s_parts" % k, box(x0 + 3, x0 + M.VNH_L - 3, y0 + 4, y0 + M.VNH_W - 4, TT + 2.6, TT + 1.0 + M.VNH_H),
            "#202020", "electronics")


# =================================================================== v4.5b: wire bundles (checked like solids)
def wires():
    """The main bundles as 5 mm rods where they pass a deck: they must go through their slots and touch nothing."""
    for k, (x, y) in M.VNH_SLOTS.items():                       # VNH5019: motor pair, VIN/GND, 6 logic leads
        add("wires_VNH_%s_down" % k, cyl_z(x, y, 2.5, TU - 12.0, TT + 3.0), "#e0a000", "wires")
    for s_ in (1, -1):                                          # motor + encoder + side ToF up from the base
        add("wires_mid_%s" % ("L" if s_ > 0 else "R"), cyl_z(-52.0, s_ * 36.0, 2.5, BT + 3.0, MU + T + 3.0), "#e0a000", "wires")
    add("wires_battery", cyl_z(M.BAT_X0 - 3.5, M.BAT_Y0 + 30.0, 3.5, MU + T + 3.0, M.BAT_Z0 + 6.0), "#e0a000", "wires")   # v4.6: XT60 lead straight down to the perfboard
    add("wires_S3_down", box(-21.0, -7.0, -3.0, 1.0, TU - 12.0, TT + 5.5), "#e0a000", "wires")
    add("wires_tilt_servo", cyl_z(M.TILT_SLOT[0], M.TILT_SLOT[1], 1.8, TU - 12.0, TT + 3.0), "#e0a000", "wires")
    add("wires_OLED", cyl_z(M.OLED_BOX[0] - 6.0, M.OLED[1], 1.8, TU - 12.0, TT + 1.0), "#e0a000", "wires")


# =================================================================== claw (repo model, lifted + closed on a piece)
def claw():
    for n, s, c in CP.posed_parts(CG.LIFT, 0.0):
        group = "claw" if not n.startswith("piece") else "game piece"
        if n.startswith("piece"):
            c = "#1f60d0"                      # blue cylinder / green cube: drawn as the 50 mm cube in the model
        add("claw_" + n, s.translate((0, 0, CLAW_DZ)), c, group)


# =================================================================== build, check, export
def build():
    PARTS.clear()
    acrylic()
    drive()
    decks()
    wires()
    claw()
    return PARTS


def solid_of(shape):
    return shape.val() if isinstance(shape, cq.Workplane) and len(shape.vals()) == 1 else \
        cq.Compound.makeCompound([v for v in shape.vals()]) if isinstance(shape, cq.Workplane) else shape


INTENDED = [  # overlaps that are real contacts / simplifications, not clashes
    ("N20_", "bracket_"), ("N20_shaft", "wheel_hub"), ("bracket_screw", "bracket_"), ("bracket_screw", "deck_base"),
    ("rod_", "nut_"), ("Mega_headers", "perfboard"),
    ("SG90_tilt", "mast_plate"), ("SG90_tilt_horn", "tilt_arm"), ("stop_pin", "mast_plate"), ("claw_", "claw_"),
    ("S3_headers", "ESP32-S3"), ("S3_carrier_spacer", "S3_carrier"), ("VL53L0X_chip", "VL53L0X_"), ("VL53L0X_header", "Dupont_"), ("VL53L0X_back_header", "Dupont_back"), ("VL53L0X_back_chip", "VL53L0X_back"), ("HC-SR04_can", "HC-SR04_"),
    ("HC-SR04_can", "sonar_hanger"), ("OV7670_lens", "OV7670_board"), ("OV7670_header", "Dupont_OV7670"), ("QTR_header", "Dupont_QTR"), ("TCS_header", "Dupont_TCS"), ("TCS_header", "TCS3200_floor"), ("QTR_header", "QTR-8RC"), ("Dupont_HC", "HC-SR04_"), ("OV7670_lens", "camera_plate"), ("key_", "keypad"),
    ("OLED_screen", "OLED_128x32"), ("TCS3200_floor_lens", "TCS3200_floor"), ("TCS_spacer", "TCS3200_floor"), ("TCS_spacer", "TCS_nut"), ("TCS_nut", "TCS3200_floor"), ("TCS_spacer", "deck_base"), ("TCS_cskhead", "deck_base"), ("QTR_spacer", "QTR-8RC"), ("QTR_spacer", "deck_base"), ("QTR_nut", "deck_base"), ("VNH5019_", "VNH5019_"),
    ("QTR_sensor", "QTR-8RC"), ("caster_ball", "caster_housing"), ("wheel_tyre", "wheel_hub"),
    ("mast_plate", "mast_foot"), ("mast_plate", "mast_rib"), ("tilt_arm", "camera_plate"), ("OV7670_header", "camera_plate"),
    ("SG90_tilt", "SG90_tilt_tabs"), ("Mega_USB_B", "Mega_headers"), ("Mega_USB_B", "Arduino_Mega"),
    ("velcro_pad", "LiPo"), ("velcro_pad", "deck_top"), ("foam_pad", "LiPo"), ("foam_pad", "Arduino_Mega"), ("tof_screw", "VL53L0X"), ("tof_nut", "tof_stand"), ("VL53L0X_header", "tof_stand"), ("tof_stand", "deck_base"), ("back_tof_hanger", "deck_top"), ("VL53L0X_back", "back_tof_hanger"), ("caster_ball", "caster_housing"),
]


def intended(a, b):
    for p, q in INTENDED:
        if (a.startswith(p) and b.startswith(q)) or (a.startswith(q) and b.startswith(p)):
            return True
    return False


def interference(parts):
    items = []
    for n, s, c, g in parts:
        sh = solid_of(s)
        items.append((n, sh, sh.BoundingBox()))
    hits = []
    for i in range(len(items)):
        ni, si, bi = items[i]
        for j in range(i + 1, len(items)):
            nj, sj, bj = items[j]
            if intended(ni, nj):
                continue
            if bi.xmax <= bj.xmin or bj.xmax <= bi.xmin or bi.ymax <= bj.ymin or bj.ymax <= bi.ymin or \
               bi.zmax <= bj.zmin or bj.zmax <= bi.zmin:
                continue
            try:
                v = si.intersect(sj).Volume()
            except Exception:
                continue
            if v > 1.0:
                hits.append((v, ni, nj))
    hits.sort(reverse=True)
    return hits


def export(parts):
    os.makedirs(OUT, exist_ok=True)
    asm = cq.Assembly(name="GuardianBot_v4_6")
    for n, s, c, g in parts:
        asm.add(s, name=n, color=cq.Color(*[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    asm.save(os.path.join(OUT, "GuardianBot_v4.6_assembly.step"))
    # GLB via trimesh (per-part colour, mm -> m so viewers show it at real size)
    import numpy as np
    import trimesh
    scene = trimesh.Scene()
    for n, s, c, g in parts:
        sh = solid_of(s)
        vs, fs = sh.tessellate(0.15, 0.3)
        if not fs:
            continue
        m = trimesh.Trimesh(np.array([(v.x, v.y, v.z) for v in vs]) / 1000.0, np.array(fs), process=False)
        rgba = [int(c[i:i + 2], 16) for i in (1, 3, 5)] + [140 if c in (ACRYLIC, ACRYLIC_D) else 255]
        m.visual.face_colors = np.tile(rgba, (len(fs), 1))
        scene.add_geometry(m, node_name=n, geom_name=n)
    # glTF is +Y up: rotate the robot frame (+Z up) so it stands upright in viewers
    scene.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    scene.export(os.path.join(OUT, "GuardianBot_v4.6.glb"))
    return scene


def render(parts):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    tris, cols = [], []
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    for n, s, c, g in parts:
        vs, fs = solid_of(s).tessellate(0.4, 0.5)
        if not fs:
            continue
        V = np.array([(v.x, v.y, v.z) for v in vs])
        base = np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        for f in fs:
            t = V[list(f)]
            nrm = np.cross(t[1] - t[0], t[2] - t[0])
            ln = np.linalg.norm(nrm)
            k = 0.55 + 0.45 * abs(np.dot(nrm / ln, light)) if ln > 0 else 0.8
            tris.append(t)
            a = 0.35 if c in (ACRYLIC, ACRYLIC_D) else 1.0
            cols.append(list(np.clip(base * k, 0, 1)) + [a])
    tris = np.array(tris)
    views = {"iso": (24, -55), "iso_rear": (24, 125), "front": (0, 0), "side_left": (0, 90), "top": (90, -90)}
    paths = []
    for name, (el, az) in views.items():
        fig = plt.figure(figsize=(9, 9), dpi=130)
        ax = fig.add_subplot(111, projection="3d")
        ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolors="none", linewidths=0))
        ax.set_xlim(-90, 90)
        ax.set_ylim(-90, 90)
        ax.set_zlim(-10, 170)
        ax.set_box_aspect((180, 180, 180))
        ax.view_init(elev=el, azim=az)
        ax.set_proj_type("ortho" if name in ("front", "side_left", "top") else "persp", focal_length=0.6 if name.startswith("iso") else None)
        ax.axis("off")
        ax.set_title("GuardianBot v4.6 - %s" % name.replace("_", " "), fontsize=12)
        fig.tight_layout()
        p = os.path.join(OUT, "render_%s.png" % name)
        fig.savefig(p)
        plt.close(fig)
        paths.append(p)
    return paths


if __name__ == "__main__":
    parts = build()
    print("parts:", len(parts))
    export(parts)
    hits = interference(parts)
    with open(os.path.join(OUT, "interference.txt"), "w") as f:
        f.write("GuardianBot v4.6 - solids that overlap by more than 1 mm^3 (real contacts and fasteners in holes excluded)\n\n")
        for v, a, b in hits:
            f.write("%8.1f mm3   %s  <->  %s\n" % (v, a, b))
        if not hits:
            f.write("none\n")
    print("interference pairs:", len(hits))
    for v, a, b in hits[:40]:
        print("  %8.1f  %s <-> %s" % (v, a, b))
    render(parts)
    print("written to", OUT)
