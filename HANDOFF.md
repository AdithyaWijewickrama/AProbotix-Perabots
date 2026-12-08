# HANDOFF – read this first (every Claude session)

Last updated: 8 Dec 2026. Work happens in `Phase 02 - Final Round/`. Phase 01 is finished; don't change it.

## 1. Start with the knowledge graph

There's a graphify knowledge graph of `Phase 02 - Final Round/` in **`Phase 02 - Final Round/graphify-out/`**:

- **`GRAPH_REPORT.md`**: read this first. It covers the communities, the most-connected parts ("god nodes") and the surprising links. Use it before searching through raw files.
- `graph.json`: the graph itself. Query it with `pip install graphifyy`, then run from `Phase 02 - Final Round/`:
  ```
  graphify query "how does the deck generator check pins against pins.h"
  graphify explain "perf_deck_v46.py"
  graphify path "pins.h" "breadboard_v46.py"
  ```
- `graph.html`: the interactive view, opened in a browser. It shows communities only, because the graph has more than 5000 nodes.

**What the graph covers:** the code (Python, C/C++ headers, `.c`) and the Markdown headings. It has **no LLM semantic layer**: it was built with `graphify update`, so it didn't read PDFs or images. It skips `.ino` sketches, Webots `.proto` / `.wbt` files and the archived `versions/` folder (see `.graphifyignore`). For those, open the files themselves.

**Keep it fresh:** after you change code, run `graphify update .` in `Phase 02 - Final Round/`. It takes about 10 s in a Linux cloud workspace; on the Windows VM mount it's slow. Commit `graphify-out/` (the `cache/` folder is ignored).

## 2. Where things stand (6 Dec 2026)

- **Robot: GuardianBot v4.6.** It merges the generated v4.5 body with the team's hand-drawn acrylic.
  - **Body:** `hardware/acrylic_v4.6/` (README there). The battery sits between the mid and top decks, and the top deck is 12.5 mm higher. The side ToF sensors sit on the hand-drawn stands. The camera uses the hand-drawn plate with a right-angle header, mounted upright.
  - **Rear pocket:** exactly as hand-drawn, so the claw's jaws are 9 mm further back. The firmware's `POCKET_OFF` is 0.0475.
  - **Final cut to laser:** `hardware/final_cut/`. It's the team's final drawing `hardware/hand drawn acrylic/Latest Cut final.dxf`, plus front and back sonar hangers, nested on 610 × 457. Our claw is **not** on it.
  - **Hand-drawn decks with the firmware sensor positions (not tested):** `hardware/acrylic_v4.6_hand/`.
- **Electronics:** `hardware/electronics_v4.6/` and `docs/GuardianBot_v4.6_electronics_guide.md`.
  - **Base-deck bus:** every module's 5 V / GND comes from a bus on the **base deck**, fed by the 6-pin **BUS** header (+5V GND ×3). Module headers carry signals only.
  - **I2C block:** all SDA / SCL go into two 10-pin rows at the front, each joined by solder bridges. The 8 ToF XSHUTs are one 8-pin row.
  - **Colour sensor:** the team's TCS3200 has **OE (tied to GND) and no LED pin**. The header is S2 S3 OUT, and Mega **D43 is not wired**.
  - **Count:** 95 wires + 24 bridges.
  - **Breadboard test version:** `breadboard_v46.md` / `.png`, checked against the deck netlist.
  - **Running the generators:** they read the pins from `firmware/mega_body/pins.h`. Run them in the cloud workspace, which has matplotlib and shapely; the VM doesn't.
- **Simulation:** Webots R2025a, headless in the cloud. On v4.6, `main_controller` finishes the mission in about 100 s, the SIL brain in 114 s, and the claw self-test passes 10/10.

## 2b. Hardware testing (8 Dec 2026)

- The real robot is running: test bench v4.6, `mega_body` v4.6, and the brain's Section 1 with the real walls. Section 1 finished in 84 s and 101 s.
- **Every test, error and change goes into `docs/GuardianBot_v4.6_hw_test_log.md`** (newest first), with the related guide updated in the same commit (team rule).
- Guides:
  - `docs/GuardianBot_v4.6_section1_guide.md`: Section 1 algorithm, web page, Wi-Fi upload, motion sliders;
  - `docs/GuardianBot_v4.6_testbench_guide.md`;
  - `docs/GuardianBot_v4.6_test_guide.md`;
  - `docs/GuardianBot_v4.6_S1_practice.md`.
- Calibration now:
  - direction bits 0x2F;
  - ENC_CPR 613;
  - KFF 0.15, PWM_MIN 30;
  - VBAT_CAL 0.786;
  - claw grip 0–55° and lift 0–40°;
  - tilt 60–90°.
- **Open:**
  - spins near the Section 1 exit (needs a map screenshot);
  - the floor white capture (TCS3200) must be redone on the white floor;
  - black boxes may be hard for the VL53L0X.
- `Claude outputs/` is Claude's staging folder for writing to this Windows checkout. It's ignored by git.

## 3. Git

- The Cowork VM **can't push**: GitHub refuses it with a 403. Commit there, and the user pushes from their own terminal.
- Commits use the user's identity, `AdithyaWijewickrama <adithyawi3@gmail.com>`, with **no Claude co-author line** (the user's rule). Create a branch before committing; don't commit straight to `main`.
- **Not pushed yet:** branch `fix/v4.6-tcs-oe` (colour-sensor OE change, plus this handoff and the graph). The user pushes it and merges it into `main`.
- Use `git -c core.autocrlf=true …` on the VM. Line-ending-only differences are harmless.
- Leave `simulation/worlds/.perabots_arena.wbproj` out of commits; Webots rewrites it.

## 4. Open questions / waiting on the team

1. **The friend's swinging gripper** (gearbox + SG90, an SG90 to swing it, B parts): only partly measured, not designed. Known: box 85.7 × 17.5 × 25.4 mm (38.1 wide with servo), arm shafts 47.6 mm apart and 3 mm thick, rail 4.76 mm thick sitting 2.4 mm outside the box. Still needed: how far the shafts stick out (I assumed 8 mm).
2. **Which round hand deck is the top?** The final-cut sonar slots were put on the deck without the base rod holes. The user then called that one the mid deck. If so, move the slots to the other deck.
3. **A newer `Latest Cut.dxf`** came in on 3 Dec. Its deck with the rod holes now has a flat edge and 21 holes. Confirm it's final, then redo `final_cut`.
4. **QTR position:** it's at x 45 because the ball caster sits at x 60. Ask whether to swap them (QTR to about x 56, caster to about x 38). That needs `LINE_X` and the line-following gains retuned.
5. **The hand base has no claw holes:** rods at (10, ±17.8) and the lift-holder slots. Add them if the claw is used.
6. **Camera:** calibrate `LENS_HFOV` and `TILT_DEG_MAZE` on the test bench. Mount it facing straight ahead within 2°; up to ±10 mm off-centre is fine.
7. `CLAUDE.md` still describes v4.5 as current. This file is newer.
