# GuardianBot v4.5 – 3-D model

`../make_robot_3d.py` (CadQuery) makes this model. The setup is the same as in v4.4:

- every acrylic part comes from the same outlines as the cut file;
- the claw is the repo's v4.3 model, lifted and closed on a 50 mm piece;
- bought parts are simple bodies at their real outside sizes.

| File | Open with |
|---|---|
| `GuardianBot_v4.5.glb` | Windows **3D Viewer** (double-click), Blender, any glTF viewer, and the versions website viewer |
| `GuardianBot_v4.5_assembly_STEP.zip` → `GuardianBot_v4.5_assembly.step` | FreeCAD, Fusion 360, Onshape, SolidWorks. Colour assembly in mm, robot frame: +X forward, +Y left, +Z up, origin on the floor under the axle |
| `render_iso.png`, `render_iso_rear.png`, `render_front.png`, `render_side_left.png`, `render_top.png` | quick look |
| `interference.txt` | every pair of solids that overlaps by more than 1 mm³ |

Overall size is 155 × 150 × 165 mm (only the front sonar cans stick out now), under the 200 mm cube.

## What changed from v4.4

- **Removed:**
  - the front TCS3200, its wall and its gussets;
  - the back HC-SR04 and its hanger;
  - the 7.4 V motor buck and its standoffs;
  - the DRV8833.
- **Moved:** the back ToF is at the back centre now (y 0, was y 30 beside the back sonar).
- **Added:** two **Pololu VNH5019** carriers (38.1 × 27.9 × 7.6 mm), flat on the top deck on foam tape.
  - **Left** (left motor) is under the battery tray at x −12…26.1, y 37.5…65.4. It is 8.6 mm tall with the tape, and the tray is 24 mm up.
  - **Right** is at x −19…19.1, y −65.4…−37.5, behind the ESP32-S3 carrier.

The base was checked first, and neither carrier fits there:

- the front ToF gusset is in the free front area;
- the claw carrier slides down at x < 20;
- the caster screws and the front rods are at x 60.

## Interference (v4.5b, 1 Dec 2026)

**None.** The fixes:

- The ESP32-S3 carrier sits 11 mm further back, so it clears the camera mast.
- The OLED moved to the front right.
- The HW-319 moved 3 mm forward, clear of the claw's wider lift-bridge leg.

The model now also has the main wire bundles as rods (group `wires`). They pass through their slots without touching anything.
