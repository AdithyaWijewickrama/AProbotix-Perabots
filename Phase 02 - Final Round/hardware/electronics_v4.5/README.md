# GuardianBot v4.5 – electronics: two VNH5019 motor drivers, no back sonar, no front colour sensor

Everything here is generated from the firmware pin files. The pins are never typed twice: the source is
`firmware/mega_body/pins.h`, `firmware/esp32s3_brain/cam_ov7670.h` and `config.h`. The scripts stop with an error if a pin, net or hole doesn't match.

This folder has everything for the v4.5 electronics: the schematics, the 9 × 15 cm perfboard mid deck and the 5 × 7 cm ESP32-S3 carrier. The carrier circuit is the same as in v4.4; its files are regenerated here under v4.5 names. The v4.4 files are archived in `versions/v4.4_acrylic_3s/archive/`.

## What changed from v4.4

| Change | Deck headers | Mega pins |
|---|---|---|
| **2 × Pololu VNH5019 carrier (#1451)**, one per 12 V N20, replace the DRV8833 | **VNH_L** at R3C34–39 (the old DRV_C place) and **VNH_R** at R3C20–25 (the old front-TCS place). Both are 6 pins: VDD GND INA INB PWM CS | Left: PWM **D5** (OC3A), INA **D7**, INB **D8**, CS **A3**. Right: PWM **D6** (OC4A), INA **D4**, INB **D40**, CS **A4** |
| VNH VIN **straight from VBAT** (3S, 9.6–12.6 V; the VNH5019 takes 5.5–24 V). The **7.4 V motor buck (LM2596 #2) is removed**, along with its BK7in / BK7out headers and the VMOT rail | **VNHP_L** R3C41–42 and **VNHP_R** R3C44–45: VIN GND | – |
| **Back HC-SR04 removed** | US_B gone | D40 is reused for MR_INB; D11 is free |
| **Front TCS3200 removed** (the floor TCS3200 stays) | TCS_FRONT gone | D44 and D51 are free |

EN/DIAG A and EN/DIAG B on the carriers stay **unconnected**: they are pulled up on the board, so both half-bridges are on. The firmware brakes both motors (INA = INB = 0, PWM 0) when the brain goes quiet for 250 ms.

## Files

| File | What |
|---|---|
| **`GuardianBot_v4.5_schematics.pdf`** (+ `schematic_1…5_*.png`) | 5 sheets, as in v4.4. Sheet 1 now has 2 bucks and VBAT going to both VNH VIN. Sheet 3 shows the two VNH5019s with their motors. |
| **`GuardianBot_v4.5_perfboard_deck.pdf`** | 9 × 15 cm mid deck: top view, bottom view, the 5 step pages, and 1:1 pages |
| `deck_v45_top.png`, `deck_v45_step1…5.png`, `deck_v45_bottom_all.png` | parts side, the solder steps (solder side), and all wires |
| **`deck_v45_wires.md`** | the tick-list: 147 wires + 6 bridges, about 8.2 m |
| **`GuardianBot_v4.5_S3_carrier.pdf`**, `s3_carrier_*.png`, **`s3_carrier_wires.md`** | the ESP32-S3 carrier (5 × 7 cm single-dot, 3 steps, 30 wires + 3 bridges) |
| `make_schematics.py`, `perf_deck_v45.py`, `s3_carrier.py`, `perfroute.py` | the generators (`pip install matplotlib shapely`). `perf_deck_v45.py` takes the header placement from `../prototype/perf_layout.py` (a library now) and applies the v4.5 changes and pin cross-check on top |

Hole names: **R** = row from the front edge, **C** = column from the left edge, both counted on the **top** (parts side). The step pictures are mirrored (solder side), so read positions from the picture and use the R/C names to double-check.

## Wiring each VNH5019 carrier

The carriers sit off the deck (see the v4.5 acrylic / 3-D model) and are wired with Dupont leads and 22 AWG.

- **Logic** (Dupont, 6 wires, to VNH_L / VNH_R):
  - VDD ← +5V, GND ← GND;
  - INA, INB, PWM;
  - CS → Mega A3 (left) / A4 (right).
- **Power** (22 AWG, 2 wires, to VNHP_L / VNHP_R):
  - VIN ← VBAT, GND ← GND;
  - solder a **100 µF 25 V (or more) electrolytic** across VIN / GND on each carrier.
- **Motor:** OUTA / OUTB to the N20's two terminals. If a wheel turns the wrong way on "forward", swap that motor's OUTA and OUTB wires. Don't change the firmware.

## How to build the deck

1. **Cut the board.** Cut the 9 × 15 cm perfboard to the outline on the 1:1 page of `GuardianBot_v4.5_perfboard_deck.pdf`, with the notches it shows (Mega USB-B and DC jack). Cut the **slot** under D8–D10, about 3 mm wide and 9 mm long. Drill 3.3 mm at the 4 deck-rod holes and the 4 Mega spacer holes.
2. **Long-pin headers for the Mega.** Push them through from the **bottom** so the long pins stick up. Plug the Mega (upside down) onto them on M3 × 11 mm spacers before soldering, so they line up. Then solder from below.
3. **The 3 slot pins.** Put a 3-pin long header into the Mega's D8, D9 and D10 sockets. They hang down through the slot; solder the wires straight onto them. D11 is not used in v4.5.
4. Solder every header, resistor, capacitor and transistor from `deck_v45_top.png`. Pin 1 (red square) goes where the picture shows it. Both transistors go **flat side to the BACK edge** (corrected 3 Dec 2026: "flat side to the front" put them in reversed; see `hardware/electronics_v4.6/README.md`).
5. Turn the board over and solder **step 1**, power: 72 wires + 2 bridges, from `deck_v45_step1.png`. Tick each wire off in `deck_v45_wires.md`, then beep-test the step. Check with the meter that **VBAT, +5V, +5V5 and +3V3 are not joined to GND or to each other**. There is no VMOT in v4.5.
6. Do steps 2–5 the same way, beep-testing after each one. Step 3 is the two VNH5019s and the encoders (12 wires).
7. **Before plugging in any module:** connect only the battery and the two bucks, and set each with the meter: LM2596 = **5.00 V**, HW-319 = **5.50 V**. Then measure every rail at its headers.
8. Plug in the modules (table below). Plug the VNH logic leads in **before** VIN. First motor test: `firmware/selftest/mega_selftest`, test 9, **wheels in the air**. It also prints each motor's current from CS.

Wire: 0.5 mm solid-core (24 AWG) for signals; 22 AWG for VBAT, GND, +5V and +5V5. About 8.2 m for the deck and 1.4 m for the carrier.

## Power

| From | To | Notes |
|---|---|---|
| LiPo + | 5 A fuse → switch → **BAT** pin 1 | 20 AWG |
| LiPo − | **BAT** pin 2 | |
| **BK5in** / **BK5out** | LM2596 IN / OUT | set to **5.00 V** before connecting; 470 µF 16 V across its output |
| **BK6in** / **BK6out** | HW-319 IN / OUT | set to **5.50 V** before connecting (servo rail); 470 µF 16 V across its output |
| **VNHP_L** / **VNHP_R** (VIN GND) | left / right VNH5019 VIN / GND | 22 AWG; 100 µF 25 V across each carrier's VIN / GND |

The Mega gets its 5 V from the board through its 5V pin. **Never** power it from the DC jack as well, and don't connect USB while the battery switch is on (there is no back-feed diode).

## Modules: what plugs in where

Female–female Dupont leads go to the labelled male headers. Pin 1 is the header's **left** end (seen from the top, robot facing away from you). For the headers that run front to back (TRF, TRR, TB), pin 1 is the **front** end. How each sensor's plug fits on the robot is covered in `../acrylic_v4.5/README.md` ("Connectors").

| Module | Header (pins in order) |
|---|---|
| VL53L0X front / FL / FR | **TF / TFL / TFR**: VIN GND SDA SCL XSHUT |
| VL53L0X left-front / left-rear | **TLF / TLR** (rear row) |
| VL53L0X right-front / right-rear / back | **TRF / TRR / TB** (right end, front → back) |
| HC-SR04 (front only) | **US_F**: VCC TRIG ECHO GND |
| QTR-8RC | **QTR**: VCC GND LEDON 1 2 3 4 5 6 7 8 (sensor 1 = right-most) |
| TCS3200 (floor only) | **TCS_FLOOR**: VCC GND S0 S1 S2 S3 OUT LED |
| GY-50 gyro | **GYRO**: VCC GND SDA SCL |
| OLED 128 × 32 | **OLED**: VCC GND SDA SCL |
| VNH5019 left / right, logic | **VNH_L / VNH_R**: VDD GND INA INB PWM CS |
| VNH5019 left / right, power | **VNHP_L / VNHP_R**: VIN GND |
| Motors | left N20 → left VNH OUTA / OUTB; right → right VNH (not through the board) |
| Encoders | **ENC_L / ENC_R**: VCC GND A B |
| Claw servos | **GRIP** (D45) / **LIFT** (D46): brown (GND) red (+5V5) orange (signal) |
| SG90 tilt servo | **TILT**: brown red orange. **T21** (1 pin) → ESP32-S3 GPIO21 |
| Keypad 1 × 4 | **KEYPAD**: COM K1 K2 K3 K4 |
| LEDs | **LEDS**: blue +, green +, common − (330 Ω on the board) |
| Active buzzer | **BUZZ**: + − |
| ESP32-S3 | **S3PWR**: 5V GND. **LINK**: pin 1 (5V) empty, then GND, GPIO41 (RX), GPIO42 (TX), 3V3 |

**Unplug the S3PWR 5 V lead whenever the S3 is on USB.**

## The ESP32-S3 carrier (5 × 7 cm, 18 × 24 holes)

- **J1 / J3:** two 1×22 female headers, **10 holes apart** (25.4 mm). Lay the S3 on them before soldering so they line up. USB-C end = robot's left. J1 (front row) carries all the camera pins; J3 carries GPIO41/42 (link) and GPIO21 (tilt).
- **CAM:** 1×18 male header at the front edge, with **R10 / R11 4.7 kΩ** pull-ups (SIOC, SIOD → 3V3). Camera RESET → 3V3 and PWDN → GND are wired on the carrier. The 18 camera wires are **soldered** onto the OV7670's cut-down pins (the camera is mounted upside down), with Dupont plugs at this end.
- **Rear edge:** **LINK** (5-wire cable to the deck's LINK header), **PWR** (5V / GND from S3PWR), **T21** (GPIO21 → deck T21).
- **Mounting:** two M3 holes 65 mm apart, at (−5.5, ±32.5) on the top deck (v4.5b: 11 mm further back than v4.4), on 6 mm nylon spacers.

## Firmware (already done)

`pins.h`, `mega_body.ino` (19.6 kHz PWM on Timer3/4, VNH brake, battery low 10.2 V), `mega_selftest` and the brain's `HAVE_FRONT_TCS = false` are all updated. `protocol.h` is unchanged.

**Re-measure** `ENC_CPR`, `KFF` and `PWM_MIN` for the 12 V N20s with the N20 tester before tuning.

## Regenerate

```
cd "Phase 02 - Final Round/hardware/electronics_v4.5"
python make_schematics.py    # 5 sheets + PDF
python perf_deck_v45.py      # deck pictures, PDF, deck_v45_wires.md
python s3_carrier.py         # carrier pictures, PDF, s3_carrier_wires.md
```
