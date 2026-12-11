# Context for Claude – AProbotix / PeraBots 2026

**12 Dec 2026 (competition day): read [`TEAM.md`](TEAM.md) first.** Two computers (this PC1 = Claude, HP Victus = Codex) share branch `competition` and the message board `python tools/coord.py read|send` (board name `pc1`, side sessions `pc1-<task>`).

**Start every session by reading [`HANDOFF.md`](HANDOFF.md)** (current state, open questions, git rules) and `Phase 02 - Final Round/graphify-out/GRAPH_REPORT.md` (the knowledge graph). This file below is older background.


## Current focus: HARDWARE TESTING (session started 30 Nov 2026)

The robot is now **GuardianBot v4.5** (branch `feature/v4.5`). The work is bench-testing and building the real robot, not simulation.
Work in `Phase 02 - Final Round/`. Phase 01 is finished; do not change it.

**The guides we follow:** `Phase 02 - Final Round/docs/GuardianBot_v4.5_test_guide.md` (v4.5 changes) and
`Phase 02 - Final Round/docs/GuardianBot_v4.2_sensor_test_guide.md` (the full module-by-module tests)
- Phase A: each module alone on the bench (Dupont leads to Mega 1), tests A1–A13
- Phase B: the same tests again through the perfboard (v4.5: `hardware/electronics_v4.5/`), plus B1 link circuit with the ESP8266
- Phase C: real `mega_body` on Mega 1 + `mega_fake_brain` on Mega 2 (steps 1–11, wheels in the air first)
- Phase S: ESP32-S3 N16R8 (S1 board, S2 OV7670, S3 test-bench page, S4 SG90 tilt servo on GPIO21, S5 link, S6 test bench on the robot, S7 brain dry run)
- Results go in the **Results sheet** at the end of that guide. Record real measured numbers only; never fill in a result that was not reported.

## Hardware on hand
- Mega 1 (tape: robot) runs `mega_selftest`, later `mega_body`. Mega 2 (tape: fake brain / spare).
- 1 × ESP8266 (stands in for the S3 in the link test), ESP32-S3 N16R8 + OV7670, SG90 tilt servo.
- Only 2 of the 8 VL53L0X so far. Other sensors/actuators: GY-50 (L3G4200D, 0x69), OLED 128×32, 2 × HC-SR04,
  QTR-8RC, 2 × TCS3200, N20 encoder motors, 1×4 keypad, LEDs, buzzer, LM2596 5.0 V and HW-319 5.5 V bucks.
- v4.5 uses: 12 V N20s on 2 × Pololu VNH5019 carriers (#1451), 3S LiPo, ONE HC-SR04 (front), ONE TCS3200 (floor).
  The DRV8833, the back sonar, the front TCS3200 and the 7.4 V motor buck are no longer used.
- SG90s: 3 needed (camera tilt, claw grip, claw lift). The M0170 gripper servos are no longer used (v4.3).

## v4.3 claw (added 30 Nov 2026)
- Geared two-jaw claw (grip SG90 = left jaw pivot, 12T m1 gears) + 15 mm lift on two 3 mm steel rods (lift SG90 pushes
  a pin under the carrier ledge). Piece held in the rear pocket. Guide: `Phase 02 - Final Round/docs/GuardianBot_v4.3_claw_guide.md`.
- The team cannot afford 3-D printing: the claw is ALL 3 mm laser-cut acrylic (`hardware/acrylic/claw_parts_3mm.dxf`)
  + bought standoffs/screws/rods. Prefer acrylic plates, standoffs and glued tab-and-slot joints for any new part.
- Source of truth: `hardware/cad/claw_geometry.py` (dimensions) + `claw_acrylic.py` (part outlines). After any change
  run `claw_check.py` (must say "no collisions"), then `make_claw_parts.py`, `draw_claw.py`, `make_acrylic_dxf.py`
  (base holes). CadQuery is not installed on the Windows/VM side: generate in the cloud workspace and copy back.
- Rule: open the jaws only with the lift fully down (open jaws half-lifted touch the lift horn).
- Firmware: Mega SERVO_L (D45) = grip, SERVO_R (D46) = lift. Brain `GRIP_OPEN/GRIP_CLOSED/LIFT_DOWN/LIFT_UP`
  (flash "grip" = open, closed, down, up). Never drive the lift past LIFT_UP.
- Webots model has the claw (claw_lift slider + grip_left/right jaws, centring springs = gear mesh, "pad" material).
  `worlds/guardian_hw_test.wbt` = claw self-test (supervisor, PASS/FAIL). Spins while carrying are limited
  (CARRY_W 2 rad/s, CARRY_WACC 10) in main_controller and the brain firmware: faster spins dropped the piece in Webots.
  Webots can run headless in the cloud workspace (apt install of the R2025a .deb + xvfb-run).
- Nothing printed or tested yet; tightest gaps: grip tab–LiPo 0.9 mm, lift horn–ledge 0.5 mm, grip case–rod base 0.4 mm.

## v4.5 electronics (current, 2 Dec 2026)
- Wiring = `Phase 02 - Final Round/hardware/electronics_v4.5/` (README there): `make_schematics.py`, `perf_deck_v45.py`
  (imports the header placement from `hardware/prototype/perf_layout.py`, now a library), `s3_carrier.py`, `perfroute.py`.
  They read pins from the firmware; rerun after any pin change (need matplotlib + shapely: run in the cloud workspace).
  Deck: 147 wires + 6 bridges; S3 carrier: 30 wires + 3 bridges. v4.4 files are in `versions/v4.4_acrylic_3s/archive/`.
- Motor drivers: 2 × VNH5019. Left PWM D5, INA D7, INB D8, CS A3; right PWM D6, INA D4, INB D40, CS A4.
  19.6 kHz PWM, brake on link loss. VIN straight from VBAT (3S) via VNHP_L / VNHP_R; 100 uF 25 V on each carrier.
  EN/DIAG left open. Logic headers VNH_L (R3C34-39) and VNH_R (R3C20-25): VDD GND INA INB PWM CS.
- Removed: back HC-SR04 (US_B; D40 reused for right INB, D11 free), front TCS3200 (D44, D51 free; brain
  HAVE_FRONT_TCS = false), 7.4 V buck / VMOT. Slot pins are now only D8, D9, D10.
- Battery low = 10.2 V (3S) in mega_body. Re-measure ENC_CPR / KFF / PWM_MIN for the 12 V N20s.
- Servo headers: GRIP = D45, LIFT = D46, TILT = S3 GPIO21 via the T21 pin.
- S3 carrier: DevKitC-1 rows 10 holes apart, J1 = front (camera pins), J3 = rear (GPIO41/42/21); LINK pin 1 empty,
  5 V on PWR from S3PWR. OV7670 mounted upside down (VFLIP/HMIRROR on), camera wires soldered to its cut pins.
- Body: `hardware/acrylic_v4.5/` (cut file, 3-D model, connector clearances). Back ToF on the centre line.
- 1 Dec 2026: the team reported every electronics part bench-tested and working; numbers not yet in the results
  sheet (never invent them).
- 2 Dec 2026: `perf_layout.py` had a note pasted after every """ (commit f1fe78e) so it would not import;
  restored (only that note removed, kept once at the top).

## v4.6 electronics (3 Dec 2026)
- Build guide: `Phase 02 - Final Round/docs/GuardianBot_v4.6_electronics_guide.md` (+ PDF). Drawings:
  `hardware/electronics_v4.6/` (`perf_deck_v46.py`, `s3_carrier.py`, `make_schematics.py`, `perfroute.py`).
- Same circuit as v4.5. Board fits the GENERATED v4.6 mid deck (team's choice, 3 Dec): rear rod holes (-30, +-50),
  ENC_L moved to R29C11-14 (next to TLF). The hand-drawn H1_MID does NOT fit (rods at ~(+-27, +-49)).
- Transistors: flat side to the BACK edge (Q1 2N7000 S in R33C29, Q2 BC547 C in R33C20). Older notes said "front":
  wrong (reversed). BS170 / 2N2222 / S8050 have reversed legs -> flat side to the front.
- Camera upright with a right-angle 2 x 9 header (CAM_VFLIP 0, CAM_HMIRROR 0).

- 7 Dec 2026: NO 2N7000 on hand. Q1 (S3 TX -> Mega RX2) is a BC547 in COMMON BASE: E = ESP_TX (C31), B = Q1_B (C30)
  -> R5 10 k -> +3V3, C = MEGA_RX2 (C29) with R6 10 k to +5V. Both BC547s flat side to the BACK. The old ESP_TX
  pull-up is gone (R5 is the base resistor). Breadboard: Q1 C/B/E in columns 33/34/35, R5 34 -> 37 (3V3 strip).

## Test firmware (all PlatformIO; open `Phase 02 - Final Round/GuardianBot.code-workspace`)
| Folder (under `firmware/`) | Use |
|---|---|
| `selftest/mega_selftest` | Serial menu 1–14, one test per part, prints PASS/FAIL |
| `selftest/mega_fake_brain` | Mega 2 plays the brain over the real link protocol (Phase C) |
| `selftest/esp8266_link_test` | Level-shifter / link check (B1) |
| `selftest/ov7670_mega_test` + `ov7670_grab.py` / `ov7670_live.py` | Camera alive-check on Mega 2 (A12) |
| `selftest/n20_motor_test` + `n20_tester_gui.py` | N20 tester GUI (A13); results in `results/*.json` |
| `selftest/esp32s3_selftest` | First S3 test: flash, PSRAM, camera, tilt servo, link both directions (S5) |
| `esp32s3_testbench` | Wi-Fi page (servo sliders = Grip / Lift) at http://192.168.4.1 (AP `GuardianBot-test`), bench only |
| `mega_body`, `esp32s3_brain` | Competition firmware. Brain has no Wi-Fi (rule 4.2); re-flash it after using the test bench |

Pin map = `firmware/mega_body/pins.h`. Link = 250000 baud, Mega Serial2 (D16/D17) ↔ S3 GPIO41 RX / GPIO42 TX.
Serial monitors at 115200.

## Safety rules to repeat to the user when relevant
- Motors and servos never from the Mega's 5V: motors via the VNH5019s from the fused battery, servos from the 5.5 V buck
  (set it with a multimeter first). Always join battery GND to Mega GND. Unplug USB before rewiring.
- S3 pins are 3.3 V only: anything from the Mega goes through the 1k8/3k3 divider. OV7670 on the S3's 3V3.
  Never use S3 GPIO 35/36/37, 19/20, 0/3/45/46.
- Wheels in the air for the first run of any drive test.

## Conventions when changing code
- `protocol.h`, `cam_ov7670.h`, `colour.h`, `pins.h` are copied into several sketch folders. Edit the master
  (`esp32s3_brain/` or `mega_body/`), copy to the others, then run `firmware/hostcheck/check.sh`.
- If a pin on Mega 1 is damaged, move it in `pins.h` (and its copies) and update the guide + perf wiring docs.
- Calibration values found on the bench (ENC_CPR, PWM_MIN, KFF, ToF offsets, servo angles, camera SWAP/VFLIP/HMIRROR)
  go into the firmware defaults and the results sheet.
- Answer in plain, short English; the team is working at the bench.

## State (2 Dec 2026)
- Branch `feature/v4.5`, last commit `f1fe78e` + the perf_layout.py fix (uncommitted until pushed by the team).
- Pushing to GitHub is blocked from the Claude VM: the team pushes from VS Code (`git push`).
- On the VM side use `git -c core.autocrlf=true` (the Windows checkout is CRLF), or every file shows as changed.
- `_to_delete/` folders hold leftovers moved there for the team to delete by hand.

## 8 Dec 2026: firmware v4.6 changes
- Claw servo limits: GRIP 0-55, LIFT 0-40 (raised 8 Dec from 0-35 / 0-20), clamped in mega_body (pins.h GRIP_/LIFT_*_DEG).
  9 Dec (measured): GRIP 0-50 but 0-30 while LIFT < 11, LIFT 0-34; NOT enforced by the Mega: the team chose mega_body build 47 (0-55 / 0-40 clamps); brain + test bench keep inside the new limits. GRIP_OPEN 30.
  Mega builds 48/49 (claw interlock, one-OLED-row redraw) were reverted 9 Dec (team: build 47 = no wobble + good 1 m).
  Servos on Timer5 hardware PWM (D46 lift, D45 grip) - the Servo library jittered.
- Camera tilt servo limited to 60-90 deg (config.h TILT_MIN_DEG / TILT_MAX_DEG; 90 = maze view, 60 = camera up, TILT_DIR -1).
  9 Dec (measured): 60-115, 79 = level, maze view TILT_DEG_MAZE 108 (= 79 + 28.6 deg CAM_PITCH; check on the maze mark).
- Wheel directions: motor/encoder signs are runtime bits (protocol.h DIR_*), saved in the Mega EEPROM (addr 0 = 0x5A, 1 = bits) by the
  test bench Tests > Wheel directions check (PKT_CONFIG). Default pins.h DIR_BITS_DEFAULT 0x0F (robot drove backwards with the old signs).
  mega_body run-away guard stops a wheel driven hard the wrong way. CTL_RAW_PWM = raw PWM test mode (test bench only).
- Telemetry tcsFront[4] slot renamed diag[4]: [0] dir bits | DIAG_* | fw version 46 << 8, [1]/[2] motor mA, [3] PWM L/R.
- Floor TCS uses classifyTcs() in colour.h (> 40 and 1.4x the other two after white balance); camera keeps classify().
- Test bench v4.6: new Tests tab (robot check, wheel directions, raw motor / PWM_MIN / KFF, speed step, gyro 90 + drift, encoders,
  tilt sweep, beep/LEDs, copyable report). Guide: docs/GuardianBot_v4.6_test_guide.md section 7.
- **RULE (team, 8 Dec): every change and every error found on the robot goes into
  `docs/GuardianBot_v4.6_hw_test_log.md` (newest first), the related guide is updated, and both are committed together
  (branch, user identity, no co-author line; the team pushes).**
- Robot calibration now: dir bits 0x2F (all signs + gyro flipped, no swap), ENC_CPR 613 = TEAM'S CONFIRMED CALIBRATION (9 Dec: "no wobble and perfect calibration, use it for future updates"; now the code default everywhere; 681.1 was tried and rolled back; robot Mega on build 47) (Mega EEPROM 2-3 + S3 prefs),
  KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30, VBAT_CAL 0.786, Mega gyro auto re-zero when still.
- Brain turns: proportional + lag lead (TURN_KP/WCAP/WMIN/LEAD in config.h); the Webots profile wobbled +-20 deg.
- Section 1 (v4.6d): hit-confirmed occupancy (2 hits), ToF free-space carving, S1 map ranges ToF 45 / sonar 25 cm,
  no replan after turns unless the leg is blocked, A* escape zone + no-path escalation. Guide:
  docs/GuardianBot_v4.6_section1_guide.md (algorithm, web page, tuning).
- Web test builds (WEB_DEBUG, not for competition): esp32s3_brain_web / _s1practice, web_debug.h, Wi-Fi GuardianBot-brain,
  OTA envs *_ota (espota 192.168.4.1, auth aprobotix26). Motion sliders (v4.6e): acc 0.6 / brk 0.9 m/s^2,
  turn spin-up 5 rad/s^2, turn speed 1.6 rad/s, saved in prefs acc/brk/tacc/tw.
- Host checks: firmware/hostcheck/check.sh, plus PlatformIO's .ino->cpp prototype conversion (a function defined
  before the custom types breaks it - use a macro).

## 9 Dec 2026: the robot's dimensions are USER-GIVEN (as built)
- The user measured the real robot on 9 Dec 2026. `Phase 02 - Final Round/hardware/as_built/README.md` (+ `make_as_built.py`, 3-D model) is the
  source of truth for sensor positions, heights, track and camera geometry; `config.h` non-SIL values follow it (SIL keeps the v4.6 design).
- Chassis = `hardware/hand drawn acrylic/Latest Cut 2 (as cut).dxf` (team's hand drawing + new mid deck). NOT `hardware/final_cut`, NOT `acrylic_v4.6`.
- Key values: HALF_TRACK 0.0645, R_WHEEL 0.0215 (effective; wheels 44.1), SIDE_PAIR_DX 0.078, ToFs front (72, 0) z 42.55, diagonals
  (54.7, +-49), sides (40 / -38, +-61.6) z 30.1, back (-72, 0) z 88, one front HC-SR04 (69, z 72.7; no back sonar), tilt axis (38, -8, 172.1),
  camera 31.9 from the axis -> (66.0, -8, 156.8) at 0.50 rad, colour sensor (26, -19), line array x 67 centred, weight 917 g.
- The user measures with y FORWARD and x to the RIGHT: convert to the firmware frame (x forward, y left) before using a number.
- If the robot is changed, re-measure with the user and update as_built + config.h + test bench together.
