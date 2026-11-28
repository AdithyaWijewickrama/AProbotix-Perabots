# GuardianBot v4.2 – prototype guide (perfboard deck + plastic sheet, no 3-D printer)

This guide builds a **test prototype** of v4.2 from things you can cut by hand:

- 3 mm plastic sheet for the decks and brackets;
- a 9 × 15 cm perfboard instead of the PCB deck, with the Mega plugged onto it upside-down, the same way as on the PCB;
- Dupont leads instead of JST connectors.

The circuit, the pins and the firmware are the same as the final robot. The final build is in
`docs/GuardianBot_v4.2_build_guide.md`.

The prototype has one job: prove that the electronics, the firmware and the sensor geometry work on a real floor
before you spend money on the PCB and the printed parts. Build it in the stages of section 5 and do not skip the
pass / fail checks. Most prototype failures come from a wiring or geometry slip that one of those checks catches in
two minutes.

---

## 1. Where every file is

All paths are inside `Phase 02 - Final Round/`.

| What | File | Use |
|---|---|---|
| **This guide** | `docs/GuardianBot_v4.2_prototype_guide.md` | |
| Cutting templates (print 1:1) | `hardware/prototype/cutting_templates.pdf` | 7 A4 pages: decks + every bracket |
| Template previews | `hardware/prototype/templates_p1.png` … `p7.png` | quick look, **don't print these** (not to scale) |
| Template generator | `hardware/prototype/make_templates.py` | re-run if you change a number in the geometry |
| Prototype mid deck (laser-cut file) | `hardware/prototype/deck_mid_perf.dxf` | only if you can get it laser-cut |
| Base / top deck (laser-cut files) | `hardware/acrylic/deck_base_3mm.dxf`, `deck_top_3mm.dxf` | same outlines as template pages 2 and 4 |
| **Perfboard deck layout** | `hardware/prototype/perf_layout.pdf` (enlarged top + bottom, then 1:1 top + bottom), `perf_layout_top.png`, `perf_layout_bottom.png` | parts side and wire side |
| **Perfboard wire list** | `hardware/prototype/perf_netlist.md` | every wire as hole → hole, with tick boxes |
| **Perfboard plugs / module wiring** | `hardware/prototype/perf_wiring.md` | which module goes on which header |
| Perfboard generator + checker | `hardware/prototype/perf_layout.py` | checks every Mega pin against `pins.h`, clearances and nets |
| (old option) vero boards A + B | `hardware/prototype/vero_layout.pdf`, `vero_layout.py` | not needed with the perfboard |
| **Wiring list** | `hardware/prototype/wiring_table.md` | every Dupont lead, module by module |
| Mega pin map | `firmware/mega_body/pins.h` | the source of truth for the Mega pins |
| Mega firmware | `firmware/mega_body/mega_body.ino` | body: motors, encoders, sensors, servos, OLED |
| ESP32-S3 brain (competition) | `firmware/esp32s3_brain/` (`config.h` = geometry + tuning) | **flash this before every run** |
| ESP32-S3 test bench (Wi-Fi page) | `firmware/esp32s3_testbench/` | testing and calibration only (section 7) |
| Firmware notes, boards, libraries | `firmware/README.md` | |
| **Sensor test guide** (Mega self-test, ESP8266 link test, fake brain) | `docs/GuardianBot_v4.2_sensor_test_guide.md`, sketches in `firmware/selftest/` | test every part before and after soldering |
| Robot geometry (simulation + CAD) | `hardware/cad/guardianbot_geometry.py` | every position in metres |
| Python brain (simulation) | `simulation/controllers/main_controller/main_controller.py` | same sensor table as `config.h` |
| Simulated test bench | `simulation/worlds/testbench.wbt` | the same web page at http://localhost:8080 |
| Wokwi (virtual Mega) | `simulation/wokwi/` | try the Mega firmware before you solder |
| Power / link circuit checks | `hardware/spice/` (`run_spice.py`) | SPICE checks of the bucks, servos and link |
| Final build guide | `docs/GuardianBot_v4.2_build_guide.md` | shopping list, PCB, final mechanics |

---

## 2. Things to be careful about before you build

1. **Sensor geometry is part of the program.** The brain knows where each sensor is (`config.h`, table `SENS`).
   - A ToF that sits 5 mm off or turned 5° makes the maze map wrong. The robot then turns early or late, or rubs the walls.
   - Aim for **±2 mm and ±2°** on every sensor.
   - Measure the finished prototype and update `config.h` (section 6). Measuring is easier than building perfectly.
2. **Cardboard / corrugated plastic bends.**
   - The decks, the camera mast and the tilt arm must be **stiff**: 3 mm PVC foam board, acrylic or polystyrene sheet.
   - Corrugated plastic is fine for the brackets only if you glue two layers with the flutes crossed.
   - A camera that sags 3° moves its view of the floor by about 2 cm at the far edge of the picture.
3. **Power safety.**
   - **Set both buck converters before you connect anything** to them: 5.0 V (logic) and 5.5 V (servos). Use the multimeter, with the LiPo connected but nothing on the outputs.
   - All grounds must be one ground: battery −, both bucks, Mega, S3, DRV8833 and every sensor.
   - Put a fuse (5 A) and a switch in the battery + lead.
4. **USB back-feed.**
   - When the Mega or the S3 is on USB **and** the battery is on, the USB 5 V and the buck 5 V meet.
   - Neither the PCB nor the prototype has a diode against this. **Don't connect a normal USB cable while the battery switch is on.** For the Serial Monitor with the battery on, use a **data-only** USB cable (red wire cut, see the sensor test guide, Phase B).
   - Easiest rule: flash with the battery off, test with USB unplugged.
5. **3.3 V vs 5 V.**
   - The ESP32-S3 is a 3.3 V part. Only the link circuit on the perfboard (2N7000 + divider) may connect it to the Mega.
   - Never wire a Mega pin straight to an S3 pin.
6. **I2C with 8 ToF + gyro + OLED.**
   - Keep the SDA / SCL leads short (under 20 cm each from the perfboard).
   - Twist SDA with a GND lead and SCL with another GND lead.
   - The pull-ups come from the modules themselves (most GY-VL53L0XV2 and gyro / OLED boards have 10 k on SDA and SCL; 10 boards in parallel is about 1 k, still fine). If the bus is flaky with everything connected, shorten the leads first.
7. **The OV7670 ribbon.**
   - 18 wires, 10–15 cm maximum, with one GND wire between data groups if you can.
   - The 4.7 k pull-ups on SIOD / SIOC are needed (the camera ID read fails without them).
   - Leave a loose loop at the tilt servo: the camera moves 29°.
8. **The perfboard.**
   - Every track cut must cut the copper all the way across. Check each one with the multimeter's beep, then check that neighbouring strips don't touch (solder bridges).
   - `perf_layout.py` already checked the layout against the firmware pins; your soldering is what needs checking.
9. **LiPo.**
   - Charge only with a balance charger. Don't run below 3.6 V per cell; the OLED shows the voltage.
   - Velcro strap on the base so it can't slide into the wheels.
10. **Weight and balance.**
    - Target under 650 g, with the battery over the caster side (front) as on the template.
    - If the robot wheelies when it brakes, move the battery 5–10 mm forward.
11. **Size.** Nothing may stick out past the 150 mm circle (top view). Check the gripper arms when they are open.

---

## 3. Missing parts – buy these

| Part | Qty | Notes |
|---|---|---|
| VL53L0X ToF modules (GY-VL53L0XV2) | 8 | buy 9–10: one spare |
| Perfboard 9 × 15 cm, 2.54 mm pads (no strips) | 1 | cut to the outline in `perf_layout.pdf` |
| Long-pin male headers (pins ≈ 20 mm) | 2 × 40 | the Mega plugs onto these |
| Straight male pin headers, 40-pin strips | 4 | every plug on the board |
| M3 × 11 mm spacers | 4 | hold the upside-down Mega |
| Thin single-core wire 24–26 AWG, 2–3 colours | 5 m | the 157 wires under the board |
| Dupont leads F-F, M-F (20 cm) | 40 + 40 | plus a crimp kit if you have one |
| Resistors 1/4 W | 20 k ×1, 10 k ×3, 3.3 k ×1, 1.8 k ×1, 1 k ×1, 330 Ω ×2, 4.7 k ×2 | 4.7 k = OV7670 SIOD / SIOC pull-ups |
| 2N7000 MOSFET | 1 | link level shifter |
| BC547 NPN | 1 | buzzer driver |
| Electrolytic caps | 470 µF 10 V ×2, 100 µF 10 V ×1 | bulk caps on the bucks / servo rail |
| Ceramic caps 100 nF | 2 | |
| Fuse holder + 5 A fuse, slide switch | 1 + 1 | battery + lead |
| M3 threaded rod (or 4 × 100 mm), M3 nuts + washers | 1 m, 40 + 40 | deck spacing |
| M3 screws 6–20 mm, M2 / M2.5 self-tappers | assorted | |
| 3 mm PVC foam board (or acrylic) | about 300 × 300 mm | decks, mast, brackets |
| Double-sided foam tape, zip ties, heat-shrink | | |

---

## 4. Make the plastic parts

1. Print `hardware/prototype/cutting_templates.pdf` with **Actual size / 100 %**. On page 1 the bar must measure **exactly 100 mm** and the square 50 × 50 mm. If not, fix the printer setting and print again.
2. Glue each page on the plastic with a glue stick.
3. Prick every hole centre with a pin. Drill a 1.5 mm pilot hole, then the final size (3.2 mm for M3, 2.7 mm for M2.5).
4. Score along the black lines with a sharp knife and a steel ruler, 3–4 passes, then snap or keep cutting.
5. Copy the **blue marks** (where each part goes) onto the plastic with a marker before you peel off the paper.
6. Dry-fit, then glue: super glue or plastic cement, plus a hot-glue fillet on the inside corners.

Template pages:

- p.2 base deck;
- p.3 plastic mid deck under the perfboard (the perfboard sits on it on 3–5 mm of nuts; the gripper servos stand in the perfboard's rear notches);
- p.4 top deck;
- p.5 camera mast + tilt arm + camera plate;
- p.6 ToF posts, back ToF hanger, front TCS bracket, caster spacer;
- p.7 HC-SR04 hangers, rear pocket, gripper arms;
- p.8 the old vero-board mid deck (not needed).

**Deck spacing.**
- Use M3 threaded rod at the 4 'rod' holes, with a nut above and below each deck.
- Set the **mid-deck underside 54.5 mm** and the **top-deck underside 89.5 mm above the base top surface**, at all four rods.
- Done this way, the plastic thickness doesn't change any sensor height.

> Note on the camera mast. In the v4.2 printed-part CAD (`camera_mast`), the notch under the servo runs through
> the middle of the lower SG90 tab screw hole. The template (p.5) puts 2.5 mm of plate back there. The camera still
> clears it by 2.8 mm at the −2° stop (checked against the CAD at −2°, 0°, 10°, 20° and 29°).

---

## 5. Staged bring-up – build a stage, pass its checks, then go on

Build the perfboard from `perf_layout.pdf` and `perf_netlist.md` (steps at the top of `perf_wiring.md`), and plug
the modules in as `perf_wiring.md` says. The ESP32-S3 ↔ OV7670 wiring is in `wiring_table.md`.

### Stage 0 – perfboard on the bench (Mega NOT plugged on, nothing else plugged in)

| Check | Pass |
|---|---|
| Every wire in `perf_netlist.md` | beep test end to end, tick it off |
| VBAT – GND, +5V – GND, +5V5 – GND, +3V3 – GND | > 1 kΩ (no short) |
| VBAT – +5V, +5V – +5V5 | no continuity |
| Divider: BAT pin 1 → Mega A0 pin | ≈ 20 k; A0 pin → GND ≈ 10 k |
| Neighbouring header pins | no solder bridges (beep each pair on the ToF and QTR headers) |

### Stage 1 – power only

1. Battery → fuse → switch → **BAT** header. Bucks on **BK5in / BK6in**, outputs not yet plugged in.
2. Switch on. Turn the trimmers to 5.00 V (buck 5) and 5.50 V (buck 6). Switch off and plug the outputs into **BK5out / BK6out**.
3. Switch on with nothing else connected.

| Check | Pass |
|---|---|
| +5V (e.g. any ToF header pin 1) | 4.95 – 5.05 V |
| +5V5 (SV_L pin 2) | 5.40 – 5.60 V |
| +3V3 (LINK pin 5) | 0 V for now (it comes from the S3) |
| Bucks after 1 min | cool to the touch |

### Stage 2 – Mega and its sensors (no motors, no servos yet)

1. Plug the Mega onto the perfboard (upside-down, on its 4 spacers); it gets 5 V and GND through its own pins.
2. Flash `firmware/mega_body` **with the battery off** (USB only). Then unplug USB and switch the battery on.
3. Add the sensors one group at a time, checking the OLED and the test bench (stage 4) or the Mega serial log after each group:
   - I2C: gyro, OLED, then the ToF one by one;
   - QTR, both TCS, both sonars, encoders, keypad, LEDs, buzzer.

| Check | Pass |
|---|---|
| OLED after power-on | `ToF 8/8 gyro ok` (with all 8 connected) |
| One ToF missing | the OLED count drops by one. Check that sensor's XSHUT lead (D30–D37) |
| Battery reading | within 0.1 V of the multimeter |
| LEDs, buzzer | both LEDs light for a moment at start-up; buzzer from the test bench Drive tab (stage 4) |

### Stage 3 – motors and encoders

1. DRV8833 under the mid deck: VIN from **DRV_P**, logic from **DRV_C** (D4–D8).
2. Motors to the DRV8833 outputs. Encoders to D2 / D3 (left) and D18 / D19 (right).
3. Robot on a box, wheels in the air.

| Check | Pass |
|---|---|
| Test bench Drive panel, joystick forward | both wheels turn forward, both encoder counts go **up** |
| Joystick left | left wheel slower / backward, yaw goes **up** (counter-clockwise) |
| Wrong direction | swap that motor's two leads. Wrong count sign: swap that encoder's A / B |

### Stage 4 – ESP32-S3 and the link (no camera yet)

1. S3 on the top deck. 5V from **S3PWR**; link leads GND / GPIO41 (RX) / GPIO42 (TX) / 3V3 to **LINK** pins 2–5.
2. Flash `firmware/esp32s3_testbench` (battery off). Then battery on, USB off.

| Check | Pass |
|---|---|
| OLED | `TEST FIRMWARE WIFI ON` |
| Phone / laptop | network `GuardianBot-test` visible, page at http://192.168.4.1 loads |
| Sensors tab → Status | link health OK, values changing |

### Stage 5 – camera

1. OV7670 on the tilt bracket (no servo power yet). Ribbon as in `wiring_table.md`, with 4.7 k pull-ups on SIOD / SIOC.

| Check | Pass |
|---|---|
| Camera tab | camera ID **0x76**, live picture |
| Measure the lens field of view (Camera tab) | **≥ 52°**. Save it |
| White balance on white paper | the grid shows white as white |

### Stage 6 – calibrate on the floor

Do the Calibrate tab in order: **1 → 2 → 3 → 4** (section 7).

| Check | Pass |
|---|---|
| Drive 1 m | measured distance within 1 % after saving `ENC_CPR` |
| Spin 360° on the gyro | ends within ±3° of the start heading; its wheel-track estimate within 3 % of 124 mm |
| Gripper | opens to the template width, closes on a 50 mm piece without the servo buzzing |
| ToF offsets | every sensor reads 100 ± 3 mm at a 100 mm card after saving |

Type the `ENC_CPR` value into `firmware/mega_body/mega_body.ino` too, and re-flash the Mega.

### Stage 7 – gripper servos and camera tilt

1. Gripper servos on **SV_L / SV_R**. SG90 tilt servo on **TILT**; **T21** → S3 GPIO21.
2. Flash `firmware/esp32s3_brain` (battery off).
3. Power up: the brain holds the servo at the maze view. Fit the tilt arm on the spline so the camera looks 29° down and the tail is about 1 mm above the **low** stop pin.

| Check | Pass |
|---|---|
| Maze view | servo silent, camera 29° down (camera plate 61° from the deck) |
| Section 3 board look | log line `camera board look` with four pieces. If the camera presses on the lower stop instead, set `TILT_DIR = +1` in `config.h` |
| +5V5 with both grippers stalled + SG90 moving | stays above 5.0 V |

### Stage 8 – full runs

- Flash `esp32s3_brain`. OLED: `READY 1:GO 3:S3 4:CAL`.
- **K4** with white paper under and in front (colour sensors and camera).
- **K1** at START.

Run each section on its own first, then the whole course. Use the Log tab of the test bench (test firmware) to
record a run's telemetry if something goes wrong. Then re-flash the brain.

---

## 6. Measure the sensor positions and update `config.h`

The robot frame: **origin = the middle of the wheel axle on the floor**, **x forward**, **y to the left**,
heading 0 = straight forward, positive = turning left (counter-clockwise from above), in **radians** in the code
(degrees × 0.01745).

### How to measure

1. Put the robot on a sheet of A3 paper (or two A4 taped together) on a flat table.
2. Mark where both tyres touch the paper (a pencil line along each tyre's inside face). Mark the middle of the two
   contact points: this is the **origin**. Draw the axle line through both contact points and the **x axis** square
   to it, forward.
3. For each sensor, drop a square (or a plumb line) from the **centre of its face** (the ToF chip lens, the middle
   between the two sonar transducers, the TCS lens) down to the paper. Mark it.
4. Measure **x** (along the x axis) and **y** (square to it) with a ruler, in mm.
5. **Heading:** hold a straightedge flat against the sensor's face and draw its line on the paper. The heading is
   square to that line; measure it from the x axis with a protractor.
6. **Height z** from the floor with a ruler (not in `config.h`, but it decides what the sensor sees: the side ToF at
   40 mm must see the 50 mm pieces, the back ToF at 90 mm must see over a held piece).

Allowed error: **±2 mm, ±2°**. Write down every value even when it is good, and keep the sheet.

### What to change

| Item | `firmware/esp32s3_brain/config.h` | design value |
|---|---|---|
| sonars, 8 ToF | `SENS[]`: `{x, y, a, maxr, sonar}` per line, order: us_front, us_back, tof_front, tof_fl, tof_fr, tof_lf, tof_lr, tof_rf, tof_rr, tof_back | e.g. tof_fl `{0.050f, 0.046f, M_PI_4}` |
| side ToF pair spacing | `SIDE_PAIR_DX` = x(tof_lf) − x(tof_lr) (use the mean of the left and right pairs) | 0.066 |
| floor colour sensor | `TCS_FLOOR_X`, `TCS_FLOOR_Y` | 0.012, 0.030 |
| line array | `LINE_X` (the sensor row's x) | 0.045 |
| wheels | `R_WHEEL` (measure 10 turns of the tyre / 2π / 10), `HALF_TRACK` (half the tyre-centre spacing) | 0.0215, 0.062 |
| camera | `CAM_X`, `CAM_Z` (lens centre in the maze view), `CAM_PITCH` (rad down) | 0.062, 0.140, 0.50 |
| tilt axis | `TILT_PX`, `TILT_PZ` (servo shaft centre) | 0.036, 0.151 |
| pocket | `POCKET_OFF` (held piece centre behind the axle) | 0.033 |
| encoder / gripper / ToF offsets | **don't edit**: set them on the test bench (saved in the S3 flash) | |

Notes:

- `HALF_TRACK` is fine-tuned by the test bench "Spin 360°" result; `ENC_CPR` by "Drive 1 m".
- Distance errors of a ToF (it reads 8 mm long, say) are fixed by **ToF offsets** on the test bench, **not** by moving
  its x / y.
- The front ToF and the front sonar must agree within 10 mm at a wall 200 mm away (Sensors tab). If they don't, one of
  the two x values is wrong.
- After editing `config.h`, re-flash `esp32s3_brain`.

**Keep the simulation in step (optional but recommended).** Put the same numbers in
`hardware/cad/guardianbot_geometry.py` (`TOF`, `US`, `TCS_FLOOR`, `LINE_X`, `CAM_X`, `CAM_Z`, `CAM_PITCH`,
`TILT_PIVOT`; metres, headings in radians). Put them also in the `SENS` table at the top of
`simulation/controllers/main_controller/main_controller.py`. Then run `python simulation/make_guardianbot.py` to
rebuild the robot model, and re-run the tests (`test/tools/run.sh`). The simulation then shows whether your
prototype's geometry still finishes the course.

---

## 7. The test-bench web page

It is for testing only: Wi-Fi is not allowed in a run (**rule 4.2**). **Always re-flash `esp32s3_brain` before a run.**

**Start it**

1. Upload `firmware/esp32s3_testbench` to the S3. In VS Code: open `GuardianBot.code-workspace`, pick
   **env:esp32s3_testbench**, → Upload (the board, PSRAM and partition settings are in its `platformio.ini`; setup in
   the sensor test guide, section 0). In the Arduino IDE: board "ESP32S3 Dev Module", PSRAM "OPI PSRAM";
   see `firmware/README.md`. The Mega keeps `mega_body`.
2. Power the robot. The OLED shows `TEST FIRMWARE WIFI ON`.
3. On a phone or laptop, join the Wi-Fi network **GuardianBot-test**, password **`aprobotix26`**.
4. Open **http://192.168.4.1**.

Without the robot, `simulation/worlds/testbench.wbt` in Webots serves the same page for the simulated robot at
http://localhost:8080. It is good for learning the page.

**The Drive panel** (bottom right on a laptop, along the bottom on a phone) is on every tab:

- a joystick, or the W A S D / arrow keys;
- a speed limit;
- a **STOP** button (Space also stops);
- the live wheel speeds and yaw.

The **–** button folds it away. The robot stops by itself if the page goes quiet for 0.3 s. Moving the joystick during
a calibration routine stops that routine.

**Tabs**

- **Sensors**
  - **Distance sensors (top view, front up):** a radar view of the 8 ToF and 2 sonar beams. Hold a box in front of
    each sensor and see that the **right** beam moves. This is the quickest way to find two swapped XSHUT leads.
  - **Line array QTR-8RC:** 8 bars, black = long decay time. Slide the robot over a black line: the bars must
    light up in order, left to right as seen from behind.
  - **Colour sensors TCS3200:** raw counts and the colour class for the floor and front sensors.
  - **Motion / Status:** gyro, encoders, battery, keys and link health.
- **Drive**
  - Gripper servos, LEDs, buzzer.
  - **Zero encoders + yaw** and **Re-measure gyro bias (keep still)**.
- **Camera**
  - **Live picture.**
  - **What the brain sees:** the 48 × 32 grid with colour classes.
  - **White balance:** paper in front of the camera, then **Capture white**.
  - **Measure the lens field of view:** tape two marks **D** mm apart on a wall and put the lens **L** mm from the
    wall. Enter D and L, click the two marks on the picture, then **Save lens FOV**. It must be ≥ 52°.
- **Calibrate** – do these in order; each one saves to the S3's flash, and the brain loads it at start-up:
  1. **Encoder counts per wheel turn:** mark the floor, press **Run 1 m**, measure how far it really went, type it
     in, then **Compute + save**. Copy the `ENC_CPR` value into `mega_body.ino` as well.
  2. **Turn 360° on the gyro:** **Spin 360°**. The robot should end where it started (±3°). A big error means a bad
     gyro bias (keep it still at power-on) or a wrong `HALF_TRACK`.
  3. **Gripper angles:** move each servo with its slider, then **Save left OPEN / CLOSED**, **Save right OPEN / CLOSED**.
     CLOSED must just hold a 50 mm piece **without the servo buzzing**.
  4. **ToF offsets:** hold a flat card exactly at the distance in the box (default 100 mm) from a sensor's face and
     press that sensor's **set at 100 mm** button. Repeat for all 8.
- **Log:** set the seconds (up to 60), press **Start**, drive or run, then **Download CSV**. The CSV holds all
  telemetry at 50 Hz.

The test bench does not drive the camera tilt servo. Its maze-view angle is set with the brain firmware
(`TILT_DEG_MAZE`, `TILT_DIR` in `config.h`, stage 7).

---

## 8. Before you order the PCB

Once the prototype finishes the whole course, compare its measured sensor sheet (section 6) with the design values.
The differences are what the PCB and the printed parts must reproduce.

- Small differences (under 2 mm / 2°): keep the design.
- Bigger differences: decide which one was right (prototype or simulation), then update
  `guardianbot_geometry.py` and re-generate the decks and parts before you cut acrylic or print.
