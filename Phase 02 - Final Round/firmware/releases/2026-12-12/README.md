# Competition firmware images – 12 Dec 2026

Every folder is a **no-Wi-Fi competition build** of the ESP32-S3 brain (rulebook 4.2), ready to flash over USB.
Checked: no Wi-Fi network name and no password inside any image. **No practice-maze wall** (`PRACTICE_C4R1_WALL` off).
Section 2 uses the **floor colour sensor** unless the folder says camera. The Mega (`mega_body`) is not changed.

| Folder | Commit · git tag | Keys (idle OLED) | Proven on the robot | Use |
|---|---|---|---|---|
| `G9_ebf6954_redpad_floor` | `ebf6954` (branch `claude/g7-g5-plus-a4`) | `1GO 2FAST 3CAL 4STOP` | **flashed by USB 12 Dec ~16:55**, not run yet | **G8 + maze entrance:** y set when the floor sensor leaves the red entrance pad, side-wall centring through the throat (team: it went into the maze and came back) |
| `G8_840ab53_nocam_s2_floor` | `840ab53` (branch `claude/g7-g5-plus-a4`) | `1GO 2FAST 3CAL 4STOP` | not run yet | **G7 + team fixes:** camera fully off in Section 2 (floor sensor only), no boundary rescan while exploring the maze (it turned and stood at walls already done), Section 3 skips the board look + ToF check when the four clues place all pieces |
| `G7_0647cc5_g5_a4_floor` | `0647cc5` (branch `claude/g7-g5-plus-a4`) | `1GO 2FAST 3CAL 4STOP` | **flashed by USB 12 Dec ~16:30**, not run yet | **G5 + A4 merged**: G5's Section 1 (boxes within 30 cm + camera box check) with A4's Section 3 on the QTR every leg + slow start, key combos, LED/beep, Section 1 stuck/slip code off. Team: G5 alone ran Sections 2 and 3 wrong |
| `A4_floor_qtr_slowstart` | this commit (env `esp32s3_brain_floor_maze`) | `1GO 2FAST 3CAL 4STOP` | **on the robot ~10:15**, not run yet | A3 + Section 3 follows the QTR on every leg along a tape line (start up to 12 cm beside it, offset kept through 0.25 s losses), slow approach 0.08 / 0.10 m/s, soft speed-up |
| `A3_floor_fixes` | built from the work before A4 (no own commit) | `1GO 2FAST 3CAL 4STOP` | not run | A2 + no Section 1 stuck check / refit, no turn-slip position reset, Section 1 forgets the map sooner (max 2 look-arounds), Section 3 gentle start |
| `C_camera_fast_UNTESTED` | A3 source + `FAST_DEFAULT` (env `esp32s3_brain_cam_fast`) | `1FAST 2NORM 3CAL 4STP` | flashed ~10:03; **team: it revisits maze sections** – do not use | camera in Section 2 and 3, K1 fast |
| `A2_032dca4_floor_combos` | `032dca4` | `1GO 2FAST 3CAL 4STOP` | not yet = A + key combos (on the robot ~09:55) | **newest**: test combos below |
| `A_9dc08b5_floor_signals` | `9dc08b5` · `release-2026-12-12-A-floor-B-camera` | `1GO 2FAST 3CAL 4STOP` | not yet = G3 + LED / beep signals only | **first choice**: flash, one K1 check, else G3 |
| `G3_c2c1536_keys_floor` | `c2c1536` · `good-c2c1536-keys-full-run` | `1GO 2FAST 3CAL 4STOP` | **yes** – full run "went well" (team, ~09:00) | last proven, same keys as A |
| `G2_7bcb851_competition-final_floor` | `7bcb851` · `competition-final-2026-12-12` | `1:GO 2:MAZE 4:STOP` | **yes** – Section 3 camera board look worked (team, ~08:15) | old keys (K3 = Section 3 restart) |
| `G1_1af045e_mission-complete_floor` | `1af045e` · `good-1af045e-mission-complete` | `1:GO 2:MAZE 4:STOP` | the same code (Wi-Fi practice build) did **MISSION COMPLETE 438.9 s**, Section 2 5/5 tiles; this no-Wi-Fi image itself not run | old keys; Section 3 camera falls back to the ToF check |
| `B_9dc08b5_camera_UNTESTED` | `9dc08b5` | `1GO 2FAST 3CAL 4STOP` | **no** | Section 2 by camera (+ floor sensor for unsure cells); only if the floor sensor fails |

**Test combos (A2 only; hold the keys together, release to start):** K1+K2 = Section 1 only (on START, stops at the
maze opening) · K2+K3 = Section 2 only (entrance throat, stops after the exit) · K1+K3 = Section 3 only (saved clues,
robot in the maze exit cell facing out) · K1+K2+K3 = self-check (OLED: ToFs seeing < 1.2 m, camera, saved clues).
Single keys act on release too.

**Keys.** A2 / A / B / G3: K1 = full run · K2 = full run FAST · K3 = calibration (white paper under + in front) · K4 = STOP.
G1 / G2: K1 = go · K2 = maze start (entrance throat) · K3 = Section 3 restart from saved clues · K4 = STOP.

## Flash (USB, about 30 s)

1. Close every serial monitor. Battery on, S3 on USB-C (COM14 in download mode, COM15 when running).
2. PowerShell in this folder: `.\flash.ps1 A_9dc08b5_floor_signals` (add `-Port COM15` if needed; `-Full` also writes
   bootloader + partitions for a blank S3). App-only keeps the saved calibration.
3. `Hash of data verified` = done. Cannot connect: hold **BOOT**, tap **RST**, release **BOOT**, run again.
4. Unplug USB, tap RST if the OLED stays dark. A / B / G3: 1 beep + white flash = ready.

Without the script (same as it does):
`python -m esptool --chip esp32s3 --port COM14 --baud 921600 write-flash 0x10000 <folder>\firmware.bin`
run from `D:\Programs\PlatformIO\packages\tool-esptoolpy` with `D:\Programs\PlatformIO\penv\Scripts\python.exe`.

Rebuild from source: check out the tag, then in `firmware/esp32s3_brain`
`pio run -e esp32s3_brain_floor_maze -t upload` (A, G2, G3) or `-e esp32s3_brain_cam_maze` (B).
G1's commit has no no-Wi-Fi env: use the `esp32s3_brain_floor_maze` env text of `9dc08b5` (`-DCAM_TILES=0 -DMAZE_CAMERA_ONLY=0`).
Check a file with `SHA256SUMS.txt`.

## What worked on the robot today (evidence: `docs/GuardianBot_v4.6_hw_test_log.md`, 12 Dec entries)

- **Section 1:** A* to the exit opening + west-wall x fix near the exit (s1 runs: opening reached 6 of 13, best 38.9 s);
  goal-first look-around + at most 2 open-direction escapes (G3 run: no loop).
- **Section 2 (floor sensor):** run 4 perfect – blue c2r3 c4r1 c7r4, green c5r3 c9r1, false c8r1 dropped, exit 332 s.
  Kept: near side-wall ToF readings (no wall hits since), false neighbour tiles dropped, stuck edges not openings
  (c7r4 counted), unreadable cell retried then skipped.
- **Section 3:** ToF board inspection, pick-up, placement (position 7, line 7-5-3), END (run 4); line following on the
  tape 81 % of drive steps; camera board look with its own camera registers + 9 views (G2: worked).
- **Not used (did not work):** camera look-ahead maze at 104° (false tiles), divider y-fix near the exit (stopped short),
  Wi-Fi builds with the camera board look on the robot (out of memory → restarts).
