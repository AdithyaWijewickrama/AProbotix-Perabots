# GuardianBot v4.4 – the whole robot in 3 mm acrylic (cut file + assembly)

v4.4 is v4.3 (acrylic claw) with these changes:

- **No 3-D printing.** Every printed part is now a glued, slot-and-tab acrylic part.
- **Pololu-style N20 brackets** with screw holes 18 mm apart replace the printed N20 clamp.
- The **perfboard mid deck** is on the same sheet.
- The **3S 11.1 V, 110 × 35 × 25 mm LiPo** sits on a raised tray on the top deck.

The circuit and firmware are unchanged, apart from **one extra buck converter** for the motors (section 6).

| File | What |
|---|---|
| **`GuardianBot_v4.4_acrylic_600x400.dxf`** | **The cut file**: every part on one 3 mm, 600 × 400 mm sheet. Layer `CUT` (red) = cut through, `ENGRAVE` (blue) = score only, `NOTES` (green) = labels and sheet frame, **do not cut** |
| **`GuardianBot_v4.4_acrylic_DIMENSIONS.pdf`** | dimensioned drawing of every part (one page each): overall size, every hole (X, Y, diameter), every slot / notch (centre, length × width, angle), outline corners. Made by `make_dimension_pdf.py` |
| `check_prints_1to1_A4.pdf` | 5 A4 pages at 1:1. **Print at 100 % / "Actual size" and check before cutting** (section 1) |
| `sheet_preview.png` | what the sheet looks like (not to scale) |
| `parts/<ID>_x<qty>.dxf` | each part on its own, for re-cutting a broken part |
| `checks.txt` | automatic checks: overlaps on the decks, thinnest web ≥ 1.5 mm, sheet fit, 20 cm limit (0 FAIL) |
| `3d/` | **3-D model of the whole robot**: `GuardianBot_v4.4.glb` (Windows 3D Viewer), STEP zip (FreeCAD / Fusion), renders, interference list. Made by `make_robot_3d.py` |
| `make_full_acrylic.py`, `make_check_pdf.py` | generators (`pip install ezdxf shapely matplotlib`, then `python make_full_acrylic.py`) |

Frame used everywhere: origin = robot centre on the wheel axle, **+x = forward, +y = robot's left**, z = height above the floor.

---

## 1. Before you cut (10 minutes, saves the sheet)

1. Print `check_prints_1to1_A4.pdf` at **100 %**. Measure the 100 mm bar on each page.
2. **Page 1 (base):**
   - Lay an N20 in its bracket on the blue engraved outline. The shaft runs along the outline's long axis and the gearbox face is at the wheel-notch edge.
   - Both bracket screws must fall **inside the red U-slots** at x = ±9 mm. The slots run from 14.5 mm to 0 mm in front of the gearbox face, so any hole position works.
   - If your holes are not 18 mm apart, stop and change `BRACKET_PITCH` in `make_full_acrylic.py`.
3. **Page 4:**
   - Push an SG90 into the MAST window; its two tab holes must sit on the two small holes (27.8 mm apart).
   - Drop an HC-SR04's cans through the two 17 mm holes of USH (they fit 25–27 mm centre spacing).
   - The OV7670's four holes must match CAM (28 mm square).
4. **Page 5:** lay the 3S pack on TRAY's engraved 110 × 35 outline.
5. At the shop, ask for:
   - kerf compensation **off** (the slots are already 3.15 mm wide for 3 mm tabs);
   - **inner contours first**;
   - only `CUT` cut and only `ENGRAVE` scored.
   Measure the acrylic: if it is over 3.2 mm, the tabs will be tight. File them, or set `SLOT = T + 0.15` to the real thickness and regenerate.

---

## 2. Parts on the sheet

Spares included: 1 × P40, P60, G40, G60, TCSG, CS, ARM and CAM.

| ID | Qty (+spare) | Part | Goes |
|---|---|---|---|
| BASE | 1 | base deck: motor U-slots and engraved motor outlines, claw rod holes and lift-holder slots, 7 ToF post slots, front TCS wall slots, QTR, caster, floor TCS, rod holes | z 13.5–16.5 |
| MID | 1 | mid deck under the 9 × 15 cm perfboard (repo `deck_mid_perf.dxf`). **New:** a notch at the back-left for the back ToF board; the old v4.2 hub hole there is gone | underside 54.5 above the base top |
| TOP | 1 | top deck: all repo holes, plus sonar-hanger and back-ToF-hanger slots, 2 battery-tray column holes at (−40, 30) / (38, 30), and the battery-lead slot at (−20, 44) | underside 89.5 above the base top |
| CLAW | 1 set | the v4.3 claw, unchanged (`claw_parts_3mm.dxf`, bottom-left of the sheet); build it with `docs/GuardianBot_v4.3_claw_guide.md` | |
| P40 + G40 | 4 (+1) | side ToF upright + gusset, sensor centre **40 mm** above the floor | base, at lf / lr / rf / rr |
| P60 + G60 | 3 (+1) | front / ±45° ToF upright + gusset, sensor centre **60 mm** | base, at front / fl / fr |
| TCSW + TCSG | 1 + 2 (+1) | front TCS3200 wall (lens window 12 mm, M3 at ±12) + 2 gussets; lens **34 mm** above the floor (v4.4b) | base, x 69–72 |
| USH | 2 | HC-SR04 hanger, front and back; cans **13 mm** below the top deck (z 93) | top deck, underside |
| BTH | 1 | back ToF hanger; board on its **rear** face, sensor 15 mm under the deck (z 91) | top deck at (−62, 30) |
| MAST + FOOT + RIB | 1 + 1 + 1 | camera mast (SG90 window, 2 stop-pin holes), its foot and its rear rib | top deck, foot holes (44, ±10) |
| ARM + CAM | 1 + 1 (+1 each) | camera tilt arm (on the SG90 horn) + OV7670 plate | on the mast servo |
| TRAY + FE + FS | 1 + 2 + 1 | battery tray, 2 end fences, outer side fence | 24 mm above the top deck |
| CS | 3 (+1) | ball-caster spacer: stack until the robot sits level | base underside, x 60 |
| W | 8 | 3 mm M3 washers: floor TCS3200 height | base underside |

---

## 3. Heights (set on the M3 threaded rods with a nut above and below each deck)

| What | Height |
|---|---|
| Wheel axle (43 mm wheels) | 21.5 above the floor |
| **Base top surface** | **16.5 above the floor**. In its Pololu bracket the motor shaft is 5.0 above the plate; the repo had 6.0 on a 1 mm shim, so the base is 1 mm higher than in the repo |
| Mid-deck underside | 54.5 above the base top (as in the prototype guide) |
| Top-deck underside | 89.5 above the base top |
| Battery-tray underside | 24 above the top deck's top surface (clears the ESP32-S3 on its carrier) |
| Highest point | camera mast 165 mm, battery top 161 mm: under the 200 mm limit |

The ToF uprights are cut 1 mm shorter, so they stay at the repo heights (40 / 60 mm). The front TCS lens is at 34 mm (v4.4b).
Everything on the top deck (sonars, back ToF, camera) is 1 mm higher than in the repo, inside the ±2 mm tolerance.
If you want to be exact, set `CAM_Z = 0.141f` in the brain's `config.h`.

---

## 4. Build order

Glue with acrylic cement (solvent type) or thin superglue. **Dry-fit every joint first.** Hold uprights square with a set-square while the glue sets.

1. **Motors.**
   - Each N20 lies in its bracket on the blue outline (12 mm face down, shaft on the engraved centre line).
   - Screw it from **under** the base: #2-56 / M2 screw up through the U-slot, into the nut captured in the bracket.
   - Before tightening, slide the motor along the slot until the **wheel's inner face is 2.0 mm from the notch's inner edge**. Use a 2 mm drill shank as a feeler. Do both sides, then measure the wheel centres: they should be **124 mm** apart.
   - If they're not, put half the real number in `HALF_TRACK` (metres) in the brain's `config.h`.
2. **Claw.** Rods, stop rings and lift holder go into the base exactly as in the v4.3 claw guide. The holes and slots are at the same places.
3. **ToF posts (base).**
   - Glue each upright's two tabs into its slot pair, then the gusset's tab into the slot behind it, with the gusset's vertical edge against the upright's back.
   - The board goes on the **outer** face, the one away from the gusset. Its top edge is flush with the upright top, and the engraved ticks mark the sensor-centre height.
   - Fix the board with one M2 screw through the hole near the bottom, or hot glue. Check ±2 mm / ±2° (prototype guide, section 2).
4. **Front TCS3200.** Glue TCSW into its 2 slots (x 69–72) with the 2 TCSG gussets behind it. The GY-31 goes on the front face, lens through the 12 mm hole, with 2 × M3.
5. **Under the base.**
   - QTR-8RC in its end slots, 3–6 mm above the floor (nuts as spacers).
   - Floor TCS3200 on 2 × M3 with W washers until the lens is 8 mm above the floor. The base underside is 13.5 mm up.
   - Ball caster with CS spacers until the base sits level.
6. **Mid deck + perfboard.** Fit them on the 4 base rods, underside 54.5 above the base top. The back-left notch must be at the back, on the robot's left.
7. **Top deck: hangers.**
   - Glue the two USH plates' tabs up into their 3 slots each (front and back).
   - Push the HC-SR04 cans out through the holes, PCB on the inside, and hot-glue the PCB edges.
   - Glue BTH up into its 2 slots at (−62, 30). The ToF board goes on its rear face, top edge 9 mm under the deck. It hangs through the mid-deck notch.
8. **Camera mast.**
   - Slide MAST into FOOT's slot (open end of the slot to the rear) and cross the RIB with MAST at its rear end (halving joint). Glue all three square.
   - Screw FOOT to the top deck with 2 × M3 at (44, ±10).
   - SG90 through the window, tabs on the **+y face** (robot's left) with 2 × M2: snug, **don't overtighten**, the web under each hole is 1.2 mm.
   - Stop pins: M3 × 20 screws with a 3.5 mm sleeve (heat-shrink).
   - Glue ARM's tab into CAM's slot with the plate square to the arm. The OV7670 goes on CAM's front with 4 × M2.
   - Set the servo with the brain firmware as in the v4.2 build guide (29° down, tail about 1 mm above the low pin).
9. **Battery tray.**
   - Columns:
     - The two left rods (−40, 50) and (40, 50) continue 30 mm above the top deck. Cut those rods longer.
     - The two new holes (−40, 30) and (38, 30) take M3 × 40 screws from under the top deck.
   - Set the tray **24 mm above the top deck** with a nut under and over it at each column.
   - Glue FE at both ends and FS on the outer (+y) edge.
   - Velcro pad under the pack. Two 20 mm velcro straps go up through the inner slots, over the pack and round the tray's outer edge.
   - The XT60 and balance leads go down through the slot at (−20, 44).
10. **Tipping check.** The pack sits high and on the left. With the claw up and a piece held, the caster must stay on the floor.
   - If the front lifts, add 30–50 g of ballast (M3 nuts, steel) in the old 2S bay on the base front (x 21–55), held with the strap slots at (32, ±40).

Clearances checked by the script:

- camera plate ↔ pack: 5.5 mm sideways;
- lift-servo holder ↔ right N20: 2.5 mm vertically;
- mast ↔ S3 carrier: clear;
- back ToF board ↔ mid deck: through the notch.

---

## 5. What you need besides the sheet

| Item | Qty |
|---|---|
| M3 threaded rod (two rods 30 mm longer than before), M3 nuts + washers | as before + 8 nuts |
| M3 × 40 screws (tray columns), M3 × 20 (stop pins) + 3.5 mm heat-shrink | 2, 2 |
| #2-56 / M2 screws + nuts (from the Pololu bracket packs) | 4 |
| M2 × 10 + nuts: SG90 tabs, OV7670, ToF boards | ~12 |
| 20 mm velcro strap 30 cm + velcro pad | 2 + 1 |
| Acrylic cement or thin superglue, hot glue | – |

---

## 6. Electrical changes for the 3S pack (converters only)

A full 3S pack is **12.6 V**. The DRV8833's absolute maximum is **10.8 V**, so it must not see the battery directly.

| Rail | Change |
|---|---|
| **Motors (new)** | Add one **LM2596 buck** (you have spares). Input = switched battery (BAT_IN). Output **set to 7.4 V with the multimeter before connecting** → DRV8833 VM, in place of the battery wire. The motors then see exactly what they saw on a charged-down 2S. The firmware has no voltage scaling, so the motor PWM behaves the same. Mount it in the old 2S bay on the base, or under the mid deck next to the other bucks |
| 5.0 V logic (LM2596) | no change (input up to 40 V) |
| 5.5 V servos (HW-319) | no change; check its module's input rating is ≥ 13 V (most are 28 V) |
| Battery sense A0 | 20 k / 10 k divider: 12.6 V → 4.2 V on A0, **safe** |
| Firmware (optional, 1 line) | `VBAT_LOW_MV = 6800` in `mega_body.ino` is the 2S warning level. For 3S it should be `10200`, otherwise the low-battery warning never comes. Nothing else changes |

Charge the 3S only with a balance charger.

---

## 7. v4.4b changes (from the 3-D model, 1 Dec 2026)

The full 3-D model is in `3d/` (`GuardianBot_v4.4.glb`, STEP zip, renders). Building it found these:

- **TCSW:** lens window now **34 mm** above the floor (was 28), so the 33.5 mm GY-31 board clears the base top.
  - Already cut the old one? File the 12 mm window up into a 12 × 18 mm slot and drill 2 × M3 6 mm higher.
- **RIB:** now **36 mm** tall (was 51.8), so the lower stop-pin screw passes above it. Already cut? Saw it down to 36 mm.
- **Tray columns:** use 4 × **M3 × 24 F-F hex standoffs** with **countersunk** M3 screws from the tray top (countersink the 4 holes). Nuts on top of the tray would hold the pack off the tray.
- **Bucks:**
  - 7.4 V motor buck: on the base at (38, 0), long side along y, on 2 × 10 mm standoffs.
  - 5 V buck: under the mid deck at x 26–47, y −4–39, clear of the claw lift bridge.
- **Open:** the 5 × 7 cm ESP32-S3 carrier overlaps the camera mast by about 10 mm. See `3d/README.md` for the two options.
