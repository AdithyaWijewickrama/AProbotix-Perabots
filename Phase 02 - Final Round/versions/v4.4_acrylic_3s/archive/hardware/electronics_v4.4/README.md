# GuardianBot v4.4 – electronics: schematics and single-dot perfboard layouts

Everything here is generated from the firmware pin files. The pins are never typed twice:
`firmware/mega_body/pins.h`, `firmware/esp32s3_brain/cam_ov7670.h` and `config.h`. The scripts stop with an error if a pin, net or hole doesn't match.

The team bench-tested every part on 1 Dec 2026 and reports all of it working (sensor test guide, Phases A–S). These drawings are for the final soldered build.

## What changed from the v4.2 perfboard (`hardware/prototype/perf_layout.*`)

| Change | Why |
|---|---|
| **3S pack + a third buck (LM2596 #2, set to 7.4 V)** on new headers **BK7in** (R3C44–45, battery in) and **BK7out** (R5C46–47, 7.4 V out) | A full 3S pack is 12.6 V. The DRV8833's absolute maximum is 10.8 V. |
| **DRV_P** (DRV8833 VIN) is now on the 7.4 V motor rail **VMOT**, not on VBAT | Same reason. The motors see what they saw on 2S, and the firmware is unchanged. |
| Servo headers renamed **GRIP** (Mega D45) and **LIFT** (Mega D46) | v4.3 claw: two SG90s on +5V5 replace the M0170 gripper servos. |
| Every wire is **routed** in the gaps between the pad rows, numbered, and split into **5 soldering steps** | The old bottom view drew straight diagonal lines between pins. |
| New **ESP32-S3 carrier** on a 5 × 7 cm single-dot board | Replaces the 7 × 3 cm vero strip. It has room for the camera header and both pull-ups. |

Everything else is the v4.2 placement, which was checked against the Mega footprint, deck rods, cut-outs and the slot. That covers every header, the link shifter, the buzzer driver, the LEDs and the battery sense.

## Files

| File | What |
|---|---|
| **`GuardianBot_v4.4_schematics.pdf`** (+ `schematic_1…5_*.png`) | 5 A3 sheets: 1 power (3S, fuse, switch, 3 bucks, battery sense), 2 the Mega (every used pin), 3 every module on the Mega, 4 small deck circuits (link level shifting, buzzer, LEDs), 5 ESP32-S3 + OV7670 + tilt servo. A flag with the same name on any sheet is the same wire, and the flag names are the net names on the boards. |
| **`GuardianBot_v4.4_perfboard_deck.pdf`** | the 9 × 15 cm mid deck: top view, bottom view with all wires, the 5 step pages, and 1:1 top and bottom pages to lay the board on |
| `deck_v44_top.png` | parts side: where every header, resistor and transistor goes (red square = pin 1) |
| `deck_v44_step1.png` … `deck_v44_step5.png` | **solder from these**: the solder side, as you see it, with this step's wires bold and numbered and earlier steps in grey |
| `deck_v44_bottom_all.png` | all 154 wires at once (for checking, not for soldering) |
| **`deck_v44_wires.md`** | the tick-list: wire number, net, from and to (part pin and hole), cut length, wire colour |
| **`GuardianBot_v4.4_S3_carrier.pdf`**, `s3_carrier_*.png`, **`s3_carrier_wires.md`** | the same set for the ESP32-S3 carrier (3 steps, 30 wires) |
| `make_schematics.py`, `perf_deck_v44.py`, `s3_carrier_v44.py`, `perfroute.py` | the generators (`pip install matplotlib shapely`). `perf_deck_v44.py` imports the placement from `../prototype/perf_layout.py` |

Hole names: **R** = row from the front edge, **C** = column from the left edge, both counted on the **top** (parts side), as in the v4.2 netlist. The step pictures are mirrored (solder side), so read positions from the picture and use the R/C names to double-check.

## How to build the deck

1. Cut and drill the board as in `hardware/prototype/perf_wiring.md` ("Building the board"): outline, two notches, the D8–D11 slot, and the rod and spacer holes. Then solder the long-pin Mega headers.
2. Solder every header, resistor, capacitor and transistor from `deck_v44_top.png`. Pin 1 (red square) goes where the picture shows it. Both transistors go flat side to the front.
3. Turn the board over. Solder **step 1** (power, 76 wires + 2 bridges) from `deck_v44_step1.png`, ticking each wire off in `deck_v44_wires.md`. Then:
   - beep-test the step;
   - check with the meter that **VBAT, VMOT, +5V, +5V5 and +3V3 are not joined to GND or to each other**.
4. Do steps 2–5 the same way, beep-testing after each step.
5. **Before plugging in any module:** connect only the battery and the three bucks. Set each buck with the meter: LM2596 #1 = **5.00 V**, HW-319 = **5.50 V**, LM2596 #2 = **7.40 V**. Then measure every rail at its headers.
6. Plug the modules in (`hardware/prototype/perf_wiring.md`, "Modules"; GRIP = the old SV_L, LIFT = the old SV_R). Then re-run Phase B of `docs/GuardianBot_v4.2_sensor_test_guide.md`.

Wire: 0.5 mm solid-core insulated wire (24 AWG) for signals, and 22 AWG for VBAT, VMOT, GND, +5V and +5V5. In total about 8.7 m for the deck and 1.4 m for the carrier.

## The S3 carrier (5 × 7 cm, 18 × 24 holes)

- **J1 / J3:** two 1×22 female headers, **10 holes apart** (25.4 mm, Espressif drawing). Lay the S3 on them before soldering so they line up.
  - USB-C end = robot's left, antenna end = robot's right.
  - J1 (front row) carries all the camera pins; J3 carries GPIO41/42 (link) and GPIO21 (tilt).
- **CAM:** 1×18 male header at the front edge, with **R10 / R11 4.7 kΩ** pull-ups (SIOC, SIOD → 3V3). Camera RESET → 3V3 and PWDN → GND are wired on the carrier.
  - Pin order follows the OV7670's 2 × 9 header read pair by pair: 3V3 GND / SIOC SIOD / VSYNC HREF / PCLK XCLK / D7 D6 / D5 D4 / D3 D2 / D1 D0 / RESET PWDN.
- **Rear edge:**
  - **LINK:** straight 5-wire cable to the deck's LINK header. Pin 1 (5 V) stays empty on both ends.
  - **PWR:** 5V / GND from the deck's S3PWR.
  - **T21:** GPIO21 → deck T21 (tilt servo signal).
- **Mounting:** two M3 holes in the end margins on the middle row, 65 mm apart (top-deck holes y = ±32.5 mm), on nylon spacers.

**Unplug the PWR 5 V lead whenever the S3 is on USB.**

## 3S firmware note

`firmware/mega_body/mega_body.ino` has `VBAT_LOW_MV = 6800`, the 2S warning level. With the 3S pack the warning never comes until this is set to `10200` (3.4 V per cell). It is not changed here, because the pack in use on the bench was not recorded.

## Regenerate

```
cd "Phase 02 - Final Round/hardware/electronics_v4.4"
python make_schematics.py    # 5 sheets + PDF
python perf_deck_v44.py      # deck pictures, PDF, deck_v44_wires.md
python s3_carrier_v44.py     # carrier pictures, PDF, s3_carrier_wires.md
```
