# Graph Report - Phase 02 - Final Round  (2026-12-10)

## Corpus Check
- 374 files · ~368,395 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 344 file(s) not represented in the graph (top: .proto 93, .dxf 85, .wbt 50)
- WARNING: 344 of 1038 files seen (33%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 2267 nodes · 4315 edges · 154 communities (122 shown, 32 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 275 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2ff90541`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- App
- acrylic_v4.6/make_full_acrylic.py
- acrylic_v4.5/make_full_acrylic.py
- acrylic_v4.5/make_robot_3d.py
- claw_acrylic.py
- electronics_v4.5/perfroute.py
- electronics_v4.6/perfroute.py
- matplotlib_pyplot
- make_guardianbot.py
- turn_to
- GuardianBot v4.6 – hardware test log
- edge
- electronics_v4.6/s3_carrier.py
- mock_wokwi.cpp
- hw_test_runner.py
- main_controller.py
- App
- gen.py
- wokwi-api.h
- cosim.cpp
- hostcheck/Arduino.h
- make_as_built.py
- mega_wiring_v46.py
- reference.py
- TwoWire
- WebServer
- perf_layout.py
- timer_start
- math
- step
- chips/brainstub.chip.c
- attr_read
- json
- pin_mode
- acrylic_v4.5/make_dimension_pdf.py
- Preferences
- GuardianBot v4.6 – Section 1 with the real walls (web test build)
- os
- GuardianBot v4.5 – the whole robot in 3 mm acrylic (cut file + assembly)
- mcu_drive
- Telemetry
- chips/l3g4200d.chip.c
- mega_sil.py
- detect.py
- acrylic_v4.6/make_a3_print.py
- truth_gui.py
- perf_deck_v45.py
- breadboard_v46.py
- perf_deck_v46.py
- esp32s3_brain/cam_ov7670.h
- SSD1306AsciiWire
- chips/vl53l0x.chip.c
- card_buddy.cpp
- GuardianBot v4.6 – full test guide (everything connected)
- Sheet
- GuardianBot v4.5 – electronics: two VNH5019 motor drivers, no back sonar, no front colour sensor
- look
- project/vl53l0x.chip.c
- re
- testbench_sim.py
- shapely_geometry
- acrylic_v4.6/make_dimension_pdf.py
- Pin
- analyze.py
- GuardianBot v4.3: geared claw + lift, all acrylic (build, set-up and test)
- GuardianBot v4.5 – test guide (the built robot)
- board_from_image
- deck_design.py
- GuardianBot test plan
- GuardianBot v4.6 – Mega circuit on a breadboard (test version)
- yaw
- 9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only)
- MPin
- The four things that matter
- README.md
- GuardianBot v4.6 – electronics build guide (solder, wire, power up, test)
- 5. Wire everything together
- math
- GuardianBot v4.6 (merged) – acrylic body
- web_debug.h
- GuardianBot v4.5 perfboard deck – every wire, in soldering order
- GuardianBot v4.6 perfboard deck – every wire, in soldering order
- GuardianBot v4.5b – part dimensions used by the acrylic
- wokwi/diagram.json
- project/diagram.json
- shy_robot.py
- Pwm
- netlist.py
- 1. Parts and materials
- 3. Build the deck
- esp32s3_selftest/cam_ov7670.h
- GuardianBot v4.2 firmware
- truth_test.py
- Phase 02 – Final Round: "The Nine Seals of Pera"
- capture.sh
- Hand-drawn decks with the sensors where the firmware expects them
- GuardianBot v4.5 ESP32-S3 carrier – every wire, in soldering order
- GuardianBot v4.6 ESP32-S3 carrier – every wire, in soldering order
- GuardianBot final cut
- compare.py
- GuardianBot v4.5 in Wokwi (circuit simulation, like Tinkercad)
- Sonar
- compare_firmware.py
- GuardianBot v4.5 – 3-D model
- ArduinoOTAClass
- Hand-drawn acrylic
- mega_pins
- test – Final Round test harness (docs/TEST_PLAN.md)
- run.sh
- Phase C - real runs vs the best possible run
- check.sh
- build_sil.sh
- build_hex.sh
- GuardianBot v4.6 – test bench guide
- 7–8 Dec 2026 – first power-up and test bench
- 8 Dec 2026 (afternoon) – turning
- serenade.py
- esp_reset_reason
- 8 Dec 2026 (evening) – Section 1 with the real walls
- esp_camera.h
- GuardianBot v4.6 – Section 1 practice on the carpet (no walls)
- 9 Dec 2026 (night) – new PC, motion defaults, free-floor turn test
- 6. Gyro tab
- make_guide_pdf.py
- Chassis as cut vs firmware geometry (9 Dec 2026)
- esp32s3_fun/README.md
- 9 Dec 2026 (late) – test bench v4.6f: servos, resets, home Wi-Fi
- GuardianBot – ground-truth tests (team guide, no Claude needed)
- 9 Dec 2026 – Card Buddy (fun / test sketch, not for competition)
- GuardianBot as built – the robot's dimensions (user-given, 9 Dec 2026)
- Note
- 9 Dec 2026 (evening) – the robot is the team's "Latest Cut 2", not the v4.6 design: firmware geometry checked
- Timer
- 7. Claw servos (grip and lift)
- sil/Arduino.h
- project/l3g4200d.chip.c

## God Nodes (most connected - your core abstractions)
1. `App` - 45 edges
2. `GuardianBot v4.6 – hardware test log` - 32 edges
3. `Part` - 27 edges
4. `Sheet` - 26 edges
5. `Part` - 25 edges
6. `Sheet` - 25 edges
7. `rect()` - 22 edges
8. `build()` - 21 edges
9. `App` - 19 edges
10. `TwoWire` - 19 edges

## Surprising Connections (you probably didn't know these)
- `Simulation (Webots R2025a)` --references--> `claw_lift()`  [INFERRED]
  docs/GuardianBot_v4.3_claw_guide.md → simulation/make_guardianbot.py
- `Fix 1 – crooked start (kept)` --references--> `start_heading()`  [INFERRED]
  test/FIXES.md → simulation/controllers/main_controller/main_controller.py
- `Fix 4 camera study: can the OV7670 read the Section 3 board?` --references--> `board_look()`  [INFERRED]
  test/results/fix4_camera_study.md → simulation/controllers/main_controller/main_controller.py
- `Found in the code: turns steered on Mega data up to ~0.24 s old` --references--> `readTelemetry()`  [INFERRED]
  docs/GuardianBot_v4.6_hw_test_log.md → firmware/esp32s3_fun/card_buddy.cpp
- `Change v4.6g (brain only; Mega build 47 and all calibration values unchanged)` --references--> `readTelemetry()`  [INFERRED]
  docs/GuardianBot_v4.6_hw_test_log.md → firmware/esp32s3_fun/card_buddy.cpp

## Import Cycles
- None detected.

## Communities (154 total, 32 thin omitted)

### Community 0 - "App"
Cohesion: 0.06
Nodes (13): analyse_kt(), analyse_step(), analyse_sweep(), analyse_torque(), App, go(), best_pair_text(), export_report_png() (+5 more)

### Community 1 - "acrylic_v4.6/make_full_acrylic.py"
Cohesion: 0.06
Nodes (50): affinity_part(), back_tof_hanger(), base_deck(), build(), camera_plate(), caster_spacer(), check(), circ() (+42 more)

### Community 2 - "acrylic_v4.5/make_full_acrylic.py"
Cohesion: 0.06
Nodes (51): affinity_part(), back_tof_hanger(), base_deck(), battery_tray(), build(), camera_plate(), caster_spacer(), check() (+43 more)

### Community 3 - "acrylic_v4.5/make_robot_3d.py"
Cohesion: 0.06
Nodes (47): acrylic(), add(), box(), build(), claw(), cyl_y(), cyl_z(), decks() (+39 more)

### Community 4 - "claw_acrylic.py"
Cohesion: 0.07
Nodes (35): arm(), bridge(), carrier_lower(), carrier_upper(), circle(), fin(), gear(), gear_points() (+27 more)

### Community 5 - "electronics_v4.5/perfroute.py"
Cohesion: 0.06
Nodes (19): build_wires(), collect(), draw_board(), pg(), upg(), _isint(), label_point(), legend() (+11 more)

### Community 6 - "electronics_v4.6/perfroute.py"
Cohesion: 0.10
Nodes (14): build_wires(), collect(), draw_board(), pg(), upg(), _isint(), label_point(), legend() (+6 more)

### Community 7 - "matplotlib_pyplot"
Cohesion: 0.12
Nodes (7): sheet(), deck(), main(), route(), deck(), main(), route()

### Community 8 - "make_guardianbot.py"
Cohesion: 0.12
Nodes (24): chassis_polys(), lens_at_tilt(), accent(), _bb(), box(), build(), _bx(), claw_fixed_visuals() (+16 more)

### Community 9 - "turn_to"
Cohesion: 0.12
Nodes (22): aim(), board_look(), calibrate_line(), drive_line(), drive_lr(), go(), grip_set(), hidden_cells() (+14 more)

### Community 10 - "GuardianBot v4.6 – hardware test log"
Cohesion: 0.07
Nodes (27): 10 Dec 2026 (00:00) – brain v4.6p + as-built geometry UPLOADED to the robot (not run yet), 10 Dec 2026 (00:10) – v4.6p Section 1 run 1 (17-box layout `docs/sim/seed17_placement.svg`): S3 restarted by a WATCHDOG in the first turn, 10 Dec 2026 (00:20) – v4.6p Section 1 runs 2–3 (17-box layout): pose ~15 cm off, robot hit box 9, many no-path spins, 10 Dec 2026 (00:30) – brain v4.6q: far-range STUCK needs the back ToF to agree (not on the robot yet), 10 Dec 2026 (~01:20) – v4.6q Section 1 run 4 (17 boxes): S3 BROWN-OUT restart at ~102 s; the false-STUCK fix worked; pose still off near box 7, 10 Dec 2026 (~01:25) – v4.6q Section 1 run 5 (17 boxes): pose good until ~80 s, then a far back-ToF STUCK; phantom obstacles closed the exit lane; stopped at 174 s, 10 Dec 2026 (~02:30) – sensor calibration: ToF / sonar ranges, gyro scale; brain v4.6r (not on the robot yet), 10 Dec 2026 (~03:00) – v4.6r Section 1 run 6 (17 boxes): reached the exit gap at 250 s, exit check moved it 12 cm back, then the S3 CRASHED (panic) at ~277 s (+19 more)

### Community 11 - "edge"
Cohesion: 0.12
Nodes (22): edge(), edge_ref(), end_bonus(), end_goal(), explore_goal(), in_grid(), maze_clues(), n_open() (+14 more)

### Community 12 - "electronics_v4.6/s3_carrier.py"
Cohesion: 0.14
Nodes (5): Carrier, firmware_pins(), main(), nets_for_gpio(), render()

### Community 13 - "mock_wokwi.cpp"
Cohesion: 0.09
Nodes (28): buffer_t, pin_t, spi_config_t, spi_dev_t, on_twi(), buffer_read(), buffer_write(), drives() (+20 more)

### Community 14 - "hw_test_runner.py"
Cohesion: 0.24
Nodes (10): Board, find_pio(), find_ports(), log(), main(), mega_test(), run_link(), run_mega() (+2 more)

### Community 15 - "main_controller.py"
Cohesion: 0.15
Nodes (18): corners(), forget_near(), graph_nodes(), mark(), mark_rect(), maze_ray(), maze_sense(), near_cardinal() (+10 more)

### Community 17 - "App"
Cohesion: 0.17
Nodes (4): App, ok(), work(), work()

### Community 18 - "gen.py"
Cohesion: 0.16
Nodes (15): build(), clue_turns(), env_range(), is_open(), make_board(), maze_edges_from_official(), n_open(), piece() (+7 more)

### Community 19 - "wokwi-api.h"
Cohesion: 0.08
Nodes (24): freq(), tick(), edge, BOTH, FALLING, RISING, i2c_config_t, i2c_dev_t (+16 more)

### Community 20 - "cosim.cpp"
Cohesion: 0.15
Nodes (5): ddr_addr(), on_avr_pin(), pwm_pin(), sync_directions(), mcu_pullup()

### Community 21 - "hostcheck/Arduino.h"
Cohesion: 0.10
Nodes (3): EspClass, HardwareSerial_, ledcWrite()

### Community 22 - "make_as_built.py"
Cohesion: 0.16
Nodes (13): box(), calc_page(), cyl(), decks(), dim(), image_page(), view3d(), views() (+5 more)

### Community 23 - "mega_wiring_v46.py"
Cohesion: 0.16
Nodes (14): down(), draw_path(), flag(), hdr_pin(), module(), mxy(), ortho(), power_stub() (+6 more)

### Community 24 - "reference.py"
Cohesion: 0.17
Nodes (13): polyline_time(), reference(), section1(), section2(), section2_fair(), op_k(), plan(), resolved() (+5 more)

### Community 25 - "TwoWire"
Cohesion: 0.11
Nodes (11): TwoWire::beginTransmission(), TwoWire::endTransmission(), TwoWire::requestFrom(), TwoWire::write(), TwoWire, addr, buf, n (+3 more)

### Community 26 - "WebServer"
Cohesion: 0.07
Nodes (7): IPAddress, operator+(), String, s, WebServer, Client, WiFiClass

### Community 27 - "perf_layout.py"
Cohesion: 0.17
Nodes (14): check(), draw(), hdr(), hole_name(), in_board(), keepouts(), legend(), mst() (+6 more)

### Community 28 - "timer_start"
Cohesion: 0.29
Nodes (20): chip_init(), chip_init(), chip_init(), chip_init(), chip_init(), chip_init(), chip_init(), chip_init() (+12 more)

### Community 29 - "math"
Cohesion: 0.18
Nodes (10): build(), score(), circle_centre(), finish(), hand_parts(), is_round(), preview(), rect_dims() (+2 more)

### Community 30 - "step"
Cohesion: 0.20
Nodes (18): astar(), back_off(), enter_maze(), full_stop(), fwd_count(), line_ok(), log_tick(), main() (+10 more)

### Community 31 - "chips/brainstub.chip.c"
Cohesion: 0.18
Nodes (12): on_done(), on_tick(), print_tele(), pump(), send(), uart_dev_t, on_done(), on_tick() (+4 more)

### Community 32 - "attr_read"
Cohesion: 0.22
Nodes (15): account(), counts_per_s(), on_ctl(), on_edge(), on_pwm(), write_enc(), get_sim_nanos(), account() (+7 more)

### Community 33 - "json"
Cohesion: 0.19
Nodes (7): main(), boxes(), dist_box(), main(), get(), main(), main()

### Community 35 - "pin_mode"
Cohesion: 0.12
Nodes (14): decay_us(), on_edge(), on_timer(), pin_mode, ANALOG, INPUT, INPUT_PULLDOWN, INPUT_PULLUP (+6 more)

### Community 36 - "acrylic_v4.5/make_dimension_pdf.py"
Cohesion: 0.31
Nodes (6): cover(), dimline(), feature(), page(), part_features(), rings()

### Community 38 - "GuardianBot v4.6 – Section 1 with the real walls (web test build)"
Cohesion: 0.25
Nodes (8): Builds (`firmware/esp32s3_brain/platformio.ini`), GuardianBot v4.6 – Section 1 with the real walls (web test build), How the algorithm works, Motion settings (web page, saved on the robot), Reading the log / what goes wrong, Running it, Simulation of Section 1 with the real brain (SIL, 9 Dec 2026), Test turns (web page, v4.6g)

### Community 39 - "os"
Cohesion: 0.14
Nodes (7): add_sonar_slots(), hand_set(), main(), note(), preview(), piece(), world()

### Community 40 - "GuardianBot v4.5 – the whole robot in 3 mm acrylic (cut file + assembly)"
Cohesion: 0.13
Nodes (14): 1. Before you cut (10 minutes, saves the sheet), 2. Parts on the sheet, 3. Heights (set on the M3 threaded rods with a nut above and below each deck), 4. Build order, 5. What you need besides the sheet, 6. VNH5019 carriers (v4.5), 7. Earlier fixes kept from v4.4b, Connectors: room for the Dupont plugs (v4.5c, checked in 3-D) (+6 more)

### Community 41 - "mcu_drive"
Cohesion: 0.14
Nodes (24): main(), net, pwm_step(), run_ms(), sim_ns(), begin_chip(), chip_count(), conflicts() (+16 more)

### Community 42 - "Telemetry"
Cohesion: 0.13
Nodes (15): Telemetry, encL, encR, flags, gz, keys, line, ms (+7 more)

### Community 43 - "chips/l3g4200d.chip.c"
Cohesion: 0.43
Nodes (3): on_read(), read_reg(), sample()

### Community 44 - "mega_sil.py"
Cohesion: 0.09
Nodes (17): check(), dbg(), drive(), grip(), lift_to(), piece_state(), run(), step() (+9 more)

### Community 45 - "detect.py"
Cohesion: 0.22
Nodes (8): calibrate(), classify(), detect(), fill_hidden(), hidden_cells(), hit(), project(), ray()

### Community 46 - "acrylic_v4.6/make_a3_print.py"
Cohesion: 0.18
Nodes (7): draw(), load(), pack(), transform(), nest(), _polys(), _raster()

### Community 48 - "perf_deck_v45.py"
Cohesion: 0.20
Nodes (3): Deck, main(), render()

### Community 49 - "breadboard_v46.py"
Cohesion: 0.28
Nodes (10): check(), die(), draw(), hole(), p_rail(), xy(), lead_target(), net_at() (+2 more)

### Community 50 - "perf_deck_v46.py"
Cohesion: 0.15
Nodes (3): Deck, main(), render()

### Community 51 - "esp32s3_brain/cam_ov7670.h"
Cohesion: 0.16
Nodes (16): camBegin(), CamGain, b, g, r, camGrab(), camPix(), camRGB() (+8 more)

### Community 53 - "chips/vl53l0x.chip.c"
Cohesion: 0.31
Nodes (7): measure(), on_read(), on_write(), on_xshut(), read_reg(), reset(), write_reg()

### Community 54 - "card_buddy.cpp"
Cohesion: 0.15
Nodes (26): webPoll(), clampf(), isCard(), logf_(), lookAtFrame(), loop(), playStep(), remoteStep() (+18 more)

### Community 55 - "GuardianBot v4.6 – full test guide (everything connected)"
Cohesion: 0.17
Nodes (12): 0. Tools, 1. Cold checks (battery off, nothing powered), 2. Power-up, a stage at a time, 3. Mega self-test (`firmware/selftest/mega_selftest`, 115200 baud), 4. Gyro calibration (`firmware/selftest/l3g4200d_test`, 115200 baud), 5. Motor numbers (`ENC_CPR`, `KFF`, `PWM_MIN`), 6. ESP32-S3 and camera (`firmware/selftest/esp32s3_selftest`, 115200 baud), 7. The whole robot, on the test bench page (+4 more)

### Community 56 - "Sheet"
Cohesion: 0.05
Nodes (22): poly(), poly(), col(), main(), mega_pins(), s3_pins(), Sheet, sheet_circuits() (+14 more)

### Community 57 - "GuardianBot v4.5 – electronics: two VNH5019 motor drivers, no back sonar, no front colour sensor"
Cohesion: 0.18
Nodes (10): Files, Firmware (already done), GuardianBot v4.5 – electronics: two VNH5019 motor drivers, no back sonar, no front colour sensor, How to build the deck, Modules: what plugs in where, Power, Regenerate, The ESP32-S3 carrier (5 × 7 cm, 18 × 24 holes) (+2 more)

### Community 58 - "look"
Cohesion: 0.20
Nodes (8): can_see(), cell_of(), centre(), classify(), decide_colour(), look(), piece_colour(), tcs_rgb()

### Community 59 - "project/vl53l0x.chip.c"
Cohesion: 0.29
Nodes (8): measure(), on_read(), on_write(), on_xshut(), read_reg(), reset(), write_reg(), timer_stop()

### Community 60 - "re"
Cohesion: 0.16
Nodes (7): pins(), asbuilt_proto(), box_node(), main(), make_world(), read_boxes(), summarize()

### Community 61 - "testbench_sim.py"
Cohesion: 0.13
Nodes (12): cal_save(), cam_frame(), classify(), claw_from_servos(), grid_json(), H, log_csv(), routine_step() (+4 more)

### Community 62 - "shapely_geometry"
Cohesion: 0.14
Nodes (7): draw(), load(), pack(), transform(), page(), thin_spots(), page()

### Community 63 - "acrylic_v4.6/make_dimension_pdf.py"
Cohesion: 0.31
Nodes (6): cover(), dimline(), feature(), page(), part_features(), rings()

### Community 64 - "Pin"
Cohesion: 0.20
Nodes (10): Pin, chip, mode, net, val, w, Watch, edge (+2 more)

### Community 65 - "analyze.py"
Cohesion: 0.20
Nodes (12): analyze(), classify(), clearance(), gap_split(), load_path(), maze_coverage(), plot(), robot_counts() (+4 more)

### Community 66 - "GuardianBot v4.3: geared claw + lift, all acrylic (build, set-up and test)"
Cohesion: 0.22
Nodes (8): Bench test (add to the results sheet), Build, Firmware (v4.3), GuardianBot v4.3: geared claw + lift, all acrylic (build, set-up and test), How it works, Parts, Set the angles (test page, Calibrate tab, "3. Claw angles"), Simulation (Webots R2025a)

### Community 67 - "GuardianBot v4.5 – test guide (the built robot)"
Cohesion: 0.22
Nodes (8): 1. Power-up (no modules plugged in), 2. Mega self-test (`firmware/selftest/mega_selftest`, 115200 baud), 3. N20 motors: measure the numbers the firmware needs, 4. ESP32-S3 (`firmware/selftest/esp32s3_selftest`, then the test bench), 5. The whole robot, GuardianBot v4.5 – test guide (the built robot), Results sheet, When something fails

### Community 69 - "board_from_image"
Cohesion: 0.25
Nodes (5): board_from_image(), cam_calibrate(), cam_hit(), cam_project(), cam_ray()

### Community 70 - "deck_design.py"
Cohesion: 0.28
Nodes (5): _len(), outline(), pins(), row(), tof()

### Community 71 - "GuardianBot test plan"
Cohesion: 0.25
Nodes (7): GuardianBot test plan, Phase A: Test arenas (Final Round rules), Phase B: Judge and "best path" reference, Phase C: Why the path differs from the best one, Phase D: Section 2, were all cells checked?, Phase E: Section 3, find the pieces with the camera, moving as little as possible, Phase F: Fix, re-test, report

### Community 72 - "GuardianBot v4.6 – Mega circuit on a breadboard (test version)"
Cohesion: 0.25
Nodes (7): 1. Jumpers on the breadboard, 2. Parts (deck values), 3. Mega → breadboard jumpers, 4. Modules, Checks before the firmware, GuardianBot v4.6 – Mega circuit on a breadboard (test version), Power (read first)

### Community 73 - "yaw"
Cohesion: 0.29
Nodes (5): yaw(), crossing_correct(), gs_dark(), line_correct(), line_reading()

### Community 74 - "9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only)"
Cohesion: 0.13
Nodes (16): 9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only), Change v4.6g (brain only; Mega build 47 and all calibration values unchanged), Found in the code: turns steered on Mega data up to ~0.24 s old, Mega build 50 = build 47 with the OLED switched off (team's choice), Robot test: before / after (Mega build 47, battery 11.79 V, arena floor, acceleration 0.35), Section 1 on the arena with v4.6g: 89.1 s, 22 legs, 0 no-path spins, Section 1 run: collision and early finish (team's observations), v4.6h – planner clearance for the real 85 mm body; Section 1 in 100.0 s (+8 more)

### Community 75 - "MPin"
Cohesion: 0.17
Nodes (11): MPin, bit, irq, net, out, outv, port, pu (+3 more)

### Community 76 - "The four things that matter"
Cohesion: 0.25
Nodes (7): 1. The firmware gets lost if the robot is placed slightly crooked (critical, real robot), 2. Tile counting errors in Section 2 (wrong clues), 3. Section 1 planner gives up at a legal but tight entrance, 4. Section 3 is where the time goes, Smaller notes, Test plan – Phase A–C results (checkpoint, before any robot code is changed), The four things that matter

### Community 77 - "README.md"
Cohesion: 0.33
Nodes (4): Files, GuardianBot v4.6 – electronics: schematics and single-dot perfboard layouts, Regenerate, What changed from v4.5

### Community 78 - "GuardianBot v4.6 – electronics build guide (solder, wire, power up, test)"
Cohesion: 0.29
Nodes (7): 2. Before you start, 4. Build the ESP32-S3 carrier, 6. First power-up, 7. Tests, 8. When something is wrong, 9. Sign-off checklist, GuardianBot v4.6 – electronics build guide (solder, wire, power up, test)

### Community 79 - "5. Wire everything together"
Cohesion: 0.29
Nodes (7): 5.1 Battery harness (20 AWG), 5.2 Buck converters (22 AWG; under the mid deck), 5.3 The two VNH5019 motor drivers (top deck), 5.4 The 5 V / GND bus on the base deck, 5.5 Modules → deck headers (female–female Dupont), 5.6 Deck ↔ S3 carrier (3 cables), 5. Wire everything together

### Community 80 - "math"
Cohesion: 0.18
Nodes (9): stop_pins(), stop_pins(), main(), boxes_of(), dist_box(), dist_wall(), main(), seeded17() (+1 more)

### Community 81 - "GuardianBot v4.6 (merged) – acrylic body"
Cohesion: 0.29
Nodes (6): Checked, Files, GuardianBot v4.6 (merged) – acrylic body, Kept as drawn (the 3 mm rule is reported, not enforced), Not in v4.6 yet, What changed from v4.5

### Community 82 - "web_debug.h"
Cohesion: 0.18
Nodes (4): setAccel(), setBrake(), webBegin(), webLogLastStop()

### Community 83 - "GuardianBot v4.5 perfboard deck – every wire, in soldering order"
Cohesion: 0.29
Nodes (6): GuardianBot v4.5 perfboard deck – every wire, in soldering order, Step 1 – power: battery (also the two VNH5019 VIN), 5 V, 5.5 V servo rail, 3.3 V, GND (72 wires, 2 solder bridges), Step 2 – I2C bus (SDA, SCL) and the 8 ToF XSHUT lines (28 wires), Step 3 – two VNH5019 motor drivers and wheel encoders (12 wires), Step 4 – line array, front sonar, floor colour sensor (15 wires), Step 5 – keypad, LEDs, buzzer, battery sense, servos, link to the S3 (20 wires, 4 solder bridges)

### Community 84 - "GuardianBot v4.6 perfboard deck – every wire, in soldering order"
Cohesion: 0.29
Nodes (6): GuardianBot v4.6 perfboard deck – every wire, in soldering order, Step 1 – power: battery (also the two VNH5019 VIN), 5 V, 5.5 V servo rail, 3.3 V, GND (38 wires, 2 solder bridges), Step 2 – I2C bus (SDA, SCL) and the 8 ToF XSHUT lines (10 wires, 18 solder bridges), Step 3 – two VNH5019 motor drivers and wheel encoders (12 wires), Step 4 – line array, front sonar, floor colour sensor (14 wires), Step 5 – keypad, LEDs, buzzer, battery sense, servos, link to the S3 (21 wires, 3 solder bridges)

### Community 85 - "GuardianBot v4.5b – part dimensions used by the acrylic"
Cohesion: 0.29
Nodes (6): 1. Boards and modules, 2. Motors, servos, wheels, 3. Power, 4. Wire sizes used for the slots (phase 2), Caliper checklist (do this before cutting), GuardianBot v4.5b – part dimensions used by the acrylic

### Community 86 - "wokwi/diagram.json"
Cohesion: 0.29
Nodes (6): author, connections, dependencies, editor, parts, version

### Community 87 - "project/diagram.json"
Cohesion: 0.29
Nodes (6): author, connections, dependencies, editor, parts, version

### Community 88 - "shy_robot.py"
Cohesion: 0.36
Nodes (8): beeps(), front_mm(), get(), hold(), main(), rc(), say(), turn_by()

### Community 89 - "Pwm"
Cohesion: 0.29
Nodes (7): Pwm, com_shift, icr, ocr, on, pin, tccr

### Community 91 - "1. Parts and materials"
Cohesion: 0.33
Nodes (6): 1.1 On the deck (9 × 15 cm single-dot perfboard), 1.2 On the S3 carrier (5 × 7 cm single-dot perfboard, 18 × 24 holes), 1.3 Off the boards, 1.4 Wire and leads, 1.5 Tools, 1. Parts and materials

### Community 92 - "3. Build the deck"
Cohesion: 0.33
Nodes (6): 3.1 Cut and drill the board, 3.2 The Mega's headers (first), 3.3 The small parts (top side), 3.4 The headers (top side), 3.5 The wires (solder side), 5 steps, 3. Build the deck

### Community 93 - "esp32s3_selftest/cam_ov7670.h"
Cohesion: 0.21
Nodes (9): esp_camera_init(), camBegin(), CamGain, b, g, r, camRGB(), camSetup() (+1 more)

### Community 94 - "GuardianBot v4.2 firmware"
Cohesion: 0.33
Nodes (5): Boards and libraries, First power-up checklist, GuardianBot v4.2 firmware, Keypad (1 × 4), Link protocol (`protocol.h`)

### Community 95 - "truth_test.py"
Cohesion: 0.39
Nodes (10): add(), call(), load(), main(), record_until_idle(), rel(), row(), save() (+2 more)

### Community 96 - "Phase 02 – Final Round: "The Nine Seals of Pera""
Cohesion: 0.33
Nodes (6): Folder map, Key facts from the rulebook, Phase 02 – Final Round: "The Nine Seals of Pera", Regenerate files, Run the simulation, Start here

### Community 97 - "capture.sh"
Cohesion: 0.33
Nodes (5): LOOK_OUT, LOOK_TILT, capture.sh script, USER, WEBOTS_HOME

### Community 98 - "Hand-drawn decks with the sensors where the firmware expects them"
Cohesion: 0.40
Nodes (4): Files, Hand-drawn decks with the sensors where the firmware expects them, Parts to cut with these decks, What changed

### Community 99 - "GuardianBot v4.5 ESP32-S3 carrier – every wire, in soldering order"
Cohesion: 0.40
Nodes (4): GuardianBot v4.5 ESP32-S3 carrier – every wire, in soldering order, Step 1 – power: 5 V, 3.3 V, GND, camera RESET and PWDN (12 wires, 2 solder bridges), Step 2 – camera bus: D0-D7, PCLK, VSYNC, HREF, XCLK, SIOD, SIOC (15 wires, 1 solder bridges), Step 3 – link to the Mega deck, tilt servo signal (3 wires)

### Community 100 - "GuardianBot v4.6 ESP32-S3 carrier – every wire, in soldering order"
Cohesion: 0.40
Nodes (4): GuardianBot v4.6 ESP32-S3 carrier – every wire, in soldering order, Step 1 – power: 5 V, 3.3 V, GND, camera RESET and PWDN (12 wires, 2 solder bridges), Step 2 – camera bus: D0-D7, PCLK, VSYNC, HREF, XCLK, SIOD, SIOC (15 wires, 1 solder bridge), Step 3 – link to the Mega deck, tilt servo signal (3 wires)

### Community 101 - "GuardianBot final cut"
Cohesion: 0.40
Nodes (4): Files, GuardianBot final cut, Not changed, What's on the sheet

### Community 102 - "compare.py"
Cohesion: 0.25
Nodes (4): load(), main(), ok(), row()

### Community 103 - "GuardianBot v4.5 in Wokwi (circuit simulation, like Tinkercad)"
Cohesion: 0.40
Nodes (4): Checked without Wokwi, GuardianBot v4.5 in Wokwi (circuit simulation, like Tinkercad), Run it in VS Code (Wokwi for VS Code extension), Run it on wokwi.com (no install)

### Community 104 - "Sonar"
Cohesion: 0.40
Nodes (5): Sonar, echo, fall, mm, trig

### Community 105 - "compare_firmware.py"
Cohesion: 0.31
Nodes (7): centre(), decks(), has(), draw(), deck(), parts(), stands()

### Community 106 - "GuardianBot v4.5 – 3-D model"
Cohesion: 0.50
Nodes (3): GuardianBot v4.5 – 3-D model, Interference (v4.5b, 1 Dec 2026), What changed from v4.4

### Community 108 - "Hand-drawn acrylic"
Cohesion: 0.50
Nodes (3): Check of `Latest Cut.dxf` (2 Dec 2026), Files, Hand-drawn acrylic

### Community 110 - "test – Final Round test harness (docs/TEST_PLAN.md)"
Cohesion: 0.50
Nodes (3): Folders, test – Final Round test harness (docs/TEST_PLAN.md), Tools (`tools/`, Linux, Webots R2025a)

### Community 111 - "run.sh"
Cohesion: 0.50
Nodes (3): run.sh script, USER, WEBOTS_HOME

### Community 127 - "GuardianBot v4.6 – test bench guide"
Cohesion: 0.20
Nodes (10): 0. What changed on 8 Dec 2026, 10. When something is wrong, 1. Upload, 2. Power on and connect, 3. The page, 4. Test order (do it once in this order), 5. Tests tab, 8. Camera, Calibrate and Log tabs (+2 more)

### Community 128 - "7–8 Dec 2026 – first power-up and test bench"
Cohesion: 0.29
Nodes (7): 7–8 Dec 2026 – first power-up and test bench, Camera tilt, Claw servo buzzes and turns randomly, Colour sensor (TCS3200), Joystick forward drove backwards; 360° spin never stopped, S3 ↔ Mega link, Wi-Fi network not showing

### Community 129 - "8 Dec 2026 (afternoon) – turning"
Cohesion: 0.29
Nodes (7): 8 Dec 2026 (afternoon) – turning, Battery read 14.5 V, meter 11.4 V, Brain turns wobble ±20°, ENC_CPR 2800 was 4.5× too big, Heading drift −62° in 10 s, Motor loop overshoot 58–122 %, "Robot turns the wrong way": the gyro was upside down

### Community 130 - "serenade.py"
Cohesion: 0.31
Nodes (10): angle_of(), frame(), get(), hold(), jingle(), look(), main(), rc() (+2 more)

### Community 132 - "8 Dec 2026 (evening) – Section 1 with the real walls"
Cohesion: 0.29
Nodes (7): 8 Dec 2026 (evening) – Section 1 with the real walls, v4.6c – `esp32s3_brain_web` build errors, v4.6c – Section 1 start pose wrong, endless "no path", v4.6c – Section 1 web page, v4.6c – Wi-Fi upload (OTA), v4.6d – Section 1 crawls, repeats legs, spins with "no path", v4.6e – wheels slip when starting and stopping

### Community 133 - "esp_camera.h"
Cohesion: 0.11
Nodes (11): cameraTask(), camBegin(), CamGain, b, g, r, camRGB(), camSetup() (+3 more)

### Community 134 - "GuardianBot v4.6 – Section 1 practice on the carpet (no walls)"
Cohesion: 0.29
Nodes (7): Before the first run (must be done), Good result, GuardianBot v4.6 – Section 1 practice on the carpet (no walls), If it goes wrong, Placing the boxes, Running it, What the practice build changes

### Community 135 - "9 Dec 2026 (night) – new PC, motion defaults, free-floor turn test"
Cohesion: 0.29
Nodes (7): 9 Dec 2026 (night) – new PC, motion defaults, free-floor turn test, "link lost - waiting for the Mega" at every start, Motion defaults pressed, New PC: first build and USB upload, On the robot after this session, Turns on the spot kick and overshoot, v4.6f – web build joins the home Wi-Fi

### Community 136 - "6. Gyro tab"
Cohesion: 0.33
Nodes (6): 1. Still test (10 s), 2. Hand turn 90° (no motors), 3. Hand turn 360° = gyro scale (no motors), 4. Motor turns (on the floor), 6. Gyro tab, Live heading and chart

### Community 139 - "Chassis as cut vs firmware geometry (9 Dec 2026)"
Cohesion: 0.29
Nodes (6): Chassis as cut vs firmware geometry (9 Dec 2026), Decks, Things the 2-D cut can't tell (please measure), ToF sensors, What will change in the firmware (after the answers), Wheels

### Community 142 - "9 Dec 2026 (late) – test bench v4.6f: servos, resets, home Wi-Fi"
Cohesion: 0.18
Nodes (11): 9 Dec 2026 (late) – test bench v4.6f: servos, resets, home Wi-Fi, Camera check on the test bench (battery on, 11.06 V), Drive 1 m calibration (test bench, floor): ENC_CPR 613 → 681.1, Mega code back to build 47 (team's choice), Rolled back to the state after the first 1 m test (team's choice), Section 1 run 2 on the arena: 22 legs in 112 s, then "no path" turns, ended by a web STOP, Section 1 run on the arena: the S3 restarted during the turn into leg 2, Servo limits measured with full range (team) (+3 more)

### Community 143 - "GuardianBot – ground-truth tests (team guide, no Claude needed)"
Cohesion: 0.40
Nodes (4): GuardianBot – ground-truth tests (team guide, no Claude needed), Start, Tests, What the numbers mean

### Community 144 - "9 Dec 2026 – Card Buddy (fun / test sketch, not for competition)"
Cohesion: 0.40
Nodes (5): 9 Dec 2026 – Card Buddy (fun / test sketch, not for competition), esp32s3_fun – camera follows a coloured card, esp32s3_fun – picture far too green on the web page, esp32s3_fun – remote mode + "Shy Robot" show driven from the PC, esp32s3_fun – "Serenade": find a human, face them, play a song

### Community 145 - "GuardianBot as built – the robot's dimensions (user-given, 9 Dec 2026)"
Cohesion: 0.40
Nodes (4): Assumed (not measured yet), Given by the user, GuardianBot as built – the robot's dimensions (user-given, 9 Dec 2026), Worked out (now in `config.h`)

### Community 148 - "Note"
Cohesion: 0.67
Nodes (3): Note, bits, ms

### Community 152 - "Timer"
Cohesion: 0.40
Nodes (5): Timer, due, on, period, ud

### Community 153 - "7. Claw servos (grip and lift)"
Cohesion: 0.50
Nodes (4): 7. Claw servos (grip and lift), How to check a noisy or twitching servo, Limits and positions, Why the grip servo buzzed and twitched

### Community 154 - "sil/Arduino.h"
Cohesion: 0.05
Nodes (20): HardwareSerial, Stream, esp_reset_reason(), esp_reset_reason_t, ESP_RST_BROWNOUT, ESP_RST_DEEPSLEEP, ESP_RST_EXT, ESP_RST_INT_WDT (+12 more)

### Community 155 - "project/l3g4200d.chip.c"
Cohesion: 0.43
Nodes (3): on_read(), read_reg(), sample()

## Knowledge Gaps
- **97 isolated node(s):** `WEBOTS_HOME`, `USER`, `LOOK_OUT`, `LOOK_TILT`, `WEBOTS_HOME` (+92 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 950 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `readTelemetry()` connect `9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only)` to `card_buddy.cpp`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **What connects `WEBOTS_HOME`, `USER`, `LOOK_OUT` to the rest of the system?**
  _97 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `App` be split into smaller, more focused modules?**
  _Cohesion score 0.05546218487394958 - nodes in this community are weakly interconnected._
- **Why does `9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only)` connect `9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only)` to `GuardianBot v4.6 – hardware test log`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **Should `acrylic_v4.6/make_full_acrylic.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05844155844155844 - nodes in this community are weakly interconnected._
- **Why does `GuardianBot v4.6 – hardware test log` connect `GuardianBot v4.6 – hardware test log` to `7–8 Dec 2026 – first power-up and test bench`, `8 Dec 2026 (afternoon) – turning`, `8 Dec 2026 (evening) – Section 1 with the real walls`, `9 Dec 2026 (night) – new PC, motion defaults, free-floor turn test`, `9 Dec 2026 (late night) – turn overshoot: the brain used old Mega data (v4.6g, brain only)`, `9 Dec 2026 (late) – test bench v4.6f: servos, resets, home Wi-Fi`, `9 Dec 2026 – Card Buddy (fun / test sketch, not for competition)`, `GuardianBot_v4.6_section1_guide.md`, `9 Dec 2026 (evening) – the robot is the team's "Latest Cut 2", not the v4.6 design: firmware geometry checked`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Should `acrylic_v4.5/make_full_acrylic.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06442058496853018 - nodes in this community are weakly interconnected._