# Hand-drawn acrylic

These are the team's own hand-drawn cut files, made in CorelDRAW. They are **not** the generated v4.5 design in
`hardware/acrylic_v4.5`, so the v4.5 brackets, claw, wiring routes, 3-D check and simulation do not apply to them.

## Files

| File | What it is |
|---|---|
| `Latest Cut 2 (as cut).dxf` | **What the robot is built from (team, 9 Dec 2026).** `Latest Cut final.dxf` with a new mid deck: back ToF stand at x -70, front cut flat at x 70.7, the 43.5 x 8.5 slot centred at x 56.1. Compared with the firmware in `../final_cut/chassis_vs_firmware.md`. |
| `Latest Cut.dxf` / `.cdr` | **Current drawing.** In **mm**, 453 × 368 mm, 33 parts. |
| `cutt.dxf` / `.cdr` | The same drawing as `Latest Cut.dxf` (same geometry), also in mm now. `Backup_of_cutt.cdr` is CorelDRAW's backup. |
| `hand_drawn_acrylic_1to1_A3.pdf` | 1:1 print of `Latest Cut.dxf` on 2 A3 pages. Print at **100 % / Actual size** and check the 100 mm ruler. |
| `Latest_Cut_thin_webs.png` | Map of every acrylic strip under 3 mm in `Latest Cut.dxf`. |
| `test cut.dxf` / `.cdr` / `.dwg` | A single bracket for a test cut. Drawn in **inches**. |
| `test cut_mm.dxf` | `test cut.dxf` scaled to mm (27.6 × 37.3 mm). |

`cutt_mm.dxf` (the mm copy of the first, inch version of `cutt.dxf`) was removed: `cutt.dxf` is now drawn in mm.

## Check of `Latest Cut.dxf` (2 Dec 2026)

Fixed since the first version: the file is in mm, every outline is closed, and no parts overlap.

Still to fix before cutting:

- **Thin strips:** 93 places have less than 3 mm of acrylic (see `Latest_Cut_thin_webs.png`). The worst ones are:
  - the **10 small two-hole brackets**: 1.5 mm between each hole and the edge, so they may crack when the screws are tightened;
  - the **square camera plate**: 1.0 mm round its top holes;
  - the **two curved arms**: 2.1 mm;
  - the **left deck**: 2.3 mm.
- **M3 holes are 3.0 mm** almost everywhere, which is too tight for M3. Use 3.3 mm, or drill them out after cutting.
- **Splines:** the curves are splines. If the laser software draws them badly, export them as polylines.
