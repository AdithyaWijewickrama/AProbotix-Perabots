# Phase 02 – Final Round: "The Nine Seals of Pera"

PeraBots 2026, University category, final round (physical robot) – team AProbotix.

For the venue, open the [GuardianBot Field Kit guide](firmware/tools/fieldkit/README.md).
It covers the local practice dashboard, Webots arena lab, telemetry and staged USB firmware.

Our robot is **GuardianBot v4.5**: a 150 mm round robot, every structural part in 3 mm laser-cut acrylic.

- **Controllers:**
  - Arduino Mega 2560: real-time body, mounted upside-down on the perfboard mid deck.
  - ESP32-S3 N16R8 with an OV7670 camera (upside down on an SG90 tilt servo): brain on core 1, camera on core 0.
- **Drive:**
  - 2 × Pololu VNH5019 carriers, one per 12 V N20 encoder motor, both straight from the 3S LiPo;
  - 19.6 kHz PWM, current sense on A3 / A4;
  - Pololu N20 brackets, 43 mm wheels.
- **Power:** 3S LiPo (110 × 35 × 25 mm) on a tray above the top deck. LM2596 at 5.0 V for logic, HW-319 at 5.5 V for the servos.
- **Sensors:**
  - 8 × VL53L0X time-of-flight: front, ±45°, two per side for wall alignment, back centre.
  - Front HC-SR04.
  - Floor TCS3200.
  - Pololu QTR-8RC line array.
  - L3G4200D gyro.
- **Claw (v4.3):** a geared two-jaw grip on one SG90 plus a 15 mm rod lift on a second SG90, holding the piece in the rear pocket (v4.6: jaws 9 mm further back for the hand-drawn pocket). Guide: [`docs/GuardianBot_v4.3_claw_guide.md`](docs/GuardianBot_v4.3_claw_guide.md).
- **User interface:** 1 × 4 keypad, 128 × 32 OLED, 2 LEDs, buzzer.

![GuardianBot v4.6](hardware/acrylic_v4.6/3d/render_iso.png)

## Start here

| Step | Where |
|---|---|
| **Cut and assemble the body (v4.6, merged with the hand-drawn design).** One 610 × 457 × 3 mm cut file with every part, a dimension PDF, 1:1 check prints and a 3-D model (GLB + STEP) with an interference check. The build steps are still in the v4.5 README | **[`hardware/acrylic_v4.6/README.md`](hardware/acrylic_v4.6/README.md)** |
| **Final cut:** the team's final hand-drawn design + front and back sonar hangers, nested on one 610 × 457 sheet | **[`hardware/final_cut/README.md`](hardware/final_cut/README.md)** |
| The team's hand-drawn decks with every sensor mount moved to the firmware positions (not tested) | [`hardware/acrylic_v4.6_hand/README.md`](hardware/acrylic_v4.6_hand/README.md) |
| **Solder and wire the electronics (v4.6).** Full guide: parts, cutting, soldering order, every lead, first power-up, troubleshooting (also as PDF). 5 schematic sheets; the 9 × 15 cm perfboard deck (fits the v4.6 mid deck) and the 5 × 7 cm ESP32-S3 carrier as numbered single-dot soldering steps with wire lists | **[`docs/GuardianBot_v4.6_electronics_guide.md`](docs/GuardianBot_v4.6_electronics_guide.md)**, drawings in [`hardware/electronics_v4.6/`](hardware/electronics_v4.6/README.md) |
| **Check the bought parts.** The size the CAD uses for every module, and the caliper checklist | [`hardware/parts_dimensions.md`](hardware/parts_dimensions.md) |
| **Test it.** Power-up, the Mega self-test, the N20 tester, the ESP32-S3 tests, the test bench and a brain dry run | **[`docs/GuardianBot_v4.5_test_guide.md`](docs/GuardianBot_v4.5_test_guide.md)** |
| **Firmware** | [`firmware/README.md`](firmware/README.md) |

| What | Where |
|---|---|
| Arduino Mega firmware (body: encoders, wheel PID, gyro, 8 ToF, line, sonar, colour, servos, keypad, OLED, link) | `firmware/mega_body/` |
| ESP32-S3 firmware (brain: Sections 1–3 plus the camera task; no Wi-Fi) | `firmware/esp32s3_brain/` |
| **Test-bench firmware**: Wi-Fi web page for sensors, manual drive, camera, calibration and CSV logs (bench only) | `firmware/esp32s3_testbench/` |
| Self-tests and the N20 motor tester | `firmware/selftest/` |
| Host compile check of all three sketches | `firmware/hostcheck/check.sh` |
| Webots simulation of the robot and the arena, test bench page for the simulated robot | `simulation/`, `test/` |
| Software-in-the-loop: the real ESP32 C++ drives the Webots robot | `firmware/sil/` + `simulation/controllers/mega_sil/` |
| Circuit simulation of the Mega firmware (Wokwi + simavr) | `simulation/wokwi/` |
| **Every earlier version** (v1.0 … v4.4) with its files, and the comparison website | `versions/` |

## Folder map

| Folder | What is inside |
|---|---|
| `docs/` | Final-round rulebook (PDF and extracted text), the v4.5 test guide, the v4.3 claw guide, `TEST_PLAN.md`, images, rulebook figures, sample run logs |
| `hardware/acrylic_v4.6/` | **The body (v4.6)**: cut file, part DXFs, dimension and check PDFs, `3d/` model, ToF mounting and wiring-route pictures, generators |
| `hardware/final_cut/` | **The final cut sheet**: the team's final drawing (`hand drawn acrylic/Latest Cut final.dxf`) + 2 sonar hangers, A3 1:1 print, generator |
| `hardware/acrylic_v4.6_hand/` | The hand-drawn decks (H3 base, H1 mid, H2 top) with the sensor mounts at the firmware positions |
| `hardware/acrylic_v4.5/` | The v4.5 body (its README still has the build steps) |
| `hardware/hand drawn acrylic/` | The team's own hand-drawn cut files (CorelDRAW) |
| `hardware/electronics_v4.6/` | **The electronics (current)**: schematics, perfboard deck for the v4.6 mid deck, S3 carrier, wire lists, generators |
| `hardware/electronics_v4.5/` | the v4.5 electronics (same circuit; rear rod holes at ±55) |
| `hardware/acrylic/` | The v4.3 claw parts (`claw_parts_3mm.dxf`, `claw_3d/`; v4.6: jaws 9 mm back), used by the v4.6 cut file and model |
| `hardware/cad/` | `claw_geometry.py` / `claw_acrylic.py` / `claw_check.py` / `make_claw_parts.py` / `draw_claw.py` (the claw); `guardianbot_geometry.py` (robot dimensions for the Webots model); `deck_v4/deck_design.py` (Mega footprint and deck rods, used by the electronics generators) |
| `hardware/prototype/` | `perf_layout.py` (the perfboard header placement, imported by `electronics_v4.5/perf_deck_v45.py`) and `deck_mid_perf.dxf` (mid-deck outline, used by the cut file) |
| `firmware/` | Robot firmware, self-tests, host check, SIL build |
| `simulation/` | Webots R2025a project: arena, robot (`GuardianBot.proto`, generated), controllers, worlds; `wokwi/` circuit simulation |
| `test/` | Simulation test arenas, the neutral judge and the run tools (`test/README.md`) |
| `analysis/` | Early investigation scripts (maze and obstacle extraction from the rulebook and the Phase 01 arena) and the images extracted from the rulebook |
| `versions/` | Every earlier version with its `spec.yaml`, models and **`archive/`** (the files that are no longer v4.5). Examples: `v4.4_acrylic_3s/archive/` holds the v4.4 cut file and electronics; `v4.2_camera_tilt/archive/` holds the 3-D prints, the PCB deck, SPICE, the v4.2 guides and the bench tests. Also the comparison website (`build_site.py`) |

## Run the simulation

1. Open `simulation/worlds/perabots_arena.wbt` in Webots R2025a.
2. Press run (fast mode recommended). The controller prints its progress and writes `simulation/controllers/main_controller/run_log.txt`.

The robot model is regenerated from `hardware/cad/guardianbot_geometry.py` by `simulation/make_guardianbot.py`, and matches v4.6:
- back ToF at the back centre;
- the 3 front ToF at 58 mm; side ToF at (30, ±62) and (−38, ±62);
- the 3S pack between the mid and top decks, top deck 12.5 mm higher;
- the held piece 47.5 mm behind the axle (`POCKET_OFF`);
- no back sonar, no front colour sensor;
- 12 V N20s.

v4.6 runs (fast mode, 3 Dec 2026): the Python controller completes the mission in about 100 s, the ESP32-S3 brain firmware (software-in-the-loop) in 114 s, and the claw self-test passes 10/10.

Earlier timed runs with the v4.2 / v4.3 model, timed by the neutral judge:

| Run (v4.2 / v4.3 model) | Section 1 | Maze done | END reached |
|---|---|---|---|
| Python controller, full mission, timed by the neutral judge | 24.1 s | 61.6 s | **153.6 s** |
| ESP32-S3 brain firmware + emulated Mega and camera (software-in-the-loop), full mission | 33.2 s | 77.3 s | **175.6 s** |
| ESP32-S3 brain firmware, Section 3 restart with the saved clues | | | **131.5 s** |

**Run the real firmware in Webots (software-in-the-loop):**
1. Build the brain with `firmware/sil/build_sil.sh` (Linux, WSL or MinGW g++).
2. Set the robot's `controller` to `mega_sil` and run. The brain's log goes to `simulation/controllers/mega_sil/sil_log.txt`.

`section3_start.wbt` starts the robot in the maze exit cell with the clues saved in `clues.json`, as the real robot would after a judge-ordered restart.

## Regenerate files

```
cd "Phase 02 - Final Round/hardware/acrylic_v4.6"
python make_full_acrylic.py     # cut file, parts/, checks.txt (pip install ezdxf shapely matplotlib numpy)
python make_dimension_pdf.py    # dimension PDF
python make_check_pdf.py        # 1:1 check prints
python make_robot_3d.py         # 3d/: GLB, STEP, renders, interference.txt (pip install cadquery)
python make_a3_print.py ours GuardianBot_v4.6_acrylic_610x457.dxf GuardianBot_v4.6_acrylic_1to1_A3.pdf   # A3 1:1 print

cd ../acrylic_v4.6_hand
python make_hand_decks.py       # hand-drawn decks with the sensors at the firmware positions

cd ../electronics_v4.5
python make_schematics.py; python perf_deck_v45.py; python s3_carrier.py

cd ../../simulation
python make_guardianbot.py      # protos/GuardianBot.proto
python make_world.py            # worlds/*.wbt
```

## Key facts from the rulebook

- Arena 2.44 × 3.66 m in 3 sections. Section 3 has a 3 × 3 board (122 × 92 cm, 2 cm lines), with green / blue collection pads and END at the far side.
- Clues: blue tiles → Cylinder 1, green tiles → Cube 1, right turns → Cylinder 2, left turns → Cube 2. Positions follow the Lo Shu magic square: 1 is the middle of the entrance row, 6 is on the robot's left.
- Robot must fit 20 × 20 × 20 cm. A 2-minute calibration with a CAL button is allowed (keypad K4). You get 3 attempts in 15 minutes.
