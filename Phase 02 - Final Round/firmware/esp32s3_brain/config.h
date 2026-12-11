// GuardianBot v4.2 - ESP32-S3 N16R8 brain configuration (OV7670 camera, SG90 tilt servo)
// Geometry: the REAL robot (non-SIL builds) uses the team's measurements of the robot as built (9 Dec 2026,
// hardware/as_built/README.md). SIL / Webots builds keep the v4.6 design geometry of hardware/cad/guardianbot_geometry.py
// and the Webots model (#ifdef SIL below), so the simulation still matches its own robot.
#pragma once
#include <math.h>
#include <stdint.h>

// ---------------------------------------------------------------- link to the Mega (UART2 of the S3)
#define LINK_RX_PIN 41          // <- Mega TX2 (1k8/3k3 divider on the PCB deck, "BRAIN" socket pin 3)
#define LINK_TX_PIN 42          // -> Mega RX2 (BC547 common-base shifter on the deck, "BRAIN" socket pin 4)
#define LINK_BAUD   250000UL
#ifndef STEP_S
#define STEP_S      0.020f      // one telemetry frame = one control step (50 Hz)
#endif

// ---------------------------------------------------------------- camera (OV7670 on the mast, pins in cam_ov7670.h)
#define CAM_W 48
#define CAM_H 32
// LENS_HFOV: measure it on the test page (Camera tab) and enter it here. The stock OV7670 lens is narrow
// (listed as 25 deg; boards vary). CAM_FOV is the part of the picture the maze code uses: never wider than the lens.
#ifndef LENS_HFOV_DEF
#define LENS_HFOV_DEF 0.90f
#endif
static float LENS_HFOV = LENS_HFOV_DEF;   // test-bench calibration (flash "gb"/"lens") overrides it
#ifdef SIL
static const float CAM_X = 0.062f, CAM_Y = 0.0f, CAM_Z = 0.1525f, CAM_PITCH = 0.50f;   // v4.6 design (Webots model)
#else
// 9 Dec 2026, robot as built (user-measured): tilt axis 43.4 above the top deck top (128.7) = z 172.1, x 38 (centre of the
// top deck's SG90 cut-out, not measured); camera surface 31.9 from the axis at every servo angle; camera chip 83 from the
// left tangent (deck edge y 75) -> y -8. Maze view 0.50 rad down: x = 38 + 31.9 cos 0.5, z = 172.1 - 31.9 sin 0.5.
static const float CAM_X = 0.0660f, CAM_Y = -0.008f, CAM_Z = 0.1568f, CAM_PITCH = 0.50f;
#endif
static float CAM_FOV = LENS_HFOV_DEF < 0.90f ? LENS_HFOV_DEF : 0.90f;

// ---------------------------------------------------------------- camera tilt servo (Fix 4)
// SG90 on the acrylic camera mast (hardware/acrylic_v4.5: MAST + RIB + FOOT, tilt ARM), stop pins at -2 and +29 deg. Signal from S3 GPIO21 (3.3 V is enough
// for the SG90), power from the +5V5 servo rail (deck header TILT). 0 = maze view (28.6 deg down);
// the board look lifts it 14 deg so the camera sees the whole Section 3 board from the exit junction.
#define TILT_PIN 21
#define CAM_HI_W 96                 // board-look grid: same lens and crop as the 48 x 32 maze grid, twice the pixels
#define CAM_HI_H 64
static float TILT_DEG_MAZE = 108.0f; // servo angle for the maze view (28.6 deg down). 9 Dec 2026: the team measured 79 = camera
                                    // level, bigger = down -> 79 + 28.6 = 108 (was 90 = only 11 deg down). Check it on the maze mark.
static float TILT_DIR = -1.0f;      // +1 or -1: the direction that lifts the camera (-1: smaller angle = camera up)
static const float TILT_MIN_DEG = 60.0f, TILT_MAX_DEG = 115.0f;  // 9 Dec 2026 (team): 60 = up stop, 115 = down stop, 79 = level
static const float TILT_MAX = 0.506f, TILT_LOOK = 0.25f;   // rad: hard stop, board look
#ifdef SIL
static const float TILT_PX = 0.036f, TILT_PZ = 0.1635f;     // servo shaft (tilt axis), robot frame (v4.6 design)
#else
static const float TILT_PX = 0.038f, TILT_PZ = 0.1721f;     // 9 Dec 2026 as built: 128.7 + 43.4 (x 38 assumed, see CAM_X)
#endif

// ---------------------------------------------------------------- drive (N20 6 V ~300 rpm on 2S via DRV8833)
#ifdef SIL
static const float R_WHEEL    = 0.0215f;   // Webots model
#else
static const float R_WHEEL    = 0.0218f;   // effective rolling radius. 10 Dec 2026 ground-truth drives (tape): odometry with 21.5 read
                                           // 0.9-2.2 % short on 5 drives (mean 1.3 %) -> 21.8 (team OK). Wheels 44.1 mm (r 22.05),
                                           // ENC_CPR 613 confirmed by hand turns; docs/ground_truth/results.json
#endif
#ifdef SIL
static const float HALF_TRACK = 0.062f;    // 124 mm track (v4.6 design, Webots model)
#else
static const float HALF_TRACK = 0.0645f;   // 9 Dec 2026 as built: wheel outer edges 147 (user) - 18 mm wheel width (assumed) = 129
#endif
#ifdef SIL
static float ENC_CPR          = 613.0f;    // Matches the encoder model in mega_sil.py.
#else
static float ENC_CPR          = 897.0f;    // 6 V N20 pair. A saved test-bench CPR takes precedence.
#endif
#ifdef PRACTICE_S1
static float V_MAX            = 0.20f;     // practice build: slower cruising for the first runs
#else
static float V_MAX            = 0.25f;     // m/s cruising (web test build: the speed slider changes it). 10 Dec: 0.30 -> 0.25 (team: a bit slower for the maze)
#endif
#if defined(SIL) && !defined(SIL_ROBOT)   // SIL_ROBOT: SIL build with the real robot's motion (sil_s1.py --robot)
static float ACC              = 1.6f;      // m/s^2 used for the stopping profile
static float WHEEL_ACC        = 2.5f;      // m/s^2 wheel slew limit (speeding up)
static float WHEEL_BRK        = 3.75f;     // m/s^2 wheel slew limit (slowing down)
static float TURN_ACC         = 8.0f;      // rad/s^2 spin-up
#define ACC_DEF 2.5f
#define BRK_DEF 3.75f
#define TACC_DEF 8.0f
#else
// v4.6d: real robot - 2.5 m/s^2 made the wheels slip on the carpet (team test 8 Dec). Speeding up 0.8 m/s^2,
// braking 1.2, planned stops 0.6. The web page "Acceleration" slider changes them and saves to prefs "acc".
// v4.6e: still slipping sometimes (team test 8 Dec evening): speeding up 0.6, braking 0.9, spin-up 5 rad/s^2.
// All four (with the turn speed) are sliders on the web page, saved in prefs acc / brk / tacc / tw.
static float ACC              = 0.72f;     // m/s^2 planned stops (0.8 x braking)
static float WHEEL_ACC        = 0.6f;      // m/s^2 speeding up
static float WHEEL_BRK        = 0.9f;      // m/s^2 slowing down
static float TURN_ACC         = 5.0f;      // rad/s^2 spin-up of turns on the spot
#define ACC_DEF 0.6f
#define BRK_DEF 0.9f
#define TACC_DEF 5.0f
#endif
static const float ACC_MIN = 0.2f, ACC_MAX = 2.5f;      // speeding up
static const float BRK_MIN = 0.3f, BRK_MAX = 4.0f;      // slowing down
static const float TACC_MIN = 1.0f, TACC_MAX = 12.0f;   // turn spin-up rad/s^2
static const float TW_MIN = 0.5f, TW_MAX = 2.5f;        // turn top speed rad/s
inline void setAccel(float a) { WHEEL_ACC = a; }
inline void setBrake(float b) { WHEEL_BRK = b; ACC = 0.8f * b; }
static const float W_RUN      = 0.15f;     // rad/s max steering while cruising in the maze
static const float WHEEL_VMAX = 0.40f;     // m/s per-wheel cap
static const float TURN_WMAX  = 4.0f;      // rad/s spin-in-place (Webots only; the real robot uses the TURN_* below)
static const float TURN_ALPHA = 25.0f;     // rad/s^2 spin deceleration profile (Webots only)
// 8 Dec 2026, real robot: the Webots profile (4 rad/s, 25 rad/s^2, 0.46 deg tolerance) wobbled +-20 deg around the
// target - the Mega speed loop + 20 ms link lag + gyro lag overshoot every time. Proportional turn with a lag lead
// instead (same as the test bench Turn 90, which ends within 0.2 deg on the robot).
static const float TURN_KP   = 2.5f;       // rad/s per rad of heading error
static float TURN_WCAP       = 1.6f;       // rad/s (92 deg/s) top spin rate (web slider "Turn speed", prefs "tw")
#define TW_DEF 1.6f
static const float TURN_WMIN = 0.22f;      // rad/s (13 deg/s) slowest spin that still moves the robot
static const float TURN_LEAD = 0.10f;      // s: aim at where the heading will be after the control lag
static const float TURN_TOL_MIN = 0.012f;  // rad (0.7 deg): never ask for a tighter finish than this
static const float CARRY_W = 2.0f, CARRY_WACC = 10.0f;   // v4.3: spin limits while the claw holds a piece (Webots: faster spins drop it)

// ---------------------------------------------------------------- range sensors (robot frame, faces)
// index: 0 us_front 1 us_back | 2 tof_front 3 tof_fl 4 tof_fr 5 tof_lf 6 tof_lr 7 tof_rf 8 tof_rr 9 tof_back
#define N_SENS 10
struct SensDef { float x, y, a, maxr; bool sonar; };
#ifdef SIL
static const SensDef SENS[N_SENS] = {   // v4.6 design (Webots model)
  {0.075f, 0.0f, 0.0f, 2.50f, true},
  {-0.075f, 0.0f, (float)M_PI, 2.50f, true},
  {0.068f, 0.0f, 0.0f, 1.20f, false},
  {0.050f, 0.046f, (float)M_PI_4, 1.20f, false},
  {0.050f, -0.046f, -(float)M_PI_4, 1.20f, false},
  {0.030f, 0.062f, (float)M_PI_2, 1.20f, false},
  {-0.038f, 0.062f, (float)M_PI_2, 1.20f, false},
  {0.030f, -0.062f, -(float)M_PI_2, 1.20f, false},
  {-0.038f, -0.062f, -(float)M_PI_2, 1.20f, false},
  {-0.066f, 0.0f, (float)M_PI, 1.20f, false},
};
#else
// 9 Dec 2026: the robot AS BUILT (user-measured, hardware/as_built/README.md; robot weight 917 g). Heights (not used by the code): front ToF
// 42.55, back ToF 88, the other six 30.1, sonar board bottom 62.7 (centre 72.7) above the floor.
static const SensDef SENS[N_SENS] = {
  {0.069f, 0.0f, 0.0f, 2.50f, true},                  // front HC-SR04 in the mid-deck slot (x 56.1 + 0.8 board + 12 cans)
  {-0.075f, 0.0f, (float)M_PI, 2.50f, true},          // NOT FITTED (only one HC-SR04): the Mega sends 2500 mm = no echo
  {0.072f, 0.0f, 0.0f, 1.20f, false},                 // user: 72 ahead of the axle, on the centre line
  {0.0547f, 0.049f, (float)M_PI_4, 1.20f, false},     // diagonals 98 apart (user) on the cut's 45 deg stands
  {0.0547f, -0.049f, -(float)M_PI_4, 1.20f, false},
  {0.040f, 0.0616f, (float)M_PI_2, 1.20f, false},     // left / right 123.15 apart (user), front pair x +40 (user)
  {-0.038f, 0.0616f, (float)M_PI_2, 1.20f, false},    // left pair 78 apart (user): back pair at 40 - 78 = -38
  {0.040f, -0.0616f, -(float)M_PI_2, 1.20f, false},
  {-0.038f, -0.0616f, -(float)M_PI_2, 1.20f, false},
  {-0.072f, 0.0f, (float)M_PI, 1.20f, false},        // user: 22 behind the rear long edge of the mid deck's cut-out (x -50) -> -72; 88 high
};
#endif
enum { US_FRONT = 0, US_BACK, TOF_FRONT, TOF_FL, TOF_FR, TOF_LF, TOF_LR, TOF_RF, TOF_RR, TOF_BACK };
// v4.6r sensor calibration (10 Dec 2026, docs/runs/2026-12-10_sensor_cal.csv): every ToF reads 30 mm or less for
// anything nearer than ~3.5 cm, is within +-2 cm from 5 to 60 cm, and keeps to +-2 cm out to ~1.0 m on a large
// target (front ToF on a 10 cm box only to ~0.6 m). Nothing past ~1.15 m. Far readings are trusted up to 1.0 m.
static const float TOF_FAR_MAX = 1.00f;
#if defined(SIL)
static const float GYRO_K_CCW = 1.0f, GYRO_K_CW = 1.0f;
#else
// hand-turned 360s against a wall edge (10 Dec): anticlockwise read 355.2 and 354.8 deg, clockwise 359.6 deg
static const float GYRO_K_CCW = 1.0141f, GYRO_K_CW = 1.0011f;
#endif
static const float TOF_MIN = 0.031f;       // VL53L0X reads 30 mm for anything nearer
static const float TOF_MAP_MAX = 0.80f;    // map only the first 80 cm (noise grows with range)
static const float US_MAP_MAX = 0.40f;
static const float S1_TOF_MAP = 0.45f;     // v4.6d Section 1 map ranges: wide beams put far hits into gaps
static const float S1_US_MAP = 0.25f;
static const float US_STOP = 0.035f;       // front bumper distances
static const float TOF_STOP = 0.036f;
#ifdef SIL
static const float SIDE_PAIR_DX = 0.068f;  // tof_lf / tof_lr are 68 mm apart (v4.6 design)
static const float TCS_FLOOR_X = 0.021f, TCS_FLOOR_Y = -0.001f;   // v4.5d floor TCS3200 position (v4.6 design)
#else
static const float SIDE_PAIR_DX = 0.078f;  // 9 Dec 2026 as built: left pair 78 apart (user); was 68 -> wall angles 1.15 x too big
static const float TCS_FLOOR_X = 0.026f, TCS_FLOOR_Y = -0.019f;   // 9 Dec 2026 user: 26 ahead, 19 to the right (its pin slots in the cut: y -22)
#endif

// ---------------------------------------------------------------- line array (Pololu QTR-8RC)
#define N_GS 8
#ifdef SIL
static const float LINE_X = 0.045f;        // line array ahead of the axle (v4.6 design, Webots model)
#else
static const float LINE_X = 0.067f;        // 9 Dec 2026 user: line array 67 ahead of the axle, centred (y 0)
#endif
static const float GS_PITCH = 0.009525f;
static const float QTR_TIMEOUT_US = 2500.0f;   // decay time: white short, black long -> GSV = 2500 - t
#ifndef TCS_WHITE_DEFAULT
#define TCS_WHITE_DEFAULT 300.0f  // counts per 6 ms window on white paper (K4 measures it)
#endif

// ---------------------------------------------------------------- v4.3 claw (servo degrees)
// Mega SERVO_L (D45) = GRIP SG90 (left jaw pivot, the gears move both jaws); SERVO_R (D46) = LIFT SG90 (pin under the
// carrier ledge, 15 mm). Set all four on the test bench (Calibrate tab, flash "grip" = open, closed, down, up).
// Grip: about 15 deg between open and touching the piece; CLOSED is ~2 deg past touch (pad squeeze).
// Lift: DOWN a few deg past the point where the carrier sits on its rod stops (pin drops clear), UP = 15 mm.
// 7 Dec 2026: the team's measured servo limits (the Mega clamps to them too, pins.h GRIP_/LIFT_MIN/MAX_DEG):
//   grip 0..35 deg (35 = open, 0 = closed), lift 0..20 deg (0 = down, 20 = up). 8 Dec: limits now 0..55 / 0..40.
// 9 Dec 2026 (team): grip 0..50 but only 0..30 while the lift is below 11; lift 0..34 (the Mega enforces both).
//   GRIP_OPEN is used with the lift DOWN, so it must stay <= 30.
static uint8_t GRIP_OPEN = 30, GRIP_CLOSED = 0;
static uint8_t LIFT_DOWN = 0, LIFT_UP = 20;
static const uint8_t GRIP_LIMIT = 50, LIFT_LIMIT = 34;   // 8 Dec 2026: +20 deg room each (pins.h); open/up stay as calibrated   // saved values above these are ignored (old v4.3 calibration)
// per-sensor ToF offsets (mm, order F FL FR LF LR RF RR B). The robot's flash ("tofo", set on the test bench / web
// page) wins when it has them; these defaults are the robot's values of 10 Dec 2026 (sensor calibration, hw test log)
// so a new or erased S3 starts calibrated. SIL / Webots ToFs are ideal: no offsets there.
#ifdef SIL
static int16_t TOF_OFF_MM[8] = {0, 0, 0, 0, 0, 0, 0, 0};
#else
static int16_t TOF_OFF_MM[8] = {-5, -32, -10, -10, -38, -19, -10, -63};
#endif
static const float POCKET_OFF = 0.0475f;   // held piece centre behind the axle (v4.6 claw: stop face at x -22.5 mm, jaws 9 mm back for the hand-drawn pocket)

// ---------------------------------------------------------------- arena (world frame, metres)
// Section 1 field (the brain's map frame: x along the 2.44 m side, y across it, START at the right, exit gap
// top-left at x 0.101..0.339). v4.6c PRACTICE_S1 build (env esp32s3_brain_s1practice): the team's carpet with no
// walls - same frame, width PRAC_W, walls only on the map (virtual), no wall position fixes, stops after Section 1.
#ifdef PRACTICE_S1
#ifndef PRAC_W
#define PRAC_W 2.44f                       // field length along x (real Section 1 size, on the 9 ft carpet)
#endif
#ifndef PRAC_H
#define PRAC_H 1.22f                       // carpet width along y (4 ft)
#endif
static const float S1_W = PRAC_W, S1_H = PRAC_H;
#else
static const float S1_W = 2.44f, S1_H = 1.22f;
#endif
static const float START_X = S1_W - 0.125f, START_Y = 0.125f;
static const float CELL = 0.25f, MX0 = 0.095f, MY0 = 1.33f;
#ifndef CAM_TILES
#define CAM_TILES 1   // process fresh camera frames for maze tile detection
#endif
#ifndef MAZE_CAMERA_ONLY
#define MAZE_CAMERA_ONLY 1   // confirm maze tiles from the camera; 0 restores the legacy TCS fallback
#endif
#ifndef MAZE_TCS_ON_DEMAND
#define MAZE_TCS_ON_DEMAND 0
#endif
#define CAM_CELL_MIN_PX 6   // v4.6x13: a cell needs at least this many camera pixels (of the every-2nd-pixel table) to get a vote
// 11 Dec 2026 (team): "the camera identifies the tiles around 104 tilt, not when the angle is lower". Section 2 now works
// like the fastest Webots controller (simulation/controllers/main_controller look() / needed() / explore_goal()):
// the camera, tilted to TILT_DEG_S2, decides tile AND floor cells from the next cells, and the brain reads walls and
// openings from the edges in the picture (light wall foot over the black floor). A cell the camera decided, or with 2
// sure openings, is never driven into. 0 = the v4.6 camera-only maze (visit every cell).
#ifndef S2_CAM_VIEW
#define S2_CAM_VIEW 1
#endif
// Walls / openings from the picture: default OFF (11 Dec 2026, Webots seeds 0-2: no faster than the ToF walls, and the
// first version made false walls). Switch on for a test on the real maze: web /api/set?k=s2edges&v=1 (prefs "s2edges").
#ifndef S2_CAM_EDGES
#define S2_CAM_EDGES 0
#endif
static bool camEdgesOn = S2_CAM_EDGES;
static float TILT_DEG_S2 = 104.0f;          // servo angle for Section 2 (prefs "s2tilt"; 108 = TILT_DEG_MAZE, 79 = level)
#define CAM_VIEW_MAX 0.80f                  // m ahead of the robot centre: floor pixels used at all
#define CAM_TILE_RANGE 0.55f                // m from the camera: cells judged for a tile (v4.6 camera-only: 0.47)
#define CAM_WALL_RANGE 0.60f                // m from the camera: wall feet used for wall votes
#define CAM_WALL_MIN 90                     // a wall pixel: classify() JUNK, brightest channel >= this, saturation < 40 %
#define CAM_WAIT_STEPS 60                   // brain steps standing at a view point before the undecided cells take their votes
#define CAM_TILE_SHARE 0.40f                // 11 Dec night: a tile needs its colour on 40 % of the cell's floor pixels
#define MAZE_LAT_K 5.0f                     // 12 Dec: maze legs, rad of heading bend per m off the wall-centre line (was 3)
#define COLS 9
#define ROWS 4
static const int END_C = 8, END_R = 3;
