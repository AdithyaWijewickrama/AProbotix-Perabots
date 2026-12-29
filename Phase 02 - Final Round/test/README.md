# test – Final Round test harness (docs/TEST_PLAN.md)

None of this is needed to run the robot. It tests the robot code on many random but legal arenas, times every run with a neutral judge, and compares it with the best possible run.

**Results so far:** see `PHASE_C_FINDINGS.md`, `FIXES.md` and `results/phaseC.md`.

## Folders

- **`worlds/` + `protos/`:** the test worlds.
  - Open any `worlds/*.wbt` in Webots R2025a and press play.
  - They use the real `../simulation/protos/GuardianBot.proto`.
  - They also use the real robot code, through `controllers/test_runner`, so there is only one copy of it.
- **World names:**
  - `wNN`: full mission from START;
  - `wNN_maze`: the robot starts at the maze entrance;
  - `wNN_s3`: Section 3 restart with the saved clues;
  - `_hard`: 43 cubes, deceptive maze, more loops, 5–7 tiles;
  - `_deceptive`: dead ends near the exit, long side branches;
  - `_straight`: same arena as without it, robot placed exactly straight;
  - `_crooked`, `_cNN` / `_cmNN`: robot placed NN degrees off straight (m = minus);
  - `_tight`: 43 cubes, legal under the strict 20 cm-robot route check;
  - `w15*`: **illegal** stress tests (no route for a 20 cm robot), flagged in the reports and not counted;
  - `w00_official`: the rulebook arena.
- **`truth/<world>.json`:** the true map:
  - cubes, maze walls, dead ends and tiles;
  - the clues;
  - the board and the robot's clan;
  - the correct winning cell(s).
- **`results/`:**
  - `runs.zip`: the raw data of every run (unzip it into `results/` to get `runs/`; `analyze.py` needs it);
  - `runs/<world>_<python|sil>/`: the judge's true path (`judge_path.csv`), the result, and the robot's log;
  - `ref/<world>.json`: the best possible run per section;
  - `analysis/<run>.json`: the numbers behind the table;
  - `plots/<run>.png`: real path over the best path, with stops; `overview_N.png` puts the plots side by side;
  - `phaseC.md` / `phaseC.csv`: the summary table.

## Tools (`tools/`, Linux, Webots R2025a)

| Command | What it does |
|---|---|
| `python tools/gen.py <name> <seed> [full\|maze\|s3]` | Make a test world. Env options: `NOBS=a-b`, `LOOPS=a-b`, `NTILES=a-b`, `DECEPTIVE=1`, `STRAIGHT=1`, `CROOK=deg`. Every arena is checked for a 20 cm-robot route (rulebook 4.1). Seed 0 = the official arena |
| `bash tools/run.sh <name> [python\|sil]` | One headless judged run. `sil` runs the real ESP32-S3 brain firmware via `simulation/controllers/mega_sil` |
| `python tools/reference.py <name>` | Best possible run per section on the true map, with GuardianBot's limits (0.30 m/s, 3.8 m/s², turn on the spot ≤ 5.2 rad/s) |
| `python tools/analyze.py --all` | Gap analysis, pictures and the table for every run |
| `python tools/contact.py "w*_python.png" 5` | Overview sheets of the pictures |
| `python tools/compare.py <before analysis dir>` | Before/after table for a fix (`--md file` to save it) |
| `bash tools/camera_study/capture.sh <world> <tilt rad>` + `python tools/camera_study/detect.py <pitch>` | Fix 4 camera study: one board-look frame from a still robot, then the board detector on it (`results/fix4_camera_study.md`) |

`tools/judge.py` is the supervisor that `run.sh` adds to its throwaway copy of the world. It is never in the test worlds themselves.

## Section 2 only on Windows

From the Final Round directory in Git Bash, build and run the maze-only brain:

```bash
SIL_OUT=brain_sil_section2 bash firmware/sil/build_sil.sh -DSIL_ROBOT -DSIL_S2_ONLY
python -B test/tools/run_section2.py offline-build/section2-straight 0 1 2 3 --brain firmware/sil/brain_sil_section2.exe
CROOK=12 python -B test/tools/run_section2.py offline-build/section2-plus12 16 --brain firmware/sil/brain_sil_section2.exe
CROOK=-12 python -B test/tools/run_section2.py offline-build/section2-minus12 16 30 --brain firmware/sil/brain_sil_section2.exe
```

Each command takes a new output directory and writes a `summary.json` alongside the run logs and true pose traces. The Section 2 judge checks the exit pose, contacts above 6 mm to exclude floor contact, the shortest route length, all four clues, and the location and colour of every tile. The Field Kit uses rendered floor RGB when available and simulated floor-sensor readings otherwise.

The summary includes visit counts from the firmware and the judge's true chassis position. A visit is an arrival within 60 mm of the cell centre on both axes. Consecutive samples in the same cell count once. Returning after another cell-centre arrival counts as a repeat entry.

Add `-DSIL_REVERSE_DEAD_ENDS` to the Section 2 build to test backing out after confirming a coloured dead end. Pass `--leave-open` to the runner with one seed to show Webots and pause at the result. The Webots console prints each cell arrival, any reverse manoeuvre, the four clue totals and the individual tile locations.

Add `-DSIL_REVERSE_CORRIDOR` as well to extend a reverse along the planned straight corridor. The controller requires visited cells, confirmed openings and two confirmed side walls at every intermediate cell. It stops at the planned turn and checks fresh rear clearance throughout. The run summary reports the longest completed reverse in cells.

For a continuous Section 2 and 3 run, build with the reverse flags and omit `-DSIL_S2_ONLY`. Pass `--include-section3` to the runner. It starts at the maze entrance, checks the maze clues and board-look frame count, and verifies the collected piece's final position against the winning board cells and the robot's arrival at END.
