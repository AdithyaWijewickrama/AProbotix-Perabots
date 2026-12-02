"""
make_guardianbot.py - generates protos/GuardianBot.proto  (v4.5: 3S + 2 x VNH5019 + 12 V N20, one sonar, floor TCS only)

GuardianBot (v4.1 base design): 150 mm round differential-drive robot for PeraBots 2026, built from the
team's own parts (Arduino Mega + ESP32-S3 N16R8 with OV7670, N20 encoder motors, 8 x VL53L0X,
Pololu QTR-8RC, L3G4200D gyro) on a mid deck. v4.3: geared claw (SG90) on a 15 mm lift (SG90).
v4.5: 3S LiPo on a tray above the top deck, 2 x Pololu VNH5019 + 12 V N20 300 rpm, front HC-SR04 only,
floor TCS3200 only (the back sonar and the front TCS3200 were removed), front + back ToF boards sideways.
Every part in the model is a real component from GuardianBot_BOM.md with its
real size and position.  Dimensions come from ../hardware/cad/guardianbot_geometry.py,
the same numbers as hardware/acrylic_v4.5/make_full_acrylic.py.

Frame: origin on the floor under the axle centre, +x forward, +y left, +z up.
Run:  python make_guardianbot.py      (writes protos/GuardianBot.proto)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hardware", "cad"))
from guardianbot_geometry import *          # noqa: E402,F401,F403
import claw_geometry as CG                   # noqa: E402  (v4.3 claw + lift, millimetres)


# ---------------------------------------------------------------- materials
def pbr(c, rough=0.5, metal=0.0, emis=None):
    s = "PBRAppearance { baseColor %.3f %.3f %.3f roughness %.2f metalness %.2f" % (c[0], c[1], c[2], rough, metal)
    if emis:
        s += " emissiveColor %.3f %.3f %.3f" % emis
    return s + " }"

PCB_BLACK = pbr((0.04, 0.05, 0.05), 0.45, 0.1)
PCB_BLUE = pbr((0.05, 0.12, 0.45), 0.45, 0.1)      # Pololu-style carrier
PCB_GREEN = pbr((0.05, 0.30, 0.12), 0.45, 0.1)
CARBON = pbr((0.07, 0.07, 0.075), 0.30, 0.25)
PETG = "IS accentColor"                               # 3-D printed parts
SILVER = pbr((0.78, 0.78, 0.80), 0.25, 0.9)
WHITE_NYLON = pbr((0.92, 0.92, 0.88), 0.6, 0.0)
VERO = pbr((0.72, 0.52, 0.30), 0.6, 0.0)            # vero strip board (brown FR paper)
SG90_BLUE = pbr((0.10, 0.30, 0.75), 0.5, 0.0)       # v4.2: SG90 tilt servo case
RIBBON = pbr((0.55, 0.55, 0.58), 0.7, 0.0)          # grey ribbon cable
BRASS = pbr((0.80, 0.64, 0.25), 0.25, 0.9)
STEEL = pbr((0.85, 0.85, 0.88), 0.08, 0.95)
BLACK_PLASTIC = pbr((0.03, 0.03, 0.03), 0.6, 0.0)
WHITE_PLASTIC = pbr((0.92, 0.92, 0.90), 0.5, 0.0)
SILICONE = pbr((0.02, 0.02, 0.02), 0.95, 0.0)
CHIP = pbr((0.02, 0.02, 0.02), 0.35, 0.1)
GOLD = pbr((0.85, 0.68, 0.25), 0.2, 0.9)
LIPO = pbr((0.10, 0.20, 0.55), 0.35, 0.2)
TPU = pbr((0.15, 0.15, 0.15), 0.9, 0.0)
GLASS = pbr((0.05, 0.08, 0.12), 0.05, 0.6)
SERVO_BLUE = pbr((0.10, 0.22, 0.55), 0.5, 0.0)


def accent(rough=0.55):
    return "PBRAppearance { baseColor IS accentColor roughness %.2f metalness 0 }" % rough


def v3(v):
    return "%.5f %.5f %.5f" % v


def pose(t, children, rot=None):
    r = (" rotation %s" % rot) if rot else ""
    return "Pose { translation %s%s children [ %s ] }" % (v3(t), r, " ".join(children))


def shape(app, geom):
    return "Shape { appearance %s geometry %s }" % (app, geom)


def box(t, size, app, rot=None):
    return pose(t, [shape(app, "Box { size %s }" % v3(size))], rot)


def cyl(t, r, h, app, rot=None):
    return pose(t, [shape(app, "Cylinder { radius %.5f height %.5f }" % (r, h))], rot)


def sph(t, r, app):
    return pose(t, [shape(app, "Sphere { radius %.5f subdivision 2 }" % r)])


ROT_Y_AXIS = "1 0 0 1.5708"       # cylinder axis -> y
ROT_X_AXIS = "0 1 0 1.5708"       # cylinder axis -> x




# ------------------------------------------------------------------ sensors
ACRYLIC = "PBRAppearance { baseColor 0.85 0.92 0.95 roughness 0.05 metalness 0 transparency 0.45 }"
ACRYLIC_BLACK = pbr((0.02, 0.02, 0.025), 0.15, 0.0)
SHARP_GREY = pbr((0.12, 0.12, 0.13), 0.7, 0.0)
MEGA_BLUE = pbr((0.0, 0.32, 0.55), 0.4, 0.1)
L298_RED = pbr((0.70, 0.05, 0.05), 0.45, 0.1)
HEATSINK = pbr((0.10, 0.10, 0.11), 0.35, 0.6)
TERMINAL_BLUE = pbr((0.05, 0.25, 0.75), 0.5, 0.0)
SERVO_BLACK = pbr((0.05, 0.05, 0.05), 0.5, 0.0)
YELLOW = pbr((0.95, 0.8, 0.1), 0.5, 0.0)


def vl53l0x(name, x, y, z, a):
    """VL53L0/1XV2 time-of-flight board (25 x 10 mm, sensor at the centre), window at (x, y, z).
    Side boards stand upright; v4.5c: the front three and the back one lie sideways (TOF_SIDEWAYS)."""
    t, w, h = TOF_BOARD
    if name in TOF_SIDEWAYS:                                       # long edge horizontal, header row along the bottom
        w, h = h, w
        hdr = box((-t - 0.0013, 0, -h / 2 + 0.00127), (0.0026, 0.0152, 0.0025), BLACK_PLASTIC)
    else:                                                          # upright: header row along one long (vertical) edge
        hdr = box((-t - 0.0013, w / 2 - 0.00127, 0), (0.0026, 0.0025, 0.0152), BLACK_PLASTIC)
    vis = [box((-t / 2, 0, 0), (t, w, h), PCB_BLUE), hdr,          # 6-pin Dupont header (plugs point backwards)
           box((0.0004, 0, 0), (0.0012, 0.0045, 0.0025), BLACK_PLASTIC)]
    return """DistanceSensor {
      translation %s
      rotation 0 0 1 %.5f
      name "%s"
      # VL53L0X time-of-flight: 30-1200 mm, narrow beam, ~3 %% noise. Reads 1200 when nothing is in range.
      lookupTable [ 0 30 0, 0.03 30 0.01, 1.20 1200 0.03, 1.21 1200 0 ]
      children [ %s ]
    }""" % (v3((x, y, z)), a, name, " ".join(vis))


def hcsr04(name, x, y, z, a):
    """HC-SR04: transducer faces at (x, y, z); PCB 12 mm behind."""
    t, w, h = US_PCB
    vis = [box((-0.0128, 0, 0), (t, w, h), PCB_BLUE)]
    for s in (1, -1):
        vis.append(cyl((-0.0060, s * 0.013, 0), 0.0080, 0.0120, SILVER, ROT_X_AXIS))
        vis.append(cyl((0.0001, s * 0.013, 0), 0.0068, 0.0004, pbr((0.25, 0.25, 0.25), 0.9, 0.0), ROT_X_AXIS))
    vis.append(box((-0.0145, 0, -0.0105), (0.0025, 0.010, 0.0025), BLACK_PLASTIC))
    vis.append(box((-0.0115, 0, 0.0075), (0.002, 0.008, 0.0035), SILVER))
    return """DistanceSensor {
      translation %s
      rotation 0 0 1 %.5f
      name "%s"
      # HC-SR04: 2-250 cm usable, ~15 deg cone (5 rays), +-3 mm. Returns 2500 when no echo.
      type "sonar"
      numberOfRays 5
      aperture 0.30
      lookupTable [ 0 20 0, 0.02 20 0.01, 2.50 2500 0.004 ]
      children [ %s ]
    }""" % (v3((x, y, z)), a, name, " ".join(vis))


def tcs3200(name, xyz, rot, note):
    """GY-31 TCS3200 colour sensor, modelled as a 4x4 camera with a short near plane."""
    return """Camera {
      translation %s
      rotation %s
      name "%s"
      # %s
      fieldOfView 0.9
      width 4
      height 4
      near 0.002
      children [ %s %s %s ]
    }""" % (v3(xyz), rot, name, note,
            box((-0.004, 0, 0), (0.0016, 0.028, 0.028), PCB_BLUE),
            box((-0.002, 0, 0), (0.003, 0.012, 0.012), BLACK_PLASTIC),
            " ".join(sph((-0.0025, 0.009 * sx, 0.009 * sy), 0.0018, pbr((1, 1, 0.95), 0.3, 0, (0.7, 0.7, 0.6)))
                     for sx in (1, -1) for sy in (1, -1)))


def prism(poly, z0, z1):
    n = len(poly)
    pts = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    faces = [list(range(n, 2 * n))]
    faces.append(list(reversed(range(n))))
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    coords = ", ".join(v3(p) for p in pts)
    idx = " ".join(" ".join(map(str, f)) + " -1" for f in faces)
    return "IndexedFaceSet { coord Coordinate { point [ %s ] } coordIndex [ %s ] creaseAngle 0.6 }" % (coords, idx)


def ground_sensor(i):
    y = (i - (LINE_N - 1) / 2) * LINE_PITCH
    return """DistanceSensor {
      translation %s
      rotation 0 1 0 1.5708
      name "gs%d"
      type "infra-red"
      # Pololu QTR-8RC channel (shown as 0..1023: high on white, low on the 20 mm black line)
      lookupTable [ 0 1023 0.01, 0.020 0 0.01 ]
      children [ %s ]
    }""" % (v3((LINE_X, y, LINE_SENSOR_Z)), i,
            box((0, 0, 0.0005), (0.0058, 0.010, 0.0035), BLACK_PLASTIC))


# -------------------------------------------------------------- drivetrain
ENC_RES = 2 * math.pi / (7 * 2 * 100)      # N20 hall encoder: 7 pulses/motor rev, x2 edges, ~1:100 gearbox


def wheel(side):
    s = 1 if side == "left" else -1
    y = s * TRACK_HALF
    spokes = " ".join(
        cyl((0.012 * math.cos(k * 1.2566), 0.012 * math.sin(k * 1.2566), 0), 0.0035, WHEEL_W * 0.6, BLACK_PLASTIC)
        for k in range(5))
    return """HingeJoint {
      jointParameters HingeJointParameters { axis 0 1 0 anchor %s }
      device [
        RotationalMotor {
          name "%s_wheel_motor"
          # v4.5: N20 12 V ~300 rpm encoder gear motor on 3S through a Pololu VNH5019
          maxVelocity 31
          maxTorque 0.12
        }
        PositionSensor {
          name "%s_wheel_sensor"
          # 7 PPR hall encoder x 2 edges x 100:1 = 1400 counts / wheel rev
          resolution %.6f
        }
      ]
      endPoint Solid {
        translation %s
        rotation 1 0 0 1.5708
        children [
          Shape { appearance %s geometry Cylinder { radius %.4f height %.4f } }
          Shape { appearance %s geometry Cylinder { radius 0.0165 height %.4f } }
          %s
        ]
        name "%s_wheel"
        contactMaterial "tire"
        boundingObject Cylinder { radius %.4f height %.4f }
        physics Physics { density -1 mass 0.016 }
      }
    }""" % (v3((0, y, AXLE_Z)), side, side, ENC_RES, v3((0, y, AXLE_Z)),
            SILICONE, WHEEL_R, WHEEL_W, YELLOW, WHEEL_W + 0.0006, spokes,
            side, WHEEL_R, WHEEL_W)


def n20(s):
    """N20 gear motor + hall encoder, shaft along y, held by a printed clamp on the base."""
    y_out = s * (TRACK_HALF - WHEEL_W / 2 - 0.002)
    gb_c = y_out - s * 0.0045
    can_c = y_out - s * (0.009 + 0.0075)
    enc_c = y_out - s * (0.024 + 0.002)
    return [
        box((0, gb_c, AXLE_Z), (0.012, 0.009, 0.010), SILVER),
        box((0, can_c, AXLE_Z), (0.012, 0.015, 0.010), SILVER),
        box((0, enc_c, AXLE_Z), (0.013, 0.003, 0.013), PCB_GREEN),
        cyl((0, enc_c - s * 0.002, AXLE_Z), 0.0045, 0.002, BLACK_PLASTIC, ROT_Y_AXIS),
        cyl((0, y_out + s * 0.002, AXLE_Z), 0.0015, 0.006, STEEL, ROT_Y_AXIS),
        box((0, (gb_c + can_c) / 2, (BASE_Z1 + AXLE_Z + 0.008) / 2), (0.020, 0.020, AXLE_Z + 0.008 - BASE_Z1), accent()),
    ]


# ------------------------------------------------------------------ v4.3 claw + lift (3 mm acrylic, no printed parts)
MM = 0.001
ACRYLIC_YELLOW = "PBRAppearance { baseColor 0.98 0.80 0.05 roughness 0.12 metalness 0 }"
ACRYLIC_ORANGE = "PBRAppearance { baseColor 0.98 0.45 0.05 roughness 0.12 metalness 0 }"
ACRYLIC_PURPLE = "PBRAppearance { baseColor 0.55 0.35 0.80 roughness 0.12 metalness 0 }"


def _bx(x0, x1, y0, y1, z0, z1, app):
    """Box from mm limits (in the parent frame)."""
    return box(((x0 + x1) / 2 * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM),
               ((x1 - x0) * MM, (y1 - y0) * MM, (z1 - z0) * MM), app)


def _bb(x0, x1, y0, y1, z0, z1):
    return "Pose { translation %s children [ Box { size %s } ] }" % (
        v3(((x0 + x1) / 2 * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM)), v3(((x1 - x0) * MM, (y1 - y0) * MM, (z1 - z0) * MM)))


def claw_jaw(side):
    """One jaw (gear + root + fin + pad) on a hinge at its gear pivot. 0 = pads touching a 50 mm piece;
    + closes (squeeze) and - opens for the LEFT jaw; the right jaw is the mirror (controllers send -pos)."""
    sg = 1 if side == "left" else -1
    px, py = CG.PIVOTS[side]
    yin, yout = sorted((sg * CG.FIN_IN, sg * (CG.FIN_IN + CG.FIN_T)))
    rin, rout = (yin + CG.FIN_RELIEF, yout) if sg > 0 else (yin, yout - CG.FIN_RELIEF)
    pad_in, pad_out = (yin, yin + 1.5) if sg > 0 else (yout - 1.5, yout)
    loc = lambda x0, x1, y0, y1, z0, z1: (x0 - px, x1 - px, y0 - py, y1 - py, z0, z1)   # into the pivot frame
    fin_low = loc(CG.FIN_X[0], CG.FIN_LOW_X, yin, yout, CG.FIN_Z[0], CG.FIN_Z[1])
    fin_high = loc(CG.FIN_LOW_X, CG.ROOT_PAD_X[1], rin, rout, CG.FIN_HIGH_Z0, CG.FIN_Z[1])
    pad = loc(CG.FIN_X[0] + 2, CG.FIN_LOW_X - 1, pad_in, pad_out, CG.FIN_Z[0] + 2, CG.FIN_Z[1] - 2)
    # root: a bar from the hub to the fin, in the gear layer
    rx, ry = (CG.ROOT_PAD_X[0] + CG.ROOT_PAD_X[1]) / 2 - px, (yin + yout) / 2 - py
    rl = math.hypot(rx, ry)
    root = pose(((rx / 2) * MM, (ry / 2) * MM, (CG.GEAR_Z0 + CG.GEAR_Z1) / 2 * MM),
                [shape(ACRYLIC_YELLOW, "Box { size %s }" % v3((rl * MM, 7 * MM, CG.GEAR_T * MM)))],
                "0 0 1 %.5f" % math.atan2(ry, rx))
    gear = cyl((0, 0, (CG.GEAR_Z0 + CG.GEAR_Z1) / 2 * MM), CG.GEAR_OR * MM, CG.GEAR_T * MM, ACRYLIC_YELLOW)
    # The real jaws are geared together, so they can only move as a mirror pair. Webots cannot couple two joints:
    # each jaw has its own torque-limited motor (0.09 N.m = the SG90's share -> ~2.7 N on the pad), and a light
    # centring spring (relaxed at "touching") stands in for the gear mesh. Without it the two saturated motors let the
    # jaws + piece swing sideways together in a turn and the piece slips out; the spring hardly changes the squeeze.
    lim = "minPosition -0.30 maxPosition 0.10" if sg > 0 else "minPosition -0.10 maxPosition 0.30"
    torque = 0.09
    return """HingeJoint {
          jointParameters HingeJointParameters { axis 0 0 1 anchor %s springConstant 0.2 dampingConstant 0.004 }
          device [
            RotationalMotor {
              name "grip_%s"
              %s
              maxVelocity 8
              maxTorque %.2f
            }
            PositionSensor { name "grip_%s_sensor" }
          ]
          endPoint DEF CLAW_JAW_%s Solid {
            translation %s
            children [ %s %s %s %s %s ]
            name "claw_jaw_%s"
            contactMaterial "pad"
            boundingObject Group { children [ %s %s ] }
            physics Physics { density -1 mass 0.006 }
          }
        }""" % (v3((px * MM, py * MM, CG.GEAR_Z0 * MM)), side, lim, torque, side, side.upper(), v3((px * MM, py * MM, 0)),
                _bx(*fin_low, ACRYLIC_YELLOW), _bx(*fin_high, ACRYLIC_YELLOW), _bx(*pad, TPU), root, gear,
                side, _bb(*pad), _bb(*fin_high))


def claw_lift():
    """Carrier (plate, bushings, stop fingers, ledge, grip SG90) on a vertical slider = the lift (0 .. 15 mm),
    with the two jaws on it. The lift SG90 + horn + pin are drawn fixed (claw_fixed_visuals)."""
    z0, z1 = CG.PLATE_Z0, CG.PLATE_Z0 + CG.PLATE_T
    rx, ry = CG.PIVOTS["right"]
    # v4.3b acrylic carrier: upper + lower plate on 4 standoffs, 2 ledge L-plates, right-jaw pivot standoff
    lz0, lz1 = CG.LOWER_PLATE_Z
    vis = [_bx(CG.PLATE_X[0], CG.PLATE_X[1], CG.PLATE_Y[0], CG.PLATE_Y[1], z0, z1, ACRYLIC_ORANGE),
           _bx(CG.PLATE_X[0], CG.PLATE_X[1], -21.0, 21.0, lz0, lz1, ACRYLIC_ORANGE)]
    for (x, y) in CG.STANDOFFS:
        vis.append(cyl((x * MM, y * MM, (lz1 + z0) / 2 * MM), CG.STANDOFF_HEX / 2 * MM, (z0 - lz1) * MM, BRASS))
    vis.append(cyl((rx * MM, ry * MM, (z1 + CG.GEAR_Z0) / 2 * MM), CG.STANDOFF_HEX / 2 * MM, (CG.GEAR_Z0 - z1) * MM, BRASS))
    for (x0, x1) in CG.LEDGE_PLATES_X:
        vis.append(_bx(x0, x1, CG.LEDGE_POST_Y[0], CG.LEDGE_POST_Y[1], z1, CG.LEDGE_Z0, ACRYLIC_ORANGE))
        vis.append(_bx(x0, x1, CG.LEDGE_Y[0], CG.LEDGE_Y[1], CG.LEDGE_Z0, CG.LEDGE_Z0 + CG.LEDGE_T, ACRYLIC_ORANGE))
    cx, cy, cz = CG.GRIP_CASE_X, CG.GRIP_CASE_Y, CG.GRIP_CASE_Z
    vis.append(_bx(cx[0], cx[1], cy[0], cy[1], cz[0], cz[1], SG90_BLUE))
    bnd = [_bb(CG.PLATE_X[0], CG.PLATE_X[1], -21.0, 21.0, fz0, fz1) for (fz0, fz1) in CG.STOP_FACES]   # rear edges = piece stop
    return """SliderJoint {
      jointParameters JointParameters { axis 0 0 1 }
      device [
        LinearMotor {
          # lift SG90: pin 10 mm from its shaft under the carrier ledge (~15 N at mid stroke, 0.17 s for 15 mm)
          name "claw_lift"
          minPosition 0
          maxPosition %.4f
          maxVelocity 0.12
          maxForce 12
        }
        PositionSensor { name "claw_lift_sensor" }
      ]
      endPoint DEF CLAW_CARRIER Solid {
        children [
          %s
          %s
          %s
        ]
        name "claw_carrier"
        boundingObject Group { children [ %s ] }
        physics Physics { density -1 mass 0.025 }
      }
    }""" % (CG.LIFT * MM, "\n          ".join(vis), claw_jaw("left"), claw_jaw("right"), " ".join(bnd))


def claw_fixed_visuals():
    """Rods, rod base, bridge, lift-servo holder, lift SG90 and its horn (drawn at the down position)."""
    v = []
    for (x, y) in CG.RODS:
        v.append(cyl((x * MM, y * MM, (CG.ROD_Z[0] + CG.ROD_Z[1]) / 2 * MM), CG.ROD_D / 2 * MM, (CG.ROD_Z[1] - CG.ROD_Z[0]) * MM, STEEL))
        v.append(cyl((x * MM, y * MM, (CG.SOCKET_Z[0] + CG.SOCKET_Z[1]) / 2 * MM), 4.0 * MM, (CG.SOCKET_Z[1] - CG.SOCKET_Z[0]) * MM, ACRYLIC_PURPLE))
    # v4.3b acrylic bridge + lift-servo holder (one vertical plate round the servo on its -x side)
    v.append(_bx(10.0, 18.0, -22.5, 22.5, CG.BRIDGE_Z[0], CG.BRIDGE_Z[1], ACRYLIC_PURPLE))
    v.append(_bx(18.0, CG.HOLDER_TOP_X[1], CG.HOLDER_Y[0], -22.5, CG.BRIDGE_Z[0], CG.BRIDGE_Z[1], ACRYLIC_PURPLE))
    hy0, hy1 = CG.HOLDER_Y
    lx, ly, lz = CG.LIFT_CASE_X, CG.LIFT_CASE_Y, CG.LIFT_CASE_Z
    v.append(_bx(CG.HOLDER_X[0], CG.HOLDER_X[1], hy0, hy1, 15.5, CG.HOLDER_BAR_Z[1], ACRYLIC_PURPLE))
    v.append(_bx(CG.HOLDER_SPINE_X[0], CG.HOLDER_X[0], hy0, hy1, CG.HOLDER_BAR_Z[0], CG.HOLDER_BAR_Z[1], ACRYLIC_PURPLE))
    v.append(_bx(CG.HOLDER_SPINE_X[0], CG.HOLDER_SPINE_X[1], hy0, hy1, CG.HOLDER_BAR_Z[1], lz[1] + 0.4, ACRYLIC_PURPLE))
    v.append(_bx(CG.HOLDER_TOP_X[0], CG.HOLDER_TOP_X[1], hy0, hy1, lz[1] + 0.4, CG.HOLDER_TOP_Z, ACRYLIC_PURPLE))
    v.append(_bx(lx[0], lx[1], ly[0], ly[1], lz[0], lz[1], SG90_BLUE))
    sx, sz = CG.LIFT_SHAFT
    px, pz = CG.pin_xz(-CG.LIFT_THETA)
    L = math.hypot(px - sx, pz - sz)
    v.append(pose((((sx + px) / 2) * MM, (CG.LIFT_HORN_Y[0] + CG.LIFT_HORN_Y[1]) / 2 * MM, ((sz + pz) / 2) * MM),
                  [shape(WHITE_PLASTIC, "Box { size %s }" % v3(((L + 6) * MM, 1.6 * MM, 5 * MM)))],
                  "0 1 0 %.5f" % (-math.atan2(pz - sz, px - sx))))
    v.append(cyl((px * MM, (CG.LIFT_PIN_Y[0] + CG.LIFT_PIN_Y[1]) / 2 * MM, pz * MM), CG.LIFT_PIN_D / 2 * MM,
                 (CG.LIFT_PIN_Y[1] - CG.LIFT_PIN_Y[0]) * MM, STEEL, ROT_Y_AXIS))
    return v


def pocket_wall_boxes():
    t = POCKET_WALL_T
    out = [((POCKET_X - t / 2, 0.0), (t, 2 * (POCKET_IN_HW + t)), None)]
    for s in (1, -1):
        L = POCKET_X - POCKET_FLARE_X
        out.append((((POCKET_X + POCKET_FLARE_X) / 2, s * (POCKET_IN_HW + t / 2)), (L, t), None))
        x0, y0 = POCKET_FLARE_X, s * (POCKET_IN_HW + t / 2)
        x1, y1 = HINGE_X + 0.005, s * (POCKET_MOUTH_HW + t / 2)
        L2 = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        out.append((((x0 + x1) / 2, (y0 + y1) / 2), (L2 + 0.002, t), "0 0 1 %.4f" % ang))
    return out


def module_visual(name, cx, cy, sx, sy, h, z0):
    """Simple but recognisable bodies for the off-the-shelf modules."""
    z = z0 + h / 2
    v = []
    if name == "mega":
        v.append(box((cx, cy, z0 + 0.0008), (sx, sy, 0.0016), MEGA_BLUE))
        v.append(box((cx + 0.012, cy - 0.020, z0 + 0.003), (0.012, 0.012, 0.0025), CHIP))          # ATmega2560
        v.append(box((cx - 0.018, cy + 0.045, z0 + 0.0055), (0.012, 0.016, 0.011), SILVER))        # USB-B
        v.append(box((cx - 0.019, cy + 0.020, z0 + 0.0055), (0.009, 0.013, 0.011), BLACK_PLASTIC))  # DC jack
        for dx in (-0.0225, 0.0225):
            v.append(box((cx + dx, cy - 0.004, z0 + 0.0058), (0.0026, 0.075, 0.0085), BLACK_PLASTIC))
        v.append(box((cx, cy - 0.047, z0 + 0.0058), (0.050, 0.0052, 0.0085), BLACK_PLASTIC))       # 36-pin double header
    elif name == "esp32s3":
        v.append(box((cx, cy, z0 + 0.0084), (sx, sy, 0.0016), PCB_BLACK))
        v.append(box((cx, cy + 0.018, z0 + 0.0108), (0.018, 0.0255, 0.0032), SILVER))
        for s in (1, -1):
            v.append(box((cx + s * 0.0065, cy - 0.031, z0 + 0.0106), (0.009, 0.0075, 0.0032), SILVER))
            v.append(box((cx + s * 0.0114, cy, z0 + 0.004), (0.0026, 0.0559, 0.0076), BLACK_PLASTIC))
    elif name == "l298n":
        v.append(box((cx, cy, z0 + 0.0008), (sx, sy, 0.0016), L298_RED))
        v.append(box((cx - 0.004, cy, z0 + 0.014), (0.016, 0.023, 0.025), HEATSINK))
        for dy in (-0.017, 0.017):
            v.append(box((cx + 0.016, cy + dy, z0 + 0.006), (0.0075, 0.0085, 0.010), TERMINAL_BLUE))
        v.append(box((cx - 0.017, cy, z0 + 0.006), (0.0075, 0.013, 0.010), TERMINAL_BLUE))
        v.append(cyl((cx + 0.010, cy + 0.006, z0 + 0.007), 0.004, 0.011, BLACK_PLASTIC))
    elif name.startswith("buck"):
        v.append(box((cx, cy, z0 + 0.0008), (sx, sy, 0.0016), PCB_BLUE))
        v.append(box((cx - 0.008, cy, z0 + 0.0055), (0.012, 0.012, 0.008), BLACK_PLASTIC))         # inductor
        v.append(cyl((cx + 0.010, cy + 0.004, z0 + 0.007), 0.004, 0.011, BLACK_PLASTIC))
        v.append(box((cx + 0.014, cy - 0.006, z0 + 0.004), (0.006, 0.0035, 0.0065), TERMINAL_BLUE))  # trimmer
    else:
        v.append(box((cx, cy, z), (sx, sy, h), PCB_BLUE))
        v.append(box((cx, cy, z0 + h + 0.0006), (0.004, 0.004, 0.0012), CHIP))
    return v


# ------------------------------------------------------------------- build
def build():
    polys = chassis_polys()
    vis, dev, bnd = [], [], []

    # decks: black acrylic base, green PCB mid deck, clear acrylic top
    for p in polys:
        vis.append(shape(ACRYLIC_BLACK, prism(p, BASE_Z0, BASE_Z1)))
    vis.append(cyl((0, 0, (MID_Z0 + MID_Z1) / 2), MID_R, MID_Z1 - MID_Z0, PCB_GREEN))
    vis.append(cyl((0, 0, (TOP_Z0 + TOP_Z1) / 2), TOP_R, TOP_Z1 - TOP_Z0, ACRYLIC))
    for x, y in BASE_STANDOFFS:
        vis.append(cyl((x, y, (BASE_Z1 + MID_Z0) / 2), 0.0025, MID_Z0 - BASE_Z1, BRASS))
    for x, y in TOP_STANDOFFS:
        vis.append(cyl((x, y, (MID_Z1 + TOP_Z0) / 2), 0.0025, TOP_Z0 - MID_Z1, BRASS))
        vis.append(cyl((x, y, TOP_Z1 + 0.0012), 0.0028, 0.0024, SILVER))

    # v4.3: no pocket walls; the claw (dev) and its fixed lift frame
    vis += claw_fixed_visuals()

    # drivetrain, caster, line array, battery
    for s in (1, -1):
        vis += n20(s)
    vis.append(cyl((CASTER_X, 0, (2 * CASTER_BALL_R + BASE_Z0) / 2), 0.009, BASE_Z0 - 2 * CASTER_BALL_R + 0.002, accent()))
    vis.append(box((LINE_X, 0, LINE_SENSOR_Z + 0.004), LINE_BOARD, PCB_BLUE))
    for s in (1, -1):
        vis.append(cyl((LINE_X, s * 0.026, (LINE_SENSOR_Z + 0.004 + BASE_Z0) / 2), 0.002,
                       BASE_Z0 - LINE_SENSOR_Z - 0.004, BRASS))
    # v4.5: 3S battery strapped to an acrylic tray on 4 M3 columns, 24 mm above the top deck
    (tx0, tx1), (ty0, ty1) = TRAY_XY
    vis.append(box(((tx0 + tx1) / 2, (ty0 + ty1) / 2, TOP_Z1 + TRAY_LIFT + TRAY_T / 2), (tx1 - tx0, ty1 - ty0, TRAY_T), ACRYLIC))
    for x, y in TRAY_COLS:
        vis.append(cyl((x, y, TOP_Z1 + TRAY_LIFT / 2), 0.0025, TRAY_LIFT, BRASS))
    (bx, by), bs = BATTERY
    vis.append(box((bx, by, BATTERY_Z0 + bs[2] / 2), bs, LIPO))
    for dx in (-0.030, 0.030):                                                                      # straps
        vis.append(box((bx + dx, by, BATTERY_Z0 + bs[2] / 2), (0.010, bs[1] + 0.002, bs[2] + 0.001), pbr((0.1, 0.1, 0.1), 0.9)))
    vis.append(box((bx - bs[0] / 2 - 0.006, by - 0.010, BATTERY_Z0 + 0.006), (0.016, 0.008, 0.008), YELLOW))   # XT60

    # ToF brackets (printed), visual only
    for n, (x, y, z, a) in TOF.items():
        cx, cy = x - 0.004 * math.cos(a), y - 0.004 * math.sin(a)
        if z < MID_Z0 - 0.02:                                     # side sensors stand on the base
            vis.append(box((cx, cy, (BASE_Z1 + z - 0.008) / 2), (0.004, 0.012, z - 0.008 - BASE_Z1), accent(), "0 0 1 %.4f" % a))
        elif z > MID_Z1:                                          # back: hangs under the top deck
            vis.append(box((cx, cy, (z - 0.008 + TOP_Z0) / 2), (0.004, 0.012, TOP_Z0 - z + 0.008), accent(), "0 0 1 %.4f" % a))
        else:                                                     # front three hang under the PCB deck
            vis.append(box((cx, cy, (z + 0.008 + MID_Z0) / 2), (0.004, 0.012, MID_Z0 - z - 0.008), accent(), "0 0 1 %.4f" % a))

    # modules on the decks
    for name, ((cx, cy), (sx, sy, h), deck) in MODULES.items():
        z0 = MID_Z1 if deck in ("mid", "mid_r") else TOP_Z1
        if deck == "mid_flip":                                    # Mega upside-down on long headers
            vis.append(box((cx, cy, MID_Z1 + MEGA_GAP + 0.0008), (sx, sy, 0.0016), MEGA_BLUE))
            for dx in (-0.0225, 0.0225):
                vis.append(box((cx + dx, cy - 0.004, MID_Z1 + MEGA_GAP / 2), (0.0026, 0.075, MEGA_GAP), BLACK_PLASTIC))
            continue
        if deck in ("mid_r", "under_r"):
            sx, sy = sy, sx
        if deck.startswith("under"):                              # hangs under the PCB deck, 10 mm below it
            z0 = MID_Z0 - 0.010 - h
        vis += module_visual(name, cx, cy, sx, sy, h, z0)

    # buttons and clan LEDs on the top deck
    for k, (x, y) in TOP_BUTTONS.items():
        vis.append(box((x, y, TOP_Z1 + 0.002), (0.012, 0.012, 0.004), BLACK_PLASTIC))
        vis.append(cyl((x, y, TOP_Z1 + 0.0048), 0.0035, 0.0015,
                       pbr((0.85, 0.1, 0.1) if k == "start" else (0.95, 0.85, 0.1), 0.4)))

    # ---- sensors
    for n, (x, y, z, a) in TOF.items():
        dev.append(vl53l0x(n, x, y, z, a))
    for n, (x, y, z, a) in US.items():
        dev.append(hcsr04(n, x, y, z, a))
    for i in range(LINE_N):
        dev.append(ground_sensor(i))
    dev.append(tcs3200("tcs_floor", TCS_FLOOR, "0 1 0 1.5708",
                       "TCS3200 #1 facing the floor: maze tiles, red zones, collection pads"))
    # v4.2: OV7670 on a printed bracket on an SG90 tilt servo (versions/v4.2_camera_tilt/archive/hardware/cad/make_printed_parts.py: camera_mast,
    # camera_tilt_bracket). The mast plate and the servo are fixed; the bracket and the board tilt with the joint below.
    bw, bh, bt = OV7670_BOARD
    tpx, tpz = TILT_PIVOT
    sl, sw, sh = SG90_BODY
    vis.append(box((CAM_X - 0.019, 0, TOP_Z1 + 0.0015), (0.024, 0.036, 0.003), accent()))            # mast foot
    mz1 = tpz + SG90_SHAFT_END + 0.0063                                                               # mast plate top
    vis.append(box((tpx - 0.0015, 0.0004, (TOP_Z1 + mz1) / 2), (0.034, 0.003, mz1 - TOP_Z1), accent()))  # mast plate
    vis.append(box((tpx, SG90_Y0 + sh / 2, tpz + SG90_SHAFT_END - sl / 2), (sw, sh, sl), SG90_BLUE))  # SG90 case
    vis.append(box((tpx, SG90_Y0 + SG90_TABS[2] + 0.00125, tpz + SG90_SHAFT_END - sl / 2), (sw, 0.0025, SG90_TABS[0]), SG90_BLUE))
    cx, cy, csx, csy = S3_CARRIER
    zc = TOP_Z1 + S3_STANDOFF
    for hx, hy in S3_CARRIER_HOLES:                                                                   # nylon spacers
        vis.append(box((hx, hy, TOP_Z1 + S3_STANDOFF / 2), (0.005, 0.005, S3_STANDOFF), WHITE_NYLON))
    vis.append(box((cx, cy, zc + 0.0008), (csx, csy, 0.0016), VERO))                                  # vero carrier
    sw, sl, st = S3_BOARD
    for k in (-1, 1):                                                                                 # female headers
        vis.append(box((cx + k * 0.01143, cy, zc + 0.0016 + S3_HEADER_H / 2), (0.0025, 0.056, S3_HEADER_H), PCB_BLACK))
    zs = zc + 0.0016 + S3_HEADER_H
    vis.append(box((cx, cy, zs + st / 2), (sw, sl, st), PCB_BLACK))                                   # ESP32-S3 DevKitC-1
    vis.append(box((cx, cy - 0.016, zs + st + 0.0016), (0.018, 0.0255, 0.0032), SILVER))             # S3-WROOM-1 can
    vis.append(box((cx, cy + sl / 2 - 0.004, zs + st + 0.0016), (0.009, 0.0075, 0.0032), SILVER))    # USB-C (+y edge)
    rib_x0, rib_x1 = cx + csx / 2, CAM_X - 0.012                                                      # 18-wire ribbon
    vis.append(box(((rib_x0 + rib_x1) / 2, 0, zc + 0.004), (rib_x1 - rib_x0, 0.022, 0.001), RIBBON))
    # Fix 4: the camera sits on a tilt servo (SG90 / MG90S, 29 deg hard stop). Position 0 = the maze view
    # (28.6 deg down); the servo can lift it up to 29 deg (-0.506 rad) to look across the Section 3 board.
    # "cam" is the 48 x 32 maze grid, "cam_hi" the 96 x 64 grid the firmware makes for the board look (same lens).
    cam_dev = []
    for nm, w, h, note in (("cam", CAM_W, CAM_H, "cropped and averaged to a %dx%d grid by firmware/esp32s3_brain (camera task)" % (CAM_W, CAM_H)),
                           ("cam_hi", 2 * CAM_W, 2 * CAM_H, "same OV7670, 96x64 grid for the Section 3 board look")):
        cam_dev.append("""Camera {
          rotation 0 1 0 %.4f
          name "%s"
          # OV7670 on the ESP32-S3, %s
          fieldOfView %.3f
          noise %.3f
          width %d
          height %d
          near 0.01
          %s
        }""" % (CAM_PITCH, nm, note, CAM_FOV, CAM_NOISE, w, h,
                "children [ %s %s ]" % (cyl((-0.002, 0, 0), 0.0042, 0.005, BLACK_PLASTIC, ROT_X_AXIS),
                                        cyl((0.0006, 0, 0), 0.0025, 0.0005, GLASS, ROT_X_AXIS)) if nm == "cam" else ""))
    lx, lz = CAM_X - TILT_PIVOT[0], CAM_Z - TILT_PIVOT[1]               # lens relative to the servo shaft
    head = ["""Pose { translation %s children [ %s ] }""" % (v3((lx, 0, lz)), "\n        ".join(cam_dev)),
            box((lx - 0.0070 * math.cos(CAM_PITCH), 0, lz + 0.0070 * math.sin(CAM_PITCH)), (bt, bw, bh), PCB_BLACK,
                "0 1 0 %.4f" % CAM_PITCH),                                                          # OV7670 board
            box((lx - 0.0093 * math.cos(CAM_PITCH), 0, lz + 0.0093 * math.sin(CAM_PITCH)), (0.003, bw + 0.004, bh + 0.002),
                accent(), "0 1 0 %.4f" % CAM_PITCH),                                                # bracket plate
            box((lx / 2 - 0.004, 0.0165, lz / 2 + 0.001), (abs(lx) + 0.010, 0.003, 0.012), accent())]   # bracket arm (+y side)
    dev.append("""HingeJoint {
      jointParameters HingeJointParameters { axis 0 1 0 anchor %s minStop %.3f maxStop %.3f dampingConstant 0.001 }
      device [
        RotationalMotor {
          name "cam_tilt"
          # SG90 on the camera mast: about 0.1 s per 60 deg; 0 = maze view, -0.506 = 29 deg up (printed stop; the other stop is 2 deg below 0)
          maxVelocity 10.5
          acceleration 300
          maxTorque 0.2
          minPosition %.3f
          maxPosition 0
        }
        PositionSensor { name "cam_tilt_sensor" }
      ]
      endPoint Solid {
        translation %s
        name "cam_tilt_head"
        children [ %s ]
        physics Physics { density -1 mass 0.015 centerOfMass [ 0 0 0 ] inertiaMatrix [ 3e-6 3e-6 3e-6, 0 0 0 ] }
      }
    }""" % (v3((TILT_PIVOT[0], 0, TILT_PIVOT[1])), -CAM_TILT_MAX, math.radians(-TILT_STOPS_DEG[0]), -CAM_TILT_MAX,
            v3((TILT_PIVOT[0], 0, TILT_PIVOT[1])), "\n        ".join(head)))
    (ix, iy), _, _ = MODULES["gyro"]
    imu_xyz = v3((ix, iy, MID_Z1 + 0.003))
    dev.append('InertialUnit { translation %s name "imu" noise 0.001 }' % imu_xyz)
    dev.append('Gyro { translation %s name "gyro" }' % imu_xyz)
    dev.append('Accelerometer { translation %s name "accel" }' % imu_xyz)
    for n, (x, y) in TOP_LEDS.items():
        col = (0, 0.2, 1) if n == "led_blue" else (0, 1, 0.2)
        dev.append("""LED {
      translation %s
      name "%s"
      color [ %.1f %.1f %.1f ]
      children [ Shape { appearance PBRAppearance { baseColor 0.9 0.9 0.9 roughness 0.2 metalness 0 emissiveColor 0 0 0 } geometry Sphere { radius 0.0028 subdivision 2 } } ]
    }""" % (v3((x, y, TOP_Z1 + 0.0025)), n, *col))
    dev.append(wheel("left"))
    dev.append(wheel("right"))
    dev.append(claw_lift())
    dev.append("""BallJoint {
      jointParameters BallJointParameters { anchor %s }
      endPoint Solid {
        translation %s
        children [ Shape { appearance %s geometry Sphere { radius %.5f subdivision 2 } } ]
        name "caster_ball"
        contactMaterial "caster"
        boundingObject Sphere { radius %.5f }
        physics Physics { density -1 mass 0.008 }
      }
    }""" % (v3((CASTER_X, 0, CASTER_BALL_R)), v3((CASTER_X, 0, CASTER_BALL_R)), STEEL, CASTER_BALL_R, CASTER_BALL_R))
    for s in (1, -1):
        dev.append("""BallJoint {
      jointParameters BallJointParameters { anchor %s }
      endPoint Solid {
        translation %s
        children [ Shape { appearance %s geometry Sphere { radius 0.0035 subdivision 2 } } ]
        name "skid_%s"
        contactMaterial "caster"
        boundingObject Sphere { radius 0.0035 }
        physics Physics { density -1 mass 0.001 }
      }
    }""" % (v3((-0.050, s * 0.050, 0.0050)), v3((-0.050, s * 0.050, 0.0050)), WHITE_PLASTIC, "left" if s > 0 else "right"))

    # ---- collision envelope
    for p in polys:
        bnd.append(prism(p, BASE_Z0, BASE_Z1))
    bnd.append("Pose { translation %s children [ Cylinder { radius %.4f height %.4f } ] }" % (
        v3((0, 0, (MID_Z0 + TOP_Z1) / 2)), TOP_R, TOP_Z1 - MID_Z0))
    bnd.append("Pose { translation %s children [ Box { size %.4f %.4f %.4f } ] }" % ((v3((BATTERY[0][0], BATTERY[0][1], BATTERY_Z0 + BATTERY[1][2] / 2)),) + BATTERY[1]))
    bnd.append("Pose { translation %s children [ Box { size 0.045 0.040 0.030 } ] }" % v3((0.0175, 0, 0.050)))   # v4.3: starts in front of a lifted piece

    proto = """#VRML_SIM R2025a utf8
# license: Apache License 2.0
# GuardianBot v4.5 (final-round build, camera tilt servo, geared claw + lift, 3S + VNH5019) - PeraBots 2026 "Nine Seals of Pera".
# 150 mm round: acrylic base + PCB mid deck + acrylic top, rear pocket with a geared claw on a 15 mm lift.
# Controllers: Arduino Mega 2560 (real-time I/O, on the PCB mid deck) + ESP32-S3 N16R8 + OV7670 (brain + camera); 2 x VNH5019; 3S LiPo.
# Sensors: 8 x VL53L0X ToF, 1 x HC-SR04 (front), Pololu QTR-8RC line array,
#          1 x TCS3200 (floor), OV7670 (cam), L3G4200D gyro, N20 hall encoders.
# Generated by simulation/make_guardianbot.py from hardware/cad/guardianbot_geometry.py.
#
# Devices
#   left_wheel_motor right_wheel_motor  left_wheel_sensor right_wheel_sensor
#   us_front                                      (mm, 20..2500)
#   tof_front tof_fl tof_fr tof_lf tof_lr tof_rf tof_rr tof_back   (mm, 30..1200)
#   gs0..gs7 line array (gs0 = right-most)        tcs_floor (4x4 colour)
#   grip_left grip_right  (jaw rad: 0 = touching a 50 mm piece, left -0.26 / right +0.26 = open, left +0.035 / right -0.035 = squeeze)
#   claw_lift (m, 0 .. 0.015)   imu gyro accel   led_blue led_green

PROTO GuardianBot [
  field SFVec3f    translation    0 0 0
  field SFRotation rotation       0 0 1 0
  field SFString   name           "GuardianBot"
  field SFString   controller     "main_controller"
  field MFString   controllerArgs []
  field SFString   window         "<generic>"
  field SFBool     supervisor     FALSE
  field SFBool     synchronization TRUE
  field SFColor    accentColor    1 0.45 0.05
  field MFNode     extensionSlot  []
]
{
  Robot {
    translation IS translation
    rotation IS rotation
    name IS name
    controller IS controller
    controllerArgs IS controllerArgs
    window IS window
    supervisor IS supervisor
    synchronization IS synchronization
    contactMaterial "chassis"
    children [
      %s
      %s
      Group { children IS extensionSlot }
    ]
    boundingObject Group { children [ %s ] }
    physics Physics {
      density -1
      # v4.5 estimate: v4.3 body 0.57 kg - 2S pack (0.08 kg) + 2 x VNH5019 + 3S pack 110 x 35 x 25 (~0.19 kg,
      # typical 2200 mAh; WEIGH YOURS) + tray and columns (0.03 kg). The pack sits high and to the left.
      mass 0.726
      centerOfMass [ 0.008 0.014 0.078 ]
    }
  }
}
""" % ("\n      ".join(vis), "\n    ".join(dev), "\n      ".join(bnd))
    return proto


if __name__ == "__main__":
    out = os.path.join(HERE, "protos", "GuardianBot.proto")
    with open(out, "w", newline="\n") as f:
        f.write(build())
    print("wrote", out)
