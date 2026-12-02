# GuardianBot v4.2 – step-by-step sensor test guide

What you have now: **2 × Arduino Mega**, **1 × ESP8266**, **2 × VL53L0X** and the other sensors and actuators.
The ESP32-S3 comes later.

What this guide tests: every part the Mega drives, the Mega ↔ ESP link circuit, and the real `mega_body`
firmware driven by a **fake brain** (the second Mega). The OV7670 camera gets a temporary alive-check on Mega 2 (A12); its real picture test and the full runs wait
for the S3.

The order:

- **Phase A:** test each module on its own on the bench with Dupont leads, **before** you solder the perfboard.
  A bad module is found before it is soldered in.
- **Phase B:** build the perfboard and run every test again, now through the board's wiring.
- **Phase C:** the real firmware on Mega 1 and the fake brain on Mega 2.

---

## 0. Set up once

### Files

All paths are inside `Phase 02 - Final Round/`.

| What | File |
|---|---|
| Mega self-test (Phase A + B) | `firmware/selftest/mega_selftest/` |
| Fake brain for Mega 2 (Phase C) | `firmware/selftest/mega_fake_brain/` |
| ESP8266 link test (Phase B) | `firmware/selftest/esp8266_link_test/` |
| Camera test on Mega 2 (A12) + picture script | `firmware/selftest/ov7670_mega_test/` |
| N20 motor tester + GUI (A13) | `firmware/selftest/n20_motor_test/` |
| ESP32-S3 first test (Phase S) | `firmware/selftest/esp32s3_selftest/` |
| S3 test bench (web page) / S3 brain | `firmware/esp32s3_testbench/`, `firmware/esp32s3_brain/` |
| Real Mega firmware | `firmware/mega_body/` |
| VS Code workspace (opens all of the above) | `GuardianBot.code-workspace` |
| Perfboard plugs and pin order | `hardware/prototype/perf_wiring.md` |
| Pin list | `firmware/mega_body/pins.h` |

### VS Code + PlatformIO (set up once)

Every sketch has a `platformio.ini` project file, so VS Code builds and uploads it. The libraries install
themselves. The sketches are unchanged, so they still open in the Arduino IDE if you ever need it.

**1. Install the programs**

1. **VS Code** from code.visualstudio.com.
2. **Python 3** from python.org. PlatformIO needs it. On Windows tick **"Add python.exe to PATH"** in the installer.
3. **USB driver:**
   - Megas with the **CH340** chip (most clones) need the CH340 driver.
   - The ESP8266 NodeMCU uses CH340 or CP2102 (the CP210x driver).
   - Plug the board in and look in Device Manager → Ports. If it shows **COM5** (or similar), the driver is fine.

**2. Install the extensions** (Extensions icon on the left bar, or Ctrl+Shift+X)

| Extension | Why |
|---|---|
| **PlatformIO IDE** (by PlatformIO) | Build, upload, serial monitor, libraries, boards. **The one you need** |
| C/C++ (by Microsoft) | Installed automatically with PlatformIO: code colours and error underlines |
| Python (by Microsoft) | Optional: to run our layout / template scripts in `hardware/` |

- **Don't** install the old "Arduino" extension by Microsoft. It's deprecated, and the workspace marks it as unwanted.
- **Don't** install **pioarduino IDE** as well. It is a fork of PlatformIO, and having both installed causes conflicts.
  For the ESP32-S3 later, our S3 project files already point to the pioarduino ESP32 platform, which works inside
  the normal PlatformIO IDE.

After installing PlatformIO, wait until the bottom-right corner says the PlatformIO Core is installed (a few
minutes the first time), then restart VS Code.

**3. Open our workspace**

File → **Open Workspace from File…** → `Phase 02 - Final Round\GuardianBot.code-workspace`.

The Explorer shows one folder for all files, plus one folder per firmware:
`1 mega_selftest`, `2 mega_fake_brain`, `3 esp8266_link_test`, `4 mega_body`, `5 esp32s3_testbench` and
`6 esp32s3_brain`.

If VS Code asks "Do you trust the authors?", choose **Yes**. If it offers the recommended extensions, accept.

**4. The PlatformIO buttons (bottom status bar)**

| Button | Does |
|---|---|
| **env:…** (project / environment name) | **Pick which sketch** the buttons work on, e.g. `env:mega_selftest`. Always check this first |
| ✓ (Build) | Compiles. The first build downloads the board tools and libraries (a few minutes, needs internet) |
| → (Upload) | Compiles and uploads to the board |
| 🔌 (Serial Monitor) | Opens the monitor in the terminal at **115200** (already set in the project) |
| 🗑 (in the terminal) | Closes the monitor |

**5. Using the serial monitor**

- Click inside the monitor terminal and type. Each key is sent at once, and you see what you typed (echo is on).
- Self-test: type the test number and press **Enter** (for example `1`, Enter). Press **Enter** again to stop a running test.
- Fake brain: just press the letter (`w`, `x`, …). Enter is optional.
- **Close the monitor (🗑) before uploading.** Otherwise the upload fails with "port busy" or "access denied".

**6. Two boards plugged in at once** (Phase C: Mega 1 and Mega 2)

PlatformIO picks the first port it finds, so tell it which board is which:

1. Plug in one board at a time and note its port in Device Manager → Ports (e.g. Mega 1 = COM5, Mega 2 = COM7).
2. Open that project's `platformio.ini`. At the bottom, remove the `;` from `upload_port` and `monitor_port` and
   put its COM number.
3. Save. Each project now always talks to its own board.

**7. The ESP8266 board type**

`esp8266_link_test` is set to **NodeMCU** (`board = nodemcuv2`). For a Wemos D1 mini, change it to
`board = d1_mini` in its `platformio.ini`.

**Daily routine:** pick `env:` → plug the board in → → Upload → 🔌 Monitor → test → 🗑 close the monitor before the next upload.

### Mark the two Megas

Put a piece of tape on each:

- **Mega 1 = robot.** It runs `mega_selftest`, later `mega_body`.
- **Mega 2 = fake brain / spare.**

Do Phase A with Mega 1. If a test fails and the wiring looks right, repeat it on Mega 2. That tells you whether
the module or the Mega is at fault.

### Bench power rules (Phase A)

- Sensors (ToF, gyro, OLED, sonar, QTR, TCS, encoders, keypad): power them from the **Mega's 5V and GND** pins,
  with the Mega on USB. Test one module at a time.
- **Motors and servos: never from the Mega's 5V.**
  - Motors take battery power through the DRV8833 (with the fuse).
  - Servos take the **5.5 V buck**. Set it with the multimeter first.
  - Always join **battery GND to Mega GND**.
- Unplug the USB before you change wiring.

Upload `mega_selftest` to Mega 1 now: pick **env:mega_selftest**, → Upload, then 🔌 Monitor. The menu appears
(press Enter once if the monitor opened late):

```
 1 I2C scan        2 ToF (VL53L0X)   3 gyro          4 OLED
 5 sonars          6 QTR-8RC         7 colour (TCS)  8 encoders (by hand)
 9 motors          10 servos         11 keypad       12 LEDs + buzzer
 13 battery        14 link echo (ESP8266 test)
```

Most tests print **PASS** or **FAIL** themselves. For the OLED, servos, LEDs and buzzer you judge by eye and ear.

---

## Phase A – each module alone on the bench (Dupont leads to Mega 1)

### A1. GY-50 gyro (L3G4200D)

| Gyro pin | Mega pin |
|---|---|
| VCC | 5V |
| GND | GND |
| SDA | **D20** |
| SCL | **D21** |

1. Run test **1** (I2C scan). Pass: `0x69 gyro` is listed.
   If it shows **0x68** instead, connect the gyro's **SDO** pin to VCC (the firmware uses 0x69).
2. Run test **3**.
   - Keep the gyro still on the table for 2 s. Pass: bias under 300 and noise under 15.
   - Then turn it exactly **90° to the left** (anticlockwise from above; line it up on the edge of a book) and press Enter.
   - Pass: **85–95°**. A negative number means the gyro is upside down. On the robot it must lie flat with the chip up.

### A2. OLED 128 × 32

Wiring: VCC 5V, GND, SDA **D20**, SCL **D21**. Both I2C parts can stay connected together.

1. Test **1**: `0x3C OLED` is listed.
2. Test **4**: four readable lines and a counting number.

### A3. VL53L0X × 2 (you have 2 of the 8)

**First one sensor, no XSHUT wire.**

| ToF pin | Mega pin |
|---|---|
| VIN | 5V |
| GND | GND |
| SDA | D20 |
| SCL | D21 |
| XSHUT | not connected |

1. Test **1**: `0x29 VL53L0X` is listed.
2. Test **2**: the sensor is listed as **front**, then live distances print.
   - Hold a flat card at **100 mm** (ruler), then at **300 mm**.
   - Pass: readings within ±15 mm, and the test prints PASS when you stop it (the reading changed by more than 100 mm).
   - Keep your hand out of the beam from above; the sensor sees a cone.
3. **Unplug the Mega's USB before you run test 2 again.** A sensor without an XSHUT wire keeps the new address it
   was given until it loses power.

Repeat with the second sensor.

**Then both sensors together, each with its own XSHUT:**

- sensor 1 XSHUT → **D30** (front);
- sensor 2 XSHUT → **D31** (front-left);
- VIN, GND, SDA and SCL shared.

Test **2** must list **front** and **front-left**, both with distances.

This is how all 8 work on the robot. The firmware wakes them one by one on D30–D37 and gives each its own address.
If only one is found, that sensor's XSHUT lead is the problem.

### A4. HC-SR04 sonar × 2

| Sonar pin | Front | Back |
|---|---|---|
| VCC | 5V | 5V |
| TRIG | **D39** | **D40** |
| ECHO | **D10** | **D11** |
| GND | GND | GND |

Run test **5** with a box or wall **200 mm** in front of each sensor.

- Pass: 190–210 mm, and the test PASS lines when you stop.
- **0 means no echo.** Check that TRIG and ECHO aren't swapped, and that nothing soft (cloth) is in front.

### A5. QTR-8RC line array

| QTR pin | Mega pin |
|---|---|
| VCC | 5V |
| GND | GND |
| LEDON | **D38** |
| 1 2 3 4 5 6 7 8 | **D22 D23 D24 D25 D26 D27 D28 D29** |

Sensor 1 is the right-most one when you look from behind the robot.

Run test **6**:

1. Hold the array **3–5 mm** above white paper. All 8 values must be short (100–600 µs).
2. Slide a strip of black electrical tape under it slowly from one side to the other. Each value must jump high
   (> 1500 µs) **in order**.
3. Press Enter. Pass: every sensor saw white and black.

If two neighbours jump together in the wrong order, their two leads are swapped.

### A6. TCS3200 colour sensors × 2

| TCS pin | Floor sensor | Front sensor |
|---|---|---|
| VCC | 5V | 5V |
| GND | GND | GND |
| S0 | 5V | 5V |
| S1 | GND | GND |
| S2 | **D41** (shared) | **D41** (shared) |
| S3 | **D42** (shared) | **D42** (shared) |
| OUT | **D50** | **D51** |
| LED | **D43** | **D44** |

Run test **7**. Hold coloured paper about **8 mm** from each lens: white, then red, green and blue.

- **White:** all four counts high (C over 50) and R, G, B roughly equal.
- **Red / green / blue:** that channel is the biggest, and the line shows `red?` or `green?`.
- All zeros: check OUT (D50 / D51) and that the white LEDs light.

### A7. Encoders (motors not powered)

| Encoder lead | Left motor | Right motor |
|---|---|---|
| VCC | 5V | 5V |
| GND | GND | GND |
| A | **D2** | **D18** |
| B | **D3** | **D19** |

Motor M1 / M2 leads: not connected for this test.

Run test **8**:

1. Put a tape mark on each tyre.
2. Turn **each wheel 10 full turns forward** by hand, as if the robot drives forward.
3. Press Enter.

Pass: both count **up**, within 10 % of each other. A wheel that counts down needs its A and B swapped.

**Write down the counts per turn.** If they differ from 2800 by more than 2 %, that number becomes `ENC_CPR` in
`mega_body.ino` and in the S3's `config.h`.

### A8. Motors + DRV8833 (battery needed)

| DRV8833 pin | Connect to |
|---|---|
| VIN (VM) | battery + **through the fuse and switch** |
| GND | battery − **and** Mega GND |
| SLP | **D4** |
| AIN1 / AIN2 | **D5 / D6** (left) |
| BIN1 / BIN2 | **D7 / D8** (right) |
| AOUT1 / AOUT2 | left motor M1 / M2 |
| BOUT1 / BOUT2 | right motor M1 / M2 |

Keep the encoders connected as in A7.

1. **Wheels in the air.** Switch the battery on.
2. Run test **9**. Each wheel runs 2 s forward, then 2 s back.
3. Pass: `ok` four times. The encoder count shows the wheel really turned the right way.
4. A wheel that turns backwards: swap that motor's M1 and M2.

### A9. Servos (5.5 V buck needed)

1. Battery → fuse → switch → HW-319 buck IN. Set the **OUT to 5.5 V** with the multimeter **before** connecting a servo.
2. Wiring:
   - servo red → buck OUT+;
   - servo brown → buck OUT− **and** Mega GND;
   - orange (signal): left gripper **D45**, right gripper **D46**, SG90 tilt **D12** (bench only).
3. Take the horns off the gripper arms the first time.
4. Run test **10**. Each servo goes 90° → 30° → 150° → 90°. Pass: smooth movement and no buzzing at rest.
5. Check the buck still reads above 5.0 V while a servo moves.

### A10. Keypad, LEDs, buzzer

- **Keypad:** COM → GND; K1 K2 K3 K4 → **D47 D48 D49 D53**. Run test **11** and press each key. Pass: all four seen.
- **LEDs:** blue + → 330 Ω → **A1**; green + → 330 Ω → **A2**; both − → GND. Run test **12** and look.
- **Buzzer:** it needs the BC547 driver, which is on the perfboard, so test it in Phase B.
  - For a quick bench check only, connect the buzzer + to **D9** and − to GND and run test 12. A small active buzzer draws under 30 mA.
  - Don't leave it like that.

### A11. Buck converters (multimeter only)

| Buck | Input | Set output to | Pass |
|---|---|---|---|
| LM2596 | battery through the fuse | **5.00 V** | 4.95–5.05 V, still within that after 1 min |
| HW-319 | battery through the fuse | **5.50 V** | 5.40–5.60 V, still within that after 1 min |

### A12. OV7670 camera – temporary test on Mega 2 (until the S3 arrives)

The camera is a **3.3 V part**. On the S3 it connects directly. On the 5 V Mega it is safe **only with this exact
wiring**:
- the camera's power comes from the Mega's **3.3V** pin;
- the setup bus is pulled up to 3.3 V, and the sketch switches off the Mega's own 5 V pull-ups;
- the 8 MHz clock goes through a resistor divider.

Nothing ever puts 5 V on a camera pin. **Never connect the camera to the Mega's 5V pin.**

Use **Mega 2** (the spare), with **no other module** connected to it.

![OV7670 test wiring on Mega 2](images/ov7670_mega_test_schematic.png)

(Schematic: `docs/images/ov7670_mega_test_schematic.png`, drawn by `firmware/selftest/ov7670_mega_test/draw_schematic.py`, which first checks every wire against the sketch.)

| OV7670 pin (also printed as) | Mega 2 | Extra part |
|---|---|---|
| 3V3 (3.3V, VCC) | **3.3V** pin | |
| GND | GND | |
| RESET (RST) | 3.3V | |
| PWDN (PWR) | GND | |
| SIOD (SDA) | **D20** | **4.7 k from D20 to 3.3V** |
| SIOC (SCL) | **D21** | **4.7 k from D21 to 3.3V** |
| XCLK (MCLK) | **D11** through a **1.8 k** resistor | **3.3 k from the camera's XCLK pin to GND** |
| D0 D1 D2 D3 D4 D5 D6 D7 | **D22 D23 D24 D25 D26 D27 D28 D29** | |
| PCLK (PLK) | **D37** | |
| HREF (HS) | **D36** | |
| VSYNC (VS) | **D35** | |

Use short Dupont leads (under 15 cm), especially for XCLK and PCLK.

**Steps:**

1. Check the wiring twice, especially that 3V3 goes to the Mega's **3.3V** pin, **not** 5V.
2. In VS Code, pick **env:ov7670_mega_test** and → Upload. This project's monitor runs at **115200** baud
   (already set).
3. 🔌 Monitor. Type **1** (no Enter needed): **camera ID**.
   - Pass: `PID 0x76 VER 0x73 … OV7670 found -> PASS`. The camera is alive. This is the main test.
   - `no answer`: check power, RESET and PWDN, SIOD and SIOC, both 4.7 k pull-ups, and XCLK. The camera only
     answers while it gets its clock.
4. Type **2**: **signals**. Pass: frames counted, **lines per frame ≈ 120**, **bytes in line 60 ≈ 320**. The camera
   is sending pictures.
5. **Picture (best effort):** close the monitor (🗑), then in the VS Code terminal:
   ```
   pip install pyserial
   cd firmware/selftest/ov7670_mega_test
   python ov7670_grab.py COM7        (your Mega 2 port)
   ```
   It asks for the picture in 8 blocks (`block 1 of 8 ok` …); a block damaged on the USB link is asked for again.
   It takes about a minute (longer in dim light) and saves **`ov7670_test.png`** in that folder. Point the camera at something bright with
   strong contrast (a window, or black tape on white paper). Turn the lens gently to focus.

6. **Live view:** with the monitor closed, run
   ```
   python ov7670_live.py COM11       (your Mega 2 port)
   ```
   It starts in **fast** mode: continuous **40 × 30** video at about **3–4 frames per second**. The title bar shows
   the frames per second.

   | Key | Does |
   |---|---|
   | **F** | switch between **fast** (40 × 30 video) and **detail** (80 × 60, about 0.3–1 frame/s, with zoom) |
   | **+ / −** | fast mode: camera faster / slower. If the picture gets stripy or stops, press **−** |
   | **1 2 3 4** | detail mode: whole view, zoom ×2, ×4, ×8 (4 = full sensor sharpness, best for focusing) |
   | **S** | save the current frame as PNG (in the sketch folder) |
   | **E** | lock / unlock the auto exposure |
   | **O** | other byte order, if the picture looks flat grey (the script tries this by itself first) |
   | **Q** | quit |

   - **Zoom (detail mode).** The Mega can only show 80 × 60 pixels, so zooming shows a smaller middle part of the
     scene with more detail:

     | Key | View | 1 pixel = | Speed |
     |---|---|---|---|
     | 1 | whole scene | 8 × 8 sensor pixels | ~1 frame/s |
     | 2 | middle half | 4 × 4 | ~0.6 frame/s |
     | 3 | middle quarter | 2 × 2 | ~0.3 frame/s |
     | 4 | middle eighth | **1 sensor pixel (full sharpness)** | ~0.3 frame/s |

   - Sharp stills: `python ov7670_grab.py COM11 zoom3` (160 × 120 sensor pixels, the middle quarter) or `zoom4`
     (80 × 60). Without `zoomN` it takes the whole view.
   - If a zoomed picture is off-centre or has a dark edge, send it: the window numbers may need adjusting for your
     module.
   - Real full-size live video comes with the S3 (test-bench web page, Camera tab).

**If steps 3–4 pass but the picture is noise or stripes,** the camera is fine. Many OV7670 boards output only
**2.8 V** signals, just below what a 5 V Mega is guaranteed to read as "high", so some bits read wrong. The S3 reads
them correctly. Don't change anything on the camera.

When finished, unplug the camera and keep it in its anti-static bag with the lens cap on until the S3 comes.

### A13. N20 motor tester with a live GUI (speed, RPM, torque, matching pair)

Tests all four N20 encoder motors one by one and picks the best-matched pair for left / right.

It works with either driver; pick it in the GUI's **Driver** box:
- **DRV8833** – the robot's own driver (31 kHz PWM). No current reading, but you can use a multimeter.
- **MC33926 dual carrier** (recommended for testing) – 18 kHz PWM plus a **current sensor** (FB) and a fault
  flag (SF). The GUI then shows current and power live and works out the stall current and torque constant.

**What you need:**
- Mega 1 and the battery through the fuse and switch, plus the DRV8833 (A7 + A8 wiring) **or** the MC33926 carrier;
- a clamp or tape to hold the motor at the table edge;
- for the torque test: about 1 m of thread, a small cup or bag, and weights (coins, sand), weighed on a kitchen scale;
- optional with the DRV8833: the multimeter on its 10 A range in series with the motor's red wire, to read current.

![N20 motor tester wiring](images/n20_motor_tester_schematic.png)

**Wiring with the DRV8833:** exactly as A7 + A8. The motor goes on **AOUT1 / AOUT2**; its encoder A → **D2**,
B → **D3**, VCC → 5V, GND → GND. Channel B (BOUT, encoder D18 / D19) also works: choose it in the GUI.

![N20 motor tester wiring with the MC33926](images/n20_motor_tester_mc33926_schematic.png)

**Wiring with the MC33926 carrier** (same Mega pins as the robot, plus two):

| MC33926 pin | Goes to | Note |
|---|---|---|
| VDD | Mega 5V | logic supply |
| GND (logic side) | Mega GND | |
| EN | D4 | high = on (the sketch turns it off when stopped) |
| M1IN1 / M1IN2 | D5 / D6 | PWM, 18 kHz |
| M1D1 | GND | **must** be low, or the outputs stay off |
| M1nD2 | 5V | **must** be high, or the outputs stay off |
| M1FB | A3 | current: about 0.525 V per A |
| M1nSF | D12 | low = fault (over-current, over-heat, under-voltage) |
| INV, SLEW | not connected | |
| VIN / GND (power side) | battery + through switch and 5 A fuse / battery − | |
| M1OUT1 / M1OUT2 | motor red / white | |

Channel B uses the M2 side: M2IN1 D7, M2IN2 D8, M2FB A4, M2nSF D11, M2D1 → GND, M2nD2 → 5V, encoder D18 / D19.
Join battery −, carrier GND and Mega GND.

**How the current is read:** FB measures the current through the motor while the PWM is "on". The GUI shows
**motor A** (that reading), **battery A** (≈ motor A × duty, what the pack supplies) and **input power W**
(battery V × battery A). Below about 12 % duty the motor reading is not shown, because the FB signal is too short to
average reliably. Readings under ~0.05 A are rough (each ADC step is about 9 mA).

**Software:**
1. Upload `firmware/selftest/n20_motor_test/n20_motor_test.ino` to Mega 1 (Arduino IDE, or `env:n20_motor_test` in VS Code).
2. `pip install pyserial` (once). Close the Serial Monitor.
3. Run:
   ```
   python n20_tester_gui.py
   ```
   from the `firmware\selftest\n20_motor_test` folder.
4. In the GUI:
   - pick the **Port** and press **Connect**;
   - pick the **Driver** (DRV8833 or MC33926) and the **Channel** (A or B);
   - type the **Motor** name (M1 … M4; label the motors with tape) and the **battery voltage** from your multimeter.

**Safety:**
- **Max %** is 80 by default: a 6 V motor on a 2S pack. Leave it there.
- The motor stops 0.5 s after the PC goes quiet.
- The big red **STOP** (or Space) works on every tab.

**Live tab:**
- big RPM figure, wheel speed, encoder count and errors;
- a scrolling 10 s speed chart;
- with the MC33926: motor current, battery current, input power, driver fault, and a live current chart;
- a power slider, Forward / Reverse / Coast / Brake buttons.

**Tests tab** (for each motor, in this order):

| Test | What you do | Pass guide |
|---|---|---|
| 1 Encoder check | Motor off. Mark the tyre, press the button, turn it **exactly 10 turns forward** by hand, press **Done** | counts per turn the same on all motors (±2 %), **0 encoder errors**, "forward counts UP" |
| 2 Speed sweep | Wheel in the air; it runs 5 % steps up to Max %, forward then reverse (~40 s). With the MC33926 it also records the current at every step | forward and reverse within 5 % of each other; the dead zone (where it starts) similar on all motors; no-load current similar (MC33926) |
| 3 Step response | Wheel in the air; full power 0.3 s, then brake; again with coast | time constant similar on all motors (±20 %) |
| 4 Torque (winch) | Tie the thread to the wheel (or a spool on the shaft), weight hanging down from the table edge. Type the mass (incl. cup) and the radius (wheel = 21.5 mm), press Run. Repeat with 3–4 different weights, light to heavy | the speed-vs-torque points lie on a line; the stall-torque estimate is similar on all motors. Each run lasts at most 2 s and stops when it stalls. With the MC33926 it also records the current, fits the **torque constant Kt** (mN·m per A) and gives the **stall current** and a second stall-torque estimate from it; the two estimates should agree within ~15 % |
| 5 Steadiness | Wheel in the air; 10 s at 50 % | wobble under 5 % (more means gearbox wear, a bad spot, or encoder noise) |

**Current with the DRV8833 (optional):** type the multimeter readings in the boxes and press **Save current readings**.
With the MC33926 this is automatic.

**Compare motors tab:**
- one table with every motor (with the MC33926 also: no-load A at 60 %, stall A, Kt);
- the speed curves of all motors on one chart, and all speed-vs-torque points on another;
- **the best-matched pair for left / right**;
- the matching **`ENC_CPR`, `PWM_MIN` and `KFF`** values. Put them in `firmware/mega_body/mega_body.ino` (and
  `ENC_CPR` also in `firmware/esp32s3_brain/config.h`), then upload again.

Results are saved per motor in `firmware/selftest/n20_motor_test/results/` (one `.json` file each). **Export CSV**
writes a table. **Export report PNG** draws all the charts (needs `pip install matplotlib`). Keep the other two motors
as spares.

Phase A result: write PASS / FAIL for each part in the sheet at the end. Fix or replace anything that fails
**before** soldering.

---

## Phase B – after the perfboard is built (`perf_layout.pdf`, `perf_netlist.md`)

> **v4.4 / 3S:** build the deck from `hardware/electronics_v4.4/` (step pictures `deck_v44_step1-5.png`, wire list `deck_v44_wires.md`). It has a third buck for the motors: set it to **7.4 V** before connecting the DRV8833.

1. **Stage 0 checks** from the prototype guide (`docs/GuardianBot_v4.2_prototype_guide.md`, section 5):
   - beep-test every wire;
   - check there is no short from VBAT, +5V, +5V5 or +3V3 to GND.
2. Power the board with the battery. Measure **+5V** (any ToF header pin 1) and **+5V5** (SV_L pin 2).
3. Plug **Mega 1** onto the board (upside-down, on its spacers). Upload `mega_selftest` with the **battery off**,
   then unplug the USB.

   **USB and battery at the same time.** On the perfboard the Mega's 5V pin is the board's +5V, so a normal USB
   cable plus the battery joins the PC's 5 V to the buck's 5 V (there is no diode between them). For the tests
   below, make a **data-only USB cable**:
   - Take a spare USB-A to USB-B cable and open the outer jacket in the middle.
   - Cut the **red** wire only, and tape both ends.
   - Mark the cable "DATA ONLY".

   With it, the serial monitor works while the battery powers everything. Never use a normal cable with the
   battery on.
4. Plug the modules into their headers (`perf_wiring.md`).
   - The 2 ToF go on **TF** (front, XSHUT D30) and **TFL** (front-left, D31). The other 6 come later.
5. Battery on, then the **data-only** USB cable. Run every test again in order: **1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13**.
   - Test **13** (battery): compare with the multimeter at the battery. Pass: within 0.1 V.
   - Test **12** now includes the buzzer through the BC547.
   - The SG90 tilt servo: plug it into **SV_L** for test 10. On the robot its signal comes from the S3 later.

### B1. Link circuit test with the ESP8266 (stands in for the S3)

This proves the level-shifter part of the board: the BS170 / 2N7000 or the BC547 version, R3–R6 and C5.

| ESP8266 pin (NodeMCU / D1 mini name) | Perfboard **LINK** header |
|---|---|
| — | pin 1 (5V): **leave empty**, the ESP8266 runs from its own USB cable |
| GND | pin 2 (GND) |
| **D2** (GPIO4) = ESP RX | pin 3 (ESP_RX) |
| **D1** (GPIO5) = ESP TX | pin 4 (ESP_TX) |
| **3V3** | pin 5 (+3V3) |

1. Pick **env:esp8266_link_test**, → Upload to the ESP8266, then 🔌 Monitor. If both the ESP8266 and Mega 1 are
   on USB, set their ports first (section 0, step 6). Keep one monitor open for each board (each opens in its own
   terminal tab).
2. On Mega 1 (`mega_selftest`), run test **14** (link echo).
3. Pass: the ESP8266 prints `-> PASS` (fewer than 1 % bad), and Mega 1 counts the echoed bytes going up.
4. If it fails:
   - `nothing comes back`: check D1 / D2 aren't swapped, 3V3 and GND connected, and Mega 1 is in test 14;
   - errors: check the transistor's legs (BS170 is D G S; 2N7000 is S G D; for BC547, E B C with the 10 k in the base)
     and the R3 / R4 values (1.8 k / 3.3 k).

---

## Phase C – the real firmware + the fake brain

Now Mega 1 runs the real **`mega_body`** firmware, exactly as in the competition. Mega 2 plays the S3: it sends
the same commands and reads the same telemetry (same `protocol.h`, 250000 baud).

### C1. Upload

1. **Mega 1 (on the robot):** **env:mega_body** → Upload (battery off while uploading; then unplug the USB,
   or use the data-only cable).
2. **Mega 2:** **env:mega_fake_brain** → Upload.

### C2. Connect Mega 2 to the robot (4 Dupont leads)

| Mega 2 pin | On the perfboard (Phase C) | Bench without the perfboard |
|---|---|---|
| **TX2 (D16)** | LINK pin 4 (ESP_TX) | Mega 1 **RX2 (D17)** |
| **RX2 (D17)** | LINK pin 3 (ESP_RX) | Mega 1 **TX2 (D16)** |
| **3.3V** | LINK pin 5 (+3V3), which powers the shifter, as the S3 would | not needed |
| **GND** | LINK pin 2 (GND) | Mega 1 GND |

Mega 2 runs from your laptop's USB. Pick **env:mega_fake_brain** and open its 🔌 Monitor. Set both boards' COM
ports first (section 0, step 6).

### C3. Checks (wheels in the air first)

| Step | Do | Pass |
|---|---|---|
| 1 | Robot battery on. Look at the OLED | Line 1 `ToF 2/8 gyro ok` (2 because you have 2 ToF), then `FAKE BRAIN (Mega 2)` |
| 2 | Watch Mega 2's monitor | `link 50/s`. `bad` grows by at most a few per minute. `gyro-ok` shown |
| 3 | Look at the printed sonar, ToF, line and TCS values; move your hand in front of each sensor | Same numbers as in Phase B |
| 4 | Type `w` + Enter (forward, 150 mm/s; moves stop by themselves after 5 s) | Both wheels turn forward; **L mm and R mm both go up** |
| 5 | `s`, `a`, `d`, `x` | Back; turn left (left wheel back, right forward); turn right; stop |
| 6 | `o`, `c` | Grippers open, then close |
| 7 | `b`, `g`, `z`, `f` | Blue LED, green LED, a beep, the colour-sensor white LEDs on / off |
| 8 | Press K1–K4 on the keypad | `keys 1...` … `...4` |
| 9 | Robot on the floor, `r` (zero), then `m` | Drives 1 m straight on the gyro. Measure the real distance: new `ENC_CPR` = 2800 × 1000 ÷ measured (mm). Put it in `mega_body.ino` and upload again |
| 10 | `r`, then `t` | Turns 360°. Must end facing where it started, within ±3° (a tape mark on the floor) |
| 11 | Pull the TX2 lead out of Mega 2 | Within a quarter of a second the robot stops: the 250 ms safety watchdog |

When all 11 steps pass, the robot body is ready for the S3. Go on with Phase S.

---

## Phase S – the ESP32-S3 N16R8

![ESP32-S3 bench wiring](images/esp32s3_selftest_schematic.png)

**Rules for the S3:**
- Its pins are **3.3 V only**. Anything from the Mega (5 V) goes through the **1k8 / 3k3 divider**. The OV7670 runs on
  the S3's **3V3** pin.
- Never use GPIO 35/36/37 (PSRAM), 19/20 (USB), 0/3/45/46 (start-up pins). Our pin map avoids them.
- The S3 board has two USB ports. Use the one marked **USB**. If upload fails there, use **COM** (or hold **BOOT**, tap
  **RST**, release BOOT, upload again).

**Upload settings:**
- **VS Code:** pick the folder (`esp32s3_selftest`, `5 esp32s3_testbench` or `6 esp32s3_brain`) and press Upload.
  `platformio.ini` already sets 16 MB flash, OPI PSRAM, USB CDC and the partitions. The first build downloads the ESP32
  tools (about 1 GB, 10–20 min).
- **Arduino IDE** (Boards Manager: *esp32 by Espressif*): board **ESP32S3 Dev Module**, Flash Size **16MB**,
  PSRAM **OPI PSRAM**, USB CDC On Boot **Enabled**, Partition Scheme **16M Flash (3MB APP/9.9MB FATFS)**.

### S1. Board check (S3 alone on USB)
1. Upload `firmware/selftest/esp32s3_selftest`. Open the serial monitor at 115200.
2. It prints the chip, flash and PSRAM. Press **p** for the 4 MB PSRAM test.
- **Pass:** `ESP32-S3`, `flash 16 MB PASS`, `PSRAM 8 MB PASS`, `PSRAM test ... 0 bad words PASS`.
- PSRAM 0 MB: the board is not an N16R8, or PSRAM is not set to **OPI** (Arduino IDE). The camera and the brain need it.

### S2. OV7670 on the S3
Wire the camera as in the picture: 14 signal wires, 3V3, GND, RESET → 3V3, PWDN → GND, and **4.7k pull-ups from SIOC
and SIOD to 3V3**. Use short wires (10 cm), or the robot's ribbon.
1. Press **c**. It prints `camera start: ok, PID 0x76 PASS`, then a 48 × 32 text picture and the average colour.
2. Hold your hand in front: the text picture must change. Press **c** again for a new picture.
3. Hold red, green and blue paper in front: that colour must be the highest in `average R G B`.
- **No PID / start FAILED:** SIOC / SIOD swapped, missing pull-ups, XCLK (GPIO15) not connected, or no 3V3.
- **PID ok but no picture:** press **RST**, then **s** (signal check, before any **c**). It runs the camera clock at
  10 MHz and prints XCLK, PCLK, lines/s, frames/s, lines per frame and D0–D7. Expected before **c**: XCLK 10.00 MHz,
  about 12 frames/s and ~510 lines per frame, all D lines OK. A D line marked **WEAK / DEAD** switches far less than
  the others: replace that wire. Then **RST**, **c**, and **r**: **r** shows the timing in picture mode (expected
  120 lines per frame) and the camera registers. Camera driver error messages (`cam_hal: ...`) also appear now.
- **`cam_hal: FB-SIZE: 30720 != 38400`**: fixed in `cam_ov7670.h` (window rows 10..498, 122 lines: the S3 capture
  copies a frame in 5 blocks of 24 lines and drops it if the last block is not full). If it ever comes back, press
  **d** after **c**: it prints frames/s, lines and bytes per line and finds a working vertical setting.
- **Faster frames (less blur / bending when the camera moves):** after **c** press **f** to step the speed 1 → 2 → 3
  (about 7 / 14 / 25 frames/s; the clock on the wire stays 10 MHz, the camera's PLL does the rest). Keep the fastest
  speed whose frames are ACCEPTED with a clean picture: set `CAM_SPEED` in `cam_ov7670.h` (all copies). The default
  is **2** (tested on 20 cm jumpers: accepted, clean). Speed 3 also worked on the bench but needs the short 10 cm ribbon.
  Our OV7670 returns garbage when its registers are read back, so the camera library sets a wrong clock (2 frames/s).
  **k** only writes: it sets the clock divider to 4 (~12 frames/s), then the vertical scale and window until each frame
  has exactly 120 lines, and says `PASS` only when a 38400-byte frame arrives. Then press **c** for the picture, and
  send the printed values to Claude so they go into `cam_ov7670.h` permanently (brain and test bench too).
- **All lines OK but still no picture, or stripes:** press **x** (restarts the camera at 8 MHz), then **c**. If that
  works, set `CAM_XCLK_HZ 8000000` in `cam_ov7670.h` (all copies), or use shorter wires.
- **Red and blue swapped:** `CAM_SWAP_BYTES` in `cam_ov7670.h` (set it in the selftest, test bench and brain copies).

### S3. The test-bench web page (S3 alone)
1. Upload `firmware/esp32s3_testbench`.
2. On a phone or laptop, join the Wi-Fi **GuardianBot-test** (password `aprobotix26`). Open **http://192.168.4.1**.
3. **Camera** tab: the picture must show, the right way up (floor at the bottom) and not mirrored. If not, set
   `CAM_VFLIP` / `CAM_HMIRROR` in `cam_ov7670.h` (both copies) and upload again.
- **Pass:** the page loads, the picture updates. The status shows **Mega link LOST** (expected: no Mega yet).

### S4. Tilt servo (SG90 on GPIO21)
Power the servo from the **5.5 V servo buck** (or a 5 V supply of at least 1 A), not from the S3's 5V pin. Join the
grounds.
1. Upload `esp32s3_selftest` again and press **t**: 90° → 60° → 120° → 90°.
- **Pass:** it moves smoothly both ways and is quiet at 90°. If the S3 resets when the servo moves, its supply is too
  weak.

### S5. Link to the Mega (250 000 baud, both directions)

![S5 link wiring](images/esp32s3_s5_link_wiring.png)

Mega 1 runs **`mega_body`** (upload it first). Both boards may run from USB.
1. **Loopback first** (no Mega): jumper **GPIO42 → GPIO41**, press **l**. **Pass:** `2000 of 2000 bytes back`.
2. Remove the jumper and wire the link:

   | From | To | |
   |---|---|---|
   | Mega **TX2 (D16)** | **1k** → middle point; **2.2k** (or 2 × 1k in series) from the middle point to **GND**; middle point → S3 **GPIO41** | the divider is a must (5 V → ~3.4 V). Any ~1 : 2 pair works (1k8/3k3, 2k2/3k3, 4k7/10k, 10k/2 × 10k). Measure the middle point first: ≤ 3.5 V |
   | S3 **GPIO42** | Mega **RX2 (D17)** | direct |
   | S3 **GND** | Mega **GND** | |

   On the robot the PCB deck "BRAIN" socket has the divider and the shifter: plug the S3 in there instead.

   Parts on the Mega that the test checks (pins from `mega_body/pins.h`):

   | Part | Wiring |
   |---|---|
   | Blue LED | **A1** → 330 Ω–1k → LED long leg (+); short leg (−) → GND |
   | Keypad 1×4 | common → GND; K1 → **D47**, K2 → **D48**, K3 → **D49**, K4 → **D53** |
   | Left N20 encoder (no motor power) | VCC → 5V, GND → GND, A → **D2**, B → **D3** |
   | OLED (optional) | VCC → 5V, GND → GND, SDA → **D20**, SCL → **D21** |

   Not needed: battery, motors, motor driver, ToF, gyro (battery reads ~0 mV, gyro / ToF show `--`).
3. Press **m** (10 s). While it runs, **press K1, K2, K3, K4** and **turn a wheel by hand**. Every second it prints
   messages/s, bad and lost messages, battery mV, the keys held, the encoder counts, gyro and ToF flags.
   - **Mega → S3 pass:** about 50 messages/s (~500 in 10 s), **0 bad**, at most 2 lost; every key shows `yes`;
     `wheel turned: yes`.
   - **S3 → Mega pass:** the Mega's **blue LED blinks** (twice a second) and the OLED shows `S3 LINK OK`.
   - Nothing received: Mega TX2 (D16), the divider, common GND, `mega_body` running? Bad / lost messages: divider
     values, loose wire. No blink: GPIO42 → RX2 (D17), common GND.

### S6. Test bench driving the robot (wheels in the air first)
Upload `esp32s3_testbench`, connect the S3 to the robot, and open the page. Follow the **prototype guide, section 7**:
- **Sensors:** every sensor live (8 ToF, sonars, line array, colour, gyro, encoders, battery).
- **Drive:** the joystick moves the wheels the right way. Stop the page: the wheels stop within 0.3 s.
- **Calibrate:** 1 m drive (`ENC_CPR`), 360° spin, gripper angles, ToF offsets, camera white balance. They are saved
  in the S3's flash, and the brain loads them.
- **Pass:** the status shows **Mega link 50 fps**, and everything above works.

### S7. Brain firmware dry run
1. Upload `esp32s3_brain`. Wi-Fi is **off** in it (rule 4.2: no remote control). Always upload it again after using the
   test bench.
2. Serial monitor at 115200: `GuardianBot v4.2 brain ready - K1 start, K3 Section 3 restart, K4 white balance`.
3. Wheels in the air: **K4** on white paper (white balance), then **K1**. The wheels must turn and the log must show
   the sensor readings.
4. On the floor at the START area: **K1**. Watch the first section and stop it with the switch.
- **Pass:** it starts, follows the first part of Section 1 and the log has no link errors.

---

## Results sheet (copy and fill in)

**1 Dec 2026:** the team reports that every part of the electronics has been tested and works. The measured numbers have not been written in yet; fill them in below when you have them.

| Part | Phase A (bench) | Phase B (perfboard) | Notes (numbers) |
|---|---|---|---|
| GY-50 gyro (0x69, 90° turn) | | | bias, noise, turn ° |
| OLED | | | |
| VL53L0X #1 (front) | | | 100 mm reads …, 300 mm reads … |
| VL53L0X #2 (front-left) | | | |
| HC-SR04 front | | | 200 mm reads … |
| HC-SR04 back | | | |
| QTR-8RC (8 sensors) | | | white …, black … |
| TCS3200 floor | | | white R G B C |
| TCS3200 front | | | |
| Encoder left | | | counts / turn |
| Encoder right | | | counts / turn |
| Motor left (both ways) | | | |
| Motor right (both ways) | | | |
| N20 tester: best pair, ENC_CPR / PWM_MIN / KFF (A13); stall A, Kt with the MC33926 | | — | pair …, values …, stall … A, Kt … |
| Gripper servo left | | | |
| Gripper servo right | | | |
| SG90 tilt servo | | | |
| Keypad K1–K4 | | | |
| LED blue / green | | | |
| Buzzer | — | | |
| Battery reading (A0) | — | | Mega … V, meter … V |
| LM2596 5.0 V / HW-319 5.5 V | | | |
| OV7670 on Mega 2 (ID 0x76 / lines / picture) | | — | ID …, lines …, picture ok? |
| Link circuit (ESP8266) | — | | bad % |
| Fake brain C3 steps 1–11 | — | | ENC_CPR = … |
| S1 S3 board: flash 16 MB, PSRAM 8 MB, PSRAM test | | — | |
| S2 OV7670 on the S3 (PID 0x76, picture, colours) | | — | frames/s …, SWAP / VFLIP / HMIRROR = … |
| S3 test-bench page + camera tab | | — | |
| S4 tilt servo on GPIO21 | | — | |
| S5 link: loopback, Mega → S3 (msg/s, bad, lost, keys, wheel), S3 → Mega (blue LED) | | | … of 2000, … msg/s |
| S6 test bench on the robot (sensors, drive, calibrate) | — | | ENC_CPR …, ToF offsets … |
| S7 brain dry run (K4, K1, Section 1 start) | — | | |

## When something fails

- **Nothing on I2C:**
  - SDA and SCL swapped, no common GND, or a module powered from 3.3 V.
  - On the Mega, SDA is **D20** and SCL **D21** (also on the two pins next to AREF; use one pair only).
- **One I2C part kills the whole bus** (scan hangs or finds nothing): unplug the I2C modules one by one until the others come back.
- **Readings jump around:** a loose Dupont lead. Press each connector and watch the numbers.
- **The same test fails on both Megas:** the module (or its lead) is bad. **Passes on Mega 2 only:** the pin on Mega 1 is damaged. Tell me which pin and I'll move it in the firmware.
- **The Mega resets when a motor or servo starts:** the motor or servo is powered from the Mega's 5V, or the GND is missing. Use the battery / buck as in A8 and A9.
