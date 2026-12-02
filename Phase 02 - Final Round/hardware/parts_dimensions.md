# GuardianBot v4.5b – part dimensions used by the acrylic

This file lists every bought part that the acrylic has to fit. For each part it gives the size the CAD uses, the holes and connector side, where the number comes from, and whether you still need to check it with calipers.

- Sizes are in mm, as **L × W × H**.
- "CAD" is the value in `acrylic_v4.5/make_full_acrylic.py`, `make_robot_3d.py` and `cad/claw_geometry.py`.
- Generic modules have no single maker's drawing: boards from different sellers differ by 1–3 mm. Measure those before cutting. If a number differs by more than 0.5 mm, change it in the script and regenerate.

## 1. Boards and modules

| Part | Qty | CAD size / holes | Connector side | Source | Measure? |
|---|---|---|---|---|---|
| **ESP32-S3-DevKitC-1 N16R8** | 1 | 63 × 25.5 mm board (Espressif PCB drawing: 62.74 long, header rows 25.40 apart, 2.54 pitch); on its 5 × 7 cm perfboard carrier | 2 USB ports on the short end opposite the module | [Espressif user guide v1.1](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) → *Dimensions (PDF / DXF)*; [PCB drawing](https://dl.espressif.com/dl/PCB_ESP32-S3-DevKitC-1_V1_20210312CB.pdf) | no |
| S3 carrier perfboard | 1 | **50 × 70 mm**, 2 × M3 at (−5.5, ±32.5) on 6 mm standoffs (**v4.5b: 11 mm further back**) | camera header on the front row | project (`electronics_v4.5`, `s3_carrier.py`) | yes: hole spacing 65 mm |
| **Arduino Mega 2560** | 1 | 101.6 × 53.3 mm; mounted upside-down 11 mm above the perfboard | USB-B + DC jack on one short end | Arduino Mega 2560 Rev3 board files (Eagle) on [docs.arduino.cc](https://docs.arduino.cc/hardware/mega-2560/) | no |
| 9 × 15 cm perfboard (mid deck) | 1 | 90 × 150, cut to R 70, rod holes 3.2 | – | project | no |
| **Pololu VNH5019 carrier #1451** | 2 | **38.1 × 27.9 × 1.6 mm PCB, parts up to ~7.6 mm, 2 × 2.18 mm holes** | logic row on one long edge; VIN / OUTA / OUTB at the other | [Pololu #1451](https://www.pololu.com/product/1451) (dimension diagram on the page) | **yes:** is yours the Pololu board or a generic "VNH5019A" module (those are larger)? |
| 100 µF 25 V electrolytic on each VNH | 2 | 6.3 × 11 mm can; lay it flat | – | generic | – |
| **LM2596 buck (5.0 V logic)** | 1 | **43 × 21 × 14 mm**, 2 × M3 holes 30 × 16 mm diagonal | screw pads at both short ends | [ProtoSupplies LM2596S](https://protosupplies.com/product/lm2596s-adjustable-dc-dc-step-down-module/), [AZ-Delivery datasheet](https://cdn.shopify.com/s/files/1/1509/1638/files/AZ-LM2596S_datasheet.pdf) (43.6 × 21 × 13) | no |
| **HW-319 buck (5.5 V servos)** | 1 | CAD **22 × 17 × 6 mm** under the mid deck at x 28–50, y −30…−13 | – | "HW-319" is a PCB marking used on several LM2596-family boards; sellers list sizes from 22 × 17 mm (mini) up to 53 × 26 mm (LED voltmeter version) | **YES – most important.** If yours is larger than 22 × 17, tell me and I'll move it |
| **VL53L0/1XV2** ToF (GY-530, purple) | 8 (7 base + 1 back) | **25 × 10 mm (user-measured)**, sensor at the **board centre**, 6 pins along one 25 mm edge (centred), 2 × M3 holes at the short ends (not used: boards are glued). v4.5c: front three lie **sideways** on P58 (sensor 58 mm, pins through a 16 × 3.35 window), the 4 side ones **stand** on P40 (sensor 40 mm, pins beside the 8 mm upright), the back one lies sideways on BTH (sensor 81 mm, pins under the hanger). Header soldered on the **back**, pins point into the robot | 6-pin header (VIN GND SCL SDA GPIO1 XSHUT) | user measurement | no |
| **HC-SR04** | 1 (front) | **45 × 20 mm PCB**, cans Ø16 × 12 mm, centres 26 mm apart | 4-pin header, bottom edge | common datasheet (ElecFreaks) | yes: can spacing 25–27 (the 17 mm holes allow ±1) |
| **QTR-8RC** | 1 | **74.9 × 12.7 mm** (2.95 × 0.5 in), 2 × #2 holes 2.75 in (69.85 mm) apart | **straight 11-pin header, soldered, pins up** (user), on the rear long edge: plugs up through the 29.5 × 3.4 base slot | [Pololu #961](https://www.pololu.com/product/961) dimension diagram | no |
| **TCS3200** (floor) | 1 | CAD **33.5 × 33.5 mm** (GY-31 style), 2 × M3 holes 22 mm apart on a diagonal, lens window 10 × 5; v4.5d centre **(21, −1), turned 90°** (pin rows left / right; countersunk M3 from the top) | **2 rows of 4 pins on opposite edges, pins up** (user): plugs up through 2 base slots | seller drawings (GY-31 ≈ 28–33 mm square; Waveshare = 36 × 20.6) | **yes:** board size and hole positions |
| **GY-50** (L3G4200D) gyro | 1 | CAD 16 × 22 mm on the perfboard | header on one short edge | seller listings (16–23 mm) | yes |
| **0.91" OLED 128 × 32** | 1 | **38 × 12 mm**, 4 × M2 at 34 × 8 (**v4.5b: front right, x 24…62, y −34…−22**) | 4-pin header at one short end (→ cable slot at x 18) | generic (Waveshare 0.91": 36 × 12.5) | **yes:** many 0.91" OLEDs have **no** holes – then use foam tape |
| **OV7670** (no FIFO) | 1 | **34 × 34 mm**, M2 at 28 mm square (v4.5c: 2 used) | **2 × 9 pins out of the back** (user): camera mounted upside down, wires soldered onto the cut pins | generic | yes: 28 mm hole square |
| 1 × 4 membrane keypad | 1 | 20 × 40 mm on the deck, ribbon through a 10 × 3 slot | ribbon at one end | generic | yes |
| 5 mm LEDs | 2 | Ø5.1 holes | – | – | no |

## 2. Motors, servos, wheels

| Part | Qty | CAD size | Source | Measure? |
|---|---|---|---|---|
| **12 V N20 gearmotor + encoder** | 2 | gearbox 12 × 10 mm, motor+encoder ≈ 24.5 mm behind the gearbox, D-shaft 3 mm | [Pololu micro metal gearmotors](https://www.pololu.com/category/60/micro-metal-gearmotors) (dimension drawing on each product page) | no |
| N20 bracket | 2 | screw pitch **18.0 mm** (user-measured), #2-56 / M2 | Pololu micro metal gearmotor bracket | no (already measured) |
| **SG90 servo** (tilt, grip, lift) | 3 | **22.8 × 12.2 × 22.7 mm** body, tabs 32.2 long, tab holes **27.8 mm** apart, tab top 15.9 above the bottom | Tower Pro SG90 datasheet (22.2 × 11.8 × 31 incl. shaft); clones run 22.5–23 mm | yes: body length and tab hole pitch |
| SG90 horns | 3 | centre boss Ø6.4; horn screws: **drill to your horn** (v4.5b) | – | – |
| Wheels | 2 | Ø43 × 19 mm silicone, D-hub | – | no |
| **Ball caster 3/8"** | 1 | Pololu #952: height 10.2 mm, 2 holes 13.5 mm apart (CAD slots allow 14–24) | [Pololu #952](https://www.pololu.com/product/952) | no |

## 3. Power

| Part | Qty | CAD size | Measure? |
|---|---|---|---|
| **3S LiPo** | 1 | **110 × 35 × 25 mm** on the tray (v4.5b: 2 mm further out, y 28.5…63.5) | **yes** – the end fences sit 0.5 mm from each end |
| XT60 plug | 1 | 15.8 × 8.1 mm → it must pass the **18 × 9 mm** battery-lead slot (v4.5b, was 14 × 6) | no |
| JST-XH 4-pin balance plug | 1 | 12.5 × 6 mm, passes the same slot | no |
| Switch + 5 A fuse | 1 + 1 | on the perfboard | – |

## 4. Wire sizes used for the slots (phase 2)

| Wire | Outside Ø | Plug that has to pass |
|---|---|---|
| Dupont lead (26 AWG) | 1.4 | single 2.54 housing 2.6 × 2.6 × 14 (one at a time) |
| 22 AWG silicone (VNH VIN / GND, motor) | 1.6–1.8 | – |
| N20 encoder cable (6-wire) | 1.2 each | 6-pin JST-SH / ZH ≈ 8 × 4 |
| OV7670 → S3 (18 jumpers) | – | stays on top of the deck (carrier front row → mast) |

## Caliper checklist (do this before cutting)

Tick each line and write the number you measured:

- [ ] **HW-319**: L × W × H = ______  (CAD 22 × 17 × 6)
- [ ] **VNH5019**: Pololu (38.1 × 27.9) or generic? ______
- [x] VL53L0/1XV2 board: 25 × 10, pins along a long edge, sensor centred (measured)
- [ ] TCS3200 board: L × W = ______ (33.5), hole positions ______
- [ ] OLED: L × W = ______ (38 × 12); holes? ______ (34 × 8)
- [ ] OV7670 hole square: ______ (28)
- [ ] SG90: body L = ______ (22.8), tab hole pitch = ______ (27.8)
- [ ] HC-SR04 can centres: ______ (26)
- [ ] S3 carrier hole spacing: ______ (65)
- [ ] 3S pack: L × W × H = ______ (110 × 35 × 25)
- [ ] Acrylic sheet thickness: ______ (3.0; slots are 3.2)
