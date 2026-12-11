# GuardianBot Field Kit

Open **Start-FieldKit.cmd** on the venue laptop. The local dashboard is
[127.0.0.1:8765](http://127.0.0.1:8765/). Python serves it from this checkout.
If you opened `index.html` directly, the launch screen links to the running dashboard.
Practice controls use the ESP test bench over its local network or access point.
USB programming and Webots need no Wi-Fi or internet connection.

## Saturday, 12 December 2026

Bring university IDs. Practice in **DO2 from 7:00 a.m.**, approximately
**30–40 minutes per team** on a separate practice arena. Finish programming
and hardware adjustments before handing the robot over. The official
competition is in **DO1 from 8:30 a.m. to 3:15 p.m.** Check your assigned time
with the officials.

The **two minutes at the official arena** are for battery handling and the
robot's built-in calibration. Rulebook §5.3 excludes uploads, code changes
and other hardware adjustments during this period. Follow the officials'
instructions. The robot's **K4 CAL** button selects its onboard white-balance
routine when idle. The OLED tells you where to place the white reference.
The competition period is **15 minutes with up to three starts**. Use the
autonomous image and onboard controls for official attempts. See the
[final-round rulebook](../../../docs/PeraBots2026_University_Final_Round_Rulebook.pdf)
and the participant instructions supplied by the organizers.

## Use the practice window

Use **Calibration** for range, floor colour, camera, white balance and QTR
reference captures. Use **Practice bench** for powered checks and recordings.

| Time | Check | Evidence to keep |
| --- | --- | --- |
| First 4 min | Battery, regulated 6 V motor rail, Mega link, idle gyro | Save idle trace. Record battery and regulator readings, payload, tyre and surface condition. Confirm 897 CPR. |
| Next 8 min | Floor colour and camera | Capture white, black, blue, green and red under venue light. Check blue and green across the frame and under shadow, then board pieces, camera tilt and focus. Save white balance if needed. |
| Next 7 min | ToF, sonar and line sensors | Check near and far from the sensor face, one aiming direction at a time. Compare error and spread. Check a line reference on all eight channels and the centre over the tape. |
| Next 9 min | Loaded straight drive, gyro turn, braking, grip and lift | Use marks and the same payload. Compare one parameter at a time. Write actual distance, sideways offset, braking distance and visible slip into the recording. Check servo pose and hold physically. |
| Remaining time | Autonomous USB image and full practice check | Lead with a confirmed camera/floor-colour check. Allow time to flash, restore power, verify calibrations and complete a real practice run before handover. Shorten low-priority tests if time is limited. |

### Practice evidence

- **ToF + sonar:** choose the sensor facing the measured reference. Use a flat
  target, for example near 100 mm and farther at 400–600 mm. Invalid or
  out-of-range observations are excluded from the statistics. Apply a ToF
  reference only while the same target is still in place. Verify at the other
  distance. The bench exposes the front sonar; a back reading can be absent.
- **Colours + camera:** compare raw floor RGBC and camera centre RGB alongside
  the firmware's B/G/floor/unknown classes. Red, white and black are reference
  swatches. The course detector is not a five-label classifier. Use **Native
  bench** for exposure, live camera controls and the individual board views.
- **Motion:** the recorder saves current estimates per wheel, packed PWM,
  battery input voltage, encoders, gyro, commands, sensor channels and servo
  targets. The scope of the current estimate is the motor drivers; use a meter
  for the 6 V rail or battery current. A measured tape offset or external
  video provides evidence of slip that wheel counts alone cannot provide.
- **Acceleration and braking:** make an identical low-speed run with different
  values, one parameter at a time. Mark where braking starts or use a fixed
  camera angle. Compare tape travel, stopping distance, offsets and visible
  slip. The test uses the practice bench command path and reports the inputs.
  Selecting a profile does not write the autonomous controller's gains.
- **Line:** capture QTR white and black references, verify which side channel 1
  is on, then run the bounded low-speed PC practice tracker. Validate the
  competition firmware's own Section 3 line following in a full practice run.
- **Servos:** exercise one pose at a time within the displayed grip, lift and
  tilt ranges, support the claw and check movement yourself. Reported values
  are commands and targets, since the servos have no angle feedback.
- **Run library:** open earlier onboard CSVs, review the linked timeline and
  attach tape measurements and setup notes. New capture folders save the raw
  onboard CSV, sample data, robot state, inputs and notes. A trace records only
  the interval during which the recorder is enabled. It cannot reconstruct
  data from an earlier run that was never recorded.

## Compare competition firmware

Open **Competition firmware** to compare the Wi-Fi-disabled ESP32-S3
images built for the 897 CPR setup. Each USB package carries the exact
source commit and SHA-256 checksums. **Open USB firmware** selects that
package for the normal USB confirmation and verification.

The latest **Section 1 exit alignment** candidate parked centred in three
Webots replays. Its full replay matched all four maze clues, then selected
the wrong board cell. Check the piece and winning cell on the physical arena.
Review **Test evidence** for the archived physical trials and the Webots
replays. The quickest archived physical finish shown, v4.6x10 at 421 s,
used incorrect maze counts. The floor-sensor v4.6x11 run reached END in
436.6 s with five of six tiles and zero false tiles. Its source has legacy
613 CPR defaults. Earlier-source links are for reference.

For current hardware, record each complete or stopped practice attempt
under the same layout name. Mark a clean finish when all four Section 2
clues, the correct piece in the winning cell, and END are confirmed. The
page shows the observed clean-finish rate and quickest clean time per
layout, with the attempt count. Older hardware and Webots don't enter
those figures. Observations are saved in
`offline-build/fieldkit/competition-runs` with the exact image checksum.
**Read installed ESP** requests the practice bench's web status and shows
the Mega link, reported battery voltage and saved CPR when available.

## Upload through Field Kit

The browser page controls the USB uploader on this PC. Open **USB firmware**
and choose one of the staged targets in **offline-build/fieldkit/usb**.
If the Section 1 exit packages are disabled with an older-server message, use
`/usb` on the current Field Kit server. Restart an older Field Kit process to
load the updated uploader.

1. Turn off the robot, disconnect the battery and close serial monitors.
2. For the ESP, disconnect its external 5 V PWR lead and attach only its
   native USB to the PC. Hold **BOOT**, tap and release **RST/EN**, then
   release **BOOT**. For the Mega, attach only the Mega by USB.
3. Select **ESP32-S3 · Section 1 exit, competition** for Wi-Fi-off autonomous
   use or **ESP32-S3 · Section 1 exit, web practice with camera** for robot web controls.
   Select **Mega 2560 · calibrated 6 V body** only when installing the Mega
   image. The existing verified Mega remains usable with either ESP build.
4. Click **Scan ports** and choose the COM port. For an ESP in download mode,
   leave **ESP is in download mode** checked. Confirm the one-board USB setup,
   click **Verify and flash over USB**, and confirm the prompt.
   Keep **ESP is in download mode** checked for the robot S3: automatic reset
   did not work on it (11 Dec). After the flash the ESP restarts by itself
   (watchdog reset) and its COM port number can change. The result shows the
   chip MAC: the robot S3 is **68:9d:d2:c1:48:38**; any other MAC means another
   board was flashed.
5. Watch the uploader output and wait for the verified result. Use **Show latest upload log** to reopen the most recent job or open an older USB job from the Run library. Unplug USB, reconnect the ESP 5 V lead if
   disconnected, restore the robot battery, and power on.

The ESP writes four verified regions and preserves NVS calibration. The Mega
programmer verifies the flash while preserving EEPROM. The competition image
boots with Wi-Fi off. The robot dashboard has no browser upload page.

### Live practice camera

After flashing the web practice ESP and restoring normal robot power, leave the
robot idle and open `http://192.168.1.24/cam` if that is its home-network IP.
If home Wi-Fi times out, join **GuardianBot-brain** using the team's usual
practice AP password and open `http://192.168.4.1/cam`. The direct AP is also
available when the ESP joins the router. The page shows the camera image, the
classified grid and live RGB and classification for camera and floor sensor.
The practice camera pauses during a drive.

## Arena lab

**Generate layout** from a seed (0 is the rulebook example). Drag or add Section
1 boxes, cycle Section 2 tiles and edit the numbered Section 3 board cells.
Use **Toggle maze wall** and click an internal grid edge to add or remove that
segment. Tile positions stay fixed. **Save layout** keeps the edited wall and
tile layout in the run library. Generate a new seed to start a different maze.
Choose a full run or a Section 2/3 start, then click **Run Webots**. For an isolated Section 3 test, enter four distinct saved
clues if the generated layout's clues overlap. The app runs
the repository's headless Webots judge and software-in-the-loop brain. The map
overlays true position, robot odometry and contacts. Move the replay slider to
see where the two paths diverge. Export the scenario, full-rate judge path,
odometry, controller log, result and `section2.json` with expected and detected
blue/green tile counts, left/right turns, counted tile positions and exit status.
The hardware web run logger also saves a `.section2.json` report beside its log. A custom board can intentionally disagree
with the clues; it is useful for stress testing. Simulation results remain
separate from real robot observations.

The first offline full check of the rulebook layout crossed Section 1 without
a recorded contact. It mapped the maze but reported no blue or green tiles,
so the Section 3 controller stopped on invalid clues. Treat the staged
autonomous image as a candidate pending venue camera/colour validation. A separate
Section 3 restart with valid saved clues found the winning position and picked
up the blue piece, then timed out on the placement turn. Review both traces in
the run library before treating a configuration as ready.

### Build the physical maze

The rulebook specifies a **2440 × 1220 mm** Section 2 footprint and a
**9 × 4** maze with **250 mm** cell pitch measured between wall centrelines.
Lay out a **2250 × 1000 mm** grid between the outer wall centrelines. Use
walls **12 mm thick and 100 mm high**, leaving about **238 × 238 mm** clear
inside a fully walled cell. In the Field Kit layout, the entry opens into
column 1, row 1 from the south and the exit opens from column 9, row 4 to the
north. Mark the grid from the centrelines, then fit wall pieces flush at the
joints. Place blue and green tiles in selected dead ends. Use unequal totals
and leave some dead ends bare.

### Latest Section 2 offline result

The updated reference run used the hardware-style turn controller, conservative
motion settings and a floor reflectance fallback for all-zero rendered frames.
It reached the maze exit in **393.7 s** and matched **3 blue, 2 green, 3 right,
3 left**. The fallback supplies simulated sensor readings from the area under
the sensor. The run verifies the planner and clue pipeline, with physical
lighting and traction still to be checked on the robot. In the same run,
Section 3 reached END but placed the piece in cell 8 while the reference
winning cell was 7. That board-reading error is separate from the maze clues.

## Live run (practice web image only)

Watch a real brain run on the PC. Practice web images only (`esp32s3_brain_web`,
`_s1practice`): the competition image has Wi-Fi off (rule 4.2). Nothing changes
on the robot. The PC only listens; the physical stop is the primary stop.

1. Start the Field Kit, open **Live run**, enter the robot IP (home Wi-Fi
   `192.168.1.24`, or join **GuardianBot-brain** and use `192.168.4.1`) and click
   **Connect**. The header shows *Robot connected* while the brain answers.
2. **Start Section 1** sends `/api/start?s1only=1` after a confirm (wheels in the
   air for the first run of a new build). **STOP** (or Space) is always sent,
   even when not connected.
3. Recording starts by itself when the brain reports `running`, and stops when
   the run ends or the robot clock goes back (S3 restart). Runs are saved in
   `docs/runs/<date>-<section>-<n>/`: `.log`, `.track.csv` (same format as
   `s1_run_logger.py`), `.map`, `.maze.json`, `.section2.json`, `meta.json`
   (IP, start text, duration, end reason, last ESP image flashed from this PC)
   and `raw.jsonl` (every reply). Every reply while connected also goes to
   `offline-build/fieldkit/live/<time>-<ip>.jsonl`. **Saved runs → Replay**
   plays a run back with the slider.

How it talks to the robot: the browser only asks the local server
(`/api/live/*`); `live.py` is the only thing that asks the robot, one request
at a time.

| Stream | Brain endpoint | When |
| --- | --- | --- |
| status, pose, log | `/api/s?since=<seq>` | every 1 s, always on (3 s while requests fail) |
| range rays, planned path | same reply | draw toggles; the brain sends them only when idle |
| camera (the robot's own 48 × 32 view) | `/api/camraw` | every 1 s, toggle, **also during runs** |
| S2 maze | `/api/maze` | every 2 s, toggle |
| S1 box map | `/api/map` | every 5 s, toggle, idle only (plus once after a run) |
| colour | `/api/col` | button only, idle only (the brain answers 409 during a run) |

During a run only `/api/s`, `/api/camraw` and `/api/maze` are asked. The camera
picture during a run comes from the brain's run snapshot (copied once a second
by the control loop, a 3 KB copy, same cost as `/api/maze`); the 10 Dec watchdog
restarts with camera requests were before the snapshots. The picture is drawn
under **Streams** with its age, and every picture is kept in the run's
`raw.jsonl`.

**Test bench vs brain image (11 Dec 2026).** Practice bench and Calibration read
the test bench (`/api/state`, `/api/grid`). The brain web image (practice,
S1 exit web) has neither: before 11 Dec Field Kit got a bare 404 / timeout. Now
it says the robot runs the brain image and points to Live run; the camera grid
falls back to the brain's `/api/camraw`. Mock tests:
`python -B offline-tests/fieldkit_link_test.py` (test bench, brain image,
camera during a run, stalled Wi-Fi). The request log in the
tab shows each request with its result and time; the link widget shows the
latency and failures of the last 30 s.

**Brain web image joins the Wi-Fi but the page never answers (11 Dec 2026, late
night).** Seen on the S3 with the camera: the log says "on home Wi-Fi, page
http://192.168.1.24", then no ping, no page. Cause: the brain started the camera
before the Wi-Fi (the test bench does Wi-Fi first) and the web build has very
little internal RAM left. Fixed in the brain web image: Wi-Fi starts first. The
USB serial log prints the free internal RAM at boot and a `[health]` line every
10 s (free RAM, Wi-Fi state, signal, IP); check it when the page does not answer.

**Coordinates.** The brain already reports its pose in the arena frame that the
Arena lab draws (`config.h` arena section, `test/tools/gen.py`): origin = the
south-west inside corner of Section 1, x east along the 2.44 m side, y north
toward the maze, heading 0° = east, 90° = north. START = (2.315, 0.125) facing
90°; maze grid x0 0.095, y0 1.33, 0.25 m cells; S1 map 122 × 68 cells of 20 mm
from the origin. So the tab draws the pose as it comes (no transform).
Physical check: robot on the START mark → its dot sits on the green START dot,
heading line pointing up (north).

**Without the robot:** `python fake_brain.py --port 8770 --speed 2` serves the
same endpoints with a scripted Section 1 run (`--loss 0.3` drops 30 % of
requests, `--restart-at 8` fakes an S3 restart). Connect the tab to
`127.0.0.1:8770`. Set `FIELDKIT_LIVE_RUNS` to a scratch folder so test runs do
not go into `docs/runs`.

### Coordinates overlay (Arena lab and Live run)

Tick **Coordinates** under either map (remembered by the browser). It draws the
arena frame: origin and +X/+Y arrows at the Section 1 south-west inside corner,
grid lines every 0.25 m (stronger every 0.5 m) with metre labels, section
borders at y 1.22 and 2.44, maze cells c0r0..c8r3 (centre x 0.095 + (c + 0.5) ×
0.25, y 1.33 + (r + 0.5) × 0.25), the Section 3 board positions (6 1 8 / 7 5 3 /
2 9 4 on rows x 1.50 / 1.10 / 0.70, columns y 2.75 / 3.05 / 3.35) and a compass
(0° = +X, 90° = +Y = the start heading). The pointer readout shows x, y and what
is under it; in Live run also the distance and bearing from the robot. Click
to pin a point (in Arena lab: Inspect tool, away from a box), click again for
the distance and heading A → B; Esc clears the pins.

### Sensor check (Live run, robot idle)

1. Set the robot's true pose: type x, y, heading (tape, protractor), **= START
   mark**, or **Click on map** and then fine-tune the numbers. The dashed orange
   circle on the map is the true pose.
2. Fill in what you measured; empty fields are skipped. The "Robot now" column
   shows the brain's live value.
3. For the gyro and wheels: **Mark before hand turn / push**, turn or push the
   robot by hand, enter the angle or distance.
4. **Capture and compare** takes 10 samples of `/api/s` and `/api/col` over 2 s,
   uses the medians and checks each against the tolerances (defaults ToF and
   sonar ±20 mm, heading ±3°, pose ±30 mm, battery ±0.2 V, colours must match).
   The result goes to `docs/runs/sensor-checks/<date>-<n>.json` (or
   `FIELDKIT_LIVE_RUNS`), with a paragraph to paste into the hw test log.

What the brain compares: pose x / y / heading (`x`, `y`, `h`), the 8 ToFs and
the front sonar (`d[]`, 2400 = no reading), battery (`vbat`), hand turn (change
of `h` and of the Mega yaw `gr`), hand push (encoder change `eL`/`eR` with `cpr`
and `rw`, and the pose change), floor colour (`tcs`), camera colour (`cam`) and
the line array (`line[]` against the `lineW`/`lineB` midpoint). The colour
classes only tell blue and green apart, so the expected answer is: blue → BLUE,
green → GREEN, black → floor, white → junk, red → junk (floor TCS) or floor
(camera). Any reading the firmware does not send shows "not reported by this
firmware".

**Measured end pose of a saved run:** in Saved runs → Replay, enter where the
robot really stopped (x, y, heading) and **Compare and save**. The error against
the brain's last estimate (x, y, distance, along and left of the heading) goes
into the run folder as `end-pose-check.json`.

For tests the fake brain also has `/fake/push?mm=150&deg=90` (fake only: moves
its encoders, pose and gyro as if the robot was pushed or turned by hand).

## Local files

All new trials, simulated worlds, traces and USB logs are kept in
**offline-build/fieldkit**. Practice and simulation never start just by opening
the page. The USB page requires its own selection and confirmation. If the
browser reports a Wi-Fi timeout, use the physical stop and inspect the bench
state before restarting a movement. The local server does not need a cloud
account.
