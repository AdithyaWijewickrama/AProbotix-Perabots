# GuardianBot – competition day checklist (Sat 12 Dec 2026)

PeraBots 2026 university final. Print this or keep it open at the bench.

**Sources used.** Rules: `docs/PeraBots2026_University_Final_Round_Rulebook.pdf` (text in `docs/rulebook_extracted.txt`); "§" numbers below are the rulebook's sections.
Agenda: the Field Kit page (`firmware/tools/fieldkit/index.html`, Practice tab) and the team. Robot steps: firmware code, `docs/GuardianBot_v4.6_hw_test_log.md`, test guide §8.

**Not in the repo:** the original PeraBots 2026 University Category rulebook (the one from the online round). §8.1 says its general rules still apply. Neither the repo nor the final rulebook gives exact time slots. Times here: DO2 practice from 7:00 (Field Kit page), DO1 competition 8:30 (team). Follow what the organisers announce on the day (§8.2).

---

## A. Rules that matter for our robot

| Rule | What it means for us | § |
|---|---|---|
| Size max **20 × 20 × 20 cm**, all parts firmly fixed | **We fit.** Measured 9 Dec (`hardware/as_built/README.md`, `as_built_3d.png`, `as_built_views.png`): decks are ~150 mm circles, wheel edges 147 mm, top deck 128.7 mm, tilt-servo axis **172.1 mm** (the highest measured point). In the side view the camera board's top edge sits at about 176 mm. The tilt servo's body above its axis was not measured: a quick ruler check of the tallest point is enough (it must be under 200 mm). | 4.1, 8.3 |
| **Fully autonomous.** No remote control, no external transmitting or receiving equipment | Run the **competition image** `esp32s3_brain` (Wi-Fi off). Do **not** compete with `esp32s3_brain_web` or the test bench. Laptop and phone stay away from the robot during attempts. | 4.2, 7.2 |
| After the start, **no touching, guiding or repositioning** unless an official says so | Press the key on the judge's signal, then hands off. | 4.2, 5.7, 7.2 |
| Robot stays **still until the judges signal** the start | Place it, wait, press K1/K2/K3 only on the signal. | 5.5 |
| Practice slot **30–40 min**. A late team loses that time. | Be at the practice arena before 7:00. | 5.1 |
| Practice arena: same floor, **different layout** of walls, boxes and tiles | Use practice to check the camera colours, sensors and calibration, not to learn a route. | 5.1 |
| In practice you may change hardware and code and calibrate | **Last chance to flash.** | 5.1 |
| **At the end of practice you hand the robot over** to the organisers. They keep it until your slot. | Flash the competition image and check it **before** handover. The robot must be fully assembled. | 5.2 |
| **2-minute final calibration** at the official arena, separate from the 15 minutes | You may **replace or reconnect the battery** and press the robot's **calibration button** (our **K4**). | 5.3 |
| In those 2 minutes: **no** hardware changes, part swaps (except the battery), **uploads**, code changes or physical adjustments | No laptop work at DO1. | 5.3 |
| **15 min total, max 3 attempts**; every attempt must start inside the 15 min | The 15 min starts at the judges' first start signal. An attempt still running at 15:00 may finish. The time is not extended for failed attempts. | 5.4 |
| Restart after a stop: the next attempt may start at the **next incomplete trial**. The **judges** choose the position. | Do not pick the start spot yourselves. After a full successful run, the next attempt starts at the beginning. | 5.5 |
| Attempt stopped if the robot is **stuck, looping or making no progress for 15 s**, or the judges stop it | Each stop uses one of the 3 attempts. | 5.6 |
| Collisions: any touch of a Section 1 cube counts. Maze walls and board pieces cost marks. | Don't push, move or damage arena parts. | 6.1, 6.3, 7.3 |
| Deductions: wrong clues, wrong piece, wrong place, unnecessary movement, unauthorised help | Penalties can be deductions, a stopped attempt or disqualification. | 6.3, 7 |
| Score: the **best attempt** counts most; consistency may count too. Design and build marks are separate. | Keep the robot neat and tidy: the judges look at the build. | 6.2, 6.4 |
| Ties: full completion first, then progress, total time, fewer collisions, Section 3 result, fewer attempts | A clean finish beats a fast messy one. | 6.5 |
| Safety: no sharp, loose or unstable parts. No damage to the arena. | An unsafe robot can be stopped or disqualified. | 4.3, 7.4, 7.5 |
| Section joins can have a **~2 mm edge** | The robot must cross it alone. | 4.4 |
| Lighting in the venue may differ | Use our white-paper power-on and the K4 CAL (below). | 4.4 |
| Judges' decisions are final. Ask questions **before** your attempts. | | 7.6, 8.2 |

**Game facts (§3):** tiles are only in some dead ends, and blue ≠ green always. Majority colour: blue = cylinder, green = cube. The turns are counted on the **shortest path**; the turns inside the last exit cell do not count. The board numbering is the 3 × 3 magic square: 1 is the middle of the first row, 6 is on the robot's left, seen from the entrance. A **row** win is recommended (§3.3).

---

## B. Pack list

- [ ] Robot, assembled; screws and standoffs tight, nothing loose (§4.1, 4.3)
- [ ] 3S LiPo, **fully charged** (a full 3S battery reads 12.6 V), and the **spare**, charged. LiPo bag.
- [ ] Charger, multimeter (battery volts, 5.5 V servo buck)
- [ ] **University ID** for each member (Field Kit page)
- [ ] Laptop with PlatformIO (`D:\Programs\PlatformIO`) and this repo; charger
- [ ] USB-C cable for the S3, USB-B cable for the Mega
- [ ] **Several sheets of plain white A4** (camera power-on + K4 CAL)
- [ ] Small screwdrivers, spare screws and standoffs, insulation tape, cable ties, spare jumpers, a spare SG90
- [ ] Tape measure or ruler (size check)
- [ ] This checklist, printed

---

## C. Step by step

### C1. Before leaving

1. **Charge** the main battery and the spare to full.
2. **Decide which brain build to flash** (decision point):
   - The Section 2 camera-tile fixes are still being tested by the `s2-colour-fix` session. Its notes are in the hw test log, entry "11–12 Dec 2026 (night)":
     - fixes 1–4: tile pixel share, the standing fallback, neighbour tiles, wall centring;
     - run 4 hit walls; run 5 not recorded yet.
   - **If** that session has committed its fix **and** a run on the robot shows no wall hits and right tiles: use that commit.
   - **If not confirmed:** use the last committed image. Today that is `4b1582b`: exit reached in 280.8 s, but tile colours wrong after a normal power-on.
   - Build only from a **committed** state. In the repo run `git status`. If `firmware/esp32s3_brain/config.h` or `esp32s3_brain.ino` show `M`, someone's edits are not committed: ask before you flash.
3. Do **not** reflash the Mega. `mega_body` stays as it is.
4. Pack (list B).

### C2. DO2 – practice (from 7:00, 30–40 min)

Arrive early: late arrival = less time (§5.1). One person watches the clock.

| Time in slot | Do |
|---|---|
| 0–3 min | Battery on (**with white paper in front of the camera**, see the Camera box below). The OLED must show `READY 1:GO 3:S3 4:CAL` and `cam ok ToF ok`. **Wheels in the air** for the first drive after any flash. |
| 3–8 min | **K4 CAL** on the practice floor: white paper **under** the robot and **in front of** the camera. 3 beeps + `CAL: TCS REJECTED` = not white enough: try again. Check the camera colours on the web image (Field Kit Live): a wall must not look cyan, the floor must not look blue. |
| 8–20 min | Short runs. Use the **web image** if it is on the robot, keep Field Kit polling light. Section 1 from START (K1). A Section 2 maze run from the entrance throat (K2). Note any false tiles or wall hits. |
| 20–28 min | **Flash the competition image** `esp32s3_brain` (USB steps below). Check there is **no `GuardianBot-brain` Wi-Fi network** on a phone. |
| 28–end | Power-cycle **with white paper** in front, K4 CAL, then one K1 or K2 run on the competition image. Robot fully assembled. Battery charged or swapped. **Hand over** (§5.2). |

**USB flash of the competition image** (laptop):
1. Close every serial monitor, including the Field Kit and the VS Code monitor.
2. Robot battery on, S3 on USB-C.
3. In PowerShell:
   ```powershell
   cd "D:\PeraBots\PeraBots_UC\Phase 02 - Final Round\firmware\esp32s3_brain"
   ```
   ```powershell
   $env:PLATFORMIO_OFFLINE=1; & "D:\Programs\PlatformIO\penv\Scripts\pio.exe" run -e esp32s3_brain -t upload
   ```
   Or use the Field Kit **Competition firmware** / **USB firmware** tabs.
4. If it says `No serial data received`: hold **BOOT**, tap **RST**, release **BOOT**, and upload again. The S3 shows as COM14 in boot mode and COM15 when it runs.
5. Unplug the USB. If the robot is still in download mode, tap RST.

### C3. Between practice and competition

The robot is with the organisers, so **nothing on the robot can be changed**.
- Charge the spare battery if there is time and a socket. Put fresh white paper in the box.
- Go over the keys, the Camera box and the "if X goes wrong" table (E) as a team.
- Agree who does what at DO1: one places and presses keys, one holds the paper, one keeps time and notes.
- Ask the officials any questions now (§8.2). For example: where exactly they place the robot for a Section 2 or Section 3 restart.

### C4. DO1 – competition (8:30): 2-minute final calibration

Allowed: the battery and the **K4** button. Nothing else (§5.3).

1. (0:00) Check that the robot is assembled. Battery: keep it if it was charged, or fit the fresh one.
2. (0:10) **Battery OFF.** Hold **white paper ~10 cm in front of the camera.**
3. (0:15) **Battery ON**; keep the paper there **5 s**, then remove it. Read the OLED: `cam ok ToF ok`.
4. (0:30) Paper **under** the robot and **in front of** the camera. Press **K4**. Wait for `CAL: white paper / under + in front` to finish. On 3 beeps: retry on whiter paper.
5. (1:00) **Do not power-cycle** after this. If you have to, repeat steps 2–4.
6. Tell the judges you are ready. You may skip the rest of the 2 minutes (§5.3).

### C5. During each attempt

- The officials place the robot (§5.5). Check the OLED shows `READY …` and `cam ok ToF ok`.
- On the judge's start signal, press the key, then **hands off**. The robot keeps still 1.4 s (gyro zero), then drives.

| Start where the judges place it | Key | Notes |
|---|---|---|
| START, Section 1 | **K1** | The robot takes its start pose from where it is placed: it must be exactly on the mark, square. It runs Sections 1 → 2 → 3. |
| Maze entrance, Section 2 | **K2** | Must be in the **entrance throat**, centred, facing in. Placed inside the first cell: it stops at once with `MAZE INCOMPLETE / Check start pose`. |
| Section 3 restart | **K3** | Uses the clues **saved in flash**: see the warning below. Refuses with `No restart clues` or `Invalid maze clues`. |

- **Section 1:** watch for cube touches; every touch is a collision.
- **Section 2:** it stands still up to ~1 s while the camera decides a cell. The judges stop it after 15 s with no progress (§5.6).
- **Section 3:** it lights blue or green for its side. It refuses to start on invalid clues (`SECTION 3 STOPPED / Invalid maze clues`).
- **Warning on K3:** the saved clues are from the **last maze run that gave 4 different numbers**, and that **can be a practice run**. Only press K3 when the robot finished Section 2 **in this session** with good clues. If unsure, take the Section 2 restart instead (if the judges allow it).

### C6. After an attempt / restart

1. The judges decide which trials are done and where the robot goes (§5.5). Do not move it until they say so.
2. Write down: the time, how far it got, the collisions, and the OLED message.
3. Watch the clock. The next attempt must **start** before 15:00 (§5.4).
4. **Don't power-cycle** between attempts unless you must. Every power-on needs the white-paper routine again. Swapping the battery outside the 2-minute window: ask the officials first (the rulebook only allows it in that window, §5.3).
5. Don't touch anything else on the robot (§5.3, 7.2).

---

## D. Keys and OLED (on the Mega keypad)

| Key | Does |
|---|---|
| K1 | Start (detects START or the maze entrance) |
| K2 | Start at the maze entrance (Section 2 alone) |
| K3 | Section 3 restart with the clues saved in flash |
| K4 | CAL: white-balances the floor TCS3200 **and** the camera (white paper under + in front) |

**Camera box.** The camera freezes its colour balance **~1.5 s after power-on** (`CAM_LOCK`). A power-on without white paper made walls read cyan and the floor blue (practice maze, 12 Dec: 9 "blue" tiles instead of 3). So it is **always**:
1. Paper in front.
2. Power on.
3. Wait 5 s.
4. K4 CAL.
5. No power-cycle after that.

**Safety** (`CLAUDE.md`):
- Motors and servos never from the Mega's 5 V; the servos run from the 5.5 V buck.
- Battery GND is joined to Mega GND.
- Unplug USB before rewiring.
- Wheels in the air for the first drive after any flash.
- Battery low cut: 10.2 V (3S).

---

## E. If X goes wrong

| Problem | Likely cause | Do |
|---|---|---|
| Upload: `No serial data received` | auto-reset failed, or a serial monitor is open | Close the monitors; hold BOOT, tap RST, release BOOT; upload again. |
| After flashing, the phone sees `GuardianBot-brain` Wi-Fi | web image still on the S3 | Reflash `esp32s3_brain` **before handover**. |
| OLED `cam --` | camera not running | Before handover: check the camera cable. At DO1: power-cycle (paper routine) and ask the officials. |
| OLED `ToF CHECK` | a ToF is not answering | Before handover: check the I2C / XSHUT wires. At DO1: power-cycle once. |
| False blue tiles, walls look cyan | power-on without white paper | Paper in front → power-cycle → 5 s → K4. |
| `CAL: TCS REJECTED` + 3 beeps | paper not white or not under the sensor | Plain white A4 flat under the robot; press K4 again. |
| `MAZE INCOMPLETE / Check start pose` at the K2 start | robot not in the entrance throat | Ask the officials to place it in the throat, centred and facing in. |
| `MAZE INCOMPLETE / Check route / tiles` | maze not finished | Note it. The next attempt restarts where the judges say. |
| `SECTION 1 STOPPED / Check maze opening` | could not enter the maze opening | Next attempt: the judges choose the start. |
| `SECTION 3 STOPPED / Invalid maze clues` | the clue numbers are not usable | Don't press K3 on old clues; take a Section 2 restart if offered. |
| `No restart clues` on K3 | nothing saved | Section 2 restart (K2). |
| Robot rubs the maze walls | wall centring (open fix 4) | Note it. Nothing can change after handover; decide the build before (C1). |
| `link lost - waiting for the Mega` at the start | seen at K2 starts last night; it recovered by itself | Wait a few seconds, hands off. |
| Robot stops near 10.2 V | low battery | Fresh battery (in the 2-min window, or ask the officials) → paper routine → K4. |
| Stuck or circling 15 s | — | The judges stop it (§5.6). Plan the next attempt inside the 15 min. |
