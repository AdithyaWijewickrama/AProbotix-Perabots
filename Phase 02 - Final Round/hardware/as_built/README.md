# GuardianBot as built – the robot's dimensions (user-given, 9 Dec 2026)

> **For everyone working on this project (people and Claude sessions):** these are the robot's real dimensions, **given by the user (team) on 9 Dec 2026**. They replace the v4.6 design geometry for the real robot.
> - The firmware uses them: `firmware/esp32s3_brain/config.h` (non-SIL builds) and the test bench (`HALF_TRACK`, radar).
> - Don't change them from the old design drawings. If the robot changes, measure again and update this file, `make_as_built.py` and `config.h` together.
> - The Webots / SIL simulation still uses the v4.6 design robot (`#ifdef SIL` in `config.h`, `hardware/cad/guardianbot_geometry.py`).

**Sources:**
- **decks:** the cut file `../hand drawn acrylic/Latest Cut 2 (as cut).dxf`;
- **everything else:** measured by the user.

**Frame:**
- mm;
- origin on the floor under the axle centre (the base circle centre);
- x forward, y left, z up.

| File | What |
|---|---|
| `as_built_3d.png`, `as_built_3d_rear.png` | 3-D views with the main dimensions (`render3d.py`, pyvista + mapbox_earcut) |
| `as_built_views.png` | top view (every sensor with its x, y) and side view (every height) |
| `as_built_dimensions.pdf` | the 4 pictures + the calculation page |
| `make_as_built.py` | every number: MEASURED, ASSUMED or DERIVED, with the sums. Run `render3d.py`, then `make_as_built.py` |

![3-D](as_built_3d.png)
![views](as_built_views.png)

## Given by the user

| What | Value |
|---|---|
| Wheel diameter | 44.1 |
| Wheel outer edge to outer edge | 147 |
| Left front ToF, left back ToF | 40 from the wheel centre (axle line) |
| Left front ToF to left back ToF | 78 |
| Left ToF to right ToF (front pair and back pair) | 123.15 |
| Front-left 45° ToF to front-right 45° ToF | 98 |
| ToF heights above the floor | back **88**, front **42.55**, the other six **30.1** |
| Mid deck top, top deck top (from the floor) | 77.5, 128.7 |
| HC-SR04 | **one, front only**, hanging in the centre of the mid deck's open slot; board bottom **62.7** from the floor |
| Tilt-servo axis | 43.4 above the top deck's top surface |
| Tilt axis to the camera surface | 31.9, **the same at every servo angle** |
| Camera chip to the left-most tangent | 83 |
| Front ToF | 72 ahead of the axle, on the centre line |
| Back ToF | 22 behind the rear long edge of the mid deck's rectangular cut-out (that edge is at x −50) → x −72 |
| Colour sensor (TCS3200) | 26 ahead, 19 to the right |
| Line array (QTR-8RC) | 67 ahead, centred |
| Robot weight | 917 g |

The user measured with y forward and x to the right. The tables here convert to the firmware frame (x forward, y left).

## Worked out (now in `config.h`)

| Value | Calculation | Before | In the firmware now |
|---|---|---|---|
| Wheel radius | 44.1 / 2 = 22.05 nominal | `R_WHEEL` 21.8 (10 Dec) | **21.8 since 10 Dec** (ground-truth drives: 21.5 read 0.9–2.2 % short on 5 taped drives, `docs/ground_truth/results.json`). Before: `ENC_CPR` 613 was counted by hand and the 1 m drive reads about 1000 mm with 21.5, so the tyre rolls at 21.5 (squashed 0.55 mm). |
| Wheel centres | 147 / 2 − 18 / 2 (wheel width 18 assumed) = 64.5 | `HALF_TRACK` 0.062 | **0.0645** (the test bench spin measured 65) |
| Side ToFs | y = 123.15 / 2 = 61.6; x front +40, back 40 − 78 = −38 | (0.030 / −0.038, ±0.062) | **(0.040 / −0.038, ±0.0616)** |
| `SIDE_PAIR_DX` | 78 | 0.068 | **0.078**: wall angles were 1.15 × too big |
| Front diagonals | 98 / 2 = 49 on the cut's 45° stands → x 54.7 | (0.050, ±0.046) | **(0.0547, ±0.049)** |
| Front / back ToF | front 72 (measured); back −50 − 22 = −72 | 0.068 / −0.066 | **0.072 / −0.072** |
| Sonar | face x = 56.1 (slot) + 0.8 + 12 (cans) = 68.9; centre z = 62.7 + 10 = 72.7 | `us_front` 0.075 | **0.069**; `us_back` marked **not fitted** (the Mega sends 2500 = no echo) |
| Tilt axis | z = 128.7 + 43.4 = 172.1; x 38 (the top deck's SG90 cut-out, assumed) | 0.036, 0.1635 | **0.038, 0.1721** |
| Camera (maze view, 0.50 rad down) | x = 38 + 31.9 cos 0.5 = 66.0; z = 172.1 − 31.9 sin 0.5 = 156.8; y = 75 − 83 = −8 | (0.062, 0, 0.1525) | **(0.0660, −0.008, 0.1568)**; new `CAM_Y` in the floor map and the board look |
| Colour sensor | 26 ahead, 19 right. Its pin slots in the cut are at y −22, which agrees. | (0.021, −0.001) | **(0.026, −0.019)** |
| Line array | 67 ahead, centred | `LINE_X` 0.045 | **0.067** |

All ToFs and the sonar sit under the 100 mm box and wall tops. The camera's optical axis now meets the floor 353 mm ahead (341 before).

## Assumed (not measured yet)

- Tilt axis x 38.
- Wheel width 18.
- The left back ToF at −38: "40 from the axle" and "78 apart" don't agree.
- Base top about 17 (only used for the picture).
