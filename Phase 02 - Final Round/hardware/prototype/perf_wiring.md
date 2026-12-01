# GuardianBot v4.2 prototype – perfboard deck: what plugs in where

> **v4.4 (3S pack):** solder from `hardware/electronics_v4.4/` instead: it adds the 7.4 V motor buck (BK7in / BK7out; DRV_P is then on the 7.4 V rail, never on the battery), renames SV_L / SV_R to GRIP / LIFT (v4.3 claw), routes every wire and adds the single-dot S3 carrier. Header placement and pin order below are unchanged.

The perfboard deck (`perf_layout.pdf`, wires in `perf_netlist.md`) replaces the two vero boards. The Arduino Mega
plugs onto it **upside-down**, so every Mega connection is soldered on the board. Modules connect with
female–female Dupont leads to the labelled male headers. Pin 1 of each header is its **left** end (seen from the top,
robot facing away from you); for the three headers that run front-to-back (TRF, TRR, TB) pin 1 is the **front** end.

Colours: **red = +5 V, orange = +5V5 servo, purple = battery, black = GND, yellow = SDA, green = SCL.**

## Building the board

1. Cut the 9 × 15 cm perfboard to the outline on `perf_layout.pdf` (1:1 page). Cut the two notches for the Mega's
   USB-B and DC jack, the two rear notches for the gripper servos, and the **slot** under D8–D11 (3 mm wide, about
   11 mm long). Drill 3.2 mm at the 4 deck-rod holes and the 4 Mega spacer holes.
2. **Long-pin headers for the Mega:**
   - Push them through from the **bottom** so the long pins stick up. Plug the Mega onto them before soldering, so they line up.
   - Use M3 × 11 mm spacers at its 4 holes.
   - Then solder from below. The rows are: power 8, A0–A7 8, A8–A15 8, D0–D7 8, D14–D21 8, and the 2 × 18 at the end.
3. **The 4 slot pins:**
   - Put a 4-pin long header into the Mega's D8, D9, D10 and D11 sockets (the off-grid header, the end nearer D7).
   - Plug the Mega on. These 4 pins hang down through the slot; solder the wires straight onto them under the board.
4. Solder the small parts and the headers (top view), then the wires (bottom view and `perf_netlist.md`). Power nets get thicker wire.
5. Before plugging anything in, beep-test every net, and check that +5V, +5V5, VBAT and +3V3 are **not** shorted to GND.

## Power

| From | To | Notes |
|---|---|---|
| LiPo + | 5 A fuse → switch → **BAT** pin 1 | 20 AWG |
| LiPo − | **BAT** pin 2 | |
| **BK5in** 1 / 2 | LM2596 IN+ / IN− | |
| LM2596 OUT+ / OUT− | **BK5out** 1 / 2 | set to **5.0 V** with a meter before connecting |
| **BK6in** 1 / 2 | HW-319 IN+ / IN− | |
| HW-319 OUT+ / OUT− | **BK6out** 1 / 2 | set to **5.5 V** before connecting |
| **DRV_P** 1 / 2 | DRV8833 VIN / GND | |
| 470 µF 16 V | soldered across the **LM2596 output** terminals (+ to OUT+) | was C1 on the PCB |
| 470 µF 16 V | soldered across the **HW-319 output** terminals | was C2 (servo rail) |
| 100 µF 16 V | soldered across the **DRV8833 VIN / GND** pins | was C3 (battery) |

The Mega gets its 5 V from the board, through its own 5V pin. **Never** also power it from the DC jack, and don't
connect USB while the battery switch is on (there is no back-feed diode in this design).

## Modules

| Module | Header (pins in order) |
|---|---|
| VL53L0X front / FL / FR | **TF / TFL / TFR**: VIN GND SDA SCL XSHUT |
| VL53L0X left-front / left-rear | **TLF / TLR** (rear row) |
| VL53L0X right-front / right-rear / back | **TRF / TRR / TB** (right end, front → back) |
| HC-SR04 front / back | **US_F / US_B**: VCC TRIG ECHO GND |
| QTR-8RC | **QTR**: VCC GND LEDON 1 2 3 4 5 6 7 8 (sensor 1 = right-most) |
| TCS3200 floor / front | **TCS_FLOOR / TCS_FRONT**: VCC GND S0 S1 S2 S3 OUT LED |
| GY-50 gyro | **GYRO**: VCC GND SDA SCL |
| OLED 128 × 32 | **OLED**: VCC GND SDA SCL |
| DRV8833 logic | **DRV_C**: SLP AIN1 AIN2 BIN1 BIN2 GND |
| Motors | left M1 / M2 → DRV8833 AOUT1 / AOUT2; right → BOUT1 / BOUT2 (not through the board) |
| Encoders | **ENC_L / ENC_R**: VCC GND A B |
| Gripper servos | **SV_L / SV_R**: brown (GND) red (+5V5) orange (signal) |
| SG90 tilt servo | **TILT**: brown red orange. **T21** (1 pin) → Dupont to ESP32-S3 **GPIO21** |
| Keypad 1 × 4 | **KEYPAD**: COM K1 K2 K3 K4 |
| LEDs | **LEDS**: blue +, green +, common − (the 330 Ω resistors are on the board) |
| Active buzzer | **BUZZ**: + − |
| ESP32-S3 | **S3PWR**: 5V GND (powers the S3). **LINK**: pin 1 (5V) stays empty, then GND, GPIO41 (RX), GPIO42 (TX), 3V3 |

ESP32-S3 ↔ OV7670 wiring is unchanged: see `wiring_table.md` (ESP32-S3 section, with the two 4.7 k pull-ups).
**Unplug the S3PWR 5V lead while the S3 is on USB.**
