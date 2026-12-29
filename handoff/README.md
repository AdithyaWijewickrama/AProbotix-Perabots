# Hand-off for Codex – GuardianBot open problems (10 Dec 2026, night)

Written by Claude (coordinating session) for an AI coding agent picking up the work on this PC.
Team: AProbotix, PeraBots 2026 final round. The team works at the bench; answer them in plain, short English.

## 1. Start here (read in this order, keep reads small)
1. This file.
2. `Phase 02 - Final Round/docs/GuardianBot_v4.6_open_errors.md` – error tracker (E1–E10).
3. `Phase 02 - Final Round/docs/GuardianBot_v4.6_hw_test_log.md` – every test, **newest first**; read only the top ~10 entries.
4. `CLAUDE.md` and `HANDOFF.md` at the repo root – background, wiring, safety rules (older, but the rules still hold).
5. Graph of the code: `Phase 02 - Final Round/graphify-out/GRAPH_REPORT.md` (tool `graphify`, run from `Phase 02 - Final Round/`).

Code state: this branch `handoff/codex-2026-12-10` = `main` + the newest Section 2 log (`bf93485`) + camera floor fix (`1f710cd`).
Nothing on this branch is untested code except `1f710cd` (one camera threshold).

## 2. The robot (GuardianBot v4.6)
- **Mega 2560** runs `firmware/mega_body` (build 50: motors via 2 × VNH5019, encoders, gyro, ToFs, sonar, servos). Link to the brain: Serial2 250000 baud, binary frames in `protocol.h`.
- **ESP32-S3** runs the brain `firmware/esp32s3_brain`, PlatformIO env **`esp32s3_brain_web`** (web page + Wi-Fi; the team competes with this light web build). Now on the robot: **brain v4.6x18 + floor<60 (`1f710cd`)**, camera tiles ON (`CAM_TILES 1`).
- **Test bench** firmware `firmware/esp32s3_testbench` (replaces the brain on the S3; Camera tab with live tuning). Re-flash the brain after using it.
- Robot web page: http://192.168.1.24 (home Wi-Fi). PC camera view: `firmware/tools/cam_live.html`. Run recorder: `firmware/tools/s1_run_logger.py --start --full [--live --cam]` (the team cannot copy logs; the agent starts and records runs). Run logs: `Phase 02 - Final Round/docs/runs/`.
- Uploads: brain over Wi-Fi env `*_ota_home` (fails below ~11.2 V battery) or USB (S3 on COM11 last time; unplug the S3 5 V PWR lead while on USB). Mega only by USB, only with the team's OK. PlatformIO: `C:\Users\Admin\.platformio\penv\Scripts\pio.exe`.
- Host compile check: `firmware/hostcheck/check.sh` with `C:\Program Files\Webots\msys64\mingw64\bin` on PATH.
- Calibration in use (do not change without the team's OK): ENC_CPR 613, R_WHEEL 0.0218, HALF_TRACK 0.0645, dir bits 0x2F, KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30 (Mega), as-built geometry (`hardware/as_built/README.md`), ToF offsets = code defaults, body radius 85 mm.
- Arena: Section 1 boxes (2.44 × 1.22 m), Section 2 maze 9 × 4 cells of 25 cm, Section 3 board + line. **Real maze tiles (team):** BLUE c2r3, c4r1, c7r4, c8r2; GREEN c5r3, c9r1.

## 3. Open problems, most urgent first

### P1 – Wheels do not move at all (runs 17, 18, 19) – HARDWARE, blocks everything
- Start turn runs 12 s with PWM L −196 / R +196 (±208 in 17/18); gyro peak 1–8 °/s; encoders stay at eL −4, eR 0. Run 16's Section 3 turn (PWM 208, 5 °/s) was the first sign.
- Mega link is up and it reads the battery (11.37 V), so the Mega is alive. **Both** motors get no drive → shared cause: battery power to the two VNH5019 carriers (fuse / switch / plug / VNHP wires), shared GND, or the carriers.
- Same brain drove fine in run 16's maze → not a code change.
- Next (team at the bench): wheels in the air, drive via `/api/wheels`, measure VIN on both VNH5019s with a multimeter; re-seat the battery plug and motor power wires. The Section 2 Claude session was about to run this test ("lifted").

### P2 – Camera cannot count maze tiles (runs 12–16)
- With auto exposure the black floor showed at 45–55 % brightness with a colour cast; tile signal ≈ noise. Per-pixel votes (run 12) gave 21 mostly false tiles; per-cell means (v4.6x13+) gave none.
- v4.6x17 **locks the camera** (auto exposure / gain / white balance off, team's test bench values) and new hue limits: green 117–134° (sat ~64 %), blue 209–254° (sat ~33 %) on the bench. Run 16 with it: 0 tiles; cell means still 0–27 % saturation. `1f710cd`: floor counted only below max 60 (run 17 had false GREEN on the green-tinted black floor) – untested in a maze run (runs 17–19 never drove, P1).
- Fallback that worked: floor colour sensor (TCS3200) tiles, `CAM_TILES 0` (run 11: full mission 436.6 s, "the run went well").
- Files: `esp32s3_brain/cam_ov7670.h` (registers), `colour.h` (classify), brain `look()` / camera vote code, `config.h` `CAM_TILES`.

### P3 – Section 2 map closed every c6/c7 edge (run 16)
- 159 s exploring c1–c6 only, "no path?? stuck at c6 r4", Section 2 ended with blue 0 green 0 → all Section 3 clues unusable. There is no wall there in the real maze. Cause unknown (false wall marks from ToF / camera / wall-fix logic). Log: `docs/runs/2026-12-10_v46x18_cam_run16.*`.

### P4 – Floor sensor found no tile either (run 16)
- Even the TCS3200 decided no tile in run 16 (it did in run 11). Check thresholds (`classifyTcs` in `colour.h`, white balance) and whether the robot stood on tiles at all (it never reached c7–c9).

### P5 – S3 restarts (watchdog / brown-out / crash)
- Run 13: watchdog restarts every 50–130 s while the web page was open → v4.6x14 lighter page + terminal live view.
- Run 16 Section 3: WATCHDOG restart ~265 s (heap 13 KB, largest block 7.7 KB) – memory pressure.
- E1: brown-outs; S3 5 V pin 4.6 V at idle (≈3 Ω in the 5 V/GND path, Dupont joints suspected) → hardware steps in the tracker.
- E3: `WebServer.handleClient()` inside the 20 ms loop can block up to 2.1 s → "link lost – waiting for the Mega", skipped Mega packets. Proposed fix: web server + OTA in their own core-0 task, or Wi-Fi off at START (rulebook bans external transmitting equipment during an attempt – confirm with the organisers).
- E10: Wi-Fi uploads fail at low battery; S3 silent after USB flash until RST.

### P6 – Section 3 board reading
- Run 10: ToF inspection found 0 pieces with 4 on the board (inspection log lines added since).
- Camera board look saw 3 of 4 pieces (run 11). Likely cause: camera-angle search range too narrow (9.7°–18.9°) and the old green range; the camera session planned to measure the real angle at the bench. Line following on the tape centre is confirmed OK.

### P7 – Smaller items
- E7 left-rear ToF reads short beyond 60 cm (probably tilted) – team to level it and re-run `sensor_cal.py`.
- E9 `check.sh` fails when a local `wifi_secrets.h` exists (test bench WiFi stub).
- E6 simulation-only: stuck check misses a low obstacle (needs Webots; ask the team first).

## 4. Rules the team set (please keep them)
- Commit as `AdithyaWijewickrama <adithyawi3@gmail.com>`; **no AI co-author line**. Work on a branch; push only when the team asks.
- Every change and every error goes into `docs/GuardianBot_v4.6_hw_test_log.md` (newest first) and the tracker; record only real measured numbers.
- Run the robot only when the team asks; wheels in the air for first motor tests. Motors/servos never from the Mega 5 V. S3 pins are 3.3 V only.
- Shared headers (`protocol.h`, `pins.h`, `colour.h`, `cam_ov7670.h`): edit the master (`esp32s3_brain/` or `mega_body/`), copy to the others, run `check.sh`.
- No Webots runs and no video tools unless the team asks. Keep reads small (grep, newest log entries only).

## 5. Who else is working
Claude Code sessions on this PC (Section 2 main, Section 3, Camera) may still be open. Only one agent may upload to or run the robot at a time: tell the team before taking the robot, and say when you are done.
