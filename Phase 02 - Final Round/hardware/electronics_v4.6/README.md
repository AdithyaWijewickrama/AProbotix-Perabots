# GuardianBot v4.6 – electronics: schematics and single-dot perfboard layouts

**Build guide: [`docs/GuardianBot_v4.6_electronics_guide.md`](../../docs/GuardianBot_v4.6_electronics_guide.md)**. It covers parts, cutting, soldering order, every lead, first power-up and troubleshooting.

This folder is the v4.5 circuit (two Pololu VNH5019 drivers, 12 V N20 motors, 3S pack, front sonar only, floor TCS3200 only), fitted to the **generated v4.6 mid deck** (`hardware/acrylic_v4.6`). Everything is generated from the firmware pin files: `firmware/mega_body/pins.h`, `firmware/esp32s3_brain/cam_ov7670.h` and `config.h`. The scripts stop with an error if a pin, net, hole or clearance doesn't match.

## What changed from v4.5

| Change | Why |
|---|---|
| The two rear rod holes move from (−30, ±55) to **(−30, ±50)** | The v4.6 mid deck moved its rear rods (`ROD_R` in `acrylic_v4.6/make_full_acrylic.py`) to clear the side ToF stands |
| **ENC_L** moves one hole right: **R29C11–C14** (was C10–C13). It now stands right next to TLF | The new left rear rod was 4.4 mm from ENC_L pin 1; the minimum is 4.8 mm |
| **Both transistors are BC547, flat side to the BACK edge** (red bar on `deck_v46_top.png`). **Q1** (S3 TX → Mega RX2 level shifter, 7 Dec 2026) is a BC547 in **common base**: C = MEGA_RX2 (C29), B = Q1_B (C30, R5 10 k to +3V3), E = ESP_TX (C31). R6 stays the 10 k pull-up on RX2. R5 is now the base resistor; the old ESP_TX pull-up is gone | The 2N7000 was not available. Common base keeps the signal non-inverted: S3 0 → transistor on → RX2 low, S3 1 → off → RX2 pulled to 5 V. With the S3 off its TX floats, so no emitter current flows and RX2 idles high. A BC547 read with the flat side facing you is C B E |
| **5 V / GND bus on the base deck (4 Dec 2026).** Module headers carry **signals only**; their VCC/VIN and GND (8 ToF, QTR, TCS3200 incl. S0/S1, sonar, gyro, OLED, encoders, both VNH5019 VDD/GND, keypad COM, LED common −, buzzer +) plug into a bus on the base deck. New header **BUS** (second front row, left of TCS_FLOOR): **+5V GND +5V GND +5V GND**, 3 pairs to the bus. TCS_FLOOR's 4 signal pins moved 2 holes right. Servos (+5V5), S3PWR/LINK, BAT, bucks and VNHP keep their power pins | Every module's 5 V and GND are joined in parallel on the base deck, so they don't each need a pair of deck pins |
| **One I2C block (6 Dec 2026).** All SDA / SCL leads plug into two 10-pin rows at the front: **SDA R1 C11–C20** and **SCL R2 C11–C20** (8 ToF + gyro + OLED, any pin). Each row is joined by solder bridges (9 + 9) plus one wire to the Mega (D20 / D21). The 8 ToF XSHUTs are one row, **XSHUT R1 C21–C28**. The edge ToF headers (TF … TB), GYRO and OLED headers are gone | One straight solder run per I2C line instead of 10 wires each, and every ToF plugs in at the front |
| **Colour sensor without an LED pin (6 Dec 2026).** The team's TCS3200 board has **OE** (output enable, active low) instead of LED: OE goes to **GND** on the base-deck bus, TCS_FLOOR is 3 pins (**S2 S3 OUT**, R3 C17–C19) and Mega **D43 is not wired** (the firmware still drives it; harmless) | The board's white LEDs are always on, and OE must be low or OUT gives no pulses |
| Camera: upright on the hand-drawn plate with a **right-angle 2 × 9 header**; plain 18-wire Dupont ribbon | v4.6 camera plate (`CAM_VFLIP 0`, `CAM_HMIRROR 0` in the firmware) |

With the base-deck bus and the I2C block the deck has **95 wires + 23 bridges** (was 147 + 6); the S3 carrier is unchanged, 30 wires + 3 bridges. See section 5.4 of the build guide for the bus.

## Files

| File | What |
|---|---|
| **`GuardianBot_v4.6_schematics.pdf`** (+ `schematic_1…5_*.png`) | 5 sheets: power, the Mega, every module, deck circuits, ESP32-S3 + camera + tilt |
| **`GuardianBot_v4.6_perfboard_deck.pdf`** | the 9 × 15 cm deck: top view, all wires, the 5 step pages, and 1:1 top and bottom pages |
| `deck_v46_top.png` | parts side (pin 1 = red square, transistor flat side = red bar) |
| `deck_v46_step1.png` … `deck_v46_step5.png` | solder side, one step each (bold, numbered = this step) |
| `deck_v46_bottom_all.png` | every wire at once, for checking |
| **`deck_v46_wires.md`** | tick-list: number, net, from / to (part pin and hole), cut length, colour |
| **`GuardianBot_v4.6_S3_carrier.pdf`**, `s3_carrier_*.png`, **`s3_carrier_wires.md`** | the 5 × 7 cm ESP32-S3 carrier, 3 steps |
| **`breadboard_v46.md`**, `breadboard_v46.png` / `.pdf` | **Test version on a breadboard**: the Mega circuit on one full-size breadboard (rails, I2C bus, battery divider, LED resistors, buzzer transistor, S3 level shifting); every other module lead goes straight to its Mega pin. Checked against the deck netlist by `breadboard_v46.py` |
| `perf_deck_v46.py`, `s3_carrier.py`, `make_schematics.py`, `perfroute.py` | the generators (`pip install matplotlib shapely`). `perf_deck_v46.py` takes the header placement from `../prototype/perf_layout.py` |

Hole names: **R** = row from the front edge, **C** = column from the left edge, both counted on the **top** (parts side). The step pictures are the solder side (mirrored).

## Regenerate

```
cd "Phase 02 - Final Round/hardware/electronics_v4.6"
python make_schematics.py
python perf_deck_v46.py
python s3_carrier.py
python breadboard_v46.py
```

If you build on the team's **hand-drawn mid deck** (`hardware/acrylic_v4.6_hand/H1_MID.dxf`), this board does **not** fit as it is. That deck's rod holes are at about (±27, ±49), on the Mega's corners. Its holes would have to move to (40, ±50) / (−30, ±50), or the board needs a new layout.
