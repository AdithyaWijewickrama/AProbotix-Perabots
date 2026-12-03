# Hand-drawn decks with the sensors where the firmware expects them

The team's three hand-drawn decks from `hardware/hand drawn acrylic/Latest Cut.dxf`, unchanged except for the sensor
mounts. Every sensor mount is moved to the position in `firmware/esp32s3_brain/config.h`.

**Not tested**, as asked: no 3-D clash check and no simulation. The heights are the v4.6 standard ones.

## Files

| File | What it is |
|---|---|
| `hand_decks_firmware_positions.dxf` | The 3 decks side by side (CUT layer, labels on NOTES). |
| `H3_BASE.dxf`, `H1_MID.dxf`, `H2_TOP.dxf` | Each deck on its own, centred on the robot centre, front = +x. |
| `hand_decks_firmware_positions.png` | Preview: green = new cut, dashed grey = hand-drawn cut that was removed. |
| `report.txt` | Every cut that was removed. |
| `make_hand_decks.py` | The generator; it uses `../acrylic_v4.6/make_full_acrylic.py` for the sensor cuts. |

## What changed

**Base (H3)**
- All 18 hand-drawn ToF tab slots are removed: front, 4 diagonals and 4 sides.
- In their place are 2 tab slots (4.0 × 3.0, exactly the stand's tabs) for each of the firmware's 7 base ToF sensors. Each one puts the board face at its firmware point:

  | ToF | Position (x, y) | Facing |
  |---|---|---|
  | front | (68, 0) | forward |
  | front-left / front-right | (50, ±46) | ±45° |
  | left-front / right-front | (30, ±62) | sideways |
  | left-rear / right-rear | (−38, ±62) | sideways |

- The hand drawing's two **rear diagonal** ToF sensors are gone; the firmware has none.
- Added the floor TCS3200 at (21, −1), turned 90°: 2 × M3, the lens window and 2 plug slots.
- Added the QTR-8RC line array at x 45: 2 end holes and the 11-pin plug slot.
- Removed because the TCS3200 and QTR cuts overlap them. **Tell me what these were for:**
  - the 5.3 × 37 slot at (63, −5);
  - the two 5 × 15 slots at (14, −22) and (43, −22);
  - two 2.2 mm holes at (25, 5) and (26, −3).

**Mid (H1)**
- Added the back-ToF notch, x −80..−45, y −14..6, so the back sensor (−66, 0) can hang through it.
- The hand 8.5 × 17.6 slot at (−46, 0) falls inside the notch, so it's gone.

**Top (H2)**
- Added the front sonar hanger slots (sonar at 75, 0).
- Added the camera mast foot's 2 × M3 and the tilt-servo wire slot (camera x 62, tilt pivot x 36).
- Added the 2 back-ToF hanger tab slots, as in v4.6.
- The hand 12.1 × 24.4 cut-out at (38, 11) is removed; the mast foot stands there.

## Parts to cut with these decks

- **Stands:** 7 side/front stands plus 1 spare = **8 × S40** (`../acrylic_v4.6/parts/S40_x5.dxf`; that file holds 5, so cut 3 more), and **SBK × 2** for the back ToF.
- **Sonar, mast and camera:** USH, MAST, RIB, FOOT, ARM and CAM are in the v4.6 cut file.
- All base ToF sensors sit 40 mm up on the hand stands. The front three were 58 mm in v4.6; the firmware doesn't use the height.
- **The claw's rod holes and lift-holder slot are not on this base.** Only the sensors were moved.
