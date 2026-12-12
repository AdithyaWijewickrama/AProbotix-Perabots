# GuardianBot – competition day checklist (Sat 12 Dec 2026)

PeraBots 2026 university final. Print this or keep it open at the bench.

## 0. FIRMWARE – five competition images, most reliable first (updated 12 Dec ~09:40)

All are no-Wi-Fi competition builds with no practice wall. Folder `firmware/releases/2026-12-12/` on branch
`claude/competition-keys` (commit `6b47cc5`): images, `flash.ps1`, `SHA256SUMS.txt`, `README.md` with the evidence.

| # | Image | Proven | Keys (idle OLED) |
|---|---|---|---|
| 0 | `G4_0b1d8be_map30_floor` | **did Section 1 on the arena layout** (G3 + 30 cm box mapping) | `1GO 2FAST 3CAL 4STOP` |
| 0 | `A4_floor_qtr_slowstart` | on the robot ~10:15: floor sensor, no stuck check, shorter Section 1 loop, QTR on every Section 3 leg, slow Section 3 start (not run) | `1GO 2FAST 3CAL 4STOP` |
| 0 | `A2_032dca4_floor_combos` | = A + test key combos (on the robot ~09:55, not run) | `1GO 2FAST 3CAL 4STOP` |
| 1 | `G3_c2c1536_keys_floor` | full run went well (~09:00) | `1GO 2FAST 3CAL 4STOP` |
| 2 | `A_9dc08b5_floor_signals` | = G3 + LED / beep signals (not run yet) | `1GO 2FAST 3CAL 4STOP` |
| 3 | `G2_7bcb851_competition-final_floor` | Section 3 camera board look worked | `1:GO 2:MAZE 4:STOP` |
| 4 | `G1_1af045e_mission-complete_floor` | its code did MISSION COMPLETE 438.9 s | `1:GO 2:MAZE 4:STOP` |
| 5 | `B_9dc08b5_camera_UNTESTED` | Section 2 by camera, not run | `1GO 2FAST 3CAL 4STOP` |

**Flash one** (USB, battery on, serial monitors closed), PowerShell:
```powershell
cd "D:\PeraBots\PeraBots_UC\.claude\worktrees\keys\Phase 02 - Final Round\firmware\releases\2026-12-12"; .\flash.ps1 G3_c2c1536_keys_floor
```
Other image: change the folder name. `-Port COM15` if COM14 is not found. Cannot connect: hold BOOT, tap RST, release BOOT.

**Test combos (A2):** hold together, release to start: K1+K2 = Section 1 only · K2+K3 = Section 2 only (throat) ·
K1+K3 = Section 3 only (saved clues, robot in the exit cell) · K1+K2+K3 = self-check on the OLED.
**Keys 0 / 1 / 2 / 5 (A2, G3, A, B):** K1 full run · K2 full run FAST · K3 calibration (white paper under + in front) · K4 STOP.
**Keys 3 / 4 (G2, G1):** K1 go · K2 maze start (entrance throat) · K3 Section 3 restart (saved clues) · K4 STOP.

**Lights / beeps (A and B):** ready = white + 1 beep · K1 1 beep / K2 2 beeps · K3 yellow, then white + beep (red + 3 beeps =
rejected) · each tile = 3 blinks in its colour + beep · majority colour solid + 2 beeps · red blinking + 3 beeps = maze
incomplete or Section 3 stopped · MISSION COMPLETE = our colour blinking 8 s + 3 beeps · K4 = red.


**Sources used.** Rules: `docs/PeraBots2026_University_Final_Round_Rulebook.pdf` (text in `docs/rulebook_extracted.txt`); "§" numbers below are the rulebook's sections.
Agenda: the Field Kit page (`firmware/tools/fieldkit/index.html`, Practice tab) and the team. Robot steps: firmware code, `docs/GuardianBot_v4.6_hw_test_log.md`, test guide §8.

**Not in the repo:** the original PeraBots 2026 University Category rulebook (the one from the online round). §8.1 says its general rules still apply. Neither the repo nor the final rulebook gives exact time slots. Times here: DO2 practice from 7:00 (Field Kit page), DO1 competition 8:30 (team). Follow what the organisers announce on the day (§8.2).

---

## A. Rules that matter for our robot

| Rule | What it means for us | § |
|---|---|---|
| Size max **20 × 20 × 20 cm**, all parts firmly fixed | Measure the robot today with the claw, the camera tilt and the cables at their biggest. Our real size is not recorded in the repo. | 4.1, 8.3 |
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
| Lighting in the venue may differ | `7bcb851`: maze on the floor sensor (saved white balance); the Section 3 camera sets its own exposure and colour gains. | 4.4 |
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
- [ ] **Several sheets of plain white A4** (K3 calibration on G3 / A / B)
- [ ] Small screwdrivers, spare screws and standoffs, insulation tape, cable ties, spare jumpers, a spare SG90
- [ ] Tape measure or ruler (size check)
- [ ] This checklist, printed

---

## C. Step by step

### C1. Before leaving

1. **Charge** the main battery and the spare to full.
2. **Brain build: `competition-final-2026-12-12` (`7bcb851`), env `esp32s3_brain_floor_maze`.** No decision left.
   - Already on the robot since 12 Dec ~08:05. Reflash only if something else was flashed (USB steps in C2).
   - Do **not** use `esp32s3_brain_floor_team_maze`: it has a wall hard-coded for our practice maze (`PRACTICE_C4R1_WALL`).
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
   $env:PLATFORMIO_OFFLINE=1; & "D:\Programs\PlatformIO\penv\Scripts\pio.exe" run -e esp32s3_brain_floor_maze -t upload
   ```
   Check out the tag first (`git checkout competition-final-2026-12-12`). Faster, no build: write the saved image
   (S3 on COM14, from `D:\Programs\PlatformIO\packages\tool-esptoolpy`):
   ```powershell
   $env:PYTHONIOENCODING='utf-8'; & D:\Programs\PlatformIO\penv\Scripts\python.exe -m esptool --chip esp32s3 --port COM14 --baud 921600 write-flash 0x10000 "D:\PeraBots\PeraBots_UC\Phase 02 - Final Round\offline-build\competition-7bcb851\firmware.bin"
   ```
4. If it says `No serial data received`: hold **BOOT**, tap **RST**, release **BOOT**, and upload again. The S3 shows as COM14 in boot mode and COM15 when it runs.
5. Unplug the USB. If the robot is still in download mode, tap RST.

### C3. Between practice and competition

The robot is with the organisers, so **nothing on the robot can be changed**.
- Charge the spare battery if there is time and a socket. Put fresh white paper in the box.
- Go over the keys, the Camera box and the "if X goes wrong" table (E) as a team.
- Agree who does what at DO1: one places and presses keys, one holds the paper, one keeps time and notes.
- Ask the officials any questions now (§8.2). For example: where exactly they place the robot for a Section 2 or Section 3 restart.

### C4. DO1 – competition (8:30): 2-minute final calibration

Allowed: the battery and the calibration button (§5.3).

1. (0:00) Robot assembled, battery charged, the chosen image on it (section 0; check the idle OLED text).
2. (0:10) **Battery ON.** G3 / A / B: 1 beep + white flash, OLED `1GO 2FAST 3CAL 4STOP`.
3. (0:20) G3 / A / B: white A4 **under** the robot and **in front of** the camera, press **K3**. Done = `CAL done`
   (A / B: white + beep). `CAL: TCS REJECTED` + 3 beeps: move the paper, K3 again.
   G1 / G2 have no calibration key (K4 = STOP): nothing to do, the saved floor white balance is used.
4. Tell the judges you are ready (§5.3).

### C5. During each attempt

- The officials place the robot (§5.5). Check the idle OLED text matches the image you flashed (section 0).
- On the judge's start signal, press the key, then **hands off**. The robot keeps still 1.4 s (gyro zero), then drives.

| Start where the judges place it | G3 / A / B | G1 / G2 |
|---|---|---|
| START, Section 1 (exactly on the mark, square) | **K1** (K2 = fast) | **K1** |
| Maze entrance throat, centred, facing in | **K1** (K2 = fast): finds the entrance itself | **K2** |
| Section 3 restart | none: ask for a Section 2 start | **K3** (saved clues of the last good maze run) |

K2 FAST: cruise 0.30 m/s instead of 0.25, quicker starts and turns, same braking, maze legs still 0.18 m/s. Use K1 for a safe score.

- **Section 1:** watch for cube touches; every touch is a collision.
- **Section 2:** it drives into every possible dead end and reads it with the floor sensor; the S3 LED blinks blue/green 3x for each tile. Unreadable cell: backs 3 cm, retries once, then counts it as floor and goes on. The judges stop it after 15 s with no progress (§5.6).
- **Section 3 camera:** the OLED shows `CAM xB yG 9f` and the pieces for 2 s after the board look.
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

| Key | G3 / A / B (`1GO 2FAST 3CAL 4STOP`) | G1 / G2 (`1:GO 2:MAZE 4:STOP`) |
|---|---|---|
| K1 | full run, normal speed | go (START or maze entrance) |
| K2 | full run, FAST | start at the maze entrance |
| K3 | calibration (white paper under + in front) | Section 3 restart with the saved clues |
| K4 | STOP (zero wheels, restart) | STOP (zero wheels, restart) |

**Camera.** The Section 3 board look (G2, G3, A, B) and the Section 2 camera (B) set their own camera registers,
so the colour balance frozen at power-on does not matter.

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
