# GuardianBot v4.6 – hardware test log

Every test on the real robot, every error found, and the change that fixed it. Newest first, one entry per finding.

**Rule (team, 8 Dec 2026):** every firmware change and every error found gets a line here, the related guide is updated, and both go into git in the same commit. The simulation logs work the same way (`docs/sample_*_log.txt`).

**Robot state now:**
- Mega `mega_body` v4.6. Direction bits **0x2F**: all four motor/encoder signs flipped, gyro flipped, L/R not swapped.
- **ENC_CPR 613**, saved in the Mega EEPROM and in the S3 prefs `cpr`.
- KFF 0.15, KP 0.35, KI 4.0, PWM_MIN 30. VBAT_CAL 0.786.
- Claw: grip 0–55°, lift 0–40°. Tilt 60–90°.
- S3: `esp32s3_brain_web` (brain + web page + Wi-Fi upload) for testing; `esp32s3_brain` for competition.

---

## 9 Dec 2026 (night) – new PC, motion defaults, free-floor turn test

No arena available: only the start of Section 1 (gyro zero, first turn, first leg) was run on a free floor. The web page script stopped each run after about 50 cm. No full Section 1 run, so step 2 of HANDOFF section 5 (spins near the exit) is still open.

### New PC: first build and USB upload
- **Seen:**
  - The first `esp32s3_brain_web` build on the new PC stopped with `Failed to install Python dependencies into penv`. Run again, PlatformIO upgraded itself to 6.2.1 and the build worked.
  - The download (compiler, Arduino core **4.0.0**, about 374 MB of libraries for all ESP32 chips) and the unpacking took about 29 min.
  - The upload found no port by itself; it worked with `--upload-port COM12`. After a USB re-plug the S3 came back as **COM11**.
- **Status:** uploaded by USB and verified. The platform is still `stable` in `platformio.ini`, so a new stable release will download everything again.

### v4.6f – web build joins the home Wi-Fi
- **Why:** the PC has one Wi-Fi card. Joining `GuardianBot-brain` cut the PC (and Claude) off the internet.
- **Change** (`web_debug.h`, `platformio.ini`, new `wifi_secrets.example.h`, `.gitignore`):
  - If `wifi_secrets.h` exists (git-ignored, copy of `wifi_secrets.example.h`), the web builds join that network at boot. The OLED shows `WIFI home` + IP for a moment, and the log shows the page address.
  - If the home Wi-Fi is not found in 10 s, the robot makes its own network `GuardianBot-brain` (http://192.168.4.1) as before. The Mega link is kept alive while it waits.
  - New env `esp32s3_brain_web_ota_home` (Wi-Fi upload to `guardianbot-brain.local`; put the IP there if the name is not found).
- **Tested:** the robot joined the home Wi-Fi at **192.168.1.24**. The page, log and sliders worked from the PC. `guardianbot-brain.local` did **not** resolve on this PC, so use the IP.

### Motion defaults pressed
- The values saved on the robot before were **acceleration 0.20, braking 0.60, turn spin-up 1.5, turn speed 0.60** (lower than the v4.6e defaults). **Motion defaults** set 0.60 / 0.90 / 5.0 / 1.60; log: `motion saved: acceleration 0.60, braking 0.90 m/s^2, turn spin-up 5.0 rad/s^2, turn speed 1.60 rad/s`.

### Turns on the spot kick and overshoot
- **Test:** free floor, Section 1 start, leg 1 = turn from 90° to 135°, then drive 672 mm.
- **Seen** (web page samples every 0.15–0.25 s):

  | Turn spin-up / turn speed | Peak turn rate | Heading reached | Then |
  |---|---|---|---|
  | 5.0 / 1.6 rad/s | about 180°/s | about **187°** (52° past) | back to 134° after about 2.5 s |
  | 5.0 / 1.0 rad/s | about **250°/s** | at least **159°** (24° past) | back to 134° after about 1.5 s |
  | 1.5 / 0.6 rad/s | not recorded (the page did not answer for 2.7 s during the turn) | 134.3° after the turn | not reported yet |

  - The user saw the overshoot in the first run.
  - The brain asks for at most the turn speed (1.0 rad/s = 57°/s), ramped up at the spin-up rate (`turnTo`), so the kick comes from the Mega's wheel speed loop (KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30 on the 12 V N20s), not from the brain sliders.
- **Straight legs were good:** cruise about 0.30 m/s, reached in about 0.5 s; heading held within 131–135°. Leg 1 stopped after 0.67 m (as planned) and leg 2 started at the same heading. No `wheel ran the wrong way` warning, so the direction bits 0x2F are right.
- **Left on the robot:** acceleration 0.60, braking 0.90, turn spin-up **1.5**, turn speed **0.60** (S3 prefs).
- **Open:**
  - Look at the Mega speed loop at the start of a spin (PWM_MIN kick, KI wind-up), e.g. with the test bench speed step on a spin.
  - Check the 1.5 / 0.6 turn by eye or with a log.
  - Wheel slip with the new acceleration and braking: not judged yet.

### "link lost - waiting for the Mega" at every start
- **Seen:** `link lost - waiting for the Mega` at 68 s, 299 s, 99 s and 28 s of brain time. Each was logged just before the next `start heading:` line, i.e. when Section 1 was started. The link was OK again right after.
- **Likely cause:** the start (gyro zero, about 1.4 s) stops the link messages for longer than the Mega's link timeout. Not checked in the code yet.

### On the robot after this session
- The S3 was then flashed with the camera fun build "Card Buddy" (branch `claude/compassionate-wescoff-8fd63c`). **Re-flash `esp32s3_brain_web` before the next Section 1 test**, and `esp32s3_brain` for competition.

## 8 Dec 2026 (evening) – Section 1 with the real walls

### v4.6e – wheels slip when starting and stopping
- **Seen:** the wheels slip sometimes on the floor; Section 1 finished in 84 s and 101 s.
- **Cause:** speeding up at 0.8 m/s², braking at 1.2 m/s² and turn spin-up at 8 rad/s² are too much for the grip.
- **Change** (`config.h`, `esp32s3_brain.ino`, `web_debug.h`):
  - New defaults: acceleration **0.6 m/s²**, braking **0.9 m/s²** (planned stops 0.8 × braking), turn spin-up **5 rad/s²**, turn speed 1.6 rad/s.
  - All four are sliders on the web page (Section 1 tab), plus a **Motion defaults** button.
  - They are saved in S3 prefs `acc`, `brk`, `tacc` and `tw`, loaded at boot, and logged as `calibration: acceleration …`.
- **Status:** built and checked on the PC, not yet run on the robot.

### v4.6d – Section 1 crawls, repeats legs, spins with "no path"
- **Seen** (log 8 Dec, 21:19):
  - **Legs in pairs** (1/2, 3/4, 5/6 …): same place, same heading. Half the time it was standing still.
  - **Legs 12–14:** three re-plans in 0.3 s without moving.
  - **Around (1.6, 1.0):** endless "no path" spins. After the map was cleared, the gaps were closed again within 2 s.
- **Causes:**
  1. After every turn it re-planned because the sensors always see something new while turning. So every turn was followed by a second, identical leg.
  2. While driving, the leg was checked with a stricter clearance (9.6 cm) than the planner allows (8.6 cm), so short legs next to boxes were stopped on their first step.
  3. Every single ToF/sonar reading out to 80 cm (ToF) / 40 cm (sonar) became an obstacle. The 25° ToF beam is ±17 cm wide at 80 cm, so hits off box edges were drawn in the middle of gaps, and one wrong reading closed a gap for good.
- **Change** (`esp32s3_brain.ino`, `config.h`):
  - Re-plan after a turn only if its own leg got blocked.
  - The drive check uses the planner's limit (R_HARD).
  - A cell becomes an obstacle only after **2 hits**.
  - **Free-space carving:** a ToF beam that reaches past a marked cell wears it down, and after 4 such beams it is removed (arena walls never are).
  - Map ranges for Section 1: ToF **45 cm**, sonar **25 cm** (`S1_TOF_MAP`, `S1_US_MAP`).
  - Standing next to a box, the first 8 cm of a leg may pass cells as clear as the one it stands on, so it can drive away.
- **Result** (log 8 Dec, 21:48): Section 1 **finished**: 83.6 s, 35 legs, 0 spins; then 101.4 s, 17 legs, 12 spins near the exit.
- **Still open:** the spins near the exit around (0.3–0.5, 0.75–0.9). A map screenshot during a spin is needed to tell real boxes from false readings.

### v4.6c – Wi-Fi upload (OTA)
- **Change:** ArduinoOTA in `esp32s3_brain_web`, `esp32s3_brain_s1practice` and the test bench (password `aprobotix26`).
  - Envs: `esp32s3_brain_web_ota`, `esp32s3_brain_s1practice_ota`, `esp32s3_testbench_ota`.
  - An upload is refused while a run or test is going. When one starts, it brakes and shows `OTA UPDATE` on the OLED.
  - The partition table already has app0/app1.
- **Note:** switching between brain and test bench, the competition build, and the Mega still need USB.

### v4.6c – Section 1 start pose wrong, endless "no path"
- **Seen** (brain log):
  - Start pose (2.195, 0.268) instead of (2.32, 0.13): the right and back ToF read about 12–14 cm long.
  - Then "no path" for ever, because the robot stood closer than R_HARD to an obstacle.
- **Change:**
  - A\* lets the robot use cells within 10 cm of where it stands (at a high cost), so it can drive out.
  - "No path" escalates: back off 6 cm, then forget sensed obstacles within 35 cm → 80 cm → the whole map.
  - The stuck back-off is a real ~8 cm.
  - The start heading from the side ToF pairs is ignored if > 4°.
  - The start pose from the walls is used only if within 6 cm of START; otherwise the mark.
  - New log line `start walls: right … back … front … left … -> x y`.

### v4.6c – `esp32s3_brain_web` build errors
- **Seen:** `'PQ' / 'P2' / 'Seg' / 'CamPose' was not declared`.
- **Cause:** a small function defined early in the sketch moved the function prototypes that PlatformIO inserts above the custom types.
- **Fix:** it became the macro `WEB_LINK_OK()`. The prototype conversion is now checked on the PC with PlatformIO's own converter.

### v4.6c – Section 1 web page
- **Change:** `web_debug.h`, active only in the `WEB_DEBUG` builds; not for competition (rule 4.2).
  - Wi-Fi `GuardianBot-brain` / `aprobotix26`, page http://192.168.4.1.
  - Live map (walls, sensed obstacles, path, sensor beams, robot), Start, "stop after Section 1", speed, STOP, sensors and log.

## 8 Dec 2026 (afternoon) – turning

### Brain turns wobble ±20°
- **Seen:** the 1 m drive and 90° turn were exact on the test bench, but the brain's turns wobbled ±20° around the target.
- **Cause:** the Webots turn profile (4 rad/s, 25 rad/s²) overshoots with the Mega speed loop plus link and gyro lag.
- **Fix:** a proportional turn with a lag lead, the same as the test bench: `TURN_KP` 2.5, `TURN_WCAP` 1.6, `TURN_WMIN` 0.22, `TURN_LEAD` 0.10, and a stop tolerance of 0.7°.

### Heading drift −62° in 10 s
- **Cause:** the gyro bias was taken while the robot moved (6 °/s off).
- **Fix:**
  - The Mega re-zeroes the bias after 1 s standing still with a steady rate.
  - Test bench gyro routines stand still for 1.3 s first.

### Battery read 14.5 V, meter 11.4 V
- **Fix:** `VBAT_CAL` 0.786 in `mega_body`.

### Motor loop overshoot 58–122 %
- **Measured:** PWM 60/110/160/210 → 210/555/912/1205 mm/s.
- **Fix:** KFF 0.15 (was 0.33), KP 0.35, KI 4.0, PWM_MIN 30 (wheels start at PWM 30 left / 44 right).

### ENC_CPR 2800 was 4.5× too big
- **Measured by hand:** one wheel turn = 619 left, 607 right.
- **Fix:** ENC_CPR **613**, sent to the Mega EEPROM by the test bench (bytes 2–3). Drive 1 m is now exact (989 / 1012 mm).

### "Robot turns the wrong way": the gyro was upside down
- **Seen:** at first this looked like a swapped left/right.
- **Real cause:** the gyro is mounted upside down. Hand 90° left read −88.7.
- **Fix:** the gyro-flip direction bit 0x20 (test bench Gyro tab), and left/right un-swapped. Bits are 0x2F.

## 7–8 Dec 2026 – first power-up and test bench

### Claw servo buzzes and turns randomly
- **Cause:** the Servo library's timer interrupt jitter.
- **Fix:** servos on Timer5 hardware PWM (D46 lift, D45 grip). Limits raised: grip 0–55°, lift 0–40°.

### Joystick forward drove backwards; 360° spin never stopped
- **Fix:**
  - Motor and encoder signs became runtime direction bits saved in the Mega EEPROM (test bench Tests → Wheel directions, with **Swap L/R** in software because the robot is built).
  - A run-away guard stops a wheel driven hard the wrong way.

### Camera tilt
- Limited to **60–90°** (`TILT_MIN_DEG` / `TILT_MAX_DEG`). 90 = maze view, 60 = camera up.

### Colour sensor (TCS3200)
- Floor colours use `classifyTcs()`:
  - dark (< 40) = floor;
  - blue or green if > 40 and 1.4× the other two;
  - otherwise junk.
- **To do:** the floor white capture read 15/15/17. Redo it on the white floor.

### Wi-Fi network not showing
- The S3 still had the self-test sketch on it. Upload the test bench.

### S3 ↔ Mega link
- Checked with the S3 self-test `m` (S5). Wiring PNG: `hardware/electronics_v4.6/mega_wiring_v46.png`.
