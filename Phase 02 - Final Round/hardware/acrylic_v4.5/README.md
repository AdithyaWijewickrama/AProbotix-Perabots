# GuardianBot v4.5 – the whole robot in 3 mm acrylic (cut file + assembly)

v4.5 is v4.4 with the new motor drive and two sensors removed:

- **Two Pololu VNH5019 carriers** (#1451), one per 12 V N20, replace the DRV8833. Their VIN comes straight from the 3S pack, so the **7.4 V motor buck is gone**. They lie flat on the **top deck** on foam tape, on engraved outlines, each with a 10 × 4 mm wire slot beside it:
  - **left** one under the battery tray: x −12…26.1, y 37.5…65.4, wire slot at (−16, 56);
  - **right** one behind the ESP32-S3: x −19…19.1, y −65.4…−37.5, wire slot at (23.5, −50).
- **Back HC-SR04 removed:** its top-deck hanger slots are gone and USH is cut once (+1 spare).
- **Back ToF moved to the back centre** (y 0, was y 30 beside the back sonar): the BTH slots in the top deck and the mid-deck notch moved with it, and the firmware's `config.h` is updated.
- **Front TCS3200 removed:** TCSW and TCSG are gone, along with their base slots. The floor TCS3200 stays.

Wiring: `../electronics_v4.5/README.md`. Firmware: already updated (`firmware/README.md`).

### Already cut the v4.4 sheet? No recut is needed

- The unused front-TCS slots in the base and the back-sonar slots in the top deck can stay.
- Back ToF to the centre: cut 2 new BTH slots in the top deck at x −63.55…−60.45 (3.1 mm wide), y −5.05…−1.45 and +1.45…+5.05 (drill + file), and widen the mid-deck rear notch to x −80…−57.5, y −10…+10 (it joins the existing cable slot). The old slots at y 30 can stay unused.
- Mark the two VNH5019 outlines on the top deck with a pen (positions above, or print page 2 of `check_prints_1to1_A4.pdf` and lay it on).
- Make the two 10 × 4 mm wire slots: drill 2 × 4 mm holes 6 mm apart along y and file out the web.
- Leave the TCSW / TCSG parts out.

| File | What |
|---|---|
| **`GuardianBot_v4.5_acrylic_600x400.dxf`** | **The cut file**: every part on one 3 mm, 600 × 400 mm sheet. Layer `CUT` (red) = cut through, `ENGRAVE` (blue) = score only, `NOTES` (green) = labels and sheet frame, **do not cut** |
| **`GuardianBot_v4.5_acrylic_DIMENSIONS.pdf`** | dimensioned drawing of every part (one page each) |
| `check_prints_1to1_A4.pdf` | 5 A4 pages at 1:1. **Print at 100 % / "Actual size" and check before cutting** |
| `sheet_preview.png` | what the sheet looks like (not to scale) |
| `parts/<ID>_x<qty>.dxf` | each part on its own, for re-cutting a broken part |
| `checks.txt` | automatic checks (0 FAIL), including VNH5019 inside the deck and under the tray |
| `3d/` | **3-D model**: `GuardianBot_v4.5.glb`, STEP zip, renders, interference list (`3d/README.md`) |
| `make_full_acrylic.py`, `make_robot_3d.py`, `make_dimension_pdf.py`, `make_check_pdf.py` | generators. Run them from this folder; they read the repo's `hardware/cad` and `hardware/prototype` |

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

Spares included: 1 × P40, P60, G40, G60, USH, CS, ARM and CAM.

| ID | Qty (+spare) | Part | Goes |
|---|---|---|---|
| BASE | 1 | base deck: motor U-slots and engraved motor outlines, claw rod holes and lift-holder slots, 7 ToF post slots, QTR, caster, floor TCS, rod holes (v4.5: no front TCS wall slots) | z 13.5–16.5 |
| MID | 1 | mid deck under the 9 × 15 cm perfboard (repo `deck_mid_perf.dxf`). notch at the **back centre** (v4.5) for the back ToF board, joined to the repo cable slot; the old v4.2 hub hole is gone | underside 54.5 above the base top |
| TOP | 1 | top deck: all repo holes, plus front-sonar-hanger and back-ToF-hanger slots, **2 engraved VNH5019 outlines + 2 wire slots (v4.5)**, 2 battery-tray column holes at (−40, 30) / (38, 30), and the battery-lead slot at (−20, 44) | underside 89.5 above the base top |
| CLAW | 1 set | the v4.3 claw, unchanged (`claw_parts_3mm.dxf`, bottom-left of the sheet); build it with `docs/GuardianBot_v4.3_claw_guide.md` | |
| P40 + G40 | 4 (+1) | side ToF upright + gusset, sensor centre **40 mm** above the floor | base, at lf / lr / rf / rr |
| P60 + G60 | 3 (+1) | front / ±45° ToF upright + gusset, sensor centre **60 mm** | base, at front / fl / fr |
| USH | 1 (+1) | HC-SR04 hanger, **front only**; cans **13 mm** below the top deck (z 93) | top deck, underside |
| BTH | 1 | back ToF hanger; board on its **rear** face, sensor 15 mm under the deck (z 91) | top deck at (−62, 0), back centre (v4.5) |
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

The ToF uprights are cut 1 mm shorter, so they stay at the repo heights (40 / 60 mm).
Everything on the top deck (front sonar, back ToF, camera) is 1 mm higher than in the repo, inside the ±2 mm tolerance.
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
4. **(v4.5: no front TCS3200.)**
5. **Under the base.**
   - QTR-8RC in its end slots, 3–6 mm above the floor (nuts as spacers).
   - Floor TCS3200 on 2 × M3 with W washers until the lens is 8 mm above the floor. The base underside is 13.5 mm up.
   - Ball caster with CS spacers until the base sits level.
6. **Mid deck + perfboard.** Fit them on the 4 base rods, underside 54.5 above the base top. The back-centre notch must be at the back (v4.5).
7. **Top deck: hangers.**
   - Glue one USH plate's tabs up into its 3 slots at the front (v4.5: no back sonar).
   - Push the HC-SR04 cans out through the holes, PCB on the inside, and hot-glue the PCB edges.
   - Glue BTH up into its 2 slots at (−62, 0), the back centre (v4.5). The ToF board goes on its rear face, top edge 9 mm under the deck. It hangs through the mid-deck notch.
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

## 6. VNH5019 carriers (v4.5)

1. Solder the wires straight into each carrier before taping it down; no headers are needed (it keeps the left one low under the tray):
   - **logic:** VDD, GND, INA, INB, PWM, CS; leave EN/DIAG A and B open;
   - **power:** VIN, GND in 22 AWG, with a 100 µF 25 V electrolytic across them;
   - **motor:** OUTA, OUTB.
2. Put the wires down the slot beside the carrier:
   - logic and VIN → the deck headers VNH_L / VNHP_L (left) and VNH_R / VNHP_R (right);
   - motor wires → down past the mid deck → the N20 on the same side.
3. Press the carrier, chip side up, onto 1 mm double-sided foam tape on its engraved outline. The left one goes in **before** the battery tray.
4. First run: firmware/selftest/mega_selftest test 9, **wheels in the air**. A wheel turns the wrong way? Swap its OUTA / OUTB wires.

Motor power comes straight from the 3S through the 5 A fuse and switch. The VNH5019 is rated 5.5–24 V, and the motors are 12 V N20s. There is **no** 7.4 V motor buck any more.

| Rail | v4.5 |
|---|---|
| Motors | VBAT (3S) → both VNH5019 VIN |
| 5.0 V logic (LM2596) | unchanged |
| 5.5 V servos (HW-319) | unchanged |
| Battery sense A0 | 20 k / 10 k: 12.6 V → 4.2 V, safe; `VBAT_LOW_MV = 10200` is set in the firmware |

Charge the 3S only with a balance charger.

---

## 7. Earlier fixes kept from v4.4b

- RIB is 36 mm tall.
- The tray columns are 4 × M3 × 24 F-F standoffs with countersunk screws.
- The 5 V buck sits under the mid deck at x 26–47, y −4–39.
- **Still open:** the 5 × 7 cm ESP32-S3 carrier overlaps the camera mast by about 10 mm (`../acrylic_v4.4/3d/README.md`).
