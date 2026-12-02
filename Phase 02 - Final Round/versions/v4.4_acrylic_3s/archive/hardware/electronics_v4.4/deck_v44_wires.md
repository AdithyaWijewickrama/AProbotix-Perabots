# GuardianBot v4.4 perfboard deck – every wire, in soldering order

Made by `perf_deck_v44.py` from the v4.2 placement (`hardware/prototype/perf_layout.py`, checked against `firmware/mega_body/pins.h`) plus the v4.4 changes: the **7.4 V motor buck** (BK7in / BK7out; DRV_P now on the motor rail, never on the 3S battery) and the claw servo headers **GRIP** (D45) and **LIFT** (D46).

- Holes: **R** = row from the FRONT edge, **C** = column from the LEFT edge, both counted on the **top** (parts side). On the solder side left and right are swapped: work from the step pictures `deck_v44_step1.png` … `deck_v44_step5.png`, they are drawn as seen from below.
- `slot` = one of the 4 Mega pins D8–D11 that hang down through the slot: solder the wire onto the pin itself.
- Every wire runs in the gaps between the pad rows, so it never touches another pad. Use insulated wire (0.5 mm solid core / 24 AWG; 22 AWG for VBAT, VMOT, GND, +5V, +5V5). Cut length = route + 6 mm stripped at each end.
- After each step: beep-test every wire of that step, and check that VBAT, VMOT, +5V, +5V5 and +3V3 are **not** shorted to GND or to each other.

## Step 1 – power: battery, 7.4 V motor rail, 5 V, 5.5 V servo rail, 3.3 V, GND (76 wires, 2 solder bridges)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | B1 | GND | Mega GND6 **R10C46** | Mega GND5 **R10C45** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B2 | GND | Mega GND3 **R7C25** | Mega GND2 **R7C24** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | 1 | +3V3 | R5.2 **R34C32** | Q1.2 **R33C30** | 20 | pink |
| ☐ | 2 | +3V3 | C5.1 **R34C34** | R5.2 **R34C32** | 20 | pink |
| ☐ | 3 | +3V3 | LINK.5 **R31C34** | C5.1 **R34C34** | 25 | pink |
| ☐ | 4 | +5V | TCS_FLOOR.3 **R3C13** | BK5out.1 **R5C14** | 20 | red |
| ☐ | 5 | +5V | TCS_FRONT.3 **R3C22** | TFR.1 **R1C23** | 20 | red |
| ☐ | 6 | +5V | TFL.1 **R1C11** | TCS_FLOOR.1 **R3C11** | 20 | red |
| ☐ | 7 | +5V | TCS_FLOOR.1 **R3C11** | TCS_FLOOR.3 **R3C13** | 20 | red |
| ☐ | 8 | +5V | US_F.1 **R1C29** | GYRO.1 **R3C29** | 20 | red |
| ☐ | 9 | +5V | TCS_FRONT.1 **R3C20** | TCS_FRONT.3 **R3C22** | 20 | red |
| ☐ | 10 | +5V | LINK.1 **R31C30** | BUZZ.1 **R31C27** | 25 | red |
| ☐ | 11 | +5V | TF.1 **R1C17** | TCS_FRONT.1 **R3C20** | 25 | red |
| ☐ | 12 | +5V | US_B.1 **R29C44** | ENC_R.1 **R29C40** | 25 | red |
| ☐ | 13 | +5V | R6.2 **R32C35** | LINK.1 **R31C30** | 30 | red |
| ☐ | 14 | +5V | TCS_FRONT.3 **R3C22** | Mega 5V1 **R7C23** | 30 | red |
| ☐ | 15 | +5V | OLED.1 **R5C38** | S3PWR.1 **R5C43** | 30 | red |
| ☐ | 16 | +5V | TLF.1 **R29C15** | ENC_L.1 **R29C10** | 30 | red |
| ☐ | 17 | +5V | TRR.1 **R11C50** | TB.1 **R17C50** | 30 | red |
| ☐ | 18 | +5V | TLR.1 **R29C21** | TLF.1 **R29C15** | 30 | red |
| ☐ | 19 | +5V | TFR.1 **R1C23** | US_F.1 **R1C29** | 30 | red |
| ☐ | 20 | +5V | TFL.1 **R1C11** | TF.1 **R1C17** | 30 | red |
| ☐ | 21 | +5V | TRF.1 **R5C50** | TRR.1 **R11C50** | 30 | red |
| ☐ | 22 | +5V | ENC_R.1 **R29C40** | R6.2 **R32C35** | 35 | red |
| ☐ | 23 | +5V | US_F.1 **R1C29** | QTR.1 **R1C34** | 35 | red |
| ☐ | 24 | +5V | QTR.1 **R1C34** | OLED.1 **R5C38** | 35 | red |
| ☐ | 25 | +5V | BUZZ.1 **R31C27** | TLR.1 **R29C21** | 35 | red |
| ☐ | 26 | +5V | S3PWR.1 **R5C43** | TRF.1 **R5C50** | 40 | red |
| ☐ | 27 | +5V | TB.1 **R17C50** | US_B.1 **R29C44** | 60 | red |
| ☐ | 28 | +5V5 | GRIP.2 **R29C28** | TILT.2 **R29C32** | 25 | orange |
| ☐ | 29 | +5V5 | TILT.2 **R29C32** | LIFT.2 **R29C37** | 35 | orange |
| ☐ | 30 | +5V5 | BK6out.1 **R5C17** | GRIP.2 **R29C28** | 105 | orange |
| ☐ | 31 | GND | TFL.2 **R1C12** | TCS_FLOOR.2 **R3C12** | 20 | black |
| ☐ | 32 | GND | TCS_FLOOR.2 **R3C12** | TCS_FLOOR.4 **R3C14** | 20 | black |
| ☐ | 33 | GND | TCS_FLOOR.2 **R3C12** | BK6in.2 **R5C12** | 20 | black |
| ☐ | 34 | GND | TCS_FRONT.2 **R3C21** | TCS_FRONT.4 **R3C23** | 20 | black |
| ☐ | 35 | GND | TCS_FRONT.4 **R3C23** | TFR.2 **R1C24** | 20 | black |
| ☐ | 36 | GND | C4.2 **R6C25** | R2.2 **R5C27** | 20 | black |
| ☐ | 37 | GND | TILT.1 **R29C31** | LINK.2 **R31C31** | 20 | black |
| ☐ | 38 | GND | KEYPAD.1 **R31C21** | Q2.3 **R33C22** | 20 | black |
| ☐ | 39 | GND | C4.2 **R6C25** | Mega GND3 **R7C25** | 20 | black |
| ☐ | 40 | GND | OLED.2 **R5C39** | DRV_C.6 **R3C39** | 20 | black |
| ☐ | 41 | GND | TCS_FLOOR.4 **R3C14** | BK5out.2 **R5C15** | 20 | black |
| ☐ | 42 | GND | BK7in.2 **R3C45** | S3PWR.2 **R5C44** | 20 | black |
| ☐ | 43 | GND | TLR.2 **R29C22** | KEYPAD.1 **R31C21** | 20 | black |
| ☐ | 44 | GND | BK6in.2 **R5C12** | BK5in.2 **R5C9** | 25 | black |
| ☐ | 45 | GND | BK5out.2 **R5C15** | BK6out.2 **R5C18** | 25 | black |
| ☐ | 46 | GND | LEDS.3 **R5C36** | OLED.2 **R5C39** | 25 | black |
| ☐ | 47 | GND | BK7out.2 **R5C47** | TRF.2 **R6C50** | 25 | black |
| ☐ | 48 | GND | DRV_P.2 **R3C42** | BK7in.2 **R3C45** | 25 | black |
| ☐ | 49 | GND | S3PWR.2 **R5C44** | BK7out.2 **R5C47** | 25 | black |
| ☐ | 50 | GND | GYRO.2 **R3C30** | US_F.4 **R1C32** | 25 | black |
| ☐ | 51 | GND | US_F.4 **R1C32** | QTR.2 **R1C35** | 25 | black |
| ☐ | 52 | GND | BK5in.2 **R5C9** | BAT.2 **R5C6** | 25 | black |
| ☐ | 53 | GND | DRV_C.6 **R3C39** | DRV_P.2 **R3C42** | 25 | black |
| ☐ | 54 | GND | BK6out.2 **R5C18** | TF.2 **R1C18** | 25 | black |
| ☐ | 55 | GND | QTR.2 **R1C35** | LEDS.3 **R5C36** | 25 | black |
| ☐ | 56 | GND | TCS_FRONT.4 **R3C23** | C4.2 **R6C25** | 25 | black |
| ☐ | 57 | GND | R2.2 **R5C27** | GYRO.2 **R3C30** | 25 | black |
| ☐ | 58 | GND | TILT.1 **R29C31** | GRIP.1 **R29C27** | 25 | black |
| ☐ | 59 | GND | GRIP.1 **R29C27** | TLR.2 **R29C22** | 30 | black |
| ☐ | 60 | GND | TLF.2 **R29C16** | ENC_L.2 **R29C11** | 30 | black |
| ☐ | 61 | GND | ENC_R.2 **R29C41** | LIFT.1 **R29C36** | 30 | black |
| ☐ | 62 | GND | TF.2 **R1C18** | TCS_FRONT.2 **R3C21** | 30 | black |
| ☐ | 63 | GND | LIFT.1 **R29C36** | TILT.1 **R29C31** | 30 | black |
| ☐ | 64 | GND | GRIP.1 **R29C27** | R4.2 **R34C27** | 30 | black |
| ☐ | 65 | GND | LIFT.1 **R29C36** | C5.2 **R34C35** | 30 | black |
| ☐ | 66 | GND | US_B.4 **R29C47** | ENC_R.2 **R29C41** | 30 | black |
| ☐ | 67 | GND | TLR.2 **R29C22** | TLF.2 **R29C16** | 30 | black |
| ☐ | 68 | GND | BK7out.2 **R5C47** | Mega GND6 **R10C46** | 30 | black |
| ☐ | 69 | GND | TRR.2 **R12C50** | TB.2 **R18C50** | 30 | black |
| ☐ | 70 | GND | TRF.2 **R6C50** | TRR.2 **R12C50** | 35 | black |
| ☐ | 71 | GND | TB.2 **R18C50** | US_B.4 **R29C47** | 50 | black |
| ☐ | 72 | VBAT | BAT.1 **R5C5** | BK5in.1 **R5C8** | 25 | purple |
| ☐ | 73 | VBAT | BK5in.1 **R5C8** | BK6in.1 **R5C11** | 30 | purple |
| ☐ | 74 | VBAT | BK6in.1 **R5C11** | R1.1 **R5C20** | 40 | purple |
| ☐ | 75 | VBAT | R1.1 **R5C20** | BK7in.1 **R3C44** | 90 | purple |
| ☐ | 76 | VMOT | DRV_P.1 **R3C41** | BK7out.1 **R5C46** | 40 | brown |

## Step 2 – I2C bus (SDA, SCL) and the 8 ToF XSHUT lines (28 wires)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | 77 | SCL | TRR.4 **R14C50** | TB.4 **R20C50** | 35 | green |
| ☐ | 78 | SCL | TFL.4 **R1C14** | TF.4 **R1C20** | 35 | green |
| ☐ | 79 | SCL | TFR.4 **R1C26** | GYRO.4 **R3C32** | 40 | green |
| ☐ | 80 | SCL | TRF.4 **R8C50** | TRR.4 **R14C50** | 40 | green |
| ☐ | 81 | SCL | TB.4 **R20C50** | Mega D21 **R26C42** | 55 | green |
| ☐ | 82 | SCL | GYRO.4 **R3C32** | OLED.4 **R5C41** | 60 | green |
| ☐ | 83 | SCL | TLR.4 **R29C24** | TLF.4 **R29C18** | 60 | green |
| ☐ | 84 | SCL | OLED.4 **R5C41** | TRF.4 **R8C50** | 65 | green |
| ☐ | 85 | SCL | TF.4 **R1C20** | TFR.4 **R1C26** | 70 | green |
| ☐ | 86 | SCL | Mega D21 **R26C42** | TLR.4 **R29C24** | 80 | green |
| ☐ | 87 | SDA | TF.3 **R1C19** | TFR.3 **R1C25** | 30 | yellow |
| ☐ | 88 | SDA | TRF.3 **R7C50** | TRR.3 **R13C50** | 35 | yellow |
| ☐ | 89 | SDA | TRR.3 **R13C50** | TB.3 **R19C50** | 35 | yellow |
| ☐ | 90 | SDA | TLR.3 **R29C23** | TLF.3 **R29C17** | 40 | yellow |
| ☐ | 91 | SDA | GYRO.3 **R3C31** | OLED.3 **R5C40** | 45 | yellow |
| ☐ | 92 | SDA | TFR.3 **R1C25** | GYRO.3 **R3C31** | 45 | yellow |
| ☐ | 93 | SDA | TFL.3 **R1C13** | TF.3 **R1C19** | 60 | yellow |
| ☐ | 94 | SDA | OLED.3 **R5C40** | TRF.3 **R7C50** | 65 | yellow |
| ☐ | 95 | SDA | TB.3 **R19C50** | Mega D20 **R26C41** | 65 | yellow |
| ☐ | 96 | SDA | Mega D20 **R26C41** | TLR.3 **R29C23** | 80 | yellow |
| ☐ | 97 | XS_B | TB.5 **R21C50** | Mega D37 **R19C46** | 30 | blue / any |
| ☐ | 98 | XS_F | TF.5 **R1C21** | Mega D30 **R21C45** | 135 | blue / any |
| ☐ | 99 | XS_FL | TFL.5 **R1C15** | Mega D31 **R21C46** | 160 | blue / any |
| ☐ | 100 | XS_FR | TFR.5 **R1C27** | Mega D32 **R21C45** | 120 | blue / any |
| ☐ | 101 | XS_LF | TLF.5 **R29C19** | Mega D33 **R21C46** | 105 | blue / any |
| ☐ | 102 | XS_LR | TLR.5 **R29C25** | Mega D34 **R19C45** | 105 | blue / any |
| ☐ | 103 | XS_RF | TRF.5 **R9C50** | Mega D35 **R19C46** | 95 | blue / any |
| ☐ | 104 | XS_RR | TRR.5 **R15C50** | Mega D36 **R19C45** | 40 | blue / any |

## Step 3 – motor driver and wheel encoders (9 wires)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | 105 | AIN1 | DRV_C.2 **R3C35** | Mega D5 **R26C28** | 110 | blue / any |
| ☐ | 106 | AIN2 | DRV_C.3 **R3C36** | Mega D6 **R26C27** | 145 | blue / any |
| ☐ | 107 | BIN1 | DRV_C.4 **R3C37** | Mega D7 **R26C26** | 115 | blue / any |
| ☐ | 108 | BIN2 | DRV_C.5 **R3C38** | Mega D8 **slot** | 135 | blue / any |
| ☐ | 109 | DRV_SLP | DRV_C.1 **R3C34** | Mega D4 **R26C29** | 90 | blue / any |
| ☐ | 110 | ENC_LA | ENC_L.3 **R29C12** | Mega D2 **R26C31** | 115 | blue / any |
| ☐ | 111 | ENC_LB | ENC_L.4 **R29C13** | Mega D3 **R26C30** | 90 | blue / any |
| ☐ | 112 | ENC_RA | ENC_R.3 **R29C42** | Mega D18 **R26C39** | 35 | blue / any |
| ☐ | 113 | ENC_RB | ENC_R.4 **R29C43** | Mega D19 **R26C40** | 25 | blue / any |

## Step 4 – line array, sonars, colour sensors (21 wires)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | 114 | ECHO_B | US_B.3 **R29C46** | Mega D11 **slot** | 160 | blue / any |
| ☐ | 115 | ECHO_F | US_F.3 **R1C31** | Mega D10 **slot** | 100 | blue / any |
| ☐ | 116 | QTR1 | QTR.4 **R1C37** | Mega D22 **R26C45** | 165 | blue / any |
| ☐ | 117 | QTR2 | QTR.5 **R1C38** | Mega D23 **R26C46** | 135 | blue / any |
| ☐ | 118 | QTR3 | QTR.6 **R1C39** | Mega D24 **R24C45** | 140 | blue / any |
| ☐ | 119 | QTR4 | QTR.7 **R1C40** | Mega D25 **R24C46** | 140 | blue / any |
| ☐ | 120 | QTR5 | QTR.8 **R1C41** | Mega D26 **R24C45** | 120 | blue / any |
| ☐ | 121 | QTR6 | QTR.9 **R1C42** | Mega D27 **R24C46** | 85 | blue / any |
| ☐ | 122 | QTR7 | QTR.10 **R1C43** | Mega D28 **R23C45** | 135 | blue / any |
| ☐ | 123 | QTR8 | QTR.11 **R1C44** | Mega D29 **R23C46** | 105 | blue / any |
| ☐ | 124 | QTR_LED | QTR.3 **R1C36** | Mega D38 **R18C45** | 90 | blue / any |
| ☐ | 125 | TCS_LED_FLOOR | TCS_FLOOR.8 **R3C18** | Mega D43 **R15C46** | 130 | blue / any |
| ☐ | 126 | TCS_LED_FRONT | TCS_FRONT.8 **R3C27** | Mega D44 **R14C45** | 90 | blue / any |
| ☐ | 127 | TCS_OUT_FLOOR | TCS_FLOOR.7 **R3C17** | Mega D50 **R11C45** | 110 | blue / any |
| ☐ | 128 | TCS_OUT_FRONT | TCS_FRONT.7 **R3C26** | Mega D51 **R11C46** | 90 | blue / any |
| ☐ | 129 | TCS_S2 | TCS_FLOOR.5 **R3C15** | TCS_FRONT.5 **R3C24** | 70 | blue / any |
| ☐ | 130 | TCS_S2 | TCS_FRONT.5 **R3C24** | Mega D41 **R17C46** | 190 | blue / any |
| ☐ | 131 | TCS_S3 | TCS_FLOOR.6 **R3C16** | TCS_FRONT.6 **R3C25** | 55 | blue / any |
| ☐ | 132 | TCS_S3 | TCS_FRONT.6 **R3C25** | Mega D42 **R15C45** | 105 | blue / any |
| ☐ | 133 | TRIG_B | US_B.2 **R29C45** | Mega D40 **R17C45** | 65 | blue / any |
| ☐ | 134 | TRIG_F | US_F.2 **R1C30** | Mega D39 **R18C46** | 150 | blue / any |

## Step 5 – keypad, LEDs, buzzer, battery sense, servos, link to the S3 (20 wires, 4 solder bridges)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | B3 | ESP_TX | Q1.1 **R33C29** | R5.1 **R34C29** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B4 | TILT_SIG | TILT.3 **R29C33** | T21.1 **R29C34** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B5 | VDIV | R1.2 **R5C23** | R2.1 **R5C24** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B6 | VDIV | R2.1 **R5C24** | C4.1 **R6C24** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | 135 | BUZ | R9.1 **R32C20** | Mega D9 **slot** | 70 | blue / any |
| ☐ | 136 | BUZ_B | R9.2 **R32C23** | Q2.2 **R33C21** | 20 | blue / any |
| ☐ | 137 | BUZ_K | BUZZ.2 **R31C28** | Q2.1 **R33C20** | 50 | blue / any |
| ☐ | 138 | ESP_RX | R3.2 **R33C27** | R4.1 **R34C24** | 25 | blue / any |
| ☐ | 139 | ESP_RX | LINK.3 **R31C32** | R3.2 **R33C27** | 35 | blue / any |
| ☐ | 140 | ESP_TX | LINK.4 **R31C33** | Q1.1 **R33C29** | 35 | blue / any |
| ☐ | 141 | KEY1 | KEYPAD.2 **R31C22** | Mega D47 **R13C46** | 165 | blue / any |
| ☐ | 142 | KEY2 | KEYPAD.3 **R31C23** | Mega D48 **R12C45** | 175 | blue / any |
| ☐ | 143 | KEY3 | KEYPAD.4 **R31C24** | Mega D49 **R12C46** | 195 | blue / any |
| ☐ | 144 | KEY4 | KEYPAD.5 **R31C25** | Mega D53 **R10C46** | 150 | blue / any |
| ☐ | 145 | LED_B | R7.1 **R5C29** | Mega A1 **R7C29** | 25 | blue / any |
| ☐ | 146 | LED_BA | R7.2 **R5C32** | LEDS.1 **R5C34** | 20 | blue / any |
| ☐ | 147 | LED_G | R8.1 **R6C30** | Mega A2 **R7C30** | 20 | blue / any |
| ☐ | 148 | LED_GA | R8.2 **R6C33** | LEDS.2 **R5C35** | 20 | blue / any |
| ☐ | 149 | MEGA_RX2 | Q1.3 **R33C31** | R6.1 **R32C32** | 20 | blue / any |
| ☐ | 150 | MEGA_RX2 | R6.1 **R32C32** | Mega D17 **R26C38** | 60 | blue / any |
| ☐ | 151 | MEGA_TX2 | R3.1 **R33C24** | Mega D16 **R26C37** | 70 | blue / any |
| ☐ | 152 | SERVO_L | GRIP.3 **R29C29** | Mega D45 **R14C46** | 95 | blue / any |
| ☐ | 153 | SERVO_R | LIFT.3 **R29C38** | Mega D46 **R13C45** | 70 | blue / any |
| ☐ | 154 | VDIV | C4.1 **R6C24** | Mega A0 **R7C28** | 30 | blue / any |

Total: **154 wires** (about 8.7 m of wire, cut lengths include 6 mm stripped at each end) and **6 solder bridges**.
