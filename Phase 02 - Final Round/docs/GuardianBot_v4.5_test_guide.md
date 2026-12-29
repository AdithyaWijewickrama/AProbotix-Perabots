# GuardianBot v4.5 – test guide (the built robot)

This guide tests the v4.5 robot after the deck is soldered and the modules are plugged in:
- two Pololu VNH5019 drivers and 12 V N20 motors on the 3S pack;
- 8 VL53L0X ToF sensors, the front HC-SR04, the floor TCS3200, the QTR-8RC and the GY-50 gyro;
- the OV7670 on the ESP32-S3, mounted upside down;
- the v4.3 claw.

The v4.2 bench guide (2 Megas, ESP8266, camera on the Mega) is archived in `versions/v4.2_camera_tilt/archive/docs/`. The team finished those bench tests on 1 Dec 2026.

| What | Where |
|---|---|
| Deck build, power, what plugs in where | `hardware/electronics_v4.5/README.md` |
| Body build, sensor mounting, connectors | `hardware/acrylic_v4.5/README.md`, `tof_mounting.png` |
| Mega self-test (tests 1–14) | `firmware/selftest/mega_selftest/` |
| N20 motor tester (GUI) | `firmware/selftest/n20_motor_test/` |
| Uno + VNH5019 bench tester | [`firmware/selftest/n20_uno_vnh5019/`](../firmware/selftest/n20_uno_vnh5019/README.md) |
| ESP32-S3 first test | `firmware/selftest/esp32s3_selftest/` |
| S3 test bench (web page) / S3 brain / Mega body | `firmware/esp32s3_testbench/`, `firmware/esp32s3_brain/`, `firmware/mega_body/` |

**Safety, every time:**
- Wheels in the air for every motor test.
- Set both bucks with the meter before any module is plugged in: LM2596 **5.00 V**, HW-319 **5.50 V**.
- Common GND everywhere.
- Never power the Mega from USB while the battery switch is on.
- Unplug the S3's PWR 5 V lead while the S3 is on USB.

---

## 1. Power-up (no modules plugged in)

1. Battery switch off. Beep-test: VBAT, +5V, +5V5 and +3V3 must not be joined to GND or to each other.
2. Plug in only the two bucks. Switch on and set them: LM2596 = 5.00 V, HW-319 = 5.50 V.
3. Measure at the headers: +5V at any ToF header pin 1, +5V5 at GRIP pin 2, VBAT at VNHP_L / VNHP_R pin 1 (9.6–12.6 V).
4. Switch off and plug in the modules (`hardware/electronics_v4.5/README.md`, "Modules"). Plug the VNH logic leads in **before** VIN.

## 2. Mega self-test (`firmware/selftest/mega_selftest`, 115200 baud)

Upload it, open the monitor, type a test number and press Enter. Enter again stops a running test.

| # | Test | v4.5 pins | Pass |
|---|---|---|---|
| 1 | I2C scan | SDA D20, SCL D21 | 0x29 (ToF, before addressing), 0x69 (gyro), 0x3C (OLED) |
| 2 | 8 × VL53L0X | XSHUT D30–D37 | all 8 get their own address; a box at 100 / 300 mm reads within ±15 mm |
| 3 | Gyro GY-50 | I2C 0x69 | bias steady; a 90° turn by hand reads 85–95° |
| 4 | OLED 128 × 32 | I2C 0x3C | the test text shows |
| 5 | HC-SR04 **front only** | TRIG D39, ECHO D10 | a box at 200 mm reads 190–210 mm; most pings echo |
| 6 | QTR-8RC | D22–D29, LEDON D38 | 3–5 mm over white: all 8 short (100–600 µs); black: long |
| 7 | TCS3200 **floor only** | S2 D41, S3 D42, OUT D50, LED D43 | clear > 50 on white; red / green paper shows `red?` / `green?` |
| 8 | Encoders (by hand) | left D2/D3, right D18/D19 | forward = counts up on both; 10 turns ≈ 10 × ENC_CPR |
| 9 | Motors (2 × VNH5019, **wheels in the air**) | left PWM D5, INA D7, INB D8, CS A3; right PWM D6, INA D4, INB D40, CS A4 | each wheel 2 s forward then 2 s back, encoder counts the right way, `CS ~… mA` shows a current. Wrong way: swap that motor's OUTA / OUTB |
| 10 | Servos (+5V5 rail) | GRIP D45, LIFT D46 | both move smoothly; take the claw horns off the first time |
| 11 | Keypad | K1–K4 = D47 D48 D49 D53 | each key shows |
| 12 | LEDs + buzzer | blue A1, green A2, buzzer D9 | both light; the buzzer beeps |
| 13 | Battery | A0 (20 k / 10 k = battery ÷ 3) | **9.0–12.8 V**, within 0.1 V of the meter |
| 14 | Link echo | Serial2 (D16 / D17) | used with the S3 link test (section 4, S5) |

## 3. N20 motors: measure the numbers the firmware needs

The 12 V N20s are new, so `ENC_CPR`, `KFF` and `PWM_MIN` in `firmware/mega_body/mega_body.ino` (and `ENC_CPR` in `firmware/esp32s3_brain/config.h`) are still the old motors' values. **Measure them; don't guess them.**

1. Use the tester in `firmware/selftest/n20_motor_test` with its **MC33926** carrier, on the 3S pack (about 12 V) through the fuse and switch. For an Uno and spare VNH5019, use the [separate Uno tester and wiring guide](../firmware/selftest/n20_uno_vnh5019/README.md). Mega bench wiring: `docs/images/n20_motor_tester_mc33926_schematic.png`.
2. `pip install pyserial`, then `python n20_tester_gui.py`. Pick the port, driver **MC33926**, channel, motor name, and battery voltage.
3. Set **Max %** to **95** (12 V motors on a 12 V pack); the default 80 was for 6 V motors on 2S.
4. Run tests 1–5 on each motor:
   - encoder;
   - speed sweep;
   - step;
   - torque (wheel radius 21.5 mm);
   - steadiness.
5. **Compare motors** gives the best pair and the `ENC_CPR`, `PWM_MIN` and `KFF` values. Put them in the firmware and upload again.

## 4. ESP32-S3 (`firmware/selftest/esp32s3_selftest`, then the test bench)

S3 pins are **3.3 V only**; the Mega's TX2 reaches GPIO41 through the deck's divider. Upload with PlatformIO (the `platformio.ini` files set 16 MB flash and OPI PSRAM). With the Arduino IDE, use: ESP32S3 Dev Module, 16 MB, OPI PSRAM, USB CDC on.

| Step | Do | Pass |
|---|---|---|
| S1 board | upload `esp32s3_selftest`, press **p** | `flash 16 MB PASS`, `PSRAM 8 MB PASS`, PSRAM test 0 bad |
| S2 camera | press **c** (camera on its 18 soldered wires, 4.7 k pull-ups on the carrier) | `PID 0x76 PASS`, the text picture changes with your hand, red / green / blue paper is the highest in `average R G B`. Problems: **s** (signal check), **k**, **x** as before (see `cam_ov7670.h`) |
| S3 test-bench page | upload `esp32s3_testbench`, join Wi-Fi **GuardianBot-test** (`aprobotix26`), open **http://192.168.4.1**, Camera tab | picture the right way up (floor at the bottom) and not mirrored. The camera is mounted **upside down**, so `CAM_VFLIP 1` and `CAM_HMIRROR 1` are already set in both `cam_ov7670.h` copies. If the picture is still wrong, change them **in both copies** |
| S4 tilt | in `esp32s3_selftest` press **t** (SG90 on GPIO21, powered from +5V5) | 90° → 60° → 120° → 90°, smooth; the 18 camera wires don't pull or catch over the whole range |
| S5 link | Mega runs `mega_body`; first a loopback (GPIO42 → GPIO41, **l**), then the deck LINK cable and **m** for 10 s while you press K1–K4 and turn a wheel | loopback 2000 of 2000; about 50 messages/s, 0 bad, at most 2 lost, every key `yes`, `wheel turned: yes`; the Mega's blue LED blinks and its OLED shows `S3 LINK OK` |

## 5. The whole robot

**Test bench driving the robot** (wheels in the air first): upload `esp32s3_testbench` and open the page.
- **Sensors:** all 8 ToF, the front sonar (the back one always reads 2500 = none), the line array, the floor colour, the gyro, the encoders and the battery.
- **Drive:** the joystick moves the wheels the right way. Close the page: the wheels stop (VNH brake) within 0.3 s.
- **Calibrate:** 1 m drive (`ENC_CPR`), 360° spin, claw angles, ToF offsets, camera white balance. They are saved in the S3's flash and the brain loads them.

**Brain dry run:**
1. Upload `esp32s3_brain`. Wi-Fi is off (rule 4.2). Always upload it again after using the test bench.
2. The log shows `GuardianBot v4.5 brain ready - K1 start, K3 Section 3 restart, K4 white balance`.
3. Wheels in the air: **K4** on white paper, then **K1**. The wheels turn and the log shows the readings.
4. On the floor at START: **K1**. Watch Section 1 and stop with the switch.
- **Pass:** no link errors, and the start position (from the back ToF and the front sensors) is close to where the robot really is.

---

## Results sheet

| Part | Result | Numbers |
|---|---|---|
| Bucks 5.00 / 5.50 V, VBAT at VNHP | | |
| 1 I2C (ToF, gyro, OLED) | | |
| 2 ToF × 8 (front, FL, FR, LF, LR, RF, RR, back) | | 100 mm …, 300 mm … |
| 3 gyro | | bias …, 90° reads … |
| 4 OLED | | |
| 5 HC-SR04 front | | 200 mm reads … |
| 6 QTR-8RC | | white …, black … |
| 7 TCS3200 floor | | white R G B C … |
| 8 encoders L / R | | counts / turn … |
| 9 VNH5019 + motor L / R (both ways, CS) | | … mA |
| 10 GRIP / LIFT | | |
| 11 keypad, 12 LEDs + buzzer | | |
| 13 battery (A0 vs meter) | | … V / … V |
| N20 tester: pair, ENC_CPR / PWM_MIN / KFF | | |
| S1–S5 (S3, camera, test bench, tilt, link) | | msg/s …, VFLIP / HMIRROR … |
| Test bench on the robot + calibration | | ENC_CPR …, ToF offsets … |
| Brain dry run | | |

## When something fails

- **Nothing on I2C:** SDA / SCL swapped, no common GND, or a module on 3.3 V. Unplug the I2C modules one by one if one of them kills the bus.
- **A ToF missing in test 2:** check its XSHUT lead (D30–D37) and that its plug is fully on. The side boards' plugs sit beside the upright, and the front three's go through the window.
- **Motor doesn't turn, CS reads 0:**
  - VIN not on VNHP;
  - INA / INB / PWM leads swapped;
  - EN/DIAG pulled low (leave them open).
- **The Mega resets when a motor or servo starts:** missing GND, or a servo on the Mega's 5V instead of +5V5.
- **Readings jump:** a loose Dupont lead. Press each connector and watch the numbers.
