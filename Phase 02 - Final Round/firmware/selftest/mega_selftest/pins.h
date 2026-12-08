// GuardianBot v4.6 - Arduino Mega 2560 pin map (the "body": all real-time I/O)
// The Mega sits upside-down on the 9 x 15 cm perfboard mid deck (hardware/electronics_v4.5). Keep in sync with its README.
#pragma once
#include <stdint.h>

// ---- v4.5: 2 x Pololu VNH5019 carriers (#1451), one per motor. VIN = the fused 3S pack (12.6 V full) -> 12 V N20s.
//      PWM 19.6 kHz (the VNH5019 maximum is 20 kHz) on D5 = OC3A / D6 = OC4A; INA / INB set the direction:
//      INA 1 INB 0 = forward, 0 1 = reverse, 0 0 = brake to GND. ENA/DIAGA and ENB/DIAGB are NOT wired
//      (pull-ups to VDD on the carrier). VDD = +5V. CS = 0.14 V per A (stall check, USB status only).
#define PIN_ML_PWM     5    // left motor PWM   (Timer3, OC3A)
#define PIN_MR_PWM     6    // right motor PWM  (Timer4, OC4A)
#define PIN_ML_INA     7
#define PIN_ML_INB     8
#define PIN_MR_INA     4    // (was the DRV8833 nSLEEP)
#define PIN_MR_INB    40    // (was the back sonar TRIG)
#define PIN_ML_CS     A3
#define PIN_MR_CS     A4

// ---- N20 hall encoders (x4 quadrature, all four on external interrupts)
#define PIN_ENC_L_A    2    // INT4
#define PIN_ENC_L_B    3    // INT5
#define PIN_ENC_R_A   18    // INT3
#define PIN_ENC_R_B   19    // INT2

// ---- I2C bus (SDA 20, SCL 21): L3G4200D gyro 0x69, 8 x VL53L0X (re-addressed 0x30..0x37), OLED 0x3C

// ---- VL53L0X XSHUT lines. Open-drain use only: pinMode INPUT = sensor on (module pull-up),
//      OUTPUT LOW = sensor off. Never drive HIGH: the XSHUT pin is not 5 V tolerant.
//      order: front, fl, fr, lf, lr, rf, rr, back
static const uint8_t PIN_XSHUT[8] = {30, 31, 32, 33, 34, 35, 36, 37};

// ---- Pololu QTR-8RC on PORTA (D22..D29 = PA0..PA7; sensor 1 = right-most) + emitter control
#define PIN_QTR_LEDON 38

// ---- link to the ESP32-S3 brain: Serial2. TX2 16 -> 1k8/3k3 divider -> S3 GPIO41 (RX),
//      RX2 17 <- BC547 common-base shifter <- S3 GPIO42 (TX). Both on the PCB (socket J18, silkscreen "ESP32CAM" from v4.0).
#define LINK_BAUD 250000UL

// ---- 1 x HC-SR04 (front). v4.5: the back sonar is gone (the brain never used it); D11 is free.
#define PIN_US_F_TRIG 39
#define PIN_US_F_ECHO 10    // PB4 / PCINT4 (non-blocking)

// ---- 1 x TCS3200 (GY-31) under the base, facing the floor. S0 -> 5 V, S1 -> GND (20 % output scale).
//      v4.5: the front TCS3200 is gone; D44 and D51 are free.
#define PIN_TCS_S2    41
#define PIN_TCS_S3    42
#define PIN_TCS_FLOOR_OUT 50  // PB3 / PCINT3
#define PIN_TCS_FLOOR_LED 43   // v4.6: NOT WIRED. The team's board has OE (tied to GND) instead of LED; LEDs always on

// ---- v4.3 claw servos (SG90 on the 5.5 V servo rail): L = grip (left jaw), R = lift
#define PIN_SERVO_L   45
#define PIN_SERVO_R   46

// ---- 1x4 membrane keypad (common -> GND, internal pull-ups)
//      K1 START   K2 start at the maze entrance   K3 Section 3 restart   K4 CAL (white balance)
static const uint8_t PIN_KEY[4] = {47, 48, 49, 53};

// ---- clan LEDs, buzzer, battery
#define PIN_LED_BLUE  A1
#define PIN_LED_GREEN A2
#define PIN_BUZZER     9    // active buzzer via NPN
#define PIN_VBAT      A0    // 20k / 10k divider from the switched battery (3S 12.6 V -> 4.2 V)

// ---- claw servo limits (7 Dec 2026, measured by the team). The Mega never drives a servo outside these, whatever
//      the brain or the test page asks. GRIP: bigger = more open, 0 = closed (holding the piece). LIFT: 0 = down,
//      bigger = higher. The positions actually used (open / closed / down / up) are set on the test bench Calibrate tab.
#define GRIP_MIN_DEG   0
#define GRIP_MAX_DEG  50   // 9 Dec 2026 (team, full-range test): grip 50 max, and only with the lift at 11 or more
#define LIFT_MIN_DEG   0
#define LIFT_MAX_DEG  34   // 9 Dec 2026: lift 34 max
// 9 Dec 2026 interlock: while the lift is below LIFT_CLEAR_DEG the grip may open only to GRIP_LOW_MAX_DEG.
// The Mega opens the grip past it only after the lift has been >= LIFT_CLEAR_DEG for CLAW_SETTLE_MS, and lowers the
// lift below it only after the grip has been <= GRIP_LOW_MAX_DEG for CLAW_SETTLE_MS (the lift waits at LIFT_CLEAR_DEG).
#define GRIP_LOW_MAX_DEG 30
#define LIFT_CLEAR_DEG   11
#define CLAW_SETTLE_MS  300

// ---- wheel directions (v4.6, 8 Dec 2026). Bits as protocol.h DIR_*: 0x01 left motor, 0x02 right motor,
//      0x04 left encoder, 0x08 right encoder; a set bit flips that sign. 0x10 = left / right swapped (the VNH_L
//      and ENC_L plugs are on the RIGHT wheel): the Mega swaps both motors and both encoders (8 Dec 2026, team robot).
//      0x20 = gyro upside down (yaw sign flipped). EEPROM 2-3 = encoder counts per wheel turn (test bench). The test bench "Wheel direction" check
//      measures them and saves them in the Mega EEPROM (address 0 = 0x5A, 1 = bits); the EEPROM value wins over
//      this default. 0x0F: the team's robot drove backwards on "forward" with the original signs (all four flipped).
#define DIR_BITS_DEFAULT 0x0F
#define EEPROM_DIR_ADDR  0
#define BODY_FW_VERSION  49

