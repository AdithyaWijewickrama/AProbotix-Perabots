# GuardianBot v4.6 – Section 1 with the real walls (web test build)

How Section 1 works on the brain, how to run and watch it from the web page, and how to tune it. For practice on the carpet without walls see [GuardianBot_v4.6_S1_practice.md](GuardianBot_v4.6_S1_practice.md). Test results and every change are in [GuardianBot_v4.6_hw_test_log.md](GuardianBot_v4.6_hw_test_log.md).

## Builds (`firmware/esp32s3_brain/platformio.ini`)

| Env | What it is | Upload |
|---|---|---|
| `esp32s3_brain` | competition: no Wi-Fi | USB |
| `esp32s3_brain_web` | competition brain + Wi-Fi `GuardianBot-brain` + web page. **Team decision 10 Dec: also used in the competition** (Wi-Fi for the 30–40 min calibration time; confirm rule 4.2 with the organisers). v4.6t: LIGHT page during runs (no map / beams / path, only new log lines, poll 1 s; map shown when the run ends; "slowest page request" shows the web load) | USB |
| `esp32s3_brain_web_ota` | the same, uploaded over Wi-Fi | Wi-Fi |
| `esp32s3_brain_web_ota_home` | the same, while the robot is on the home Wi-Fi (v4.6f) | Wi-Fi |
| `esp32s3_brain_s1practice` / `_ota` | carpet practice (no walls) + web page | USB / Wi-Fi |

**Home Wi-Fi (v4.6f, web builds only):**
- Copy `firmware/esp32s3_brain/wifi_secrets.example.h` to `wifi_secrets.h` (same folder) and type the home Wi-Fi name and password. Git ignores this file: never commit it.
- At boot the robot joins the home Wi-Fi. The OLED shows `WIFI home` and the IP for a moment, and the log shows `page http://<IP>`. On 9 Dec it was **http://192.168.1.24**. `guardianbot-brain.local` did not work on the team PC: use the IP.
- No home Wi-Fi within 10 s (or no `wifi_secrets.h`) → its own network `GuardianBot-brain`, http://192.168.4.1, as below.
- 11 Dec: on home Wi-Fi the robot no longer runs `GuardianBot-brain` at the same time (STA only, like the test bench), and the camera task rests 10 ms after each frame in web builds. Both together stalled the Wi-Fi on the robot (pings fine, page requests hung). See the hw test log.
- Why: the PC has one Wi-Fi card, so joining `GuardianBot-brain` takes the PC off the internet.

**Wi-Fi upload:**
- **When it works:** only while the S3 already runs a web build.
- **Steps:**
  1. Join the PC to Wi-Fi **GuardianBot-brain** (password `aprobotix26`).
  2. Pick the `_ota` env and Upload. It takes about 20–40 s.
- **First time:** allow Python through the Windows firewall (private networks).
- **Refusals:** the robot refuses an upload during a run. When one starts, it brakes and shows `OTA UPDATE`.
- **Still needs USB:**
  - switching between brain and test bench;
  - after the competition build;
  - the Mega.

## Running it

1. Battery on, PWR in. Open the page: on the home Wi-Fi at the robot's IP (see above), or join **GuardianBot-brain** and open **http://192.168.4.1**.
2. **Place the robot on START:**
   - centre 12.5 cm from the right wall and 12.5 cm from the near wall;
   - facing away from the near wall.
3. Press **Start Section 1**, or K1 on the robot. Keep it still for 1.4 s while it zeroes the gyro.
4. **STOP** (or the space bar) brakes at once and restarts the brain, which clears the map.
5. **After the run**, copy the **Brain log**. If it spun or stalled, take a **screenshot of the map** too.

**The map:**

| Colour | Meaning |
|---|---|
| grey | arena walls (from the rulebook) |
| orange | obstacles the robot has sensed |
| blue | planned path |
| thin lines | sensor beams (red end = a hit) |
| green | exit gap |

- Orange where there is nothing means a sensor gives false readings.
- A box that never turns orange means its sensor doesn't see it. Black boxes reflect little IR.

## Motion settings (web page, saved on the robot)

| Slider | Default | Lower it if… |
|---|---|---|
| Cruise speed | 0.30 m/s (practice 0.20) | it hits boxes or overshoots legs |
| Acceleration | 0.6 m/s² | the wheels slip when it starts moving |
| Braking | 0.9 m/s² | it slides when it stops (planned stops use 0.8 × this) |
| Turn spin-up | 5 rad/s² | it slips as a turn starts |
| Turn speed | 1.6 rad/s | it overshoots or wobbles at the end of a turn |

**9 Dec 2026:** with 5.0 / 1.6 the first 45° turn overshot by about 52°, and lowering only the turn speed to 1.0 did not stop it (the wheels kicked to about 250°/s). The kick comes from the Mega's wheel speed loop, not these sliders. The robot is left at turn spin-up **1.5** and turn speed **0.6** until that is fixed. Details in the test log.

**v4.6g (9 Dec 2026, brain only): turns used old Mega data.** The Mega sends its data every 20 ms, and the brain took one message per step. Every slow step (web page request, log, planning) left messages waiting, so the brain steered on yaw up to ~0.24 s old for the rest of the run. The brain now always uses the newest message. To find out if this fixes the overshoot, turn it off and on with the web page switch and compare.

**Tested 9 Dec (late night), 11.79 V:** 25 turns, old way and new way. Every turn stopped within 3.1° of the target (peak rate up to 142°/s at 5.0 / 1.6). The 9 Dec overshoot did not come back in either mode. Leg 1 held 135–140°. The robot stays at 1.5 / 0.6. Repeat 5.0 / 1.6 with a low battery (~10.8 V) before raising them. Numbers in the test log.

### Test turns (web page, v4.6g)
- **Test turn on the spot:** −90° / −45° / +45° / +90° buttons in the Run card. They work only while no section is running. Put the robot on the floor first: in the air the gyro sees no turn and it spins until the 12 s safety stop (press STOP).
- **Turn report:** after every turn (test turns and Section 1 turns) the log shows one line:
  `turn +90 deg [1.5/0.60 new]: peak 45 deg/s, past 0.8 deg, end +0.3 deg, 2.10 s`
  `  data age max 0 ms, skipped 3, peak PWM L -80 R 85`
  (two lines from the build after 9 Dec late night; the first robot build printed one long line, cut off in the web log)
  - *past target*: how far it went beyond the target (the overshoot). *end*: error when it stopped.
  - *data age max*: how old the Mega data got (only grows in the old way). *skipped*: old messages thrown away (new way).
  - *peak PWM*: the biggest wheel PWM. Far above ~45 on a slow spin means the Mega's wheel loop kicked (wheel stuck, then KI builds up).
- **Switch "use the newest Mega data":** ticked = the fix (default at every boot). Unticked = the old way, for before/after tests only. Not saved.

- **When they apply:** at once, even during a run.
- **Saved as:** S3 prefs `acc`, `brk`, `tacc`, `tw`.
- **Reset:** **Motion defaults** puts them back.
- **In the log:** each change appears as `motion saved: …`, and the values in use are logged at boot.

## How the algorithm works

It is **mapping plus path planning on a grid**, not wall following. The robot doesn't know the box layout. It plans with what it has seen and re-plans after every move.

1. **Start:**
   - zero the gyro;
   - at START use the right ToF pair for heading corrections up to about 20° when the right and rear ranges place the robot within 6 cm of the mark. Without that corner confirmation, the side-pair fallback accepts corrections up to 4°.
   - get the start position from the wall distances (`start walls: …` in the log). It's used only if within 6 cm of START; otherwise the mark is used.
2. **Map:**
   - Section 1 is a grid of 2 cm cells, 122 × 68.
   - Arena walls and the exit gap (10–34 cm from the left in the far wall) are drawn in at the start.
   - **Sensed obstacles:**
     - A ToF hit counts up to **45 cm**, a sonar hit up to **25 cm**.
     - A cell becomes an obstacle after **2 hits**.
     - A ToF beam that reaches past a marked cell wears it down (removed after 4 such beams), so false obstacles disappear when the robot looks at the gap.
     - Arena walls are never removed.
   - Each cell also stores its distance to the nearest obstacle.
3. **Path (A\*)** to a point just past the exit gap. The cost of a cell depends on its distance to the nearest obstacle:

   | Distance | Treatment |
   |---|---|
   | < 8.6 cm (`R_HARD`) | blocked (the body would hit) |
   | 8.6–9.6 cm (`R_INF`) | ×25, only if there is no other way |
   | 9.6–14 cm (`R_SOFT`) | slightly more, so paths keep to the middle of gaps |

   - If there's no path, it retries with 7.8 cm.
   - Cells within 10 cm of where it stands are always allowed, so it can leave a tight spot.
4. **Legs:**
   - The path is cut into straight legs at one of 8 headings (45° steps). It takes the longest straight piece that stays clear; if none fits, a short step along the path.
   - Log line: `S1 leg N: at x y, turn to H deg, drive D mm (path P cells)`.
5. **Drive:**
   - Turn on the spot with the gyro.
   - Drive straight with a speed profile: speed up, cruise, slow down to stop at the end of the leg.
   - While driving it keeps mapping.
   - It stops early only if the rest of the leg is really blocked or the front reads < 3.5 cm.
   - Then it plans again from where it is.
6. **Unstuck:**
   - **No path:**
     1. back off 6 cm if the back is clear;
     2. turn 90° to look around;
     3. if it keeps failing, forget sensed obstacles within 35 cm, then 80 cm, then all of them.
   - **3 legs with < 1 cm movement:** back up about 8 cm.
   - **Stuck check while driving (v4.6i–o):** every 5 cm of wheel travel (10 cm for ranges over 60 cm), the front ToF (or the back ToF) must have changed by the distance driven. v4.6o: one window keeps one sensor. After a STUCK, v4.6o fits the walls, marks the spot ahead as a blocker that "forget" keeps, and backs off 6 cm. v4.6q: a front reading over 40 cm needs a second opinion. If the back ToF grew with the wheels, the robot is moving and it is not a STUCK (log: "not stuck"). With no back reading it needs two windows. v4.6p: the 80 cm / whole-map "no way out" forget also clears the blocker marks.
7. **Finish (v4.6t, 11 Dec):** the grid route ends at the approach point (x 22 cm, 12 cm before the divider). Then up to 3 tries:
   1. turn to +Y (a timed-out turn that ends within 2° is accepted);
   2. **west-wall fix:** the left ToF pair reads the arena's west wall (about 15 cm away) and sets x. Both sensors must agree within 2 cm and the fix must be under 8 cm (else a box is in the way and it is skipped). Log: `S1 opening: west wall puts x at …`;
   3. if x is more than 2 cm off the gap line, turn to ±X, drive across, turn back (`S1 opening: shifting … mm`);
   4. enter at up to 0.10 m/s. Inside the chamber it steers on the side ToFs. Front ToF / sonar < 5 cm or a diagonal ≤ 3.7 cm = blocked;
   5. **check:** both side ToFs see the chamber walls with the right width and the offset is ≤ 2 cm → done (`S1 opening centred: lateral … try N`). The measured offset becomes the x handed to Section 2.
   - Blocked or off centre: back out to the approach point (x set from the chamber walls if they were measured) and try again.
   - Third try, in the chamber with at least one wall measured but more than 2 cm off: accepted (`S1 opening accepted off centre`), because Section 2 centres on the maze walls.
   - Only blocked on all 3 tries, or no chamber wall seen: `S1 opening alignment not confirmed after 3 tries`, OLED `SECTION 1 STOPPED`.
   - Log at the end: `SECTION 1 finished: time, legs, no-path spins, end x y`.

**Position:**
- Wheel encoders plus the gyro.
- Side or front ToF readings at an arena wall nudge x or y towards the known wall, but only while the robot faces a main direction (within 3°).

**Why the route bends:** early on the map is nearly empty, so the first leg heads straight for the exit. Each box it sees makes some routes impossible. When the short way is fully closed, A\* takes the long way round on its own. Example: in the 21:48 run, leg 5 turned down at (1.59, 1.00) and the path count went up from 80 to 90 cells.

## Reading the log / what goes wrong

| Log / behaviour | Meaning | What to do |
|---|---|---|
| `start walls:` distances far from 50–60 mm (right, back) | a side or back ToF offset is wrong | test bench → Calibrate → ToF offsets |
| `start pose` far from 2.32 0.13 | placed off the mark, or ToF wrong | place it exactly; check the line above |
| many `no path … turning 90 deg` at one place | the map has no gap ≥ about 19 cm there (v4.6h: 85 mm body; the squeeze fallback tries down to about 17.6 cm) | map screenshot: false orange = sensor noise; real boxes = the gap is too narrow |
| robot drives into a box | that box was never seen (orange missing) | check that sensor on the Sensors tab with the box at 20 cm |
| wheels slip | acceleration or braking too high | lower the slider (see Motion settings) |
| turns overshoot or wobble | turn speed too high, or the old-data bug (v4.6g fix) | check the `turn …` report line; lower Turn speed |
| `S1: STUCK at …` (v4.6i) | the wheels turned but the front range did not change: pushing a box or slipping | normal recovery (position put back, back off, replan); many of them at one place = a box the sensors miss |
| `S1: STUCK refit: walls fit … better` (v4.6o) | after a STUCK the walls fitted another pose clearly better (3+ matches): the position is moved there and the box map cleared | fine once; if it happens often, check for false STUCK lines (v4.6o is tested in simulation only) |
| `turn slipped: …` (v4.6j) | during a turn the wheels said the centre moved more than a pivot allows: one wheel slipped (pinned against a box) | position put back to the turn start; many of them = the robot rubs boxes while turning |
| `S1 exit check: ToF do NOT fit the walls …` (v4.6i) | the robot thought it was at the gap but the walls say otherwise: it was lost | it moves its position to the best wall fit and keeps going; check for slipping / stuck spots before that. v4.6o: it moves only for 3+ matches and more than 12 cm, and never when the robot is already inside the gap passage. v4.6s: also not in the last 15 cm before the gap when no reading is impossible (run 6: a correct pose at the gap mouth was moved 12 cm back) |
| `S1 opening: west wall puts x at A (odometry B)` (v4.6t) | x fix before entering the gap | a few mm is normal; several cm = odometry drifted in the field (write it down) |
| `S1 opening approach N blocked or timed out` (v4.6t) | the nose or a diagonal came within 4–5 cm of the divider | it backs out and tries again; on every try = x is wrong and the west-wall fix was refused (box next to the west wall, or left ToF offsets) |
| `S1 opening try N not centred … (both walls / one wall / no walls …)` (v4.6t) | in the chamber but more than 2 cm off, or no side wall seen | it backs out and re-enters on the measured line; "no walls" every time = check the LF / RF ToFs |
| `S1 opening accepted off centre` (v4.6t) | third try still more than 2 cm off | the run goes on into Section 2; measure the real offset and report it |
| `link lost - waiting for the Mega` | Mega reset or cable | check the Mega power and the Serial2 link |

## Simulation of Section 1 with the real brain (SIL, 9 Dec 2026)

The brain code runs on the PC and drives the Webots robot; `mega_sil` plays the Mega. Nothing is flashed.

1. Build (Git Bash, Windows or Linux): `sh firmware/sil/build_sil.sh`. On Windows it uses Webots' MinGW g++ (`C:\Program Files\Webots`).
   - For the real robot's motion: `SIL_OUT=brain_sil_robot sh firmware/sil/build_sil.sh -DSIL_ROBOT`.
2. Run: `python simulation/tools/sil_s1.py normal mid mid_tight`.
   - Each run is about 1 min, headless. It prints time, legs, no-path spins, STUCK and exit-check counts, and the brain's end pose against the true (Webots) end pose.
   - Options:
     - `--asbuilt`: the team's measured robot, 85 mm body;
     - `--robot`: real motion settings;
     - `--brain <exe>`: another brain build;
     - `--suffix _x`: name the run.
   - Layouts are listed in the script. The `low_*` layouts are artificial blockers for testing the checks, not part of the arena.
   - `seed17`: 17 boxes of 10 cm in a seeded spread (no team layout recorded): >= 30 cm apart, START area and exit approach clear.
3. Map check: `python simulation/tools/sil_map.py <tag> <layout>` compares the brain's map with the true boxes (found / missed, how far the blocked cells sit from the box outline, ghost cells) and writes `sil_runs/<tag>_map.svg`.
4. Look at a run: `python simulation/tools/sil_drift.py <tag>` lists where the error grew, with the log lines. The logs and pose traces are in `simulation/controllers/mega_sil/sil_runs/`.

Results and what they showed: test log, 9 Dec 2026 (night) – SIMULATION.

**Results so far:** see the test log.
- 8 Dec, 21:48: Section 1 finished in 83.6 s and 101.4 s.
- 9 Dec (free floor, no arena): first leg drives straight and stops as planned; turns on the spot overshoot (see Motion settings).
- 9 Dec (late night): turns within 3.1° of the target at 1.5 / 0.6 and 5.0 / 1.6 (battery 11.79 V).
- 9 Dec (late night), v4.6g, 1.5 / 0.6: Section 1 in **89.1 s**, 22 legs, 0 no-path spins; all 21 turns within 2.7° of the target.
- 9 Dec (late night), v4.6h (85 mm body clearance), Mega build 50: Section 1 in **100.0 s**, 23 legs, 1 no-path spin; went round the box it had hit.
- Open: the turn kick at low battery.
