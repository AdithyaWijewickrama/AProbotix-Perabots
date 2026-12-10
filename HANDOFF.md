# HANDOFF – read this first (every Claude session)

Last updated: 9 Dec 2026, 22:30. Work happens in `Phase 02 - Final Round/`. Phase 01 is finished; don't change it.

**Moving to another computer (8 Dec 2026):** the team is switching PCs. Do section 0 once on the new one. After that, read sections 2b and 5 for where the work is.

> **Robot dimensions (9 Dec 2026): the user gave the real robot's dimensions. They are in `Phase 02 - Final Round/hardware/as_built/README.md` (3-D model, views, calculations) and in `firmware/esp32s3_brain/config.h` (non-SIL). Use them; don't take sensor positions, heights or the track from the old v4.6 design drawings. The robot was cut from `hardware/hand drawn acrylic/Latest Cut 2 (as cut).dxf`, not from `hardware/final_cut` or `acrylic_v4.6`. The Webots / SIL model still uses the v4.6 design (`#ifdef SIL`).**

## 0. Setting up a new computer

**A. Before leaving the old computer:** push the branch. Claude's VM can't push, and anything not pushed stays behind.
```
git push -u origin feature/v4.6-hw-test
```
Check on GitHub that the branch shows commit `docs: … handoff for the new computer` (or newer).

**B. Install on the new computer:**
1. **Git.** Then set your identity once:
   ```
   git config --global user.name AdithyaWijewickrama
   git config --global user.email adithyawi3@gmail.com
   git config --global core.autocrlf true
   ```
2. **VS Code**, with the extensions **PlatformIO IDE**, **C/C++** and **Python**. The workspace recommends them.
3. **Python 3** (tick "Add to PATH"). PlatformIO brings its own Python for building. You only need system Python for `firmware/tools/*.py` and the Wi-Fi uploads (espota). `hw_test_runner.py` uses PlatformIO's Python in `~/.platformio/penv`.
4. **USB drivers:**
   - The ESP32-S3's native USB needs none on Windows 10/11.
   - A clone Mega with a **CH340** chip needs the CH340 driver.
   - With an original Mega, Windows installs the driver itself.
5. **Claude desktop app:** sign in, open this chat or a new one, and use **+ → Add folder** to connect the repo folder, so Claude can work on it.

**C. Get the code:**
```
git clone https://github.com/AdithyaWijewickrama/AProbotix-Perabots.git PeraBots_UC
cd PeraBots_UC
git checkout feature/v4.6-hw-test
```
(Or `main`, after the branch is merged.)

**D. Open and build:**
1. In VS Code: **File → Open Workspace from File… → `Phase 02 - Final Round/GuardianBot.code-workspace`**.
2. The **first** PlatformIO build downloads the toolchains (about 1–2 GB, 10–20 min, internet needed). Build each project once:
   - **4 mega_body**;
   - **5 esp32s3_testbench**;
   - **6 esp32s3_brain**: envs `esp32s3_brain`, `esp32s3_brain_web`, `esp32s3_brain_s1practice`.
3. **COM ports:** PlatformIO finds them automatically. With both boards on USB, pick the port in the bottom bar, or un-comment `upload_port = COMx` in that project's `platformio.ini`. Port numbers differ per PC, so don't commit them.
4. **Wi-Fi upload (OTA):**
   1. Join the PC to **GuardianBot-brain** (or **GuardianBot-test** for the test bench), password `aprobotix26`.
   2. Use the `*_ota` env.
   3. On the first upload, Windows asks about the firewall: allow **Python** on **private** networks. Without that, every Wi-Fi upload times out.

**E. Nothing on the robot needs redoing.** The calibration lives on the robot, not on the PC:

| Where | What |
|---|---|
| Mega EEPROM | 0 = 0x5A, 1 = direction bits **0x2F**, 2–3 = **ENC_CPR 613** |
| S3 flash, prefs namespace `gb` | `cpr` 613, white balance `wF` / `wX`, camera gain `cg`, ToF offsets `tofo`, claw `grip`, lens, motion `acc` / `brk` / `tacc` / `tw` |
| Firmware defaults (in git) | KFF 0.15, KP 0.35, KI 4.0, PWM_MIN 30, VBAT_CAL 0.786, claw grip 0–55° / lift 0–40°, tilt 60–90° |

- **If the S3 flash is ever fully erased** ("Erase Flash"), only the prefs are lost:
  1. On the test bench, set ENC_CPR 613 (Tests → 6, or Calibrate).
  2. Redo the white balance and ToF offsets.
  3. Press Motion defaults on the brain web page.
- **If the Mega EEPROM is lost:** test bench → Tests → Wheel directions, and Gyro → Flip gyro sign, so the bits read 0x2F again; then send the CPR again.

**F. For Claude on the new computer:**
- The repo path changes (it was `D:\PeraBots\PeraBots_UC`). Nothing in the repo depends on it.
- **Staging folder:** `Claude outputs/` in the repo root is ignored by git. It's re-created when needed.
- **Writing into the checkout:**
  - The device shell can't delete files until the user allows it, and git needs that for its lock files. Ask once with the delete-permission tool.
  - `git status` / `git commit` can be very slow on the Windows mount. Stage with `git hash-object -w` + `git update-index --cacheinfo`, and commit with `git write-tree` + `git commit-tree` + `git update-ref`. Strip CR before hashing (`tr -d '\r'`), because the index stores LF.
- **Compile check:** `firmware/hostcheck/check.sh` must pass before every firmware commit. Copy only the source files to a temp folder, strip CR, and run it; a full copy of `.pio` is huge. For the brain, also check PlatformIO's `.ino → .cpp` prototype conversion. A function defined before the custom types breaks the real build; use a macro.

## 1. Start with the knowledge graph

There's a graphify knowledge graph of `Phase 02 - Final Round/` in **`Phase 02 - Final Round/graphify-out/`**:

- **`GRAPH_REPORT.md`**: read this first. It covers the communities, the most-connected parts ("god nodes") and the surprising links. Use it before searching through raw files.
- `graph.json`: the graph itself. Query it with `pip install graphifyy`, then run from `Phase 02 - Final Round/`:
  ```
  graphify query "how does the deck generator check pins against pins.h"
  graphify explain "perf_deck_v46.py"
  graphify path "pins.h" "breadboard_v46.py"
  ```
- `graph.html`: the interactive view, opened in a browser. The graph has about 2000 nodes (1977 nodes, 3739 edges, 143 communities on 8 Dec 2026).

**What the graph covers:** the code (Python, C/C++ headers, `.c`) and the Markdown headings. It has **no LLM semantic layer**: it was built with `graphify update`, so it didn't read PDFs or images. It skips `.ino` sketches, Webots `.proto` / `.wbt` files and the archived `versions/` folder (see `.graphifyignore`). For those, open the files themselves.

**Keep it fresh:** after you change code, run `graphify update .` in `Phase 02 - Final Round/`. It takes about 20 s on the new Windows PC (`pip install graphifyy`; Python 3.14 works). Commit `graphify-out/` (the `cache/` folder is ignored). `GRAPH_REPORT.md` names the commit it was built from. Last rebuilt 8 Dec 2026 from `ca12e5b`.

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
  - **9 Dec 2026:** the SIL brain also runs on the Windows PC: `sh firmware/sil/build_sil.sh`, then `python simulation/tools/sil_s1.py normal mid` (Section 1, headless, about 1 min per run; see the Section 1 guide). Results: test log, "SIMULATION" entry of 9 Dec.

## 2b. Hardware testing (8 Dec 2026)

- **The real robot is running:**
  - test bench v4.6;
  - `mega_body` v4.6;
  - the brain's Section 1 with the real walls: it finished in **83.6 s** (0 no-path spins) and **101.4 s** (12 spins near the exit).
- **Team rule:** every test, error and change goes into **`docs/GuardianBot_v4.6_hw_test_log.md`** (newest first). The related guide is updated, and both are committed together.
- Guides:
  - `docs/GuardianBot_v4.6_section1_guide.md`: Section 1 algorithm, web page, Wi-Fi upload, motion sliders;
  - `docs/GuardianBot_v4.6_testbench_guide.md`;
  - `docs/GuardianBot_v4.6_test_guide.md`;
  - `docs/GuardianBot_v4.6_S1_practice.md`.
- **Firmware on the robot now:**
  - Mega: `mega_body`.
  - S3: `esp32s3_brain_web`, the competition brain plus Wi-Fi web page and OTA, for testing only. Use `esp32s3_brain` for competition (rule 4.2: no Wi-Fi).
- Calibration: see section 0E.

## 3. Git

- **8 Dec 2026, new PC:** `main` already has all of `feature/v4.6-hw-test` (same changes, rebased: `628cc15`, `6e930fe`, `c342ffd`, `ca12e5b`). Branch from `main` from now on. Current branch: `docs/graphify-and-pdf-refresh` (graph rebuilt, guide PDFs regenerated).
- **Old working branch: `feature/v4.6-hw-test`.** It held everything since `main`'s last push:
  - `3443019` v4.6c;
  - `0f737fb` firmware v4.6c–e;
  - `b19cb90` docs;
  - the new-computer handoff commit.

  Push it, then merge into `main` when the team is happy.
- Claude's Cowork VM **can't push** (GitHub 403). Claude commits; the user pushes from their own terminal.
- Commits use the user's identity, `AdithyaWijewickrama <adithyawi3@gmail.com>`, with **no Claude co-author line** (the user's rule). Work on a branch, not straight on `main`.
- Use `git -c core.autocrlf=true …` on the VM. Line-ending-only differences are harmless.
- Leave `simulation/worlds/.perabots_arena.wbproj` out of commits; Webots rewrites it.
- `_to_delete/` and `Claude outputs/` are ignored.

## 4. Open questions / waiting on the team

1. **The friend's swinging gripper** (gearbox + SG90, an SG90 to swing it, B parts): only partly measured, not designed. Known: box 85.7 × 17.5 × 25.4 mm (38.1 wide with servo), arm shafts 47.6 mm apart and 3 mm thick, rail 4.76 mm thick sitting 2.4 mm outside the box. Still needed: how far the shafts stick out (I assumed 8 mm).
2. **Which round hand deck is the top?** The final-cut sonar slots were put on the deck without the base rod holes. The user then called that one the mid deck. If so, move the slots to the other deck.
3. **A newer `Latest Cut.dxf`** came in on 3 Dec. Its deck with the rod holes now has a flat edge and 21 holes. Confirm it's final, then redo `final_cut`.
4. **QTR position:** it's at x 45 because the ball caster sits at x 60. Ask whether to swap them (QTR to about x 56, caster to about x 38). That needs `LINE_X` and the line-following gains retuned.
5. **The hand base has no claw holes:** rods at (10, ±17.8) and the lift-holder slots. Add them if the claw is used.
6. **Camera:** calibrate `LENS_HFOV` and `TILT_DEG_MAZE` on the test bench. Mount it facing straight ahead within 2°; up to ±10 mm off-centre is fine.
7. `CLAUDE.md` has the older background (v4.5 parts). Its "8 Dec 2026: firmware v4.6 changes" section and this file are current.

## 5. Next steps on the robot

1. **New slider values:** upload `esp32s3_brain_web` (USB, or `esp32s3_brain_web_ota`) and press **Motion defaults** on the web page. Check that the wheels no longer slip (acceleration 0.6, braking 0.9 m/s², turn spin-up 5 rad/s²).
2. **Spins near the exit:** send a map screenshot taken during a spin, plus the log. That shows whether the obstacles are real boxes or false readings.
3. **Floor white balance:** redo the TCS3200 white capture on the white floor (it read 15/15/17).
4. **Black boxes:** check on the Sensors tab that each ToF sees a black box at 20 cm.
5. **Sections 2 and 3** on the real robot: not tested yet.
6. **Done 8 Dec 2026 (new PC):** the test bench and electronics guide PDFs were rebuilt from their `.md` (the test bench PDF now has the Wi-Fi upload section), and `graphify update` was run after the v4.6c–e changes.
   - To rebuild a guide PDF after editing its `.md`: `python docs/make_guide_pdf.py docs/X.md docs/X.pdf` (needs `pip install markdown` and Microsoft Edge).
