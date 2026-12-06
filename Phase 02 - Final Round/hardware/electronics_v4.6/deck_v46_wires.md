# GuardianBot v4.6 perfboard deck – every wire, in soldering order

Made by `perf_deck_v46.py` from the v4.2 placement (`hardware/prototype/perf_layout.py`, checked against `firmware/mega_body/pins.h`) plus the v4.5 changes: two **Pololu VNH5019** carriers, one per motor (logic headers **VNH_L** / **VNH_R**: VDD GND INA INB PWM CS; power headers **VNHP_L** / **VNHP_R**: VIN GND from the 3S VBAT), no DRV8833, no 7.4 V buck, no back sonar, no front TCS3200; claw servo headers **GRIP** (D45) and **LIFT** (D46). **4 Dec 2026:** every module's 5 V and GND come from the 5V/GND bus on the BASE deck, so the module headers carry signals only; the bus is fed by header **BUS** (+5V GND +5V GND +5V GND).

- Holes: **R** = row from the FRONT edge, **C** = column from the LEFT edge, both counted on the **top** (parts side). On the solder side left and right are swapped: work from the step pictures `deck_v46_step1.png` … `deck_v46_step5.png`, they are drawn as seen from below.
- `slot` = one of the Mega pins D8–D10 that hang down through the slot: solder the wire onto the pin itself.
- Every wire runs in the gaps between the pad rows, so it never touches another pad. Use insulated wire (0.5 mm solid core / 24 AWG; 22 AWG for VBAT, GND, +5V, +5V5). Cut length = route + 6 mm stripped at each end.
- After each step: beep-test every wire of that step, and check that VBAT, +5V, +5V5 and +3V3 are **not** shorted to GND or to each other.

## Step 1 – power: battery (also the two VNH5019 VIN), 5 V, 5.5 V servo rail, 3.3 V, GND (39 wires, 2 solder bridges)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | B1 | GND | Mega GND5 **R10C45** | Mega GND6 **R10C46** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B2 | GND | Mega GND3 **R7C25** | Mega GND2 **R7C24** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | 1 | +3V3 | R5.2 **R34C32** | Q1.2 **R33C30** | 20 | pink |
| ☐ | 2 | +3V3 | C5.1 **R34C34** | R5.2 **R34C32** | 20 | pink |
| ☐ | 3 | +3V3 | LINK.5 **R31C34** | C5.1 **R34C34** | 25 | pink |
| ☐ | 4 | +5V | BK5out.1 **R5C14** | BUS.5 **R3C14** | 20 | red |
| ☐ | 5 | +5V | BUS.3 **R3C12** | BUS.1 **R3C10** | 20 | red |
| ☐ | 6 | +5V | BUS.5 **R3C14** | BUS.3 **R3C12** | 25 | red |
| ☐ | 7 | +5V | LINK.1 **R31C30** | R6.2 **R32C35** | 30 | red |
| ☐ | 8 | +5V | BK5out.1 **R5C14** | Mega 5V1 **R7C23** | 45 | red |
| ☐ | 9 | +5V | Mega 5V1 **R7C23** | S3PWR.1 **R5C43** | 75 | red |
| ☐ | 10 | +5V | Mega 5V1 **R7C23** | LINK.1 **R31C30** | 90 | red |
| ☐ | 11 | +5V5 | GRIP.2 **R29C28** | TILT.2 **R29C32** | 25 | orange |
| ☐ | 12 | +5V5 | TILT.2 **R29C32** | LIFT.2 **R29C37** | 30 | orange |
| ☐ | 13 | +5V5 | BK6out.1 **R5C17** | GRIP.2 **R29C28** | 105 | orange |
| ☐ | 14 | GND | BK5out.2 **R5C15** | BUS.6 **R3C15** | 20 | black |
| ☐ | 15 | GND | BUS.4 **R3C13** | BUS.2 **R3C11** | 20 | black |
| ☐ | 16 | GND | C4.2 **R6C25** | R2.2 **R5C27** | 20 | black |
| ☐ | 17 | GND | TILT.1 **R29C31** | LINK.2 **R31C31** | 20 | black |
| ☐ | 18 | GND | C4.2 **R6C25** | Mega GND3 **R7C25** | 20 | black |
| ☐ | 19 | GND | S3PWR.2 **R5C44** | VNHP_R.2 **R3C45** | 20 | black |
| ☐ | 20 | GND | BUS.6 **R3C15** | BUS.4 **R3C13** | 20 | black |
| ☐ | 21 | GND | BK5in.2 **R5C9** | BK6in.2 **R5C12** | 25 | black |
| ☐ | 22 | GND | BK5out.2 **R5C15** | BK6out.2 **R5C18** | 25 | black |
| ☐ | 23 | GND | VNHP_R.2 **R3C45** | VNHP_L.2 **R3C42** | 25 | black |
| ☐ | 24 | GND | BK6in.2 **R5C12** | BK5out.2 **R5C15** | 25 | black |
| ☐ | 25 | GND | GRIP.1 **R29C27** | TILT.1 **R29C31** | 25 | black |
| ☐ | 26 | GND | GRIP.1 **R29C27** | R4.2 **R34C27** | 30 | black |
| ☐ | 27 | GND | TILT.1 **R29C31** | LIFT.1 **R29C36** | 30 | black |
| ☐ | 28 | GND | LIFT.1 **R29C36** | C5.2 **R34C35** | 30 | black |
| ☐ | 29 | GND | R4.2 **R34C27** | Q2.3 **R33C22** | 30 | black |
| ☐ | 30 | GND | BAT.2 **R5C6** | BK5in.2 **R5C9** | 30 | black |
| ☐ | 31 | GND | S3PWR.2 **R5C44** | Mega GND5 **R10C45** | 30 | black |
| ☐ | 32 | GND | BK6out.2 **R5C18** | C4.2 **R6C25** | 35 | black |
| ☐ | 33 | GND | R2.2 **R5C27** | S3PWR.2 **R5C44** | 60 | black |
| ☐ | 34 | GND | Mega GND3 **R7C25** | GRIP.1 **R29C27** | 75 | black |
| ☐ | 35 | VBAT | BAT.1 **R5C5** | BK5in.1 **R5C8** | 25 | purple |
| ☐ | 36 | VBAT | BK5in.1 **R5C8** | BK6in.1 **R5C11** | 25 | purple |
| ☐ | 37 | VBAT | VNHP_L.1 **R3C41** | VNHP_R.1 **R3C44** | 25 | purple |
| ☐ | 38 | VBAT | BK6in.1 **R5C11** | R1.1 **R5C20** | 45 | purple |
| ☐ | 39 | VBAT | R1.1 **R5C20** | VNHP_L.1 **R3C41** | 75 | purple |

## Step 2 – I2C bus (SDA, SCL) and the 8 ToF XSHUT lines (10 wires, 18 solder bridges)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | B3 | SCL | SCL.5 **R2C15** | SCL.6 **R2C16** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B4 | SCL | SCL.1 **R2C11** | SCL.2 **R2C12** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B5 | SCL | SCL.2 **R2C12** | SCL.3 **R2C13** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B6 | SCL | SCL.3 **R2C13** | SCL.4 **R2C14** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B7 | SCL | SCL.7 **R2C17** | SCL.8 **R2C18** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B8 | SCL | SCL.8 **R2C18** | SCL.9 **R2C19** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B9 | SCL | SCL.9 **R2C19** | SCL.10 **R2C20** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B10 | SCL | SCL.6 **R2C16** | SCL.7 **R2C17** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B11 | SCL | SCL.4 **R2C14** | SCL.5 **R2C15** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B12 | SDA | SDA.5 **R1C15** | SDA.6 **R1C16** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B13 | SDA | SDA.1 **R1C11** | SDA.2 **R1C12** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B14 | SDA | SDA.2 **R1C12** | SDA.3 **R1C13** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B15 | SDA | SDA.3 **R1C13** | SDA.4 **R1C14** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B16 | SDA | SDA.7 **R1C17** | SDA.8 **R1C18** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B17 | SDA | SDA.8 **R1C18** | SDA.9 **R1C19** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B18 | SDA | SDA.9 **R1C19** | SDA.10 **R1C20** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B19 | SDA | SDA.6 **R1C16** | SDA.7 **R1C17** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B20 | SDA | SDA.4 **R1C14** | SDA.5 **R1C15** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | 40 | SCL | SCL.10 **R2C20** | Mega D21 **R26C42** | 150 | green |
| ☐ | 41 | SDA | SDA.10 **R1C20** | Mega D20 **R26C41** | 135 | yellow |
| ☐ | 42 | XS_B | XSHUT.8 **R1C28** | Mega D37 **R19C46** | 105 | blue / any |
| ☐ | 43 | XS_F | XSHUT.1 **R1C21** | Mega D30 **R21C45** | 145 | blue / any |
| ☐ | 44 | XS_FL | XSHUT.2 **R1C22** | Mega D31 **R21C46** | 130 | blue / any |
| ☐ | 45 | XS_FR | XSHUT.3 **R1C23** | Mega D32 **R21C45** | 125 | blue / any |
| ☐ | 46 | XS_LF | XSHUT.4 **R1C24** | Mega D33 **R21C46** | 130 | blue / any |
| ☐ | 47 | XS_LR | XSHUT.5 **R1C25** | Mega D34 **R19C45** | 115 | blue / any |
| ☐ | 48 | XS_RF | XSHUT.6 **R1C26** | Mega D35 **R19C46** | 120 | blue / any |
| ☐ | 49 | XS_RR | XSHUT.7 **R1C27** | Mega D36 **R19C45** | 105 | blue / any |

## Step 3 – two VNH5019 motor drivers and wheel encoders (12 wires)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | 50 | ENC_LA | ENC_L.1 **R29C13** | Mega D2 **R26C31** | 85 | blue / any |
| ☐ | 51 | ENC_LB | ENC_L.2 **R29C14** | Mega D3 **R26C30** | 75 | blue / any |
| ☐ | 52 | ENC_RA | ENC_R.1 **R29C42** | Mega D18 **R26C39** | 25 | blue / any |
| ☐ | 53 | ENC_RB | ENC_R.2 **R29C43** | Mega D19 **R26C40** | 25 | blue / any |
| ☐ | 54 | ML_CS | VNH_L.4 **R3C39** | Mega A3 **R7C31** | 50 | blue / any |
| ☐ | 55 | ML_INA | VNH_L.1 **R3C36** | Mega D7 **R26C26** | 105 | blue / any |
| ☐ | 56 | ML_INB | VNH_L.2 **R3C37** | Mega D8 **slot** | 105 | blue / any |
| ☐ | 57 | ML_PWM | VNH_L.3 **R3C38** | Mega D5 **R26C28** | 105 | blue / any |
| ☐ | 58 | MR_CS | VNH_R.4 **R3C25** | Mega A4 **R7C32** | 45 | blue / any |
| ☐ | 59 | MR_INA | VNH_R.1 **R3C22** | Mega D4 **R26C29** | 110 | blue / any |
| ☐ | 60 | MR_INB | VNH_R.2 **R3C23** | Mega D40 **R17C45** | 110 | blue / any |
| ☐ | 61 | MR_PWM | VNH_R.3 **R3C24** | Mega D6 **R26C27** | 100 | blue / any |

## Step 4 – line array, front sonar, floor colour sensor (15 wires)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | 62 | ECHO_F | US_F.2 **R1C31** | Mega D10 **slot** | 120 | blue / any |
| ☐ | 63 | QTR1 | QTR.2 **R1C37** | Mega D22 **R26C45** | 140 | blue / any |
| ☐ | 64 | QTR2 | QTR.3 **R1C38** | Mega D23 **R26C46** | 135 | blue / any |
| ☐ | 65 | QTR3 | QTR.4 **R1C39** | Mega D24 **R24C45** | 125 | blue / any |
| ☐ | 66 | QTR4 | QTR.5 **R1C40** | Mega D25 **R24C46** | 115 | blue / any |
| ☐ | 67 | QTR5 | QTR.6 **R1C41** | Mega D26 **R24C45** | 130 | blue / any |
| ☐ | 68 | QTR6 | QTR.7 **R1C42** | Mega D27 **R24C46** | 90 | blue / any |
| ☐ | 69 | QTR7 | QTR.8 **R1C43** | Mega D28 **R23C45** | 110 | blue / any |
| ☐ | 70 | QTR8 | QTR.9 **R1C44** | Mega D29 **R23C46** | 90 | blue / any |
| ☐ | 71 | QTR_LED | QTR.1 **R1C36** | Mega D38 **R18C45** | 115 | blue / any |
| ☐ | 72 | TCS_LED_FLOOR | TCS_FLOOR.4 **R3C20** | Mega D43 **R15C46** | 215 | blue / any |
| ☐ | 73 | TCS_OUT_FLOOR | TCS_FLOOR.3 **R3C19** | Mega D50 **R11C45** | 120 | blue / any |
| ☐ | 74 | TCS_S2 | TCS_FLOOR.1 **R3C17** | Mega D41 **R17C46** | 155 | blue / any |
| ☐ | 75 | TCS_S3 | TCS_FLOOR.2 **R3C18** | Mega D42 **R15C45** | 115 | blue / any |
| ☐ | 76 | TRIG_F | US_F.1 **R1C30** | Mega D39 **R18C46** | 100 | blue / any |

## Step 5 – keypad, LEDs, buzzer, battery sense, servos, link to the S3 (20 wires, 4 solder bridges)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | B21 | ESP_TX | Q1.1 **R33C29** | R5.1 **R34C29** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B22 | TILT_SIG | TILT.3 **R29C33** | T21.1 **R29C34** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B23 | VDIV | R1.2 **R5C23** | R2.1 **R5C24** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B24 | VDIV | R2.1 **R5C24** | C4.1 **R6C24** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | 77 | BUZ | R9.1 **R32C20** | Mega D9 **slot** | 75 | blue / any |
| ☐ | 78 | BUZ_B | R9.2 **R32C23** | Q2.2 **R33C21** | 20 | blue / any |
| ☐ | 79 | BUZ_K | BUZZ.1 **R31C28** | Q2.1 **R33C20** | 65 | blue / any |
| ☐ | 80 | ESP_RX | R3.2 **R33C27** | R4.1 **R34C24** | 25 | blue / any |
| ☐ | 81 | ESP_RX | LINK.3 **R31C32** | R3.2 **R33C27** | 45 | blue / any |
| ☐ | 82 | ESP_TX | LINK.4 **R31C33** | Q1.1 **R33C29** | 30 | blue / any |
| ☐ | 83 | KEY1 | KEYPAD.1 **R31C22** | Mega D47 **R13C46** | 190 | blue / any |
| ☐ | 84 | KEY2 | KEYPAD.2 **R31C23** | Mega D48 **R12C45** | 270 | blue / any |
| ☐ | 85 | KEY3 | KEYPAD.3 **R31C24** | Mega D49 **R12C46** | 225 | blue / any |
| ☐ | 86 | KEY4 | KEYPAD.4 **R31C25** | Mega D53 **R10C46** | 140 | blue / any |
| ☐ | 87 | LED_B | R7.1 **R5C29** | Mega A1 **R7C29** | 25 | blue / any |
| ☐ | 88 | LED_BA | R7.2 **R5C32** | LEDS.1 **R5C34** | 20 | blue / any |
| ☐ | 89 | LED_G | R8.1 **R6C30** | Mega A2 **R7C30** | 20 | blue / any |
| ☐ | 90 | LED_GA | R8.2 **R6C33** | LEDS.2 **R5C35** | 20 | blue / any |
| ☐ | 91 | MEGA_RX2 | Q1.3 **R33C31** | R6.1 **R32C32** | 20 | blue / any |
| ☐ | 92 | MEGA_RX2 | R6.1 **R32C32** | Mega D17 **R26C38** | 45 | blue / any |
| ☐ | 93 | MEGA_TX2 | R3.1 **R33C24** | Mega D16 **R26C37** | 85 | blue / any |
| ☐ | 94 | SERVO_L | GRIP.3 **R29C29** | Mega D45 **R14C46** | 95 | blue / any |
| ☐ | 95 | SERVO_R | LIFT.3 **R29C38** | Mega D46 **R13C45** | 75 | blue / any |
| ☐ | 96 | VDIV | C4.1 **R6C24** | Mega A0 **R7C28** | 35 | blue / any |

Total: **96 wires** (about 6.9 m of wire, cut lengths include 6 mm stripped at each end) and **24 solder bridges**.
