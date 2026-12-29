# GuardianBot v4.6 – full test guide (everything connected)

## G9 Live R3 · 29 December 2026

Wi-Fi: the robot and the PC both use `SLT-Fiber-2.4G_0af8` (not the 5G name). Page: http://guardianbot-brain.local, or the IP on the OLED (192.168.1.32 on 29 Dec; it can change). A battery reading of exactly 11.79 V means "11.79 V or more": it is the top of the Mega's scale.

First robot run, 30 December: Section 1 (K1 + K2) finished in 49.0 s, opening entered on the second try. First maze run (K2 + K3): exit in 212.8 s. No blue or green tiles were placed; the red pad was missed because the white calibration was missing. First Section 3 run (R4, K1 + K3): END reached in 72.0 s, but only 64 % of the drive steps were on the tape. R5 steers on the tape: 98 % of the drive steps, END in 73.0 s. R6 opens the claw to 50 deg at the release (lift raised first) and, after exploring the maze, may drive back once or more to measure an opening on the counted route from the front ("route check" in the log): that is not a fault. First R6 maze run: right 5, left 4, 17 steps (correct) in 248.9 s, about 64 s of it for one route check. R7 skips the check when the opening is already certain ("is sure" in the log). First R7 full run: Section 1 in 56.8 s, maze in 185.1 s with the right turn count; Section 3 stopped because no white calibration was saved. Always check `white` after K3. After a run the log line "line following: N of M drive steps on the tape" should be about 90 % or more.

**Before every maze run:** do K3 on white paper, then open http://guardianbot-brain.local/api/col. `white` must be about 85 / 80 / 99. If it shows 300 / 300 / 300, the robot has no white calibration and reads every tile as floor.

Section 3 alone (R4): open `http://guardianbot-brain.local/api/clues?b=2&g=3&r=5&l=4` with your own numbers (blue, green, right, left; 1-9, all different) while the robot is idle. Put the board pieces to match: blue on the b and r positions, green on the g and l positions. Put the robot in the exit cell facing the exit, then press K1 + K3.

New Section 1 map: the opening is 24 cm wide and starts 4.8 cm from the left wall (x 5.4 to 29.4 cm). The maze moved left with it. Before the first run, measure the left wall piece. The exit tape stays at x 221 cm. First test: K1 + K2 (field only), then K2 + K3 (maze only).

The [build status](http://guardianbot-brain.local/api/build) should show `G9-live-1230-r7`, `liveMaps=true`, `floorOnly=true`, `S1_STUCK_CHECK=0` and `MAZE_UNREAD_RESCAN=0`. Refresh the [live maze](http://guardianbot-brain.local/#maze) with Ctrl+F5 if the previous page is still open. The obstacle map refreshes at intervals of at least four seconds while idle. Allow 20 seconds to check multiple updates.

For the uncoloured practice maze, start at the entrance using K2 + K3. Record distinct cells, repeat entries and elapsed time. Compare all 36 cells and the walls at H2–H3 and I3–I4 with the physical layout. A dashed red edge means travel was blocked but the wall is unconfirmed. It does not count as an opening for turn clues. Ignore tile counts for this layout.

Use the **guardian_live** PlatformIO environment for full-course Wi-Fi practice. The project calls for radio-off firmware at the event. The network settings come from the ignored local header. The idle OLED shows the address. On the same Wi-Fi, open [GuardianBot](http://guardianbot-brain.local/) or [the verified address](http://guardianbot-brain.local/). Refresh an old test bench tab. Quick Drive belongs to the previous firmware.

Press the listed keys together, then release them. Keep the robot still for 1.4 seconds at start. K4 acts immediately.

| Keys | Action |
|---|---|
| K1 | Normal full run from START |
| K2 | Faster full run |
| K3 | Save white balance with white paper underneath and in front |
| K4 | Stop and restart the ESP |
| K1 + K2 | Obstacle field only, from START |
| K2 + K3 | Maze only, from the entrance throat facing into the maze |
| K1 + K3 | Board only, from the maze exit cell with saved clues |
| K1 + K2 + K3 | Stationary self-check and saved clue display |

The two maps show the obstacle field and the 9 × 4 maze. Click Maze to jump to it. During runs, updates use snapshots. The Section 1 checkbox applies only to browser starts. The floor sensor reads tiles during travel. If three agreeing readings are unavailable after 15 more frames, the cell remains unknown. Exploration skips wall-only visits. If every exit route is blocked, recovery can check a disputed edge for up to six more frames. The camera is used in Sections 1 and 3 and paused in the maze.

Use this after the deck, the S3 carrier and every module are wired (`docs/GuardianBot_v4.6_electronics_guide.md`).
It replaces the v4.5 test guide for v4.6. What changed since v4.5:

- **Link shifter:** a BC547 common-base transistor (Q1), not a 2N7000.
- **Floor TCS3200:** OE is tied to GND, and there is no LED pin (D43 is not wired; its LEDs are always on).
- **Camera:** mounted upright (`CAM_VFLIP 0`, `CAM_HMIRROR 0`).
- **Claw limits (9 Dec, measured by the team):** GRIP 0–50 (0 = closed, bigger = more open) but **only 0–30 while the lift is below 11**; LIFT 0–34 (0 = down, bigger = up). **The Mega (build 47, team's choice 9 Dec; build 50 = 47 with the OLED off) does NOT enforce these:** it still clamps to the older 0–55 / 0–40. The brain (GRIP_OPEN 30, LIFT_UP 20) and the test bench (sliders 0–50 / 0–34, grip ≤ 30 while lift < 11) stay inside them; never ask for more by hand. The Mega clamps every command to its limits, and drives both servos with Timer5 hardware PWM (no jitter). The positions used are saved on the test bench Calibrate tab.
- **Test bench guide:** `docs/GuardianBot_v4.6_testbench_guide.md` (every tab, the Gyro tab, claw servo checks).
- **Camera tilt limit (9 Dec, measured):** 60–115° (60 = up stop, **79 = level**, 115 = down stop). Maze view = 28.6° down = **108** (`TILT_DEG_MAZE`; was 90 = only 11° down). Check the camera sits on its maze mark at 108. The brain, the test bench and the self-test all stay inside it.
- **Wheel directions (8 Dec):** the motor and encoder signs are no longer fixed in the code. The test bench's **Tests → Wheel directions** check measures them and saves them in the Mega's EEPROM. Until then `mega_body` uses `DIR_BITS_DEFAULT 0x0F` in `pins.h` (all four flipped, because the robot drove backwards with the old signs). The Mega also stops a wheel that is driven hard but turns the wrong way (run-away guard).
- **Floor colour rule (8 Dec):** blue / green on the floor TCS3200 = more than 40 after white balance and 1.4 × the other two (`classifyTcs` in `colour.h`).
- **Gyro:** has its own test and calibration sketch, `firmware/selftest/l3g4200d_test`.

Work top to bottom. Don't skip a stage: each one assumes the one before it passed. Write the numbers in the results sheet at the end.

**Safety, every time:**
- Wheels in the air for every motor test (a box under the base).
- Battery switch **off** while you plug or unplug anything.
- Never power the Mega from USB while the battery switch is on. After the first upload, use a **data-only** USB cable.
- Unplug the S3's **PWR** 5 V lead while the S3 is on USB.
- Keep a hand on the battery switch the first time the motors or servos move.
- Take the claw horns off for the first servo test.

---

## 0. Tools

- Multimeter (beep, DC V)
- 3S LiPo, charged (12.0–12.6 V), with the 5 A fuse and switch
- USB cables: one for the Mega (data-only), one for the S3
- White paper, black tape, red / green / blue paper
- A box for distance tests, a ruler, a tape measure
- A turntable for the gyro: lazy susan, office-chair seat or rotating plate
- PC with PlatformIO (VS Code) and Python 3 + `pyserial`

---

## 1. Cold checks (battery off, nothing powered)

1. **Look:** no solder bridges, no loose strands, the electrolytics and the two BC547s the right way (both BC547s **flat side to the back edge**).
2. **Beep test** (meter on continuity, battery unplugged): none of these must beep against each other:
   - VBAT (BAT pin 1)
   - +5V (BUS pin 1)
   - +5V5 (GRIP pin 2)
   - +3V3 (LINK pin 5)
   - GND (BUS pin 2)
3. **Beep the GND:** BAT pin 2, BUS pin 2, a VNHP pin 2 and the Mega's GND pin must all beep together.

**Pass:** no rail shorted to GND or to another rail; all GNDs joined.

---

## 2. Power-up, a stage at a time

If anything gets hot, smells or a voltage is wrong: **switch off at once** and find the cause before going on.

| Stage | Plugged in | Switch on and measure | Pass |
|---|---|---|---|
| 2.1 | Battery harness only | VBAT at BAT and at VNHP_L / VNHP_R pin 1 | 9.6–12.6 V |
| 2.2 | + both bucks | turn the trimmers: LM2596 at BUS pin 1–2; HW-319 at GRIP pin 2 to GND | **5.00 V** and **5.50 V** |
| 2.3 | + the Mega (upside-down) | Mega power LED on; +5V | still about 5.0 V |
| 2.4 | + the S3 on its carrier, PWR plugged in, LINK plugged in | +3V3 at LINK pin 5 | 3.2–3.4 V; the S3's power LED on |

Upload `firmware/selftest/mega_selftest` to the Mega **with the battery off** (USB only, S3 PWR unplugged). From here on, use the data-only cable with the battery on.

---

## 3. Mega self-test (`firmware/selftest/mega_selftest`, 115200 baud)

Open the serial monitor at **115200**, type a test number and press **Enter**. Enter again stops a running test.

Plug in the modules **one group at a time** (battery off), then run that group's tests:
1. I2C (ToF, gyro, OLED)
2. sonar, QTR, TCS
3. encoders
4. VNH5019 logic, then their VIN (**logic before VIN**)
5. servos
6. keypad, LEDs, buzzer

| # | Test | Pins | Do | Pass |
|---|---|---|---|---|
| 1 | I2C scan | SDA D20, SCL D21 | type 1 | `0x29` (ToF, before addressing), `0x69` (gyro), `0x3C` (OLED). Nothing else, no hang |
| 2 | 8 × VL53L0X | XSHUT D30–D37 | put a box in front of each sensor at 100 mm, then 300 mm | all 8 get their own address (0x30–0x37); each reads within ±15 mm. The order is front, FL, FR, LF, LR, RF, RR, back. If two swap, swap their XSHUT leads |
| 3 | Gyro GY-50 | I2C 0x69 | robot still, then turn it 90° left by hand | bias steady; the 90° turn reads 85–95°, positive for left. Full calibration is in section 4 |
| 4 | OLED 128 × 32 | I2C 0x3C | type 4 | the test text shows |
| 5 | HC-SR04, front only | TRIG D39, ECHO D10 | box at 200 mm in front | reads 190–210 mm; more than half the pings echo |
| 6 | QTR-8RC | D22–D29, LEDON D38 | robot on white, then each sensor over black tape | white: all 8 short (100–600 µs); black: long. Sensor 1 = right-most from behind |
| 7 | TCS3200, floor only | S2 D41, S3 D42, OUT D50 | white, then red, then green paper under it | clear > 50 on white; red / green paper shows `red?` / `green?`. The test also drives D43 (`LED D43`); ignore that, nothing is on it |
| 8 | Encoders, by hand | left D2 / D3, right D18 / D19 | turn each wheel forward 10 turns by hand | both count **up** going forward; 10 turns is roughly 10 × `ENC_CPR`. Counts down: swap that encoder's A and B leads |
| 9 | Motors, **wheels in the air** | left PWM D5, INA D7, INB D8, CS A3; right PWM D6, INA D4, INB D40, CS A4 | type 9, hand on the switch | each wheel 2 s forward then 2 s back; its encoder counts the right way; `CS ~… mA` shows a current. It uses the same direction bits as `mega_body` (the menu prints them). Wrong way: fix it with the test bench direction check (section 7) |
| 10 | Servos (+5V5 rail) | GRIP D45, LIFT D46 | horns off the first time, then on | GRIP sweeps 0 ↔ 55, LIFT 0 ↔ 40, smooth, no buzzing at the ends (watch for a mechanical stop). With the horns on: GRIP 0 = closed, bigger = more open; LIFT 0 = down, bigger = up. The "spare" sweep on D12 is for the bench only; nothing is on it on the robot |
| 11 | Keypad | K1–K4 = D47, D48, D49, D53 | press each key | each key shows, once per press |
| 12 | LEDs + buzzer | blue A1, green A2, buzzer D9 | type 12 | both LEDs light; the buzzer beeps |
| 13 | Battery | A0 (20 k / 10 k) | meter on BAT at the same time | **9.0–12.8 V**, within 0.1 V of the meter |
| 14 | Link echo | Serial2 D16 / D17 | used with the S3 link test (section 6, S5) | – |

---

## 4. Gyro calibration (`firmware/selftest/l3g4200d_test`, 115200 baud)

The gyro is on the robot's I2C bus, so upload this sketch to the **Mega** (PlatformIO env `l3g4200d_test`). Leave it powered for **2 minutes** first, so the chip warms up.

1. **Test 7**, self-test: **pass**.
2. **Test 2**, bias and noise, robot dead still: bias under 300 counts, noise under 45 counts. Then **test 8** to save.
3. **Test 5**, scale:
   - Put the robot **flat** on the turntable, with a tape mark.
   - Give the USB cable plenty of slack.
   - Type 2 (turns), press Enter, turn **2 full turns left only**, slowly and steadily, stop on the mark, press Enter.
   - **Pass:** within 2 % of 720°. If it's more than 2 % off, copy the printed `GYRO_SCALE` line into `firmware/mega_body/mega_body.ino`.
4. **Test 4**, 90° turn: reads 88–92°.
5. **Test 6**, drift, robot still for 60 s: under 2 °/min after the warm-up. The robot re-learns the bias whenever it stands still, so small drift is fine.
6. **Test 8**: save.

Upload `mega_selftest` or `mega_body` again afterwards.

---

## 5. Motor numbers (`ENC_CPR`, `KFF`, `PWM_MIN`)

> **The robot has a 6 V N20 pair on a regulated 6 V motor supply.** `mega_body` build 52 allows full PWM (`PWM_MAX` 255),
> so check the motor supply reads 6 V with a multimeter first. Never feed these motors from the 3S pack directly.
> Test bench calibration (Hold to run ±120, Find PWM_MIN, Measure KFF at PWM 40/65/90/120) stays at PWM 120 or below.
> Values in use, measured 11 Dec 2026: 897 CPR, PWM_MIN 54, KFF 0.22.

`firmware/mega_body/mega_body.ino` still has the old motors' values (`ENC_CPR 2800`, `KFF 0.33`, `PWM_MIN 18`), and `firmware/esp32s3_brain/config.h` has `ENC_CPR 2800`. **Measure them; don't guess them.**

1. Use the tester in `firmware/selftest/n20_motor_test` with its own **MC33926** carrier, on the 3S pack through the fuse and switch. The robot's VNH5019s are not a tester option. Wiring: `docs/images/n20_motor_tester_mc33926_schematic.png`.
2. `pip install pyserial`, then `python n20_tester_gui.py`. Pick:
   - the port and driver **MC33926**;
   - the channel and motor name;
   - the battery voltage;
   - **Max % = 95**.
3. Run tests 1–5 on each motor: encoder, speed sweep, step, torque (wheel radius 21.5 mm), steadiness.
4. **Compare motors** gives `ENC_CPR`, `PWM_MIN` and `KFF`. Put `ENC_CPR` in **both** files, then upload again.

(The test bench's **Drive 1 m** in section 7 checks `ENC_CPR` on the robot itself.)

---

## 6. ESP32-S3 and camera (`firmware/selftest/esp32s3_selftest`, 115200 baud)

S3 pins are **3.3 V only**. Upload with PlatformIO (16 MB flash, OPI PSRAM are set in `platformio.ini`), **S3 PWR unplugged** while on USB.

Keys in the monitor:
- **i** info; **p** PSRAM test
- **c** camera; **s** signal check; **r** register check; **d** fix attempt; **f** clock speed step
- **t** tilt servo
- **l** loopback; **m** listen to the Mega
- **?** help

| Step | Do | Pass |
|---|---|---|
| S1 board | **i**, then **p** | `flash 16 MB PASS`, `PSRAM 8 MB PASS`, PSRAM test 0 bad |
| S2 camera | **c** | `PID 0x76 PASS`; the text picture changes when you move your hand; red / green / blue paper gives the highest number in `average R G B`. No picture: **s**, then **r** |
| S3 tilt | **t** (tilt SG90 on T21 = GPIO21, powered from +5V5) | 90° → 75° → 60° → 75° → 90°, smooth; **60° = camera tilted UP**; the camera wires don't pull or catch over the whole range |
| S4 loopback | unplug LINK, jumper the carrier's GPIO42 to GPIO41, press **l** | 2000 of 2000 |
| S5 link through the BC547 | remove the jumper, plug LINK back in. Upload **`mega_body`** to the Mega and switch the battery on. The S3 stays on USB with **PWR unplugged**. Press **m** for 10 s while you press K1–K4 and turn a wheel by hand | about 50 messages/s, 0 bad, at most 2 lost, every key `yes`, `wheel turned: yes`. The Mega's blue LED blinks for the whole 10 s |

**If S5 fails** (S4 passed):
- Meter, Mega running `mega_body` and the S3 running, both idle: Mega **D17** (RX2) ≈ **5 V**; S3 **GPIO41** ≈ **3.2 V**.
- D17 stuck near 0 V, or data garbled: check Q1 is flat side to the back (E at C31, B at C30, C at C29) and that R6 (10 k to +5V) is there.
- D17 always 5 V and no data: Q1's base (C30) is not at 3.3 V through R5, or ESP_TX isn't reaching Q1's emitter (R33 C31).
- GPIO41 at 5 V: **stop**, the TX2 divider is wrong (1k8 / 3k3).
- Nothing at all: the LINK cable is crossed. Pin 1 is empty at both ends; 3 = ESP_RX (GPIO41), 4 = ESP_TX (GPIO42).

---

## 7. The whole robot, on the test bench page

1. Mega: upload **`mega_body`** by USB. The page shows "mega_body build 50" (build 47 with the OLED redraw off; the OLED shows its start-up line and then stays still). Build 47 is the same with the OLED on. Build 46 works too, but then the claw can't do full range or OFF.
2. S3: upload **`esp32s3_testbench`**. Over Wi-Fi use `esp32s3_testbench_ota_home` (robot on the home Wi-Fi) or `esp32s3_testbench_ota` (PC on GuardianBot-test). The OTA name is `guardianbot-brain`, the same as the brain web build and the fun sketch.
3. **Home Wi-Fi** (v4.6f, needs `esp32s3_brain/wifi_secrets.h`): the robot joins it and shows its address on the OLED. Open that address. If the home network isn't found in 10 s, join Wi-Fi **GuardianBot-test** (password `aprobotix26`) and open **http://192.168.4.1**.

**Wheels in the air first.** Open the **Tests** tab and work down it. Each result goes into the **Report** box at the bottom: press **Copy report** and send it.

| Test | Do | Pass |
|---|---|---|
| 1 Robot check | robot still, press nothing, **Run robot check** (3 s) | every line PASS. WARN lines say what to look at |
| 2 Wheel directions | **Spin LEFT wheel**, watch it, answer Forward / Backward / Did not turn; same for the right; **Save to the Mega**; spin each again; **Verify: forward 1 s** | after saving, both wheels turn forward and count up; Verify PASS and the robot really moved forward. **Do this before any driving.** |
| 3 Motors | hold **Hold to run** at a few PWM values (max ±120, 6 V motors), each wheel; then **Find PWM_MIN** and **Measure KFF (6 s, PWM 40/65/90/120)** | both wheels turn, current shown. Copy the printed `PWM_MIN` and `KFF` into `mega_body.ino` |
| 4 Speed step | **Run step** | both wheels reach 225 mm/s within 0.6 s and hold 250 ± 25 (chart: grey target, blue left, orange right) |
| 5 Gyro (on the floor) | **Turn 90° left and back**; **Drift: still 10 s** | back within 2°; encoder/gyro about 1.00; drift under 2 °/min |
| 6 Encoders by hand | **Zero**, turn each wheel one turn forward | both count up, about `ENC_CPR` each |
| 7 Camera tilt | **Sweep 90 → 60 → 90** | 60 = camera up, smooth, no buzz, wires free |
| 8 Lights, buzzer | **Beep**, **Blink LEDs** | both LEDs and the buzzer work |

Then the other tabs:

| Tab | Check | Pass |
|---|---|---|
| Sensors | all 8 ToF on the radar, front sonar, QTR bars, floor colour, gyro heading, encoders, battery | every value moves when you move something in front of it; the back sonar always reads 2500 (none fitted) |
| Camera | live picture | **the right way up and not mirrored**: the floor at the bottom, the robot's left on the left. If not, change `CAM_VFLIP` / `CAM_HMIRROR` **in both** `cam_ov7670.h` copies (test bench and brain) |
| Drive | joystick, camera tilt slider | forward = robot drives forward; left = turns left. Close the page: the wheels stop (VNH brake) within 0.3 s. Tilt moves 60–115 only (79 = level, 108 = maze view) |
| Claw | sliders | GRIP stops at 0 and 55, LIFT at 0 and 40, even if you try further; no buzzing or twitching at rest (test bench guide, section 7) |
| Servos (v4.6f, Drive tab) | tick a servo to switch it on; the claw starts limp. **Speed** = °/s (90 default). **Full range 0–180°** removes all limits while the page is open. **ALL SERVOS OFF** = no pulses, limp | each servo moves smoothly at the set speed. Full range: find each real stop slowly and press OFF as soon as it buzzes. Never open the jaws with the lift up |
| Sensors → status | S3 last start, Mega restarts seen, link drops | after a servo stall: "BROWN-OUT" = the S3 supply dipped; Mega restarts > 0 = the Mega reset. Note which one and the rail voltages in the log |

Then **on the floor**, Calibrate tab, in this order:
1. **Drive 1 m:** mark the floor and click **Run 1 m**. The forward-ramp build brings the forward target up over 0.5 s after the gyro settles. It applies full gyro correction within a limit that keeps both wheel targets forward or zero. Measure the forward distance and sideways offset from the marks. For a ramp comparison with the confirmed 6 V pair, keep the saved 897 CPR. **Compute + save** changes the calibration.
2. **Spin 360°:** it should end within ±5° of the start.
3. **Claw angles:** check open / closed / down / up with a real piece.
4. **ToF offsets:** box at a known distance in front of each sensor.
5. **Camera white balance:** white paper under the camera.

Everything is saved in the S3's flash, and the brain loads it.

---

## 8. Brain dry run

1. Upload **`esp32s3_brain`** to the S3. Always upload it again after using the test bench: Wi-Fi is off in the brain (rule 4.2).
2. The log shows `GuardianBot v4.5 brain ready - K1 start, K3 Section 3 restart, K4 white balance` (the "v4.5" text is unchanged; it's the v4.6 robot).
3. **Wheels in the air:** **K4** on white paper, then **K1**. The wheels turn and the log shows the readings.
4. **On the floor at START:** **K1**. Watch Section 1, and stop with the switch.

**Section 1 with the real walls:** use the web build `esp32s3_brain_web`. It shows the live map, path and log on http://192.168.4.1, has the motion sliders, and can be uploaded over Wi-Fi. See [GuardianBot_v4.6_section1_guide.md](GuardianBot_v4.6_section1_guide.md). Every result and change goes into [GuardianBot_v4.6_hw_test_log.md](GuardianBot_v4.6_hw_test_log.md).

**Pass:** no link errors; the start position it reports (from the back ToF and the front sensors) is close to where the robot really is; it drives straight and turns the right way.

---

## Results sheet

| Part | Result | Numbers |
|---|---|---|
| 1 Cold checks (no shorts, GNDs joined) | | |
| 2 VBAT / 5.00 V / 5.50 V / 3V3 / GPIO41 idle | | … / … / … / … / … V |
| 3.1 I2C (0x29, 0x69, 0x3C) | | |
| 3.2 ToF × 8 (front, FL, FR, LF, LR, RF, RR, back) | PASS (10 Dec) | 100 mm: 103, 92, 95, 104, 106, 107 (before RF −6), 102, 105; 400 mm: 412, 398, 407, 412, 406, 415, 410, 420. Min ~35 mm (nearer reads ~30), max ~1.0 m on a wall (front on a 10 cm box ~0.6 m); LR reads short past 60 cm (tilted?) |
| 3.3 Gyro quick check | PASS (10 Dec) | hand 360°: anticlockwise 355.2 / 354.8°, clockwise 359.6° |
| 3.4 OLED | | |
| 3.5 Sonar front | PASS (10 Dec) | 200 mm reads 191; 50–400 mm about 1 cm short, 600–800 mm about 3 cm short; not reliable under 5 cm or past ~80 cm |
| 3.6 QTR-8RC | | white …, black … µs |
| 3.7 TCS3200 floor | | white R G B C … |
| 3.8 Encoders L / R | | counts / 10 turns … / … |
| 3.9 VNH5019 + motor L / R (both ways, CS) | | … / … mA |
| 3.10 GRIP 0–35 / LIFT 0–20 | | |
| 3.11 Keypad, 3.12 LEDs + buzzer | | |
| 3.13 Battery A0 vs meter | | … V / … V |
| 4 Gyro: self-test, bias, noise, scale, 90°, drift | scale + drift measured (10 Dec) | still 30 s: 0.25 °/min, noise 0.17 °/s; scale anticlockwise ×1.0141, clockwise ×1.0011 (brain GYRO_K_CCW / GYRO_K_CW, v4.6r) |
| 5 N20 tester: ENC_CPR / PWM_MIN / KFF | | … / … / … |
| 6 S1–S5 (board, camera, tilt, loopback, link) | | msg/s …, bad …, lost … |
| 7 Test bench + calibration | ToF offsets (10 Dec) | ENC_CPR 613 (9 Dec); ToF offsets −5 −32 −10 −10 −38 −19 −10 −63 mm (F FL FR LF LR RF RR B; RF −6 added 10 Dec, now the code default) |
| 8 Brain dry run | | |

## When something fails

- **Nothing on I2C, or the scan hangs:**
  - SDA / SCL swapped;
  - a module without GND on the bus;
  - one module killing the bus: unplug them one at a time.
- **A ToF missing in test 2:** its XSHUT lead (XSHUT header R1 C21–C28 → D30–D37), or its plug isn't fully on.
- **Motor doesn't turn and CS reads 0:**
  - no VIN on VNHP;
  - INA / INB / PWM leads in the wrong order (pin 1 = INA);
  - VDD / GND of that carrier not on the bus;
  - EN/DIAG pulled low (leave them unconnected).
- **Motor doesn't turn but CS reads amps (e.g. 6 A at PWM 110):** OUTA and OUTB shorted together (solder bridge or
  touching motor leads) or a stalled motor. Stop at once. Battery off, motor unplugged, measure OUTA–OUTB:
  it must NOT be ~0 Ω (11 Dec: a short here on the left VNH5019 was the fault). Then check the driver in this order:
  1. Ω, power off: VIN–GND, OUTA–GND, OUTB–GND, OUTA–OUTB – none near 0 Ω.
  2. Battery on: VIN = battery, VDD = 5 V, EN/DIAG ≈ 5 V (low = latched fault; battery off 10 s).
  3. Tests → Motors, one wheel, PWM 80, Hold to run: INA ≈ 5 V, INB ≈ 0 V, PWM ≈ 1.5 V (DC meter).
  4. Same: OUTA–OUTB ≈ PWM/255 × VBAT (≈ 3.7 V). 0 V with good inputs = dead driver.
  5. Swap the two carriers: the fault follows the board = driver; stays = wiring.
- **A wheel stops by itself while driving, or a test says "run-away guard tripped":** the direction bits are wrong for that wheel (the motor and its encoder disagree). Run **Tests → Wheel directions** again.
- **The Mega resets when a motor or servo starts:** a missing GND lead, or a servo on +5V instead of +5V5.
- **Servo buzzes at an end:** the horn is one spline off. Move it, don't change the limits.
- **Readings jump:** a loose Dupont lead. Press each connector while you watch the numbers.
- **The S3 resets when the tilt servo moves:** the tilt SG90 must be on +5V5, not the S3's 3V3 / 5V.
