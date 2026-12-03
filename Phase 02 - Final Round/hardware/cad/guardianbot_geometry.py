"""
guardianbot_geometry.py - single source of truth for GuardianBot v4.5 (final-round build: v4.2 camera tilt, v4.4 acrylic decks,
v4.5 3S battery + 2 x Pololu VNH5019 + 12 V N20, single sonar, single floor TCS3200).

Built from the team's parts list (Nov 17; v4.1 Nov 19; v4.5 Nov 30, see hardware/acrylic_v4.5/README.md):
  Arduino Mega 2560 (real-time I/O, mounted upside-down on the PCB mid deck)
  + ESP32-S3 N16R8 (brain, flat on the top deck) with an OV7670 camera on a front mast,
  2 x Pololu VNH5019 drivers, 2 x N20 12 V 300 rpm encoder gear-motors with 43 mm wheels, 3S 11.1 V LiPo
  (110 x 35 x 25 mm, on a tray 24 mm above the top deck), 8 x VL53L0/1XV2 ToF (25 x 10 mm boards),
  1 x HC-SR04 (front), 1 x TCS3200 (floor), Pololu QTR-8RC line array,
  GY-50 L3G4200D gyro, 2 x Kpower M0170 servos (gripper), OLED 128x32 + 1x4 keypad.

Used by: simulation/make_guardianbot.py (Webots PROTO) and cad/claw_check.py. (make_acrylic_dxf.py / make_printed_parts.py: archived with v4.2)
Units: METRES, robot frame: origin on the floor under the axle centre, +x forward, +y left, +z up.
"""
import math

# ---------------------------------------------------------------- body
R_BODY = 0.075                 # 150 mm round footprint (maze cell is 238 mm wide inside)
WHEEL_R, WHEEL_W = 0.0215, 0.018   # N20 43 mm wheel
TRACK_HALF = 0.062             # 124 mm track
AXLE_Z = WHEEL_R

# decks: acrylic base (motors, caster, QTR-8RC, floor TCS3200, side ToF);
# mid deck (all wiring, Mega upside-down on top, gyro, bucks underneath, gripper servos);
# acrylic top deck (camera mast, ESP32-S3 carrier, OLED, keypad, LEDs, 2 x VNH5019; front HC-SR04 and back ToF
# underneath; the 3S battery tray on 4 columns above it)
BASE_Z0, BASE_Z1 = 0.0125, 0.0155      # 3 mm acrylic base: motors, caster, line array, TCS3200 floor
MID_Z0, MID_Z1 = 0.0700, 0.0716        # 1.6 mm PCB mid deck (all wiring; Mega upside-down on top of it)
TOP_Z0, TOP_Z1 = 0.1175, 0.1205        # 3 mm top deck (v4.6: 12.5 mm higher, the 3S pack hangs under it)
MID_R = 0.072
TOP_R = 0.075

# rear capture pocket + 2-servo gripper (each arm on its own M0170 servo, no linkage)
POCKET_X = -0.02124            # v4.6: base pocket front edge, hand-drawn (was -0.008)
POCKET_HW = 0.031              # base notch half width
POCKET_IN_HW = 0.0275          # 55 mm throat: a 50 mm cube cannot twist
POCKET_FLARE_X = -0.040
POCKET_MOUTH_HW = 0.0315
POCKET_WALL_T = 0.003
HINGE_X, HINGE_Y = -0.060, 0.0345
ARM_L = 0.032
SERVO_BODY = (0.0285, 0.013, 0.027)    # Kpower M0170 body (L x W x H), output shaft 7 mm from one end

# standoffs (x, y)
BASE_STANDOFFS = [(0.060, 0.030), (0.060, -0.030), (-0.030, 0.055), (-0.030, -0.055)]   # base <-> mid, M3 x 54.5
TOP_STANDOFFS = [(0.040, 0.050), (0.040, -0.050), (-0.040, 0.050), (-0.040, -0.050)]   # PCB deck <-> top, M3 x 33.4

# ---------------------------------------------------------------- sensors
# VL53L0X time-of-flight (GY-VL53L0XV2, 25 deg cone, 30 mm .. ~1.2 m). (x, y, z, heading) of the sensor face.
# Two per side (66 mm apart) so the robot can measure its angle to a maze wall and straighten itself.
# Side sensors at z 40 mm also see the 50 mm game pieces; they stand upright (10 wide x 25 tall).
# v4.5c: the front three hang under the mid deck at z 58 lying SIDEWAYS (25 wide x 10 tall), and the back one
# hangs under the top deck at the back centre, z 81, also sideways (a held 50 mm piece must not hide the wall).
TOF = {
    "tof_front": (0.068, 0.0, 0.058, 0.0),
    "tof_fl": (0.050, 0.046, 0.058, math.pi / 4),
    "tof_fr": (0.050, -0.046, 0.058, -math.pi / 4),
    "tof_lf": (0.030, 0.062, 0.040, math.pi / 2),       # v4.6: hand-drawn stands: faces 2 mm in, rear pair at x -38
    "tof_lr": (-0.038, 0.062, 0.040, math.pi / 2),
    "tof_rf": (0.030, -0.062, 0.040, -math.pi / 2),
    "tof_rr": (-0.038, -0.062, 0.040, -math.pi / 2),
    "tof_back": (-0.066, 0.0, 0.081, math.pi),          # v4.5c: back centre under the top deck (sees over a held piece)
}
TOF_BOARD = (0.0025, 0.010, 0.025)           # thickness, width, height of the VL53L0/1XV2 board (upright; sensor at the centre)
TOF_SIDEWAYS = ("tof_front", "tof_fl", "tof_fr")   # v4.5c: these lie sideways (25 wide x 10 tall); v4.6: the back one stands
TOF_MIN, TOF_MAX = 0.03, 1.20
SIDE_PAIR_DX = 0.066                         # distance between the two side sensors (wall-angle fix)

# HC-SR04 hung under the top deck; (x, y, z, heading) of the transducer faces
US = {                                          # 1 x HC-SR04 for long range (Section 1 obstacle field)
    "us_front": (0.075, 0.0, 0.092, 0.0),       # v4.5: the back sonar was removed (firmware reports 2500 mm)
}
US_PCB = (0.0016, 0.045, 0.020)
US_MIN, US_MAX = 0.02, 2.50

# Pololu QTR-8RC reflectance array under the base (8 sensors, 9.525 mm pitch, board 75 x 12.7 mm)
LINE_X = 0.045
LINE_N = 8
LINE_PITCH = 0.009525
LINE_BOARD = (0.0127, 0.075, 0.0016)
LINE_SENSOR_Z = 0.005                         # QTR works best 3-6 mm above the floor

# TCS3200 colour sensor (v4.5: floor only; the front one was removed - piece colour comes from the camera)
TCS_FLOOR = (0.021, -0.001, 0.008)           # facing down, under the base: tiles / red zones / pads (v4.5d; was 0.012, 0.030)

# caster (metal ball caster under the front)
CASTER_X = 0.060
CASTER_BALL_R = 0.0063

# Camera on a printed mast at the front of the top deck (v4.1: OV7670; v4.0 was an ESP32-CAM).
# CAM = lens position (x, z) and the downward pitch (rad). CAM_FOV = horizontal field of view
# after the brain crops its 160x120 frame to a 48x32 RGB565 grid (see firmware/esp32s3_brain/cam_ov7670.h).
CAM_X, CAM_Z, CAM_PITCH = 0.062, 0.1525, 0.50      # v4.6: +12.5 mm (top deck raised)
CAM_TILT_MAX = 0.506          # Fix 4: SG90/MG90S tilt servo lifts the camera up to 29 deg (hard stop) for the board look
CAM_TILT_LOOK = 0.25          # Fix 4: board look from the exit junction (14 deg up); the image is self-calibrated on the grid lines
CAM_FOV = 0.90
# v4.2: the camera board sits on a printed bracket on an SG90 tilt servo. The servo's output shaft is the tilt axis,
# horizontal (along y) at TILT_PIVOT, 26 mm behind and 11 mm above the lens; the servo sits in a window in the mast
# plate. Maze view (servo 0) = CAM_PITCH down; the bracket's tail meets printed stops at -2 deg (no stall at 0) and
# +29 deg. Tilting up by a moves the lens on a 28.2 mm arc around TILT_PIVOT (lens_at_tilt() below).
TILT_PIVOT = (0.036, 0.1635)                       # v4.6: +12.5 mm
SG90_BODY = (0.0228, 0.0122, 0.0227)    # L (along z here) x W (along x) x H (case height, along the shaft = y)
SG90_TABS = (0.0322, 0.0025, 0.0159, 0.0278)   # tab length overall, tab thickness, tab plane above the case bottom, hole pitch
SG90_SHAFT_END = 0.0059                 # output shaft centre from the near end of the case (along L)
SG90_Y0 = -0.014                        # case bottom (y); the shaft points +y, horn face at about y +14 mm
TILT_STOPS_DEG = (-2.0, 29.0)


def lens_at_tilt(a):
    """Lens (x, z) in metres when the camera is tilted up by a radians from the maze view."""
    import math
    dx, dz = CAM_X - TILT_PIVOT[0], CAM_Z - TILT_PIVOT[1]
    return (TILT_PIVOT[0] + dx * math.cos(a) - dz * math.sin(a), TILT_PIVOT[1] + dx * math.sin(a) + dz * math.cos(a))
CAM_W, CAM_H = 48, 32
ESP32CAM_BOARD = (0.027, 0.0405, 0.0045)     # (v4.0) width (y), height (z), PCB thickness
# v4.1: OV7670 module (34 x 34 mm board, M12 lens holder) on the mast. The ESP32-S3 N16R8 DevKitC-1
# (63 x 25.5 mm) lies FLAT on a 30 x 70 mm vero carrier on the top deck, just behind the mast: the board
# plugs face-up into female headers (pins hidden, solder underneath), USB port towards the +y edge.
# A 10 cm 18-wire female-female ribbon goes from the carrier up to the OV7670.
# The maze code needs CAM_FOV = 0.90 rad (52 deg) of picture: the lens must be at least that wide
# (stock OV7670 lenses vary, some are only ~25 deg; an M12 wide-angle lens fixes that).
OV7670_BOARD = (0.034, 0.034, 0.0016)         # width (y), height (z), PCB thickness
OV7670_LENS = (0.014, 0.014, 0.016)           # lens holder + lens (y, z, length)
S3_BOARD = (0.0255, 0.063, 0.0016)            # ESP32-S3-DevKitC-1 N16R8: width (x), length (y), thickness
S3_CARRIER = (0.0055, 0.0, 0.030, 0.070)      # vero carrier on the top deck: centre x, y, size x, y
S3_CARRIER_HOLES = [(0.0055, 0.0325), (0.0055, -0.0325)]   # 2 x M3 on the centre line (under the S3's ends)
S3_STANDOFF = 0.006                           # carrier sits on 6 mm nylon spacers (room for the solder joints)
S3_HEADER_H = 0.0085                          # female header height: S3 board bottom above the carrier
CAM_NOISE = 0.05                              # OV7670: noisier and less colour-accurate than the OV2640

# v4.6: LiPo 3S 11.1 V (XT60), 110 x 35 x 25 mm, between the mid and top decks (hardware/acrylic_v4.6).
# BATTERY = ((x, y) centre, size), BATTERY_Z0 = its bottom.
BATTERY = ((0.0, 0.025), (0.110, 0.035, 0.025))   # v4.6: UNDER the top deck, above the Mega (x -55..55, y 7.5..42.5)
BATTERY_Z0 = 0.091                                  # bottom 91 mm, top 116 mm (velcro to the deck, foam on the Mega)

# module footprints on the decks: name -> ((x, y), (size x, size y, height), deck)
MODULES = {
    "mega": ((0.000, 0.000), (0.0533, 0.1016, 0.015), "mid_flip"),  # Arduino Mega, upside-down on the PCB deck
    "vnh_l": ((0.00705, 0.05145), (0.0381, 0.0279, 0.0076), "top"),  # v4.5: Pololu VNH5019 #1451, left motor
    "vnh_r": ((0.00005, -0.05145), (0.0381, 0.0279, 0.0076), "top"), # v4.5: right motor (both flat on foam tape)
    "gyro": ((0.049, -0.022), (0.016, 0.022, 0.003), "mid"),         # GY-50 L3G4200D (foam tape, near the axle line)
    "buck5": ((0.036, 0.022), (0.043, 0.021, 0.014), "under_r"),     # LM2596 -> 5.0 V, stuck under the PCB deck
    "buck6": ((0.036, -0.022), (0.043, 0.021, 0.014), "under_r"),    # HW-319 -> 5.5 V servos, under the PCB deck
    "oled": ((-0.030, 0.012), (0.038, 0.012, 0.004), "top"),           # 128x32 I2C OLED
    "keypad": ((-0.050, -0.022), (0.020, 0.040, 0.001), "top"),      # 1x4 membrane keypad
}
TOP_BUTTONS = {}                              # v4: the 1x4 keypad replaces START / CAL
SERVO_TOP_HOLES = [(-0.046, 0.0345), (-0.046, -0.0345)]   # servo cradle caps screw up into the top deck
TOP_LEDS = {"led_blue": (-0.030, 0.058), "led_green": (-0.030, -0.058)}
MEGA_GAP = 0.011                              # Mega PCB sits 11 mm above the deck (long male headers)


def chassis_polys(r=R_BODY, px=POCKET_X, phw=POCKET_HW, n=40):
    """Base outline (circle minus rear pocket) as 3 convex CCW polygons (for the Webots model)."""
    def arc(a0, a1, k):
        return [(r * math.cos(a0 + (a1 - a0) * i / k), r * math.sin(a0 + (a1 - a0) * i / k)) for i in range(k + 1)]
    t0 = math.acos(px / r)
    t1 = math.pi - math.asin(phw / r)
    front = arc(-t0, t0, n)
    left = [(px, phw)] + arc(t0, t1, 12)
    right = [(p[0], -p[1]) for p in reversed(left)]
    return [front, left, right]
