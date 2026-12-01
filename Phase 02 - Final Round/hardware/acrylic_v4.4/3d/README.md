# GuardianBot v4.4 – 3-D model

Made by `../make_robot_3d.py` (CadQuery). Every acrylic part comes from the same outlines as the cut file. The claw is the repo's v4.3 claw model, lifted and closed on a 50 mm piece. Bought parts are simple bodies at their real outside sizes.

| File | Open with |
|---|---|
| `GuardianBot_v4.4.glb` | Windows **3D Viewer** (double-click), Blender, any glTF viewer, and the versions website viewer. Size is real (metres), Y up |
| `GuardianBot_v4.4_assembly_STEP.zip` → `GuardianBot_v4.4_assembly.step` | FreeCAD, Fusion 360, Onshape, SolidWorks. A colour assembly with 196 named parts, in mm, robot frame: +X forward, +Y left, +Z up, origin on the floor under the axle |
| `render_iso.png`, `render_iso_rear.png`, `render_front.png`, `render_side_left.png`, `render_top.png` | quick look |
| `interference.txt` | every pair of solids that overlaps by more than 1 mm³. Real contacts are excluded, such as a fastener in its hole or a tab in its slot |

Overall: 160 × 150 × 165 mm (the sonar cans stick out at the front and back), under the 200 mm cube.

## What the model found (1 Dec 2026)

| Clash | Status |
|---|---|
| **ESP32-S3 5 × 7 cm carrier ↔ camera mast plate and rib** (about 10 mm) | **Open, team decision.** The carrier runs from x −19.5 to +30.5; the mast starts at x 21.2. The camera header is on the carrier's front row, so it can't be notched. Options: (a) mount the carrier 11 mm further back on 2 new top-deck holes at (−5.5, ±32.5). Its rear edge then covers half the OLED, so move the OLED too. (b) Cut the carrier to 4 rows less at the front and move the CAM header to the rear row |
| Front TCS3200 board reached 5 mm below the base top (33.5 mm board, lens at 28 mm) | **Fixed in the cut file (v4.4b):** lens window now 34 mm above the floor (17.5 above the base). Already cut the old TCSW? Open the 12 mm window into a 12 × 18 mm slot upwards and drill 2 × M3 6 mm above the old ones |
| Mast rib ↔ lower stop-pin screw (the screw would pass through the rib) | **Fixed (v4.4b):** rib 36 mm tall instead of 51.8. Already cut? Saw the old rib down to 36 mm |
| Battery tray columns and nuts under the pack | **Fixed (v4.4b), no recut:** 4 × M3 × 24 F-F hex standoffs on the top deck, M3 countersunk screws from the tray top. Countersink the 4 tray holes so the heads sit flush. The two deck rods at (±40, 50) end inside their standoffs |
| 5 V LM2596 at its v4.1 spot under the mid deck ↔ claw lift bridge and rod | **Moved in the model:** long side along y, x 26–47, y −4–39, under the mid deck |
| 7.4 V motor buck: no flat spot left on the base | **Placed in the model:** long side along y, centred (38, 0) on the base, on 2 × M3 × 10 mm standoffs (drill 2 × 3.2 mm) so it clears the screws, nuts and the QTR cable slot |
