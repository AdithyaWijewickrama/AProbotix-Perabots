# Hand-off – "errors" session, 10 Dec 2026 (for Claude Code on another computer)

Read first: `HANDOFF.md`, `CLAUDE.md`, then **`Phase 02 - Final Round/docs/GuardianBot_v4.6_open_errors.md`** (the error list,
most dangerous first). Every test is in `docs/GuardianBot_v4.6_hw_test_log.md` (newest first).
Rules: commit as `AdithyaWijewickrama <adithyawi3@gmail.com>`, no Claude co-author line; log every change/error in the hw
test log; plain short English for the team.

**Update 10 Dec ~10:00:** the truth-test branch is MERGED into this branch: brain **v4.6v** = v4.6s2 (truth-test drive, R_WHEEL 0.0218) + v4.6u (light web page, escape-zone fix). Builds (web + competition env), host check and SIL compile pass. Not on the robot yet (the robot runs v4.6s2). Next step 4 below is done; upload v4.6v and record an S1 run.

## Branches
| Branch | What | Brain |
|---|---|---|
| `handoff/errors-2026-12-10` (this) = `claude/errors-9039e6` + this note | light web page, escape-zone fix, error tracker | **v4.6u** (not on the robot) |
| `claude/robot-truth-test-bff0ca` | ground-truth test drive, R_WHEEL 0.0218, run 8 | **v4.6s2 = ON THE ROBOT now** |
| `claude/webots-sim-1b6b19` (PR #19) | SIL / Webots work | older |

The two brain lines must be **merged** (team decides). R_WHEEL 0.0218 is already in v4.6u; the truth-test drive is only in v4.6s2.

## Team decisions (10 Dec)
- **Compete with the web build** `esp32s3_brain_web` (light page), not the no-Wi-Fi env: there are 30–40 min of calibration time
  with Wi-Fi before the runs, and the no-Wi-Fi build has untested timing. Ask the organisers whether Wi-Fi may stay on during
  runs (rule 4.2).
- R_WHEEL 0.0218 (truth-test drives), ENC_CPR 613, Mega build 50 (unchanged).

## What this session did
1. **v4.6t – light web page during runs** (commit 7b9e4c2): no map / rays / path while running, log by `?since=`, 1 s poll,
   new `wmax` = slowest page request (µs) on the page, the "SECTION 1 finished" line and the logger CSV. Logger updated.
2. Uploaded v4.6t over Wi-Fi and ran **S1 run 7** (stopped by the user at 56 s): `wmax` **2.1 s** → `handleClient()` blocks the
   20 ms loop on a slow client = cause of "link lost" and skipped packets (error E3). Then robot-truth-test put v4.6s2 back.
3. **v4.6u – A* escape-zone fix** (error E4, run 8 touched boxes 8 and 1): escape cells near the start must be no closer to
   anything than the robot is now (1 cm slack). In `astar()` (`escMin`). Not run in SIL or on the robot yet.
4. Host check builds with MinGW (strnlen_s guard). **Note:** `check.sh` fails again when a local `wifi_secrets.h` exists
   (test bench home-Wi-Fi code; WiFi stub lacks mode/begin/status/setHostname/setSleep/disconnect, WIFI_STA, WL_CONNECTED). Fix: add them to `hostcheck/Arduino.h` WiFiClass.
5. Tracker `docs/GuardianBot_v4.6_open_errors.md` with exact hardware steps for the brown-outs (E1).
6. Copies of what goes on the robot: `D:\UoR\Perabots\Final\testing` on the team PC (not in git).

## Next steps (in order)
1. **E1 brown-outs (team, hardware):** follow the steps in the tracker (volts across each joint, re-solder, 470–1000 µF at the S3).
2. **E3 – move the web server to its own task on core 0** (team OK still needed). Plan: `xTaskCreatePinnedToCore(webTask, …, 8–12 KB, prio 1, core 0)`
   running `bweb.handleClient()` + `ArduinoOTA.handle()` every 5–10 ms; `webPoll()` in the loop keeps only the breadcrumbs and the
   `webStopReq` check. Guard `wlog` with a `portMUX` (logf_ writes from the loop, webStatus reads from the web task). `/api/set` writes
   single floats (OK). Then check `wmax`-equivalent: time `step()` instead (max step duration).
3. **E4:** build v4.6u in SIL (`firmware/sil/build_sil.sh`, compiles OK) and ask the user before any Webots run; then a robot S1 run
   with the seed17 layout; check legs never get closer than ~96 mm to mapped boxes (`firmware/tools/s1_map_check.py`).
4. Merge `claude/robot-truth-test-bff0ca` and this branch (team OK), bump the version, upload, record a run
   (`python firmware/tools/s1_run_logger.py --ip <robot IP> --start --out docs/runs/<name>`).
5. Host check WiFi stub (item 4 above).

## How to upload (from this PC it worked twice at 11.79 V)
`pio run -d "Phase 02 - Final Round/firmware/esp32s3_brain" -e esp32s3_brain_web_ota_home -t upload --upload-port <robot IP>`
(needs `wifi_secrets.h` – not in git – for the home Wi-Fi; robot was at 192.168.1.24). Charge the battery first (brown-outs).
