# GuardianBot as built (9 Dec 2026) – check this before the firmware is changed

The robot as the team built it:
- **decks:** from the cut file `../hand drawn acrylic/Latest Cut 2 (as cut).dxf`;
- **sizes:** measured by the team on 9 Dec 2026.

**Please check the pictures and the numbers.** Once they are right, `config.h`, the test bench and the docs get these values (list at the end).

| File | What |
|---|---|
| `as_built_3d.png`, `as_built_3d_rear.png` | 3-D views with the main dimensions (`render3d.py`, pyvista) |
| `as_built_views.png` | top view (every sensor with its x, y) and side view (every height) |
| `as_built_dimensions.pdf` | the 4 pictures + the calculation page |
| `make_as_built.py` | every number: MEASURED, ASSUMED or DERIVED, with the sums |

**Frame:**
- mm;
- origin on the floor under the axle centre (the base circle centre);
- x forward, y left, z up.

![3-D](as_built_3d.png)
![views](as_built_views.png)

## Measured by the team

| What | Value |
|---|---|
| Wheel diameter | 44.1 |
| Wheel outer edge to outer edge | 147 |
| Left front ToF, left back ToF | 40 from the wheel centre (axle line) |
| Left front ToF to left back ToF | 78 |
| Left ToF to right ToF (front pair and back pair) | 123.15 |
| Front-left 45° ToF to front-right 45° ToF | 98 |
| Mid deck top, top deck top (from the floor) | 77.5, 128.7 |
| HC-SR04 | one, front only, hanging in the centre of the mid deck's open slot; board bottom 57 from the floor |
| Tilt-servo axis | 43.4 above the top deck's top surface |
| Tilt axis to the camera surface | 31.9 |
| Camera chip to the left-most tangent | 83 |

## Worked out (calculations)

| Value | Calculation | Firmware now | Effect |
|---|---|---|---|
| Wheel radius | 44.1 / 2 = **22.05** nominal | `R_WHEEL` 21.5 | **Keep 21.5.** `ENC_CPR` 613 was counted by hand (one wheel turn = 619 / 607), and the 1 m drive reads about 1000 mm with 21.5. So the tyre rolls at 21.5: squashed 0.55 mm, −2.5 %. Changing it would make every distance 2.6 % long. |
| Wheel centres | 147 / 2 − 18 / 2 = **64.5** (wheel 18 wide, assumed) | `HALF_TRACK` 62 | A turn asked at rate w really spins at 62 / 64.5 = 0.96 w. The test bench spin measured 65. → **0.0645** |
| Side ToF y | 123.15 / 2 = **±61.6** | ±62 | 0.4 mm |
| Side ToF x | front **+40** (measured); back = 40 − 78 = **−38** | +30, −38 | The front pair was 10 mm too far back. |
| `SIDE_PAIR_DX` | **78** (measured) | 68 | The wall angle atan((d_back − d_front) / DX) came out 78 / 68 = **1.15 × too big**: a 5.0° tilt read as 5.7°. → **0.078** |
| Front diagonals | 98 / 2 = **±49**. The cut's 45° stand face with y 48.7 has x 54.7 → **(54.7, ±49)**, r 73.4 | (50, ±46), r 67.9 | 5.5 mm further out |
| Front ToF | not measured. The cut's stand slots at x 70 → face **(74, 0)** | (68, 0) | 6 mm further forward: front stop distance and start pose |
| Back ToF | not measured. The mid-deck stand slots at x −70 → face **(−74, 0)**. Height **~101** (assumed: the stand on top of the mid deck) | (−66, 0) | 8 mm further back. **At about 101 mm it may look over a 100 mm box.** |
| Sonar | board centred in the mid-deck slot (x 56.1), cans 12 mm in front: face x = 56.1 + 0.8 + 12 = **68.9**; centre z = 57 + 20 / 2 = **67** | `us_front` (75, 0); `us_back` (−75, 0) | **There is no back sonar**: `us_back` must be ignored (the Mega already sends 2500 for it). |
| Tilt axis | z = 128.7 + 43.4 = **172.1**; x = **38** (assumed: the centre of the top deck's SG90 cut-out) | `TILT_PX` 36, `TILT_PZ` 163.5 | 8.6 mm higher |
| Camera (maze view, servo 108, level 79 → 29° down) | x = 38 + 31.9 cos 29° = **65.9**; z = 172.1 − 31.9 sin 29° = **156.6**; y = 75 − 83 = **−8** (8 mm right of centre) | `CAM_X` 62, `CAM_Z` 152.5, `CAM_PITCH` 0.50, y 0 | The optical axis meets the floor **348** mm ahead (firmware: 341). A new `CAM_Y` = −0.008 is needed for the camera's floor map. |
| Base top | axle 22.05 − 5 (N20 shaft above the base, v4.6 design) = **~17** (assumed) | — | only for the picture |

## Please check / measure

1. **Front and back ToF:** x and y of the chip, and **the back ToF height**. If it's about 101 mm (above a 100 mm box), it should be lowered.
2. **Side ToF x:** "left back 40" and "78 apart" don't agree (40 + 40 = 80). I used front +40, back −38. Is the back one 38 or 40?
3. **Tilt axis x** (from the axle), and is it on the line y = −8 like the camera?
4. **Camera:** is 31.9 measured along the camera's view direction (axis to the lens front)? At which servo angle? I assumed level = 79 and maze view = 108 (29° down).
5. **Wheel width:** I assumed 18. The cut's notch allows at most 18.8.
6. **Floor sensors:** the TCS3200 lens centre (x, y) and the QTR-8RC sensor line x.

## What changes in the firmware after the check

- **`config.h`:**
  - `SENS[]` (front 0.074; fl / fr (0.0547, ±0.049); lf / rf (0.040, ±0.0616); lr / rr (−0.038, ±0.0616); back −0.074; sonar 0.069);
  - `SIDE_PAIR_DX` 0.078;
  - `HALF_TRACK` 0.0645;
  - `TILT_PX` 0.038, `TILT_PZ` 0.1721;
  - `CAM_X` 0.0659, `CAM_Z` 0.1566, new `CAM_Y` −0.008;
  - the back sonar marked as not fitted.
- **Test bench:** `HALF_TRACK` 0.0645 (`esp32s3_testbench.ino` and `HALF_TRACK_MM` on its page).
- **Docs:** the test log, HANDOFF and CLAUDE.md (robot geometry), and `hardware/final_cut/chassis_vs_firmware.md`.
