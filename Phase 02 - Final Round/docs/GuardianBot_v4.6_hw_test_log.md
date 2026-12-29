# GuardianBot v4.6 – hardware test log

## 30 Dec 2026 - Section 3 run 4 (G9-live-1230-r7, K1+K3 right after the full run): MISSION COMPLETE in 76.0 s

- Files: `runs/2026-12-30-g9r7-s3-run3/` (the log also holds the end of the full run). Saved clues 2/3/5/4, green, position 8. No timeout, no stop, no restart.
- Line following 1149 of 1270 drive steps (90 %; r5 98 %, r6 93 %). **On the first leg after the maze exit the tape was missed, searched for and found 45 mm beside the believed line** (r6 run: 11 mm; r5: no search needed). So the believed position at the maze exit was about 4.5 cm off. Cost about 4 s. The start position in c9 r4 was not measured.
- Whether the cube stood on position 8 after the 50 deg release is not reported.
- White calibration after the run still 300/300/300.

## 30 Dec 2026 - full run 2 (G9-live-1230-r7, K1): Sections 1 and 2 right, Section 3 stopped at the clues

- Files: `runs/2026-12-30-g9r7-full2/`. No restart during the run.
- **Section 1:** done in 56.8 s, 18 legs, opening centred on try 1, 9 mm off, heading 90.6 deg.
- **Section 2:** exit in 185.1 s (r6 maze run: 248.9 s). Right 5, left 4, 17 steps = the real maze. 36 cells, 16 repeat entries (r6: 34). The opening c4 r4 - c4 r3 was trusted (674 open votes, 3 wall), no drive back.
- **Section 3: stopped with "Invalid maze clues" at 241.9 s.** All 36 cells read as floor, blue 0, green 0. White calibration was the default 300/300/300 just before the start, and with that every tile reads as floor. Which tiles were placed is not reported.
- **OPEN: K3 did not stick.** The team did K3 before this run, but no white values were saved. About 2.5 s before the first check the S3 had restarted with reason WATCHDOG (5); its last log line was "GuardianBot ready", nothing from a calibration. So either K3 did not run, or the restart hit during it. Cause not known. The same reason was seen once on 10 Dec (Section 1 run 1).
- No brown-out in this run, after the team's power work.

## 30 Dec 2026 - brain G9-live-1230-r7: no drive back to an opening that is already certain (uploaded; full run: next entry above)

- **Team: "when the robot visited all the cells why does this return to C4r3".** It was the r6 route check: the opening c4 r4 - c4 r3 lies on the counted route but was never driven through. It had 774 open votes against 2, so the check (about 64 s) was not needed.
- **Change 1:** an opening with 200 or more open votes and at most 2 % wall votes is trusted and not checked (log: `route opening .. is sure`). Weaker ones are still checked.
- **Change 2 (found in the longer PC test):** the check of a wall that blocks the way ignored readings over 80 cm, so a long corridor never counted as clear and the simulated robot gave up. Such readings count as clear now.
- **Change 3 (same test):** an opening the robot drove through stays open; later readings cannot turn it into a wall.
- PC test, 46 different simulated maze runs: right 5, left 4, 17 steps in all. In 2 runs at the largest, unrealistic sensor error the simulated robot also crossed a wall line (r6: 2 as well). With exact sensors the maze takes 164 s in simulation (r6: 224 s).
- Also passed: three offline regression variants, Section 3 tape test, host compile, simulator brain compile, both ESP32 builds.
- Uploaded the ESP32 application by Wi-Fi (192.168.1.32), SHA-256 38a3bc578978b6853159b96c0b05a1b209076b7f3679bbb26b5eb0cdc7eccc7e. Robot reports r7, 897 CPR, braking 0.50, Mega link up, clues 2/3/5/4 kept. Mega not touched.


## 30 Dec 2026 - full run (K1) and a Section 3 run on G9-live-1230-r6; BROWN-OUT again

- **Full run**, files `runs/2026-12-30-g9r6-full1/`: Section 1 done in 52.3 s (17 legs, opening centred on try 2, 7 mm off). One position error on the way: a wall fix moved x by -135 mm at the exit corner, the exit check found the robot lost and corrected it. The recording ends about 81 s into the run, in the maze: the S3 restarted, reason "power on / RST button". Whether someone pressed RST is not reported.
- In the maze it read GREEN at c1 r1 and c1 r2. White calibration was still the default (K3 not done). Whether green tiles were there is not reported.
- **Section 3 run (K1+K3)** after it, not recorded live, log saved from the robot before the upload: `runs/2026-12-30-g9r6-after-reset/`. MISSION COMPLETE in 73.8 s, 1171 of 1263 drive steps on the tape (93 %). One tape search on the first leg, tape found 11 mm beside the believed line. The 180 deg turn-back after the pickup is gone. First run with the 50 deg release; the team said "i ran everything and it was good" before the full run, the release itself is not described.
- **Before that Section 3 run the S3 had restarted from a BROWN-OUT (supply dipped).** Known open error E1; 13 saved logs show it. The battery reading is no help here: 11.79 V is the top of its scale.

## 30 Dec 2026 - maze run 2 (G9-live-1230-r6, K2+K3): right 5, left 4, 17 steps = the real maze

- Files: `runs/2026-12-30-g9r6-maze2/`. Exit reached in 248.9 s, all 36 cells visited, 34 repeat entries, no timeout.
- **c6 r3 - c7 r3 is now mapped as a wall, and the turn count matches the team's (right 5, left 4).** The r3 run had right 3, left 2. The edges east of c8 r1 and north and east of c8 r2, falsely open in the r3 run, are walls in this map too. Whether the c6 r3 - c7 r3 panel was moved between the runs is not reported.
- The robot was stopped at a closed edge 2 times (c8 r2 east and west); 4 times in the r3 run. So those two still looked open for a short time.
- Exploring took 184.5 s (r3 run: 212.4 s). **The route check then took about 64 s:** it drove back to c4 r4 to measure the opening to c4 r3, which already had 774 open votes against 2 (result: 3 clear, 0 blocked, open). FOUND, not fixed: the check should be skipped for an opening with evidence that strong.
- Blue 0, green 0. Red pad not seen again (0 readings), white calibration still the default 300/300/300: K3 not done. Saved clues still 2/3/5/4.
- Lowest free memory 10,688 B, no restart.

## 30 Dec 2026 - brain G9-live-1230-r6: wider release, missed-wall fix, no turn-back after the pickup (uploaded; maze run: next entry above; Section 3 not run yet)

- **Team after the r5 Section 3 run: "okay thats good but release the grip more when releasing the box".** The grip opened to 30 deg, the limit with the lift down (9 Dec rule). Now `placePiece` sets the piece down, opens to 30, raises the lift to 20, opens to 50 (the grip limit), then drives away; it closes the grip before lowering the lift. About 1.5 s longer.
- **Missed wall c6 r3 - c7 r3, likely cause found:** a reading only 2 cm past a wall line voted "open", so a sensor that reads a little long turns walls into openings. In the 30 Dec maze run three more edges were mapped open although the robot was stopped at them (c8 r1 east, c8 r2 north and east). The robot did not save its vote counts, so this is reproduced in simulation, not proven on the robot; a gap or loose panel at that wall is still possible.
- **Change 1 (`mazeRay`):** an open vote needs 12 cm past the wall line for straight rays, 8 cm for diagonal ones; 2 cm up to that limit gives no vote. Wall votes are unchanged.
- **Change 2 (route check):** after exploring, every opening on the counted shortest route that the robot has not driven through is measured from the front with ToF + sonar (3 agreeing readings change the map, at most 6 checks) before the clues are counted. Log line `route check c.. r.. h..: clear N blocked N, was .. (votes open N wall N) -> ..`. In simulation one check was made in 4 of 12 runs, about 60 s with the detour.
- **Change 3 (`go`):** a first route point closer than 2 cm is skipped (the 90 + 180 deg turn after the pickup in r4 / r5).
- New PC test `offline-tests/maze_walls.cpp` (in `run.sh`): the real maze code in a simulated copy of the practice maze (30 Dec map + the corrected walls), 4 sensor error levels x 3. r5: 4 of 12 runs wrong, 122 false openings. r6: 0 of 12 wrong (right 5, left 4, 17 steps), 9 false openings, all at the largest error. The error levels are assumed. `line_follow.cpp` now also checks the release angle (50) and the claw rule in all 54 cases.
- Also passed: three offline regression variants, Section 3 tape test, host compile, simulator brain compile, both ESP32 builds.
- Uploaded the ESP32 application by Wi-Fi (192.168.1.32), SHA-256 e8b58d3ce1eedb146845572ac6bd4492f94d8d06e15f8e706a3f55da71aff944. espota ended with "Unexpected response from device: '288'", but the robot reports r6, 897 CPR, braking 0.50, Mega link up, clues 2/3/5/4 kept. Mega not touched.

## 30 Dec 2026 - Section 3 run 2 (G9-live-1230-r5, K1+K3): 98 % on the tape, MISSION COMPLETE in 73.0 s

- Files: `runs/2026-12-30-g9r5-s3-run2/`. Same clues (2/3/5/4, green, position 8). **Line following 1221 of 1244 drive steps (98 %); r4 had 803 of 1247 (64 %).** No tape search was needed, no timeout, no stop.
- Believed x on the first tape (map x 2.210): 2.210 and 2.211 (r4: 2.225 and 2.223). These are the robot's own positions, not measured by hand. Whether the cube ended on position 8 is not reported yet.
- FOUND, not fixed: after the pickup the robot turned 90 deg away and then 180 deg back at the collect junction (33.8-37.1 s). Likely cause: it was a few mm past the junction and the route sent it back to the exact point. r4 did a similar extra turn (+148 / -63 deg). Costs about 5 s.
- Lowest free memory 10,100 B, no restart.

## 30 Dec 2026 - brain G9-live-1230-r5: Section 3 steers on the tape (uploaded over Wi-Fi, run once: next entry above)

- **Team, after the first R4 Section 3 run: "it is not using its line arrays in Section 3".** The array was read (803 of 1247 drive steps, 64 %; 89-90 % on 10 Dec), but the steering from it was wrong.
- **Cause 1:** a tape leg aimed from its start point to its end point, not along the tape. Since R3 the maze exit is 36 mm beside the tape, so that aim was tilted and pulled against the line sensors. In the run the robot stayed 12-15 mm beside the first tape for its whole length.
- **Cause 2:** weak steering: about 33 cm of driving at 0.10 m/s to remove two thirds of an offset, so the tape could slip past the edge of the array (33 mm), and the leg then ran on the encoders.
- **Change (`driveLine`, tape legs of Section 3 only):** aim along the tape; steer from the tape offset as a heading (1.1 / speed, max 8 rad/m, limit 0.30 rad); when settled on the tape, correct the gyro heading from it (max 0.10 rad per leg); when no tape is seen for 0.8 s, stop, look up to 34 deg to each side and correct the position (`findTape`, once per leg). Sections 1 and 2, the keys and the short reverse moves at the pieces are unchanged; the reverse moves and the cell approaches have no usable tape and stay on the encoders.
- New PC test `offline-tests/line_follow.cpp` (in `run.sh`): the real brain code on a simulated tape, 54 cases (start offset 2 cm / 3 deg, unequal wheels, 15-25 mm tape, gyro scale error). Tape width and motor lag are assumed. Worst case old -> R5: on the tape 46 % -> 91 %, mean offset 38.8 -> 11.3 mm, piece release error 28 -> 24 mm, END error 103 -> 44 mm.
- Also passed: three offline regression variants, host compile, simulator brain compile.
- Uploaded the ESP32 application by Wi-Fi (192.168.1.32), SHA-256 295b68f3289db3fd645d9d9c4dd0971c3faf6f9071399da2ee448232982a1d77. Robot reports r5, 897 CPR, braking 0.50, Mega link up, clues 2/3/5/4 kept. Mega not touched.


## 30 Dec 2026 - first Section 3 run (G9-live-1230-r4, K1+K3): MISSION COMPLETE in 72.0 s

- Clues set by hand: blue 2, green 3, right 5, left 4. Robot played green, winning position 8 (8-3-4). Files: `runs/2026-12-30-g9r4-s3-run1/`. No timeout and no stop. The brain has no sensor check that a piece is really held or placed, so "picked" and "released" in the log are commands, not proof; the team has not reported the piece result yet.
- Line sensors calibrated white 2424, black 0. Line following 803 of 1247 steps: see R5 above.
- **Correction: the "link lost - waiting for the Mega" line before each run is normal, not a loose wire.** The Mega stops answering for about 1.5 s while it re-measures the gyro at every start (`gyroCalibrate`, 300 x 5 ms), and the brain logs a gap over 0.2 s. The same line is in the logs of the 10 Dec runs.
- Lowest free memory 9,904 B, no restart.

## 30 Dec 2026 - brain G9-live-1230-r4: clues can be set by hand for Section 3 practice (uploaded over Wi-Fi)

- New page in the Wi-Fi builds only: `/api/clues` shows the saved clues, `/api/clues?b=2&g=3&r=5&l=4` saves new ones. Idle only, same rule as a maze result (1-9, all different). It never starts the robot; K1+K3 does. Driving code and keys unchanged.
- Checks: host compile of all four sketches, three offline regression variants, and a test with clues 2/3/5/4 (accepted, robot plays green, winning position 8). Blue 2, green 3 with right 3, left 2 is refused, because the numbers repeat.
- Uploaded the ESP32 application by Wi-Fi (espota, 192.168.1.32), SHA-256 f1534e7a53a0916576bf017aa67cd88fadd988b44238557038e649761149456f. Robot reports r4, 897 CPR, braking 0.50, Mega link up. Mega not touched.
- Saved on the robot: blue 2, green 3 (assumed by the team for this test), right 5, left 4 (real maze). Before that the robot had no saved clues at all. White calibration still 300 / 300 / 300 (K3 not done).

## 30 Dec 2026 - first maze run of G9-live-1229-r3: exit reached in 212.8 s, red pad missed (white calibration missing)

- K2+K3 from the opening, started by the team. Files: `runs/2026-12-30-g9r3-maze1/` (`maze1.log` starts with the lines of the Section 1 run before it).
- All 36 cells visited, 28 repeat entries, exit c9 r4 reached. Result: right 3, left 2, 13 steps, blue 0, green 0. The new entrance rule chose the gap wall (x 0.181) and not the arena wall (x 0.133).
- **ERROR FOUND: no white calibration.** `/api/col` shows white 300 / 300 / 300, the code default (good white paper: about 85 / 80 / 99). With 300 the known blue tile, green tile and black floor values all come out as floor (checked with the colour rule on the PC), and the red pad was not seen (0 readings). The log has no white balance line since the last restart, so K3 was not used in this session. When the older saved value was lost is not known.
- **Team: no blue or green tiles were placed for this run, only the red pad.** So blue 0 / green 0 is correct and there were no false tiles; the miss is the red pad. With white 300 the red rule (r > 65) needs a raw red count above 76, and good white paper itself gives only about 85. Whether red is seen with a good calibration is not tested yet.
- Correction to the 29 Dec entry: the white calibration can be read, on `/api/col` (`white`).
- **Fix (team): K3 with white paper under the robot, then check `/api/col`.** No code change needed. There are no colour clues from this run, so Section 3 (K1+K3) cannot use it: the brain needs blue, green, right and left all at least 1 and all different.
- The walls differ from the 12 Dec runs: the robot drove from c5 r1 to c4 r1, which was a wall then. **Right 3 / left 2 was WRONG.** The team reports a wall between c6 r3 and c7 r3; the robot mapped it as open and counted a 13-step route through it. With that wall the same map gives right 5, left 4, 17 steps, which the team confirmed on the real maze (also the 12 Dec run 4 result).
- Why the wall was missed: not proven. The wall rule and its limits are the same as in the 12 Dec build (`ebf6954`). A side reading about 2 cm longer than the distance to the wall line counts as open, and near c6 r3 the robot was about 26 mm off the cell centre. To check: a gap or loose fit in that panel. Not fixed yet.
- A second idle "link lost - waiting for the Mega" at 320.6 s, before the run; it came back by itself. None during the run. Lowest free memory 8,076 B, no restart.

## 30 Dec 2026 - first run of G9-live-1229-r3 on the new map: Section 1 done in 49.0 s

- K1+K2 from START, started by the team. Files: `runs/2026-12-30-g9r3-run1/` (log complete from t 0; the position track starts at 13 s). From the robot's own log; box touches were not reported.
- 16 legs, 0 replans, 0 no-path spins. Start pose x 2.329 y 0.160, start heading 1.2 deg off. Turns ended within 0.7 deg. Opening centred on try 2: 9 mm off centre, heading 90.5 deg, y 1.272.
- FOUND: opening approach 1 stopped at x 0.167 y 1.205 after about 1.2 s. The limit is 8 s, so it was a front sensor under its limit (front ToF or sonar < 50 mm, or a diagonal ToF <= 37 mm), not a timeout. The log does not say which one. The robot backed out and try 2 passed. No code changed.
- FOUND: one "link lost - waiting for the Mega" at 23.0 s after start-up, before the run. It came back by itself; no link loss during the run.
- Lowest free memory 9,616 B (15,048 B on the evening before). Slowest page request 2.0 s, but the page runs in its own task and the sensor data age stayed 0 ms in every turn.

## 29 Dec 2026 - brain G9-live-1229-r3: new Section 1 map (flashed by USB, starts, not run)

- Team map: opening 24 cm wide, 214 cm from its right edge to the right wall, left wall piece about 4.8 cm (was 9.5 cm). Field still 2.44 x 1.22 m, START and the 30 boxes as before.
- Brain (`config.h`): opening x 0.054-0.294 (was 0.101-0.339), centre 0.174. The maze moved with it: `MX0` 0.049 (was 0.095), so c1 is at x 0.174 and c9 at 2.174. SIL / Webots keeps the old arena.
- Maze start (K2+K3): when both throat walls are measured, the left one is always taken as the opening wall. The arena wall is now only 48 mm away, too close to tell apart by distance.
- Section 3: the drive out of the maze follows the shifted corridor centre (x 2.174) to y 2.44, then the tape. The tape and board positions in the brain are unchanged. Team confirmed: the exit tape is still at x 2.21, so it is 36 mm right of the corridor centre and the robot joins it after the maze exit.
- The boxes are not stored in the brain; it still finds them with the sensors. Key combinations unchanged.
- Flashed `guardian_live` to the ESP32-S3 by USB (COM10, MAC 94:a9:90:30:aa:d8). Bootloader, partitions, boot selection and application written, all hashes verified; the calibration area (nvs 0x9000) was not written. Mega not connected, not flashed.
- After the flash: no USB log output and no reply at 192.168.1.34. A watchdog reset from the PC moved the port to COM14, still silent. Same symptom as E10 (S3 silent after a USB flash until RST). After the team restarted the robot the OLED showed "1GO 2FAST 3CAL 4STOP", IP 192.168.4.1, BAT 11.79 V: the brain runs and the Mega link works. `/api/build` and the saved calibration are not checked yet.
- ERROR (Claude): built with the main folder's `wifi_secrets.h` (SLT-Fiber-A8D6, not in range); the earlier builds used the Codex folder's file (SLTHOME2.4). So the robot uses its own Wi-Fi GuardianBot-brain, page http://192.168.4.1. Check the network name before each Wi-Fi build.
- Rebuilt with SLTHOME2.4 and flashed by USB again. First try failed (COM14, "No serial data received", nothing written). After BOOT + RST (manual download mode, port COM10) all four parts were written and hashes verified. Same code, only the Wi-Fi name changed. Mega not touched.
- Team decision: the robot uses the PC's network SLT-Fiber-2.4G_0af8 from now on (2.4 GHz; the ESP32 cannot use the 5G name). Rebuilt with that name and flashed by USB (COM10, manual download mode), all hashes verified. Same code, Mega not touched. After RST it joined the network.
- Checked over Wi-Fi at 192.168.1.32 (was .34; also http://guardianbot-brain.local), read-only, robot idle: `/api/build` = `G9-live-1229-r3`, liveMaps and floorOnly true, start reason power on / RST, Mega link up and data fresh in 37 of 37 readings over 40 s. ENC_CPR 897, acceleration 0.60, braking 0.50, turn 5.0 / 1.60, grip 30/0, lift 0/20. Braking 0.50 is a saved value (code default 0.90), so the saved settings survived the flashes. The white calibration cannot be read on this page: do K3 before a run.
- Lowest free memory since start 15,048 B (largest block 8,692 B), steady for the last 35 s. Run 'heap 13 KB' in the older notes ended in a watchdog restart, so keep only one web page open during a run.
- FOUND: battery 11.79 V is the top of the Mega's scale (ADC 1023 x 0.786 = 11,790 mV), not a measurement. Any pack at or above that shows 11.79 V. The low-battery limit (10.2 V) is below the top, so it is not blocked by this. Measure the pack with a multimeter.
- The Mega's bottom OLED line "1:GO 2:MAZE 3:S3 4:CAL" is an old label: the text matches the first build 52 (`9dedcdb`, same motor settings), flashed before the label was changed (`a3bc09e`). The top line is the right one: K3 = calibration, K4 = STOP.
- PlatformIO builds passed: `guardian_live` (Wi-Fi) and `esp32s3_brain_floor_maze` (no Wi-Fi). PC checks passed: host compile, three offline regression variants, simulator brain compile, and a route search with all 30 boxes (3.20 m route, at least 144 mm from box or outer wall to the robot centre).

## 29 Dec 2026 - guardian-live-1223 merged into hwlog/left-vnh-short (code only, nothing flashed)

- Merged `ee3a208` (G9 Live R2 website and maze code, new tools). Motor settings are build 52: PWM_MAX 255 on the regulated 6 V motor supply, PWM_MIN 54, KFF 0.22, 897 CPR. The PWM 120 cap from build 51 is dropped. Never connect the 6 V motors to the 3S pack directly with this build.
- Kept the 11 Dec left VNH5019 OUTA-OUTB short entry and the driver check in the test guide. `mega_selftest/pins.h` is again a copy of the `mega_body` one (build 52).
- Checked on the PC: host compile checks, both offline regression runs, and PlatformIO builds of `mega_body`, `mega_selftest`, `guardian_live` and `esp32s3_testbench` all passed. Not tested on the robot.

## 24 Dec 2026 - G9-live-1224-r2 installed on the ESP32-S3

- The recorded 36-cell run took 248.4 s with 42 repeats. An earlier map showed H2–H3 and I3–I4 open despite blocked travel. R2 gives priority to local branches, reduces the exit-distance bias, samples unconfirmed junctions and leaves the exit for the final approach when possible. Blocked edges with uncertain wall evidence now appear as dashed red lines and are excluded from turn clues until confirmed open.
- Host regressions passed. With ideal wall readings at one, two and three cells, repeat counts on the supplied layout changed from 48/42/42 to 30/16/16. R2 covered all 36 cells in 114 cases across 38 layouts. Of the 111 cases where both builds covered all cells, repeats fell in 24, stayed equal in 58 and rose in 29. The old planner missed a cell in the three w17 cases. Replaying the earlier disputed edges changed the 17-step route clues from 4 right and 3 left to 5 right and 4 left.
- Uploaded only the guardian_live application by OTA at 11.697 V. SHA-256 f7cb3095cb0e45dc94700613fc137394724d4e48e6d299722c5f4bb382cd40e5. Verified the new build over Wi-Fi, S1_STUCK_CHECK=0, MAZE_UNREAD_RESCAN=0, liveMaps=true, floorOnly=true, idle keypad screen and Mega link at 897 CPR. Both maps rendered. The first 6.1 s check saw one obstacle response. A 20 s check received 13 maze and 4 obstacle responses with HTTP 200 and no page errors. No motor commands or physical maze run.

## 23 Dec 2026 - G9-live-1223 deployed over Wi-Fi

- Based on G9 ebf6954. S1_STUCK_CHECK and MAZE_UNREAD_RESCAN are both 0. Added live obstacle and path updates, held-key startup protection, independent keypad runs and cleanup of Section 1 early returns. Bounded exit checks and inconclusive tile sampling. Replan after repeated close brakes.
- Host compile checks, recorded maze replays, running snapshot tests and floor-configured regression passed. Updated a test that expected unread-wall scans even with that feature disabled.
- OTA installed the ESP application only. SHA-256 0ee9283b57612ea80637cd86c9cbbf2281ad3511c8846211a77f834badd3e783. Checked /api/build, /api/s, /api/map (122 × 68), /api/maze (9 × 4) and page by IP and hostname. The browser received eight maze and two occupancy responses in 6.1 seconds and rendered both canvases. Mega linked, 11.79 V, 897 CPR. No physical course test or Webots run.

Every test on the real robot, every error found, and the change that fixed it. Newest first, one entry per finding.

**Rule (team, 8 Dec 2026):** every firmware change and every error found gets a line here, the related guide is updated, and both go into git in the same commit. The simulation logs work the same way (`docs/sample_*_log.txt`).

**Robot state now:**
- Mega `mega_body` v4.6 **build 50** on the robot (= build 47 with the OLED redraw off, 9 Dec late night; builds 48/49 were reverted earlier, team's choice). Direction bits **0x2F**: all four motor/encoder signs flipped, gyro flipped, L/R not swapped.
- **ENC_CPR 613** (9 Dec: confirmed by a ~1000 mm 1 m run; 681.1 was tried and rolled back), saved in the Mega EEPROM and in the S3 prefs `cpr`.
- KFF 0.15, KP 0.35, KI 4.0, PWM_MIN 30. VBAT_CAL 0.786.
- Claw: grip 0–50° (only 0–30° while the lift is below 11°), lift 0–34°. Tilt 60–115°, 79 = level, maze view 108. Test bench v4.6f can switch them off (limp) or allow 0–180° for a test (needs mega_body build 47).
- S3: `esp32s3_brain_web` (brain + web page + Wi-Fi upload) for testing; `esp32s3_brain` for competition. **v4.6g** (newest Mega data + turn report + web test turns) on the robot since 9 Dec late night; turn spin-up 1.5, turn speed 0.60, acceleration 0.35.

---

## 12 Dec 2026 (~16:55) – G9 `ebf6954`: maze entrance from the red pad (flashed by USB)

- Team: "check the maze entrance using the colour sensor - it goes inside but comes back". enterMaze() drove to the c1 r1 centre on
  the believed y only. Now: when the floor TCS leaves the red entrance pad (arena drawing board 2: x 0.101-0.339, y 1.220-1.324;
  red rule r > 65 and 1.6 x g, b, after CAL) the sensor is at y 1.324 -> py set (if within 10 cm); throat centring on the side walls.
  Log lines "maze entrance: ..." (USB serial). Needs a CAL (white balance) for the red rule. Not run yet.

## 12 Dec 2026 (~16:50) – G7 on the robot: team problems -> G8

- **Team on G7:** (1) Section 1 -> 2: hits the wall of the maze opening; (2) Section 2 crashes into walls; (3) stops at walls for no
  reason; (4) turns at walls it already did; asked: camera completely out of Section 2; Section 3: no checks when the clues give the order.
- No log (no-Wi-Fi image). Maze driving code is the same as G1 (`1af045e`, Section 2 perfect on the team maze) apart from the A3
  turn-slip removal. (3) + (4) fit the boundary rescan (`unreadBoundaryGoal`): during exploration it drove back to walls next to
  unread cells, turned to each one and stood 0.5 s.
- **G8 `840ab53`:** camera task grabs no frames during Section 2 and look() uses none (floor sensor still read); `MAZE_UNREAD_RESCAN 0`
  (re-check of a wall that blocks the only way to the exit kept); Section 3 skips boardLook + inspectBoard when all four clues are
  usable and give a winning move (not when the turn counts were clamped). (1) and (2) not explained yet: need a log (web build or USB serial).

## 12 Dec 2026 (~16:35) – G7 = G5 + A4 merged, flashed by USB

- **Team: G5 (`ed22c65`) does not run Sections 2 and 3 correctly.** Cause: G4 / G5 were built from G3 (`c2c1536`), so they missed
  this morning's A-series fixes (A `9dc08b5` → A2 `032dca4` → A4 `98f356d`): Section 3 follows the QTR on every leg + slow start / slow
  board approach, key combos, LED / beep signals, Section 1 stuck / slip code off and fewer loops.
- **G7 `0647cc5`** (branch `claude/g7-g5-plus-a4`) = G5 merged with A4, no conflicts. G5's Section 1 (boxes mapped within 30 cm +
  camera box check, Section 1 only) kept. Built `esp32s3_brain_floor_maze` (no Wi-Fi, RAM 60.9 %), **flashed app-only by USB (COM12),
  hash verified**. Image `firmware/releases/2026-12-12/G7_0647cc5_g5_a4_floor`. Not run yet.

## 12 Dec 2026 (09:45–10:20) – key combos, stuck code removed, Section 3 on the QTR

- **A2** (`032dca4`): key combos, act on release – K1+K2 Section 1 only, K2+K3 Section 2 only, K1+K3 Section 3 only, K1+K2+K3 self-check.
- **Team: Section 3 jumped at the start** → speed-up limited (was acc + 0.01 m/s a step ≈ 1.7 m/s²). **Team: Section 1 loops too much** →
  forget 35 cm / 80 cm / whole map from the 3rd no-path in a row (or after 10 in a run), look around at most twice.
  **Team: remove the stuck / slip code** → Section 1 STUCK check + refit compiled out (`S1_STUCK_CHECK 0`), "turn slipped – position
  put back" removed. Maze wiggle recovery kept (it freed the robot in runs 3 and 4). = image **A3**.
- **C** (camera in Section 2 + 3, K1 fast) flashed: **team: the robot revisits maze sections** → back to the floor sensor.
- **Team: Section 3 does not use the QTR** → follow the tape on every leg along a line (segOfFollow, 12 cm), keep the offset through
  0.25 s losses, approach 0.08 / 0.10 m/s, soft speed-up = image **A4, on the robot** (this commit).
- **Team: it passes the first L** (EXIT_JUNC 2.21, 3.05). Cause: a leg ends on wheel odometry only; the QTR only steers, and the crossing
  correction needs a + / T (all sensors dark), not an L; the Section 3-only start assumes the maze exit cell centre. Corner detection with
  the QTR written but **cancelled by the team before flashing**: kept on branch `claude/s3-corner-detect`, not in any image.

## 12 Dec 2026 (06:45–09:40) – final phase on the team maze: what worked, five competition images

- **Images:** `firmware/releases/2026-12-12/` on `claude/competition-keys` (`6b47cc5`), all no-Wi-Fi, no practice wall,
  checked free of Wi-Fi names / passwords: A `9dc08b5` floor + LED/beep (not run), B `9dc08b5` camera (not run),
  G1 `1af045e`, G2 `7bcb851`, G3 `c2c1536` (known good, tags `good-1af045e-mission-complete`,
  `competition-final-2026-12-12`, `good-c2c1536-keys-full-run`). Flash: `flash.ps1`; order and keys in the checklist §0.
- **Final run 2** (`b672362`, Wi-Fi practice build, floor sensor maze, c4r1 practice wall): blue c2r3, c4r1, green c5r3
  right, false c3r1 dropped; gave the maze up at 239 s, "no reliable floor reading at c7 r4" → **retry then skip** (`0651456`).
- **Final run 3** (`0651456`): **maze exited** 381 s; blue c2r3 c4r1 c7r4, green c9r1 right, no false. c7r4 dropped
  (false open east edge where it was stuck twice), left turns 0 → S3 "Invalid maze clues" → **stuck edges are not
  openings; S3 clamps turn clues 1..9** (`1af045e`). Stuck twice at c3r2, c4r3, c7r4 (~30 s lost).
- **Final run 4** (`1af045e`): **MISSION COMPLETE 438.9 s.** Section 2 perfect: blue c2r3 c4r1 c7r4, green c5r3 c9r1,
  false c8r1 dropped, exit 332 s, right 5 left 4. Section 3: camera board look "nothing" (fit 25.2°) → ToF inspection,
  BLUE piece to position 7 (7-5-3), END; line following 1041 of 1286 drive steps on the tape. Log `docs/runs/2026-12-12-final-run-4`.
- **Section 3 camera:** robot pictures at the board showed the maze camera lock (exposure 255, gain 101, frozen white
  balance) clips red on the white board (pink) → board look sets exposure 140, gain 40, red 0x38, blue 0x68 (found live
  with `/api/camreg`), relative line darkness, own colour rule, 9 views. **Worked on `7bcb851`** (team).
- **K3 run on `e28397e`:** board look 8:B, then **all 8 ToFs read 1200** (bus hung) → "Board unresolved". Battery power
  cycle fixed it. **`520f62c` (Wi-Fi build):** idle CRASH / WATCHDOG restarts – a 6 KB static buffer left the web server
  too little internal RAM (largest block 7.6 KB) → buffer removed, competition images are no-Wi-Fi (RAM 60.8 %).
- **Section 1:** the team saw a loop with the open-direction escape (`bb6cba3`) → max 2 escapes per run, look-around faces
  the goal first (`c2c1536`): **full run went well**. Earlier s1 runs (`7597f4f` code): opening reached 6 of 13, best 38.9 s;
  failures were "no path" loops from a ~20 cm x error → west-wall fix near the exit (`9e4e23e`, kept west wall only).
- **Keys** (`bb6cba3` on): K1 full run, K2 full run FAST, K3 calibration, K4 STOP (no Section 3 restart key).
- **Did not work / not used:** camera look-ahead maze at 104° (false tiles, full-3), divider y-fix near the exit, Wi-Fi
  builds with the board look on the robot. QTR "follow every time" (`2610f45`) not run.

## 12 Dec 2026 - IMPORTANT: competition firmware baseline

- The team selected the currently installed combined mission firmware as today's best competition build. Git tag: `competition-best-2026-12-12`. The source includes Claude's Section 1 with west-wall-only correction, our TCS-only Section 2 with the c4r1 wall and steering slider, and our current Section 3 pickup and placement. Local OTA image: `offline-build/2026-12-12-combined-9e4e23e-a11b10f/guardianbot-combined-ota.bin`. SHA-256: `618f34b1be070242cbd56798a7785d6ec1f72529274383c3bdb4e9296189a071`.

## 12 Dec 2026 - Combined firmware uploaded over Wi-Fi

- Uploaded the saved combined image after verifying its SHA-256. The first transfer was interrupted and the old image booted with a brownout reason. After retrying, the dashboard reported the gain slider, TCS-only maze sensing, 5-degree lift startup, and the fixed wall from both cells. The robot remained idle.

## 12 Dec 2026 - Combined Section 1 and team-maze firmware

- Integrated Section 1 from `9e4e23e` into `a11b10f`, including A* routing, west-wall localization and exit retries. Limited the new near-exit correction to the west wall after the divider correction stopped the first replay short of the opening. The second replay reached END and matched all four maze clues. Section 2 and 3 source remained identical to `a11b10f`.
- Built the team-maze firmware and saved `offline-build/2026-12-12-combined-9e4e23e-a11b10f/guardianbot-combined-ota.bin` for Wi-Fi upload later. SHA-256: `618f34b1be070242cbd56798a7785d6ec1f72529274383c3bdb4e9296189a071`. No upload was performed.

## 12 Dec 2026 - Dashboard maze wall-steering gain

- Team-designated preferred firmware: the `esp32s3_brain_web_floor_team_maze` build with the wall-gain slider. Local image: `offline-build/fieldkit/s1-sufficient-gap-034804/guardianbot-team-maze-wall-slider.bin`. SHA-256: `372d5dd592a76cf9550b2a4610b962bc730e67c285fd9424d238cad8907d43e0`. Build verified. Upload and physical validation of this exact image are pending.

- Added an idle-only dashboard slider for the Section 2 side-wall ToF steering gain. It saves 3.0 to 6.0 in 0.1 steps, starting from 3.5 without a saved setting. The map-only controller and the steering cap stay as before. Built the team-maze ESP32-S3 image and checked the dashboard JavaScript syntax. The ESP32-S3 did not respond over Wi-Fi, so this build was not uploaded.

## 12 Dec 2026 - Mission firmware restored; K2 attempt interrupted by brownout

- Restored the team-maze build over Wi-Fi. Verified TCS-only tile sensing, the c4r1-c5r1 wall on both sides, and the 5-degree lift startup command. The dashboard recorded one brownout before K2 and another while the OLED state was GO. The robot returned to idle before entering Section 2. Battery input during GO was 11.65-11.69 V. Section 3 did not start.

## 12 Dec 2026 - Test bench uploaded over Wi-Fi

- Built and uploaded `esp32s3_testbench` to the ESP32-S3. The uploader warned about its final reply. After reboot, the test bench dashboard and its status endpoint responded, and the Mega link reported 50 frames/s. No actuator tests were started.

## 12 Dec 2026 - Lift startup and pickup grip

- The brain sets the startup lift 5 degrees above calibrated down, within the lift limit. On pickup it opens the grip to the measured 50-degree limit with the lift raised, then narrows to 30 degrees before lowering. The combined build was uploaded over Wi-Fi and the startup lift angle was confirmed in the dashboard. Physical pickup remains unverified.

## 12 Dec 2026 - Prefer shorter Section 1 routes with normal clearance

- Removed the extra A* preference for wider gaps once normal clearance is met. Kept wall and obstacle clearance thresholds, the tight-route cost, braking, and steering constants. The full Webots run on the supplied maze finished Section 1 in 61.3 s with no recorded Section 1 contacts, matched all four maze clues, and reached END. The judge recorded one contact near pickup.
- Built and uploaded the team-maze profile with both fixes over Wi-Fi. The uploader warned about its final reply. The brain reported a software/upload restart, and live telemetry confirmed the c4r1-c5r1 boundary marked as a wall from both cells.

## 12 Dec 2026 - Section 2 replay on the team's practice map

- The optional `esp32s3_brain_web_floor_team_maze` build treats the known c4r1-c5r1 boundary as a wall and prevents range votes or a rescan from reopening it. One Section 2-only Webots run on the supplied layout reached the exit in 184.2 s with no recorded body contacts. All five TCS tile positions and clues 3 blue, 2 green, 5 right, 4 left matched the layout. No board was flashed.

## 12 Dec 2026 - Physical Section 2 run with gain 3.5

- Dashboard recorded three power-on/RST boots before the successful K2 start. The maze reached its exit in 328.6 s and logged 4,250 ToF-centred steps. The TCS read three blue and two green tiles, but the maze discarded blue c4r1 as unconfirmed or not a dead end. The final result was blue 2, green 2, right 3, left 2. Section 3 stopped on invalid maze clues. Dashboard battery readings during the attempt were 11.54-11.72 V. Wall clearance was not measured.

## 12 Dec 2026 - Maze side-wall steering gain

- Increased the lateral gain from 3.0 to 3.5 when Section 2 has valid side-wall ToF readings. The map-only gain stays at 3.0 and the heading correction remains capped at 0.21 rad. Uploaded the TCS3200-only maze image via Wi-Fi. The uploader warned about its final reply, then the dashboard returned with a software/upload restart, TCS floor sensor only, and a live Mega link. Physical steering verification is pending.

## 12 Dec 2026 - TCS3200-only maze firmware flashed with dashboard fix

- Ported Wi-Fi station mode and AP fallback from 9d3faa3 and Wi-Fi-before-camera startup, camera buffer in PSRAM and idle camera polling from 4b1582b. Kept the TCS3200 as the sole Section 2 tile colour source. USB flash on COM12 wrote and verified 1,353,712 bytes at 0x10000. The home IP and mDNS hostname both returned HTTP 200 for the dashboard and live colour endpoint. No physical course run was started.

## 12 Dec 2026 - TCS3200-only maze practice firmware

- Added the PlatformIO environment `esp32s3_brain_web_floor_maze`. Section 2 uses the downward TCS3200 for tile colours. The dashboard and Section 3 camera support remain enabled. The ESP32-S3 startup log identifies the active maze colour source.

- One rendered Webots run (seed 8, 897 CPR) counted all five tiles with TCS, matched all four maze clues, placed the blue cylinder 2 mm from winning cell 7 and reached END at 274.3 simulated seconds. One contact was recorded at pickup. The ESP32-S3 application and four-region USB package were built under `offline-build/2026-12-12-floor-maze-r1`. Physical verification is pending.

## 12 Dec 2026 - Reset reported after pressing K1

- Team reported a reset after pressing K1. Source review found K1 starts the run; K4 and dashboard STOP intentionally restart the ESP32-S3. The latest verified dashboard application contains both STOP paths. The archived startup log shows only the post-flash RST. The team then reported WIFI joining on the OLED after K1. The firmware shows that message only during ESP32-S3 setup, confirming a restart. A post-incident boot log is still needed to identify its cause.

## 11 Dec 2026 – K4 stop and earlier wall braking

- K4 now sends zero wheel commands before restarting the ESP32-S3, so the previous mission does not resume. K4 calibration is no longer available from the run keypad. The Mega source also updates the static display legend for its next upload.
- Sections 1 and 2 add a speed-dependent front braking margin. Maze legs also slow when wall-based centring reports a large lateral offset. A rendered Seed 8 run with on-demand TCS enabled completed all three sections, matched all five tile locations and four clues, and placed the blue cylinder 2.6 mm from winning cell 7. Physical wall clearance and K4 timing still require a bench run.
- The web-practice image verified all four USB flash regions on COM12 after manual download mode. On 12 Dec, the dashboard returned HTTP 200 at both the home IP and mDNS hostname, and the camera page and status API also responded. Local firmware and logs are indexed in `offline-build/2026-12-11-web-k4-wall/FILE-LOCATIONS.txt`.

## 11 Dec 2026 – Web practice with camera-first maze sensing

- The web-practice build retains the OLED and uses the camera first for maze colour. If a visited candidate cell cannot be read from a confirmed neighbouring opening, the planner requests a direct sample. The TCS illuminator turns on at the cell, allows the reading to settle, and turns off once colour is confirmed. Ambiguous readings do not count as tiles.
- The offline regression passed both camera confirmation and the on-demand sensor's settling and shutoff. The web ESP32-S3 build and its four USB regions verified. The file index is in `offline-build/2026-12-11-web-camera-fallback/FILE-LOCATIONS.txt`. The locally configured Wi-Fi image stays off Git.

## 11 Dec 2026 – OLED update and USB upload

- Mega build 52 restores the OLED and writes at most one changed character per telemetry tick to avoid the previous full-screen I²C stall. The brain displays the current maze cell, Section 3 pickup and winning cell, and keeps the mission's final status visible on the OLED.
- The Arduino Mega on COM6 verified 26,840 bytes of flash. Its USB-power startup found eight ToF sensors and the gyro. The OLED did not respond at either 0x3C or 0x3D. The Mega still reported 897 encoder counts per revolution from EEPROM.
- The ESP32-S3 on COM12 verified all four USB flash regions. The upload wrote only the bootloader, partition table, boot app and application, leaving the calibration partition outside the write regions. OLED rendering on the powered robot and an on-robot mission remain unverified.
- Firmware copies, checksums and USB logs are indexed in `offline-build/2026-12-11-oled-upload/FILE-LOCATIONS.txt`.

## 11 Dec 2026 – Reading dead-end tiles without entering

- A coloured dead end is complete once the camera has confirmed its colour and range evidence confirms three walls and one opening. The entrance and exit still require a visit. If the geometry or colour is uncertain the planner keeps investigating.
- In the rendered Seed 8 Section 2 rerun, the camera correctly read all five tiles and the chassis centre stayed outside all five tile cells. All four clues and the 15-step shortest route matched. Visited cells fell from 36 to 31 and repeat entries from 14 to 9. Maze time fell from 199.3 to 175.3 simulated seconds.

## 11 Dec 2026 – Camera-only maze tiles

- Section 2 now turns off the TCS floor illuminator and accepts tile evidence from the camera alone. The brain needs four consistent observations from a nearby view and stops if an unresolved candidate could hide a tile. Section 1, Section 3 and the K4 calibration retain their existing sensor behaviour.
- With rendered camera frames and one GuardianBot, Seed 8 matched all five tile coordinates and all four clues in both the maze-only and full-course runs. The full run used no TCS tile readings, passed the board-camera check, placed the cylinder 1.6 mm from winning cell 7, and reached END at 405.5 simulated seconds.

## 11 Dec 2026 – Full-course Webots verification

- A Webots-saved arena had lost the comment that separates the original pieces and robot from the arena template. The generator kept those nodes and added new ones. The generator now handles a comment-free saved arena. A generation check found exactly one GuardianBot and six distinct pieces.
- The clean, single-robot Seed 8 run used the committed arena physics. Section 1 finished in 49.6 s, with the robot 6 mm from the opening centre and facing 91.2°. Section 2 took 216.9 s and produced 3 blue, 2 green, 5 right and 4 left. Section 3 received three camera frames, used the ToF-confirmed clue layout, placed the blue cylinder within 1 mm of winning cell 7 and reached END at 429.4 simulated seconds. The robot's supervisor recorded final positions without adding a separate judge.

## 11 Dec 2026 – Continuous Section 2 and 3 Webots run

- The old Webots controller stalled immediately after turning to look at the board. Its first large camera packet could fill the pipe while the brain was waiting for the next telemetry packet. The camera writer now has a one-frame queue and writes on a separate thread, leaving the Webots step loop free to send telemetry. The same Section 3 setup then delivered all three board-look frames and continued to the winning-move decision.
- Added a maze-start run that keeps corridor reversing enabled and continues into the board stage with the clues earned in the maze. The integrated judge records camera frames, the actual collection piece position and the END result.
- Two generated worlds exposed maze-restart localization errors. K2 now accepts a corroborated entrance width when both side walls are close and rejects unreliable south-sonar estimates that would place the robot far from the entrance.
- Seeds 8, 13 and 37 handed off the exact maze clues, received three board-look frames each and logged zero link losses. All three stopped at `Board unresolved` after partial camera colours conflicted with a complete clue layout whose occupancy the ToF scan had corroborated. The resolver now preserves that complete clue layout when the camera scan is incomplete. A focused offline board check passed and the updated combined firmware compiled. Placement and END remain unverified with this final fix.
- Follow-up on the final build, visible Seed 8. All maze clues matched, and the camera delivered three board-look frames without a link drop. ToF corroborated the clue positions. The judge measured the blue cylinder at (1.097, 2.747) m, about 4 mm from winning cell 7's centre. The robot finished at (0.118, 3.047) m and reported MISSION COMPLETE at 392.7 simulated seconds. The single contact was recorded at the collection point during pickup.
- A second visible run on the same layout reproduced the placement, END result and camera frame count. Both runs paused at completion. The replay windows were later no longer present.

## 11 Dec 2026 – Section 2 reversing through straight corridors

- The optional corridor reverse follows the planned leg through visited cells with confirmed openings and side walls, using the same continuous rear-clearance, alignment and braking checks as the one-cell reverse. The controller does not start a reverse that would merely postpone a U-turn.
- Compared with the one-cell reverse build, the official layout took 368.9 s instead of 373.1 s, with three two-cell reverses. Seed 2 took 192.2 s instead of 198.4 s, reversing from c4 r4 to c4 r2. Seed 16 took 251.3 s instead of 251.6 s and still used only one-cell reverses. All three Section 2-only runs reached the exit with zero recorded contacts and exact tile locations, clues and shortest-route length.
- The visible Seed 2 replay repeated the two-cell reverse and passed in 191.7 s. It was left paused in Webots with 3 blue, 0 green, 4 right and 4 left on the console. The visible Seed 16 replay also passed. Host compilation and offline regression checks passed.

## 11 Dec 2026 – Section 2 reversing from coloured dead ends

- The SIL-only trial reverses one cell after confirming the tile, three walls and the previously used opening. It keeps the original heading, checks fresh rear range during motion, and skips reversing if the next leg continues straight back. An early clearance guard stopped two runs short of the exit without contact. The final guard accounts for braking speed when approaching the previous cell.
- Paired Section 2-only results with contact detection above 6 mm. Seed 0 took 393.4 s with turning and 373.1 s with one reverse exit. Seed 16 took 264.4 s with turning and 251.6 s with two reverse exits. Seed 2 took 198.1 s with turning and 198.4 s with the reverse option enabled, without using it. All final runs reached the exit with zero recorded contacts, exact tile locations and all four correct clues.
- The visible seed 16 replay finished in 251.3 s, also with two reverse exits and zero contacts. Webots paused at the exit with the cell log, tile locations and clue totals in the console. Logs are under `offline-build/fieldkit/section2-reverse-open`. The reverse option is compiled only for the maze-only simulator.

## 11 Dec 2026 – Section 2 cell visits and repeat trips

- The brain tracks distinct cell-centre arrivals and repeat entries in each maze run. The Webots report counts the same events independently from the judge's true chassis position. The previous seven runs totalled 136 repeat entries.
- The first exploration trial reduced the bias toward cells far from the exit and added a revisit penalty. It preserved all tiles and clues, but repeat entries rose to 174. Keeping the original exit bias and reducing the penalty brought the tally back to 136.
- Increasing the original exit bias by 15% with the smaller penalty also produced 136 repeat entries. Each of the three variants passed seven Section 2-only runs with exact tiles, clues and shortest-route length. The firmware retains the original route selection and adds visit tracking.
- With visit tracking alone, the official-layout run and seed 16 at −12° passed. The firmware matched the judge on both traces, counting 36 distinct cells with 38 and 22 repeats respectively. The run summaries are in `offline-build/fieldkit/section2-visits-final-*`.
- Reversing from a confirmed dead end could save turn time. The official-layout baseline spent about 30 simulated seconds rotating at five coloured dead ends. That is observed turn time. The net saving from reversing needs its own run because the robot may still need to turn at the junction.

## 11 Dec 2026 – Section 2-only Webots

- In the seed 16 control run, a +12° start was measured correctly by the side ToFs, then rejected by the ±4° startup guard. True heading was still 9.0° off at the first maze-cell boundary. With the K2 maze-start correction it was 0.2° off. In a separate Webots check, pressing K2 on the Section 1 START mark reported an entrance error and stayed within 2 cm of the placement.
- The maze-only SIL runner starts on K2 and ends at the Section 2 result. The judge checks the true stop, body contacts above 55 mm, all four clues, shortest-route length and exact tile cells and colours. The first tuned suite passed all seven maze cases at 897 simulated CPR, including starts at ±12°.
- Two runs in that suite recovered from brief link timeouts under concurrent Webots load. The SIL telemetry wait now accommodates host scheduling delays between lockstep frames. The hardware link still uses its normal timeout.
- The final build passed all seven reruns, with correct exit pose, route length, clues and tile locations, zero recorded body contacts and zero link losses. Straight starts on seeds 0–3 took 378.9, 262.5, 197.8 and 253.5 simulated seconds. Tilted starts on seed 16 (+12°, −12°) and seed 30 (−12°) took 264.5, 264.1 and 265.6 seconds. Logs are in `offline-build/fieldkit/section2-final-*`. The physical robot was not tested.

## 11 Dec 2026 – Web practice camera connection

- The prior USB startup capture identified the OV7670 (PID 0x76) and the ESP's home address of 192.168.1.24. HTTP still timed out from the PC and phone. The router-side cause remains unverified.
- The new web practice ESP image keeps the direct GuardianBot-brain AP available alongside home Wi-Fi and shows live camera and floor RGB/classification with sequential, bounded requests. The web ESP build, host compilation, and offline browser checks passed. Staged for Field Kit USB. No board received this build yet.

## 11 Dec 2026 – Section 1 physical practice report

- The team reported a successful physical Section 1 run after installing the web practice image. No run trace was found on the PC, and the live ESP status request timed out. The axle offset, heading, route and run time remain unverified.

## 11 Dec 2026 – Competition ESP upload and browser output

- The 13:52 USB job on COM12 verified all four flash regions for the Section 1 exit competition ESP image. The 692,416-byte application write took 3.1 s. Manual download mode left the ESP in the bootloader until reset or power cycle.
- Field Kit now displays the uploader output during a flash and can reopen recorded logs without writing the board again.

## 11 Dec 2026 – Section 1 exit packages in the Field Kit USB tab

- Staged the verified 897 CPR Section 1 exit images for autonomous competition and web practice. The USB tab can select manual ESP download mode for the BOOT/RST sequence used successfully on this robot. Bluetooth COM entries are excluded from the USB board check.
- The Mega package is the existing 6 V image. The browser controls the PC's USB uploader. No board was flashed during this setup.
- An older Field Kit process showed the new competition package from the shared manifest but rejected it on COM12 before opening the port. The USB tab now disables the two Section 1 exit packages on older processes. The current `/usb` page on port 8771 detected the ESP on COM12.

## 11 Dec 2026 – Section 1 parking centred at the maze opening

- Section 1 now plans to an approach point inside the divider, turns to +Y, then enters the transition chamber at up to 0.10 m/s. Front and diagonal ranges can stop the approach. Before reporting success it confirms the chamber width and lateral offset from both side ToFs. Failed alignment stops the routine before the maze.
- The wheels, Mega body settings and physical 897 CPR calibration were preserved. The Field Kit simulation now sets both the emulated Mega encoder count and the simulated ESP calibration to 897.
- Webots judged the settled pose after at least 1.25 s at rest. All three 897-CPR stop-after-Section-1 trials had zero body contacts. Seed 1 stopped 7 mm left of centre at 89.40° in 104.06 s. Seed 2 stopped 6 mm right of centre at 90.94° in 61.63 s. Seed 3 stopped 2 mm right of centre at 90.32° in 67.12 s. These are simulated seconds and include the settling check.
- In the separate 897-CPR full replay of seed 0, Webots recorded the Section 1 and Section 2 crossings at 97.87 s and 491.26 s. All four maze clues matched (3 blue, 2 green, 3 right, 3 left). The Section 3 controller picked cell 8 while the layout's winning cell was 7. The judge reached its 600 s limit before END.
- The host regressions and both ESP builds passed offline. Arena Lab uses the updated full-route SIL brain. No firmware was uploaded.

## 11 Dec 2026 – Verified USB updates for the physical Section 1 test

- Flashed the calibrated 6 V Mega image to COM6. AVRDUDE identified the ATmega2560 and verified all 26,344 programmed bytes. The team then reported build 51 with ToF and gyro OK on the Mega OLED.
- Flashed the Section 1 ESP32-S3 web logging build in manual download mode on COM12. The first write stopped on a Windows progress-output encoding error. The UTF-8 retry verified the bootloader, partition table, boot selection and application. The boot trace showed camera PID 0x76 and the home Wi-Fi address `192.168.1.24`. The PC could not reach its dashboard.
- The team confirmed a regulated 6 V motor supply and ran Section 1 using the onboard K1 button. The robot reached the end of Section 1, hit the wall to the left of the Section 2 opening and stopped facing −X. The axle stayed in Section 1. The team measured the left wheel about 10 mm on the Section 1 side of the opening. The PC could not record run telemetry over Wi-Fi, and no stopwatch time was reported.
- USB logs, image hashes, startup trace and the exact repeat upload commands are in `offline-build/physical-section1-20261211-125046`.

## 11 Dec 2026 – Section 1 START alignment and Webots seeds 1–3

- Team baseline runs used the same 41-box layouts later replayed for this check. The old brain ignored corrections over 4° and started these layouts with actual angles of −5.30°, +6.69° and −10.56° from straight. Seed 1 crossed the Section 1 exit in 118.66 simulated seconds. Seeds 2 and 3 never crossed in the saved paths and logged 82 and 57 no-path events.
- The brain now uses the east-wall right ToF pair for larger heading corrections when the rear range also places it near the START mark. In the replays the measured offsets were −5.5°, +6.4° and −10.4°. The judge measured Section 1 crossings at 120.51, 41.62 and 70.83 s respectively. All three had zero no-path events and zero judged body contacts. The straight-start seed 0 also passed in 66.74 s. Seed 1 crossed in 85.62 s in the first replay, so its timing varied.
- Arena Lab saves the estimated path as the simulator runs and records the exact brain checksum in each new result. The original run IDs, layout checksums, replays and comparison are in `offline-build/fieldkit/section1-study`. The regression check and both ESP32-S3 builds passed. No firmware was uploaded.

## 11 Dec 2026 – ESP update availability and competition build comparison

- A read-only web check reached the ESP test bench v4.6 at `192.168.1.24` with saved 897 CPR. The ESP advertised the Arduino OTA service on port 3232. The bench reported no Mega telemetry, so the battery voltage and Mega build could not be confirmed. No OTA session, test routine or firmware upload was started.
- The Field Kit Competition firmware tab lists the checksummed 897 CPR Section 2 recovery and earlier autonomous USB packages. It links GitHub commits, archived tracks and Webots replays and records physical practice results by image and layout. Current-hardware comparison requires a verified clue, placement and END result to count as a clean finish.
- Offline browser and HTTP checks verified both USB ZIPs against their staged parts, opened a saved maze replay, and used temporary observations to check that incorrect and stopped runs could not win the clean-time comparison. The practice log has no test fixtures.
- Archived run 11 (v4.6x11 floor sensor) reached END at 436.6 s with five of six relevant tiles and no false tiles. Run 10 (v4.6x10 camera) reached END at 421 s with incorrect tile counts. Both were on the earlier motor/encoder setup. No physical qualification run for either current autonomous package is recorded.

## 11 Dec 2026 – Section 2 brain and maze editor checked offline

- Added internal wall editing, saved layouts, build dimensions, a Calibration tab and a Section 2 clue export to the Field Kit. Browser checks confirmed a wall could be removed, saved and restored with the tile positions preserved.
- The brain consumes each telemetry packet once for maze evidence. It distinguishes a stalled traversal from a physical wall, rescans reachable boundaries that could hide unread cells, rejects missing floor data and excludes red markers from tile counts. Maze approaches are speed-limited and clue results include the counted positions and exit status.
- Both ESP32-S3 builds and offline regressions passed. The Section 2 Webots run used the hardware-style motion profile and a modeled floor reflectance fallback. It reached the exit in 393.7 s and matched the reference clues (3 blue, 2 green, 3 right, 3 left). In the same run the board inspection led to placement in cell 8 instead of the layout's winning cell 7. Physical validation remains pending. No firmware was uploaded.

## 11 Dec 2026 – Competition practice tools and USB images staged

- Added a local Field Kit for range, colour and camera evidence, QTR, gyro, motion, servo checks, run comparisons and USB flashing. A read-only camera capture used the current ESP test bench. No physical motion or firmware upload was performed as part of this setup.
- Built the Wi-Fi-disabled autonomous ESP candidate with 897 CPR as the hardware default. The existing saved calibration still takes precedence. Staged the verified practice ESP image and the already-installed 6 V Mega image as separate USB choices.
- The Webots rulebook layout cleared Section 1 without a recorded contact. The brain counted zero blue and green tiles after exploring the maze, then stopped Section 3 on invalid clues. A separate Section 3 restart from valid clues found winning position 7 and picked up the blue piece, then stopped after a placement turn timeout. Prioritize real venue colour/camera and placement checks before selecting the competition image.

## 11 Dec 2026 – Bidirectional taped one-metre comparison at 897 CPR

- Same forward-ramp firmware, regulated 6 V rail and both chassis marks aligned. The first three A→B runs all stopped on the 1 m mark. The team measured 5 mm left, 20 mm left, then reported the third run exactly on the mark and centred.
- The onboard recorder saved 800 frames per run in `offline-build/drive1m-bidirectional-2026-12-11-033206/`. In B→A run 1 the team observed an immediate drift about 20 mm left in the robot’s frame and a 1000 mm stop. The onboard gyro reached 14.1° during launch and finished 0.1° from its starting heading. The final lateral offset and the two remaining B→A passes are pending. No firmware was uploaded.

## 11 Dec 2026 – Onboard trace of the forward-ramp test

- At 897 CPR the bench reported 1001 mm (left 1004 mm, right 998 mm) and +0.3° final heading. The team measured the stop at 1 m and about 30 mm left, up from 15 mm left on the previous run.
- Saved 900 onboard frames. The capture has 26 samples in the first 500 ms with a maximum startup gap of 21 ms. The gyro registered 1.10° at 400 ms, 1.35° maximum within the first second and 1.41° maximum across the run. Both motors stopped. No calibration was changed and no firmware was uploaded.

## 11 Dec 2026 – Forward-only ramp flashed and tested on the floor

- Flashed the forward-only ramp to the ESP32-S3 on COM12 and verified the written regions. The Mega was not flashed. The test bench read 897 CPR after startup.
- The drive completed at 1000 mm by the encoders (left 1010 mm, right 990 mm), with −0.3° final heading. The team measured the stop at the 1 m mark and 15 mm left, versus about 20 mm left with either earlier launch. Peak heading deviation in the captured samples was 1.2°, versus 4.1° without a ramp and 10.2° with the original ramp. A telemetry gap crossed the end of startup, so the true peak was not established. The completed result was recovered from the bench after an HTTP timeout. Both wheel speeds and motor outputs were zero.

## 11 Dec 2026 – Forward-only startup ramp built offline

- The 1 m test applies the 0.5 s ramp to forward speed and then adds the full gyro correction. The correction is capped at the current forward target so both wheel targets stay at or above zero. The 4 mm/s per degree gain, 897 CPR, KFF 0.22 and wheel radius are unchanged.
- Built the ESP32-S3 test bench and checked the ramp, heading correction in both directions, forward-only cap and stop offline. The loaded comparison is pending. No firmware was uploaded.

## 11 Dec 2026 – ESP ramp flashed and one-metre floor test run

- Wi-Fi upload received no response. Flashed the ramp image to the ESP32-S3 on COM12 and verified all written flash regions using esptool. The Mega was not flashed.
- The 897 CPR drive trace confirmed the startup targets rising from 32 to 200 mm/s. The bench reported 1000 mm (left 1019 mm, right 981 mm) and −0.3° final heading drift. The largest sampled heading departure was 10.2°, compared with 4.1° before the ramp. Both PWM outputs and wheel speeds reached zero. The team measured the bumper on the 1 m mark and about 20 mm left. The prior run with the same Mega firmware and no ramp measured 1010 mm forward and 20 mm left.

## 11 Dec 2026 – One-metre startup ramp built offline

- The 1 m test now ramps both wheel-speed targets over 0.5 s after the gyro settles, reaching the normal 200 mm/s target on a full-length run. The bench keeps 897 CPR as its default and reads any saved calibration on boot. Mega KFF and the wheel radius are unchanged.
- Carried over the running bench’s 6 V test levels (40/65/90/120) and its ±120 raw PWM slider range. The ESP32-S3 firmware compiled offline. An offline check of the drive routine verified startup, scaled steering, approach and stop. Reused the robot’s existing home Wi-Fi configuration through the ignored local header. No network credentials were added to git. No firmware was uploaded.

## 11 Dec 2026 – Loaded one-metre drive with the new Mega firmware

- Team lined up the robot on a clear floor at the 1 m tape mark. At 897 CPR the bench reported 1001 mm (left 1010 mm, right 992 mm) and −0.2° final heading drift. The largest sampled heading change was 4.1°, compared with 4.6° on the previous run. The team measured 1010 mm forward and 20 mm left of the centreline. The bumper finished 10 mm past the target and the encoder estimate was 9 mm below the measured distance.
- Both motor outputs and wheel speeds were verified at zero after the run. No firmware was uploaded and no calibration values were changed.

## 11 Dec 2026 – 6 V Mega calibration flashed and speed step tested

- Flashed the verified 6 V Mega image to COM6 and AVRDUDE verified all 26,344 bytes. The bench reported 897 CPR after power-on. The ESP32-S3 was not flashed.
- With both wheels lifted and the regulated 6 V rail, the 250 mm/s step passed the bench criteria. Both wheels reached 90% in 112 ms. Peak speeds were 351 mm/s left and 372 mm/s right (40.4% and 48.8% overshoot). The final half-second averaged 253.36 and 250.36 mm/s and ranged 224–280 and 242–256 mm/s, respectively.
- After the stop command, both PWM outputs and measured speeds were zero. The chart had 111 samples. Loaded speed-control behaviour remains to be measured.

## 11 Dec 2026 – Mega build with 6 V motor calibration prepared offline

- Set the Mega's default CPR to 897, PWM_MIN to 54 and KFF to 0.22. A valid EEPROM calibration still takes precedence over the CPR default. The motor PWM range assumes the regulated 6 V motor rail.
- Built the Arduino Mega 2560 target offline and verified the copied Intel HEX in `offline-release/guardianbot-mega-6v-897cpr.hex`. No firmware was uploaded. Loaded speed-control behaviour with the new constants remains to be measured.

## 11 Dec 2026 – PWM_MIN and KFF measured for the 6 V drive motors

- Both drive wheels lifted, regulated 6 V motor supply, 897 CPR. The test bench measured breakaway PWM 54 left and 47 right and recommends a shared PWM_MIN of 54. The deployed bench swept PWM 40, 65, 90 and 120. Left speeds were 0, 123, 225 and 363 mm/s. Right speeds were 35, 150, 266 and 407 mm/s.
- Fitted KFF was 0.228 left and 0.215 right, with a mean of 0.221 PWM per mm/s. The running fit offset was about 35 PWM. The bench recommends KFF = 0.22f. At PWM 120 the no-load speed mismatch was about 12%. Both outputs returned to PWM 0. No firmware was uploaded and neither value was applied.

## 11 Dec 2026 – One-metre drive confirmed at 897 CPR

- Team marked a 1 m path on a clear floor. With Mega build 51 and 897 CPR, the test bench reported 1000 mm (left 1010 mm, right 990 mm) and 0.2° final heading drift. The largest sampled heading change was 4.6° shortly after starting. The team confirmed that the centre of the front bumper stopped on the 1 m tape mark and was centred.
- Confirmed both motor outputs stopped at PWM 0. No firmware was uploaded and no calibration values were changed.

## 11 Dec 2026 – 90° turn check passes at 897 CPR

- Team confirmed a clear floor and a regulated 6 V motor supply. Ran the test bench’s 90° left turn and return with Mega build 51 and 897 CPR. Outbound gyro 89.641°, encoder 88.963° (ratio 0.9924). Return heading relative to start: gyro −0.439°, encoder −0.401°. Previous test at 613 CPR read 89.9° by gyro and 129.2° by encoder.
- Captured 183 samples and confirmed both motor outputs stopped at PWM 0. No firmware was uploaded.

## 11 Dec 2026 – New 6 V N20 pair calibrated to 897 CPR

- Team zeroed the encoders and turned each wheel forward one full revolution by hand. Live counts were 894 left and 900 right. Saved their average of 897 in the test bench with Mega build 51 connected. The bench readback showed 897 CPR and both PWM outputs at 0. No firmware was uploaded.

## 11 Dec 2026 – Both drive wheels give zero counts during the web motor test

- Team confirmed both wheels were lifted. Test bench v4.6 with Mega build 50 at `192.168.1.24`. Each 0.7 s direction pulse applied PWM 90 to one channel, with 0 encoder counts on both channels. The dead-zone routine found no wheel movement in its ramp to PWM 160. Peak sampled PWM was 156 on each channel, and both encoder deltas were still 0.
- The Mega link stayed up during both completed tests. Minimum reported battery voltage was 11.59 V on the ramp. Physical wheel motion and driver output voltage were not measured by the web tests. The stop command was confirmed with both PWM outputs at 0. No firmware was uploaded.

## 11 Dec 2026 – new 6 V N20 pair: PWM capped at 120 (mega_body build 51 + test bench)
- Team: the robot now has a new **6 V** N20 pair. The VNH5019s still get the full 3S pack (12.6 V full), and mega_body allowed PWM 255
  (12 V motors), so the old firmware could put about twice the rated voltage on the new motors.
- Change: `mega_body.ino` **PWM_MAX 255 -> 120** (about 5.9 V average at 12.6 V), now also applied before the slew limit; **BODY_FW_VERSION 51**
  (mega_body + mega_selftest pins.h). Test bench: Hold to run slider ±120, Find PWM_MIN stops at 120 (was 160), Measure KFF at PWM
  40/65/90/120 (was 60/110/160/210; the old levels would sit on the cap and fit a wrong KFF). Result texts updated.
- Built with PlatformIO, NOT uploaded yet. Host check not run (no g++ on this PC).
- To do with the 6 V pair (wheels in the air first): wheel directions (EEPROM reads 0xF, log said 0x2F), ENC_CPR by hand, PWM_MIN, KFF,
  speed step (KP / KI), brain top speeds. KFF 0.15 / PWM_MIN 30 / ENC_CPR 613 are the OLD 12 V motor values.
- Left VNH5019 after the OUTA–OUTB short fix: Find PWM_MIN (build 50, before this change) gave 0 mA and 0 mm/s up to PWM 160;
  right wheel started at PWM 63. Check the left driver before calibrating the left wheel.
- **Later (same day):** the motors moved to a regulated 6 V supply, so build 52 (PWM_MAX 255, PWM_MIN 54, KFF 0.22, 897 CPR) replaces this cap.

## 11 Dec 2026 (~00:00) – left motor did not turn: OUTA–OUTB short on the left VNH5019, FIXED (team)
- Test bench v4.6 at 192.168.1.24 (PC on 192.168.1.21), wheels in the air.
- Robot check: 1 FAIL, 2 WARN. Link 50 fps 0 bad, Mega firmware reported **mega_body v5.0**, battery 11.79 V, gyro noise 0.00 °/s,
  sonar 294 mm, encoders still 0/0, motor current at rest 0/0 mA, keypad OK, camera 13 fps ID 0x76.
  WARN 8 × ToF (F 366, FL 512, FR 135, LF 335, LR 301, RF 94, RR 104, back 690 mm; readings jump, RF 105 vs 94).
  WARN line array all 2500 µs and FAIL floor TCS (R 3 G 3 B 4 C 10 = dark): robot was lifted / not on white; re-check on the floor.
  Direction bits read **0xF** from EEPROM (this log's state says 0x2F): check which is right before the next drive run.
- Speed step 250 mm/s: neither wheel reached 225 mm/s. Find PWM_MIN: left at PWM 110 = 0 mm/s, **CS 6107 mA**, left encoder stuck;
  right encoder showed -53060 counts with 0 mm/s; ended "a wheel did not turn up to PWM 160". STOP pressed, KFF not run.
- Team: right side works, left motor works on its own, the left driver did not. Measured (Ω, as reported, in the guide's
  check order VIN–GND / OUTA–GND / OUTB–GND): 350 / 3600 / 3500, and **OUTA–OUTB shorted**. The team cleared the short: fixed.
- Guide: v4.6 test guide "When something fails" now has the VNH5019 driver check (motor not turning but CS reads amps).
- Not yet re-tested after the fix: speed step, PWM_MIN, KFF, the right encoder count jump.

## 10 Dec 2026 – Spare Uno N20 tester flashed

- Flashed the bench tester to the spare Arduino Uno R3 on COM9. AVRDUDE verified the flash. A USB serial check confirmed the firmware help, encoder zero and CPR commands, and a locked motor output with the bench wiring disconnected. The hand-turn measurement is pending. The [bench guide](../firmware/selftest/n20_uno_vnh5019/README.md) includes wiring and serial test illustrations.

## 10 Dec 2026 – Uno N20 bench tester, offline only

- Added a separate Uno R3 build for one Pololu VNH5019 carrier and the Uno driver profile in the shared N20 tester GUI. The [bench wiring and encoder test guide](../firmware/selftest/n20_uno_vnh5019/README.md) covers the USB-only hand-turn test, powered bench wiring and the Uno upload command.
- Compiled for Uno. Offline tests with mocked pin inputs and serial frames checked quadrature counts, CPR, driver locking, watchdog stops and desktop handling of Uno and Mega telemetry. No device was flashed and no hardware measurements were taken.

## 10 Dec 2026 – ChatGPT firmware candidate, offline only

- Isolated checkout `Final/chatgpt`, branch `chatgpt/offline-fixes`, based on handoff commit `0d84677`.
- Section 2 floor readings can correct camera readings and confirm all counted tiles. Uncertain or missing camera views trigger a direct visit. No timeout creates a colour reading.
- Mega build 51 flags fresh range conversions using an optional extension within the existing packet size. The brain ignores out-of-range values when mapping and scans disputed boundaries from the reachable side.
- Failed maze navigation stops the mission and retains saved clues. Section 3 clears maze sensing and checks board evidence, movement results and arrival before reporting completion.
- The web build sends run snapshots from a separate HTTP task. The control task handles the stop request. Dashboard tuning, test commands and OTA are available while idle. Startup reads the previous RTC log before producing new messages.
- Offline regression checks in `offline-tests/` cover sensor evidence, saved maps from runs 11 and 16, clue retention, board decisions, failed motion, snapshot isolation, restart evidence and three mocked Section 3 runs. Build and test logs are in `offline-build/`. USB instructions and binaries are in `offline-release/`.

## 10 Dec 2026 (~22:00) – ERROR: wheels do not move at all (runs 17-19); run 19 stopped by Claude after 20 s
- Runs 17 / 18 (camera session) and 19 (`--start --full`, brain v4.6x18 + floor < 60, 1f710cd): the start turn runs 12 s with PWM L -196 R +196 (runs 17/18: +-208), gyro peak 1-8 deg/s, encoders stay at eL -4 eR 0. Run 16's Section 3 turn (PWM 208, 5 deg/s) was the first sign.
- Link true, battery 11.37 V read by the Mega, so the Mega and its battery sense are alive; BOTH motors get no drive -> a shared cause: VBAT to the two VNH5019 carriers (fuse / switch / plug / VNHP wires), the shared GND, or the carriers themselves. Not a code change (same brain drove fine in run 16's maze).
- Next: wheels in the air, check VIN on both VNH5019s with a multimeter while /api/wheels drives them; re-seat the battery plug and the motor power wires.

## 10 Dec 2026 (~21:15) – camera run 16 (v4.6x18, locked camera, CAM_TILES 1): 0 tiles, maze cut off at c6, watchdog restart in Section 3
- Log `docs/runs/2026-12-10_v46x18_cam_run16.*`. 159 s exploring c1-c6 only; the map closed every c6/c7 edge, so "no path?? stuck at c6 r4" -> Section 2 ended at 160 s with blue=0 green=0 (no tile at all, the floor TCS gave none either) -> all Section 3 clues unusable.
- Camera means per cell (last screen): hues all over, saturation 0-27 %, one cell 40 % (c4 r1 = a real blue tile, but under 12 votes?). The locked camera made the floor dark but the cell means still do not separate the tiles.
- Section 3: a +20 deg turn timed out at 12 s with PWM 208 (5 deg/s, stuck), then WATCHDOG restart at ~265 s (heap 13 KB, largest block 7.7 KB).
- Open: why the c6/c7 edges were all closed (no wall there in the maze) and why even the floor sensor decided no tile. Robot handed to the camera session for its /api/camraw upload.

## 10 Dec 2026 (~21:00) – v4.6x18 uploaded: camera tiles ON again with the camera session's locked camera (v4.6x17, f30362a)
- Team choice: "Camera tiles on". CAM_TILES 1 + CAM_LOCK 1 (auto exposure / gain / WB off after 1.5 s; bright 5, contrast 0x40, exposure 255, gain 101) + new hue limits (blue 195-290 sat >= 15 %, green 95-170 sat >= 25 %, max < 40 = floor). OTA upload OK, host check OK.
- Parked check through /api/camtxt after boot: the floor is dark ('.'), a few single 'G' pixels (cell means should remove them). Not yet run. (The version text still says "maze tiles from the floor sensor again" from v4.6x16: wrong, fix at the next upload.)

## 10 Dec 2026 (~22:30) – camera run 17 (v4.6x18 + camraw): stopped at 62 s (team power-cycled); floor limit raised to 60
- Log `docs/runs/2026-12-10_v46x18_cam_run17.log` (17 lines). Started with s1_run_logger --start --full --live.
- The +180 turn at the start took 12 s with PWM +-208 but gyro peak 1 deg/s: the robot did not turn ("link lost - waiting for
  the Mega" logged before the run). Then the team switched the robot off and on (restart reason "power on").
- One camera tile: GREEN at c1 r3 = false: black floor mean 26/39/25 (green-tinted under the locked camera; brighter frames voted green).
- Fix: colour.h classify() floor below max 60 (was 40). Tiles measured max 89-149, floor 26-45. cam_live.html same rule. Uploaded OTA.

## 10 Dec 2026 (~22:00) – PC camera live view (brain v4.6x18 + /api/camraw), uploaded by USB (team)
- Team's request: no picture stream on the robot page; watch what the robot sees on the PC instead.
- Brain web: `/api/camraw` = the 48x32 brain picture as raw RGB565 (3072 bytes, static buffer, CORS open, gains in header X-Cam).
  The robot page's camera card is hidden and its BMP refresh is off.
- PC page: `firmware/tools/cam_live.html` (open the file in Chrome/Brave, robot IP, Start): picture + colour classes with the same
  rule as colour.h (keep in step), pixel counts, click a pixel for RGB / hue / sat / class. Polls every 700 ms, one request at a time.
- Wi-Fi OTA failed twice (stopped mid-transfer / no answer); USB upload (COM12, env esp32s3_brain_web) worked. Checked: /api/camraw 200, 3072 bytes.

## 10 Dec 2026 (~21:30) – camera LOCKED (v4.6x17): auto exposure / gain / white balance off, new hue limits (team + camera session, test bench on the real maze)
- Test bench Camera tab, robot parked in the maze view, arena light. The team's settings: all auto OFF (AWB, AGC, AEC, auto UV),
  saturation 1.0, tint 0, brightness 5, contrast 64, exposure 255, gain 101.
- Measured (/api/grid 48x32, after camGain 1.07/1.05/1.00):
  - black floor alone: ~26/19/17, value ~10 %, no pixel blue or green (with auto ON before: hue 170, sat 30 % = read as GREEN)
  - near tiles: blue 59/64/89 hue 230 sat 33 % (pixels 200-285, sat >= 20 %); green 50/149/59 hue 125 sat 66 % (pixels 117-136, sat >= 50 %)
  - far tiles (~50 cm): blue hue 229 sat 27 % (209-254, sat >= 17 %); green hue 118-124 sat ~60 % (108-166, sat >= 39 %); beige wall 179/148/127 hue 24
  - The old rule (green 135-185) missed the locked green (125): that is why "green not recognised".
- Firmware: `cam_ov7670.h` CAM_LOCK 1: camera starts with the auto loops, waits 1.5 s, then writes COM8 0xE0, COM13 0x00,
  0x55 = 5, 0x56 = 0x40, 0x10 = 255, 0x00 = 101. `colour.h` classify(): max < 40 = FLOOR; BLUE hue 195-290 sat >= 15 %;
  GREEN hue 95-170 sat >= 25 %. Brain look(): per-frame grey-world off when CAM_LOCK (it pulled a green cell towards grey).
  Test bench Camera tab defaults / Reset = these locked values.
- Checked after a reboot with the new test bench (locked at boot): blue tile hue 230 sat 39 % val 40 %, green tile hue 135 sat 61 % val 46 %,
  floor val 15 % (a bit brighter than the manual test: the white balance settles on the boot scene).
- Not yet tested: brain v4.6x17 in a maze run, board look (Section 3) with the locked camera. Exposure 255 is the slider max; if the
  arena light is darker on the day, check the tiles again on the test bench.

## 10 Dec 2026 (evening) – Section 3 line following CONFIRMED on the tape centre (team)
- The team confirms that Section 3 now drives on the line centre (v4.6x8 line following, in every build since v4.6x10). Steps steered on the tape: run 9 90 %, run 10 62 % (extra inspection legs), run 11 89 %.

## 10 Dec 2026 (evening) – Section 3: run 10 ToF inspection found 0 pieces with 4 on the board (team) -> inspection log lines
- Run 10: the team confirms the pieces were on the board, but the camera saw nothing and the ToF inspection counted 0 (run 6, same code, found 4). The passes ran where expected (pose y 2.93 / 3.19), and the side ToFs worked in the maze (1986 ToF-centred steps). The cause can't be found from the log.
- Change (log only, no behaviour change): after each inspection pass, the log shows the step count, how many side-ToF readings (LF/LR/RF/RR) were under 20 cm, and each sensor's minimum. After both passes it shows the hits for positions 1-9 (3 hits = occupied).
- Next run with the ToF inspection: read these lines to see whether the ToFs saw the pieces (then the hit-to-cell match is wrong) or not (sensor/height/timing).

## 10 Dec 2026 (~20:15) – camera run 15 (v4.6x15, started on the robot by the team) stopped: camera cell means = noise; v4.6x16 = floor sensor tiles again
- Run 15 (only the .map was saved; the live logger was closed hard): the terminal view (`--live --cam`) worked. Per-cell camera means had random hues at 1-29 % saturation; the maze ended early (~149 s) and Section 3 got "clue 4 value 0 unusable". Team: "this is not working, stop".
- v4.6x16: CAM_TILES 0 (floor TCS tiles, as in the good runs 8 / 9 / 11), keeps the terminal live view and no camera pictures during runs; merged the Section 3 inspection log (5389a99). Host check OK. Camera work moved to the camera session (parked bench test). Not uploaded yet (the camera session has the robot).

## 10 Dec 2026 (~19:45) – camera run 14 (v4.6x14): no crash in 109 s, but the camera decided NO tiles -> v4.6x15 camera as text in the terminal
- Log `docs/runs/2026-12-10_v46x14_cam_run14.log` (stopped by the team at 109.8 s). Run 13 before it crashed (panic) 21 s in; a serial monitor on the S3's USB could not catch a crash (the USB port drops on every reset); 4 RST starts were clean.
- Per-cell mean colours: noise gone, but tile means (mixed with floor at the edges, washed-out OV7670 colour) fall under the 20 % saturation limit -> no tile. The OV7670's tile colour is at the noise level.
- v4.6x15: /api/camtxt = the 48 x 32 camera picture as text (B / G classified, else brightness ramp; static buffer, no String); /api/maze adds the camera mean per cell. `s1_run_logger.py --live --cam` shows the picture + per-cell hue / saturation in the terminal every 2 s.

## 10 Dec 2026 (~19:00) – v4.6x13 run 13 never started: S3 watchdog restarts every 50-130 s while the web page was open -> v4.6x14 + terminal live view
- v4.6x13 uploaded by USB (OTA had failed). "start: ok" but the robot did not move: S3 start reason WATCHDOG, again and again (uptime 50-130 s); lowest free heap fell 18 KB -> 6.4 KB each time. Open web pages polled the 48 x 32 camera pictures (/api/cam.bmp x2 each second) + status + maze.
- Team: "do a terminal version without the web live, it is slow". v4.6x14: the main page shows the camera pictures only while idle and a box is ticked. `s1_run_logger.py --live`: live text maze (walls, tiles, robot ^ > v <, route *, END) + the newest log lines in the terminal every 2 s, from /api/maze (~400 bytes).
- Uploaded over Wi-Fi; no restart in the first 77 s with no page open.

## 10 Dec 2026 (~18:30) – brain v4.6x13: camera maze votes from one MEAN colour per cell (+ grey-world per frame), not per pixel
- Team: do the maze with the camera. Run 12 showed per-pixel votes = random blue / green on the black floor (dark-pixel noise + colour cast).
- Now: every pixel on a cell's middle (inside 0.36 cell) is added up; one judgment per cell per frame from the MEAN colour (4 votes; 3 agreeing frames decide). Grey-world per frame (with >= 3 cells in view, gains 0.7-1.4) removes the floor's colour cast. Left 2 picture columns (purple stripe) skipped. A cell needs >= 6 pixels (CAM_CELL_MIN_PX). Grey / unsure mean = floor vote. Tile log lines now show the votes and the camera mean colour.
- Host check OK. Not uploaded yet (robot off the network), not tested.

## 10 Dec 2026 (~18:00) – v4.6x12 camera run 12, watched live: stopped by the team at ~180 s, 21 camera tiles (most false); the black floor is not black to the camera
- Log `docs/runs/2026-12-10_v46x12_cam_run12.log`. Team screenshots of the live page: the classified picture is full of random green / blue on the black floor + the blue left-edge stripe.
- Why (numbers from /api/cam.bmp): with auto exposure the black floor comes out at 45-55 % brightness (as bright as the tiles: green 42 %, dark blue 46 %), with a colour cast that changes with the light. Dark pixels are only 6-9 steps of the 5-bit RGB565 channels, so 1-2 steps of noise = 15-30 % "saturation" in a random hue. The tile signal (max - min about 30 of 255) is about the same size as that noise (about 20-25). The hue rule cannot separate them.
- Floor sensor only (runs 8, 9, 11): 0 false tiles. Camera tile votes: not usable on this camera without locking exposure / white balance and much stricter limits.

## 10 Dec 2026 (~17:30) – v4.6x11 full run 11 (floor sensor tiles, live maze view): team "the run went well"; MISSION COMPLETE 436.6 s -> v4.6x12 camera run with live camera
- Log `docs/runs/2026-12-10_v46x11_full_run11.{log,track.csv,map,html}`. Tiles: BLUE c2 r3, c4 r1, c7 r4; GREEN c5 r3, c9 r1 -> 5 of 6 right, 0 false (BLUE c8 r2 missed again). Explored 305 s.
- Stuck twice at c8 r2 heading west again (268-275 s) -> edge marked wall. The c7 r2 / c8 r2 wall keeps being seen as open: c8 r2 is never entered, which is also why its blue tile is never read.
- Section 3: END 436.6 s, line following 1053 of 1187 steps on the tape (89 %).
- Team: rerun Section 2 with the camera, watched live -> v4.6x12: CAM_TILES 1 + live camera (48 x 32 raw + classified, /api/cam.bmp ~1 /s) on the main page.

## 10 Dec 2026 (~17:00) – brain v4.6x11: live Section 2 maze view on the web page; CAM_TILES 0 again
- Team asked to watch the maze run live, like the simulation. New card "Section 2 maze (live)" on http://192.168.1.24: walls (sure / open / unknown), decided tiles, planned route, robot pose; /api/maze (~400 bytes, polled once a second, also during a run).
- CAM_TILES back to 0 (floor sensor tiles only): run 10's camera votes were 2 right, 14 false (picture docs/runs/2026-12-10_tiles_floor_vs_camera.html).
- Uploaded over Wi-Fi, page checked in a browser. Not run yet.

## 10 Dec 2026 (~16:30) – v4.6x10 full run 10 (camera tile votes ON): MISSION COMPLETE 421 s but the camera made 11+ false tiles; maze answer right only by luck
- Log `docs/runs/2026-12-10_v46x10_full_run10.{log,track.csv,map,html}`. One "link lost" at 285.8 s.
- Maze explored in 219.5 s (faster: the camera looks ahead; ToF-centred steps 1986). The camera decided 16 cells: BLUE c1 r1, c2 r2, c3 r2, c4 r1, c5 r1, c5 r4, c6 r2, c7 r1, c7 r4; GREEN c1 r2, c1 r3, c2 r1, c3 r4, c4 r2, c4 r3, c9 r2. 11 were dropped as "not a dead end".
  Counted: BLUE c1 r1 (false), c2 r2 (false), c4 r1, c7 r4; GREEN c2 r1 (false) -> blue=4 green=1 -> BLUE. Team truth: BLUE c2 r3, c4 r1, c7 r4, c8 r2; GREEN c5 r3, c9 r1 -> only 2 of 6 right, 4 missed, 3 false.
  c7 r2 / c8 r2 now has the wall on both sides.
- So the hue rule that was right on the test bench sheets is NOT right in the maze: most likely the black maze floor / shadows / walls at a distance pass as blue (hue 215-280) or green with >= 20 % saturation. Needs camera pictures from inside the maze before the camera votes again.
- Section 3: clue 4 "value 4 unusable" (from the wrong green count); camera board look saw nothing; ToF inspection 0 occupied; picked BLUE, winning move 6 (6-5-4), released at (1.50, 2.75); END 421 s; line following 1365 of 2195 steps on the tape (62 %, run 9: 90 %).

## 10 Dec 2026 (~15:30) – v4.6x8 full run 9 (both sections' code, floor TCS tiles): MISSION COMPLETE 481 s; 2 tiles missed; line following 1179 / 1307 steps -> v4.6x10 CAM_TILES 1
- Log `docs/runs/2026-12-10_v46x8_full_run9.{log,track.csv,map,html}`. One "link lost" at 20.5 s.
- **Team: "this run went perfectly"** (watched at the arena). v4.6x10 (CAM_TILES 1 + Section 3 part-look colours, merge 6c30446) uploaded over Wi-Fi after it: READY, link up, 11.26 V.
- Maze explored 296 s, ToF-centred steps 2825. Tiles: BLUE c2 r3, c7 r4, c4 r1; GREEN c9 r1. Missed BLUE c8 r2 (also missed in run 8) and GREEN c5 r3 (found in run 8). blue=3 green=1 -> BLUE (correct).
- After exploring: 2 wiggles at c8 r2 -> "stuck twice ... edge marked as wall" (v4.6x6 guard) and it went on.
- Section 3: camera board look (pitch 10.3 deg) saw "6:G 7:G" -> incomplete, ToF inspection decided; picked BLUE, winning move 7, released at (1.10, 2.75), END 481 s; line following on the tape for 1179 of 1307 drive steps.
- Team: the robot still drives into every cell -> v4.6x10 CAM_TILES 1 (camera looks into cells 1-2 away; hue classify). Section 3 session asked to use the camera wherever S3 can.
## 10 Dec 2026 (~16:00) – Section 3 camera use (for v4.6x10, team: full run with the camera)
- Run 9 (v4.6x8, hue colours): the camera board look found the pieces for the first time (". . G / . B B / . G .").
- Section 3 already asks the camera first (board look from the exit junction) and uses the ToF inspection only if it does not see all 4 pieces. Change: the colours from a PART look are no longer thrown away. When the ToF inspection finds a piece the clues did not explain, the camera's colour for that position is used first; only then the old guess. Before, with both colours missing, the robot guessed (there is no front colour sensor).
- Nothing else in Section 3 can use the camera: the clues come from Section 2, and picking/placing are on fixed positions.

## 10 Dec 2026 (~15:00) – brain v4.6x8: Section 3 real line following (not on the robot yet, not tested)
- Problem (team, runs 5/6/8): Section 3 follows the line but not on its centre. The line array is fine (bench check v4.6x3). Cause: `driveLine()` steered to the MAP line; the line array only nudged the pose (`lineCorrect()` 25 %). A heading error of ~2 deg then leaves ~1 cm off the tape.
- Change: on a Section 3 map segment, driving forward, with the line seen and no crossing under the array (1–5 dark channels, heading within 20 deg), the cross-track error comes from the tape (`m - LINE_X * sin(e)`). A small integral (gain 15, max 0.3 rad/s) removes the offset. At crossings / no line / reversing / pockets / board approach (follow=false): the map, as before. Ends, crossings and turns still come from the map.
- Only on while `lineFollowS3` is set: after the Section 3 line calibration until the END. Section 1/2 and the web truth-test drive are unchanged. The ToF board inspection still steers on the map (it was not changed).
- Log: the END line now says "line following: N of M drive steps on the tape".
- Walls (team question): Section 3 does not need its walls. There are no wall pose fixes in Section 3, and the ToF board inspection only counts hits within 20 cm of the robot AND 6 cm of a board position. Adding them does no harm.
- Camera board look (same version): with the v4.6x9 hue rule, blobs under 6 pixels are dropped (was 2: green specks on black line edges) and the 2 left-edge picture columns are ignored (false blue stripe). A piece is ~50 px at 1 m. Board look still needs all 4 pieces, else the ToF inspection decides.
- Host check OK. Built on v4.6x7 (Section 2 branch e000975 + run 8 log); later merged with v4.6x9 colour.h (hue-based classify(), Section 2 branch ec4e4e1).

## 10 Dec 2026 (~15:00) – camera colours checked on the test bench with the team's sheets -> hue-based classify() (v4.6x9 colour.h)
- Test bench Camera tab on home Wi-Fi (http://192.168.1.24). Sheets (team photo): green, maze DARK blue, light blue. Camera, defaults (AWB on, sat 1.0):
  green hue 165 deg / sat 28 %, dark blue 255 / 31 %, light blue 196 / 41 % (real sheets ~150 / 235 / 197 deg, 70-90 % sat). Hue right, saturation washed out.
- Saturation x1.5 / x2 made everything yellow-green: the colour matrix (0x4F-0x54) clips at 255 (0xE4 x 1.12). Slider capped at 1.1. Tint slider added (matrix rotation + sign register 0x58); not needed (hues are right).
- Team: the maze tiles are the DARK blue. Old classify() (B > 1.5 G + 15) never fired -> new rule: BLUE hue 215-280, GREEN 135-185 (sat >= 20 % / 18 %), red = FLOOR, dark (< 50) = FLOOR, the rest (light blue, grey, white) JUNK.
- Seen on the test bench grid: the Section 3 blue piece -> blue, green pieces -> green. Some false blue in the picture's left edge column (purple stripe) and green specks on black line edges. Camera tile votes in the maze stay OFF (CAM_TILES 0) until a run checks them.

## 10 Dec 2026 – test bench: live camera tuning on the Camera tab (team request; the brain /cam page lagged)

- `esp32s3_testbench`: new card "Camera tuning (live)": on/off for auto white balance / gain / exposure / UV saturation, sliders saturation (× colour matrix 0x4F–0x54), brightness 0x55, contrast 0x56, manual exposure 0x10 and gain 0x00; "Settings in use" line to copy into the firmware defaults; "Back to firmware defaults" button.
- A click on the live picture reads a 5×5 patch: RGB, hue, saturation, value (select "sets a lens FOV mark" for the old FOV measurement).
- New `/api/camreg?r=&v=` writes one OV7670 register (write-only bus, 0x12 reset refused). Settings are lost on restart. Ported from the Section 2 brain /cam page (e000975).
- Host check passes; page script checked in a browser. Not flashed yet: the test bench needs a USB upload, then re-flash the brain.
## 10 Dec 2026 (~14:30) – v4.6x6 full run 8: SECTION 2 PERFECT (team) + Section 3 complete, MISSION COMPLETE at 448.6 s
- Log `docs/runs/2026-12-10_v46x6_maze_run8.{log,track.csv,map,html}`. S3 started after a BROWN-OUT (E1); one "link lost" at 47.7 s; one "turn slipped" 15 mm.
- Maze explored in 321 s, ToF-centred steps 3224, no wiggles, no stuck loop. **Tiles: BLUE c2 r3, c4 r1, c7 r4; GREEN c5 r3, c9 r1** -> blue=3 green=2 -> BLUE. No false tiles (good white balance 89/89/101 + v4.6x5/x6). BLUE c8 r2 (team truth) was read as floor - majority unchanged.
- Section 3: clues -> positions 3/2/5/4, camera board look saw nothing (ToF inspection decided), picked BLUE, winning move 7 (7-5-3), released at (1.10, 2.75), END 448.6 s.
- Team: the Section 3 walls are not built on the test arena; they want line following after the piece is placed. Passed to the Section 3 session (with this run's data).

## 10 Dec 2026 (~14:00) – v4.6x5 maze run 7: right tile so far (BLUE c2 r3), then stuck 75 s at c4 r2 in a +1 deg turn loop -> v4.6x6
- Log `docs/runs/2026-12-10_v46x5_maze_run7.log` (66 lines; stopped by web STOP at 156 s). White balance 89/89/101 (good). S3 started after a BROWN-OUT (E1) again.
- Up to 80 s: entrance x 0.220, entered c2 r3, **tile BLUE c2 r3** (correct), no false tiles.
- From ~80 s at c4 r2 (x 1.008, y 1.705, heading west): turn +1 deg, no drive, turn +1 deg ... for 75 s; the robot stood still. My v4.6x3 change reset the stuck timer after EVERY turn, so the 6 s "no progress" guard never fired.
- **Brain v4.6x6**: the stuck timer is reset only after a real turn (> 0.3 rad); stuck twice in the same cell + heading -> that edge is marked as a wall and the plan changes. Host check passes.
- Team asked for the status on the OLED: Mega build 50 has the OLED redraw switched off (team, 9 Dec, wobble) -> needs a Mega change, asked the team.

## 10 Dec 2026 (~13:30) – v4.6x4b maze run 6: maze + Section 3 complete (535 s), but 25 false tile readings (bad white balance) -> v4.6x5 rejects a dim white
- Log `docs/runs/2026-12-10_v46x4b_maze_run6.log` (+ track, map, **`.html` picture** from the new `firmware/tools/run_plot.py`). S3 started after a BROWN-OUT restart (E1). Battery 11.3 V.
- Maze explored in 348 s, ToF-centred steps 3433, **no "wiggle"** (v4.6x3 fix works), one "turn slipped" 23 mm. It entered c2 r2 / c2 r3 this time.
- **Tiles wrong**: 25 tile readings, 17 thrown out by the dead-end filter, 8 counted (4 blue, 4 green; maze has 3 blue + 2 green). Cause: the floor white balance was the team's 2nd key-4 press, 40/30/31 (good white paper = 85/80/99) - against that dim white the black floor scales up to "bright, not blue" = GREEN or bluish = BLUE. Majority still BLUE (right by luck).
- Section 3: board seen by ToF inspection (G . B / . B G / . . .), winning move position 6 (6-5-4), piece released, END zone at 535 s, MISSION COMPLETE. Camera board look saw nothing (pitch 9.7 deg).
- Camera check on the real tiles (/cam, v4.6x4b): the shiny blue tile looks pale grey-green (127/150/132), 0 blue pixels -> team decision: tiles from the floor TCS only (CAM_TILES 0 stays).
- **Team's ground truth for the tiles (run 6 picture):** BLUE c2 r3, c4 r1, c7 r4, c8 r2; GREEN c5 r3, c9 r1. Run 6 wrong: GREEN c1 r1, GREEN c2 r2, BLUE c2 r1 (false), BLUE c4 r1 missed.
- **Brain v4.6x5**: whiteBalance() refuses a floor white below 60 counts per channel (keeps the old one, logs "REJECTED", OLED + 3 beeps). Host check passes; not uploaded yet.

## 10 Dec 2026 (~12:45) – line array checked OK; brain v4.6x4: camera page /cam (live 48x32 view + classified view + tilt slider)
- `/api/col` line check (v4.6x3 on the robot): white = all 8 channels 2364-2480 (no dead channel); centred on the line = channels 4-5 black, offset 0.0 mm; robot 1 cm left = channels 3-4, offset -9.5 mm (right size and sign). So Section 3's off-centre driving is not the sensor: Section 3 drives the map line and only nudges the pose (lineCorrect 25 %) -> proposed: real line following on straight segments (not done yet).
- **v4.6x4b**: the team found the 48x32 page not good enough -> the test bench's full picture ported (cameraTask grabs the 160x120 frame too while /api/frame was asked in the last 2 s; `/api/frame` = test bench format, idle only; page draws it on a canvas, 300 ms). First upload put the 38 KB frame buffer in internal RAM -> the S3 never came back on Wi-Fi (not even after RST); moved to PSRAM, USB upload, works.
- **v4.6x4** (web build only): `http://192.168.1.24/cam` - live brain camera picture (~1.6 fps), the same picture as classify() sees it (blue / green / grey floor / black junk), camPix counts, and a tilt slider (rad above the maze view, idle only). Uploaded over Wi-Fi at 11.5 V.

## 10 Dec 2026 (~12:20) – v4.6x2 maze run 5: NO wall hits (team: "very good improvement", only light touches); 4 of 5 tiles; c2 r2 / c2 r3 never visited -> v4.6x3
- Log `docs/runs/2026-12-10_v46x2_maze_run5.log` (+ track, map). Battery 11.6 V, cruise 0.25. Maze explored in 244 s: **tile BLUE c4 r1, BLUE c7 r4, GREEN c5 r3, GREEN c9 r1** (floor TCS only) -> "explored. blue=2 green=2"; ToF-centred steps 2435. Then went on into Section 3 (435 s in all). One "turn slipped" 64 mm at 296 s (Section 3).
- Team: no wall hits, small touches. Robot passed c2 r2 and c2 r3 without checking them (the third blue tile is missing).
- Log: 11 × "wiggle, no progress" - every one right after a slow 90/180 deg turn (3-6 s at 0.6 rad/s): the turn time counted as "no progress", the robot backed up 20 steps for nothing.
- Team: in Section 3 the robot follows the line but **not on its centre**. Section 3 drives the map path and corrects the pose from the line array (lineCorrect, 25 %/reading); the log says "line sensors calibrated: white=2448 black=0" - black 0 = a channel that never discharges (dead/disconnected?) would always read "line" and bias the offset; the array order (left/right) is also unchecked. v4.6x3 adds the 8 line values + offset (mm, + = left) to `/api/col` for a bench check.
- **Brain v4.6x3**: lastMove reset after each maze turn; in TCS mode a possible tile box = undecided cell with < 3 sure openings (was < 2); the maze map (cell colour + N/E/S/W walls) printed in the log after "explored". Host check passes; not on the robot yet.

## 10 Dec 2026 (~12:00) – brain v4.6x / v4.6x2: ToF wall centring in the maze; maze tiles from the floor TCS only (camera off for tiles)
- **v4.6x**: maze legs steer on the side ToF pairs (both sides: equal distances; one side: 0.119 m from the wall face; none: map line as before). Both ToFs of a pair must read < 15 cm and agree within 3 cm; heading within 20 deg of the leg. Not in enterMaze. Count logged at the end ("ToF-centred steps"). New web check `/api/col` (floor TCS raw/RGB/class, camera average + pixel class counts).
- **Colour calibration on the real maze** (team added a light cover around the floor TCS, cut so its LEDs reach the floor; white balance key 4 on white paper): white raw 85/80/99. Blue tile ~27/29/65 -> BLUE 4/4. Black floor ~15/16/20 -> floor. **Green tile (shiny film) reads grey at most spots** (42/48/41, 123/120/100; best spot 69/92/39, G only 1.3 x R). Camera (lower-middle average and pixel classes) did not see green at all and counted ~20 BLUE pixels while facing green; black floor reads ~91/110/99 in the camera.
- colour.h classifyTcs green rule loosened to G >= 50, G > 1.2 R, G > 1.8 B (copied to the test bench).
- **v4.6x2**: `CAM_TILES 0` (config.h): camera tile votes off. floorColour(): in the maze, anything not dark, not white (< 230) and not bluish = GREEN. Exploration goal = stand IN each undecided possible dead end and decide it on the TCS votes (~0.3 s), instead of looking at it with the camera from 1-2 cells away. Host check passes; not run in SIL or on the robot yet.
- Cruise speed 0.25 m/s in this build. Uploads: Wi-Fi OTA failed twice at 11.05 V (battery low), USB worked.

## 10 Dec 2026 (~11:00) – cruise speed V_MAX 0.30 -> 0.25 m/s (team: a bit slower)
- Set live on the robot (v4.6s5, /api/set vmax; lost on restart, not saved in prefs) and as the code default in `esp32s3_brain/config.h` (web/competition build) for v4.6w. Turn speed / acc unchanged.

## 10 Dec 2026 (~10:50) – TRUTH-TEST SESSION END: state handed to the new Section 2 session

- **Robot runs brain v4.6s5** (web build `esp32s3_brain_web_ota_home`, 192.168.1.24) = v4.6s + R_WHEEL 21.8 + /api/drive,/api/wheels + maze-entrance x fix + maze centring (12 deg cap). Mega build 50 (unchanged).
- **Calibration in use:** ENC_CPR 613 (confirmed), R_WHEEL 0.0218 (was 0.0215), HALF_TRACK 0.0645, GYRO_K_CCW 1.0141 / CW 1.0011, ToF offsets mm F FL FR LF LR RF RR B = -5 -32 -10 -10 -38 -19 -10 -63, VBAT_CAL 0.786, dir bits 0x2F, KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30, motion acc 0.20 / brk 0.90 m/s^2, turn spin-up 1.5 rad/s^2, turn speed 0.60 rad/s.
- Ground truth: battery −0.8 % vs multimeter; encoders 615.6 / 615.0 ticks/turn (613 ok); motors L = R within 0.3 %; gyro drift −0.18 deg/min.
- Ground truth: drives were 0.9–2.2 % short with 0.0215 → R_WHEEL 0.0218 → 1013 vs 1015 mm (−0.2 %); spins +90 / −90 / 180 / 360 within 1 deg (gyro scale ok); 0.5 m square 11 mm / 2 deg after 2 m.
- Open drive issue: 15–35 mm left drift per 1 m drive (early ~2 deg yaw); right encoder 0.6–1 % low forward. S3 5 V: 0.4 V drop in the wiring (brown-outs) – solder + 470–1000 uF still to do.
- Section 1 run 8: done in 136.8 s, end 1 cm off, map 0–1.7 cm on the real boxes; touched boxes 8 and 1 (legs 25 / 61 mm from them) – handed to the errors session.
- **Open maze problems:** (1) runMaze keeps hitting walls: runs 2–4 had 4 / 2 / 12 "wiggle, no progress" (run 4 = 12 over 277 s, two "turn slipped" 48 / 12 mm); centring (v4.6s4/s5) not proven yet; (2) front ToF / sonar never stop it before the wall (3.6 cm stop not reached); (3) **camera saw no tiles: "explored. blue=0 green=0"** with 3 blue + 2 green on the maze; (4) "link lost" once in run 4 (106 s); (5) pose jumps (0.5 m in run 1) after hits. Track is only every ~3 s – log faster to diagnose.
- Tools for the team: `firmware/tools/truth_gui.py` (guide `docs/GuardianBot_ground_truth_guide.md`), `s1_run_logger.py --start [--full]`, `s1_map_check.py`.

## 10 Dec 2026 (~10:45) – brain v4.6w = truth-test maze work (v4.6s2-s5) merged with the hand-off branch (v4.6v) on branch `section2`

- One code base for Section 2: light web page, escape-zone fix, R_WHEEL 21.8, truth-test drive, maze-entrance x, maze centring capped at 12 deg. Builds; not on the robot yet (robot runs v4.6s5).

## 10 Dec 2026 (~10:45) – v4.6s5 maze run 4: whole maze explored in 247 s, still 12 wall pushes, camera saw no tiles

- Log `docs/runs/2026-12-10_v46s5_maze_run4.log` (+ track). 277 s until the S3 restart (stop). 12 × "wiggle, no progress", "turn slipped" 48 mm at 117.7 s, "link lost - waiting for the Mega" at 106.2 s, **"explored. blue=0 green=0 -> BLUE" at 246.8 s** (tiles not seen). Team's hit list for this run not recorded.

## 10 Dec 2026 (~10:35) – v4.6s4 maze run 3: hit the LEFT wall of c4 r3 -> v4.6s5 caps the centring at 12 deg

- Log `docs/runs/2026-12-10_v46s4_maze_run3.log` (+ track). Start x 0.215 (right). Up column 1 to row 4, east to c4, south; 2 × "wiggle, no progress" (38, 57 s; was 4 in run 2). Team: **hit the left wall of c4 r3**, STOP at ~95 s.
- Track 78.8–81 s: after the turn to west (-180) the robot drove at heading -146, ~35 deg off the leg, then two fast correction turns (+56 / -41 deg at 142–159 deg/s). The v4.6s4 centring (12 × cross-track, up to 1.5 rad/s) swings the robot hard when the pose jumps (wall fixes / sideAlign) - not proven which jump from the 6 s track.
- **Brain v4.6s5**: mazeSteer() only bends the wanted heading by 3 × cross-track, **at most 12 deg**, and holds it with 4 × heading error (max 1 rad/s).

## 10 Dec 2026 (~10:20) – v4.6s3 maze run 2: start right (x 0.214), then hit the RIGHT wall of c6 r3 -> brain v4.6s4 maze centring

- Log `docs/runs/2026-12-10_v46s3_maze_run2.log` (+ track). Start "maze entrance x: left ToF 0.051 -> 0.214 (gap wall) or 0.119 (arena wall): using 0.214" - the v4.6s3 fix works.
- Explored up the left side to row 4 and east to c6; 4 × "wiggle, no progress" (46, 90, 111, 128 s). Team: **hit the right wall of c6 r3**; team pressed STOP at ~140 s.
- Track: after the east leg + turn south (95–101 s) the pose was x 1.508 = **3.8 cm east of the c6 centre (1.470)**; the south leg kept that offset (body half-width ~74 mm -> ~1 cm from the wall, plus any heading drift) and touched the right wall.
- Cause: runMaze() / enterMaze() drove every leg with setVW(v, 0): **no heading hold and no centring** (Webots robot drives straight, the real one does not). **Fixed in brain v4.6s4**: mazeSteer() = driveLR(v, 4·heading error + 12·cross-track error to the cell-centre line), the same gains as driveLine() in Section 1.

## 10 Dec 2026 (~10:00) – v4.6s2 maze run 1 (start at the maze entrance): drove into the left wall of c2 r1, stopped by STOP

- Log `docs/runs/2026-12-10_v46s2_maze_run1.log` (+ track); maze layout from the team `docs/runs/2026-12-10_maze_layout_team.png`. Robot placed centred in the S1 exit gap (~22 cm from the left wall), ~5 cm past the gap line, facing the maze.
- "starting at the maze entrance" but **start x = 0.311 m, real ~0.22 m: 9 cm off = 0.101 − 0.006**, i.e. the left ToF saw the arena wall (x 0.006) where whereAmI() assumes the gap/maze left wall (x 0.101) - at that spot there is no wall beside the side ToF.
- With x 9 cm too big the brain believed it was already at the c1/c2 edge, turned east in row y 1.705 and drove for the next cell: **hit the left wall of c2 r1 (team)**. Front ToF / sonar never went under the 3.6 cm stop -> 10 × "wiggle, no progress for 6 s" (20–80 s) pushing on the wall; at 87 s the pose jumped 0.5 m in y (lost). Team pressed STOP (web STOP).
- **Fixed in brain v4.6s3** (OTA, 10 Dec): whereAmI() computes x from the left ToF against both the gap wall (0.101) and the arena wall (0.006) and takes the one nearest the gap middle (0.22); logs "maze entrance x: ...". Front-stop question still open.
- To fix: whereAmI() maze-entrance x must not trust one side ToF (pick the wall that puts the centre inside the gap 0.10–0.34, or use both sides); and why the front stop did not trigger against the wall (angle / ToF min range).
## 10 Dec 2026 (~10:00) – brain v4.6v = truth-test branch merged into the hand-off branch

- `claude/robot-truth-test-bff0ca` (v4.6s2: ground-truth test drive, truth tools, R_WHEEL 0.0218, run 8) merged into `handoff/errors-2026-12-10` (v4.6u: light web page, A* escape-zone fix, error tracker).
- Conflicts: start-up text (now **v4.6v**), `/api/s` (keeps both: truth fields eL/eR/gr/cpr/rw/ht and stk/heap/blk/seq/wmax), this log (entries of both in time order).
- Not on the robot (robot runs v4.6s2). Builds: see the commit.

## 10 Dec 2026 (~09:40) – brain v4.6u: A* escape zone can only lead OUT (run 8 touched boxes 8 and 1); error tracker

- **Run 8 (v4.6s2, robot-truth-test):** touched box 8 (legs 43–45: 40 / 38 / 156 mm, centre 65 mm from the box, body 85) and box 1 (leg 12: 61 mm), although both were on the map.
- **Cause:** `astar()` let every cell within 10 cm of the start be used, even cells inside a box (cost 25), whether or not the robot was in trouble. The zone moves with the robot, so short legs inched it through the 12.7 cm gap between boxes 4 and 8.
- **Fix (v4.6u, not on the robot, no SIL run yet):** an escape cell must be no closer to anything than the robot is now (1 cm slack); with good clearance at the start there is no escape zone. Box 1 may also have been mapped late (no map at 45 s to check).
- New tracker of all open errors: `docs/GuardianBot_v4.6_open_errors.md` (with the brown-out hardware steps). Hand-off: `docs/handoffs/2026-12-10_errors_session_handoff.md`.

## 10 Dec 2026 (~09:30) – ground-truth tester GUI for the team (`firmware/tools/truth_gui.py`)

- A window (Python tkinter, nothing to install) with every test of today: moves (±500/1000, spins, 360, squares), battery, ToF/sonar, encoders by hand, gyro drift / hand turn, wheels in the air, and Section 1 run + map check against the seed17 boxes (missing boxes can be skipped). Results go into `docs/ground_truth/results.json`; real values are typed in the table; "Charts" rebuilds and opens the website page. Guide: `docs/GuardianBot_ground_truth_guide.md`.
- `s1_map_check.py --skip 10` for boxes not placed. The box-touch finding of run 8 was handed to the errors session.

## 10 Dec 2026 (~09:00) – v4.6t carries R_WHEEL 0.0218 (from the truth-test branch, team OK)

- robot-truth-test put brain v4.6s2 (v4.6s + R_WHEEL 0.0218, commit 43cc738) on the robot for its drives; v4.6t is not on the robot now.
- The R_WHEEL change (brain config.h non-SIL, test bench R_WHEEL_MM 21.8, as_built README) is copied into the v4.6t branch so the next v4.6t upload keeps it. Start-up text: "v4.6t (..., R_WHEEL 21.8)". The ground-truth test drive itself is still only in v4.6s2.

## 10 Dec 2026 (~09:00) – v4.6s2 Section 1 run 8 (17 boxes, seed17): DONE in 136.8 s, map on the real boxes (median 0–1.7 cm)

- Log `docs/runs/2026-12-10_v46s2_s1_run8.log` (+ track, map, `_final.map`), picture `docs/runs/2026-12-10_v46s2_s1_run8_map.svg`, check `..._mapcheck.json` with the new `firmware/tools/s1_map_check.py` (robot map vs `docs/sim/seed17_placement.svg`).
- Start heading −1.8 deg (side ToF), start walls -> pose 2.299 0.153. 49 legs, 0 no-path spins, 2 "stuck 3 legs" (64.9 / 71.9 s at 0.88 0.80), exit check "ToF fit the walls here" -> **section 1 done t=136.8 s at 0.211 1.162** (in the exit gap). No brown-out (battery 11.8 V).
- **Map vs real boxes: 16 of 17 mapped, median 0–1.7 cm from the true outline** (box 14 not passed; box 10 one cell). The pose stayed right all run (runs 4–7 drifted 10–15 cm).
- **Real end (team):** x 22.0–22.2 cm, y 116–117 cm, heading about +45 deg; firmware 21.1 / 116.2 cm, last leg to +45 deg. **End error about 1 cm.** Box 10 was NOT placed this run (so 16 boxes, all mapped except 14; the 1 cell at box 10 is a ghost). **The robot touched boxes 8 and 1** although both were mapped on their true places: the planned clearance is too small for the real body (check the A* inflation / robot radius against the as-built 147 mm width and the claw corners).
- Where the touches came from (legs from the log vs the real boxes): **box 8 – legs 43–45 (111–115 s) put the robot centre at (0.33–0.35, 0.65–0.73), only ~25 mm from box 8's left edge** (body reach 85 mm, R_HARD 96 mm), squeezing through the 12 cm gap between boxes 4 and 8 northwards. **Box 1 – legs 11–12 (45–50 s) passed 61–66 mm from it.** Both are inside R_BODY, so the planner either had these box faces not yet on the map when it planned the leg, or allowed the step (A* escape zone / short legs). To check in the planner; the map itself was right.
- 301 ghost cells (> 4 cm from a box): mostly arcs / tails beside real boxes (ring round box 8, column between boxes 7 and 9, smears at 3, 4, 12, 13) = ToF hits drawn on the 25 deg cone centre line when the box is at the cone edge. The 2 stuck-legs were next to the 7–9 column. Not a pose error; it narrows gaps.

## 10 Dec 2026 (~08:50) – check drive with R_WHEEL 0.0218: odometry now −0.2 % (was −1.2…−1.7 %)

- Drive +1000 mm on v4.6s2: odometry 1013.1 mm (L 1017.4 / R 1009.1), gyro −1.6 deg; **tape 1015 mm**, end angle about −1 deg, **35 mm left** of the line. Distance error −0.2 % (L +0.2, R −0.6 %): the R_WHEEL fix works.
- The 35 mm left offset with the end angle and the gyro both slightly right means the robot pointed ~2 deg left early in the drive (start alignment or a jerk at the start that the odometry did not see). Earlier 1 m drives: 15 mm and "slightly left". Not a calibration value; watch it in the Section 1 runs.
- Ground-truth tests done; the robot is free for the other sessions.

## 10 Dec 2026 (~08:40) – R_WHEEL 0.0215 -> 0.0218 (team OK), brain v4.6s2 uploaded over Wi-Fi

- From the ground-truth drives below (odometry 0.9–2.2 % short, mean 1.3 %): brain `config.h` `R_WHEEL` 0.0218 (non-SIL; SIL keeps 0.0215), test bench `R_WHEEL_MM` 21.8, `hardware/as_built/README.md` updated. ENC_CPR 613, the Mega (WHEEL_D_MM 43, build 50) and the gyro scale unchanged.
- Brain **v4.6s2** uploaded over Wi-Fi (battery 11.79 V, 41 s): "brain v4.6s2 ... R_WHEEL 21.8 ... ready", Mega link OK, /api/s rw 0.0218. Competition env builds.
- **Check drive +1000 mm with 21.8: odometry 1013.1 mm (L 1017.4 / R 1009.1), tape 1015 mm (team typed "115", taken as 1015), 3.5 mm left: −0.2 %** (was −1.2 to −1.7 % with 21.5).

## 10 Dec 2026 (~07:50) – v4.6t uploaded (Wi-Fi, OK); S1 run 7 stopped at 56 s by the user: page requests still block the loop for up to 2.1 s

- Uploaded esp32s3_brain_web v4.6t over Wi-Fi (esp32s3_brain_web_ota_home, 192.168.1.24): Success, start-up says v4.6t, Mega link OK, 11.79 V.
- Run 7 (recorded: `docs/runs/2026-12-10_v46t_s1_run7.*`), stopped from the PC at 60.8 s on the user's request (not a crash).
- **"link lost - waiting for the Mega" again** (once, before the legs started).
- **Slowest page request (new `wmax`): 0.18 s at 1.5 s, 1.6 s by 6 s, 2.1 s by 8 s**, although the light page sends < 1.5 KB. So it is not the reply size: `WebServer.handleClient()` itself blocks (waiting on a slow / kept-open Wi-Fi client) inside the 20 ms control step. Turns skipped 12–43 Mega packets (0.25–0.9 s with no new data). Lowest free internal heap 11 KB, largest block 7.7 KB.
- **Next fix (proposed):** run the web server and OTA in their own task on core 0, so a slow client can never stop the control loop; the loop only reads the start/stop flags.

## 10 Dec 2026 (~05:45) – ground-truth test drives (brain v4.6s, battery 11.8 V): odometry 1–2 % short, gyro good

Tool `firmware/tools/truth_test.py`, data `docs/ground_truth/results.json` (website page ground_truth.html). Tape / angle by the team. Drives are odometry-only (no line or wall fixes).

| Move | Firmware | Real | Error |
|---|---|---|---|
| Drive +500 | odometry 510.4 mm (L 512.4 / R 508.6), gyro −0.1 deg | 515 mm, straight | −0.9 % (L −0.5, R −1.2) |
| Drive +1000 | 1013.1 mm (L 1018.3 / R 1008.0), gyro −1.4 deg | 1025 mm, slightly LEFT | −1.2 % (L −0.7, R −1.7) |
| Drive +1000 (repeat) | 1011.1 mm (L 1014.4 / R 1007.8), gyro −0.3 deg | 1029 ±3 mm, 15 mm off the line, angle ~0 | −1.7 % |
| Drive −500 | −511.6 mm (L = R), gyro −0.1 deg | −523 mm, 5 mm left, angle ~0 | −2.2 % |
| Spin +90 | brain 90.2 / raw gyro 89.0 / encoders 88.0 | ~90 | brain +0.3 %, encoders −2.2 % |
| Spin −90 | −90.6 / −90.5 / −89.0 | −90 | brain −0.7 % |
| Spin +180 | 179.7 / 177.2 / 175.2 | 179 | brain +0.4 %, raw −1.0 %, encoders −2.1 % |
| Spin 360 (4 × +90) | raw 355.6 (× 1.0141 = 360.6), encoders 350.6 | 362 | scaled −0.4 %, raw −1.8 %, encoders −3.2 % |
| Square 0.5 m, left turns | end 3.8 mm fwd, 16.1 mm left, turn raw 353.0 (scaled 358.0) | 3 mm back, 25 mm left, 3–5 deg clockwise (~356) | ~11 mm and ~2 deg after 2 m |

What it points to:
- **Distance: the robot travels 1–2 % further than the odometry says** (mean of the 5 valid drives −1.3 %; backwards −2.2 %). The encoder turn angles are low by the same amount (2–3 %), so it is the wheel size, not the track. **Proposal (NOT applied, needs the team's OK): brain `R_WHEEL` 0.0215 -> 0.0218 m** (+1.3 %, config.h non-SIL + test bench R_WHEEL_MM), ENC_CPR 613 and the Mega (WHEEL_D_MM 43) unchanged.
- **Gyro: the per-direction scale of v4.6r is right** (brain heading within 0.3–0.7 % at ±90 / 180 / 360; the raw gyro is 1–1.8 % low anticlockwise). No change.
- **Left vs right:** on straight drives the right encoder reads 0.6–1.0 % less than the left (0 % backwards). The gyro keeps it straight, so it only costs a little distance. HALF_TRACK not changed (the heading comes from the gyro).
- **Stopping:** drives overrun the target by 10–13 mm by odometry (25–29 mm real on 1 m); turns end within ±1 deg (one +90 in the 360 took 12 s: held for a moment).
- **Invalid runs (kept, marked):** the first +500 (S3 brown-out), one +500 (USB cable snagged), one +1000 (started while the robot was being carried back).

## 10 Dec 2026 (~05:00) – brain v4.6t: LIGHT web page during runs (team decision: compete with the web build)

- **Team decision:** the competition gives 30–40 min of calibration time before the runs, where Wi-Fi is OK. From now on the robot runs the web build (`esp32s3_brain_web`) in tests **and** in the competition, so the timing is the same as tested. **Check with the organisers that Wi-Fi may stay on during the runs (rule 4.2).**
- **Why:** the page handler runs inside the 20 ms control step. Before, it sent 3–6 KB every 250 ms (60 log lines, sensor beams, path) plus the 8 KB map every 700 ms while running. Each request pauses the loop (est. 2–50 ms; Mega packets get skipped, > 200 ms = "link lost"), Wi-Fi transmits in 0.4–0.5 A bursts (brown-outs), and big replies use stack/heap (run 6 crash suspect).
- **Change:** while a section runs, `/api/s` sends no beams and no path, and only the log lines after `?since=` (page and `s1_run_logger.py` keep the rest themselves). The page polls every 1 s during a run and does not ask for the map (it updates when the run ends). The logger still saves the map every 15 s. Idle: full page as before (calibration, settings, test turns).
- **Measured from now on:** slowest page request of the run (`wmax`, µs) in `/api/s`, on the page ("slowest page request"), at the end of the "SECTION 1 finished" line and in the logger track CSV (`web_max_us`).
- Built: esp32s3_brain_web, esp32s3_brain, esp32s3_brain_s1practice; host check. Start-up text says v4.6t. Not on the robot yet (upload when the battery is charged).

## 10 Dec 2026 (~05:00) – Wi-Fi uploads failed because the battery was LOW; at 11.8 V the Wi-Fi upload works

- Team: the earlier Wi-Fi (espota) upload failures and the S3 dropping off Wi-Fi were caused by the **low battery** (it read ~11.0 V). After charging (robot reads 11.79 V) the Wi-Fi upload of brain v4.6s worked first time and the S3 was back on the page 35 s later; it then stayed up 60 s with no restart and drove 500 mm without a brown-out. Fits the 0.4 V drop found between the 5 V buck and the S3: with a lower battery the margin was gone. **Rule: charge before uploading over Wi-Fi or testing.**
- Brain v4.6t (errors session) was on the robot; replaced by v4.6s for the ground-truth drives (team's choice, no merge).

## 10 Dec 2026 (~04:30) – CAUSE of the S3 brown-outs: 0.4 V lost between the 5 V buck and the S3 (idle)

- The S3 browned out again **with the motors off** (start reason BROWN-OUT right after the USB was unplugged). Measured by the team, robot idle: **LM2596 output 5.0 V, S3 5 V pin 4.6 V**. 0.4 V at ~0.1–0.15 A = roughly 3 ohm in the path (buck -> deck -> Mega 5V1 R7C23 -> S3PWR R5C43 -> PWR cable -> S3; GND back via S3PWR.2 R5C44). Wi-Fi transmit peaks (0.4–0.5 A) then drop it by >1 V: brown-out. Also explains the earlier "S3 restarted" runs.
- Fix proposed (not done yet): find the bad hop (volts across each joint, idle; a good one < 0.05 V); a short soldered 5 V + GND pair from the buck to the S3 carrier; 470–1000 uF across 5 V / GND at the S3.
- Drive +500 mm repeat (test 71) **invalid**: the USB cable snagged and held the right side (left 743 / right 397 mm, gyro +52 deg).
- After a USB flash the S3 stays silent until RST is pressed (esptool's RTS reset does not start it); Wi-Fi uploads (espota) keep timing out.

## 10 Dec 2026 (~04:00) – ground-truth tests, part A + first drive: S3 BROWN-OUT during a 500 mm drive

Data: `docs/ground_truth/results.json` (website page ground_truth.html). Tool: `firmware/tools/truth_test.py`.

| Test | Firmware | Real (team) | Difference |
|---|---|---|---|
| Battery, S3 on USB (not the run setup) | 11.38 V | 11.1 V | +0.28 V (+2.5 %) |
| Battery, run setup (USB out) | 11.01 V | 11.1 V | −0.09 V (−0.8 %); VBAT_CAL 0.786 kept (exact would be 0.792) |
| Encoders, 5 hand turns forward | L 3078, R 3075 ticks = 615.6 / 615.0 per turn | 613 (ENC_CPR) | +0.4 %, within the hand-marking error: **ENC_CPR 613 confirmed** |
| Wheels in the air 0.1 / 0.2 / 0.3 m/s (2 runs) | L = R within 0.3 % every run | – | speed itself not valid: the v4.6s wheel test counted 20 ms per brain step, and web polling makes steps longer (fixed to real time, not uploaded yet) |
| Gyro still 60 s on the floor | −0.18 deg/min | 0 | as on 10 Dec (0.25 deg/min) |
| Drive +500 mm | encoders L 551, R 541 mm | 550 mm, straight, angle 0 | L +0.2 %, R −1.6 % |

- **The S3 browned out in the 500 mm drive** ("S3 start reason: BROWN-OUT: supply dipped"): the brain restarted mid-drive, the Mega lost the link and eased to a stop at 550 mm instead of 500. Odometry and gyro of that drive were lost. The S3 runs from an LM2596 5 V buck (both bucks on the robot are LM2596). The 10 Dec run 6 also ended in an S3 restart (panic). Check: the 5 V at the S3 under motor start (scope / min-hold meter), a large capacitor (470–1000 uF) at the S3 5 V input, and the ground path from the battery to the S3.
- Right encoder 1.6 % short of the left on the same straight 550 mm: one wheel or tyre slightly smaller, or slip. The brain takes its heading from the gyro, so this mostly affects distance (−0.8 % on the average).

## 10 Dec 2026 (~03:40) – brain v4.6s: exit-check fix at the gap, bigger stack against the run 6 crash (not on the robot yet)

- **Team report on run 6:** the robot physically stopped exactly at the Section 2 entrance (where it was when the S3 crashed). So the pose at the gap mouth was right and the exit check's 12 cm move back was wrong.
- **Exit check:** in the last 15 cm before the gap (y > 1.064, x inside the gap 0.101–0.339) and with no impossible reading (< 0.04 m off) the pose is trusted, even if only 1 reading matches a wall. Run 6 had 0.00 m off, 1 match. A real loss (v4.6i: 35 cm) gives impossible readings and is still corrected.
- **Crash (panic, run 6 at ~277 s):** no backtrace (it goes to USB serial only). Everything runs on the Arduino loop task (8 KB stack), and the web handlers run deep inside it (runS1 → step → webPoll → WebServer). A stack overflow is the likeliest cause: the loop task now has 16 KB (`SET_LOOP_TASK_STACK_SIZE`).
- **To find it if it happens again:** the web build keeps the last log line, the lowest free loop stack and the lowest free internal heap in RTC memory. After a crash, watchdog or brown-out restart it logs `before the restart: lowest free stack … B, heap … B (largest block … B); last log: …`. `/api/s` also gives `stk`, `heap`, `blk`, and `s1_run_logger.py` writes them into the track CSV.
- Builds: esp32s3_brain and esp32s3_brain_web (PlatformIO), host check and SIL compile. Start-up text says v4.6s. Code commit 8818002.

## 10 Dec 2026 (~03:30) – brain v4.6s: ground-truth test tools (web build only); results go on the team website

- `esp32s3_brain_web` (WEB_DEBUG only, not in the competition build): `/api/drive?mm=N` = straight drive on odometry only (no line / wall fixes), one log line with ticks per wheel, odometry forward / sideways and the Mega gyro change; `/api/wheels?l=&r=&ms=` = wheel speed test (WHEELS IN THE AIR), log line with the measured speed of each wheel. `/api/s` now also gives encoder ticks (eL, eR), the raw Mega gyro angle (gr), ENC_CPR, R_WHEEL, HALF_TRACK. Calibration unchanged.
- `firmware/tools/truth_test.py`: runs one move or check at a time over Wi-Fi and prints the firmware's numbers; the measured values go into `docs/ground_truth/results.json`.
- Website: new page `ground_truth.html` (versions/build_site.py, linked from the main page): results table (firmware, real, difference, % error), firmware-vs-real bars, ToF reading vs real distance, test-drive path vs real end point, wheel speed and heading over a move, battery. Seeded with the 10 Dec sensor calibration (ToF / sonar sweep, gyro). Goes live when merged to main.
- Upload: Wi-Fi upload timed out again (espota invitation, PC on the home Wi-Fi); uploaded over USB (COM12). The S3 stayed silent after the USB flash until the RST button was pressed. After the restart: "brain v4.6s ... ready", but **"link lost – waiting for the Mega"** (battery 0 V) – check the Mega's power.


## 10 Dec 2026 (~03:15) – ToF offsets made the code default; results sheet filled

- The robot's ToF offsets (−5 −32 −10 −10 −38 −19 −10 −63 mm, order F FL FR LF LR RF RR B, incl. today's RF −6) were only in the S3 flash ("tofo"). Now they are the default in `esp32s3_brain/config.h` `TOF_OFF_MM` (not in SIL builds) and in the test bench `cal.tofo`, so a new or erased S3 starts calibrated. The flash value still wins when present, so the robot needs no re-upload.
- Results sheet in `GuardianBot_v4.6_test_guide.md` filled from the 10 Dec calibration: 3.2 ToF, 3.3 gyro, 3.5 sonar, 4 gyro scale and drift, 7 ToF offsets.
- Host check (brain) and SIL build compile.

## 10 Dec 2026 (~03:00) – v4.6r Section 1 run 6 (17 boxes): reached the exit gap at 250 s, exit check moved it 12 cm back, then the S3 CRASHED (panic) at ~277 s

- Full log: `docs/runs/2026-12-10_v46r_s1_run6_full.log` (+ track, last map). The brown-out start reason at the top is from swapping USB for the PWR lead before the run.
- **Start heading measured 1.7 deg and used** (was "7.5 deg, too much to trust" before the right-front offset fix). Right pair at START 71 / 71 mm.
- 0–60 s: 15 legs from START to (1.09, 0.74), clean turns (end within ±0.6 deg).
- 64–105 s: at (0.81, 0.74) legs 16–21 turned to −131…−141 deg and the turns took 8–16 s for small angles: the robot was held (against box 9 / box 7 corner?).
- 113–160 s: no-path spins around (0.57–0.64, 0.62–0.83), between boxes 7 and 8. 164 s "stuck 3 legs". 188 s **STUCK** (front ToF 482 mm) and a **STUCK refit** (5 matches vs 1) moved the pose to (0.399, 1.021) and cleared the box map.
- 238–249 s: legs 54–57 to (0.17–0.22, 1.07–1.125), into the exit gap (x 0.101–0.339). **250.7 s exit check: "ToF do NOT fit the walls at 0.221 1.125 (1 match) – lost; best fit 0.181 1.005 (3 m…)" – it moved the pose 12 cm south.** The last saved map shows the gap walls drawn ~10 cm too far south (ghost cells at y ~1.1, x 0.3–0.4), and boxes 7 and 8 in their right places. So the robot was most likely really in the gap, and **the exit-check move was wrong** (as in the SIL runs near the gap). After it: no-path spins, forgets up to the whole map, then leg 59.
- **~277 s: S3 restarted, `S3 start reason: CRASH (panic) (4)`.** Not seen before. It came right after "forgetting obstacles within 900 cm" and the start of leg 59 at (0.27, 0.98). The STOP from the PC came after the restart. Cause not known yet.

## 10 Dec 2026 (~02:30) – sensor calibration: ToF / sonar ranges, gyro scale; brain v4.6r (not on the robot yet)

Measured on the robot over Wi-Fi: `firmware/tools/sensor_cal.py` (20 readings per step) and `gyro_cal.py`. Data: `docs/runs/2026-12-10_sensor_cal.csv`, `docs/runs/2026-12-10_gyro_cal.txt`. Distances are from each sensor's face. Targets: front on a 10 cm white card box and on a 50×40×20 cm styrofoam box ("big"); sides, back and diagonals on the big box or a wall. Readings include the offsets already saved on the robot (before this session: -5 -32 -10 -10 -38 -13 -10 -63 mm, order F FL FR LF LR RF RR B).

| Sensor | 3 cm | 5 | 10 | 20 | 40 | 60 | 80 | 100 | 120 cm |
|---|---|---|---|---|---|---|---|---|---|
| ToF front (10 cm box) | 38 | 50 | 103 | 206 | 412 | 584 | 754 ±11 | 917 ±69, drop-outs | none |
| ToF front (big box) | | | | | | 624 | 824 | 1017 | none |
| Sonar front | 16 | 41 | 88 | 191 | 394 | 571 | 772 | 897 / 567* | 567* |
| ToF left-front | 30 | 46 | 104 | 203 | 412 | 611 | 805 | 991 | 1186 (limit) |
| ToF left-rear | 32 | 49 | 106 | 205 | 406 | 584 | 735 | 899 | 1046 |
| ToF right-front | 40 | 53 | 107 | 210 | 415 | 608 | 791 | 962 | 1142 |
| ToF right-rear | 31 | 49 | 102 | 205 | 410 | 601 | 782 | 963 | 1147 |
| ToF back | 39 | 55 | 105 | 212 | 420 | 621 | 817 | 1009 | none |
| ToF front-left diag | 22 | 39 | 92 | 200 | 398 | 608 | | 989 | |
| ToF front-right diag | 25 | 39 | 95 | 201 | 407 | 606 | | 984 | |

(* the sonar saw another object ~57 cm away in its wide beam, not the box.) Left-side readings at 7 cm: LF 70 / LR 71; right side: RF 76 / RR 69.

**Limits found:**
- **ToF minimum:** everything nearer than ~3.5 cm reads ~30 mm (the diagonals ~22–25 mm). Reliable from ~4.5 cm.
- **ToF maximum:** ±2 cm out to ~1.0 m on a large target. Nothing past ~1.15 m. The front ToF on a 10 cm box is good only to ~0.6 m (±11 mm at 80 cm, drop-outs at 1 m). **The left-rear reads short from 60 cm on (−16 / −65 / −101 / −154 mm): check that it is not tilted down.**
- **Sonar:** reliable 5–80 cm. It reads 1 cm short up to 40 cm and ~3 cm short at 60–80 cm. Under 5 cm it is not trustworthy. Past ~80 cm it reports the nearest thing anywhere in its wide beam.
- **Right side pair:** the right-front reads 5–7 mm more than the right-rear at 5–40 cm. At START (~7 cm from the right wall), this made a straight robot look **~5–7 deg crooked**: the "side ToF say 7.5 deg off – too much to trust" of runs 1, 3, 4. **Fixed on the robot: right-front offset −6 mm (saved, now -19).** Left pair within 1–2 mm.
- **Gyro (L3G4200D, ±500 deg/s set on the Mega):** still 30 s: 0.1 deg (0.25 deg/min), noise 0.17 deg/s. Hand-turned 360s: anticlockwise 355.2 and 354.8 deg (1.4 % low), clockwise 359.6 deg. Top rate not measured (hand turns reached 67 deg/s; robot turns use ~35–80).

**Brain v4.6r (commit below, not uploaded):** the per-direction gyro scale (anticlockwise × 1.0141, clockwise × 1.0011) is applied to the Mega heading. Far ToF readings (stuck check, exit wall fit) are trusted up to 1.00 m instead of 1.15 m (`TOF_FAR_MAX`). The start-up text says v4.6r. SIL builds keep scale 1.0. Host check and SIL build compile. **Uploaded over USB (COM12) at ~02:45 after the Wi-Fi upload failed again. The robot says "brain v4.6r ... ready", Mega link OK, 11.36 V.**

## 10 Dec 2026 (~01:25) – v4.6q Section 1 run 5 (17 boxes): pose good until ~80 s, then a far back-ToF STUCK; phantom obstacles closed the exit lane; stopped at 174 s

- Recorded by Claude with `firmware/tools/s1_run_logger.py`: `docs/runs/2026-12-10_v46q_s1_run5_full.log`, map `..._run5_final.map` (just before the stop). Robot placed straight (team). Start heading measured 1.0 deg off and used. Plug firm: no restart this time. Stopped from the PC at 174 s (team asked).
- 0–80 s: 15 legs from START to (0.9, 0.8). The map matches the placed boxes: boxes 2, 3, 9, 10, 12, 13, 15 within 0–7 mm (median), so the **pose was good**. The v4.6q "not stuck" check fired correctly 3 times (front ToF 451 / 458 / 584 mm, back ToF moved 43–53 mm).
- 77.6 s: "motion saved: acceleration 0.20" – the acceleration slider on the page was changed during the run.
- 80.2 s: **STUCK by the back ToF at 585 mm** (wheels 55 mm), pose put back. This far reading is the same kind as the false STUCKs, but v4.6q only asks the back ToF for a second opinion, and here the window sensor *was* the back ToF.
- After that: boxes 7 and 8 were mapped ~12–15 cm **west** of their real places (pose now off). **Phantom obstacle cells appeared in the empty exit lane** (x 0.13–0.31, y 0.69–1.07, where no box is). 240 ghost cells in all. From 128 s: no-path spins and forgets around (0.48–0.56, 0.62–0.74), which never cleared the way to the gap.
- Note: every route to the gap in this layout passes a ~20 cm gap (box 7–box 8, box 7–box 6). That is only ~3 cm wider than the robot, tight with the 25 deg ToF cones.

## 10 Dec 2026 (~01:20) – v4.6q Section 1 run 4 (17 boxes): S3 BROWN-OUT restart at ~102 s; the false-STUCK fix worked; pose still off near box 7

- Full log kept: `docs/runs/2026-12-10_v46q_s1_run4.log` (read from `/api/s` every 4 s).
- **The S3 restarted at ~102 s, just after a 178 deg turn: `S3 start reason: BROWN-OUT: supply dipped (9)`.** Battery 11.27 V afterwards. Run 1's restart (WATCHDOG) also came in a turn. Most likely the S3's 5 V supply dips when the motors pull hard (turn starts). Check the PWR lead/connector (it was just re-plugged after USB), and the buck output during a turn; add a 470 uF cap at the S3 5 V pin. The map was lost with the restart.
- **v4.6q check worked:** at 4.6 s and 4.8 s, "front ToF stayed at 464 / 487 mm but the back ToF moved 42 / 57 mm with the wheels - not stuck". The old code would have called 2 false STUCKs. One STUCK at 13.1 s (back ToF at 487 mm, 60 mm of wheel travel).
- **Pose still drifted:** leg 11 (48.7 s) drove west along y 0.87 from x 0.91 to 0.61, through where box 7 really is (0.658–0.758, 0.841–0.941), without stopping. So the real robot was ~10 cm away from its believed pose by then (probably further south). After that it did 6 no-path spins and forgets (up to the whole map) around (0.6–0.7, 0.78–0.88), i.e. against box 7 on its map. Turn at 53.9 s overshot 10.7 deg with 145 skipped telemetry frames. The start heading was 7.5 deg off and not trusted ("assuming straight"). A 7.5 deg heading error gives ~10 cm sideways over 80 cm, so it is the first suspect.

## 10 Dec 2026 (00:30) – brain v4.6q: far-range STUCK needs the back ToF to agree (not on the robot yet)

- Change (stuck check): when the front ToF reading is over 40 cm, a "stayed the same" window is checked against the back ToF. If the back ToF grew by at least 60 % of the wheel travel, the robot is moving: no STUCK, no pose put-back (log "front ToF stayed at … but the back ToF moved … - not stuck"). With no usable back reading, a far STUCK needs 2 windows (10 cm) instead of 1.
- Why: run 3 had STUCKs with the front ToF at 555 and 618 mm, and its map drifted ~15 cm.
- **Not proven to be the whole cause:** the 268.6 s STUCK may have been real. With the ~15 cm drift, the robot really was next to box 9 then. The drift may have started earlier. The log before 264 s was not kept.
- Checks: SIL brain (sim + robot motion) and host check compile. No Webots run (team rule: ask first). Start-up text says v4.6q.
- **Uploaded 10 Dec ~01:10 over USB.** The home Wi-Fi upload failed twice (authentication timed out after ~70 s on a weak link). The first USB tries failed because the S3 changed COM port (COM11 -> COM12 in upload mode after BOOT + RST); the upload to COM12 worked and was verified, then RST to start. Start-up log: "brain v4.6q (as-built geometry) ready", Mega link OK, battery 11.56 V. Section 1 not run yet.

## 10 Dec 2026 (00:20) – v4.6p Section 1 runs 2–3 (17-box layout): pose ~15 cm off, robot hit box 9, many no-path spins

- Run 2 (started by the team after run 1's watchdog restart; the PC read `/api/s` every 2 s): no restart in 178 s. So the polling is probably not the cause of run 1's watchdog. 24 legs, 13 no-path spins by 178 s around x 0.75–1.2, y 0.45–0.92. STUCK at 154.5 s.
- Run 3 (started from the PC, no polling): at 354 s, 54 legs, 25 no-path spins, 12 forgets. STUCKs at 268.6 s (front ToF "stayed" at 555 mm) and 293.2 s (618 mm), each putting the pose back 3–4 cm. **The robot hit box 9** (real 0.886 0.578) while it believed it was at (0.94–1.00, 0.41–0.48).
- Map read from the robot (`/api/map`) against the placed boxes: boxes 11 and 16 (seen early) sit on their true places, but the later boxes are mapped ~15 cm east of where they are (box 9 drawn at ~1.03–1.11, 0.57–0.65). There is also a 70 cm diagonal line of hits from (0.51, 0.71) to (0.85, 0.09), where there is no box. So the believed pose drifted ~15 cm during the run. The STUCK "put back" (the robot was really moving, but the ToF cone stayed on the same far object at 55–62 cm) is the main suspect. No grey blocker cells were left at 354 s (the v4.6p 80 cm forget cleared them).

## 10 Dec 2026 (00:10) – v4.6p Section 1 run 1 (17-box layout `docs/sim/seed17_placement.svg`): S3 restarted by a WATCHDOG in the first turn

- Started from the PC (`/api/start?s1only=1`). The PC read `/api/s` every 2 s during the run.
- Start: "side ToF say 7.8 deg off - too much to trust, assuming straight". Start walls right 70, back 54, front 515, left 302 mm (sonar 434) -> pose 2.302 0.132. Leg 1: turn to 135 deg, drive 290 mm (path 113 cells).
- About 1–3 s into the run, during the leg 1 turn, the S3 restarted: **`S3 start reason: WATCHDOG (5)`** (5 = interrupt watchdog). The robot stopped facing about 137 deg; the run log before the restart is lost.
- Not explained yet. v4.6o ran for 155 s without a restart. The v4.6p code changes (no-way-out forget, geometry numbers, start-up text) are not in this path. The only new thing in this run was the PC polling `/api/s` every 2 s.
- Battery 11.3 V after the restart, Mega link OK.

## 10 Dec 2026 (00:00) – brain v4.6p + as-built geometry UPLOADED to the robot (not run yet)

- The team asked for it. Merged `origin/fw/as-built-geometry` (the user's measured dimensions) into v4.6p (commit 828cca8). Host check: brain + mega_body compile, shared headers identical. The test bench host check fails only in the hostcheck WiFi stub (`setSleep` / `disconnect` missing); this was already the case before. SIL brain builds. No Webots run.
- Upload: `esp32s3_brain_web_ota_home` over the home Wi-Fi (192.168.1.24), 2.5 min, Success.
- After boot, the web page (`/api/s`) shows: "GuardianBot brain v4.6p (as-built geometry) ready", S3 start reason software / upload, **Mega link OK**, battery 11.6 V, ENC_CPR 613, acc 0.35 / brk 0.90 / tacc 1.5 / tw 0.60 (kept), start pose 2.315 0.125. Mega not touched (build 50, calibration unchanged).
- **Section 1 not run yet.**

## 9 Dec 2026 (midnight) – brain v4.6p: "forget obstacles" can clear the STUCK blocker marks + SIMULATION map check (17 boxes)

**Robot run with v4.6o (team's web log, 59–155 s):** the robot stayed boxed in at x ~2.0, y 0.38–1.02. About 14 "no path – turning 90 deg" spins in 100 s; "no way out – forgetting obstacles within 80 cm" did not help. Turns ended within ±1 deg, so the pose was fine. Cause: v4.6o's grey blocker marks (left after a STUCK) were never cleared, not even by the 80 cm forget.

**Fix v4.6p (brain only, NOT on the robot yet):** the 80 cm (and whole-map) "no way out" forget also clears the blocker marks in that radius. Normal planning still keeps them.

**SIMULATION checks (Webots SIL, as-built robot):**

| Run | Time | End: believed vs true | Notes |
|---|---|---|---|
| normal (43 rulebook boxes), sim motion | 34.5 s | 15 mm | 0 no-path, 0 STUCK |
| mid (south route closed), sim motion | 36.7 s | 7 mm | 0 no-path, 0 STUCK |
| low_exit (artificial 25 mm strip, not in the arena) | 43.8 s | **277 mm** | with the as-built body the stuck check did not fire; exit check moved twice and finished. **Still open.** |
| seed17 (17 boxes, seeded spread), real motion (acc 0.35, tacc 1.5, tw 0.6) | 65.6 s | 1 mm | 21 legs, 0 no-path, 0 STUCK |

**Map check, seed17 run** (`simulation/tools/sil_map.py`, picture `docs/sim/seed17_robot_map.svg`): arena 2.44 × 1.22 m, 12 mm walls, exit gap x 0.101–0.339. **14 of 17 boxes found.** The blocked cells sit on the true outline: median error 0–8 mm, max 9–29 mm. **0 ghost cells.** The 3 missed boxes (0.179 0.496 / 0.285 0.203 / 2.058 1.058) were 53–71 cm from the robot's path, beyond the 45 cm map range. The brain only maps what it passes, so this is not an error.

## 9 Dec 2026 (night) – SIMULATION: Section 1 position loss in Webots with the real brain (v4.6o, brain only, not on the robot)

**The runs below are SIMULATION** (Webots R2025a on the team PC, software-in-the-loop: the real `esp32s3_brain` code compiled for the PC drives the Webots robot, `mega_sil` plays the Mega).

**Uploaded to the robot (team's request, 9 Dec 23:25):** `esp32s3_brain_web` v4.6o over the home Wi-Fi (`esp32s3_brain_web_ota_home`, upload port 192.168.1.24, 3.5 min, Success). The robot answers on the web page afterwards. **Not run on the robot yet.** The next run will be filmed.

**Set-up (new):**
- `firmware/sil/build_sil.sh` now builds `brain_sil.exe` on Windows with Webots' own MinGW g++ (no extra install). `mega_sil.py` runs on Windows, logs the brain's pose against the true Webots pose every step, and stops after Section 1.
- `simulation/tools/sil_s1.py <layouts>` makes a copy of `perabots_arena.wbt` (the original is not changed), runs Webots headless and prints one line per run. About 1 min per run.
- `--asbuilt` = the robot as the team measured it (origin/fw/as-built-geometry): sensor positions and heights, 129 mm track, **85 mm body radius**. `--robot` = the real robot's motion (acceleration 0.35, spin-up 1.5, turn 0.6 rad/s, the real turn controller).
- Fixed on the way: the SIL Mega used ENC_CPR 2800 (old motors), the brain 613. The SIL build had been broken since v4.6f (esp_reset_reason).

**Layouts:**
- `normal` = rulebook boxes.
- `mid` = south route closed, so the robot goes through the middle like the real runs (legs at (0.78, 0.82), (0.55, 0.75)).
- `mid_tight` = the middle boxes 3–4 cm closer.
- `low_exit` / `low_exit_left` = an **artificial** 25 mm strip at y 0.95 (full gap width / left half), lower than every ToF beam. **It is not in the arena or the rulebook.** It stands for "something the ToFs cannot see stops the robot while the wheels slip" (box corner missed by the beam, chassis or claw catching). It tests whether the stuck and exit checks notice.

**Results (end pose: brain vs true, metres):**

| Brain | Robot model | Layout | Runs | Time s | End error | What happened |
|---|---|---|---|---|---|---|
| v4.6n | design | normal / mid / mid_tight | 6 | 31–42 | 0–3 mm | all fine, 0 no-path spins |
| v4.6n | design | low_exit | 2 | 37, 40 | **267 mm** | robot stuck at y 0.866, brain "done" at 1.13. Exit check found the real spot twice (4 matches), then "failed 3 times – finishing anyway". STUCK never fired |
| v4.6n | design | low_exit_left | 2 | 61, 74 | 1, 62 mm | got past on the right |
| v4.6n | as built | normal / mid / mid_tight | 6 | 29–46 | 4–8 mm, **one 110 mm** | the 110 mm one: the exit check moved a correct pose 8 cm sideways on a 3-match fit |
| v4.6o | as built | normal / mid / mid_tight | 9 | 34–41 | 3–19 mm | all fine |
| v4.6o | as built | low_exit_left | 3 | 51–78 | 6–45 mm | STUCK fired; ended in the gap |
| v4.6o | as built | low_exit (full width) | 2 | 40 | 279 mm | no way past at all; still ends wrong after 3 exit checks |
| v4.6o | as built, real motion | normal / mid / mid_tight | 6 | 57–98 | 1–11 mm (one 178 mm before the last fix) | the 178 mm: robot really in the gap passage, exit check moved it 18 cm back; fixed (below) |
| v4.6o | as built, real motion | low_exit | 2 | 108, 206 | 62, 63 mm | STUCK fired, crossed the strip at an angle, ended in the gap |

**What we learned:**
- **With rulebook boxes only, the wheel/gyro position never drifted more than about 2 cm** in about 40 runs (design and as-built robot, both brains, both motion settings), and the heading stayed within 1°. The only bad ends with rulebook boxes came from the exit check moving a correct pose (110 mm and 178 mm), and both are fixed in v4.6o. The position only drifts when something stops the robot while the wheels turn, which these sim runs do not do on their own.
- The Webots body was only **75 mm** radius (the base plate is its only collision shape), while the real robot and the planner use 85 mm. So the model always had 1 cm more room than the real robot. `--asbuilt` uses 85 mm.
- **Why the checks missed a stopped robot (v4.6n):**
  1. **Stuck check:** when the robot rocks against something, the front ToF suddenly gets a reading. The 10 cm window then switched from the back ToF to the front ToF and counted that as "moving". It never fired, while the wheels slipped 25 cm.
  2. **After a STUCK:** the position is put back to the start of the window, which was already 14 cm too far. The marks in front of the robot were wiped by the next "forget obstacles", so it drove into the same spot again.
  3. **Exit check:** it found the true pose (4–5 matches), but after 3 tries it finished anyway. Near the gap it also moved correct poses: 8 cm sideways on a 3-match fit, and 18 cm back for a robot already inside the gap passage (the search cannot place it past the gap mouth).
- A first try that needed half the wheel travel on the ToF gave a **false STUCK** from the 3 % ToF noise at 55 cm. It was dropped; the old margins (1.5 cm near, 4 cm far) stay.

**Change (brain v4.6o, Section 1 only, tested in SIL only):**
- Stuck check: each window keeps the sensor it started with (`s1RangeOf`).
- After a STUCK:
  - fit the walls standing still and move there if clearly better (3+ matches, more than 6 cm away);
  - mark the cells ahead as a **blocker that "forget obstacles" keeps**;
  - back off 6 cm by distance, not by steps.
- Exit check:
  - moves the pose only for 3+ matches and a jump over 12 cm (the real losses were 20–35 cm);
  - inside the gap passage (y > 1.24) with no impossible reading, it accepts;
  - the log line now shows the match count at the believed pose.
- SIL-only additions (no effect on robot builds): Section 1 log lines in SIL (`S1_LOG`), `-DSIL_ROBOT` (real-robot motion in SIL), pose frames to `mega_sil`.
- Checked:
  - the host compile check passes (normal and PRACTICE_S1);
  - PlatformIO builds `esp32s3_brain` and `esp32s3_brain_web` (compile only, not uploaded).

**Open / for the team:**
- **Before uploading v4.6o:** it was only tested in simulation. On the robot, check the first runs for false `S1: STUCK` lines, and for `STUCK refit` lines that move the pose.
- **What really stops the robot in the middle** is still not known. The sim shows it must be something that holds the robot while the wheels turn. If a video shows it, we can put that exact case into the sim.
- The Webots ToFs are single rays. The real VL53L0X sees a 25° cone, so box corners and the floor can give short readings that the sim never shows.
- The SIL turn controller (Webots profile) is only used without `--robot`.

## 9 Dec 2026 (night, 2) – more user dimensions: front / back ToF, colour sensor, line array, weight

### Geometry update 2 (brain + test bench)
- **Given by the user:**
  - front ToF 72 ahead, on the centre line;
  - back ToF 22 behind the rear long edge (x −50) of the mid deck's rectangular cut-out → x −72;
  - colour sensor 26 ahead and 19 to the right (both "+" in the user's frame: y forward, x right);
  - line array 67 ahead, centred;
  - robot weight 917 g.
- **Changed (`config.h`, real robot only):**
  - `tof_front` 0.072, `tof_back` −0.072;
  - `TCS_FLOOR` (0.026, −0.019). The earlier (0.019, 0.026) had the axes swapped; the TCS pin slots in the cut are at y −22.
  - `LINE_X` 0.067 (SIL keeps 0.045).
- **Also updated:** test bench radar front/back ToF; `hardware/as_built` (model, views, calculations, README).
- **Still assumed:** tilt axis x 38, wheel width 18, left back ToF −38.

## 9 Dec 2026 (night) – robot dimensions given by the user: firmware geometry updated (brain + test bench)

### The real robot's geometry is now the user-measured "as built" geometry
- **Given by the user (team):**
  - ToF heights: back 88, front 42.55, the other six 30.1;
  - sonar: one HC-SR04, front only, board bottom 62.7;
  - tilt axis to the camera surface: 31.9 at every servo angle;
  - colour sensor at x 19, y 26;
  - line array centred;
  - plus the first set: wheels Ø 44.1 / 147 over the edges, side ToFs (40, 78 apart, 123.15 across), diagonals 98 apart, decks 77.5 / 128.7, tilt axis 43.4 above the top deck, camera 83 from the left tangent.
- **Changed (`config.h`, real robot only; SIL / Webots keeps the v4.6 design under `#ifdef SIL`):**
  - `SENS[]`:
    - sonar 0.069 (`us_back` marked not fitted);
    - ToF front 0.074, back −0.074;
    - diagonals (0.0547, ±0.049);
    - sides (0.040 / −0.038, ±0.0616).
  - `SIDE_PAIR_DX` 0.078 (wall angles were 1.15 × too big).
  - `HALF_TRACK` 0.0645.
  - `TILT_PX` 0.038, `TILT_PZ` 0.1721.
  - `CAM_X` 0.0660, `CAM_Z` 0.1568, new `CAM_Y` −0.008 (used in the floor map and the board look).
  - `TCS_FLOOR` (0.019, 0.026).
  - `R_WHEEL` stays 0.0215: the effective radius from the 1 m runs.
- **Test bench:** `HALF_TRACK` 0.0645 (sketch and page) and the radar sensor positions. `web_page.h` regenerated.
- **Docs:** `hardware/as_built/` (3-D model, views, calculations) now carries the user's numbers and is marked as the robot's official dimensions. HANDOFF and CLAUDE.md point to it.
- **Assumed (not measured):**
  - front / back ToF x (from the cut);
  - tilt axis x 38;
  - wheel width 18;
  - left back ToF −38 (40 vs 78);
  - colour sensor y on the left;
  - line array x 45.
- **To do on the robot:**
  - upload `esp32s3_brain_web` and the test bench;
  - check the start pose (`start walls:` log line) and the wall-angle fix with the robot placed 5° crooked;
  - check that a 90° test turn still ends within 3°.

## 9 Dec 2026 (night) – robot measured by the team: as-built model for checking

### As-built dimensions and 3-D model (no firmware change yet)
- **Measured (team):**
  - wheel Ø 44.1, wheel outer edges 147;
  - side ToFs: front pair at x +40, left pair 78 apart, left to right 123.15;
  - front 45° ToFs 98 apart;
  - deck top surfaces: mid 77.5, top 128.7 above the floor;
  - one HC-SR04 (front only) hanging in the mid-deck slot, bottom 57 above the floor;
  - tilt axis 43.4 above the top deck, 31.9 from the camera surface;
  - camera chip 83 from the left tangent.
- **Made:** `hardware/as_built/`: 3-D views, top and side views, and the calculation page (`as_built_dimensions.pdf`), for the team to check.
- **Worked out:**
  - `HALF_TRACK` 64.5 (was 62);
  - `SIDE_PAIR_DX` 78 (was 68: wall angles were 1.15 × too big);
  - side ToFs (40 / −38, ±61.6);
  - diagonals (54.7, ±49);
  - sonar face (68.9, z 67);
  - tilt axis z 172.1;
  - camera (65.9, −8, 156.6) in the maze view.
  - `R_WHEEL` stays 21.5 (the effective rolling radius from the 1 m runs; nominal 22.05).
- **Open:**
  - front and back ToF positions (the back ToF may sit at about 101 mm, above a 100 mm box);
  - "left back 40" vs "78 apart";
  - tilt axis x;
  - the camera angle reference;
  - wheel width;
  - the TCS / QTR positions.

  `config.h` and the test bench change after the team checks the model.

## 9 Dec 2026 (evening) – the robot is the team's "Latest Cut 2", not the v4.6 design: firmware geometry checked

### Firmware geometry vs the chassis as cut (no code change yet)
- **Seen (team):** the robot is cut from the team's hand drawing, now saved as `hardware/hand drawn acrylic/Latest Cut 2 (as cut).dxf`.
  - It is `Latest Cut final.dxf` with a new **mid deck**: a back ToF stand at x −70, the front cut flat at x 70.7, and the 43.5 × 8.5 slot centred at x 56.1.
  - The `hardware/final_cut` sheet (with our sonar hanger slots) was **not** cut.
  - The firmware's geometry came from the generated v4.6 design, which was never cut either.
- **Checked:** `hardware/final_cut/compare_firmware.py` measures the cut decks against `config.h`. The table and picture are in `hardware/final_cut/chassis_vs_firmware.md`.
- **Same:** deck size (Ø 150), motor bracket pitch, rear pocket (`POCKET_OFF` within 1.3 mm), `R_BODY` 85 (already measured).
- **Different:**
  - **Front ToF:** at x 74, not 68, and 4 mm to one side.
  - **Back ToF:** on the mid deck at x −74, not −66, and 4 mm to one side.
  - **Front diagonals:** about 5 mm further out (r 73, not 68).
  - **Side pairs:** 65.5 mm apart, not 68 (`SIDE_PAIR_DX`).
  - **Wheels:** the notches put the wheel centres at about ±64.7 mm, not ±62 (`HALF_TRACK`). The test bench spin-360 measured 65 on 8 Dec.
  - **No sonar hanger slots:** sonar positions unknown.
  - **No camera mast foot:** the team's own camera plate and servo holder are used, so `CAM_X` / `TILT_PX` / heights are unconfirmed.
  - **No TCS3200 / QTR cut-outs** at the firmware positions.
- **Waiting for the team:**
  - where the sonars are;
  - which slot each ToF board sits over (or each chip's x, y);
  - the camera lens and tilt axis position and height;
  - the deck heights;
  - the TCS and QTR positions;
  - the wheel centre distance.

  Then `config.h` (`SENS[]`, `SIDE_PAIR_DX`, `HALF_TRACK`, `CAM_*`, `TILT_*`, `TCS_FLOOR_*`, `LINE_X`) and the test bench `HALF_TRACK` get updated in one commit.

## 9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only)

### v4.6n on the robot – a slow, messy run (stopped by hand at 243 s)
- **Run (v4.6n, USB):** 36 legs, several no-path spins. Stopped by hand at 243 s near (0.31–0.33, 0.96–0.99) in a no-path loop.
- **Events:**
  - 149.6 s: "stuck 3 legs" at (0.552, 0.752). The left-front ToF read 23 mm (a box against the left front corner).
  - The back-off then went about 23 cm instead of the planned 8 cm (front ToF +22 cm, back ToF −25 cm, so the move was real). The loop counts steps, and the steps run long when the brain falls behind.
  - 170.3 s: STUCK at a believed (0.058, 1.125). That is inside the wall clearance, so the pose was already wrong there.
  - 189.6 s: the exit check said lost and moved the pose to (0.278, 0.988) with only 2 matches, then more no-path spins.
- **Replay:** in the middle of the arena only 1–2 ToF see a wall, so the best wall fit jumps between about +0.2 and −0.3 m. Mid-run wall fixes cannot be trusted there; only near walls is the fit clear.
- **Open:**
  - What the robot keeps touching in the middle: boxes that are lower than the ToF beams, or box corners that the 25° beams miss?
  - The back-off should go by distance, not by step count.
  - With only 1–2 walls in range, the position has no check in the middle of the arena.

### v4.6n – fastest Section 1 yet (83.9 s), still 21 cm short; exit check now always searches for a better wall fit
- **The arena and the robot are not the cause** (team): nothing touches along the path, the wheels are fine, and the box near the gap is at (196, 76) cm, away from the path.
- **Start heading ruled out:** with the robot squared on START by a set square, the right pair reads RF 64.2 / RR 58.5 mm. That 5.7 mm difference is a pair bias (= "4.8° off"), so ignoring the "5–6° off" readings was right.
- **Gyro ruled out:** 4 × +90° then 4 × −90° by the web test turns. The right pair (real) moved +2.1° then back to +0.8°; the gyro said +0.5° then +1.4°. That is 2° or less per 360°.
- **Run (v4.6m), sensors recorded 4×/s with the pose:**
  - Finished in **83.9 s, 16 legs, 0 no-path spins**, one "turn slipped" reset.
  - The brain's end was (0.235, 1.129). **Team: really (218, 92) cm = (0.26, 0.92), 21 cm short in y.**
- **Replay** of the recorded ToF against the walls (scratch script):
  - The pose fitted until 42 s (legs 1–8, within 6 cm).
  - By 57 s (leg 11 at (0.77, 0.82), heading 180°) the readings put y 20–40 cm lower: FR read 785 mm where the wall should be about 500.
  - The error came in during legs 8–10 between close boxes (front ToF 75 mm, side 38 mm). The wheel distance matched the front ToF, so the robot was not stuck. The exact cause is still open.
  - At the end, the believed pose matched 2 readings, while (0.23, 0.91–0.95) matched 4–5. The exit check passed at once on its 2 matches.
- **Change (brain v4.6n):** the exit check always searches ±40 cm. It moves if a pose with no impossible readings has at least 2 more matches and is more than 6 cm away.
  - On this run's recorded data it moves to (0.23, 0.91–0.97); the team measured (0.26, 0.92).
  - In the model with the robot really at the gap (headings 45–135°) it finishes normally.

### v4.6m – v4.6l run: no gap loop, but 23 cm short in y again; stuck check for far ranges
- **Run (v4.6l, USB upload 6 s):**
  - Start walls trusted: right 54, back 41 mm → (2.318, 0.113).
  - Finished in 130.6 s, 25 legs, 2 no-path spins, no STUCK calls. Exit check passed with 2 matches, 0.05 m off.
  - The brain's end was (0.207, 1.147). **Team: really at (223, 92) cm = arena (0.21, 0.92), so y is 23 cm short and x is right.**
  - This is the third run in a row with the y error on the last drive north at x ≈ 0.2 (0.86, 0.79, 0.92).
- **Cause:**
  - Leg 22 drove "370 mm" north from (0.22, 0.80); the robot really got to about y 0.92.
  - The stuck check had nothing to use: the front ToF looked through the gap, and the back ToF saw the start wall about 80 cm away (v4.6k limited the check to < 60 cm).
  - The exit check cannot tell y at that x either: the front looks through the gap, and a short back reading looks like a box.
  - **To find (team):** what stops the robot there, about 10 cm before the gap mouth at x ≈ 0.2 (a floor seam, the exit tape, something low the ToFs miss, or wheels slipping)?
- **Change (brain v4.6m):** the stuck check uses far ToF readings (60–115 cm, front, else back) again, but over 10 cm of wheel travel with a 4 cm margin; far-ToF noise is about ±2 cm. Near readings keep 5 cm / 1.5 cm.
- **Run (v4.6m, USB):**
  - Finished in 189.7 s, 35 legs, 12 no-path spins, end (0.222, 1.129) after a weak exit check (1 match). The team has not measured the real end yet.
  - Leg 22 drove "293 mm" north from (0.24, 0.84) to (0.17, 1.14). The exit check said lost (0.07 m off) and **put it at (0.183, 0.921), almost exactly the team's measured stop in the last run (0.21, 0.92)**.
  - The next try got STUCK at about (0.17, 1.10): front ToF stayed at 337 mm. Then about 70 s of no-path spins around (0.3–0.5, 0.95–1.06) before the weak finish.
  - **In four runs the robot never got past about y 0.92–1.0 at x 0.15–0.25**, 20–30 cm before the gap mouth, while no ToF sees anything there. Something physical and low is blocking it (floor seam, tape, the foot of a box, or the claw / chassis catching). The team is checking.

### v4.6l – Section 1 with the calibrated ToFs; wall hits closed the exit gap on the map
- **Run 1 (v4.6k, offsets applied):**
  - Start walls agreed with the mark: right 58, back 53 mm → (2.314, 0.125). The "disagree" line is gone.
  - Finished in 117.7 s, 19 legs, 2 no-path spins, end (0.220, 1.150). The real end was not measured.
  - One STUCK at (0.83, 0.75): back ToF 386 mm.
  - One exit-check move: 1 match at (0.21, 1.15), moved to (0.09, 1.05) with 5 matches, then drove back to the gap; the second check passed with 2 matches.
- **Run 2 (v4.6k):**
  - Reached the gap mouth (0.20, 1.14) at 109 s. The exit check moved it to (0.24, 1.10) (0.15 m of impossible readings at the old pose).
  - Then 20+ "no path" turns between (0.25–0.49, 0.95–1.10), even after forgetting the whole map. Stopped by hand at about 175 s.
- **Cause (the map at the stop):**
  - The sensed obstacle cells lined the left wall (x 2–4 cm, y 0.92–1.20) and lay across the gap mouth (y 1.18–1.20, x 4–20 cm). Those were wall hits 1.5–4 cm inside the walls: beam width plus 1–2 cm of pose error. Only hits within 1.2 cm of a wall face were ignored.
  - With the 85 mm body the gap leaves about 4.6 cm of room for the centre, so these cells closed it. They came back on every turn after "forget".
- **Change (brain v4.6l):** hits within 4.5 cm of a wall face count as the wall, not a box. A real box that close to a wall leaves no way past anyway, and its far face is still mapped.
- **Uploads:** USB from now on (OTA was too slow / broke off).

### v4.6k – v4.6j run stuck in a no-path loop; ToF calibration (offsets up to 63 mm)
- **Run (v4.6j, build 50):** 20 legs to (0.50, 0.70) in 100 s, then 20 "no path → turn 90°" cycles at about (0.33–0.42, 0.83–0.90). It forgot the whole map 8 times and still found no path. Stopped by hand at 204 s.
  - **Two false STUCK calls:**
    - at 4.7 s: front ToF at 904 mm;
    - at 42.8 s: front ToF at 724 mm.
  - Far ToF readings jump a few cm from one reading to the next, which looked like "not moving". Each false call put the position back about 5 cm and marked fake boxes.
- **ToF calibration (team, 9 Dec):** flat wall at a ruler distance; the readings below are the mean of 10 via the web page, with the old stored offsets included.

  | Sensor | Real | Read | Correction |
  |---|---|---|---|
  | front | 150 | 155 | −5 |
  | front-left (45°) | 238 / 164 (wall in front / at the left) | 270 / 196 | −32 |
  | front-right (45°) | 238 / 164 | 242 / 178 | −10 (−4 / −14) |
  | left-front | 100 | 110 | −10 |
  | left-rear | 100 | 138 | −38 |
  | right-front | 100 | 113 | −13 |
  | right-rear | 100 | 110 | −10 |
  | back | 100 | 163 | −63 |

  - The sonar read 143 at 150.
  - The back (+63) and left-rear (+38) errors explain the "start walls disagree with the START mark" line at every start (back read 122 for about 53).
  - Long readings also break the wall fixes and the exit check (a reading longer than the wall = "impossible").
- **Change (brain v4.6k):**
  - The web command `/api/set?k=tofadd&i=<0-7>&v=<mm>` adds a correction to the stored offset and saves it ("tofo").
  - The stuck check uses only ToF readings under 60 cm (front, else back); the sonar is no longer used for it.
  - After the whole map is forgotten, the robot plans at once instead of turning first: the turn re-sensed the same cells.
- **Applied:** the corrections were saved on the robot by the web command. The old stored offsets were all 0, so the saved offsets are now −5 −32 −10 −10 −38 −13 −10 −63 mm (front, FL, FR, LF, LR, RF, RR, back). Check: the back ToF reads 99 mm at 100 (was 163).
- **Uploads (Wi-Fi vs USB):**
  - OTA over the home Wi-Fi: about 15 min for 1.3 MB, or it broke off with `WinError 10053` (2 of 4 tries).
  - USB: written in 6 s.
  - Ping from the PC: the router answers in 3 ms, the robot in 88 ms on average (up to 324 ms). The robot's own Wi-Fi link is the weak part. espota waits for an answer for each 1.4 KB piece, so a slow link means a slow upload.
  - To try: robot next to the router with the S3 antenna clear, or the robot's own network (GuardianBot-brain) with a laptop that does not need internet.

### v4.6j – v4.6i on the robot: lost again (28 cm in y); stuck check made shorter, turn-slip and exit-check fixes
- **Upload:** v4.6i went over Wi-Fi (OTA, home Wi-Fi 192.168.1.24) in about 15 min, with the warning `Unexpected response from device: '864'` at 100 %. The brain restarted with "software / upload (3)" and the link was OK.
- **Run (v4.6i, build 50):** Section 1 in 125.3 s, 20 legs, 3 no-path spins (at about 0.55/0.52/0.48, 0.81–0.84).
  - The brain's end position was (0.198, 1.145) and the exit check passed weakly (1 match, 0.05 m off).
  - **Team: really at (224, 86) cm from the right wall = arena (0.20, 0.86): y 28.5 cm short, x right.**
  - Five turns took 8–15 s (normal 2–4 s): −47° at 15.5 s, +45° at 25.5 s, −51° at 55.2 s (ended 4° off), −46° at 104.9 s, −2° at 124.1 s.
- **Cause (from the pose trace):**
  - The 14.7 s "turn −2°" was the robot hunting ±2° at (0.233, 1.025) with no position drift.
  - The error came from the last two short legs. Legs 19 (67 mm) and 20 (105 mm) took the brain from y 0.90 to 1.145 while the robot hardly moved, so it was stuck.
  - The v4.6i stuck check missed it, for two reasons:
    - it needs 2 windows of 6 cm (12 cm) inside one leg;
    - the front ToF looked through the exit gap and saw nothing.
  - The exit check could not see it either. At x 0.20 facing north the front ToF looks through the gap, the left ToF matches at both y, and the short back ToF (0.79 vs 1.08 m) looks like a box. With only walls, y there is ambiguous.
- **Change (brain v4.6j):**
  - **Stuck check:**
    - one 5 cm window with a ToF is enough; the sonar still needs 2;
    - if the front ToF sees nothing, the back ToF is used: it must read longer as the robot drives forward.
  - **Turn slip:** a turn on the spot cannot move the centre more than a pivot round one wheel (62 mm × angle + 1 cm). More than that = the wheels slipped, and the position is put back to where the turn started. Log: `turn slipped: …`.
  - **Exit check:** a pass needs at least 2 wall matches. On a weak fit the robot moves only if a pose with no impossible readings and 2 or more extra matches is found; otherwise it accepts.
- **Not yet tested on the robot.** Open: the 8–15 s turns (pinned against boxes or hunting at the 2° tolerance) need the team to watch where they happen.

### v4.6i – the robot got lost by ~35 cm and said "Section 1 done" in the wrong place
- **Seen (team):** at the end of the 100.0 s run the robot really stood at about x 0.30, y 0.79 m (team: "214, 79" from the right wall). The web page (and the brain) had it at (0.224, 1.135), in the exit gap, ready for Section 2.
- **Cause:**
  - After the no-path spin at (0.40, 0.83) the wheels reported about 45 cm of legs (19–23) while the robot moved only about 10 cm. It was stuck or slipping; the turns there show peak PWM 92–104.
  - The position comes from the wheel encoders, and the wall corrections only fix errors under 3 cm. The box map is drawn from the same wrong position.
- **Change (brain):**
  - **Stuck check while driving.** Every 6 cm the wheels report, the front ToF range (or the sonar, for things over 1 m) must have shrunk; it shrinks by exactly the distance driven along the beam. Two windows in a row with less than 1.5 cm = **STUCK**. Then the robot:
    - stops and puts the position back to where it stopped moving;
    - marks the cells ahead and at the front corners as blocked;
    - backs off about 6 cm and plans again.
    - Log: `S1: STUCK at … wheels turned … mm but the front … stayed at … mm`.
  - **Exit check before "Section 1 done".** The robot stands still for 6 steps and compares the averaged ToF readings with the arena walls at its believed position. A reading *longer* than the wall distance is impossible, while a box only makes it shorter.
    - More than 8 cm of impossible readings = lost. It then searches ±40 cm in 2 cm steps for the pose that fits the walls best, moves there, forgets the sensed boxes (they were drawn from the wrong pose) and carries on.
    - After 3 failed checks it finishes anyway. The practice build (no real walls) skips the check.
    - Log: `S1 exit check: …`.
  - **Model check** (Python, scratch only), this run's case: real (0.30, 0.79), believed (0.224, 1.135), headings 45 / 90 / 135°. It was detected as lost every time, and the best fit was within 2 cm of the real spot. At the real gap mouth it passes.
- **Not yet tested on the robot.**

### v4.6h – planner clearance for the real 85 mm body; Section 1 in 100.0 s
- **Why:** the team measured the robot's widest point at **85 mm** from the centre. The planner assumed 75 mm, so the left-front corner caught a box corner (see below).
- **Change (brain):** `R_BODY` 0.085.
  - `R_HARD` 0.086 → **0.096**, `R_INF` 0.096 → **0.106**, `R_SOFT` 0.14 → **0.15**.
  - Squeeze fallback 0.078 → `R_BODY` + 3 mm = **0.088**.
  - That keeps the same 11 mm grid margin over the body as before. The narrowest planned gap grows from about 17 cm to about 19 cm; the squeeze fallback still tries down to about 17.6 cm.
- Also in this upload: the turn report in two log lines.
- **Upload:** USB (COM12, BOOT + RESET by hand). The Wi-Fi upload stalled at 24 % again.
- **Section 1** (Mega build 50, 11.79 V, 1.5 / 0.6, acceleration 0.35, boxes as in the earlier run): `SECTION 1 finished: 100.0 s, 23 legs, 1 no-path spins, end 0.224 1.135`.
  - It went round the box it hit before on the upper side: legs 2–8 via (2.07, 0.38), (1.93, 0.70), (1.74, 0.76).
  - One no-path spin at (0.40, 0.83).
- **Turns (23, two-line report):**
  - Past the target 0.0–5.4°. The 5.4° and 4.9° turns took 6.4 / 4.9 s; most turns 0–2.6°. End errors ±0.9°.
  - Peak 30–70°/s (asked max 34°/s).
  - **Data age max 0 ms; skipped 0–49 old packets per turn.** So in Section 1 the brain does fall behind, and v4.6g throws that old data away. The idle test turns never showed it.
  - **Peak PWM 78–104 at spin start** on the wheel going forward (a slow spin needs about 35–45). That is the Mega KI building up while the wheel is stuck.
- **Open:** the team's observation of this run (any contact?).

### Mega build 50 = build 47 with the OLED switched off (team's choice)
- **Why:** team: "for the test no need the OLED screen". On build 47 one OLED redraw is about 55 ms of I2C, every 500 ms (battery line) and on every brain text. It stalls the speed loop and the 200 Hz gyro (see the speed-step entry below).
- **Change:**
  - `mega_body.ino`: `#define OLED_ON 0`. After start-up the OLED shows the ToF / gyro line and "OLED off (build 50)" once, then is never redrawn.
  - `pins.h`: `BODY_FW_VERSION` 50, copied to `mega_selftest`.
  - Everything else is build 47 (speed loop, KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30, ENC_CPR 613, claw clamps). `OLED_ON 1` gives back exactly build 47.
- **Uploaded** by USB (COM6), avrdude verified 26154 bytes.
  - Mega start-up: `ToF 8/8 gyro ok`, dir 0x2F.
  - Brain link OK after the battery was switched on (11.79 V).
- **Test turns with build 50** (brain v4.6g, fix on):

  | Setup | Turns | Peak rate | Past the target | End error | Time |
  |---|---|---|---|---|---|
  | 1.5 / 0.6 | 2 × +90, 2 × −90 | 53–61°/s | 0.0–3.4° | ±0.5° | 3.6–5.1 s |
  | 5.0 / 1.6 | 2 × +90, 2 × −90 | 112–140°/s | 0.0–1.5° | ±0.5° | 2.4–2.5 s |

  Same as build 47. Robot left at 1.5 / 0.6.
- **Section 1 start with build 50** (1.5 / 0.6, on START, stopped by the PC at the start of leg 3):
  - Leg 1 (135°) drove 0.43 m to (1.95, 0.44), heading 136–140°, the same as build 47.
  - Then the robot stopped short of the box it hit in the earlier run and went around it on the upper side: leg 2 turned to 90° (−47°, 0.0° past the target) and drove 71 mm.
  - Turns: +45° 0.0° past, −47° 0.0° past.
- **Odd:** the battery on the web page read exactly 11790 mV in every reading this session (Mega serial on USB only: 2328). Check against a meter.

### Section 1 run: collision and early finish (team's observations)
- **Collision**, team: at about x 69 cm, y 44 cm from the right wall.
  - The pose trace has it on leg 2: the robot crawled about 0.24 m in 10 s (2.11, 0.29) → (1.82, 0.47), and its heading swung from 135° to 160°. So its left-front corner pushed along a box corner.
  - The box is on the robot's map at x 1.59–1.75, y 0.31–0.49. The leg passed its corner with the centre about 11 cm away.
  - The planner assumes a 75 mm round body (`R_HARD` 0.086, `R_INF` 0.096).
  - **Open:** measure the robot's widest point from the centre. Then raise the clearance and/or stop and replan when the robot pushes without moving.
- **Finished before the gap**, team: the robot said "reached the exit" a little before the real gap.
  - `s1Done()` is true when the centre is 10 cm before the exit line (y > 1.12) and within 3 cm of x 0.22. In a full run the maze code drives on from there. With "stop after Section 1" the robot stops there.
  - End pose by the encoders: (0.221, 1.157).
  - **Open:** a test-build-only drive of the last 15 cm through the gap.


### Section 1 on the arena with v4.6g: 89.1 s, 22 legs, 0 no-path spins
- **Setup:** Mega build 47, 11.79 V, `esp32s3_brain_web` v4.6g (fix on), cruise 0.30, acceleration 0.35, braking 0.90, turns 1.5 / 0.60. Started from the PC over Wi-Fi, "stop after Section 1".
- **Result:** `SECTION 1 finished: 89.1 s, 22 legs, 0 no-path spins, end 0.221 1.157` (the exit gap is x 0.10–0.34 at y 1.22).
- **Turns (21, from the turn report):**
  - 33–95°: past the target **0.0–2.7°** (median about 0.5°), end errors −0.8 to +1.8°.
  - Peak 42–73°/s (asked max 34°/s), 1.7–5.2 s each.
  - No overshoot like 9 Dec.
- Start pose: the start walls disagreed with the mark by more than 6 cm, so the mark was used; the side ToF said 6.5° off. "link lost - waiting for the Mega" again at the start.
- For comparison: 8 Dec runs 83.6 s and 101.4 s (12 spins); 9 Dec run 2: 22 legs in 112 s, then "no path" spins.
- Not checked: whether the robot really left through the exit gap (the team watched it).

### Robot test: before / after (Mega build 47, battery 11.79 V, arena floor, acceleration 0.35)
- **Upload:** `esp32s3_brain_web` v4.6g by USB (COM12). The S3 needed BOOT + RESET by hand. Two Wi-Fi uploads to the test bench (192.168.1.24) broke off at 14–27 %, and one to the brain crawled to 31 % and was stopped. The home Wi-Fi link to the robot is weak (ping 50–140 ms).
- **Test turns** (web page buttons, driven from the PC over Wi-Fi):

  | Setup | Turns | Peak rate | Past the target | End error | Time |
  |---|---|---|---|---|---|
  | Old way, 1.5 / 0.6 | +90, −90 | 60, 91°/s (asked max 34) | 0.0, 1.7° | +0.5, −0.5° | 4.0, 6.5 s |
  | Old way, 5.0 / 1.6 | 3 × +90, 3 × −90 | 95–136°/s (asked max 92) | 0.0–2.2° | ±0.5° | 2.0–3.7 s |
  | Old way, 5.0 / 1.6, web page load from the PC | −90, +90, −90 | 95–135°/s | 0.0–0.4° | ±0.4° | 2.5–2.8 s |
  | New way (fix), 5.0 / 1.6 | 2 × +90, 2 × −90 | 116–142°/s | 0.0–1.2° | ±0.5° | 2.2–2.8 s |
  | New way (fix), 1.5 / 0.6 | 2 × +90, 2 × −90 | 49–68°/s | 0.0–3.1° | ±0.5° | 3.5–4.7 s |

- **Section 1 start, leg 1 turn (+45°):**

  | Setup | Peak rate | Past the target | End error |
  |---|---|---|---|
  | Old way, 5.0 / 1.6 (robot about 25° off the mark) | 105°/s | 0.2° | −0.2° |
  | Fix, 1.5 / 0.6, on the START mark | 57°/s | 1.9° | −0.5° |

  The second turn (+39°, fix) went 2.1° past the target.
- **Straight leg, fix on, 1.5 / 0.6:**
  - Leg 1 drove from (2.30, 0.13) to (1.80, 0.58): 0.68 m by the encoders (672 mm planned), heading 135–140° (target 135°).
  - Leg 2 drove 0.21 m at about 180°. STOP was pressed at the start of leg 3.
  - The real distance was not measured.
- **Result:**
  - The **9 Dec overshoot (24–52°) did not come back**, in either mode. Every turn stopped within 3.1° of the target, so the fix shows no measurable difference today.
  - The idle and leg-1 tests probably did not make the brain slow enough to fall behind. The data-age part of the report was cut off by the web log (110 characters per line), so that is not confirmed.
  - **The start kick is real:** the peak rate is 1.2–2.7× the asked rate, highest at 0.6 rad/s. The brain catches it in time.
  - **What differed on 9 Dec:** battery about 10.8 V (now 11.79 V), acceleration 0.60 (now 0.35), a different floor. A lower battery makes the wheels stick longer, so the Mega KI builds up more (see the model above).
- **Kept:** the v4.6g brain (newest data; it is how the test bench already reads the link). Robot left at 1.5 / 0.6. The fix switch is on at every boot.
- **Changed after the test, not yet on the robot:** the turn report is split into two log lines (`turn … past … end …` and `  data age max … peak PWM …`) so it fits the web log.
- "link lost - waiting for the Mega" again at each Section 1 start (3 times).
- **Open:**
  - Repeat the 5.0 / 1.6 turns with the battery near 10.8 V. If the overshoot comes back, look at Mega KI anti-windup (needs the team's OK, build 47 is frozen).
  - Measure leg 1 with a tape.

### Found in the code: turns steered on Mega data up to ~0.24 s old
- **How it worked:** the Mega sends telemetry every 20 ms whatever the brain does. The brain's `readTelemetry()` took the **first** waiting message, one per 20 ms step.
- **What went wrong:** every slow step (web page request every 0.25 s, map every 0.7 s, logs, planning) left messages waiting in the 1024-byte buffer (82 bytes each, up to ~12 = ~240 ms). The backlog never cleared, so `yaw` and the gyro rate stayed late for the rest of the run.
- **Why the test bench was fine:** its `linkPoll()` reads every waiting message, i.e. always the newest. That is why the test bench Turn 90 ends within 0.2°, while brain turns wobbled (8 Dec) and overshot (9 Dec).
- **Second part, Mega (not changed):** on a slow spin the wheel targets are only 37–99 mm/s. A wheel that sticks lets the KI term build up (it can add up to 160 PWM, i clamp ±40). When the wheel breaks free it runs 2–4× too fast. That would explain peaks of 180–250°/s when the brain asked for at most 57–92°/s. The team asked to keep build 47 and its values, so this is only measured for now (the turn report shows peak PWM).
- **Model, not a measurement** (Python, scratch only: brain turn loop + Mega PI + a wheel that needs 45 or 100 PWM to break free):
  - Old data (240 ms): 3–13° past the target, and the turn never settles before the 12 s safety stop (hunting).
  - Newest data: 0° past, ends within 0.5°, 1.6–3.3 s.
  - The start kick stays (up to ~175°/s with 100 PWM breakaway), but with fresh data the brain catches it before the target.
  - Letting `turnTo` slow down faster than it speeds up made no difference in the model, so it was left out.

### Change v4.6g (brain only; Mega build 47 and all calibration values unchanged)
- `readTelemetry()` reads every waiting message and keeps the newest. `tSim` counts the skipped ones as time.
- **Turn report:** one log line after every `turnTo` (test turns and Section 1): peak rate, degrees past the target, end error, time, max data age, messages skipped, peak wheel PWM L / R.
- **Web page (test builds only):** Test turn buttons −90 / −45 / +45 / +90, and the switch "use the newest Mega data" (on at every boot; off = the old way, for before/after tests).
- **Compile check:** `firmware/hostcheck/check.sh` had been failing since v4.6f (no `esp_system.h` stub, missing WiFi `localIP` / `RSSI` stubs). The stubs were added; it passes now.
- Built: `esp32s3_brain_web` and `esp32s3_brain` OK. Tested on the robot: see above.
- **Test plan:**
  1. Upload by USB.
  2. Wheels in the air: +45 once, check the wheels spin opposite ways, then STOP.
  3. Floor, switch off (old way): +90 ×3 and −90 ×3 at 1.5 / 0.6, then at 5.0 / 1.6.
  4. The same with the switch on.
  5. A straight leg (Section 1 start), to check it is still as good.

---

## 9 Dec 2026 (late) – test bench v4.6f: servos, resets, home Wi-Fi

### Mega code back to build 47 (team's choice)
- **Change:** `mega_body.ino` and `pins.h` restored from git `b2ea311` (build 47); the only difference is `ENC_CPR_DEFAULT` 613. `mega_selftest/pins.h` copied again, and its grip sweep still stops at 30.
- **So the Mega no longer has** the build 48 claw interlock or the build 49 one-row OLED redraw. Its claw clamps are back to grip 0–55 / lift 0–40.
- **Who keeps the claw inside the measured limits:** the brain (GRIP_OPEN 30, LIFT_UP 20) and the test bench (0–50 / 0–34, grip ≤ 30 while lift < 11).
- `mega_body` and `mega_selftest` both build. The robot already runs build 47.

### Team: "no wobble and perfect calibration" – keep it for all future updates
- **Team's verdict on run 3** (Mega build 47, ENC_CPR 613): no wobble, distance right.
- **Change:** ENC_CPR **613** is now the default in the code everywhere: `config.h`, the test bench `Cal`, `mega_body` `ENC_CPR_DEFAULT`, `mega_selftest`, `mega_fake_brain`, `n20_tester_gui.py` (was 2800). A fresh flash or cleared flash / EEPROM therefore starts from the team's calibration.
- **Calibration to keep:** ENC_CPR 613, KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30, dir bits 0x2F, VBAT_CAL 0.786, motion acceleration 0.60 / braking 0.90 m/s², turn spin-up 1.5 rad/s², turn speed 0.60 rad/s.

- **Setup:** Mega build 47, ENC_CPR 613, 10.82 V, floor.
- **Result:**
  - Encoders said 1000 mm (left 989, right 1011; raw counts 4467 / 4587), heading drift 0.3°.
  - The team measured **about 1000 mm** real → **ENC_CPR 613 kept**.
- **All three 1 m runs:**

  | Run | Setup | Real distance |
  |---|---|---|
  | 1 | 613, build 47 | 900 mm (wobbly) |
  | 2 | 681.1, build 49 | 1450 mm |
  | 3 | 613, build 47 | ~1000 mm |

  Runs 1 and 3 had the same settings but differ by 10 %. Run 2 does not fit either.
- **Open:** the spread between runs (wheel slip on the floor, how the distance was measured, or lost encoder counts). Before trusting a single 1 m run, repeat it 2–3 times and compare.

### Rolled back to the state after the first 1 m test (team's choice)
- **Second 1 m drive** (ENC_CPR 681.1, build 49, 10.84 V): the encoders said 1000 mm (L 989, R 1011), heading drift 0.3°. The team measured **1450 mm** real.
- **Why that is suspicious:** the first run gave 900 mm with ENC_CPR 613. An 11 % ENC_CPR change cannot explain a 61 % distance change, so encoder counts were lost in one run, or one of the measurements is off. Not resolved.
- A push-by-hand check was not possible: the geared N20s are too stiff to back-drive. The wheels-in-the-air turn count was planned but not run.
- **Rolled back on the robot** (team): ENC_CPR **613** on the S3 and the Mega, and Mega firmware **build 47** (from git `b2ea311`, built separately, uploaded by USB).
- **Not rolled back:** the code in git stays at build 49 (claw interlock, OLED fix), with ENC_CPR notes kept for the record.
- **Open:** why the 1 m results disagree; the 55 ms OLED stall in build 47 is back on the robot.

- **Result** (10.86 V, floor):
  - Left: 90 % after 168 ms, overshoot **30 %** (was 66 %), holds 251. Right: 129 ms, overshoot **58 %** (was 78 %), holds 253.
- **Telemetry gaps over 30 ms:** **none** (build 47: eight gaps of 52–59 ms in 2.2 s).
- **Speed ripple, 0.7–1.5 s:**

  | Wheel | Build 47 | Build 49 |
  |---|---|---|
  | Left | SD 19.4 mm/s, 214–300 | SD **11.6**, 230–275 |
  | Right | SD 24.4 mm/s, 204–317 | SD **19.1**, 215–280 |
- **Open:** the right wheel still ripples more than the left, and still needs more PWM. The start overshoot is still 30–58 %.

### Speed-step test (floor, 250 mm/s for 1.5 s): wobble = a 55 ms stall every 500 ms
- **Measured** (ENC_CPR 681.1, 10.86 V):
  - Left: 90 % after 220 ms, overshoot **66 %**, holds 256 mm/s. Right: 143 ms, overshoot **78 %**, holds 255 mm/s. Peaks 414 / 445 mm/s; the PWM went up to ~222 at the start.
  - Steady PWM is about 70 on the left and 105 on the right.
- **Found:** the telemetry stopped for **53–59 ms** at 521, 1023, 1162 and 1520 ms. After each stop the PWM dropped to 14 and then jumped to ~150; both wheels swung ±30–40 mm/s, out of step → the wobble.
- **Cause:** `mega_body` redrew all 4 OLED rows every 500 ms (battery line) and again on every OLED text frame (the test bench sends one each second). That is about 55 ms of I2C, and the speed loop and the 200 Hz gyro wait for it.
- **Change, `mega_body` build 49:** the OLED redraws at most **one row per 20 ms pass**, and only rows that changed: text that differs, or the battery moving by 0.05 V or more.
- **Also fixed:** build 48's `clawUpdate()` used `cmd` before it was declared and did not compile (that build had never been uploaded); the function is moved below `cmd`. `mega_body` and `mega_selftest` both build.
- **Open:** the start overshoot (66–78 %) is from KP 0.35 / KI 4.0 on a sharp step; the brain ramps its speed (0.6 m/s²), so look again after build 49. Upload build 49 by USB, then repeat the speed step.

### Drive 1 m calibration (test bench, floor): ENC_CPR 613 → 681.1
- **Measured:**
  - Battery 10.87 V. With ENC_CPR 613, the encoders said 1000 mm (left 971, right 1030), heading drift 0.7°.
  - Real distance **900 mm** (team, tape measure).
  - The team saw the robot **wobble** while driving.
- **Change:** ENC_CPR = 613 × 1000 / 900 = **681.1**, saved in the S3 prefs `cpr` (the brain loads it) and sent to the Mega EEPROM.
- **Open:**
  - The wobble: the gyro steering in the routine (4 mm/s per degree) and/or the speed loop (KP 0.35, KI 4.0).
  - Left and right wheels counted 6 % apart while the gyro held the robot straight (different wheel size, slip, or encoder).
  - Section 1 run 3 (with the STOP-sender log) was not run; the team switched to this calibration.

### Section 1 run 2 on the arena: 22 legs in 112 s, then "no path" turns, ended by a web STOP
- **Start:**
  - The start walls read right 142, back 145, front 1099, left 175 mm (sonar 690). That disagrees with the START mark by more than 6 cm, so the brain used the mark (2.315, 0.125).
  - The robot was placed −1.8° off straight.
- **Seen:**
  - Legs 1–21 took the robot from (2.32, 0.12) to (0.51, 0.86) by 90 s. Several short legs (33–98 mm) and turns of −135 / −180 / −90° on the way.
  - From 94.7 s: `no path` → turn 90° to look around (×4); `no way out on the map` → forget obstacles within 35 cm, then 80 cm.
  - Leg 22 began at 112 s at (0.47, 0.82). The page stopped answering at about 121 s; at 125 s the brain was at READY.
  - Battery 11.0–11.27 V the whole run.
- **Cause of the restart:** the new start log says **`S3 start reason: software / upload (3)`**. In the web build only the web STOP does this (`/api/stop` → `ESP.restart()`). The brain page sends it on its STOP button and on the **Space key**. So both runs (this one and run 1) were most likely ended by a STOP from a browser, **not** by a brown-out or a crash.
- **Open:** who or what sent the STOP (team member on the page?), and where the robot really was compared with the map when it reported "no path".

### Section 1 run on the arena: the S3 restarted during the turn into leg 2
- **Setup:**
  - S3: `esp32s3_brain_web` (with TILT_DEG_MAZE 108), uploaded over the home Wi-Fi.
  - Mega: still **build 47**. It was unplugged before build 48 could go on, so it has the old claw limits and no interlock.
  - Battery 11.16 V. Motion from prefs: acceleration 0.60, braking 0.90 m/s², turn spin-up 1.5 rad/s², turn speed 0.60 rad/s, V_MAX 0.30.
  - Started from the page (`/api/start?s1only=1`), start pose (2.315, 0.125) at 90°.
- **Seen (page polled each second):**
  - Leg 1 turned to about 130° and drove to (1.877, 0.681) by 5.4 s; leg 2 began.
  - Between 5.4 and 10.5 s the page did not answer. Then the brain was back at READY, with its log starting again at 0.0 → **the S3 restarted**.
  - The Mega did not restart: the heading it reports kept turning to 157°.
  - Battery during the run: 11.05–11.16 V.
- **Change:** the brain now logs `S3 start reason:` at start-up (BROWN-OUT / CRASH / WATCHDOG / power on). It shows on the page log after the next restart.

### Servo limits measured with full range (team)
- **Measured:**
  - lift max **34**;
  - grip max **50** with the lift at **11 or more**, but only **30** with the lift below 11;
  - tilt: **79 = camera level**, **60** = up stop, **115** = down stop.
- **Finding:** the brain's camera model assumes the maze view looks 28.6° down (`CAM_PITCH` 0.50 rad; tilt stop pins at −2 / +29°). With 79 = level, the old maze view of 90 was only 11° down, which matches the far-looking picture in the camera check.
- **Change:**
  - `pins.h` GRIP_MAX 50, LIFT_MAX 34, new `GRIP_LOW_MAX_DEG 30` / `LIFT_CLEAR_DEG 11` / `CLAW_SETTLE_MS 300`; `mega_body` **build 48** adds `clawUpdate()`. The lift wins: asking for the lift below 11 closes the grip to 30 first, and the lift waits at 11 until the grip has been at 30 or less for 0.3 s. The grip opens past 30 only after the lift has been at 11+ for 0.3 s. Full-range test mode skips all of this.
  - `config.h`: `TILT_DEG_MAZE` 90 → **108** (= 79 + 28.6; computed, not yet checked on the maze mark), tilt 60–115, `GRIP_OPEN` 35 → 30 (it is used with the lift down), prefs sanity limits 50 / 34.
  - Test bench: the same limits, maze view 108 at start-up, tilt sweep 108 → 79 → 60 → 79 → 108, grip OPEN saves at most 30.
  - `mega_selftest`: the grip sweep stops at 30.
- **Note:** the claw guide's old rule ("open the jaws only with the lift down") still holds for opening up to 30. Wider opening now needs the lift up.

### Camera check on the test bench (battery on, 11.06 V)
- **Result:** the OV7670 is found (ID 0x76) at 13 fps, 160 × 120. The picture is the right way up: the floor is at the bottom and the maze lines run away from the robot.
- **Classes:** both green cubes are marked green. **Neither blue block is marked blue.** In the raw grid they are only slightly blue (sample about R 116, G 124, B 130).
- **Settings in use:** the saved white balance gains R 1.29 / G 1.49 / B 1.00 boost red and green, which makes the blue weaker. These gains may be stale (same open question as Card Buddy).
- **Picture flaws:** a thin purple stripe on the left edge of the picture, and a dotted "other" column on the right edge of the grid.
- **To do:** check left/right with an object on the robot's left; redo **Capture white** on white paper; check blue again.

### Tilt servo works; the test bench limited the servos, and a stuck servo reset the boards
- **Finding (team):** the tilt sweep works (90 → 60 → 90). The test bench page locked every servo to its limits (grip 0–55, lift 0–40, tilt 60–90), so the servos could not be tested over their full travel. When a servo is stuck, the Mega or the S3 resets. Not measured yet: which board resets, the reset reason, and the 5.0 V / 5.5 V rail voltages during the stall.
- **Likely cause (not checked):** a stalled SG90 pulls about 0.7 A from the 5.5 V servo rail, and the logic supply dips with it.
- **Change, Mega** (`mega_body.ino`, `pins.h` build **47**, `protocol.h` copies):
  - `servoL` / `servoR` = **255 (`SERVO_OFF`)** stops the pulses, and that servo goes limp.
  - At start-up the claw stays limp until the brain sends its first command. Before, a Mega that reset would drive the stuck servo again and could keep resetting.
  - **`CTL_SERVO_FULL`** (0x08, held by the test bench only) allows 0–180°. The pins.h limits come back 0.25 s after the page stops.
  - The competition brain never sends either, so its behaviour is unchanged.
- **Change, S3 test bench** (`esp32s3_testbench.ino`, `web/index.html`):
  - Drive tab, **Servos** card: an on/off tick per servo (the claw starts limp), **Speed** in °/s (default 90; the S3 moves the servos toward the slider at this rate), a **Full range 0–180°** tick (asks to confirm first), and **ALL SERVOS OFF**.
  - Sensors → status shows the **S3 last start reason** (BROWN-OUT = the S3 supply dipped), the **Mega restarts seen** (its clock went back), the **link drops** and the Wi-Fi.
  - **Home Wi-Fi like the fun sketch:** it joins the network in `wifi_secrets.h` and shows its address on the OLED; if that fails it falls back to GuardianBot-test / 192.168.4.1.
  - The OTA name is now `guardianbot-brain`, with a new env `esp32s3_testbench_ota_home`.
- **Uploaded (9 Dec, USB):** `mega_body` build 47 on COM6 (verified); test bench on the S3. The S3's port moved COM11 → COM12 between tries, and after the upload it sat in "waiting for download" until RST was pressed. It then joined the home Wi-Fi (192.168.1.24, −63 dBm); the page shows Mega build 47 and the link at 51 fps, and the claw starts limp. Battery off at the time (2.29 V, USB only), so the servos were not moved yet.
- **To do:** stall a servo on purpose, at low speed, and note which board resets, the reason the page shows, and the rail voltages. The page reports the RST button as "power on". Stall a servo on purpose, at low speed, and note which board resets, the reason the page shows, and the rail voltages.
- **Hardware ideas (not done):** a 470–1000 µF capacitor across the 5.5 V servo rail at the servo headers; check that the servo and logic grounds meet at one point.

---

## 9 Dec 2026 – Card Buddy (fun / test sketch, not for competition)

### esp32s3_fun – "Serenade": find a human, face them, play a song
- **Finding:** even at its highest tilt (60°) the camera sees mostly floor, so a standing person shows up as legs and feet. The buzzer is an **active** one-pitch buzzer (pins.h D9), so a "song" can only be a rhythm.
- **Change** (`card_buddy.cpp`, new `serenade.py`):
  - **Song on the robot.** New `/api/song?n=on,off,…(ms)&chomp=1`: a rhythm played on the robot in 20 ms steps, LEDs alternating.
  - **Claw chomp.** The claw opens to half of GRIP_OPEN on each note. The lift stays LIFT_DOWN, and the claw is closed again when remote mode ends.
  - **Tracking.** The PC tracks a person by **movement**: robot still, then 4 camera frames, then turn to the moving blob (stop → look → turn). The front ToF / sonar must see something within 1.5 m.
- **Result on the floor** (battery 10.35 V): the Jingle Bells chorus rhythm (38 notes, 20.8 s) was played **twice**.
  - Song 1: person 517 mm ahead.
  - Song 2: person 172 mm ahead. During song 2 the robot turned to follow the person 7 times (+6 to +15°; front 156–500 mm).
  - Bowed after each song. **0 kicks.**

### esp32s3_fun – remote mode + "Shy Robot" show driven from the PC
- **Change** (`firmware/esp32s3_fun/card_buddy.cpp`, new `shy_robot.py`):
  - **Remote mode.** `/api/remote?on=1`, then `/api/rc` (spin, tilt, LEDs / buzzer, OLED text). Each call returns the sensor frame. `/api/sens` gives the frame alone: 8 ToF, sonar, yaw / gyro, encoders, motor mA, line, floor TCS, keys, battery, camera.
  - **Limits are on the robot:** spin ≤ 0.5 rad/s on the spot (no driving), tilt 60–90°, stop 0.3 s after the last command, kick guard, 3 min limit.
  - **Camera grid** is now 96 × 64 (was 48 × 32: too coarse on the page).
  - No Mega change.
- **Check on the floor** (`shy_robot.py --check`): 0.3 rad/s for 3 s turned **+52°** (left, as asked), 0 kicks, stopped cleanly. Battery 10.70 V.
- **Show on the floor:**
  - Wake-up nod, then a 360° scan at 0.4 rad/s: 86 front ToF / sonar readings; nearest object **297 mm** at 278°. Faced it and "sniffed" (tilt nod).
  - Shy game (60 s): 1 tickle (hand 99 mm at the right side → wiggle ±0.45 rad/s), 1 EEK (83 mm in front → beeps, turned 45° left, camera up, peeked, turned back).
  - **0 kicks.** Battery 10.60 V at the start.

### esp32s3_fun – picture far too green on the web page
- **Seen:** the Card Buddy picture was strongly green (team screenshot).
- **Cause:** the raw camera picture is already neutral (camera auto white balance; mean R 95, G 103, B 96 measured), and Card Buddy applied the brain's saved camera gains `cg` on top (R ×1.29, G ×1.49, B ×1.00 → R 122, G 154, B 96).
- **Change** (`firmware/esp32s3_fun/card_buddy.cpp`): Card Buddy no longer loads `cg` and uses gain 1. The tilt shown while idle now matches the servo. Uploaded over Wi-Fi; the page shows natural colours.
- **Open question (brain, not changed):** the competition brain uses the same `cg` gains for maze tiles. They may be stale too. Redo the K4 white balance before the next maze test and compare.

### esp32s3_fun – camera follows a coloured card
- **What:** new separate PlatformIO project `firmware/esp32s3_fun/` (README there). The S3 looks for a blue / green / red card, tilts the camera to follow it (60–90°), turns **on the spot** to face it (wheels off at power-up, max 0.4 rad/s, never drives forward), and dances (beeps, LEDs, camera nod, ±4° wiggle) when the card is centred. Kick guard: gyro > 1.5 rad/s stops the wheels, 3 kicks switch them off. Uses the brain headers from `esp32s3_brain/` (brain code untouched); same Wi-Fi upload name and password as `esp32s3_brain_web`.
- **Flashed:** over the home Wi-Fi (env `esp32s3_fun_ota`, `--upload-port 192.168.1.24`). The first try failed with "No response from device"; the second worked.
- **Measured at boot:** camera ok, 11.8–12.7 frames/s; Mega link ok; battery 10.93–10.96 V; camera gains 1.29 / 1.49 / 1.00 from the brain prefs. With no card, about 3–12 "blue" pixels were seen at the left edge (pickiness 1.35).
- **Result:** the team reported it **works**. No dance or kick counts recorded (the robot's log after the test showed a fresh boot).
- **Back to the brain:** upload `esp32s3_brain_web` (USB) or `esp32s3_brain_web_ota_home` (Wi-Fi).

## 9 Dec 2026 (night) – new PC, motion defaults, free-floor turn test

No arena available: only the start of Section 1 (gyro zero, first turn, first leg) was run on a free floor. The web page script stopped each run after about 50 cm. No full Section 1 run, so step 2 of HANDOFF section 5 (spins near the exit) is still open.

### New PC: first build and USB upload
- **Seen:**
  - The first `esp32s3_brain_web` build on the new PC stopped with `Failed to install Python dependencies into penv`. Run again, PlatformIO upgraded itself to 6.2.1 and the build worked.
  - The download (compiler, Arduino core **4.0.0**, about 374 MB of libraries for all ESP32 chips) and the unpacking took about 29 min.
  - The upload found no port by itself; it worked with `--upload-port COM12`. After a USB re-plug the S3 came back as **COM11**.
- **Status:** uploaded by USB and verified. The platform is still `stable` in `platformio.ini`, so a new stable release will download everything again.

### v4.6f – web build joins the home Wi-Fi
- **Why:** the PC has one Wi-Fi card. Joining `GuardianBot-brain` cut the PC (and Claude) off the internet.
- **Change** (`web_debug.h`, `platformio.ini`, new `wifi_secrets.example.h`, `.gitignore`):
  - If `wifi_secrets.h` exists (git-ignored, copy of `wifi_secrets.example.h`), the web builds join that network at boot. The OLED shows `WIFI home` + IP for a moment, and the log shows the page address.
  - If the home Wi-Fi is not found in 10 s, the robot makes its own network `GuardianBot-brain` (http://192.168.4.1) as before. The Mega link is kept alive while it waits.
  - New env `esp32s3_brain_web_ota_home` (Wi-Fi upload to `guardianbot-brain.local`; put the IP there if the name is not found).
- **Tested:** the robot joined the home Wi-Fi at **192.168.1.24**. The page, log and sliders worked from the PC. `guardianbot-brain.local` did **not** resolve on this PC, so use the IP.

### Motion defaults pressed
- The values saved on the robot before were **acceleration 0.20, braking 0.60, turn spin-up 1.5, turn speed 0.60** (lower than the v4.6e defaults). **Motion defaults** set 0.60 / 0.90 / 5.0 / 1.60; log: `motion saved: acceleration 0.60, braking 0.90 m/s^2, turn spin-up 5.0 rad/s^2, turn speed 1.60 rad/s`.

### Turns on the spot kick and overshoot
- **Test:** free floor, Section 1 start, leg 1 = turn from 90° to 135°, then drive 672 mm.
- **Seen** (web page samples every 0.15–0.25 s):

  | Turn spin-up / turn speed | Peak turn rate | Heading reached | Then |
  |---|---|---|---|
  | 5.0 / 1.6 rad/s | about 180°/s | about **187°** (52° past) | back to 134° after about 2.5 s |
  | 5.0 / 1.0 rad/s | about **250°/s** | at least **159°** (24° past) | back to 134° after about 1.5 s |
  | 1.5 / 0.6 rad/s | not recorded (the page did not answer for 2.7 s during the turn) | 134.3° after the turn | not reported yet |

  - The user saw the overshoot in the first run.
  - The brain asks for at most the turn speed (1.0 rad/s = 57°/s), ramped up at the spin-up rate (`turnTo`), so the kick comes from the Mega's wheel speed loop (KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30 on the 12 V N20s), not from the brain sliders.
- **Straight legs were good:** cruise about 0.30 m/s, reached in about 0.5 s; heading held within 131–135°. Leg 1 stopped after 0.67 m (as planned) and leg 2 started at the same heading. No `wheel ran the wrong way` warning, so the direction bits 0x2F are right.
- **Left on the robot:** acceleration 0.60, braking 0.90, turn spin-up **1.5**, turn speed **0.60** (S3 prefs).
- **Open:**
  - Look at the Mega speed loop at the start of a spin (PWM_MIN kick, KI wind-up), e.g. with the test bench speed step on a spin.
  - Check the 1.5 / 0.6 turn by eye or with a log.
  - Wheel slip with the new acceleration and braking: not judged yet.

### "link lost - waiting for the Mega" at every start
- **Seen:** `link lost - waiting for the Mega` at 68 s, 299 s, 99 s and 28 s of brain time. Each was logged just before the next `start heading:` line, i.e. when Section 1 was started. The link was OK again right after.
- **Likely cause:** the start (gyro zero, about 1.4 s) stops the link messages for longer than the Mega's link timeout. Not checked in the code yet.

### On the robot after this session
- The S3 was then flashed with the camera fun build "Card Buddy" (branch `claude/compassionate-wescoff-8fd63c`). **Re-flash `esp32s3_brain_web` before the next Section 1 test**, and `esp32s3_brain` for competition.

## 8 Dec 2026 (evening) – Section 1 with the real walls

### v4.6e – wheels slip when starting and stopping
- **Seen:** the wheels slip sometimes on the floor; Section 1 finished in 84 s and 101 s.
- **Cause:** speeding up at 0.8 m/s², braking at 1.2 m/s² and turn spin-up at 8 rad/s² are too much for the grip.
- **Change** (`config.h`, `esp32s3_brain.ino`, `web_debug.h`):
  - New defaults: acceleration **0.6 m/s²**, braking **0.9 m/s²** (planned stops 0.8 × braking), turn spin-up **5 rad/s²**, turn speed 1.6 rad/s.
  - All four are sliders on the web page (Section 1 tab), plus a **Motion defaults** button.
  - They are saved in S3 prefs `acc`, `brk`, `tacc` and `tw`, loaded at boot, and logged as `calibration: acceleration …`.
- **Status:** built and checked on the PC, not yet run on the robot.

### v4.6d – Section 1 crawls, repeats legs, spins with "no path"
- **Seen** (log 8 Dec, 21:19):
  - **Legs in pairs** (1/2, 3/4, 5/6 …): same place, same heading. Half the time it was standing still.
  - **Legs 12–14:** three re-plans in 0.3 s without moving.
  - **Around (1.6, 1.0):** endless "no path" spins. After the map was cleared, the gaps were closed again within 2 s.
- **Causes:**
  1. After every turn it re-planned because the sensors always see something new while turning. So every turn was followed by a second, identical leg.
  2. While driving, the leg was checked with a stricter clearance (9.6 cm) than the planner allows (8.6 cm), so short legs next to boxes were stopped on their first step.
  3. Every single ToF/sonar reading out to 80 cm (ToF) / 40 cm (sonar) became an obstacle. The 25° ToF beam is ±17 cm wide at 80 cm, so hits off box edges were drawn in the middle of gaps, and one wrong reading closed a gap for good.
- **Change** (`esp32s3_brain.ino`, `config.h`):
  - Re-plan after a turn only if its own leg got blocked.
  - The drive check uses the planner's limit (R_HARD).
  - A cell becomes an obstacle only after **2 hits**.
  - **Free-space carving:** a ToF beam that reaches past a marked cell wears it down, and after 4 such beams it is removed (arena walls never are).
  - Map ranges for Section 1: ToF **45 cm**, sonar **25 cm** (`S1_TOF_MAP`, `S1_US_MAP`).
  - Standing next to a box, the first 8 cm of a leg may pass cells as clear as the one it stands on, so it can drive away.
- **Result** (log 8 Dec, 21:48): Section 1 **finished**: 83.6 s, 35 legs, 0 spins; then 101.4 s, 17 legs, 12 spins near the exit.
- **Still open:** the spins near the exit around (0.3–0.5, 0.75–0.9). A map screenshot during a spin is needed to tell real boxes from false readings.

### v4.6c – Wi-Fi upload (OTA)
- **Change:** ArduinoOTA in `esp32s3_brain_web`, `esp32s3_brain_s1practice` and the test bench (password `aprobotix26`).
  - Envs: `esp32s3_brain_web_ota`, `esp32s3_brain_s1practice_ota`, `esp32s3_testbench_ota`.
  - An upload is refused while a run or test is going. When one starts, it brakes and shows `OTA UPDATE` on the OLED.
  - The partition table already has app0/app1.
- **Note:** switching between brain and test bench, the competition build, and the Mega still need USB.

### v4.6c – Section 1 start pose wrong, endless "no path"
- **Seen** (brain log):
  - Start pose (2.195, 0.268) instead of (2.32, 0.13): the right and back ToF read about 12–14 cm long.
  - Then "no path" for ever, because the robot stood closer than R_HARD to an obstacle.
- **Change:**
  - A\* lets the robot use cells within 10 cm of where it stands (at a high cost), so it can drive out.
  - "No path" escalates: back off 6 cm, then forget sensed obstacles within 35 cm → 80 cm → the whole map.
  - The stuck back-off is a real ~8 cm.
  - The start heading from the side ToF pairs is ignored if > 4°.
  - The start pose from the walls is used only if within 6 cm of START; otherwise the mark.
  - New log line `start walls: right … back … front … left … -> x y`.

### v4.6c – `esp32s3_brain_web` build errors
- **Seen:** `'PQ' / 'P2' / 'Seg' / 'CamPose' was not declared`.
- **Cause:** a small function defined early in the sketch moved the function prototypes that PlatformIO inserts above the custom types.
- **Fix:** it became the macro `WEB_LINK_OK()`. The prototype conversion is now checked on the PC with PlatformIO's own converter.

### v4.6c – Section 1 web page
- **Change:** `web_debug.h`, active only in the `WEB_DEBUG` builds; not for competition (rule 4.2).
  - Wi-Fi `GuardianBot-brain` / `aprobotix26`, page http://192.168.4.1.
  - Live map (walls, sensed obstacles, path, sensor beams, robot), Start, "stop after Section 1", speed, STOP, sensors and log.

## 8 Dec 2026 (afternoon) – turning

### Brain turns wobble ±20°
- **Seen:** the 1 m drive and 90° turn were exact on the test bench, but the brain's turns wobbled ±20° around the target.
- **Cause:** the Webots turn profile (4 rad/s, 25 rad/s²) overshoots with the Mega speed loop plus link and gyro lag.
- **Fix:** a proportional turn with a lag lead, the same as the test bench: `TURN_KP` 2.5, `TURN_WCAP` 1.6, `TURN_WMIN` 0.22, `TURN_LEAD` 0.10, and a stop tolerance of 0.7°.

### Heading drift −62° in 10 s
- **Cause:** the gyro bias was taken while the robot moved (6 °/s off).
- **Fix:**
  - The Mega re-zeroes the bias after 1 s standing still with a steady rate.
  - Test bench gyro routines stand still for 1.3 s first.

### Battery read 14.5 V, meter 11.4 V
- **Fix:** `VBAT_CAL` 0.786 in `mega_body`.

### Motor loop overshoot 58–122 %
- **Measured:** PWM 60/110/160/210 → 210/555/912/1205 mm/s.
- **Fix:** KFF 0.15 (was 0.33), KP 0.35, KI 4.0, PWM_MIN 30 (wheels start at PWM 30 left / 44 right).

### ENC_CPR 2800 was 4.5× too big
- **Measured by hand:** one wheel turn = 619 left, 607 right.
- **Fix:** ENC_CPR **613**, sent to the Mega EEPROM by the test bench (bytes 2–3). Drive 1 m is now exact (989 / 1012 mm).

### "Robot turns the wrong way": the gyro was upside down
- **Seen:** at first this looked like a swapped left/right.
- **Real cause:** the gyro is mounted upside down. Hand 90° left read −88.7.
- **Fix:** the gyro-flip direction bit 0x20 (test bench Gyro tab), and left/right un-swapped. Bits are 0x2F.

## 7–8 Dec 2026 – first power-up and test bench

### Claw servo buzzes and turns randomly
- **Cause:** the Servo library's timer interrupt jitter.
- **Fix:** servos on Timer5 hardware PWM (D46 lift, D45 grip). Limits raised: grip 0–55°, lift 0–40°.

### Joystick forward drove backwards; 360° spin never stopped
- **Fix:**
  - Motor and encoder signs became runtime direction bits saved in the Mega EEPROM (test bench Tests → Wheel directions, with **Swap L/R** in software because the robot is built).
  - A run-away guard stops a wheel driven hard the wrong way.

### Camera tilt
- Limited to **60–90°** (`TILT_MIN_DEG` / `TILT_MAX_DEG`). 90 = maze view, 60 = camera up.

### Colour sensor (TCS3200)
- Floor colours use `classifyTcs()`:
  - dark (< 40) = floor;
  - blue or green if > 40 and 1.4× the other two;
  - otherwise junk.
- **To do:** the floor white capture read 15/15/17. Redo it on the white floor.

### Wi-Fi network not showing
- The S3 still had the self-test sketch on it. Upload the test bench.

### S3 ↔ Mega link
- Checked with the S3 self-test `m` (S5). Wiring PNG: `hardware/electronics_v4.6/mega_wiring_v46.png`.
