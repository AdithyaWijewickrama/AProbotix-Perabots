# GuardianBot v4.6 – electronics: schematics and single-dot perfboard layouts

**Build guide: [`docs/GuardianBot_v4.6_electronics_guide.md`](../../docs/GuardianBot_v4.6_electronics_guide.md)**. It covers parts, cutting, soldering order, every lead, first power-up and troubleshooting.

This folder is the v4.5 circuit (two Pololu VNH5019 drivers, 12 V N20 motors, 3S pack, front sonar only, floor TCS3200 only), fitted to the **generated v4.6 mid deck** (`hardware/acrylic_v4.6`). Everything is generated from the firmware pin files: `firmware/mega_body/pins.h`, `firmware/esp32s3_brain/cam_ov7670.h` and `config.h`. The scripts stop with an error if a pin, net, hole or clearance doesn't match.

## What changed from v4.5

| Change | Why |
|---|---|
| The two rear rod holes move from (−30, ±55) to **(−30, ±50)** | The v4.6 mid deck moved its rear rods (`ROD_R` in `acrylic_v4.6/make_full_acrylic.py`) to clear the side ToF stands |
| **ENC_L** moves one hole right: **R29C11–C14** (was C10–C13). It now stands right next to TLF | The new left rear rod was 4.4 mm from ENC_L pin 1; the minimum is 4.8 mm |
| **Transistors: flat side to the BACK edge** (marked with a red bar on `deck_v46_top.png`) | Q1's S is in C29 and Q2's C is in C20. Read with the flat side facing you, a 2N7000 is S G D and a BC547 is C B E, so with the flat side to the front (the old v4.2–v4.5 note) both go in backwards |
| Camera: upright on the hand-drawn plate with a **right-angle 2 × 9 header**; plain 18-wire Dupont ribbon | v4.6 camera plate (`CAM_VFLIP 0`, `CAM_HMIRROR 0` in the firmware) |

The circuit and wire count are the same as v4.5: the deck has 147 wires + 6 bridges, the S3 carrier 30 wires + 3 bridges.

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
| `perf_deck_v46.py`, `s3_carrier.py`, `make_schematics.py`, `perfroute.py` | the generators (`pip install matplotlib shapely`). `perf_deck_v46.py` takes the header placement from `../prototype/perf_layout.py` |

Hole names: **R** = row from the front edge, **C** = column from the left edge, both counted on the **top** (parts side). The step pictures are the solder side (mirrored).

## Regenerate

```
cd "Phase 02 - Final Round/hardware/electronics_v4.6"
python make_schematics.py
python perf_deck_v46.py
python s3_carrier.py
```

If you build on the team's **hand-drawn mid deck** (`hardware/acrylic_v4.6_hand/H1_MID.dxf`), this board does **not** fit as it is. That deck's rod holes are at about (±27, ±49), on the Mega's corners. Its holes would have to move to (40, ±50) / (−30, ±50), or the board needs a new layout.
