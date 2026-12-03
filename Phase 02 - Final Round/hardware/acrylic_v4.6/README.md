# GuardianBot v4.6 (merged) – acrylic body

v4.6 merges the team's hand-drawn design (`hardware/hand drawn acrylic/Latest Cut.dxf`) into v4.5. Everything not
listed below is the same as v4.5, so the build steps in `hardware/acrylic_v4.5/README.md` still apply.

## Files

| File | What it is |
|---|---|
| `GuardianBot_v4.6_acrylic_610x457.dxf` | **The cut file.** Every part, the claw included, nested on the 2 × 1.5 ft (610 × 457 mm) 3 mm sheet, 2 mm apart. The parts use only the left 239 mm, so a **369 × 457 mm strip** stays free on the right. Layers: CUT (red), ENGRAVE (blue), NOTES (labels; do not cut). |
| `parts/*.dxf` | Each part on its own, at its own origin. |
| `GuardianBot_v4.6_acrylic_DIMENSIONS.pdf` | Dimensioned drawing of every part. |
| `check_prints_1to1_A4.pdf`, `GuardianBot_v4.6_acrylic_1to1_A3.pdf` | 1:1 prints to check parts against the real boards. Print at 100 % / Actual size. |
| `3d/` | The full assembly (GLB, STEP zip, renders) and `interference.txt` (0 clashes). |
| `sheet_preview.png`, `wiring_routes.png`, `tof_mounting.png` | Pictures of the sheet, the wire routes and the ToF mounting. |
| `checks.txt` | Every design check (all OK; 3 NOTES for the hand-drawn parts kept as drawn). |
| `make_*.py`, `nest.py`, `web_check.py` | The generators. Run them from this folder. |

## What changed from v4.5

1. **Battery between the mid and top decks.**
   - The 3S pack (110 × 35 × 25) sits above the upside-down Mega, centred at x −55..55, y 7.5..42.5, z 91..116. It's clamped between a velcro pad on the top deck's underside and a 3 mm foam pad on the Mega.
   - A strap would have crossed the mast foot or the S3 standoffs, so there is none.
   - The top deck is **12.5 mm higher** (underside 118.5 mm) to make room. The robot is about 185 mm tall (limit 200).
   - The battery tray, its 3 fences and its 4 columns are gone. The pack's outline is engraved on the top deck.
   - To take the pack out, remove the top deck (4 nuts). You can charge it in place with the balance lead.
   - The S3 wire slot now runs along x at (−14, −1), and the tilt-servo slot moved to (27.6, −9.5), so neither drops wires onto the pack.
2. **Side ToF sensors on the hand-drawn stands (S40 × 5, one spare).**
   - The stand is the team's drawing, kept exactly as drawn: 2 tabs of 4 × 4, 2 holes of 3.0 mm, 20 mm apart, and the open notch for the header pins.
   - Its foot is stretched so the sensor sits at the v4.5 height, 40 mm.
   - The board is screwed on with 2 × M3 and its pins go through the notch.
   - The base slots are exactly the tab size, 4.0 × 3.0, as asked.
   - To fit the stands, the 4 side sensors moved **2 mm in** (faces at |y| 62). The rear pair moved **2 mm back** (x −38), so each pair is now **68 mm apart** (firmware `SIDE_PAIR_DX` updated).
   - The rear base-to-mid rods moved from (−30, ±55) to **(−30, ±50)**.
   - P40 and G40 are gone.
3. **Front three ToF:** unchanged. They keep the v4.5 sideways boards on P58 + G58 at 58 mm.
4. **Back ToF on a hand-style hanger (SBK × 2, one spare).**
   - The same stand shape hangs from the top deck, with 2 tab slots of 4.0 × 3.0 in the top deck.
   - The board is upright on the rear face at 81 mm, pins on the −y side.
   - It passes down through the mid-deck notch, now x −80..−45, y −14..+6.
5. **Camera plate: the hand-drawn H4.**
   - Its 4 holes (30 × 28.5) and the header window are kept as drawn. The plate is 1 mm wider at each side (42 mm) for the tilt arm's tab slot.
   - The OV7670 now sits **upright**, so the firmware's picture flip is off (`CAM_VFLIP 0`, `CAM_HMIRROR 0`).
   - **Use a right-angle 2 × 9 header, or bend the pins up,** so the Dupont plugs stand UP behind the plate. Plugs pointing straight back hit the mast plate and the tilt SG90 at every tilt angle; standing up they are clear over the whole range (−29 … +2°).
   - The camera lens is 12.5 mm higher (153.5 mm); the firmware's `CAM_Z` and `TILT_PZ` are updated.
6. **Rear pocket exactly as hand-drawn, with the claw's jaws 9 mm further back.**
   - The base's rear pocket is the hand-drawn one, unchanged:
     - front edge at x −21.2 (was −8);
     - flared mouth to y ±37 at the rim;
     - side slot x −21.2..3.8, y 4.9..20.8 for the team's swinging gripper.
   - To fit it, the claw's piece-holding half moved 9 mm back: the piece stop, gears, jaws, fins and grip SG90. The piece now sits at x −72.5..−22.5, 1.3 mm behind the pocket edge.
   - The guide rods, lift SG90, holder, bridge and ledge did **not** move. The two carrier plates are 9 mm longer to reach back to the new stop. Re-cut every claw part from this file; the old claw plates and arms won't fit.
   - Open the jaws only with the lift fully down (the firmware already does). Lifted, the right jaw opened the full 15° would touch the lift horn.
   - Firmware, simulation and hardware test: `POCKET_OFF` 0.0385 → **0.0475**.
   - The motor-bundle tie point moved from (−46, ±34) to (−36, ±37), because the flare took the old one.
7. **Cut file:** all 53 pieces are nested tightly on the 610 × 457 sheet, smallest gaps filled, 2 mm between cut lines.

## Kept as drawn (the 3 mm rule is reported, not enforced)

| Part | Thinnest strip | Note |
|---|---|---|
| S40, SBK (stands) | 1.45 mm beside the screw holes | holes 3.0 mm: tight for M3, drill to 3.3 if the screws won't go in |
| CAM (camera plate) | 1.0 mm between the window and the top 2 holes | tighten those 2 screws gently |

## Not in v4.6 yet

- **The team's swinging gripper** (gearbox + SG90, 2 curved arms, axis rail), the second gripper you swap with the claw. It's waiting for its measurements. The claw (v4.3 geared) has its jaws 9 mm further back for the hand-drawn pocket (item 6).

## Checked

- **Generator:** `checks.txt` has 0 FAIL. Every hole and cut-out is separate, and every web is ≥ 3 mm except the parts kept as drawn.
- **3-D model:** 0 clashes, including:
  - plugs, nuts, screws and spacers;
  - the claw at every lift height;
  - the camera over the full tilt range, checked separately.
- **Webots:**
  - the simulation controller and the real brain firmware both complete the full mission (about 100 s and 114 s);
  - the claw self-test passes 10/10.
