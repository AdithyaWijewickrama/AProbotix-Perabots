# GuardianBot final cut

> **Not what the robot is built from (team, 9 Dec 2026).** The team cut `../hand drawn acrylic/Latest Cut 2 (as cut).dxf` (no sonar hanger slots, new mid deck). See `chassis_vs_firmware.md` for that cut against the firmware.

The final cut sheet is the team's final hand-drawn design plus the 2 sonar brackets it doesn't have. Everything is nested on one 610 × 457 × 3 mm sheet (2 × 1.5 ft), the same way as v4.6.

## Files

| File | What it is |
|---|---|
| `GuardianBot_final_cut_610x457.dxf` | **The cut file.** 37 pieces, 2 mm between cut lines. They use the left 217 mm, so a **391 × 457 mm strip** is left over on the right. Layers: CUT (red), NOTES (labels; do not cut). |
| `GuardianBot_final_cut_1to1_A3.pdf` | 1:1 print on A3 to check the parts. Print at 100 % / Actual size. |
| `sheet_preview.png` | Picture of the sheet with the part labels. |
| `parts/*.dxf` | Each part on its own. |
| `chassis_vs_firmware.md` / `.png` | The cut the robot is built from (`Latest Cut 2 (as cut).dxf`) compared with the firmware's `config.h`, and what to measure. `compare_firmware.py` makes it. |
| `checks.txt` | The checks: sonar slots clear of the hand-drawn cuts, and every piece at least 2 mm from every other. |
| `make_final_cut.py` | The generator. It reads `../hand drawn acrylic/Latest Cut final.dxf` and uses `../acrylic_v4.6` for the sonar hanger and the nesting. Set `INCLUDE_CLAW = True` in it to put our claw back on the sheet. |

## What's on the sheet

1. **All 35 parts of the team's final drawing**, `hand drawn acrylic/Latest Cut final.dxf`, exactly as drawn. This includes:
   - the 3 decks;
   - the stands and brackets;
   - the camera plate and servo holder;
   - the gripper parts: the arms with their new tabs and the 2 new jaw pads, labelled **NEW1** and **NEW2**.

   Labels use the H numbers from the first hand drawing (`hand_ids.png`). The curves are written as polylines, not splines.
2. **Top deck (H2) sonar slots.** Two sets of 3 tab slots for the HC-SR04 hangers, one at the front (sonar at x 75) and one at the back (x −75). Those are the two sonar positions in the firmware. Each slot is at least 3.1 mm from the nearest hand-drawn cut and from the rim.
3. **USH × 2:** the v4.6 HC-SR04 hanger, one for the front and one for the back.
   - Its 3 tabs go up into the slots and the transducers go through the 2 big holes.
   - The transducer centres are 25.5 mm below the top deck's underside. That's 93 mm above the floor with the v4.6 deck heights (top deck underside 118.5 mm).
Our claw is **not** on the sheet (removed on request; the team uses its own gripper).

## Not changed

The decks are exactly as drawn except for the sonar slots. The firmware sensor positions from `../acrylic_v4.6_hand` are **not** applied here.
