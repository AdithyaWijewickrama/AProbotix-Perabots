# GuardianBot v4.3: geared claw + lift, all acrylic (build, set-up and test)

v4.3 = v4.2 with a new gripper. The two M0170 arms and the printed pocket are replaced by a **geared claw** (one SG90)
that grips the 50 mm cube or cylinder from both sides, and a **lift** (one SG90) that raises it **15 mm** off the
floor. The piece is still held in the rear pocket, so the robot stays inside the 20 × 20 × 20 cm limit.

> **v4.5d (2 Dec 2026): the whole claw and lift sit 4 mm further back** (`claw_geometry.DX = -4`), to make room for
> the floor TCS3200's plugs in front of the carrier. Every x position in this guide is 4 mm smaller: rods at
> **(10, ±17.8)**, piece stop at **x −13.5**, `POCKET_OFF` **38.5 mm**. Two parts changed shape, so cut them again:
> the **lower carrier plate** (rounded round each rod, 0.8 mm clear of the N20 encoders) and the **lift holder**
> (its foot is longer, so its base tab stays in the old slot at x 13.4–20). Everything else is the same part, just
> mounted 4 mm further back. The piece sticks out 4 mm more at the back.
>
> **v4.3d (1 Dec 2026), the 3 mm rule.** Every strip of acrylic in the claw is now at least 3 mm wide; the gear teeth
> are the only exception. The changes:
> - **Rods:** 0.7 mm further in, at (14, ±17.8), so 3 mm of plate is left outside the holes. The plates are 45 mm wide.
> - **Upper plate:** its servo opening is open at the rear, and the ear is 3 mm past the tab hole.
> - **Standoffs:** the 4 between the plates are now **M2 × 10** (M3 left too little plate round the holes).
> - **SG90 tab holes:** these are U-slots that open into the servo opening.
> - **Lift holder:** **one** base tab at x 13.4–20; its top tab, now 13–23, covers the upper servo-tab slot.
> - **Bridge:** 9 mm wide.
> - **Stop rings:** OD 9.2 mm.
> - **Left arm:** one 1.2 mm pilot hole for the horn screw.
>
> The base slots are in the v4.5 full sheet (`hardware/acrylic_v4.5`).

**No 3-D printing.** Every made part is **3 mm acrylic**, laser cut with the decks (`hardware/acrylic/claw_parts_3mm.dxf`,
14 small parts on 200 × 105 mm). The rest is bought: standoffs, screws, two 3 mm steel rods and a rubber strip.

![claw views](images/claw_v43_views.png)

| Down, jaws open | Gripped and lifted |
|---|---|
| ![down](images/claw_v43_iso_down_open.png) | ![up](images/claw_v43_iso_up_closed.png) |

![the laser-cut parts](images/claw_parts_sheet.png)

All dimensions are in `hardware/cad/claw_geometry.py`, the part outlines in `hardware/cad/claw_acrylic.py`. After a change:

```
cd hardware/cad
python claw_check.py        # clearance sweep: lift 0-15 mm x jaw angle -2..15 deg, must say "no collisions"
python make_claw_parts.py   # ../acrylic/claw_parts_3mm.dxf + ../acrylic/claw_3d/*.stl/.step  (pip install cadquery ezdxf shapely)
python draw_claw.py         # the pictures above (--show: a 3-D window you can turn; --step: assembly STEP files)
cd ../acrylic_v4.5 && python make_full_acrylic.py   # v4.5 cut file: base rod holes + holder slot come from claw_geometry.py
```

To look at it in 3-D without installing anything: open `hardware/acrylic/claw_3d/claw_v43_assembly_up_closed.step`
(or `_down_open.step`) in 3dviewer.net, FreeCAD or Fusion 360.

## How it works

- **Grip.** Each jaw is three acrylic parts: two identical **arm** plates (a 12-tooth module-1 gear + an arm) glued
  together = 6 mm, and a vertical **fin** glued into a slot at the end of the arm. A 1.5 mm rubber pad on the fin
  presses on the piece. The two gears mesh, so the jaws always move as a mirror pair. The left arm is screwed to the
  horn of the **grip SG90**, which hangs under the carrier with its shaft pointing up (the shaft is the left jaw's
  pivot). The right arm turns on an M3 screw on an M3 × 10 standoff. Each jaw opens 15° (about 75 mm at the tips);
  closed, it squeezes a 50 mm piece about 2° past touching.
- **Carrier.** Two acrylic plates 11 mm apart on four M3 standoffs. Both plates slide on the two rods, so together
  they work like one long bushing (no jamming). Their rear edges are the stop the piece is pushed against. Two small
  L-shaped plates on top are the **ledge**.
- **Lift.** The carrier slides on **two 3 mm steel rods**, glued into the base deck and held at the top by the bridge
  plate. The **lift SG90** sits in the holder plate (slotted into the base). A pin in its horn pushes up under the
  ledge; gravity brings the carrier back down. Down = the lower plate resting on the two stop rings, not the servo.
- **Wiring.** Grip = Mega `SERVO_L` (D45), lift = Mega `SERVO_R` (D46), both on the 5.5 V servo rail (HW-319).
  The camera tilt SG90 stays on the S3 (GPIO21). The link protocol is unchanged.
- **Rule: the jaws only open with the lift fully down** (the firmware always lowers first, and closes before lifting).
  Open jaws with the claw half-lifted would touch the lift horn. Keep to this when moving the sliders on the test page.

Numbers (estimates, not measured yet): grip force about 3 N per jaw at SG90 stall. That holds a wooden piece of up
to about 150 g with rubber pads. The lift needs about 0.2 kg·cm of torque (the SG90 gives 1.8).

## Parts

**Laser cut, 3 mm acrylic** (`hardware/acrylic/claw_parts_3mm.dxf`; ask the shop for kerf compensation so holes and
slots stay to size). Any colour; the same sheet as the decks.

| Part | Qty | What it is |
|---|---|---|
| `claw_arm_left` | 2 | gear + arm, glued as a pair; one 1.2 mm pilot for a horn screw, 5.6 mm hole to reach the horn centre screw |
| `claw_arm_right` | 2 | gear + arm, glued as a pair; 3.3 mm pivot hole |
| `claw_fin_left`, `claw_fin_right` | 1 + 1 | vertical fins (same outline), glued into the arm slots |
| `claw_carrier_upper` | 1 | top carrier plate: servo window, rod holes, standoff holes, 2 ledge slots, servo-tab ear |
| `claw_carrier_lower` | 1 | bottom carrier plate |
| `claw_ledge` | 2 | L-plates, glued into the upper plate's slots |
| `lift_holder` | 1 | holds the lift SG90 by its tabs (U-slots); 1 tab into the base deck, 1 wide tab into the bridge |
| `lift_bridge` | 1 | ties the two rod tops; sits on the holder |
| `lift_stop_ring` | 2 | glued round each rod on the base deck (the down stop) |

**Bought**

| Part | Qty | Note |
|---|---|---|
| SG90 servo | 2 | plus the camera tilt SG90 = **3 in total** |
| 3 mm smooth steel rod, 53.5 mm | 2 | silver steel, or the guide rods from an old CD/DVD drive. M3 threaded rod works but slides roughly |
| M2 × 10 hex standoff (female–female) | 4 | between the carrier plates (+ 1 M2 washer each = 11 mm) (v4.3d: was M3) |
| M3 × 10 hex standoff | 1 | under the right arm |
| M2 screws 5 mm / M3 screws 6 mm / 8 mm | 8 / 1 / 1 | carrier standoffs / right-arm standoff / through the right arm |
| M2 × 10 screws + nuts | 4 | 2 lift-servo tabs, 1 grip-servo front tab, 1 lift pin |
| M2 self-tappers (from the SG90 bag) | 1 | left arm to the horn (pilot hole 1.2 mm; drill more through the horn holes if you want) |
| 3 mm OD tube, 3.5 mm long | 1 | over the M2 screw = the lift pin (brass/aluminium tube, or a ballpoint-pen tube) |
| Rubber strip 1.5 mm, 29 × 30 mm | 2 | pads: bicycle inner tube, craft foam or anti-slip mat |
| Acrylic cement (or thin superglue) | – | arm pairs, fins, ledge, holder tabs, rods, stop rings |
| Servo extension leads 15 cm | 2 | to the SERVO_L / SERVO_R headers on the mid deck |

**No longer used:** both M0170 servos and all v4.2/v4.3 printed gripper parts (`servo_cradle`, `gripper_arm_*`,
`pocket`). The PCB deck is unchanged; the two old M0170 hub holes are simply not used.

## Build

1. **Base deck.** Cut the BASE from `hardware/acrylic_v4.5/GuardianBot_v4.5_acrylic_600x400.dxf`: it has two 3 mm rod
   holes at (14, ±17.8) (**v4.5d: (10, ±17.8)**) and **one** 3.4 mm slot for the holder tab at x 13.3–20.1, y −35.4…−32.2 (v4.3d) (mm from the axle centre, +x forward,
   +y left). On an already-cut base, drill/file them; first check nothing is under those points (the floor colour
   sensor sits under the +y side: the rod must not stick out underneath).
2. **Jaws.** Glue each pair of arm plates (gears lined up exactly, use an M3 screw through the hole as a guide). Glue
   each fin into its arm slot, square to the arm (the fin's top edge level with the arm's top). Glue the rubber pads
   on the inner faces, on the rear part only (x −50…−21).
3. **Grip SG90.** Cut off its **rear** mounting tab (the one on the end next to the shaft) flush with the case. Push the
   servo up through the lower plate opening and the upper plate window, shaft up, and bolt the front tab to the upper
   plate's ear (M2 + nut).
4. **Carrier.** Screw the 4 standoffs (+ a washer each) between the two plates. Glue the 2 ledge plates into the upper
   plate's slots. Screw the 10 mm standoff for the right arm on the upper plate.
5. **Centre the grip servo.** Power it at **90°** (test page or `mega_selftest` test 10). Fit the single-arm horn
   pointing along the left arm (backwards and to the left) and screw its centre screw.
6. **Fit the jaws.** With both jaws closed and parallel (fins 50 mm apart), put the right arm on its standoff (M3 × 8).
   Lay the left arm on the horn so the gears mesh, and screw it to the horn with 2 M2 self-tappers through the holes
   that line up with horn holes. The arm has one 1.2 mm pilot hole, 8 mm from the centre. If your horn has a hole
   elsewhere along the arm, drill 1.2 mm through it.
7. **Rods.** Glue the rods into the base holes (flush underneath), glue a stop ring round each on the base, slide the
   carrier on (both plates), then put the bridge on the rod tops.
8. **Lift SG90.** Bolt its tabs to the holder (shaft pointing **in**, to the middle; cable down). Push the holder tabs
   into the base slots and its top tab into the bridge, then glue.
9. **Lift pin.** M2 screw through the horn hole 10 mm from the centre, tube over it, nut. With the servo at its DOWN
   angle, fit the horn pointing backwards and a little down, so the pin sits just under the ledge.
10. **Check by hand.** The carrier must slide the full 15 mm freely: no binding, no rubbing on the LiPo, the motors
    or the cables. If it binds, open the rod holes in the plates with a 3.2 mm drill.

Tightest spots in the design (`claw_check.py`, v4.3d): the upper plate 0.5 mm from the lift-horn plane; the lift
horn 0.5 mm from the ledge; the ledge 0.3 mm under the bridge; open jaws 0.18 mm from the lift horn (lift down). Check
them after assembly, and route the servo cables away from the rods.

## Set the angles (test page, Calibrate tab, "3. Claw angles")

The four values are saved in flash ("grip" = grip open, grip closed, lift down, lift up), and the brain loads them.
**Lower the lift fully before opening the jaws** (see the rule above).

| Value | How to set it | Default |
|---|---|---|
| Grip CLOSED | a 50 mm cube held firmly; ~2° past the angle where the pads touch | 90 |
| Grip OPEN | about 15–18° from closed, jaws clear of a 50 mm piece by 3 mm each side at the front | 72 |
| Lift DOWN | carrier resting on the stop rings, pin a little below the ledge (servo not pushing) | 38 |
| Lift UP | piece 15 mm off the floor; **never past it** (the horn reaches the bridge a few degrees later) | 139 |

If a servo moves the wrong way, swap the OPEN/CLOSED (or DOWN/UP) values.

## Firmware (v4.3)

- `esp32s3_brain/config.h`: `GRIP_OPEN`, `GRIP_CLOSED`, `LIFT_DOWN`, `LIFT_UP` replace the four `SERVO_*` angles.
  `POCKET_OFF` = 38.5 mm (piece centre behind the axle; 34.5 before v4.5d).
- Pick up: lift down → open → reverse onto the piece → close → **lift up** → drive.
- Place: drive in → **lift down** → open → drive away → close (the robot always starts closed and down).
- The test page's servo sliders are now "Grip" and "Lift".
- Spins while carrying are gentler (`CARRY_W` 2 rad/s, `CARRY_WACC` 10 rad/s² in `config.h`): the piece is held by pad
  friction only. In Webots, an instant 6 rad/s spin threw it out.

## Simulation (Webots R2025a)

The robot model (`simulation/make_guardianbot.py` → `protos/GuardianBot.proto`) has the acrylic claw: a `claw_lift`
slider (0–15 mm) carrying the two plates, standoffs, ledge and grip SG90, with the two jaws on `grip_left` /
`grip_right` hinges (jaw rad: 0 = touching a 50 mm piece; left −0.262 = open, +0.035 = squeeze; the right jaw gets the
negative). Each jaw motor has the SG90's share of torque (0.09 N·m), and a light centring spring stands in for the
gear mesh. The pads use the `pad` contact material (friction 1.0).

- **Claw self-test:** open `simulation/worlds/guardian_hw_test.wbt` and press run. For the blue cylinder and the green
  cube, the robot reverses onto the piece, grips, lifts 15 mm, drives 20 cm, turns 180°, sets the piece down and drives
  away. The console prints PASS/FAIL from the pieces' real positions. Video: `docs/images/claw_v43_selftest.mp4`.
- **Results (30 Nov 2026, acrylic version, run headless):** self-test 10/10 PASS. Full mission with `main_controller`:
  the cylinder really ends in position 7 (checked by a supervisor), END at 99.3 s. Full mission with the **real brain
  firmware** (`mega_sil`): cylinder lifted and placed in position 7, END at 136.5 s.
- The simulation does not model the gear backlash, servo deadband, glue joints, pad wear or cables. Run the bench test
  on the real robot.

## Bench test (add to the results sheet)

| Test | Pass |
|---|---|
| Lift 0 → 15 mm, 10 times, no load | smooth, no buzzing at either end, carrier back on the stop rings each time |
| Grip a 50 mm cube and a 50 mm cylinder, lift, shake the robot gently | piece stays, no slipping |
| Hold lifted for 60 s | servos not hot, no drift, no glue joint creaking |
| Drive 1 m and over a 2 mm edge with the piece lifted | piece stays, nothing touches the floor |
| Spin 360° with the piece lifted (K1 run, Section 3) | piece stays; if it slips, lower `CARRY_W` / `CARRY_WACC` or use softer pads |
| Reverse onto a piece placed 3 mm off-centre | piece goes between the jaws and ends against the carrier plates |
