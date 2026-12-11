# Hand-off for ChatGPT on the HP Victus – Webots runs (11 Dec 2026)

From the Claude main session on DESKTOP-ADITHYA. The team wants **all Webots runs on the HP Victus** (it is faster).
On DESKTOP-ADITHYA, Claude sessions write the code: Section 1, Section 2, Section 3, Robot runs (the only one that
touches the real robot) and Website. You run the simulations and report the results.

## Rules
- **Run and report only. Do not edit firmware or brain code.** The Claude section sessions own the code; edits on
  both sides would conflict in `esp32s3_brain.ino`. If you find a bug, describe it (file, function, what goes wrong,
  log lines) in your result file.
- Use your Field Kit **Arena lab** (`firmware/tools/fieldkit/`, `arena.py`) and the headless Webots judge, as you did
  for the 11 Dec seeds. 897 CPR for both the emulated Mega and the SIL brain.
- Record the brain commit hash, the layout seed/checksum and the run ID for every run. Only numbers Webots produced.
- Commit as `AdithyaWijewickrama <adithyawi3@gmail.com>` with no AI co-author line, on branch **`chatgpt/webots-results`**
  (cut from `chatgpt/offline-fixes`). The team pushes.
- Plain, short English.

## Where results go
One file per job: `Phase 02 - Final Round/docs/webots/2026-12-11_<job>.md` (for example `..._W1_section1.md`)
with a table per run, plus raw logs/paths next to it (small files only; link big replays by path).

## Jobs (on `chatgpt/offline-fixes` @ `1f31f71` unless a newer branch is named later)

### W1 – Section 1 (stop after Section 1)
- Layouts: seeds 0, 1, 2, 3 + two new random seeds (say which).
- Per run: S1 crossing time, body contacts, no-path events, parking offset at the maze opening (mm, left/right),
  final heading, and whether the exit alignment check passed or stopped the routine.
- Also one run with a crooked start of about 10 deg to each side.

### W2 – Section 2 (maze)
- Layouts: the reference maze; the **team's real maze** (tiles BLUE c2r3, c4r1, c7r4, c8r2; GREEN c5r3, c9r1 –
  walls from `docs/runs/2026-12-10_maze_layout_team.png`); two random seeds.
- Each layout with `CAM_TILES 1` and with `CAM_TILES 0` (floor sensor only).
- Per run: exit time, tiles found vs true (by cell), false walls (cell edges closed that are open), clues
  (blue, green, right, left) vs reference, stuck / no-path events.
- Explain the earlier full run that counted **0 maze tiles** (floor reflectance model? camera off?).

### W3 – Section 3 (board)
- Section 3 restart, seed 0, clues **3, 2, 5, 4**: last time the ToF check found all 4 pieces (cells 2–5) but the brain
  stopped with **"Board unresolved"** at 61.7 s. Re-run and save the full brain log of the board decision.
- Seed 0 full replay: it picked **cell 8, winning cell 7**. Save the board-look log (camera colours per cell vs the
  real pieces) so we can see whether the camera overrode a clue.
- Section 3 restart from correct clues on 3 more layouts: chosen cell vs winning cell, pickup, placement turn
  result (the earlier one timed out), time.
- One full run: must finish under 600 s; report section times.

## UPDATE 11 Dec evening – run the jobs on the new section branches (all pushed)

Run each job on its section's branch (not on `chatgpt/offline-fixes`):

| Job | Branch @ commit | What changed | Runs |
|---|---|---|---|
| W3 | `claude/section3-dc4f22` @ `1b087ba` | Clue pieces are certain; the camera only fills missing pieces; a turn timed out within 2° is accepted | Seed 0 restart, clues 3,2,5,4 (was "Board unresolved"); seed 0 full run (cell chosen vs 7); restarts on layouts w08_s3, w24_s3, w25_s3; one full run < 600 s. Save the `board decision` log lines. |
| W2 | `claude/section2-f8b7ad` @ `393b20c` | Rescan reopens long false walls; `CAM_TILES` default 0 | Team maze (`docs/webots/section2_team_maze_layout.json`) and reference with `-DCAM_TILES=1`; two random layouts with CAM_TILES 0 and 1. Score each with `test/tools/s2score.py`. Already done on this PC: team maze CAM 1/0 (old build), reference CAM 0 (new build) – all correct. |
| W1 | `claude/section1-5d8e1e` @ `c26c561` | West-wall x fix, 3 entry tries, 2 cm shift threshold | S1-only SIL (`build_sil.sh -DSIL_ROBOT -DSIL_S1_ONLY`) on seeds 0, 1, 2, 3, 101, 202: time to `section 1 done`, contacts, end pose (x − 0.22 m, heading). Recovery on seed 1 with `-DSIL_S1_XERR=0.06f` and `-DSIL_S1_XERR=-0.07f`: look for `west wall puts x`, the shift or `try 2`, then `centred`, 0 contacts. |

## Order
W3 first (two bugs are waiting on its logs), then W2, then W1. Commit after each job so the team can push results early.
