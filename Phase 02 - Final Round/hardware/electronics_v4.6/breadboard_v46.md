# GuardianBot v4.6 – Mega circuit on a breadboard (test version)

The perfboard deck's circuit (`perf_deck_v46.py`) on one **full-size breadboard (830 points)**, to test the Mega, the modules and the firmware before soldering. Generated and checked against the deck netlist by `breadboard_v46.py`; the picture is `breadboard_v46.png` / `.pdf`.

Only shared things go on the breadboard: the rails, the I2C bus and the small deck circuits. Every other module lead is a **female–male Dupont lead straight to its Mega pin**.

## Power (read first)

| Rail | Net | Feed it from |
|---|---|---|
| top + | **+5V** | the Mega's **5V** pin (Mega on USB), or the LM2596 set to 5.00 V (Mega on battery: then **no USB**) |
| top − / bottom − | **GND** | the Mega's GND pins; the two − rails are joined by a jumper |
| bottom + | **+5V5** (servos only) | the HW-319 set to 5.50 V, or 4 × AA. Its − goes to the bottom − rail. **Never** to +5V |

- On USB the Mega gives about 500 mA in total. That runs everything except the servos and the motors. Add the servo rail only with its own supply.
- **Motors:** the VNH5019 VIN / GND go **straight to the battery**, never through the breadboard (up to several amps). Join the battery − to the breadboard GND once.
- Beep +5V to GND and +5V5 to GND before powering: no beep.

## 1. Jumpers on the breadboard

| From | To | Why |
|---|---|---|
| column 1, row a-e | column 2, row a-e | join SDA |
| column 2, row a-e | column 3, row a-e | join SDA |
| column 3, row a-e | column 4, row a-e | join SDA |
| column 6, row a-e | column 7, row a-e | join SCL |
| column 7, row a-e | column 8, row a-e | join SCL |
| column 8, row a-e | column 9, row a-e | join SCL |
| column 20, row a-e | top - rail | join GND |
| top - rail | bottom - rail | join GND |

## 2. Parts (deck values)

| Part | Value | Legs |
|---|---|---|
| R9 | 1k | BUZ → column 14, row a-e, BUZ_B → column 19, row a-e |
| Q2 | BC547 | BUZ_K → column 18, row a-e, BUZ_B → column 19, row a-e, GND → column 20, row a-e |
| R3 | 1.8k | MEGA_TX2 → column 25, row a-e, ESP_RX → column 29, row a-e |
| R4 | 3.3k | ESP_RX → column 29, row a-e, GND → top - rail |
| Q1 | 2N7000 | ESP_TX → column 33, row a-e, +3V3 → column 34, row a-e, MEGA_RX2 → column 35, row a-e |
| R5 | 10k | ESP_TX → column 33, row a-e, +3V3 → column 34, row a-e |
| R6 | 10k | MEGA_RX2 → column 35, row a-e, +5V → top + rail |
| C5 | 100nF | +3V3 → column 34, row a-e, GND → top - rail |
| R1 | 20k | VBAT → column 3, row f-j, VDIV → column 7, row f-j |
| R2 | 10k | VDIV → column 7, row f-j, GND → bottom - rail |
| C4 | 100nF | VDIV → column 7, row f-j, GND → bottom - rail |
| R7 | 330R | LED_B → column 12, row f-j, LED_BA → column 16, row f-j |
| R8 | 330R | LED_G → column 20, row f-j, LED_GA → column 24, row f-j |

- Q1 (2N7000) and Q2 (BC547): **flat side facing you (row e)**, legs left → right as listed. A BS170 is D G S and a 2N2222 / S8050 is E B C: turn those round.
- R5 stands up between columns 33 and 34 (both legs in row a–e, one per column).

## 3. Mega → breadboard jumpers

| Mega pin | Net | To |
|---|---|---|
| 5V (power header) | +5V | top + rail |
| GND (power header) | GND | top - rail |
| GND (power header, 2nd) | GND | bottom - rail |
| D20 | SDA | column 1, row a-e |
| D21 | SCL | column 6, row a-e |
| D9 | BUZ | column 14, row a-e |
| D16 | MEGA_TX2 | column 25, row a-e |
| D17 | MEGA_RX2 | column 35, row a-e |
| A0 | VDIV | column 7, row f-j |
| A1 | LED_B | column 12, row f-j |
| A2 | LED_G | column 20, row f-j |

## 4. Modules

Plug each module's leads as listed. "Mega Dxx" = a lead straight to that Mega header pin.

**VL53L0X front:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D30**

**VL53L0X front-left:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D31**

**VL53L0X front-right:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D32**

**VL53L0X left-front:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D33**

**VL53L0X left-rear:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D34**

**VL53L0X right-front:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D35**

**VL53L0X right-rear:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D36**

**VL53L0X back:** VIN → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e; XSHUT → Mega **D37**

**GY-50 gyro:** VCC → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e

**OLED 128x32:** VCC → top + rail; GND → top - rail; SDA → breadboard column 1, row a-e; SCL → breadboard column 6, row a-e

**HC-SR04 front:** VCC → top + rail; TRIG → Mega **D39**; ECHO → Mega **D10**; GND → top - rail

**QTR-8RC:** VCC → top + rail; GND → top - rail; LEDON → Mega **D38**; 1 → Mega **D22**; 2 → Mega **D23**; 3 → Mega **D24**; 4 → Mega **D25**; 5 → Mega **D26**; 6 → Mega **D27**; 7 → Mega **D28**; 8 → Mega **D29**

**TCS3200 floor:** VCC → top + rail; GND → top - rail; S0 → top + rail; S1 → top - rail; S2 → Mega **D41**; S3 → Mega **D42**; OUT → Mega **D50**; LED → Mega **D43**

**N20 encoder left:** VCC → top + rail; GND → top - rail; A → Mega **D2**; B → Mega **D3**

**N20 encoder right:** VCC → top + rail; GND → top - rail; A → Mega **D18**; B → Mega **D19**

**VNH5019 left (logic):** VDD → top + rail; GND → top - rail; INA → Mega **D7**; INB → Mega **D8**; PWM → Mega **D5**; CS → Mega **A3**

**VNH5019 right (logic):** VDD → top + rail; GND → top - rail; INA → Mega **D4**; INB → Mega **D40**; PWM → Mega **D6**; CS → Mega **A4**

**SG90 claw GRIP:** brown → top - rail; red → bottom + rail; orange → Mega **D45**

**SG90 claw LIFT:** brown → top - rail; red → bottom + rail; orange → Mega **D46**

**1x4 keypad:** COM → top - rail; K1 → Mega **D47**; K2 → Mega **D48**; K3 → Mega **D49**; K4 → Mega **D53**

**blue LED:** + (long leg) → breadboard column 16, row f-j; - (short leg) → top - rail

**green LED:** + (long leg) → breadboard column 24, row f-j; - (short leg) → top - rail

**active buzzer:** + → top + rail; - → breadboard column 18, row a-e

**ESP32-S3 carrier (LINK):** RX (GPIO44) → breadboard column 29, row a-e; TX (GPIO43) → breadboard column 33, row a-e; 3V3 → breadboard column 34, row a-e; GND → top - rail

**battery sense (battery +):** + → breadboard column 3, row f-j

The camera tilt SG90 and the camera stay on the ESP32-S3 carrier (`s3_carrier_wires.md`).

## Checks before the firmware

1. USB only, no modules: the Mega's power LED is on; +5V rail reads 4.8–5.1 V.
2. Add the I2C devices one at a time and run `firmware/selftest/mega_selftest` (I2C scan): the gyro (0x69), the OLED (0x3C) and every ToF (0x29 one at a time via XSHUT) must show up.
3. Battery sense: with the battery on the VBAT column, A0 reads about VBAT / 3.
4. Motors only with the wheels in the air (self-test 9).
