# GuardianBot v4.2 prototype – wiring table

Every wire of the prototype. **A** and **B** are the two vero boards (`vero_layout.pdf`: A in front of the Mega, B behind it;
holes are named strip/hole, e.g. A 9/7). The header names (BAT, BK5in, TF, …) are the labels in the drawing. Signal wires go straight from each module to the Arduino Mega or the ESP32-S3 with Dupont leads
(female on the module pin, male into the Mega's female header).

The pin numbers are the ones the firmware uses: `firmware/mega_body/pins.h`, `firmware/esp32s3_brain/config.h` and
`firmware/esp32s3_brain/cam_ov7670.h`. Don't change a pin without changing the firmware too.

Colour habit that saves hours: **red = +5 V, orange = +5V5 servo, purple = battery, black = GND, yellow = SDA, green = SCL.**

## Power

| From | To | Wire |
|---|---|---|
| LiPo + (XT60) | 5 A fuse → toggle switch → A **BAT** strip 1 (VBAT) | 20 AWG |
| LiPo − | A **BAT** strip 2 (GND) | 20 AWG |
| A **BK5in** strips 1/2 | LM2596 IN+ / IN− | 22 AWG |
| LM2596 OUT+ / OUT− | A **BK5out** strips 5/6 (+5V / GND) | 22 AWG. **Set it to 5.0 V with a meter before connecting** |
| A **BK6in** strips 1/2 | HW-319 IN+ / IN− | 22 AWG |
| HW-319 OUT− / OUT+ | A **BK6out** strips 2/3 (GND / +5V5) | 22 AWG. **Set it to 5.5 V before connecting** |
| A **DRV** strips 1/2 | DRV8833 carrier VIN / GND | 22 AWG |
| A **toB** strips 5/6 | B **fromA** strips 1/2 (+5V / GND) | 2 wires, 22 AWG |
| B **MEGA** strips 1/2 | Mega **5V** pin / **GND** pin (power header) | Dupont. Never feed the Mega's DC jack or VIN as well |

## Arduino Mega 2560

| Module pin | Mega pin | Notes |
|---|---|---|
| **Motors / encoders** (N20: M1 M2 GND VCC A B) | | |
| Left motor M1 / M2 | DRV8833 AOUT1 / AOUT2 | |
| Right motor M1 / M2 | DRV8833 BOUT1 / BOUT2 | |
| Left encoder VCC / GND | B **ENC_L** strips 1/2 | |
| Left encoder A / B | D2 / D3 | interrupts |
| Right encoder VCC / GND | B **ENC_R** strips 1/2 | |
| Right encoder A / B | D18 / D19 | interrupts |
| DRV8833 SLP (nSLEEP) | D4 | |
| DRV8833 AIN1 / AIN2 | D5 / D6 | left motor |
| DRV8833 BIN1 / BIN2 | D7 / D8 | right motor |
| DRV8833 GND (logic side) | any GND | |
| **8 × VL53L0X** (VIN GND SDA SCL XSHUT) | | |
| VIN GND SDA SCL XSHUT of each | A **TF TFL TFR TLF TLR TRF TRR TB** strips 5–9 | |
| XSHUT front / FL / FR / LF / LR / RF / RR / back | A pins A4…A11 → D30 / D31 / D32 / D33 / D34 / D35 / D36 / D37 | each sensor has its own XSHUT segment (strip 9) |
| **I2C bus** | | |
| A pins A12 (SDA) / A13 (SCL) | D20 (SDA) / D21 (SCL) | gyro and OLED plug into A **GYRO** / **OLED** |
| **HC-SR04** (VCC TRIG ECHO GND) | | |
| Front VCC / GND | B **US_F** strips 1/2 | |
| Front TRIG / ECHO | D39 / D10 | |
| Back VCC / GND | B **US_B** strips 1/2 | |
| Back TRIG / ECHO | D40 / D11 | |
| **Pololu QTR-8RC** (VCC GND LEDON 1..8) | | sensor 1 = right-most |
| VCC / GND | B **QTR** strips 1/2 | |
| LEDON | D38 | |
| 1 2 3 4 5 6 7 8 | D22 D23 D24 D25 D26 D27 D28 D29 | |
| **2 × TCS3200** (VCC GND S0 S1 S2 S3 OUT LED) | | |
| VCC / GND (both) | B **TCS_FL** / **TCS_FR** strips 1/2 | |
| S0 / S1 (both) | +5V / GND (20 % output scale) | a second Dupont from the same power header pins |
| S2 / S3 (both) | B **TCSfl** / **TCSfr** strips 3/4 | B joins them; B **TCSm** strips 3/4 → D41 / D42 |
| Floor OUT / LED | D50 / D43 | |
| Front OUT / LED | D51 / D44 | |
| **Gyro GY-50** VCC GND SDA SCL | A **GYRO** strips 5 6 7 8 | |
| **OLED 128 × 32** VCC GND SDA SCL | A **OLED** strips 5 6 7 8 | |
| **Gripper servos** (Kpower M0170) | A **SV_L** / **SV_R** (brown strip 2, red 3, orange 4) | pins A1 → D45 (left), A2 → D46 (right) |
| **Keypad 1 × 4** COM / K1 / K2 / K3 / K4 | GND / D47 / D48 / D49 / D53 | internal pull-ups, no resistors |
| **Blue LED** + / − | 330 Ω → A1 / GND | solder the resistor in the LED lead |
| **Green LED** + / − | 330 Ω → A2 / GND | |
| **Buzzer** + / − | B **BUZZ** strip 4 / strip 5 | pin B1 → D9 |
| **Battery sense** | pin A14 → A0 | 20k / 10k divider on board A |
| **Link to the S3** | pin B6 (MEGA_TX2) ← D16, pin B4 (MEGA_RX2) → D17 | divider and 2N7000 on board B |

## ESP32-S3 N16R8 DevKitC-1

| Module pin | S3 pin | Notes |
|---|---|---|
| B **S3pwr** strips 1/2 (+5V / GND) | 5V / GND | **unplug this 5V lead while the S3 is on USB** |
| pin B5 (ESP_RX, from the divider) | GPIO41 | |
| pin B2 (ESP_TX, to the 2N7000) | GPIO42 | |
| pin B3 (+3V3 for the shifter) | 3V3 | |
| SG90 tilt servo signal: pin A3 | GPIO21 | servo plugs into A **TILT** (brown strip 2, red 3, orange 4) |
| **OV7670** (18-pin, no FIFO) 3V3 / GND | 3V3 / GND | |
| SIOD / SIOC | GPIO4 / GPIO5 | plus 4.7 kΩ from each to 3V3 |
| VSYNC / HREF / PCLK / XCLK | GPIO6 / GPIO7 / GPIO13 / GPIO15 | |
| D0 D1 D2 D3 D4 D5 D6 D7 | GPIO11 GPIO9 GPIO8 GPIO10 GPIO12 GPIO18 GPIO17 GPIO16 | |
| RESET / PWDN | 3V3 / GND | |

Pins the S3 must **not** use: GPIO 35, 36, 37 (PSRAM), 19, 20 (USB), 0, 3, 45, 46 (boot), 43, 44 (log port).
