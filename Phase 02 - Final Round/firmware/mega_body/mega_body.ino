// =============================================================================
// GuardianBot v4.5 - Arduino Mega 2560 "body" firmware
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
//
// Libraries (Arduino Library Manager): "VL53L0X" by Pololu, "SSD1306Ascii" by Bill Greiman.
// Built in: Servo, Wire. Board: Arduino Mega 2560.
// =============================================================================
#include <Arduino.h>
#include <Servo.h>
#include <Wire.h>
#include <VL53L0X.h>
#include <SSD1306Ascii.h>
#include <SSD1306AsciiWire.h>
#include "pins.h"
#include "protocol.h"

// ----------------------------------------------------------------- tuning
// Encoder counts per WHEEL revolution = 7 pulses x 4 edges x gear ratio.
// v4.5: 12 V N20s. Measure: n20_tester_gui.py test 1 (or turn a wheel 10 times by hand, read "enc" on USB, / 10).
static const float ENC_CPR     = 2800.0f;     // <- put the measured value here (and in esp32s3_brain/config.h)
static const float WHEEL_D_MM  = 43.0f;
// The right motor is mounted mirrored, so its encoder turns the other way; isrEncR() reads A/B in swapped
// order (D18 = A is bit 1), which already undoes that. Both signs are +1 for motors wired as on the PCB deck
// (found by the Wokwi / simavr co-simulation: with -1 the right wheel ran away at full speed).
static const int8_t ENC_L_SIGN = +1, ENC_R_SIGN = +1;     // flip if a wheel counts backwards
static const int8_t MOT_L_SIGN = +1, MOT_R_SIGN = +1;     // flip if a wheel turns backwards
static const int   PWM_MAX = 255;  // v4.5: 12 V N20s on 3S (12.6 V full): full PWM allowed
static const float KFF = 0.33f;    // PWM per (mm/s). v4.5: re-measure with the N20 tester (KFF in "Compare motors")
static const float KP  = 0.60f;    // PWM per (mm/s) error
static const float KI  = 6.0f;     // PWM per (mm/s * s)
static const int   PWM_MIN = 18;   // static friction compensation (v4.5: re-measure, tester's dead zone)
static const int   PWM_SLEW = 30;  // max PWM change per 10 ms
static const uint16_t VBAT_LOW_MV = 10200;   // 3S: 3.4 V/cell under load

// ----------------------------------------------------------------- state
Servo servoL, servoR;
// claw servos only move inside the team's measured limits (pins.h): grip 0..35, lift 0..20
uint8_t gripDeg(uint8_t a) { return a > GRIP_MAX_DEG ? GRIP_MAX_DEG : (a < GRIP_MIN_DEG ? GRIP_MIN_DEG : a); }
uint8_t liftDeg(uint8_t a) { return a > LIFT_MAX_DEG ? LIFT_MAX_DEG : (a < LIFT_MIN_DEG ? LIFT_MIN_DEG : a); }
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
uint16_t tcsFloor[4], tcsFront[4] = {0, 0, 0, 0};   // v4.5: no front sensor, sent as zeros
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
Command cmd = {0, 0, 90, 90, 0, 0};
uint32_t lastCmdMs = 0;
uint8_t lastCtl = 0;
int32_t pL = 0, pR = 0;
float iL = 0, iR = 0, vMeasL = 0, vMeasR = 0;
int pwmL = 0, pwmR = 0;
uint32_t pidT = 0;

// misc
uint16_t vbat = 8000;
uint8_t keys = 0, seq = 0;
uint32_t lowBatSince = 0, teleT = 0;
char oledText[2][22];
bool oledDirty = true;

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
void motorWrite(uint8_t side, int pwm) {
  // side 0 = left, 1 = right. INA 1 / INB 0 = forward, 0 / 1 = reverse, 0 / 0 = brake to GND (PWM off).
  pwm = constrain(pwm, -PWM_MAX, PWM_MAX);
  uint16_t d = (uint16_t)((uint32_t)abs(pwm) * PWM_TOP / 255);
  digitalWrite(side ? PIN_MR_INA : PIN_ML_INA, pwm > 0 ? HIGH : LOW);
  digitalWrite(side ? PIN_MR_INB : PIN_ML_INB, pwm < 0 ? HIGH : LOW);
  if (side) OCR4A = d; else OCR3A = d;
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
  oledDirty = false;
  oled.setCursor(0, 0); oled.print(oledText[0]); oled.clearToEOL();
  oled.setCursor(0, 1); oled.print(oledText[1]); oled.clearToEOL();
  oled.setCursor(0, 2); oled.print(F("bat ")); oled.print(vbat / 1000.0f, 2); oled.print(F(" V ")); oled.clearToEOL();
  oled.setCursor(0, 3); oled.print(F("1:GO 2:MAZE 3:S3 4:CAL")); oled.clearToEOL();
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
        } else if (s == b && rxType == PKT_TEXT && rxLen == sizeof(TextMsg)) {
          for (uint8_t l = 0; l < 2; l++) { memcpy(oledText[l], rxBuf + 21 * l, 21); oledText[l][21] = 0; }
          oledDirty = true;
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
  noInterrupts(); t.encL = encL * ENC_L_SIGN; t.encR = encR * ENC_R_SIGN; interrupts();
  t.yaw = yaw; t.gz = gz;
  for (uint8_t i = 0; i < 2; i++) t.us[i] = usMm[i];
  for (uint8_t i = 0; i < 8; i++) { t.tof[i] = tofMm[i]; t.line[i] = lineUs[i]; }
  for (uint8_t i = 0; i < 4; i++) { t.tcsFloor[i] = tcsFloor[i]; t.tcsFront[i] = tcsFront[i]; }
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
  servoL.attach(PIN_SERVO_L, 500, 2500);
  servoR.attach(PIN_SERVO_R, 500, 2500);
  servoL.write(gripDeg(cmd.servoL)); servoR.write(liftDeg(cmd.servoR));

  Wire.begin();
  Wire.setClock(400000);
  Wire.setWireTimeout(3000, true);
  oled.begin(&Adafruit128x32, 0x3C);
  oled.setFont(System5x7);
  oled.clear();
  oled.println(F("GuardianBot v4.5"));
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
  oledDirty = true;
  Serial.println(oledText[0]);
  pidT = gyroT = usT0 = tcsT0 = micros();
  teleT = millis();
}

void wheelPid() {
  noInterrupts(); int32_t l = encL * ENC_L_SIGN, r = encR * ENC_R_SIGN; interrupts();
  const float dt = 0.010f;
  const float mmPerTick = PI * WHEEL_D_MM / ENC_CPR;
  vMeasL = 0.6f * vMeasL + 0.4f * (l - pL) * mmPerTick / dt;
  vMeasR = 0.6f * vMeasR + 0.4f * (r - pR) * mmPerTick / dt;
  pL = l; pR = r;
  bool alive = millis() - lastCmdMs < 250;      // brain quiet -> targets 0 -> both motors brake
  float tL = alive ? cmd.vL : 0, tR = alive ? cmd.vR : 0;
  int outL, outR;
  if (tL == 0 && tR == 0 && fabs(vMeasL) < 20 && fabs(vMeasR) < 20) {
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
  pwmL = constrain(outL, pwmL - PWM_SLEW, pwmL + PWM_SLEW);
  pwmR = constrain(outR, pwmR - PWM_SLEW, pwmR + PWM_SLEW);
  if (!alive) pwmL = pwmR = 0;
  motorWrite(0, pwmL * MOT_L_SIGN);
  motorWrite(1, pwmR * MOT_R_SIGN);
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
    gz = (raw - gyroBias) * GYRO_SCALE;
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
    vbat = (uint16_t)(analogRead(PIN_VBAT) * (5000.0f * 3.0f / 1023.0f));
    if (vbat > 5000 && vbat < VBAT_LOW_MV) { if (!lowBatSince) lowBatSince = nowMs; } else lowBatSince = 0;
    keys = 0;
    for (uint8_t i = 0; i < 4; i++) if (digitalRead(PIN_KEY[i]) == LOW) keys |= 1 << i;
    bool alive = nowMs - lastCmdMs < 250;
    digitalWrite(PIN_LED_BLUE, (cmd.out & OUT_LED_BLUE) ? HIGH : LOW);
    digitalWrite(PIN_LED_GREEN, (cmd.out & OUT_LED_GREEN) ? HIGH : LOW);
    digitalWrite(PIN_TCS_FLOOR_LED, (!alive || (cmd.out & OUT_TCS_FLOOR)) ? HIGH : LOW);
    bool lowBeep = lowBatSince && nowMs - lowBatSince > 2000 && (nowMs / 250) % 8 == 0;
    digitalWrite(PIN_BUZZER, ((cmd.out & OUT_BUZZER) && alive) || lowBeep ? HIGH : LOW);
    servoL.write(gripDeg(cmd.servoL));
    servoR.write(liftDeg(cmd.servoR));
    sendTelemetry();
    if (nowMs % 500 < 20) oledDirty = true;        // refresh the battery line twice a second
    oledShow();
    if (!alive && nowMs % 1000 < 20) {             // 1 Hz USB status when no brain
      Serial.print(F("no brain | us ")); Serial.print(usMm[0]); Serial.print(' '); Serial.print(usMm[1]);
      Serial.print(F(" tof ")); for (uint8_t i = 0; i < 8; i++) { Serial.print(tofMm[i]); Serial.print(' '); }
      Serial.print(F("line ")); for (uint8_t i = 0; i < 8; i++) { Serial.print(lineUs[i]); Serial.print(' '); }
      Serial.print(F("enc ")); Serial.print(encL); Serial.print(' '); Serial.print(encR);
      Serial.print(F(" yaw ")); Serial.print(yaw * 57.3f); Serial.print(F(" keys ")); Serial.print(keys);
      Serial.print(F(" vbat ")); Serial.print(vbat);
      Serial.print(F(" motor mA ")); Serial.print((int)(analogRead(PIN_ML_CS) * 34.9f));      // 5000 / 1023 / 0.14
      Serial.print(' '); Serial.println((int)(analogRead(PIN_MR_CS) * 34.9f));
    }
  }
}
