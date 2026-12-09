# Chassis as cut vs firmware geometry (9 Dec 2026)

> **Superseded (9 Dec 2026, night):** the user measured the robot. The real dimensions and the firmware values now in use are in `../as_built/README.md`. This page stays as the record of the comparison with the cut.

The robot is built from the team's hand drawing **`../hand drawn acrylic/Latest Cut 2 (as cut).dxf`** (team, 9 Dec 2026: "this is the correct one").

It is `Latest Cut final.dxf` with one deck changed: the **mid deck (H1)**.
- It has a **back ToF stand** (2 slots at x −70).
- Its **front is cut flat** at x 70.7, between y ±25.
- The 43.5 × 8.5 slot has moved to the centre line at x 56.1.

The base, top deck and all other parts are the same. **The sheet in this folder (`GuardianBot_final_cut_610x457.dxf`) was not cut**, so its top-deck sonar hanger slots are not on the robot.

The firmware geometry in `firmware/esp32s3_brain/config.h` came from the generated v4.6 design (`../acrylic_v4.6`), which was never cut either.

`compare_firmware.py` measures the cut file and draws **`chassis_vs_firmware.png`**:
- red = firmware;
- blue = the decks as cut.

**Robot frame:** mm, with the origin at the axle centre, which is the base circle centre: the N20 bracket screw holes sit at x ±9, y ±41.7 around it. +x is forward (front ToF stand), +y is left. The mid deck lines up with the base through the 4 rod holes (±27, ±49), and the top deck with the mid deck through the 4 standoff holes.

![chassis vs firmware](chassis_vs_firmware.png)

## Decks

| | Cut (`Latest Cut 2 (as cut).dxf`) | Firmware / v4.6 design | Matters? |
|---|---|---|---|
| Deck size | 3 decks Ø 150 mm (r 75). Base cut back at the rear pocket: x −63 … +75, y ±71. Mid deck flat front at x 70.7 | r 75 | no |
| Body radius for planning | — | `R_BODY` 85 mm (team measured 9 Dec, v4.6h) | no (already measured) |
| Wheel notches | x ±23.5, open from \|y\| 54.7 outwards | v4.6 notch from \|y\| 51 | see wheels |
| Motor bracket screws | (±9, ±41.7), 18 mm pitch | 18 mm pitch | no |
| Rear pocket | front face of the pocket at x −21.2, open to the back between y ±31 | `POCKET_OFF` 47.5 (5 cm piece centre at x −47.5) | no: a 5 cm piece touching the face is centred at −46.2 |
| Back ToF | **stand on the mid deck**, slots at x −70, y ±4 | (−66, 0) through a mid-deck notch | **yes**, see the ToF table |
| Sonar mounts | **no hanger slots** on the top deck | `us_front` (75, 0), `us_back` (−75, 0) | **?** see the questions |
| Camera mast foot (2 × M3) and tilt-servo slot | **not cut**: the team's camera plate and servo holder are used | `CAM_X` 62, `TILT_PX` 36, on the centre line | **yes**, see the questions |

## ToF sensors

The cut has **10** hand stands (part H23):
- on the base: front, 4 diagonals and 4 sides;
- on the mid deck: 1 back.

Each is a pair of 4 × 3 mm slots, 8.1 mm apart.
- **Face position:** the stand is 3 mm acrylic with the board on its outer face, so the sensor face is 4 mm out from the slot centre.
- **Board centre:** sits over one of the two slots, depending on which way the pins point. That's why each sensor has two possible points below.

| Sensor | Firmware `SENS[]` (x, y) | Cut: face (board on one of the two slots) | Difference |
|---|---|---|---|
| `tof_front` | (68, 0) | (74, −4) or (74, +4) | **6 mm further forward**, 4 mm to one side |
| `tof_fl` 45° | (50, 46), r 68 | (49.0, 54.4) or (54.7, 48.7), r 73 | **5 mm further out** |
| `tof_fr` −45° | (50, −46) | (48.8, −54.8) or (54.5, −49.1) | same |
| `tof_lf` | (30, 62) | (28.7, 62.5) or (36.8, 62.5) | 1.3 mm or 6.8 mm |
| `tof_lr` | (−38, 62) | (−36.8, 62.5) or (−28.7, 62.5) | 1.2 mm or 9.3 mm |
| `tof_rf` / `tof_rr` | (30, −62) / (−38, −62) | mirror of the left side | as left |
| `tof_back` 180° | (−66, 0) | **(−74, −4) or (−74, +4)**, on the mid deck | **8 mm further back**, 4 mm to one side |
| — | — | rear diagonals on the base at 135° and −135°: (−49.4, ±54.8) or (−55.1, ±49.1) | firmware has none (8 ToF, 8 XSHUT): probably empty |

**`SIDE_PAIR_DX`** (front-to-rear spacing of each side pair, used for the wall angle at the start and in the maze):
- firmware: 68 mm;
- cut: **65.5 mm**, if both boards of a pair are mounted the same way round (same pin side).

## Wheels

- **`HALF_TRACK`:** the firmware uses 62 mm (124 mm track). The cut's wheel notches start at |y| 54.7, so an 18 mm wheel 1 mm inside the notch has its centre at about **64.7 mm**.
- **Test bench evidence:** the spin-360 measured an effective half-track of **65 mm** on 8 Dec.
- **Where it's used:**
  - in the brain: v/w → wheel speeds;
  - in the test bench: the encoder-yaw ratio, the KFF / spin tests, `HALF_TRACK_MM` on its page.

  Turns are closed-loop on the gyro, so 62 vs 65 only changes how fast a commanded turn rate really is (about 5 %).

## Things the 2-D cut can't tell (please measure)

1. **Sonars:** the cut has no hanger slots. Where are the two HC-SR04s?
   - Give the x of each transducer face and the height.
   - Is the front one standing in the mid deck's centred 43.5 × 8.5 slot, behind the flat front?
   - Is there a back sonar at all?
2. **Pin side:** for each ToF board, which of the two slots is the board centre over? Easiest: measure each sensor chip's x and y from the axle centre with a ruler. The back ToF too.
3. **Camera:**
   - the lens centre x, y (is it on the centre line?) and its height z above the floor;
   - the tilt-servo shaft x and z.

   The top deck has the hand 12.1 × 24.4 servo cut-out at (38, 11): is the tilt servo there?
4. **Deck heights** (floor to the top of each deck): the firmware assumes the v4.6 heights (top deck underside 118.5 mm, camera 152.5 mm, tilt axis 163.5 mm, sonar 93 mm).
5. **Floor sensors:** the TCS3200 lens centre (x, y) and the QTR-8RC sensor line x. The firmware has TCS (21, −1) and QTR x 45; the hand base has other cut-outs there.
6. **Wheels:** the wheel centre-to-centre distance (calipers across the tyre middles) to set `HALF_TRACK`.

## What will change in the firmware (after the answers)

- **`config.h` `SENS[]`:**
  - `tof_front` (0.074, ±0.004);
  - `tof_back` (−0.074, ±0.004);
  - `tof_fl` / `tof_fr` at the measured slot;
  - side faces at y ±0.0625, and x at the measured slot;
  - the two sonars where they really are.
- **`SIDE_PAIR_DX`:** 0.0655.
- **`HALF_TRACK`:** the measured value, in `config.h`, `esp32s3_testbench.ino` and the test bench page `HALF_TRACK_MM`.
- **Camera:** `CAM_X`, `CAM_Z`, `TILT_PX`, `TILT_PZ`; plus a new `CAM_Y` if the camera is off the centre line.
- **Floor sensors:** `TCS_FLOOR_X/Y`, `LINE_X`.
