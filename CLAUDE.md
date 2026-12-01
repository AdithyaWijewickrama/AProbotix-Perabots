# Context for Claude – AProbotix / PeraBots 2026

## Current focus: HARDWARE TESTING (session started 30 Nov 2026)

This session is for bench-testing the real GuardianBot v4.2 parts, not for simulation work.
Work in `Phase 02 - Final Round/`. Phase 01 is finished; do not change it.

**The guide we follow:** `Phase 02 - Final Round/docs/GuardianBot_v4.2_sensor_test_guide.md`
- Phase A: each module alone on the bench (Dupont leads to Mega 1), tests A1–A13
- Phase B: the same tests again through the perfboard (`hardware/prototype/perf_layout.pdf`, `perf_netlist.md`, `perf_wiring.md`), plus B1 link circuit with the ESP8266
- Phase C: real `mega_body` on Mega 1 + `mega_fake_brain` on Mega 2 (steps 1–11, wheels in the air first)
- Phase S: ESP32-S3 N16R8 (S1 board, S2 OV7670, S3 test-bench page, S4 SG90 tilt servo on GPIO21, S5 link, S6 test bench on the robot, S7 brain dry run)
- Results go in the **Results sheet** at the end of that guide. Record real measured numbers only; never fill in a result that was not reported.

## Hardware on hand
- Mega 1 (tape: robot) runs `mega_selftest`, later `mega_body`. Mega 2 (tape: fake brain / spare).
- 1 × ESP8266 (stands in for the S3 in the link test), ESP32-S3 N16R8 + OV7670, SG90 tilt servo.
- Only 2 of the 8 VL53L0X so far. Other sensors/actuators: GY-50 (L3G4200D, 0x69), OLED 128×32, 2 × HC-SR04,
  QTR-8RC, 2 × TCS3200, N20 300 rpm encoder motors + DRV8833 (MC33926 for current sense in the N20 tester),
  1×4 keypad, LEDs, buzzer, LM2596 5.0 V and HW-319 5.5 V bucks, 2S LiPo.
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

## v4.4 electronics (1 Dec 2026)
- The team reports every electronics part bench-tested and working (numbers not yet in the results sheet:
  never invent them).
- Final wiring lives in `Phase 02 - Final Round/hardware/electronics_v4.4/` (README there):
  `make_schematics.py` (5 sheets, matplotlib), `perf_deck_v44.py` (deck, imports the v4.2 placement from
  `hardware/prototype/perf_layout.py`), `s3_carrier_v44.py` (5x7 cm S3 carrier), `perfroute.py` (router + drawings).
  All read the pins from the firmware; rerun them after any pin change (they need matplotlib + shapely, which are
  not on the Windows/VM side: run them in the cloud workspace and copy the outputs back).
- v4.4 = 3S pack: third buck LM2596 #2 set to 7.4 V (BK7in R3C44-45, BK7out R5C46-47) feeds the DRV8833 (net VMOT).
  The DRV8833 must never see VBAT (12.6 V > its 10.8 V max). `VBAT_LOW_MV` in mega_body.ino is still the 2S value 6800
  (3S = 10200), not changed until the team confirms the pack.
- Servo headers: GRIP = D45 (was SV_L), LIFT = D46 (was SV_R), TILT = S3 GPIO21 via the T21 pin.
- S3 carrier: DevKitC-1 rows 10 holes apart (25.4 mm), J1 = front (all camera pins), J3 = rear (GPIO41/42/21).
  LINK pin 1 stays empty; the S3 gets 5 V on PWR from the deck's S3PWR.
- Versions website: `versions/v4.4_acrylic_3s/spec.yaml` (+ `gallery:` of the wiring pictures, shown on the card).

## Test firmware (all PlatformIO; open `Phase 02 - Final Round/GuardianBot.code-workspace`)
| Folder (under `firmware/`) | Use |
|---|---|
| `selftest/mega_selftest` | Serial menu 1–14, one test per part, prints PASS/FAIL |
| `selftest/mega_fake_brain` | Mega 2 plays the brain over the real link protocol (Phase C) |
| `selftest/esp8266_link_test` | Level-shifter / link check (B1) |
| `selftest/ov7670_mega_test` + `ov7670_grab.py` / `ov7670_live.py` | Camera alive-check on Mega 2 (A12) |
| `selftest/n20_motor_test` + `n20_tester_gui.py` | N20 tester GUI (A13); results in `results/*.json` |
| `selftest/esp32s3_selftest` | First S3 test: flash, PSRAM, camera, tilt servo, link loopback (new, not yet committed) |
| `esp32s3_testbench` | Wi-Fi page (servo sliders = Grip / Lift) at http://192.168.4.1 (AP `GuardianBot-test`), bench only |
| `mega_body`, `esp32s3_brain` | Competition firmware. Brain has no Wi-Fi (rule 4.2); re-flash it after using the test bench |

Pin map = `firmware/mega_body/pins.h`. Link = 250000 baud, Mega Serial2 (D16/D17) ↔ S3 GPIO41 RX / GPIO42 TX.
Serial monitors at 115200.

## Safety rules to repeat to the user when relevant
- Motors and servos never from the Mega's 5V: motors via DRV8833 + fuse from the battery, servos from the 5.5 V buck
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

## State at the start of this session
- Last commit: `1fcb05b` (28 Nov 2026). Simulation and Phases A–F of the sim test plan are done (`docs/TEST_PLAN.md`).
- Uncommitted: sensor test guide (+ Phase S), firmware README, workspace, new `firmware/selftest/esp32s3_selftest/`,
  `hardware/cad/draw_lift_options.py` and three new images in `docs/images/`, plus all the v4.3 claw work.
- No bench results recorded yet in the results sheet.
