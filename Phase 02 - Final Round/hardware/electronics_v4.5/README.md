# GuardianBot v4.5 – electronics: two VNH5019 motor drivers, no back sonar, no front colour sensor

Everything here is generated from the firmware pin files. The pins are never typed twice: the source is
`firmware/mega_body/pins.h`, `firmware/esp32s3_brain/cam_ov7670.h` and `config.h`. The scripts stop with an error if a pin, net or hole doesn't match.

v4.5 changes only the motor drive and two sensors. The ESP32-S3 carrier is the same as in v4.4, so use `../electronics_v4.4/GuardianBot_v4.4_S3_carrier.pdf`, `s3_carrier_*.png` and `s3_carrier_wires.md`.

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
| `make_schematics.py`, `perf_deck_v45.py`, `perfroute.py` | the generators (`pip install matplotlib shapely`). `perf_deck_v45.py` takes the v4.2 placement from `../prototype/perf_layout.py` and applies the v4.5 changes and pin cross-check on top |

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

The steps are the same as in v4.4 (`../electronics_v4.4/README.md`), with these differences:

1. Step 1 is power (72 wires + 2 bridges). Then check with the meter that **VBAT, +5V, +5V5 and +3V3** are not joined to GND or to each other. There is no VMOT any more.
2. Step 3 is the two VNH5019s and the encoders (12 wires).
3. **Before plugging in any module:** set the two bucks with the meter: LM2596 = **5.00 V**, HW-319 = **5.50 V**.
4. Plug in the VNH logic leads **before** VIN.

First motor test: firmware/selftest/mega_selftest, test 9, with the **wheels in the air**. It also prints each motor's current from CS.

The deck slot now has only D8–D10. D11 hangs free; cut it short or leave it.

## Firmware (already done)

`pins.h`, `mega_body.ino` (19.6 kHz PWM on Timer3/4, VNH brake, battery low 10.2 V), `mega_selftest` and the brain's `HAVE_FRONT_TCS = false` are all updated. `protocol.h` is unchanged.

**Re-measure** `ENC_CPR`, `KFF` and `PWM_MIN` for the 12 V N20s with the N20 tester before tuning.

## Regenerate

```
cd "Phase 02 - Final Round/hardware/electronics_v4.5"
python make_schematics.py    # 5 sheets + PDF
python perf_deck_v45.py      # deck pictures, PDF, deck_v45_wires.md
```
