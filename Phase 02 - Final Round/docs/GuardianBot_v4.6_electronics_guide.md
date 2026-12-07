# GuardianBot v4.6 – electronics build guide (solder, wire, power up, test)

This guide takes the bench-tested parts to a finished, wired robot. It covers:

- the **9 × 15 cm single-dot perfboard deck** (the Arduino Mega plugs onto it upside-down);
- the **5 × 7 cm single-dot ESP32-S3 carrier**;
- every lead from the boards to the modules, the motor drivers and the battery;
- the first power-up and the tests.

The robot is v4.6: the generated v4.6 acrylic body (`hardware/acrylic_v4.6`) with the v4.5 circuit (two Pololu VNH5019 drivers, 12 V N20 motors, 3S pack).

The circuit is generated from the firmware pin files (`firmware/mega_body/pins.h`, `firmware/esp32s3_brain/cam_ov7670.h`, `config.h`), so these drawings and the firmware always agree. **Don't move a wire to a different Mega pin** without changing `pins.h` and regenerating.

| You need | File (all in `Phase 02 - Final Round/`) |
|---|---|
| Schematics, 5 sheets | `hardware/electronics_v4.6/GuardianBot_v4.6_schematics.pdf` |
| Deck: parts side | `hardware/electronics_v4.6/deck_v46_top.png` |
| Deck: solder side, steps 1–5 | `hardware/electronics_v4.6/deck_v46_step1.png` … `deck_v46_step5.png` |
| Deck: wire tick-list (95 wires + 23 bridges) | `hardware/electronics_v4.6/deck_v46_wires.md` |
| Deck: everything + 1:1 pages to print | `hardware/electronics_v4.6/GuardianBot_v4.6_perfboard_deck.pdf` |
| S3 carrier: pictures, tick-list, PDF | `hardware/electronics_v4.6/s3_carrier_*.png`, `s3_carrier_wires.md`, `GuardianBot_v4.6_S3_carrier.pdf` |
| Where the wires run in the body | `hardware/acrylic_v4.6/wiring_routes.png` |
| Tests after the build | `docs/GuardianBot_v4.6_test_guide.md` |

---

## 1. Parts and materials

### 1.1 On the deck (9 × 15 cm single-dot perfboard)

| Part | Qty | Where (pin 1) | Notes |
|---|---|---|---|
| Single-dot perfboard 9 × 15 cm, 2.54 mm pitch | 1 | – | one pad per hole, **not** stripboard |
| Long-pin male headers (for the Mega) | about 90 pins | the Mega footprint | pins about 11 mm above the board; from 1×40 strips |
| M3 × 11 mm spacers + M3 screws | 4 | the 4 Mega holes | |
| Straight male headers (1×40 strips, break to length) | **132 pins** | see 1.4 | 1 × 1-pin, 9 × 2, 4 × 3, 5 × 4, 10 × 5, 2 × 6, 1 × 8, 1 × 11 |
| Resistor 20 kΩ ¼ W | 1 | R1, R5C20 | battery sense |
| Resistor 10 kΩ | 3 | R2 R5C24, R5 R34C29, R6 R32C32 | battery sense; R5 = Q1 base resistor, R6 = RX2 pull-up |
| Resistor 330 Ω | 2 | R7 R5C29, R8 R6C30 | LEDs |
| Resistor 1 kΩ | 1 | R9 R32C20 | buzzer transistor base |
| Resistor 1.8 kΩ | 1 | R3 R33C24 | link divider |
| Resistor 3.3 kΩ | 1 | R4 R34C24 | link divider |
| Ceramic capacitor 100 nF | 2 | C4 R6C24, C5 R34C34 | |
| BC547 (or 2N2222 / S8050, legs reversed) | **2** | Q1 R33C29, Q2 R33C20 | Q1 = link level shifter (common base), Q2 = buzzer driver; both flat side to the BACK |

### 1.2 On the S3 carrier (5 × 7 cm single-dot perfboard, 18 × 24 holes)

| Part | Qty | Notes |
|---|---|---|
| Single-dot perfboard 5 × 7 cm | 1 | |
| 1×22 female header | 2 | J1 (front), J3 (rear), **10 holes apart** |
| 1×18 male header | 1 | CAM, front edge |
| 1×5 male header, 1×2 male header, 1 male pin | 1 each | LINK, PWR, T21 (rear edge) |
| Resistor 4.7 kΩ | 2 | R10 (SIOC), R11 (SIOD) pull-ups |
| M3 × 6 mm nylon spacers + M3 screws | 2 | top-deck holes (−5.5, ±32.5) |

### 1.3 Off the boards

| Part | Qty | Notes |
|---|---|---|
| 3S LiPo 11.1 V (110 × 35 × 25 mm), XT60 | 1 | between the mid and top decks (v4.6) |
| XT60 female lead, 5 A blade or glass fuse + holder, toggle switch (≥ 5 A) | 1 each | in the battery + lead |
| LM2596 buck module | 1 | **5.00 V** logic rail |
| HW-319 buck module (input ≥ 13 V) | 1 | **5.50 V** servo rail |
| Electrolytic 470 µF 16 V | 2 | one on each buck output |
| Pololu VNH5019 motor driver carrier (#1451) | 2 | on the top deck (engraved outlines) |
| Electrolytic 100 µF 25 V (or higher) | 2 | one across each VNH5019 VIN / GND |
| 12 V N20 encoder motors | 2 | |
| Active buzzer (5 V), blue LED, green LED | 1 each | |

### 1.4 Wire and leads

| What | How much |
|---|---|
| 0.5 mm solid-core insulated wire (24 AWG), several colours | about 8.2 m for the deck and 1.4 m for the carrier, plus spare |
| 22 AWG stranded (red, black, purple) | about 2 m (battery, bucks, VNH power) |
| 20 AWG (red, black) | about 0.5 m (battery → fuse → switch → BAT) |
| Female–female Dupont jumpers 10–20 cm | about 80 (1 per module pin) + an 18-wire ribbon for the camera |
| Heat-shrink, cable ties, foam tape, velcro pad | – |

**Wire colours (use them, they save hours):**

| Colour | Use |
|---|---|
| red | +5 V |
| orange | +5V5 (servos) |
| purple | battery (VBAT) |
| black | GND |
| yellow | SDA |
| green | SCL |
| pink | +3V3 |
| any other | signals |

### 1.5 Tools

- Soldering iron (330–360 °C) with a fine tip, 0.6–0.8 mm rosin-core solder, flux.
- Multimeter with continuity beep.
- Flush cutters and wire strippers.
- Hand drill with 3.3 mm and 1 mm bits, a small file, a craft knife.
- Helping hands. Desoldering wick for mistakes.

---

## 2. Before you start

- **Read the hole names right.** **R** = row counted from the FRONT edge, **C** = column from the LEFT edge, both seen from the **top** (parts side, robot front pointing away from you).
- The **step pictures are drawn from the solder side** (the board turned over), so left and right are swapped in them. Work from the picture, and use the R/C names in the tick-list to double-check each end.
- A **red square** marks pin 1 of each header.
- **Rules every time you power up:**
  - Battery switch OFF while soldering or plugging.
  - Never USB and battery together with a normal cable: on this deck the Mega's 5V pin **is** the +5V rail. Use a **data-only** USB cable (red wire cut) when the battery is on.
  - Unplug the carrier's PWR 5 V lead whenever the S3 is on USB.
  - Wheels in the air for the first run of any motor test.
- The S3 pins are **3.3 V only**. The deck already has the divider (Mega → S3) and the BC547 shifter (S3 → Mega). Never wire a Mega pin straight to an S3 pin.

---

## 3. Build the deck

![Deck, parts side](../hardware/electronics_v4.6/deck_v46_top.png)

### 3.1 Cut and drill the board

1. Print the 1:1 top page of `GuardianBot_v4.6_perfboard_deck.pdf` at **100 % / Actual size**. Check the 100 mm ruler.
2. Lay the 9 × 15 cm board on it, with the hole grid on the printed grid, and mark:
   - **the outline:** cut the two rear corners (the notch at x < −35 mm), and round the front corners to the circle;
   - **two cut-outs** under the Mega's USB-B socket and DC jack (red hatched);
   - **the slot** under Mega D8–D10, about 3 mm × 9 mm (red box in the middle of the rear row);
   - **8 holes, 3.3 mm (red circles):**
     - 4 for the Mega's M3 spacers;
     - 4 for the deck rods, at (40, ±50) at the front corners and **(−30, ±50)** at the rear. The rear pair moved in v4.6 to match the v4.6 mid deck; the v4.5 board had them at ±55.
3. Cut with the craft knife (score both sides and snap) or a fine saw, and file the edges smooth.
4. **Check the fit:** put the board on the v4.6 mid deck. All 4 rod holes must line up with the deck's rods at (40, ±50) and (−30, ±50). The other mid-deck rods, (60, ±30) and (−40, ±50), are outside the board.

### 3.2 The Mega's headers (first)

1. Break the long-pin headers to the Mega's rows: power 8, A0–A7 8, A8–A15 8, D0–D7 8, D14–D21 8, and the 2 × 18 at the end.
2. Push them through the board **from the bottom**, so the long pins stand up on the top side.
3. Plug the Mega onto them **upside-down** (components facing the board) on its 4 spacers, so every pin lines up. Then solder the pins underneath.
4. **The slot pins:**
   - put a 3-pin long header into the Mega's **D8, D9, D10** sockets;
   - they hang down through the slot; you'll solder wires straight onto them in steps 3 and 5;
   - D11 is not used.
5. Take the Mega off again until the board is finished.

### 3.3 The small parts (top side)

Solder the lowest parts first so the board sits flat:

1. **Resistors:**
   - R1 20 k, R2 10 k, R3 1.8 k, R4 3.3 k, R5 10 k, R6 10 k;
   - R7 and R8 330 Ω, R9 1 k.

   Lay them flat; positions are in the table in 1.1 and on `deck_v46_top.png`. Resistors have no polarity.
2. **Capacitors** C4 and C5, 100 nF (no polarity).
3. **Transistors: FLAT SIDE TOWARDS THE BACK EDGE** (the red bar on `deck_v46_top.png`):
   Both transistors are **BC547**. A BC547 read with its flat side facing you is C B E, left to right, so on the deck the flat side faces the back.
   - **Q1 BC547 (link level shifter)** at R33: **C in C29, B in C30, E in C31**.
     - The 2N7000 that was planned here was not available. The BC547 works in **common base**: the emitter goes to the S3's TX, the base to 3.3 V through R5 (10 k), and the collector to Mega RX2 with R6 (10 k) to 5 V.
     - When the S3 sends 0 the transistor turns on and pulls RX2 low. When it sends 1 (3.3 V) the transistor is off and R6 pulls RX2 up to 5 V.
     - The signal is not inverted, and it is fast enough for 250 000 baud.
   - **Q2 BC547 (buzzer driver)** at R33: **C in C20, B in C21, E in C22**.
   - A **2N2222 or S8050** is E B C: put it in **flat side to the front** (either place).
   - Older notes said "flat side to the front" for the BC547, which is backwards. Follow the red bar on `deck_v46_top.png`.

### 3.4 The headers (top side)

| Row | Headers (pin 1 first) |
|---|---|
| R1, front edge | **SDA C11–C20 (10)**, **XSHUT C21–C28 (8)**, US_F C30 (2), QTR C36 (9) |
| R2 | **SCL C11–C20 (10)**, right behind SDA |
| R3 | **BUS C10 (6)**, TCS_FLOOR C17 (3), VNH_R C22 (4), VNH_L C36 (4), VNHP_L C41, VNHP_R C44 |
| R5 | BAT C5, BK5in C8, BK6in C11, BK5out C14, BK6out C17, LEDS C34, S3PWR C43 |
| R29, rear row | ENC_L C13 (2), GRIP C27, TILT C31, T21 C34, LIFT C36, ENC_R C42 (2) |
| R31 | KEYPAD C22 (4), BUZZ C28 (1), LINK C30 (5) |

- **SDA and SCL are two 10-pin rows, one behind the other.** Use a 2 × 10 header, or two 1 × 10. XSHUT (1 × 8) continues the SDA row with no gap, so mark the join between SDA and XSHUT with a pen.
- The ToF, GYRO and OLED headers are gone. Their SDA / SCL go to the SDA / SCL rows and the ToF XSHUTs to the XSHUT row (5.5).
- Keep every header straight and fully down: solder one pin, check it's square, then solder the rest.

### 3.5 The wires (solder side), 5 steps

Every wire runs **in the gaps between the pad rows**, so it never touches another pad, and its two ends go into pads. Wires of different nets may cross; they are insulated.

**For each wire:**
1. Cut it to the length in `deck_v46_wires.md` (6 mm stripped at each end is included).
2. Bend it along the route in the step picture.
3. Push each end through or onto its pad and solder it.
4. Tick it off.

Solder bridges (B1, B2, …) join two neighbouring pads with a blob of solder or a cut-off resistor leg.

| Step | Picture | What | Wires |
|---|---|---|---|
| 1 | `deck_v46_step1.png` | **power**: battery (incl. both VNH VIN), 5 V, 5.5 V, 3.3 V, GND, and the **BUS** header to the base deck | 38 + 2 bridges |
| 2 | `deck_v46_step2.png` | **I2C**: a solder bridge between every neighbouring pad of the SDA row and of the SCL row (9 + 9), one wire from each row to the Mega (D20, D21), and the 8 ToF **XSHUT** lines | 10 + 18 bridges |
| 3 | `deck_v46_step3.png` | **two VNH5019** drivers (INA, INB, PWM, CS) and the **encoders** | 12 |
| 4 | `deck_v46_step4.png` | **QTR-8RC**, front **sonar**, floor **TCS3200** | 14 |
| 5 | `deck_v46_step5.png` | keypad, LEDs, buzzer, battery sense, servos, **link to the S3** | 21 + 3 bridges |

Use 22 AWG for the VBAT, GND, +5V and +5V5 wires in step 1 (thick colours in the picture), and 24 AWG solid core for everything else.

**After every step (don't skip it):**
1. Beep-test every wire of the step from pad to pad.
2. Beep **VBAT**, **+5V**, **+5V5** and **+3V3** against **GND** and against each other: **no beep** allowed. VBAT is at BAT pin 1, +5V at BUS pin 1, +5V5 at GRIP pin 2, +3V3 at LINK pin 5.
3. Look for solder splashes between neighbouring pads, especially along the Mega rows.

![Step 1, power (solder side)](../hardware/electronics_v4.6/deck_v46_step1.png)

---

## 4. Build the ESP32-S3 carrier

![S3 carrier, parts side](../hardware/electronics_v4.6/s3_carrier_top.png)

1. Drill two **3.3 mm** holes in the end margins, on the middle row, **65 mm apart**. They match the top-deck holes at (−5.5, ±32.5).
2. Solder **J1** (front) and **J3** (rear), two 1×22 female headers **10 holes apart** (25.4 mm):
   - plug the S3 into them first so they line up, then solder;
   - the USB-C end points to the robot's **left**;
   - J1 carries every camera pin; J3 carries GPIO41/42 (link) and GPIO21 (tilt).
3. Solder **CAM** (1×18 male) on the front edge, **R10** and **R11** (4.7 kΩ) just behind it, and **LINK** (1×5), **PWR** (1×2) and **T21** (1 pin) on the rear edge.
4. Turn it over and solder the wires in 3 steps (`s3_carrier_step1.png` … `step3.png`, `s3_carrier_wires.md`):

   | Step | What | Wires |
   |---|---|---|
   | 1 | 5 V, 3.3 V, GND, camera RESET → 3V3, PWDN → GND | 12 + 2 bridges |
   | 2 | camera bus: D0–D7, PCLK, VSYNC, HREF, XCLK, SIOD, SIOC | 15 + 1 bridge |
   | 3 | link (GPIO41, GPIO42) and tilt servo signal (GPIO21) | 3 |
5. Beep-test: 3V3 and 5V must not be joined to GND or to each other.

**CAM pin order (pin 1 → 18):** 3V3, GND, SIOC, SIOD, VSYNC, HREF, PCLK, XCLK, D7, D6, D5, D4, D3, D2, D1, D0, RESET, PWDN.
- This is the OV7670's 2 × 9 header read pair by pair, so an 18-wire ribbon goes straight across.
- v4.6: the camera stands **upright** on the hand-drawn plate. Fit a **right-angle 2 × 9 header**, or bend its pins up, so the Dupont plugs stand **up** behind the plate. Plugs pointing straight back hit the mast and the tilt servo.

---

## 5. Wire everything together

![Wiring routes in the v4.6 body](../hardware/acrylic_v4.6/wiring_routes.png)

### 5.1 Battery harness (20 AWG)

LiPo + → XT60 → **5 A fuse** → **switch** → deck **BAT pin 1**. LiPo − → **BAT pin 2**.
- The pack sits between the mid and top decks on 3 mm foam on the Mega, held by a velcro pad on the top deck's underside.
- Its lead goes straight down at its back end.
- Keep the balance lead free so you can charge in place (balance charger only).

### 5.2 Buck converters (22 AWG; under the mid deck)

| Deck header | Goes to | Set to |
|---|---|---|
| BK5in 1 / 2 | LM2596 IN+ / IN− | |
| BK5out 1 / 2 | LM2596 OUT+ / OUT− | **5.00 V** |
| BK6in 1 / 2 | HW-319 IN+ / IN− | |
| BK6out 1 / 2 | HW-319 OUT+ / OUT− | **5.50 V** |

- Solder a **470 µF 16 V** straight across each buck's **output** terminals, + to OUT+.
- **Set both voltages with the meter before anything else is plugged in** (section 6).

### 5.3 The two VNH5019 motor drivers (top deck)

Each carrier gets three groups of wires:

| Group | Wires | To |
|---|---|---|
| **Logic**: 4 Dupont leads | INA, INB, PWM, CS | deck **VNH_L** (left motor) / **VNH_R** (right motor), same order, pin 1 = INA |
| **Logic power**: 2 leads | VDD, GND | the **5V / GND bus on the base deck** |
| **Power**: 2 × 22 AWG | VIN, GND | deck **VNHP_L** / **VNHP_R** (pin 1 = VIN = battery) |
| **Motor** | OUTA, OUTB | the N20's two motor terminals |

- **EN/DIAG A and EN/DIAG B:** leave them **unconnected**. They are pulled up on the carrier, which turns both half-bridges on.
- Solder a **100 µF 25 V** across VIN / GND **on each carrier**, + to VIN.
- If a wheel turns backwards on "forward", **swap that motor's OUTA and OUTB wires**. Don't change the firmware.
- The motor pair and encoder leads come up through the mid-deck slots at (−52, ±36). Tie them at (−52, ±24), and keep them clear of the wheels.

Mega pins, for reference:

| Driver | PWM | INA | INB | CS |
|---|---|---|---|---|
| Left | D5 | D7 | D8 | A3 |
| Right | D6 | D4 | D40 | A4 |

### 5.4 The 5 V / GND bus on the base deck

Every module's 5 V and GND are joined in parallel on a bus on the **base deck**, so the module headers on the mid deck carry **signals only**.

- **Build the bus:** two strips on the base deck, +5V and GND. Use a piece of stripboard, or two rows of male header soldered together, with enough pins for every module plus the feed.
- **Feed it from the mid deck** with header **BUS** (second front row, left of TCS_FLOOR): **+5V GND +5V GND +5V GND**. Run all **3 pairs** to the bus, so no single lead carries the whole current. Use 22 AWG or Dupont leads.
- **Plug every module's VCC / VIN into +5V and its GND into GND on the bus.** That covers:
  - the 8 ToF sensors, the QTR, the TCS3200, the sonar, the gyro, the OLED and both encoders;
  - the VDD / GND of both VNH5019s;
  - the keypad COM, the LEDs' common −, and the buzzer +.
- **TCS3200:** connect **S0 to +5V**, and **S1 and OE to GND** on the bus (20 % output scale; OE low = output on). The board has **no LED pin**: its white LEDs are always on. Mega D43 is not used.
- **Not on the bus:** the servos (GRIP, LIFT, TILT) stay on the deck's **+5V5** rail, and the ESP32-S3 keeps its own **S3PWR** and **LINK** leads. The battery and motor-driver VIN are unchanged.
- Beep the bus +5V to GND before plugging anything in: **no beep**.

### 5.5 Modules → deck headers (female–female Dupont)

Pin 1 is the header's **left** end seen from the top, robot facing away from you. VCC / VIN and GND of every module go to the base-deck bus (5.4).

| Module | Header | Pins in order |
|---|---|---|
| Any VL53L0X, gyro, OLED: SDA / SCL | **SDA** row / **SCL** row (R1 / R2, C11–C20) | any free pin of the row; plug SDA and SCL of one device into the same column so they stay in pairs |
| VL53L0X XSHUT | **XSHUT** (R1 C21–C28) | pin 1 front, 2 front-left, 3 front-right, 4 left-front, 5 left-rear, 6 right-front, 7 right-rear, 8 back |
| HC-SR04 (front only) | **US_F** | TRIG ECHO |
| QTR-8RC | **QTR** | LEDON 1 2 3 4 5 6 7 8 (sensor 1 = right-most from behind) |
| TCS3200, floor | **TCS_FLOOR** | S2 S3 OUT (S0, S1 and OE on the bus, see 5.4) |
| GY-50 gyro | SDA / SCL rows | (lies flat, chip up) |
| OLED 128 × 32 | SDA / SCL rows | |
| N20 encoder left / right | **ENC_L / ENC_R** | A B |
| SG90 claw grip | **GRIP** | brown red orange |
| SG90 claw lift | **LIFT** | brown red orange |
| SG90 camera tilt | **TILT** | brown red orange |
| Keypad 1 × 4 | **KEYPAD** | K1 K2 K3 K4 (COM to the GND bus) |
| Blue / green LED | **LEDS** | blue +, green + (common − to the GND bus; 330 Ω are on the deck) |
| Active buzzer | **BUZZ** | − (buzzer + to the 5V bus) |

Leave a **25 mm slack loop** in the GRIP and LIFT leads: the lift moves 15 mm.

### 5.6 Deck ↔ S3 carrier (3 cables)

| Cable | From deck | To carrier | Notes |
|---|---|---|---|
| **LINK**, 5 wires, straight | LINK pins 1–5 | LINK pins 1–5 | **pin 1 stays empty at both ends**; 2 GND, 3 ESP_RX (GPIO41), 4 ESP_TX (GPIO42), 5 +3V3 |
| **PWR**, 2 wires | S3PWR (5V, GND) | PWR (5V, GND) | powers the S3. Unplug the 5V lead while the S3 is on USB |
| **T21**, 1 wire | T21 | T21 | tilt servo signal (GPIO21) |

The camera ribbon goes from the carrier's CAM to the OV7670, pin 1 (3V3) to the camera's 3V3.

---

## 6. First power-up

Do this one stage at a time, with the meter.

1. **Nothing plugged in except the battery harness.**
   - Switch on.
   - VBAT at BAT and at VNHP_L / VNHP_R pin 1 must read 9.6–12.6 V.
   - Switch off.
2. **The bucks only (still no Mega, no modules).**
   - Plug in BK5in/out and BK6in/out, then switch on.
   - Turn the trimmers until LM2596 = **5.00 V** (BUS pin 1 to pin 2) and HW-319 = **5.50 V** (GRIP pin 2 to GND).
   - Switch off.
3. **The Mega.**
   - Plug the Mega onto its headers (upside-down) and switch on.
   - Its power LED comes on, and +5V stays at about 5.0 V.
   - Switch off. Upload `firmware/selftest/mega_selftest` with the **battery off**, then use the data-only cable from now on.
4. **Modules, a group at a time.** Switch off before each group:
   1. I2C (ToF, gyro, OLED)
   2. sonar, QTR, TCS
   3. encoders
   4. VNH5019 logic, then their VIN (**logic before VIN**)
   5. servos
   6. keypad, LEDs, buzzer

   After each group, run its self-test (section 7).
5. **The S3.**
   - Plug the S3 into the carrier and connect LINK, PWR and T21.
   - Upload `esp32s3_selftest` over USB with PWR unplugged. Then unplug USB and plug PWR in.

---

## 7. Tests

Follow `docs/GuardianBot_v4.6_test_guide.md` (cold checks, staged power-up, `mega_selftest` 1–14, gyro calibration, N20 numbers, S3 S1–S5 with the BC547 link, test bench, brain dry run). In short:

- section 2, `mega_selftest` tests 1–14;
- section 3, the N20 tester: measure `ENC_CPR`, `KFF` and `PWM_MIN` for the 12 V motors;
- section 4, S1–S5 on the S3;
- section 5, the test bench and the brain dry run.

Write the real numbers in that guide's results sheet.

---

## 8. When something is wrong

| Symptom | Check |
|---|---|
| Something gets hot at switch-on | Switch off at once. Beep VBAT / +5V / +5V5 to GND. Check the 470 µF / 100 µF polarity and the transistors (both BC547s flat side to the BACK) |
| A rail reads wrong | The buck was not set before connecting, or BKxin / BKxout are swapped |
| Nothing on I2C | SDA / SCL swapped at a header, no common GND, or one module kills the bus: unplug them one by one |
| One ToF missing | Its XSHUT lead (D30–D37) or its plug. On the rear row, check you didn't plug a ToF into ENC_L by mistake |
| Motor doesn't turn, CS reads 0 | VIN missing on VNHP, INA / INB / PWM leads swapped, or EN/DIAG pulled low (leave them open) |
| Wheel turns backwards | Swap that motor's OUTA / OUTB |
| Mega resets when a servo or motor starts | A servo on +5V instead of +5V5, or a missing GND lead |
| S3 link: nothing or errors | LINK cable not straight (pin 3 = GPIO41, 4 = GPIO42), +3V3 missing on LINK pin 5, **Q1 turned the wrong way** (BC547 flat side must face the back: C in C29, E in C31), R5 not on Q1's base (C30), R3 / R4 values |
| Camera: no PID | SIOC / SIOD swapped, R10 / R11 missing, XCLK (GPIO15) open, camera not on 3V3 |
| Readings jump | A loose Dupont lead: press each plug and watch the numbers |

---

## 9. Sign-off checklist

- [ ] Deck: 95 wires + 23 bridges ticked, every step beep-tested, no rail shorted
- [ ] Carrier: 30 wires + 3 bridges ticked, 3V3 / 5V not shorted
- [ ] Rod holes line up with the v4.6 mid deck: (40, ±50), (−30, ±50)
- [ ] Bucks set: 5.00 V and 5.50 V, measured at the headers
- [ ] 470 µF on each buck output, 100 µF on each VNH5019, + to +
- [ ] Q1 and Q2 (both BC547) flat side to the BACK edge
- [ ] EN/DIAG left open on both VNH5019s
- [ ] Battery: fuse and switch in the + lead, pack clamped, balance lead free
- [ ] Servo leads with a slack loop; motor and encoder leads tied clear of the wheels
- [ ] `mega_selftest` 1–14 pass, S1–S5 pass, numbers in the results sheet
- [ ] `esp32s3_brain` uploaded last (no Wi-Fi in competition)
