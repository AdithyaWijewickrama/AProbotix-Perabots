---
title: "GuardianBot v4.6 – test bench guide"
subtitle: "Team AProbotix · PeraBots 2026 final round · 8 Dec 2026"
---

# GuardianBot v4.6 – test bench guide

This guide covers testing the whole robot from the **test bench web page**: power-up, every tab, the gyro, the claw servos, and what to send back.

The step-by-step build checks (cold checks, power stages, `mega_selftest`, the S3 self-test) are in `docs/GuardianBot_v4.6_test_guide.md`.

## 0. What changed on 8 Dec 2026

| Change | Where | What it means for you |
|---|---|---|
| **Claw limits +20°** | `pins.h` (both copies), brain `config.h`, test bench | GRIP 0–**55** (0 = closed, bigger = more open), LIFT 0–**40** (0 = down, bigger = up). The Mega never goes past them. The positions actually used are the ones you save on **Calibrate → Claw** |
| **Claw servos on hardware PWM** | `mega_body.ino` (Timer5, D45 / D46) | Fixes the grip servo **buzzing and twitching** caused by interrupt jitter (see section 7) |
| **Swap left / right** | Mega EEPROM, **Tests → 2** | The Mega swaps the two motors and the two encoders in software. No rewiring |
| **Gyro tab** | test bench | Live heading dial and chart, still test, hand-turn 90° and 360° (gyro scale), motor turns |
| **Camera tilt 60–90°** | brain, test bench, S3 self-test | 90 = maze view, 60 = camera fully up |
| **Wheel directions in EEPROM** | Mega, **Tests → 2** | Measured and saved from the page; a run-away guard stops a wheel that turns the wrong way |

## 1. Upload

Use VS Code with PlatformIO. Pick the project in the PlatformIO sidebar (ant icon), then **Upload**.

| Board | Project | When |
|---|---|---|
| Mega | **4 mega_body (robot Mega)** | always on the robot (tests and runs) |
| S3 | **5 esp32s3_testbench (S3, bench)** | for this guide (Wi-Fi on) |
| S3 | **6 esp32s3_brain (S3, competition)** | for runs (Wi-Fi off, rule 4.2) |

**USB and power rules:**

- While a board is on USB, **unplug the S3's PWR 5V lead**. Two 5 V supplies must never be joined.
- Never power the Mega from USB with the battery switch on, unless you use the data-only cable.
- `3d esp32s3_selftest` and `1 mega_selftest` are the low-level self-tests. They have **no Wi-Fi**.

**Upload over Wi-Fi (added 8 Dec 2026):**
- **When it works:** only while the S3 already runs the test bench.
- **Steps:**
  1. Join the PC to **GuardianBot-test**.
  2. Pick env **`esp32s3_testbench_ota`** and Upload. It takes about 20–40 s; password `aprobotix26` is in `platformio.ini`.
- **First time:** allow Python through the Windows firewall (private networks).
- **Refusals:** the upload is refused while a test routine runs.
- **Still needs USB:** switching to the brain, and the Mega. The brain's own web build and Wi-Fi upload are in [GuardianBot_v4.6_section1_guide.md](GuardianBot_v4.6_section1_guide.md).

## 2. Power on and connect

1. Unplug both USB cables. Plug the S3's **PWR** lead in.
2. Put the robot **on a box with the wheels in the air**.
3. **Battery switch on**, then **don't touch the robot for 2 s**: the Mega measures the gyro's zero.
4. **Check it started:**
   - both LEDs flash, the buzzer beeps once;
   - the OLED shows `ToF 8/8 gyro ok`, then `TEST FIRMWARE WIFI ON  192.168.4.1`.
5. **Connect:** join Wi-Fi **GuardianBot-test** (password `aprobotix26`, 2.4 GHz) and open **http://192.168.4.1**.
   - Top bar: **Mega link ~50 fps** and **battery** must be green.

**Use one browser tab on one device.** Every open page sends its own slider values. Two open pages fight each other: the claw and tilt jump back and forth, and the wheels stutter.

## 3. The page

| Part | Use |
|---|---|
| **STOP** (top right) / **Space** | stops everything at once. Closing the page also stops the wheels within 0.3 s |
| Drive panel (bottom right) | joystick (drag, or WASD), speed %, live speeds and heading |
| **Sensors** | live ToF radar, sonar, QTR bars, floor colour, encoders, battery, status |
| **Drive** | claw sliders, **camera tilt** slider, outputs (LEDs, buzzer), zero / re-measure gyro |
| **Tests** | robot check, wheel directions, motors, speed step, gyro turn, encoders, tilt, lights, **report** |
| **Gyro** | everything about the gyro (section 6) |
| **Camera** | live picture, colour grid, **Capture white** |
| **Calibrate** | 1 m drive (`ENC_CPR`), spin 360°, claw positions, ToF offsets |
| **Log** | record telemetry to a CSV file |

## 4. Test order (do it once in this order)

| # | Where | Wheels | Pass |
|---|---|---|---|
| 1 | Tests → 1 Robot check | in the air | all PASS (Battery and Wheel directions may need the steps below) |
| 2 | Tests → 2 Wheel directions | in the air | **Spin LEFT** turns the robot's **left** wheel forward, **Spin RIGHT** the right one; Verify PASS |
| 3 | Tests → 6 Encoders by hand | in the air | one wheel turn forward = counts **up**; note the number (= real `ENC_CPR`) |
| 4 | Gyro → 2 and 3 Hand turns | robot in your hands | +88 to +92 and +354 to +366 |
| 5 | Gyro → 1 Still test | on the floor | drift under 2 °/min |
| 6 | Gyro → 4 Turn 90° left and back | on the floor | turns **left** first, back within 2°, encoder / gyro 0.9–1.1 |
| 7 | Calibrate → Drive 1 m | on the floor | real distance measured and saved → `ENC_CPR` |
| 8 | Tests → 3 Motors (PWM_MIN, KFF) | in the air | values printed, after step 7 |
| 9 | Tests → 4 Speed step | in the air | 225 mm/s within 0.6 s, holds 250 ± 25 |
| 10 | Drive tab claw sliders, then Calibrate → Claw | – | no buzz, no twitch (section 7); positions saved |
| 11 | Tests → 7 Tilt sweep | – | 60 = camera up, smooth |
| 12 | Camera → Capture white | **on the white floor** | floor white about 70–90 counts per colour (not 15) |
| 13 | Tests → Report → Copy report | – | send it |

## 5. Tests tab

1. **Robot check** (3 s, nothing moves). Keep the robot still and press nothing. It checks:
   - the link, the Mega firmware version, the battery (11.1–12.8 V for 3S);
   - the gyro (noise and drift while still), all 8 ToF, the sonar, the QTR, the colour sensor;
   - the encoders (no counts while still), motor current at rest, the keys, the wheel directions and the camera.
2. **Wheel directions** (wheels in the air, robot facing away from you):
   - **Spin LEFT wheel** turns one wheel for 0.7 s. If the **right** wheel turns, press **Swap left / right** and spin again.
   - Answer **Forward / Backward / Did not turn** for each wheel. "Forward" means the way that drives the robot forward.
   - Press **Save to the Mega**. Spin both again: they must now turn forward.
   - Press **Verify: forward 1 s**: PASS, and both encoders count up.
3. **Motors:**
   - **Hold to run** drives raw PWM (no speed control) on the chosen wheel(s). You see PWM, speed, current and encoder.
   - **Find PWM_MIN** ramps each wheel until it starts to turn.
   - **Measure KFF** runs 4 PWM steps of 1.5 s each and fits PWM against speed.
   - Do these **after** `ENC_CPR` is right; KFF depends on it.
4. **Speed step:** 250 mm/s for 1.5 s. Chart: grey = target, blue = left, orange = right.
5. **Gyro turn / drift:** the same as Gyro → 4 and 1.
6. **Encoders by hand:**
   - Press **Zero**, mark a tyre, turn one wheel exactly one turn forward.
   - It must count **up**. The number is the real counts per wheel turn.
7. **Camera tilt:** slider 60–90 and **Sweep 90 → 60 → 90**. 60 must tilt the camera **up**.
8. **Lights:** **Beep**, **Blink LEDs**.

**Report:** every result lands in the box at the bottom. **Copy report** copies all of it. If the browser blocks copying, select the text and copy it by hand.

## 6. Gyro tab

The Mega's gyro (GY-50, L3G4200D) gives the heading. **Left turn = heading goes up (positive).** The brain uses the heading for every turn and for straight driving, so it must be right.

### Live heading and chart

- **Dial:** orange = gyro heading since **Zero**, grey = the heading the **encoders** work out.
- **Numbers:** heading, rate (°/s), "encoders think", and **encoder / gyro** (only meaningful on the floor).
- **Chart (20 s):** blue = rate, orange = gyro heading, grey = encoder heading.
- **Zero heading + encoders** sets both to 0.
- **Re-measure bias** measures the gyro's zero again. Keep the robot dead still for 2 s.

**Quick checks while you turn the robot by hand:**

| You see | Meaning | Fix |
|---|---|---|
| Turn left by hand, heading goes **up** | correct | – |
| Turn left by hand, heading goes **down** | gyro sign wrong (board upside down) | turn the GY-50 chip side up, or tell Claude to add a sign setting |
| Rate not 0.0 when still, heading creeps | bias wrong (robot moved at power-on) | **Re-measure bias** |
| On the floor, driving a left turn: grey goes the **opposite** way to orange | left / right swapped | **Tests → 2 → Swap left / right** |
| Grey much **smaller** than orange (e.g. ¼) | `ENC_CPR` too big | Tests → 6 one-turn count, then Calibrate → Drive 1 m |

### 1. Still test (10 s)

Robot on the floor, nobody touching it.

- **Good:** drift under **2 °/min**, noise under **0.5 °/s**.
- **Too much drift:** the bias was taken while the robot moved. Press **Re-measure bias**, wait 2 s, run it again.

### 2. Hand turn 90° (no motors)

1. Push the robot against a straight edge (a wall or a box).
2. Press **Start**.
3. Lift it, turn it **left** (anticlockwise seen from above) a quarter turn, and push it against the other edge.
4. Press **Done**.

- **Good:** **+88 to +92**.
- **Negative:** the gyro sign is wrong (see the table above).

### 3. Hand turn 360° = gyro scale (no motors)

1. Put a tape mark on the floor at the robot's nose, or use a turntable.
2. Press **Start**, turn the robot **one full turn left**, slowly, back to the mark.
3. Press **Done**.

- **Good:** **354 to 366** (±1.7 %).
- **Same error twice:** the page prints the new number for `GYRO_SCALE` in `mega_body.ino` (`0.0175f` × 360 / reading). Change it and upload `mega_body` again.

### 4. Motor turns (on the floor)

| Button | Good |
|---|---|
| **Turn 90° left and back** | turns **left** first, ends within 2° of the start; encoder / gyro 0.9–1.1 |
| **Spin 360°** | ends facing the start (±5°). Encoders also report the real half-track (design 62 mm) |
| **Drive 1 m straight** | heading drift under 3°, straight line |

All three **stop by themselves** if the gyro turns the wrong way by more than 20°, if the robot doesn't turn for 3 s, or if the heading runs away while driving straight. The message then says why.

## 7. Claw servos (grip and lift)

### Limits and positions

| Servo | Mega pin | Limit | Meaning |
|---|---|---|---|
| GRIP (left SG90) | D45 (OC5B) | 0–55° | 0 = closed (holding), bigger = more open |
| LIFT (right SG90) | D46 (OC5A) | 0–40° | 0 = down, bigger = up |

Both are powered from the deck's **+5V5** rail (HW-319, 5.50 V) and plugged into the GRIP / LIFT headers (brown = GND, red = +5V5, orange = signal).

Set the four positions the brain uses on **Calibrate → Claw**, then **save**:

- **grip open:** jaws about 15° clear of the piece;
- **grip closed:** holds a 50 mm cube firmly, about 2° past touching;
- **lift down:** the carrier rests on its stops, the pin just clear;
- **lift up:** the height you want; never against the top stop.

### Why the grip servo buzzed and twitched

The old firmware made the servo pulses with the Servo library. Each pulse is ended by an interrupt, and the robot has many fast interrupts:

- the encoders (thousands per second while the wheels turn);
- the colour sensor, up to about **40 000 edges per second** on white.

Each delay of a few microseconds changes the pulse width. The servo sees a slightly different angle every 20 ms, so it buzzes, twitches and gets warm.

The new `mega_body` makes the pulses with **Timer5 hardware PWM** on D45 / D46, so they are exact whatever the interrupts do. The angle scale is unchanged (500–2500 µs for 0–180°).

**Upload the new `mega_body` first.** Then check what is left with the steps below.

### How to check a noisy or twitching servo

1. **One page only.** Close every other browser tab or phone with the test bench open; two pages make the claw jump between their slider values.
2. **Watch it at rest:** Drive tab, put GRIP at 20 (middle). A healthy SG90 is silent, or makes a faint hum, and does not move.
3. **Move it slowly through the range:** GRIP 0 → 55, LIFT 0 → 40.
   - **Buzz only at one end:** the servo is pushing against a mechanical stop. Move the horn one spline, or save a smaller open / up position on Calibrate. Don't hold it against the stop; it overheats.
   - A faint hum at 0 while **holding a piece** is normal (it grips).
4. **Measure the servo rail while the claw moves:** meter on GRIP header pin 2 (red) to GND.
   - It must stay **above 5.2 V**.
   - If it dips below 5.0 V, the HW-319 can't keep up, or there is a bad joint. Check the 470 µF on the buck output and the rail's solder joints.
5. **Wiggle test:** hold the claw still and gently wiggle the servo lead at the header and at the servo. If it twitches, a Dupont contact is loose; squeeze or replace it.
6. **Swap test:** swap the GRIP and LIFT plugs at the deck, then move the sliders.
   - The **noise stays with the servo** → that SG90 is worn or damaged; replace it (cheap and common).
   - The **noise stays with the header** → wiring, power or signal on that header.
7. **Keep the signal lead away from the motor wires.** Run it on the other side, or twist it with its GND lead.
8. **Self-test:** `1 mega_selftest` → test **10** sweeps GRIP 0–55 and LIFT 0–40 with nothing else running. That self-test still uses the Servo library, so a small jitter there is expected.

| Symptom | Most likely cause | Fix |
|---|---|---|
| buzz + small twitches at rest | pulse jitter (old firmware) | upload the new `mega_body` |
| jumps between two angles | two test bench pages open | close all but one |
| buzz only at the end of travel | pushing on a mechanical stop | horn one spline, or a smaller saved position |
| random big moves, Mega or S3 resets | +5V5 sag, bad GND | measure the rail, check the GND lead and the 470 µF |
| twitches when you touch the lead | loose Dupont contact | fix the crimp, or replace the lead |
| noise follows the servo when swapped | worn SG90 | replace the servo |

## 8. Camera, Calibrate and Log tabs

- **Camera:**
  - The live picture must be the right way up and not mirrored (`CAM_VFLIP` / `CAM_HMIRROR`).
  - **Capture white** sets the camera's colour balance **and** the floor sensor's white. **The robot must stand on the white floor or white paper.** With the robot on a box, the floor sensor sees nothing; you get about 15 counts and blue / green detection fails. Correct is about 70–90 counts per colour.
- **Calibrate:**
  - **Drive 1 m** (on the floor): mark the start, Run, measure the real distance, **Compute + save**. The page shows the new `ENC_CPR`; put the same number in `mega_body.ino` and `esp32s3_brain/config.h`.
  - **Spin 360°**, **Claw** positions (section 7), **ToF offsets** (a box at a known distance).
  - Everything is saved in the S3's flash, and the brain loads it.
- **Log:** records up to 30 s of telemetry (50 lines per second) to a CSV file, with motor current, PWM and direction bits. Send it when something odd happens while driving.

## 9. Back to competition firmware

1. USB in, PWR 5V lead out.
2. Upload **6 esp32s3_brain** to the S3. The Mega keeps `mega_body`.
3. Unplug USB, plug PWR in, battery on.
4. The log shows `GuardianBot v4.6 brain ready – K1 start, K3 Section 3 restart, K4 white balance`.
5. **K4** on the white floor before a run, then **K1**.

## 10. When something is wrong

| Problem | Check |
|---|---|
| No Wi-Fi network | the S3 runs a self-test or the brain; upload **5 esp32s3_testbench** |
| Page says "Mega firmware OLD" | upload **4 mega_body** |
| Battery FAIL at about 14.8 V | measure the pack with the meter. 14.8 V on the meter = a **4S** pack (too much for 12 V N20s). Meter says about 12 V = the A0 divider is wrong |
| "Run-away guard tripped" | a motor and its encoder disagree: Tests → 2 again |
| Spin / turn says "wheels and gyro disagree" | Tests → 2 → **Swap left / right** (or the gyro is upside down: Gyro → 2) |
| Turns too small or too big on the encoders | `ENC_CPR` wrong: Tests → 6, then Calibrate → Drive 1 m |
| Blue / green not seen by the floor sensor | **Capture white on the floor**; the sensor 5–10 mm above it |
| Claw buzzes or twitches | section 7 |

**Send to Claude:** the copied report (Tests tab), and for driving problems a Log CSV.
