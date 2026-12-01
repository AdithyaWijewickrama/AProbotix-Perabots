# GuardianBot v4.4 ESP32-S3 carrier – every wire, in soldering order

Made by `s3_carrier_v44.py`. GPIO numbers are read from `firmware/esp32s3_brain/cam_ov7670.h` and `config.h`; the DevKitC-1 header order is Espressif's (J1 / J3, pin 1 at the antenna end).

- Board: 5 × 7 cm single-dot perfboard (18 × 24 holes). **R** = row from the FRONT edge, **C** = column from the LEFT edge, counted on the **top** side. Work from the step pictures (`s3_carrier_step1.png` …), drawn as seen from below.
- Parts: 2 × 1×22 female headers (J1 front, J3 rear, **10 holes apart**: lay the S3 on them before soldering), 1×18 male (CAM), 1×5 male (LINK), 1 male pin (T21), 2 × 4.7 kΩ (R10 SIOC, R11 SIOD).
- Drill the two M3 holes in the end margins, on the middle row (65 mm apart), for the nylon spacers.
- The camera ribbon keeps its order: CAM pin 1 (3V3) goes to the OV7670 3V3 pin, pin 2 to GND, pin 3 SIOC, pin 4 SIOD … pin 17 RESET, pin 18 PWDN (the module's 2 × 9 header read pair by pair).
- The LINK header has the same pin order as the deck's LINK header, so the cable is straight: pin 2 = GND, 3 = GPIO41 (RX), 4 = GPIO42 (TX), 5 = 3V3. **Pin 1 stays empty** on both ends, as in `hardware/prototype/perf_wiring.md`: the S3 gets its 5 V on **PWR** from the deck's S3PWR header.
- **Unplug the PWR 5V lead while the S3 is on USB** (the deck's 5 V and the PC's 5 V must never meet).

## Step 1 – power: 5 V, 3.3 V, GND, camera RESET and PWDN (12 wires, 2 solder bridges)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | B1 | +3V3 | J1.1 **R5C23** | J1.2 **R5C22** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | B2 | GND | J3.22 **R15C2** | J3.21 **R15C3** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | 1 | +3V3 | CAM.1 **R2C4** | R10.2 **R4C2** | 25 | pink |
| ☐ | 2 | +3V3 | J1.2 **R5C22** | CAM.17 **R2C20** | 25 | pink |
| ☐ | 3 | +3V3 | R11.2 **R3C11** | CAM.1 **R2C4** | 35 | pink |
| ☐ | 4 | +3V3 | CAM.17 **R2C20** | R11.2 **R3C11** | 40 | pink |
| ☐ | 5 | +3V3 | J1.2 **R5C22** | LINK.5 **R17C18** | 55 | pink |
| ☐ | 6 | +5V | J1.21 **R5C3** | PWR.1 **R17C21** | 95 | red |
| ☐ | 7 | GND | PWR.2 **R17C22** | J3.1 **R15C23** | 20 | black |
| ☐ | 8 | GND | J1.22 **R5C2** | CAM.2 **R2C5** | 30 | black |
| ☐ | 9 | GND | LINK.2 **R17C15** | PWR.2 **R17C22** | 35 | black |
| ☐ | 10 | GND | J1.22 **R5C2** | J3.22 **R15C2** | 40 | black |
| ☐ | 11 | GND | J3.21 **R15C3** | LINK.2 **R17C15** | 50 | black |
| ☐ | 12 | GND | J3.1 **R15C23** | CAM.18 **R2C21** | 55 | black |

## Step 2 – camera bus: D0-D7, PCLK, VSYNC, HREF, XCLK, SIOD, SIOC (15 wires, 1 solder bridges)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | B3 | CAM_SIOD | R11.1 **R3C7** | CAM.4 **R2C7** | – | solder bridge (blob of solder or a bit of a cut-off lead) |
| ☐ | 13 | CAM_D0 | J1.17 **R5C7** | CAM.16 **R2C19** | 110 | blue / any |
| ☐ | 14 | CAM_D1 | J1.15 **R5C9** | CAM.15 **R2C18** | 70 | blue / any |
| ☐ | 15 | CAM_D2 | J1.12 **R5C12** | CAM.14 **R2C17** | 45 | blue / any |
| ☐ | 16 | CAM_D3 | J1.16 **R5C8** | CAM.13 **R2C16** | 60 | blue / any |
| ☐ | 17 | CAM_D4 | J1.18 **R5C6** | CAM.12 **R2C15** | 65 | blue / any |
| ☐ | 18 | CAM_D5 | J1.11 **R5C13** | CAM.11 **R2C14** | 25 | blue / any |
| ☐ | 19 | CAM_D6 | J1.10 **R5C14** | CAM.10 **R2C13** | 25 | blue / any |
| ☐ | 20 | CAM_D7 | J1.9 **R5C15** | CAM.9 **R2C12** | 30 | blue / any |
| ☐ | 21 | CAM_HREF | J1.7 **R5C17** | CAM.6 **R2C9** | 55 | blue / any |
| ☐ | 22 | CAM_PCLK | J1.19 **R5C5** | CAM.7 **R2C10** | 35 | blue / any |
| ☐ | 23 | CAM_SIOC | R10.1 **R4C6** | CAM.3 **R2C6** | 20 | blue / any |
| ☐ | 24 | CAM_SIOC | J1.5 **R5C19** | R10.1 **R4C6** | 80 | blue / any |
| ☐ | 25 | CAM_SIOD | J1.4 **R5C20** | R11.1 **R3C7** | 100 | blue / any |
| ☐ | 26 | CAM_VSYNC | J1.6 **R5C18** | CAM.5 **R2C8** | 75 | blue / any |
| ☐ | 27 | CAM_XCLK | J1.8 **R5C16** | CAM.8 **R2C11** | 35 | blue / any |

## Step 3 – link to the Mega deck, tilt servo signal (3 wires)

| ✓ | No. | Net | From | To | Cut (mm) | Wire |
|---|---|---|---|---|---|---|
| ☐ | 28 | ESP_RX | J3.7 **R15C17** | LINK.3 **R17C16** | 20 | blue / any |
| ☐ | 29 | ESP_TX | J3.6 **R15C18** | LINK.4 **R17C17** | 20 | blue / any |
| ☐ | 30 | TILT_SIG | J3.18 **R15C6** | T21.1 **R17C6** | 20 | blue / any |

Total: **30 wires** (about 1.4 m of wire, cut lengths include 6 mm stripped at each end) and **3 solder bridges**.
