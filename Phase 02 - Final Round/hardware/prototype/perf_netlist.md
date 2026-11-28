# GuardianBot v4.2 prototype – perfboard deck: every wire

Made by `perf_layout.py` (it checked every pin against `firmware/mega_body/pins.h`).
Holes: **R** = row from the FRONT edge (R1 … R34), **C** = column from the LEFT edge (C1 … C55), counted on
the **top** (parts side). Under the board left and right are swapped: use `perf_layout_bottom.png`.
`slot` = one of the 4 Mega pins (D8–D11) that drop through the slot: solder the wire onto the pin itself.

One line = one wire, the shortest set that joins the net. Power nets (VBAT, GND, +5V, +5V5): 22–24 AWG.
Tick each wire off as you solder it.

### VBAT (4 wires)

- [ ] DRV_P.1 **R3C41** → R1.1 **R5C20**
- [ ] R1.1 **R5C20** → BK6in.1 **R5C11**
- [ ] BK6in.1 **R5C11** → BK5in.1 **R5C8**
- [ ] BK5in.1 **R5C8** → BAT.1 **R5C5**

### GND (41 wires)

- [ ] TFL.2 **R1C12** → TCS_FLOOR.2 **R3C12**
- [ ] TCS_FLOOR.2 **R3C12** → TCS_FLOOR.4 **R3C14**
- [ ] TCS_FLOOR.2 **R3C12** → BK6in.2 **R5C12**
- [ ] BK6in.2 **R5C12** → BK5in.2 **R5C9**
- [ ] TCS_FLOOR.4 **R3C14** → BK5out.2 **R5C15**
- [ ] BK5out.2 **R5C15** → BK6out.2 **R5C18**
- [ ] BK5in.2 **R5C9** → BAT.2 **R5C6**
- [ ] BK6out.2 **R5C18** → TF.2 **R1C18**
- [ ] TF.2 **R1C18** → TCS_FRONT.2 **R3C21**
- [ ] TCS_FRONT.2 **R3C21** → TCS_FRONT.4 **R3C23**
- [ ] TCS_FRONT.4 **R3C23** → TFR.2 **R1C24**
- [ ] TCS_FRONT.4 **R3C23** → C4.2 **R6C25**
- [ ] C4.2 **R6C25** → Mega GND3 **R7C25**
- [ ] Mega GND3 **R7C25** → Mega GND2 **R7C24**
- [ ] C4.2 **R6C25** → R2.2 **R5C27**
- [ ] R2.2 **R5C27** → GYRO.2 **R3C30**
- [ ] GYRO.2 **R3C30** → US_F.4 **R1C32**
- [ ] US_F.4 **R1C32** → QTR.2 **R1C35**
- [ ] QTR.2 **R1C35** → LEDS.3 **R5C36**
- [ ] LEDS.3 **R5C36** → OLED.2 **R5C39**
- [ ] OLED.2 **R5C39** → DRV_C.6 **R3C39**
- [ ] DRV_C.6 **R3C39** → DRV_P.2 **R3C42**
- [ ] DRV_P.2 **R3C42** → S3PWR.2 **R5C44**
- [ ] S3PWR.2 **R5C44** → Mega GND5 **R10C45**
- [ ] Mega GND5 **R10C45** → Mega GND6 **R10C46**
- [ ] Mega GND6 **R10C46** → TRR.2 **R12C50**
- [ ] TRR.2 **R12C50** → TB.2 **R18C50**
- [ ] TRR.2 **R12C50** → TRF.2 **R6C50**
- [ ] TB.2 **R18C50** → US_B.4 **R29C47**
- [ ] US_B.4 **R29C47** → ENC_R.2 **R29C41**
- [ ] ENC_R.2 **R29C41** → SV_R.1 **R29C36**
- [ ] SV_R.1 **R29C36** → TILT.1 **R29C31**
- [ ] TILT.1 **R29C31** → LINK.2 **R31C31**
- [ ] TILT.1 **R29C31** → SV_L.1 **R29C27**
- [ ] SV_L.1 **R29C27** → TLR.2 **R29C22**
- [ ] TLR.2 **R29C22** → KEYPAD.1 **R31C21**
- [ ] KEYPAD.1 **R31C21** → Q2.3 **R33C22**
- [ ] SV_L.1 **R29C27** → R4.2 **R34C27**
- [ ] TLR.2 **R29C22** → TLF.2 **R29C16**
- [ ] TLF.2 **R29C16** → ENC_L.2 **R29C11**
- [ ] SV_R.1 **R29C36** → C5.2 **R34C35**

### +5V (24 wires)

- [ ] TFL.1 **R1C11** → TCS_FLOOR.1 **R3C11**
- [ ] TCS_FLOOR.1 **R3C11** → TCS_FLOOR.3 **R3C13**
- [ ] TCS_FLOOR.3 **R3C13** → BK5out.1 **R5C14**
- [ ] TFL.1 **R1C11** → TF.1 **R1C17**
- [ ] TF.1 **R1C17** → TCS_FRONT.1 **R3C20**
- [ ] TCS_FRONT.1 **R3C20** → TCS_FRONT.3 **R3C22**
- [ ] TCS_FRONT.3 **R3C22** → TFR.1 **R1C23**
- [ ] TFR.1 **R1C23** → US_F.1 **R1C29**
- [ ] US_F.1 **R1C29** → GYRO.1 **R3C29**
- [ ] US_F.1 **R1C29** → QTR.1 **R1C34**
- [ ] TCS_FRONT.3 **R3C22** → Mega 5V1 **R7C23**
- [ ] QTR.1 **R1C34** → OLED.1 **R5C38**
- [ ] OLED.1 **R5C38** → S3PWR.1 **R5C43**
- [ ] S3PWR.1 **R5C43** → TRF.1 **R5C50**
- [ ] TRF.1 **R5C50** → TRR.1 **R11C50**
- [ ] TRR.1 **R11C50** → TB.1 **R17C50**
- [ ] TB.1 **R17C50** → US_B.1 **R29C44**
- [ ] US_B.1 **R29C44** → ENC_R.1 **R29C40**
- [ ] ENC_R.1 **R29C40** → R6.2 **R32C35**
- [ ] R6.2 **R32C35** → LINK.1 **R31C30**
- [ ] LINK.1 **R31C30** → BUZZ.1 **R31C27**
- [ ] BUZZ.1 **R31C27** → TLR.1 **R29C21**
- [ ] TLR.1 **R29C21** → TLF.1 **R29C15**
- [ ] TLF.1 **R29C15** → ENC_L.1 **R29C10**

### +5V5 (3 wires)

- [ ] BK6out.1 **R5C17** → SV_L.2 **R29C28**
- [ ] SV_L.2 **R29C28** → TILT.2 **R29C32**
- [ ] TILT.2 **R29C32** → SV_R.2 **R29C37**

### +3V3 (3 wires)

- [ ] LINK.5 **R31C34** → C5.1 **R34C34**
- [ ] C5.1 **R34C34** → R5.2 **R34C32**
- [ ] R5.2 **R34C32** → Q1.2 **R33C30**

### SDA (10 wires)

- [ ] TFL.3 **R1C13** → TF.3 **R1C19**
- [ ] TF.3 **R1C19** → TFR.3 **R1C25**
- [ ] TFR.3 **R1C25** → GYRO.3 **R3C31**
- [ ] GYRO.3 **R3C31** → OLED.3 **R5C40**
- [ ] OLED.3 **R5C40** → TRF.3 **R7C50**
- [ ] TRF.3 **R7C50** → TRR.3 **R13C50**
- [ ] TRR.3 **R13C50** → TB.3 **R19C50**
- [ ] TB.3 **R19C50** → Mega D20 **R26C41**
- [ ] Mega D20 **R26C41** → TLR.3 **R29C23**
- [ ] TLR.3 **R29C23** → TLF.3 **R29C17**

### SCL (10 wires)

- [ ] TFL.4 **R1C14** → TF.4 **R1C20**
- [ ] TF.4 **R1C20** → TFR.4 **R1C26**
- [ ] TFR.4 **R1C26** → GYRO.4 **R3C32**
- [ ] GYRO.4 **R3C32** → OLED.4 **R5C41**
- [ ] OLED.4 **R5C41** → TRF.4 **R8C50**
- [ ] TRF.4 **R8C50** → TRR.4 **R14C50**
- [ ] TRR.4 **R14C50** → TB.4 **R20C50**
- [ ] TB.4 **R20C50** → Mega D21 **R26C42**
- [ ] Mega D21 **R26C42** → TLR.4 **R29C24**
- [ ] TLR.4 **R29C24** → TLF.4 **R29C18**

### AIN1 (1 wire)

- [ ] DRV_C.2 **R3C35** → Mega D5 **R26C28**

### AIN2 (1 wire)

- [ ] DRV_C.3 **R3C36** → Mega D6 **R26C27**

### BIN1 (1 wire)

- [ ] DRV_C.4 **R3C37** → Mega D7 **R26C26**

### BIN2 (1 wire)

- [ ] DRV_C.5 **R3C38** → Mega D8 **slot**

### BUZ (1 wire)

- [ ] R9.1 **R32C20** → Mega D9 **slot**

### BUZ_B (1 wire)

- [ ] R9.2 **R32C23** → Q2.2 **R33C21**

### BUZ_K (1 wire)

- [ ] BUZZ.2 **R31C28** → Q2.1 **R33C20**

### DRV_SLP (1 wire)

- [ ] DRV_C.1 **R3C34** → Mega D4 **R26C29**

### ECHO_B (1 wire)

- [ ] US_B.3 **R29C46** → Mega D11 **slot**

### ECHO_F (1 wire)

- [ ] US_F.3 **R1C31** → Mega D10 **slot**

### ENC_LA (1 wire)

- [ ] ENC_L.3 **R29C12** → Mega D2 **R26C31**

### ENC_LB (1 wire)

- [ ] ENC_L.4 **R29C13** → Mega D3 **R26C30**

### ENC_RA (1 wire)

- [ ] ENC_R.3 **R29C42** → Mega D18 **R26C39**

### ENC_RB (1 wire)

- [ ] ENC_R.4 **R29C43** → Mega D19 **R26C40**

### ESP_RX (2 wires)

- [ ] LINK.3 **R31C32** → R3.2 **R33C27**
- [ ] R3.2 **R33C27** → R4.1 **R34C24**

### ESP_TX (2 wires)

- [ ] LINK.4 **R31C33** → Q1.1 **R33C29**
- [ ] Q1.1 **R33C29** → R5.1 **R34C29**

### KEY1 (1 wire)

- [ ] KEYPAD.2 **R31C22** → Mega D47 **R13C46**

### KEY2 (1 wire)

- [ ] KEYPAD.3 **R31C23** → Mega D48 **R12C45**

### KEY3 (1 wire)

- [ ] KEYPAD.4 **R31C24** → Mega D49 **R12C46**

### KEY4 (1 wire)

- [ ] KEYPAD.5 **R31C25** → Mega D53 **R10C46**

### LED_B (1 wire)

- [ ] R7.1 **R5C29** → Mega A1 **R7C29**

### LED_BA (1 wire)

- [ ] R7.2 **R5C32** → LEDS.1 **R5C34**

### LED_G (1 wire)

- [ ] R8.1 **R6C30** → Mega A2 **R7C30**

### LED_GA (1 wire)

- [ ] R8.2 **R6C33** → LEDS.2 **R5C35**

### MEGA_RX2 (2 wires)

- [ ] Q1.3 **R33C31** → R6.1 **R32C32**
- [ ] R6.1 **R32C32** → Mega D17 **R26C38**

### MEGA_TX2 (1 wire)

- [ ] R3.1 **R33C24** → Mega D16 **R26C37**

### QTR1 (1 wire)

- [ ] QTR.4 **R1C37** → Mega D22 **R26C45**

### QTR2 (1 wire)

- [ ] QTR.5 **R1C38** → Mega D23 **R26C46**

### QTR3 (1 wire)

- [ ] QTR.6 **R1C39** → Mega D24 **R24C45**

### QTR4 (1 wire)

- [ ] QTR.7 **R1C40** → Mega D25 **R24C46**

### QTR5 (1 wire)

- [ ] QTR.8 **R1C41** → Mega D26 **R24C45**

### QTR6 (1 wire)

- [ ] QTR.9 **R1C42** → Mega D27 **R24C46**

### QTR7 (1 wire)

- [ ] QTR.10 **R1C43** → Mega D28 **R23C45**

### QTR8 (1 wire)

- [ ] QTR.11 **R1C44** → Mega D29 **R23C46**

### QTR_LED (1 wire)

- [ ] QTR.3 **R1C36** → Mega D38 **R18C45**

### SERVO_L (1 wire)

- [ ] SV_L.3 **R29C29** → Mega D45 **R14C46**

### SERVO_R (1 wire)

- [ ] SV_R.3 **R29C38** → Mega D46 **R13C45**

### TCS_LED_FLOOR (1 wire)

- [ ] TCS_FLOOR.8 **R3C18** → Mega D43 **R15C46**

### TCS_LED_FRONT (1 wire)

- [ ] TCS_FRONT.8 **R3C27** → Mega D44 **R14C45**

### TCS_OUT_FLOOR (1 wire)

- [ ] TCS_FLOOR.7 **R3C17** → Mega D50 **R11C45**

### TCS_OUT_FRONT (1 wire)

- [ ] TCS_FRONT.7 **R3C26** → Mega D51 **R11C46**

### TCS_S2 (2 wires)

- [ ] TCS_FLOOR.5 **R3C15** → TCS_FRONT.5 **R3C24**
- [ ] TCS_FRONT.5 **R3C24** → Mega D41 **R17C46**

### TCS_S3 (2 wires)

- [ ] TCS_FLOOR.6 **R3C16** → TCS_FRONT.6 **R3C25**
- [ ] TCS_FRONT.6 **R3C25** → Mega D42 **R15C45**

### TILT_SIG (1 wire)

- [ ] TILT.3 **R29C33** → T21.1 **R29C34**

### TRIG_B (1 wire)

- [ ] US_B.2 **R29C45** → Mega D40 **R17C45**

### TRIG_F (1 wire)

- [ ] US_F.2 **R1C30** → Mega D39 **R18C46**

### VDIV (3 wires)

- [ ] R1.2 **R5C23** → R2.1 **R5C24**
- [ ] R2.1 **R5C24** → C4.1 **R6C24**
- [ ] C4.1 **R6C24** → Mega A0 **R7C28**

### XS_B (1 wire)

- [ ] TB.5 **R21C50** → Mega D37 **R19C46**

### XS_F (1 wire)

- [ ] TF.5 **R1C21** → Mega D30 **R21C45**

### XS_FL (1 wire)

- [ ] TFL.5 **R1C15** → Mega D31 **R21C46**

### XS_FR (1 wire)

- [ ] TFR.5 **R1C27** → Mega D32 **R21C45**

### XS_LF (1 wire)

- [ ] TLF.5 **R29C19** → Mega D33 **R21C46**

### XS_LR (1 wire)

- [ ] TLR.5 **R29C25** → Mega D34 **R19C45**

### XS_RF (1 wire)

- [ ] TRF.5 **R9C50** → Mega D35 **R19C46**

### XS_RR (1 wire)

- [ ] TRR.5 **R15C50** → Mega D36 **R19C45**

TILT_SIG: the 1-pin header T21 gets one Dupont lead to ESP32-S3 GPIO21 (T21 is joined to TILT pin 3).

Total: 157 wires.
