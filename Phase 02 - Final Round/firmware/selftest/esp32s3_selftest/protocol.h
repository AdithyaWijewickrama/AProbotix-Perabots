// GuardianBot v4.6 - Mega <-> ESP32-S3 link protocol (identical copy in mega_body/, esp32s3_brain/, esp32s3_testbench/)
// Frame: 0xA5 0x5A <type> <len> <payload...> <sum8>   (sum8 = 8-bit sum of type, len and payload)
// Both CPUs are little-endian, payloads are packed structs.
#pragma once
#include <stdint.h>

#define PKT_TELEMETRY 0x54   // 'T'  Mega -> ESP, every 20 ms (50 Hz)
#define PKT_COMMAND   0x43   // 'C'  ESP -> Mega, every control cycle (motors stop after 250 ms of silence)
#define PKT_TEXT      0x58   // 'X'  ESP -> Mega, 2 x 21 characters for the OLED (sent when it changes)
#define PKT_CONFIG    0x46   // 'F'  ESP -> Mega (test bench only): wheel direction bits, kept in the Mega's EEPROM

// keys
#define KEY_START   0x01     // K1
#define KEY_MAZE    0x02     // K2
#define KEY_S3      0x04     // K3
#define KEY_CAL     0x08     // K4
// flags
#define FLAG_LOWBAT 0x01
#define FLAG_GYRO_OK 0x02
#define FLAG_TCS_NEW 0x04    // a new full R,G,B,C set is in this packet
#define FLAG_TOF_OK  0x08    // all 8 VL53L0X answered at start-up

// command.out bits
#define OUT_LED_BLUE   0x01
#define OUT_LED_GREEN  0x02
#define OUT_TCS_FLOOR  0x04   // floor TCS3200 white LEDs on
#define OUT_TCS_FRONT  0x08   // (v4.5: front TCS3200 removed; unused)
#define OUT_BUZZER     0x10
// command.ctl bits
#define CTL_ZERO_ODOM  0x01   // zero encoders and yaw
#define CTL_GYRO_CAL   0x02   // re-measure gyro bias (robot must be still for 1 s)
#define CTL_RAW_PWM    0x04   // test bench only, held (not an edge): vL / vR are raw PWM -255..255, no speed loop
#define CTL_SERVO_FULL 0x08   // v4.6f test bench only, held: claw servos may go 0..180 (pins.h limits off while held)
// Optional build 51 extension, frame size unchanged. A requesting brain gets
// bits 0..7 (new ToFs) and bit 8 (front sonar) in us[1] instead of no echo.
#define CTL_RANGE_FRESH 0x10
#define RANGE_TAG 0xA000u
#define RANGE_TAG_MASK 0xFE00u
#define RANGE_SONAR 0x0100u
#define SERVO_OFF      255    // v4.6f: servoL / servoR = 255 -> no pulses, the servo goes limp (also at Mega start-up)

// v4.6: wheel direction bits (ConfigMsg.dirBits, diag[0] bits 0-3). Set = that sign is flipped.
#define DIR_MOT_L  0x01      // left motor turns the other way
#define DIR_MOT_R  0x02
#define DIR_ENC_L  0x04      // left encoder counts the other way
#define DIR_ENC_R  0x08
#define DIR_SWAP   0x10      // v4.6b: left / right swapped (VNH_L / ENC_L drive and read the RIGHT wheel): the Mega swaps them
#define DIR_GYRO   0x20      // v4.6c: gyro mounted upside down: the Mega flips the yaw sign
// diag[0] bits 4-7, then bits 8-13 = body firmware version, bit 14 = DIR_GYRO active, bit 15 = DIR_SWAP active
#define DIAG_RUNAWAY_L 0x10  // left wheel ran the wrong way at high PWM: stopped (wrong direction bits?)
#define DIAG_RUNAWAY_R 0x20
#define DIAG_RAW       0x40  // raw PWM mode active
#define DIAG_EEPROM    0x80  // direction bits came from the EEPROM (else the pins.h default)
#define DIAG_SWAP      0x8000
#define DIAG_GYROFLIP  0x4000
#define DIAG_VER(d)    (((d) >> 8) & 0x3F)
#define CONFIG_MAGIC   0x5A

struct __attribute__((packed)) Telemetry {
  uint32_t ms;         // Mega millis()
  int32_t  encL, encR; // accumulated encoder ticks (forward = +)
  float    yaw;        // rad, integrated L3G4200D gyro Z, CCW +, unwrapped
  float    gz;         // rad/s
  uint16_t us[2];      // mm: front, back   (2500 = no echo)
  uint16_t tof[8];     // mm: front, fl, fr, lf, lr, rf, rr, back (30..1200; 1200 = nothing in range)
  uint16_t line[8];    // QTR-8RC decay time in us (0..2500, white ~100-300, black ~2500), line[0] = right-most
  uint16_t tcsFloor[4];// R, G, B, Clear  (edges per 6 ms window)
  uint16_t diag[4];    // v4.6 (was the front TCS3200, removed): [0] = DIR_* (bits 0-3) | DIAG_* | version << 8 | DIAG_SWAP,
                       // [1] / [2] = left / right motor current mA (VNH5019 CS), [3] = PWM: (pwmL/2+128) | (pwmR/2+128) << 8
  uint16_t vbat_mv;
  uint8_t  keys;
  uint8_t  flags;
  uint8_t  seq;
};

struct __attribute__((packed)) Command {
  int16_t  vL, vR;     // wheel speed set-points, mm/s
  uint8_t  servoL, servoR;   // degrees 0..180
  uint8_t  out;        // OUT_* bits
  uint8_t  ctl;        // CTL_* bits (edge triggered by the brain)
};

struct __attribute__((packed)) ConfigMsg {
  uint8_t  magic;      // CONFIG_MAGIC
  uint8_t  dirBits;    // DIR_* bits
  uint8_t  save;       // 1 = also write them to the EEPROM
  uint16_t cpr;        // v4.6c: encoder counts per wheel turn for the Mega's speed loop (0 = keep), saved with the bits
};

struct __attribute__((packed)) TextMsg {
  char line[2][21];    // not NUL-terminated; padded with spaces
};
