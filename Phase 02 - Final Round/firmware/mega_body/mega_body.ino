// =============================================================================
// GuardianBot v4.6 - Arduino Mega 2560 "body" firmware
// PeraBots 2026 University Category, Final Round
//
// Job: everything that must be on time, every time.
//   * 4x quadrature decoding of both N20 hall encoders (interrupts)
//   * 100 Hz wheel speed PI + feed-forward on 2 x VNH5019 (19.6 kHz PWM, 12 V N20s on 3S), slew limit,
//     250 ms command watchdog (both motors brake if the brain goes quiet)
//   * L3G4200D gyro Z at 200 Hz -> yaw (bias learned at boot and whenever the wheels are still)
//   * 8 x VL53L0X time-of-flight in continuous mode, polled without blocking
//   * Pololu QTR-8RC line array (8 x RC decay times, 2.5 ms window)
//   * front HC-SR04 and floor TCS3200 timed with pin-change interrupts (never blocks)
//   * 2 claw servos (L = grip, R = lift), 1x4 keypad, 128x32 OLED (text from the brain), LEDs, buzzer, battery
//   * 50 Hz binary telemetry to the ESP32-S3 brain, commands back (protocol.h)
//   * v4.6: wheel direction bits from the EEPROM (set by the test bench), raw-PWM test mode for the test bench,
//     run-away guard (a wheel driven hard the wrong way is stopped), motor currents + PWM in telemetry diag[]
//
// Libraries (Arduino Library Manager): "VL53L0X" by Pololu, "SSD1306Ascii" by Bill Greiman.
// Built in: Wire, EEPROM. Board: Arduino Mega 2560. (v4.6b: claw servos on Timer5 hardware PWM, no Servo library)
// =============================================================================
#include <Arduino.h>
#include <Wire.h>
#include <EEPROM.h>
#include <VL53L0X.h>
#include <SSD1306Ascii.h>
#include <SSD1306AsciiWire.h>
#include "pins.h"
#include "protocol.h"

// ----------------------------------------------------------------- tuning
// Encoder counts per WHEEL revolution = 7 pulses x 4 edges x gear ratio.
// v4.5: 12 V N20s. Measure: n20_tester_gui.py test 1 (or turn a wheel 10 times by hand, read "enc" on USB, / 10).
static const float ENC_CPR_DEFAULT = 2800.0f; // v4.6c: only until the test bench saves the measured value in the EEPROM
float encCpr = ENC_CPR_DEFAULT;               // counts per wheel turn in use (EEPROM addr 2-3, from the test bench)
static const float WHEEL_D_MM  = 43.0f;
// The right motor is mounted mirrored, so its encoder turns the other way; isrEncR() reads A/B in swapped
// order (D18 = A is bit 1), which already undoes that. Both signs are +1 for motors wired as on the PCB deck
// (found by the Wokwi / simavr co-simulation: with -1 the right wheel ran away at full speed).
// v4.6: the four signs are no longer fixed here. They come from the EEPROM (test bench "Wheel direction" check,
// PKT_CONFIG) or from DIR_BITS_DEFAULT in pins.h. A set bit flips that sign.
int8_t ENC_L_SIGN = +1, ENC_R_SIGN = +1;     // encoder: forward = counts up
int8_t MOT_L_SIGN = +1, MOT_R_SIGN = +1;     // motor: + PWM = wheel turns forward
uint8_t dirBits = DIR_BITS_DEFAULT;
bool dirFromEeprom = false;
bool swapLR = false;                         // DIR_SWAP: the "left" driver / encoder plugs are on the right wheel
float gyroSign = 1.0f;                       // DIR_GYRO: -1 = gyro mounted upside down
static const int   PWM_MAX = 255;  // v4.5: 12 V N20s on 3S (12.6 V full): full PWM allowed
// 8 Dec 2026, test bench on the robot (ENC_CPR 613): PWM 60/110/160/210 -> about 210/555/912/1205 mm/s, fit KFF 0.150
// + offset 27; wheels start at PWM 30 (L) / 44 (R). KP / KI scaled down with KFF (the old 0.60 / 6.0 overshot 58-122 %).
static const float KFF = 0.15f;    // PWM per (mm/s)   (was 0.33)
static const float KP  = 0.35f;    // PWM per (mm/s) error   (was 0.60; 0.27 felt sluggish on the robot)
static const float KI  = 4.0f;     // PWM per (mm/s * s)     (was 6.0; 2.7 felt sluggish)
static const int   PWM_MIN = 30;   // running offset (fit 27; was 18)
static const int   PWM_SLEW = 30;  // max PWM change per 10 ms
static const uint16_t VBAT_LOW_MV = 10200;   // 3S: 3.4 V/cell under load
// 8 Dec 2026: the A0 divider reads high - page 14.5 V while a good meter read 11.4 V on the pack (x 0.786).
// Probably R1 / R2 are not exactly 20k / 10k on the deck. Re-measure: VBAT_CAL = meter volts / page volts * old VBAT_CAL.
static const float VBAT_CAL = 0.786f;

// ----------------------------------------------------------------- state
// v4.6b (8 Dec 2026): the claw servos are driven by Timer5 HARDWARE PWM (D46 = OC5A lift, D45 = OC5B grip), not
// the Servo library. The library makes each pulse in an interrupt, and the encoder / colour-sensor interrupts
// (the TCS3200 output alone is up to ~40 000 edges/s on white) delayed it by a few microseconds -> the grip servo
// jittered, buzzed and twitched. Hardware PWM pulses are exact whatever the interrupts do.
// Same angle scale as before (Servo.attach(pin, 500, 2500)): pulse = 500 + deg * 2000 / 180 us.
void servoInit() {
  pinMode(PIN_SERVO_L, OUTPUT); pinMode(PIN_SERVO_R, OUTPUT);
  TCCR5A = _BV(COM5A1) | _BV(COM5B1) | _BV(WGM51);            // fast PWM, TOP = ICR5 (mode 14), A and B non-inverting
  TCCR5B = _BV(WGM53) | _BV(WGM52) | _BV(CS51);               // clk / 8 = 0.5 us per tick
  ICR5 = 39999;                                                // 20 ms = 50 Hz
}
// v4.6f: deg = SERVO_OFF (255) stops the pulses (pin held LOW): the servo goes limp and stops pulling current.
// A servo pushing against a stop pulls ~0.7 A; the team saw the Mega / S3 reset when one was stuck (9 Dec 2026).
void servoWrite(uint8_t pin, uint8_t deg) {
  uint8_t com = (pin == 46) ? _BV(COM5A1) : _BV(COM5B1);
  if (deg == SERVO_OFF) { TCCR5A &= ~com; digitalWrite(pin, LOW); return; }
  uint16_t ticks = (uint16_t)((500UL + (uint32_t)(deg > 180 ? 180 : deg) * 2000UL / 180UL) * 2UL);
  if (pin == 46) OCR5A = ticks; else if (pin == 45) OCR5B = ticks;
  TCCR5A |= com;
}
// claw servos only move inside the team's measured limits (pins.h, 9 Dec 2026): grip 0..50, lift 0..34, and the
// grip opens past 30 only with the lift at 11 or more (interlock, see pins.h). The lift wins: asking for the lift
// below 11 closes the grip to 30 first, then the lift goes down.
// v4.6f: the test bench can hold CTL_SERVO_FULL for a full 0..180 test (no limits, no interlock); SERVO_OFF = limp.
bool servoFull = false;
uint8_t gripOut = SERVO_OFF, liftOut = SERVO_OFF;   // what the servos get now
uint32_t gripLowMs = 0, liftHighMs = 0;             // since when the grip is <= 30 / the lift is >= 11
uint8_t clampU8(uint8_t a, uint8_t lo, uint8_t hi) { return a > hi ? hi : (a < lo ? lo : a); }

VL53L0X tof[8];
SSD1306AsciiWire oled;
volatile int32_t encL = 0, encR = 0;
volatile uint8_t encLState = 0, encRState = 0;
static const int8_t QDEC[16] = {0, +1, -1, 0, -1, 0, 0, +1, +1, 0, 0, -1, 0, -1, +1, 0};

// sonar: front only (PB4). usMm[1] (back) stays 2500 = "no echo" so the link protocol is unchanged.
volatile uint32_t usRise = 0;
volatile uint16_t usWidth = 0;
volatile uint8_t usDone = 0;
uint16_t usMm[2] = {2500, 2500};
uint32_t usT0 = 0;

// ToF
uint16_t tofMm[8] = {1200, 1200, 1200, 1200, 1200, 1200, 1200, 1200};
bool tofOk[8];
uint8_t tofIdx = 0;

// line
uint16_t lineUs[8];

// colour
volatile uint16_t tcsCntFloor = 0;
uint8_t lastPINB = 0;
uint16_t tcsFloor[4];                         // v4.5: floor sensor only (the front slot in telemetry is now diag[])
uint8_t tcsPhase = 0;
uint32_t tcsT0 = 0;
bool tcsCounting = false, tcsNew = false;

// gyro (L3G4200D, +-500 dps, 17.5 mdps/digit)
bool gyroOk = false;
float gyroBias = 0, yaw = 0, gz = 0;
uint32_t gyroT = 0;
const float GYRO_SCALE = 0.0175f * (PI / 180.0f);
const uint8_t GYRO_ADDR = 0x69;

// wheels
Command cmd = {0, 0, SERVO_OFF, SERVO_OFF, 0, 0};   // v4.6f: claw servos limp until the brain sends a command
void clawUpdate(uint32_t now) {
  uint8_t g = cmd.servoL, l = cmd.servoR;
  if (!servoFull) {
    if (g != SERVO_OFF) g = clampU8(g, GRIP_MIN_DEG, GRIP_MAX_DEG);
    if (l != SERVO_OFF) l = clampU8(l, LIFT_MIN_DEG, LIFT_MAX_DEG);
    bool liftClear = liftOut != SERVO_OFF && liftOut >= LIFT_CLEAR_DEG && now - liftHighMs >= CLAW_SETTLE_MS;
    if (g != SERVO_OFF && g > GRIP_LOW_MAX_DEG && (l == SERVO_OFF || l < LIFT_CLEAR_DEG || !liftClear)) g = GRIP_LOW_MAX_DEG;
    bool gripNarrow = gripOut == SERVO_OFF || (gripOut <= GRIP_LOW_MAX_DEG && now - gripLowMs >= CLAW_SETTLE_MS);
    if (l != SERVO_OFF && l < LIFT_CLEAR_DEG && !gripNarrow) l = LIFT_CLEAR_DEG;   // wait for the jaws to close
  }
  bool wasNarrow = gripOut != SERVO_OFF && gripOut <= GRIP_LOW_MAX_DEG, isNarrow = g != SERVO_OFF && g <= GRIP_LOW_MAX_DEG;
  bool wasHigh = liftOut != SERVO_OFF && liftOut >= LIFT_CLEAR_DEG, isHigh = l != SERVO_OFF && l >= LIFT_CLEAR_DEG;
  if (isNarrow && !wasNarrow) gripLowMs = now;
  if (isHigh && !wasHigh) liftHighMs = now;
  gripOut = g; liftOut = l;
  servoWrite(PIN_SERVO_L, gripOut);
  servoWrite(PIN_SERVO_R, liftOut);
}
uint32_t lastCmdMs = 0;
uint8_t lastCtl = 0;
int32_t pL = 0, pR = 0;
float iL = 0, iR = 0, vMeasL = 0, vMeasR = 0;
int pwmL = 0, pwmR = 0;
uint32_t pidT = 0;
// v4.6 run-away guard: a wheel driven hard one way that turns the other way (wrong direction bits) is stopped
uint8_t runCntL = 0, runCntR = 0;
bool runawayL = false, runawayR = false, rawNow = false;
uint16_t curL = 0, curR = 0;                   // motor current, mA (VNH5019 CS: 0.14 V/A)

// misc
uint16_t vbat = 8000;
uint8_t keys = 0, seq = 0;
uint32_t lowBatSince = 0, teleT = 0;
char oledText[2][22];
// v4.6g (9 Dec 2026): one bit per OLED row to redraw. Redrawing all 4 rows took ~55 ms of I2C and blocked the speed
// loop every 500 ms -> both wheels jolted (speed-step test) and the robot wobbled. Now at most ONE row per 20 ms pass,
// and only rows whose text or battery value really changed.
uint8_t oledDirty = 0x0F;

// ================================================================ interrupts
void isrEncL() {
  encLState = ((encLState << 2) | ((PINE >> 4) & 0x03)) & 0x0F;   // D2 = PE4, D3 = PE5
  encL += QDEC[encLState];
}
void isrEncR() {
  encRState = ((encRState << 2) | ((PIND >> 2) & 0x03)) & 0x0F;   // D19 (B) = PD2 = bit 0, D18 (A) = PD3 = bit 1
  encR += QDEC[encRState];
}

ISR(PCINT0_vect) {                 // PB3: floor TCS output, PB4: front sonar echo
  uint8_t now = PINB;
  uint8_t ch = now ^ lastPINB;
  lastPINB = now;
  if ((ch & _BV(3)) && (now & _BV(3))) tcsCntFloor++;
  if (ch & _BV(4)) {
    uint32_t t = micros();
    if (now & _BV(4)) usRise = t;
    else { uint32_t w = t - usRise; usWidth = (uint16_t)(w > 60000UL ? 60000UL : w); usDone = 1; }
  }
}

// ================================================================ helpers
// VNH5019: Timer3 (D5) and Timer4 (D6) in phase-correct PWM with TOP = ICR -> 16 MHz / (2 * 408) = 19.6 kHz.
static const uint16_t PWM_TOP = 408;
void pwmInit() {
  TCCR3A = _BV(COM3A1) | _BV(WGM31); TCCR3B = _BV(WGM33) | _BV(CS30); ICR3 = PWM_TOP; OCR3A = 0;   // D5 only
  TCCR4A = _BV(COM4A1) | _BV(WGM41); TCCR4B = _BV(WGM43) | _BV(CS40); ICR4 = PWM_TOP; OCR4A = 0;   // D6 only
}
// logical (robot) left / right encoder counts, after the swap and the signs
void encLogical(int32_t &l, int32_t &r) {
  noInterrupts(); int32_t a = encL, b = encR; interrupts();
  if (swapLR) { int32_t t = a; a = b; b = t; }
  l = a * ENC_L_SIGN; r = b * ENC_R_SIGN;
}

void motorWrite(uint8_t side, int pwm) {
  // side 0 = left, 1 = right. INA 1 / INB 0 = forward, 0 / 1 = reverse, 0 / 0 = brake to GND (PWM off).
  pwm = constrain(pwm, -PWM_MAX, PWM_MAX);
  uint16_t d = (uint16_t)((uint32_t)abs(pwm) * PWM_TOP / 255);
  digitalWrite(side ? PIN_MR_INA : PIN_ML_INA, pwm > 0 ? HIGH : LOW);
  digitalWrite(side ? PIN_MR_INB : PIN_ML_INB, pwm < 0 ? HIGH : LOW);
  if (side) OCR4A = d; else OCR3A = d;
}
void applyDir(uint8_t b) {
  dirBits = b & 0x3F;
  swapLR = (b & DIR_SWAP) != 0;
  gyroSign = (b & DIR_GYRO) ? -1.0f : 1.0f;
  MOT_L_SIGN = (b & DIR_MOT_L) ? -1 : 1; MOT_R_SIGN = (b & DIR_MOT_R) ? -1 : 1;
  ENC_L_SIGN = (b & DIR_ENC_L) ? -1 : 1; ENC_R_SIGN = (b & DIR_ENC_R) ? -1 : 1;
  encLogical(pL, pR);                         // no speed jump
  iL = iR = 0; vMeasL = vMeasR = 0;
}

void i2cWrite(uint8_t addr, uint8_t reg, uint8_t v) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.write(v); Wire.endTransmission();
}
int16_t readGyroZ() {
  Wire.beginTransmission(GYRO_ADDR);
  Wire.write(0x2C | 0x80);                  // OUT_Z_L with auto-increment
  if (Wire.endTransmission(false) != 0) return 0;
  if (Wire.requestFrom(GYRO_ADDR, (uint8_t)2) != 2) return 0;
  uint8_t lo = Wire.read(), hi = Wire.read();
  return (int16_t)((hi << 8) | lo);
}
void gyroCalibrate() {
  long s = 0;
  for (int i = 0; i < 300; i++) { s += readGyroZ(); delay(5); }
  gyroBias = s / 300.0f;
}
void gyroInit() {
  Wire.beginTransmission(GYRO_ADDR);
  gyroOk = (Wire.endTransmission() == 0);
  if (!gyroOk) return;
  i2cWrite(GYRO_ADDR, 0x20, 0x6F);   // CTRL_REG1: ODR 200 Hz, BW 50 Hz, normal mode, X Y Z on
  i2cWrite(GYRO_ADDR, 0x23, 0x10);   // CTRL_REG4: +-500 dps
  delay(100);
  gyroCalibrate();
}

void tofInit() {
  for (uint8_t i = 0; i < 8; i++) { pinMode(PIN_XSHUT[i], OUTPUT); digitalWrite(PIN_XSHUT[i], LOW); }
  delay(10);
  for (uint8_t i = 0; i < 8; i++) {
    pinMode(PIN_XSHUT[i], INPUT);                 // release: the module pulls XSHUT up to 2.8 V
    delay(3);
    tof[i].setTimeout(40);
    tofOk[i] = tof[i].init();
    if (tofOk[i]) {
      tof[i].setAddress(0x30 + i);
      tof[i].setMeasurementTimingBudget(33000);   // ~30 Hz per sensor
      tof[i].startContinuous(0);
    }
  }
}
// One sensor per call: read it only if a new measurement is ready (never waits)
void tofPoll() {
  uint8_t i = tofIdx;
  tofIdx = (tofIdx + 1) & 7;
  if (!tofOk[i]) return;
  if ((tof[i].readReg(0x13) & 0x07) == 0) return;          // RESULT_INTERRUPT_STATUS: nothing new yet
  uint16_t mm = tof[i].readReg16Bit(0x14 + 10);            // RESULT_RANGE_STATUS + 10
  tof[i].writeReg(0x0B, 0x01);                             // SYSTEM_INTERRUPT_CLEAR
  if (mm >= 8190 || mm > 1200) mm = 1200;                  // out of range
  if (mm < 30) mm = 30;
  tofMm[i] = mm;
}

void qtrRead() {
  // RC sensors: charge the 8 lines, then time how long each takes to fall (longer = darker)
  digitalWrite(PIN_QTR_LEDON, HIGH);
  PORTA = 0xFF; DDRA = 0xFF;
  delayMicroseconds(10);
  DDRA = 0x00; PORTA = 0x00;
  uint32_t t0 = micros();
  uint8_t pending = 0xFF;
  for (uint8_t i = 0; i < 8; i++) lineUs[i] = 2500;
  while (pending) {
    uint32_t dt = micros() - t0;
    if (dt >= 2500) break;
    uint8_t low = ~PINA & pending;
    if (low) {
      for (uint8_t i = 0; i < 8; i++) if (low & (1 << i)) lineUs[i] = (uint16_t)dt;
      pending &= ~low;
    }
  }
}

void tcsSetFilter(uint8_t ph) {
  static const uint8_t S2[4] = {LOW, HIGH, LOW, HIGH};   // R G B C
  static const uint8_t S3[4] = {LOW, HIGH, HIGH, LOW};
  digitalWrite(PIN_TCS_S2, S2[ph]);
  digitalWrite(PIN_TCS_S3, S3[ph]);
}

void oledShow() {
  if (!oledDirty) return;
  uint8_t r = 0;
  while (!(oledDirty & (1 << r))) r++;                // the first row that changed, only that one this pass
  oledDirty &= ~(1 << r);
  oled.setCursor(0, r);
  if (r < 2) oled.print(oledText[r]);
  else if (r == 2) { oled.print(F("bat ")); oled.print(vbat / 1000.0f, 2); oled.print(F(" V ")); }
  else oled.print(F("1:GO 2:MAZE 3:S3 4:CAL"));
  oled.clearToEOL();
}

// ================================================================ link
uint8_t rxBuf[64];
uint8_t rxPos = 0, rxLen = 0, rxType = 0;
enum { RX_H1, RX_H2, RX_TYPE, RX_LEN, RX_DATA, RX_SUM } rxState = RX_H1;

void handleCommand(const Command &c) {
  cmd = c;
  lastCmdMs = millis();
  uint8_t rise = c.ctl & ~lastCtl;
  lastCtl = c.ctl;
  if (rise & CTL_ZERO_ODOM) {
    noInterrupts(); encL = encR = 0; interrupts();
    pL = pR = 0; yaw = 0;
  }
  if ((rise & CTL_GYRO_CAL) && gyroOk) gyroCalibrate();
}

void linkPoll() {
  while (Serial2.available()) {
    uint8_t b = Serial2.read();
    switch (rxState) {
      case RX_H1: if (b == 0xA5) rxState = RX_H2; break;
      case RX_H2: rxState = (b == 0x5A) ? RX_TYPE : RX_H1; break;
      case RX_TYPE: rxType = b; rxState = RX_LEN; break;
      case RX_LEN: rxLen = b; rxPos = 0; rxState = (b <= sizeof(rxBuf)) ? (b ? RX_DATA : RX_SUM) : RX_H1; break;
      case RX_DATA: rxBuf[rxPos++] = b; if (rxPos >= rxLen) rxState = RX_SUM; break;
      case RX_SUM: {
        uint8_t s = rxType + rxLen;
        for (uint8_t i = 0; i < rxLen; i++) s += rxBuf[i];
        if (s == b && rxType == PKT_COMMAND && rxLen == sizeof(Command)) {
          Command c; memcpy(&c, rxBuf, sizeof(c)); handleCommand(c);
        } else if (s == b && rxType == PKT_CONFIG && rxLen == sizeof(ConfigMsg)) {
          ConfigMsg c; memcpy(&c, rxBuf, sizeof(c));
          if (c.magic == CONFIG_MAGIC) {
            applyDir(c.dirBits);
            if (c.cpr >= 100 && c.cpr <= 20000) encCpr = c.cpr;
            if (c.save) {
              EEPROM.update(EEPROM_DIR_ADDR, CONFIG_MAGIC); EEPROM.update(EEPROM_DIR_ADDR + 1, dirBits); dirFromEeprom = true;
              if (c.cpr >= 100 && c.cpr <= 20000) { EEPROM.update(EEPROM_DIR_ADDR + 2, c.cpr & 0xFF); EEPROM.update(EEPROM_DIR_ADDR + 3, c.cpr >> 8); }
            }
            Serial.print(F("wheel direction bits 0x")); Serial.print(dirBits, HEX); Serial.println(c.save ? F(" saved") : F(" (not saved)"));
          }
        } else if (s == b && rxType == PKT_TEXT && rxLen == sizeof(TextMsg)) {
          for (uint8_t l = 0; l < 2; l++) {
            if (memcmp(oledText[l], rxBuf + 21 * l, 21) != 0) { memcpy(oledText[l], rxBuf + 21 * l, 21); oledDirty |= 1 << l; }
            oledText[l][21] = 0;
          }
        }
        rxState = RX_H1;
      } break;
    }
  }
}

uint8_t txBuf[128];
uint8_t txLen = 0, txPos = 0;
void txPump() {
  while (txPos < txLen && Serial2.availableForWrite() > 0) Serial2.write(txBuf[txPos++]);
}

void sendTelemetry() {
  if (txPos < txLen) return;               // previous frame still going out: skip this one
  Telemetry t;
  t.ms = millis();
  { int32_t l, r; encLogical(l, r); t.encL = l; t.encR = r; }
  t.yaw = yaw; t.gz = gz;
  for (uint8_t i = 0; i < 2; i++) t.us[i] = usMm[i];
  for (uint8_t i = 0; i < 8; i++) { t.tof[i] = tofMm[i]; t.line[i] = lineUs[i]; }
  for (uint8_t i = 0; i < 4; i++) t.tcsFloor[i] = tcsFloor[i];
  t.diag[0] = (dirBits & 0x0F) | (swapLR ? DIAG_SWAP : 0) | (gyroSign < 0 ? DIAG_GYROFLIP : 0) | (runawayL ? DIAG_RUNAWAY_L : 0) | (runawayR ? DIAG_RUNAWAY_R : 0) | (rawNow ? DIAG_RAW : 0) |
              (dirFromEeprom ? DIAG_EEPROM : 0) | ((uint16_t)BODY_FW_VERSION << 8);
  t.diag[1] = swapLR ? curR : curL; t.diag[2] = swapLR ? curL : curR;   // robot left / right
  t.diag[3] = (uint16_t)(uint8_t)(pwmL / 2 + 128) | ((uint16_t)(uint8_t)(pwmR / 2 + 128) << 8);
  t.vbat_mv = vbat;
  t.keys = keys;
  bool allTof = true;
  for (uint8_t i = 0; i < 8; i++) allTof &= tofOk[i];
  t.flags = (lowBatSince && millis() - lowBatSince > 2000 ? FLAG_LOWBAT : 0) | (gyroOk ? FLAG_GYRO_OK : 0) |
            (tcsNew ? FLAG_TCS_NEW : 0) | (allTof ? FLAG_TOF_OK : 0);
  tcsNew = false;
  t.seq = seq++;
  uint8_t n = sizeof(t);
  txBuf[0] = 0xA5; txBuf[1] = 0x5A; txBuf[2] = PKT_TELEMETRY; txBuf[3] = n;
  memcpy(txBuf + 4, &t, n);
  uint8_t s = PKT_TELEMETRY + n;
  for (uint8_t i = 0; i < n; i++) s += txBuf[4 + i];
  txBuf[4 + n] = s;
  txLen = n + 5; txPos = 0;
  txPump();
}

// ================================================================ setup / loop
void setup() {
  Serial.begin(115200);                       // USB debug
  Serial2.begin(LINK_BAUD);
  pinMode(PIN_ML_PWM, OUTPUT); pinMode(PIN_MR_PWM, OUTPUT);
  pinMode(PIN_ML_INA, OUTPUT); pinMode(PIN_ML_INB, OUTPUT); pinMode(PIN_MR_INA, OUTPUT); pinMode(PIN_MR_INB, OUTPUT);
  pwmInit();
  motorWrite(0, 0);
  motorWrite(1, 0);
  if (EEPROM.read(EEPROM_DIR_ADDR) == CONFIG_MAGIC) {
    applyDir(EEPROM.read(EEPROM_DIR_ADDR + 1)); dirFromEeprom = true;
    uint16_t c = EEPROM.read(EEPROM_DIR_ADDR + 2) | (EEPROM.read(EEPROM_DIR_ADDR + 3) << 8);
    if (c >= 100 && c <= 20000) encCpr = c;
  }
  else applyDir(DIR_BITS_DEFAULT);

  pinMode(PIN_ENC_L_A, INPUT_PULLUP); pinMode(PIN_ENC_L_B, INPUT_PULLUP);
  pinMode(PIN_ENC_R_A, INPUT_PULLUP); pinMode(PIN_ENC_R_B, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L_A), isrEncL, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L_B), isrEncL, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R_A), isrEncR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R_B), isrEncR, CHANGE);

  pinMode(PIN_US_F_TRIG, OUTPUT); digitalWrite(PIN_US_F_TRIG, LOW);
  pinMode(PIN_US_F_ECHO, INPUT);
  pinMode(PIN_TCS_S2, OUTPUT); pinMode(PIN_TCS_S3, OUTPUT);
  pinMode(PIN_TCS_FLOOR_OUT, INPUT);
  pinMode(PIN_TCS_FLOOR_LED, OUTPUT);
  pinMode(PIN_QTR_LEDON, OUTPUT);
  lastPINB = PINB;
  PCMSK0 = _BV(PCINT3) | _BV(PCINT4);         // floor TCS (D50) + front sonar echo (D10)
  PCICR |= _BV(PCIE0);

  for (uint8_t i = 0; i < 4; i++) pinMode(PIN_KEY[i], INPUT_PULLUP);
  pinMode(PIN_LED_BLUE, OUTPUT); pinMode(PIN_LED_GREEN, OUTPUT); pinMode(PIN_BUZZER, OUTPUT);
  servoInit();
  clawUpdate(millis());                       // both limp until the brain's first command

  Wire.begin();
  Wire.setClock(400000);
  Wire.setWireTimeout(3000, true);
  oled.begin(&Adafruit128x32, 0x3C);
  oled.setFont(System5x7);
  oled.clear();
  oled.println(F("GuardianBot v4.6"));
  oled.println(F("starting - keep still"));
  digitalWrite(PIN_LED_BLUE, HIGH); digitalWrite(PIN_LED_GREEN, HIGH);
  tofInit();
  gyroInit();                                   // robot still for ~1.5 s after power-on
  digitalWrite(PIN_LED_BLUE, LOW); digitalWrite(PIN_LED_GREEN, LOW);
  digitalWrite(PIN_BUZZER, HIGH); delay(60); digitalWrite(PIN_BUZZER, LOW);
  uint8_t nt = 0;
  for (uint8_t i = 0; i < 8; i++) nt += tofOk[i];
  snprintf(oledText[0], 22, "ToF %u/8 gyro %s", nt, gyroOk ? "ok" : "MISSING");
  snprintf(oledText[1], 22, "waiting for brain...");
  oledDirty = 0x0F;
  Serial.println(oledText[0]);
  Serial.print(F("wheel direction bits 0x")); Serial.print(dirBits, HEX);
  Serial.println(dirFromEeprom ? F(" (EEPROM, from the test bench)") : F(" (pins.h default)"));
  Serial.print(F("encoder counts per wheel turn ")); Serial.println(encCpr);
  pidT = gyroT = usT0 = tcsT0 = micros();
  teleT = millis();
}

// Run-away guard: target >= 40 mm/s, PWM >= 150 the same way, but the wheel turns > 60 mm/s the OTHER way for
// 0.3 s -> that motor is stopped until its target goes back to 0. That is what wrong direction bits look like.
void guard(float t, float v, int &out, uint8_t &cnt, bool &fault, float &integ, char side) {
  if (t == 0) { fault = false; cnt = 0; }
  if (fault) { out = 0; integ = 0; return; }
  bool wrong = fabs(t) >= 40 && abs(out) >= 150 && (out > 0) == (t > 0) && v * t < 0 && fabs(v) > 60;
  cnt = wrong ? cnt + 1 : 0;
  if (cnt > 30) {
    fault = true; out = 0; integ = 0;
    Serial.print(F("RUN-AWAY: ")); Serial.print(side);
    Serial.println(F(" wheel turned the wrong way - stopped. Run the test bench wheel direction check."));
  }
}

void wheelPid() {
  int32_t l, r; encLogical(l, r);
  const float dt = 0.010f;
  const float mmPerTick = PI * WHEEL_D_MM / encCpr;
  vMeasL = 0.6f * vMeasL + 0.4f * (l - pL) * mmPerTick / dt;
  vMeasR = 0.6f * vMeasR + 0.4f * (r - pR) * mmPerTick / dt;
  pL = l; pR = r;
  bool alive = millis() - lastCmdMs < 250;      // brain quiet -> targets 0 -> both motors brake
  float tL = alive ? cmd.vL : 0, tR = alive ? cmd.vR : 0;
  int outL, outR;
  rawNow = alive && (cmd.ctl & CTL_RAW_PWM);
  if (rawNow) {                                 // test bench: raw PWM, no speed loop, no run-away guard
    outL = constrain((int)cmd.vL, -PWM_MAX, PWM_MAX); outR = constrain((int)cmd.vR, -PWM_MAX, PWM_MAX);
    iL = iR = 0; runawayL = runawayR = false; runCntL = runCntR = 0;
  } else if (tL == 0 && tR == 0 && fabs(vMeasL) < 20 && fabs(vMeasR) < 20) {
    iL = iR = 0; outL = outR = 0;
  } else {
    float eL = tL - vMeasL, eR = tR - vMeasR;
    iL = constrain(iL + eL * dt, -40.0f, 40.0f);
    iR = constrain(iR + eR * dt, -40.0f, 40.0f);
    float uL = KFF * tL + KP * eL + KI * iL;
    float uR = KFF * tR + KP * eR + KI * iR;
    outL = (int)uL + (uL > 1 ? PWM_MIN : uL < -1 ? -PWM_MIN : 0);
    outR = (int)uR + (uR > 1 ? PWM_MIN : uR < -1 ? -PWM_MIN : 0);
  }
  if (!rawNow) {
    guard(tL, vMeasL, outL, runCntL, runawayL, iL, 'L');
    guard(tR, vMeasR, outR, runCntR, runawayR, iR, 'R');
  }
  pwmL = constrain(outL, pwmL - PWM_SLEW, pwmL + PWM_SLEW);
  pwmR = constrain(outR, pwmR - PWM_SLEW, pwmR + PWM_SLEW);
  if (runawayL) pwmL = 0;
  if (runawayR) pwmR = 0;
  if (!alive) pwmL = pwmR = 0;
  motorWrite(swapLR ? 1 : 0, pwmL * MOT_L_SIGN);    // robot-left wheel (on the VNH_R driver when swapped)
  motorWrite(swapLR ? 0 : 1, pwmR * MOT_R_SIGN);
}

void loop() {
  uint32_t nowUs = micros();
  uint32_t nowMs = millis();
  linkPoll();
  txPump();

  // ---- gyro 200 Hz
  if (gyroOk && nowUs - gyroT >= 5000) {
    float dt = (nowUs - gyroT) * 1e-6f;
    gyroT = nowUs;
    int16_t raw = readGyroZ();
    bool still = cmd.vL == 0 && cmd.vR == 0 && fabs(vMeasL) < 5 && fabs(vMeasR) < 5;
    if (still && fabs(raw - gyroBias) < 60) gyroBias += 0.002f * (raw - gyroBias);   // zero-velocity update
    // v4.6c: re-zero after 1 s standing still with a steady rate, however far off the bias is (8 Dec: the bias was
    // once 6 deg/s off - taken while the robot moved - and the slow update above never pulls in more than ~1 deg/s)
    static uint16_t zn = 0; static float zs = 0, zq = 0;
    if (still) {
      zs += raw; zq += (float)raw * raw;
      if (++zn >= 200) {
        float m = zs / zn, sd = sqrtf(fmaxf(0, zq / zn - m * m));
        if (sd < 40 && fabs(m - gyroBias) >= 25) {    // steady (< 0.7 deg/s noise) and more than 0.45 deg/s off
          Serial.print(F("gyro re-zeroed while still: bias ")); Serial.print(gyroBias); Serial.print(F(" -> ")); Serial.println(m);
          gyroBias = m;
        }
        zn = 0; zs = zq = 0;
      }
    } else { zn = 0; zs = zq = 0; }
    gz = gyroSign * (raw - gyroBias) * GYRO_SCALE;
    if (still && fabs(gz) < 0.01f) gz = 0;
    yaw += gz * dt;
  }

  // ---- wheels 100 Hz
  if (nowUs - pidT >= 10000) { pidT += 10000; wheelPid(); }

  // ---- ToF: one sensor per pass
  tofPoll();

  // ---- sonar: front only, one ping every 40 ms (25 Hz; echoes from the last ping die out first)
  if (nowUs - usT0 >= 40000) {
    if (usDone) { float mm = usWidth / 5.83f; usMm[0] = (uint16_t)(mm > 2500 ? 2500 : mm); usDone = 0; }
    else usMm[0] = 2500;
    usT0 = nowUs;
    digitalWrite(PIN_US_F_TRIG, HIGH); delayMicroseconds(10); digitalWrite(PIN_US_F_TRIG, LOW);
  }

  // ---- colour: 1 ms settle + 6 ms count per filter, both sensors at once
  if (!tcsCounting && nowUs - tcsT0 >= 1000) {
    noInterrupts(); tcsCntFloor = 0; interrupts();
    tcsCounting = true; tcsT0 = nowUs;
  } else if (tcsCounting && nowUs - tcsT0 >= 6000) {
    noInterrupts(); tcsFloor[tcsPhase] = tcsCntFloor; interrupts();
    tcsPhase = (tcsPhase + 1) & 3;
    if (tcsPhase == 0) tcsNew = true;
    tcsSetFilter(tcsPhase);
    tcsCounting = false; tcsT0 = nowUs;
  }

  // ---- telemetry 50 Hz (line array read just before sending)
  if (nowMs - teleT >= 20) {
    teleT += 20;
    qtrRead();
    vbat = (uint16_t)(analogRead(PIN_VBAT) * (5000.0f * 3.0f / 1023.0f) * VBAT_CAL);
    curL = (uint16_t)(analogRead(PIN_ML_CS) * 34.9f);      // 5000 mV / 1023 / 0.14 V per A
    curR = (uint16_t)(analogRead(PIN_MR_CS) * 34.9f);
    if (vbat > 5000 && vbat < VBAT_LOW_MV) { if (!lowBatSince) lowBatSince = nowMs; } else lowBatSince = 0;
    keys = 0;
    for (uint8_t i = 0; i < 4; i++) if (digitalRead(PIN_KEY[i]) == LOW) keys |= 1 << i;
    bool alive = nowMs - lastCmdMs < 250;
    digitalWrite(PIN_LED_BLUE, (cmd.out & OUT_LED_BLUE) ? HIGH : LOW);
    digitalWrite(PIN_LED_GREEN, (cmd.out & OUT_LED_GREEN) ? HIGH : LOW);
    digitalWrite(PIN_TCS_FLOOR_LED, (!alive || (cmd.out & OUT_TCS_FLOOR)) ? HIGH : LOW);
    bool lowBeep = lowBatSince && nowMs - lowBatSince > 2000 && (nowMs / 250) % 8 == 0;
    digitalWrite(PIN_BUZZER, ((cmd.out & OUT_BUZZER) && alive) || lowBeep ? HIGH : LOW);
    servoFull = alive && (cmd.ctl & CTL_SERVO_FULL);   // full range only while the test bench keeps asking
    clawUpdate(nowMs);
    sendTelemetry();
    static uint16_t shownBat = 0;                  // battery row only when it changed by 0.05 V or more
    if (abs((int)vbat - (int)shownBat) >= 50) { shownBat = vbat; oledDirty |= 0x04; }
    oledShow();
    if (!alive && nowMs % 1000 < 20) {             // 1 Hz USB status when no brain
      Serial.print(F("no brain | us ")); Serial.print(usMm[0]); Serial.print(' '); Serial.print(usMm[1]);
      Serial.print(F(" tof ")); for (uint8_t i = 0; i < 8; i++) { Serial.print(tofMm[i]); Serial.print(' '); }
      Serial.print(F("line ")); for (uint8_t i = 0; i < 8; i++) { Serial.print(lineUs[i]); Serial.print(' '); }
      Serial.print(F("enc ")); Serial.print(encL); Serial.print(' '); Serial.print(encR);
      Serial.print(F(" yaw ")); Serial.print(yaw * 57.3f); Serial.print(F(" keys ")); Serial.print(keys);
      Serial.print(F(" vbat ")); Serial.print(vbat);
      Serial.print(F(" motor mA ")); Serial.print(curL); Serial.print(' '); Serial.print(curR);
      Serial.print(F(" dir 0x")); Serial.println(dirBits, HEX);
    }
  }
}
