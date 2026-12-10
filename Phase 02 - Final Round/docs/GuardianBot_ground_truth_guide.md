# GuardianBot – ground-truth tests (team guide, no Claude needed)

Compare what the robot's firmware says with what you measure with tape, a marked line or a multimeter.
First done on 10 Dec 2026 (results in `docs/GuardianBot_v4.6_hw_test_log.md`, data in `docs/ground_truth/results.json`).

## Start

1. **Charge the battery** (≥ 11.5 V). A low battery caused S3 brown-outs and failed Wi-Fi uploads.
2. The brain must run a **web build v4.6s or newer** (`esp32s3_brain_web`; it has the test-drive commands).
3. PC on the same Wi-Fi as the robot. Keep the robot's web page **closed** during moves.
4. Run:
   ```
   cd "Phase 02 - Final Round/firmware/tools"
   python truth_gui.py
   ```
   The top line shows the robot: link, battery, pose, encoder ticks. **STOP** brakes at once (and restarts the brain).

## Tests

| Section | What you do | What you type in the table (double-click "real") |
|---|---|---|
| Moves | Mark the start: tape across the floor at the wheel axle + a line along the robot's side. Press +500 / +1000 / −500 / ±90 / 180 / 360 / square. | distance the axle moved (mm), sideways (mm, + = left), angle (deg, + = left / anticlockwise) |
| Battery | Multimeter on the battery leads, type the volts, press record. | – (typed before) |
| ToF / sonar | Flat target at a known distance from the sensor faces, type cm, press record. | – |
| Encoders | Wheels free, "start count", turn each wheel exactly N turns forward by hand, type N, "stop + record". | – |
| Gyro | "drift 60 s" with the robot still; or "hand turn start", turn it by hand against a marked line, "hand turn stop". | real angle for the hand turn |
| Wheels | **Wheels in the air**, type a speed, "run 3 s". Shows left vs right speed. | – |
| Section 1 | Place the boxes (layout seed17 = `docs/sim/seed17_placement.svg`; type missing boxes, e.g. `10`), robot on START, "start Section 1 + record". At the end it checks the robot's map against the real boxes. | – |

Colours in the table: green < 2 % error, amber 2–5 %, red > 5 %.
**Charts** rebuilds the website page (`versions/_site/ground_truth.html`) and opens it: firmware vs real bars, ToF vs distance,
the drive path vs the real end point, wheel speed and heading during each move, battery.

## What the numbers mean

- Drives too long/short by the same % every time → wheel radius (`R_WHEEL` in `esp32s3_brain/config.h`, non-SIL). 10 Dec: 1–2 % short → 0.0215 → 0.0218.
- Spins wrong by a %, different per direction → gyro scale (`GYRO_K_CCW` / `GYRO_K_CW`). 10 Dec: correct within 0.7 %.
- Encoder angle wrong but gyro right → wheel size or `HALF_TRACK` (heading comes from the gyro, so it matters less).
- Sideways drift with a straight end angle → the robot turned early in the drive (start alignment / start jerk).
- Section 1 map check: boxes "median 0–2 cm" = pose good; "ghost" cells next to boxes = ToF beam width (not pose).
- Change calibration only after 2+ consistent tests, and write the change in the hw test log.

Command-line version of every button: `python truth_test.py` (see its help text); map check alone: `python s1_map_check.py <map> --skip 10`.
