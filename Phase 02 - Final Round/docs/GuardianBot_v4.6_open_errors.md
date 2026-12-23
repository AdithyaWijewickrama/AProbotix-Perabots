# GuardianBot v4.6 – open errors tracker

## G9 Live R2 · 24 December 2026

- **FIXED-CODE** Excessive revisits and skipped junctions. R2 covered all 36 cells in 114 offline cases. The effect on repeat count depends on the layout. Check actual coverage and repeats on the uncoloured practice maze.
- **FIXED-CODE** Earlier false openings at H2–H3 and I3–I4 affected turn counts. R2 distinguishes blocked travel from a confirmed wall and excludes blocked openings from clues. Check both edges and turn counts during the next real run.
- **VERIFIED** R2 boots idle with the Mega linked. Both live maps refreshed over Wi-Fi while stationary.

## G9 Live follow-up · 23 December 2026

- Fixed the stale obstacle map and the Section 1 checkbox affecting keypad runs. Verified the live endpoints at idle and snapshots offline.
- Physical movement, tile counts and supply stability still need checking during a run. Watch for repeated close boundaries and unknown tiles.

One line per robot / firmware error, most dangerous first. Kept by the "errors" Claude session (branch `claude/errors-9039e6`).
Details of every test are in [GuardianBot_v4.6_hw_test_log.md](GuardianBot_v4.6_hw_test_log.md). Last updated: 10 Dec 2026.

Status: **OPEN** (cause not found), **CAUSE** (cause found, fix not done), **FIXED-CODE** (fixed in code, not tested on the robot), **HW-STEPS** (team must do the steps below), **VERIFIED** (works on the robot), **CLOSED**.

| ID | Symptom | Evidence | Cause | Status | Owner |
|---|---|---|---|---|---|
| E1 | S3 brown-out restarts (also with motors off) | Start reason BROWN-OUT; buck 5.0 V but S3 5 V pin 4.6 V at idle (robot-truth-test, 10 Dec ~04:30) | ~3 ohm in the 5 V / GND path to the S3 (Dupont joints suspected); Wi-Fi peaks 0.4–0.5 A drop it > 1 V | **HW-STEPS** (below) | team |
| E2 | S3 crash (panic) in S1 run 6 at 277 s | `S3 start reason: CRASH (panic) (4)`, no backtrace | Most likely loop-task stack overflow (web handlers run deep inside the loop). v4.6s: 16 KB loop stack + RTC breadcrumbs (stack / heap / last log line printed after a crash) | **FIXED-CODE** (no crash in runs 7, 8; run 7 lowest free heap 11 KB, block 7.7 KB: watch) | errors |
| E3 | Control loop stalls: "link lost – waiting for the Mega" at S1 start, 12–43 Mega packets skipped per turn | Run 7 (v4.6t): slowest page request **2.1 s** (`wmax`), though the light page sends < 1.5 KB | `WebServer.handleClient()` runs inside the 20 ms `step()` and blocks on a slow / kept-open Wi-Fi client | **CAUSE** – fix proposed: web server + OTA in their own task on core 0 (waiting for team OK) | errors |
| E4 | Robot touched boxes 8 and 1 in S1 run 8 although both were mapped | Run 8 (v4.6s2) legs 43–45: 40 / 38 / 156 mm legs, centre 65 mm from box 8 (body 85); leg 12: 61 mm from box 1 | A* "escape zone" (10 cm around the start) let the path use any cell, even inside a box, with or without trouble at the start; it moves with the robot, so short legs inched it through a 12.7 cm gap | **FIXED-CODE** v4.6u: escape cells must be no closer than the robot is now (1 cm slack). Box 1 may also have been mapped late (not checked: no map at 45 s) | errors |
| E5 | S1 exit check moved a correct pose 12 cm back at the gap (run 6) | Run 6 log 250.7 s | Too few wall matches at the gap mouth were treated as "lost" | **VERIFIED** – v4.6s fix; run 8 (v4.6s2) finished at the exit in 136.8 s, end ~1 cm off | — |
| E6 | SIM: artificial low strip run still ends ~28 cm off | webots-sim SIL runs (PR #19) | Stuck check does not fire against a low obstacle under all ToFs (SIM only; not in the arena) | **OPEN** – needs a Webots run (ask the user first) | errors |
| E7 | Left-rear ToF reads short from 60 cm (−16 … −154 mm) | Sensor calibration 10 Dec | Probably tilted down (sees the floor far away) | **HW-STEPS**: check it is level, re-run `sensor_cal.py` for LR | team |
| E8 | Two brain builds in parallel (v4.6s2 truth-test, v4.6t/u errors) | branches | — | **CLOSED** – merged into `handoff/errors-2026-12-10` as **v4.6v** (10 Dec ~10:00); builds, not on the robot | — |
| E9 | Host check failed on Windows (MinGW `strnlen_s` clash); test bench WiFi stub | `check.sh` | Stub redefined a MinGW function | **OPEN again** – MinGW clash fixed, but `check.sh` fails when a local `wifi_secrets.h` exists: the test bench home-Wi-Fi code needs WiFi.mode/begin/status/setHostname/setSleep/disconnect, WIFI_STA, WL_CONNECTED in `hostcheck/Arduino.h` | errors |
| E10 | After a USB flash the S3 stays silent until RST; Wi-Fi uploads sometimes time out | robot-truth-test, 10 Dec | Not known (USB auto-reset / Wi-Fi with low 5 V, see E1) | **OPEN** – OTA worked twice on 10 Dec at 11.79 V | — |

| E11 | Reset reported after pressing K1 | Team saw WIFI joining after K1. Firmware shows it only in ESP32-S3 setup. | Unknown. Check S3 start reason and preceding K4 STOP or web STOP diagnostics | **OPEN** | team |

| E12 | False opening between c4r1 and c5r1 | Physical run counted blue at c4r1 then excluded it from the clues because the map showed two openings | The optional team-maze profile keeps this known wall closed. The supplied-map Webots run counted the tile and matched all clues. | **FIXED-CODE** | team |

## ChatGPT offline candidate

| Finding | Status in this copy |
|---|---|
| Section 2 entrance rejected a valid crooked start | K2 uses the measured side ToF angle at the entrance and stops if it cannot identify the maze. On seed 16, true entrance heading error fell from 9.0° to 0.2° at a +12° placement. Hardware verification pending. |
| Section 2 SIL link timeouts during concurrent runs | The simulated link now allows host scheduling delays between lockstep frames. The hardware watchdog keeps its configured deadline. |
| Section 1 rejected valid crooked starts | Fixed in code. The right pair and rear ToF must agree with the START corner before a larger correction is accepted. Updated Webots replays crossed the exit on seeds 0–3 without a recorded body contact. Physical alignment remains to be checked. |
| Physical Section 1 exit alignment | Fixed in code and passed Webots seeds 1–3 at 897 simulated CPR. The brain turns to +Y before entering the opening and checks centring before reporting success. The physical K1 run with the earlier build had hit the wall left of the opening and stopped facing −X. Physical verification of the new exit routine remains pending. |
| ESP web link during physical practice | The USB startup trace reported `192.168.1.24`. The PC could not reach the page, so the physical K1 run had no streamed telemetry. |
| Web practice camera HTTP | Camera detected and home Wi-Fi reported at startup. HTTP timed out on PC and phone. Direct practice AP and paced camera requests are built and staged for USB. Hardware verification pending. |
| Latest ESP USB choice | Field Kit stages both Section 1 exit images and offers explicit BOOT/RST download mode. Older server processes rejected the new targets before opening the port. The USB tab now disables those choices on older processes and displays the uploader output. The 13:52 competition ESP flash verified on COM12. |
| Permanent camera tile decision and missing camera fallback | Fixed in code. Offline tests cover false camera colour, camera-only empty readings, and direct sampling. |
| Stale range votes and false walls | Build 51 tags fresh conversions. The brain processes each packet once for maze evidence, records a stalled traversal separately and rescans boundaries that may hide unread cells. Host regression and the Section 2 reference simulation passed. Hardware validation remains pending. |
| Maze failure advancing into the board | Fixed in code. Route failure or unusable maze clues stops the run. Previous saved clues survive. |
| Section 3 sensing and placement | Fixed in code. Maze sensing is cleared and failed movement or unresolved board evidence aborts placement. Mocked successful placement and END checks pass. |
| E3 control loop and watchdog evidence | HTTP servicing during motion runs in its own task with snapshots. RTC diagnostics run at boot before other logs. Physical Wi-Fi timing and the underlying watchdog cause remain to be verified. |
| E9 host-check stubs | Host check covers web and non-web firmware. The stubs now support the Wi-Fi calls used by the optional home-network configuration. |
| Venue testing | [Field Kit](../firmware/tools/fieldkit/README.md) and an autonomous 897 CPR USB candidate are staged. Full Webots had zero recognised maze tiles. A Section 3 restart found the winning cell, then timed out during placement. Confirm colour and placement in practice. |
| Competition firmware selection | The Field Kit records comparable physical results against the exact 897 CPR USB image. Section 2 recovery matched the reference Webots clues and placed in the wrong board cell. A clean physical full run is still needed. The connected ESP advertised OTA, with no Mega telemetry during the read-only check. |
| Replacement 6 V N20 calibration | Team confirmed 897 CPR. The Mega build with PWM_MIN 54 and KFF 0.22 compiled offline. Test the new speed-control constants under load after flashing. |

## E1 – hardware steps (brown-outs): find the bad joint, then add a capacitor

Robot on the bench, battery charged, motors off, S3 running (Wi-Fi on). Multimeter on DC volts (2 V or 20 V range).

1. **Total drop:** red probe on the LM2596 OUT+, black probe on the **S3 5V pin** (on the S3 board itself). Write it down (was ~0.4 V; good < 0.1 V).
2. **Find the hop that loses it** – measure the volts **across** each joint on the 5 V side (red on the buck side, black on the S3 side):
   a. buck OUT+ → deck 5 V input pad; b. deck 5 V input → Mega 5V1 header **R7C23**; c. R7C23 → S3PWR pin 1 **R5C43**; d. R5C43 → S3 5V pin (PWR cable + its Dupont ends).
3. Same on the **GND side** (red on the S3 side, black on the buck side): S3 GND pin → S3PWR pin 2 **R5C44** → deck GND → buck OUT−.
4. **Any hop above 0.05 V is bad.** Typical: a loose Dupont housing, a thin jumper wire, a cold solder joint. Re-solder it, or replace that hop with a short soldered wire (0.5 mm² or thicker), 5 V and GND twisted together.
5. **Capacitor:** solder a **470–1000 µF, 10 V or higher** electrolytic across 5 V / GND right at the S3 carrier (S3PWR R5C43 = +, R5C44 = −; **stripe to GND**), plus a 100 nF ceramic next to it if you have one.
6. **Check:** S3 5V pin ≥ **4.9 V** at idle and ≥ **4.75 V** during a Wi-Fi upload (watch the meter during an OTA). Report the numbers; they go in the hw test log.
7. Do not raise the buck above 5.0 V to hide the drop: the Mega and sensors share that rail.
