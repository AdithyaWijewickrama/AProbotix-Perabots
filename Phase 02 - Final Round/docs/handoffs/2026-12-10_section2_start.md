# Section 2 (maze) – start here (10 Dec 2026)

Short hand-off for the Section 2 session. Read this instead of the long history. Details: newest entries of
`docs/GuardianBot_v4.6_hw_test_log.md` and `docs/GuardianBot_v4.6_open_errors.md`.

## Code and robot
- Branch **`section2`**: brain **v4.6w** = every Section 1 fix + the first maze fixes (v4.6s2–s5) + light web page
  + A* escape-zone fix. Builds (host check + SIL). **Not on the robot yet.**
- Robot brain now: **v4.6s5** (truth-test branch, Wi-Fi upload). Mega: **mega_body build 50** (build 47 + OLED redraw off). Don't change the Mega without the team's OK.
- Team decision: compete with the **light web build** `esp32s3_brain_web` (Wi-Fi only for the 30–40 min calibration
  time). Rulebook bans external transmitting/receiving equipment during an attempt: confirm with the organisers, and consider Wi-Fi off at START.
- Uploads: brain over Wi-Fi (OTA, home Wi-Fi), USB if it fails. Copies of uploaded builds go in `D:\UoR\Perabots\Final\testing`.

## Calibration in use (don't change without the team's OK)
- ENC_CPR 613, R_WHEEL 0.0218 (10 Dec tape drives), HALF_TRACK 0.0645 (as built), dir bits 0x2F.
- As-built geometry (`hardware/as_built/README.md`); ToF offsets = code defaults (10 Dec sensor cal); body radius 85 mm.
- Motion: real-robot settings as saved in the S3 prefs (acc/brk/tacc/tw); KFF 0.15 / KP 0.35 / KI 4.0 / PWM_MIN 30 on the Mega.

## Section 1 status
- Run 8 (v4.6s2): reached the exit in 136.8 s, end ~1 cm off. Box touches fixed in code (v4.6u, untested).

## Section 2 status (maze runs on 10 Dec, robot started in the S1 exit gap)
- Run 1 (v4.6s2): start x 9 cm wrong (left ToF saw the arena wall) -> hit c2 r1. Fixed v4.6s3 (entrance x from both walls).
- Run 2 (v4.6s3): legs had no heading hold / centring -> hit c6 r3. Fixed v4.6s4 (mazeSteer).
- Run 3 (v4.6s4): centring too strong after pose jumps, swung 35° -> hit c4 r3. v4.6s5 caps it at 12°.
- Run 4 (v4.6s5): result in the hw test log (truth-test session's last entry).
- Open: front stop did not trigger when pushing on a wall ("wiggle, no progress"); pose jumps from wall fixes / sideAlign;
  tile detection (camera votes) not yet checked on the real maze. Maze layout photo: `docs/runs/2026-12-10_maze_layout_team.png`.

## Open errors (see the tracker)
- E1 S3 brown-outs: ~3 ohm in the 5 V/GND path to the S3 -> team hardware steps (find the bad joint, add a capacitor).
- E3 web `handleClient()` can block the loop up to 2.1 s -> "link lost", skipped Mega packets (fix: web/OTA in a core-0 task, or Wi-Fi off at START).
- E7 left-rear ToF reads short from 60 cm (tilted?). E10 S3 silent after USB flash until RST.

## Rules
- Run the robot only when the team asks; the team can't copy logs, so Claude starts and records runs (`firmware/tools/s1_run_logger.py`, `--full` for the maze).
- No Webots runs unless the team says (ask first). No videos. Read log summaries, not whole logs.
- Log every change/error in the hw test log (newest first); commit as AdithyaWijewickrama, no Claude co-author line; push only when asked.
- Use graphify (`graphify query/explain/path` from `Phase 02 - Final Round/`), `graphify update .` after changes.
