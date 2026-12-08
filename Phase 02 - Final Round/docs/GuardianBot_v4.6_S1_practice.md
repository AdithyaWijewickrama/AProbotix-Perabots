# GuardianBot v4.6 – Section 1 practice on the carpet (no walls)

**Setup:**

- 9 × 4 ft black carpet (274 × 122 cm). The field is the **real Section 1 size, 244 × 122 cm**, from the carpet's **left** edge. Put a tape line across the carpet at **244 cm**; the last 30 cm on the right is spare.
- 20 white boxes, assumed 10 cm cubes like the real obstacles.
- Same brain as for competition, built as **`esp32s3_brain_s1practice`**. It has the web page (Wi-Fi `GuardianBot-brain`, http://192.168.4.1): live map, Start/STOP, speed and motion sliders. It can be uploaded over Wi-Fi with `esp32s3_brain_s1practice_ota`.
- How the Section 1 algorithm works, the web page, and tuning: [GuardianBot_v4.6_section1_guide.md](GuardianBot_v4.6_section1_guide.md). Results go into [GuardianBot_v4.6_hw_test_log.md](GuardianBot_v4.6_hw_test_log.md).

![Layout](images/s1_practice_layout.png)

## What the practice build changes

The env `esp32s3_brain_s1practice` is in `firmware/esp32s3_brain/platformio.ini`.

- **Field size:** the map is the field, `PRAC_W` = 2.44 m × `PRAC_H` = 1.22 m: exactly the real Section 1, in its frame:
  - **x** = cm from the **left** edge;
  - **y** = cm from the **near** edge;
  - START is at the right-hand near corner, facing away;
  - the exit gap is at the far edge, 10–34 cm from the left.
- **No walls:** the carpet edges are walls **on the map only**, so the robot never plans off the carpet. It never corrects its position from walls, because there are none.
- **Start pose:** there is no wall beside the robot to measure, so it takes its start position from where you place it. Put it exactly on the mark.
- **Speed:** 0.20 m/s cruising (competition 0.30). The web page slider changes it. Acceleration, braking and turn settings are web sliders too, saved on the robot.
- **Finish:** it stops when its centre passes y = 112 cm inside the exit gap. Then it beeps, lights the green LED and shows `S1 DONE <time>` and its end position on the OLED. It does **not** go on to the maze.

The only difference from competition is that there are no walls. If you use a different area, change `PRAC_W` / `PRAC_H` in that env.

## Before the first run (must be done)

1. **Gyro sign:** test bench → **Gyro → Flip gyro sign**. Turn the robot left by hand: the heading must go **up**.
2. **Left / right:** **Tests → 2**. If the status says SWAPPED but the gyro was the real problem, press **Swap left / right** once to undo it. **Spin LEFT wheel** must turn the robot's **left** wheel forward.
3. **ENC_CPR:**
   1. **Tests → 6**: **Zero**, turn each wheel exactly one turn forward, then **Use as ENC_CPR**.
   2. Check it with **Calibrate → Drive 1 m** on the floor; it must read about 1000 mm.

   The test bench now sends the value to the Mega's EEPROM as well, so no re-flash is needed.
4. **Gyro → 4 Turn 90° left and back:** turns left, back within 2°, encoder / gyro 0.9–1.1.
5. Capture the report (Tests tab) and keep it.

## Placing the boxes

Measure each box **centre** with a tape:

- **x** from the left edge;
- **y** from the near edge (the long side where you stand; the robot starts at its right-hand end).

Put a strip of tape at the start and at the exit gap.

| # | x cm | y cm | # | x cm | y cm |
|---|---|---|---|---|---|
| 1 | 195 | 5 | 11 | 140 | 107 |
| 2 | 195 | 15 | 12 | 140 | 117 |
| 3 | 195 | 25 | 13 | 85 | 5 |
| 4 | 195 | 35 | 14 | 85 | 15 |
| 5 | 195 | 45 | 15 | 85 | 25 |
| 6 | 195 | 55 | 16 | 85 | 35 |
| 7 | 140 | 67 | 17 | 85 | 45 |
| 8 | 140 | 77 | 18 | 220 | 95 |
| 9 | 140 | 87 | 19 | 165 | 30 |
| 10 | 140 | 97 | 20 | 45 | 80 |

- Boxes 1–6 make a wall at x 195 from the near edge up to 60 cm.
- Boxes 7–12 make a wall at x 140 from the far edge down to 62 cm.
- Boxes 13–17 make a low wall at x 85 up to 50 cm.

So the robot has to weave: up beside the start, left over the first wall, down between the walls, left under the second wall, then over the third and up-left to the exit.

The planner on the brain finds a 3.1 m route with at least 10 cm clearance from every box (checked with the same A* and clearance rules as the firmware). The robot only knows the boxes it sees, so its real route can differ a little.

**Start:**

- Robot centre at **x 231.5, y 12.5** (its back about 5 cm from the near edge, its right side about 5 cm from the 244 cm tape line).
- Facing **straight away** from you (+y), square to the edges.

## Running it

1. USB in, PWR 5V lead out. Upload **`esp32s3_brain_s1practice`** to the S3 (PlatformIO sidebar → `6 esp32s3_brain` → env `esp32s3_brain_s1practice` → Upload). The Mega keeps `mega_body`.
2. **To read the log:** leave the S3 on USB, with PWR still unplugged, and the serial monitor open at 115200, with a long cable. Otherwise unplug USB and plug PWR in.
3. Battery on. Place the robot on START. The OLED shows `READY 1:GO`.
4. Press **K1** and keep still for 1.4 s (gyro zero). It drives.
5. **Stop it:** battery switch, or press **K1** again if it heads off the carpet.

**What to write down:**

- time;
- number of boxes touched (each one is a collision);
- the end position on the OLED;
- where it hesitated or reversed.

Send the serial log if you had USB connected.

## Good result

- Reaches the exit gap without touching a box.
- Under about 30 s at 0.20 m/s.
- Smooth 45° / 90° headings, at most a few short back-offs.

## If it goes wrong

| Symptom | Cause | Fix |
|---|---|---|
| turns the wrong way at the first turn | gyro sign or swap wrong | Before the first run, steps 1–2 |
| drives much too far / overshoots every leg | ENC_CPR wrong | step 3 |
| drives into a box it should see | a ToF reading or offset wrong | Sensors tab radar with a box at 20 cm in front of each sensor; Calibrate → ToF offsets |
| stops and turns in place repeatedly | a box too close to its route (corridor < 25 cm) | check the box positions against the table |
| heads off the carpet edge | start pose wrong (not on the mark / crooked) | place it exactly, square to the edges |

**Back to competition:** upload the default env **`esp32s3_brain`**.
