# Section 3 – ready for robot (11 Dec 2026)

Branch `claude/section3-dc4f22`. The commit is the one that adds this note. The details are in the hw test log entry "Section 3 board decision".
Code only: not flashed, not run in Webots yet, ESP image not compiled here (no PlatformIO on this PC).

## What changed (Section 3 only)
- The clue pieces are certain. With complete clues (4 different positions) the robot does **no board look and no
  inspection**: it goes straight to pickup and placement.
- With overlapping clues, the camera and the ToF place only the missing pieces. The camera is ignored when it
  contradicts a clue piece or puts a piece on a cell the ToF found empty.
- A Section 3 turn that times out within 2° of its target is accepted (the earlier placement turn timeout).

## Build and flash (Robot runs session only)
- Env `esp32s3_brain` (competition) or `esp32s3_brain_web` (practice with the web log). Build it first: it was only
  host-checked here.
- Mega: unchanged (build 51).

## What the team should check
1. **Restart with complete clues** (saved clues, e.g. the real board's four values): the log must show
   `clue 1..4 -> position`, then the board rows `[S3] board B G .`, then `winning move`, with **no**
   `camera board look` and **no** `inspection pass` lines. Write down the cell chosen, the correct cell, and the time to END.
2. **Overlapping clues** (put two clues on the same value): the log must show `board decision (clues + camera)`, and
   if the camera is not enough, `inspection pass` lines and `board decision (clues + camera + ToF)`. Note whether the
   camera was "used" or "IGNORED", and the ToF hits per position.
3. Placement: watch for `turn timed out ... accepted` lines. The piece must end inside the cell, and the robot must not touch the other pieces.
4. Record real numbers only (cell, time, hits) in the hw test log.

## Claw safety
- **Open the jaws only with the lift fully down** (the code does: lift down, then open). If the piece is set down
  half-lifted, stop the robot.
- Never drive the lift past LIFT_UP. Servos from the 5.5 V buck, not the Mega 5 V.
- First placement test: robot on the board, hand near the K-stop, pieces you can afford to knock.

## Board inspection on the robot (runs 10/11): proposal
- **Camera:** in the 10 Dec robot logs (`docs/runs`) the board look saw "nothing" in 4 of 6 runs (run 10 and maze runs 5, 6, 8).
  It saw wrong cells and colours in run 11 (`1:B 3:G 8:B`, real board B in 3/5, G in 2/4) and `6:G 7:G` in run 9.
  The fitted pitch was 9.7, 10.3, 15.6, 17.8, 18.4 and 18.8°. The search allows 9.7–18.9° (±0.08 rad in `boardCalibrate`), so 4 of 6 fits sit at
  an edge. The real camera angle is probably outside the window, so the grid fit fails and the pieces land
  in the wrong cells. In Webots it reads cell 4 BLUE when 3 (blue) is in front of it. Do not trust it alone: the code
  now uses it only when it saw exactly the missing pieces and agrees with the clues. Bench step: put 2 B + 2 G on
  known cells, run the board look 5 times from the exit junction, and measure the real camera angle with the tilt at
  TILT_LOOK. Then centre the search on it (or widen it to ±0.15 rad).
- **ToF inspection:** run 10 found 0 pieces with 4 on the board. The newer per-pass line (`side ToF < 20 cm`,
  `min ... mm`) shows whether the side ToFs saw the pieces at all (expected ≈ 60–65 mm from the side sensors).
  In Webots the same passes found all 4 (hits 10–20 per cell). Bench step: one inspection with the pieces placed,
  save the log. If the min distances are > 200 mm, the side ToFs miss the 50 mm pieces (height or tilt: E7 left-rear).
- **Colour gap:** with overlapping clues and no usable camera colours, the brain must guess the colours of 2
  pieces. In the offline sweep it was wrong on 224 of 720 boards. A colour source on the inspection pass is needed for these
  cases (e.g. a short camera look at each occupied cell from close range).

## Webots jobs (HP Victus, W3)
- Re-run the seed 0 restart (clues 3, 2, 5, 4) and the seed 0 full run with **this** build: chosen cell vs 7, board
  decision lines, placement result, time.
- 3 more restarts from correct clues (for example w08_s3, w24_s3, w25_s3 truths) and one full run under 600 s.
