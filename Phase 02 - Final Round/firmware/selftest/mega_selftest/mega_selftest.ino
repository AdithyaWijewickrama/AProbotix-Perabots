// =============================================================================
// GuardianBot v4.5 - Arduino Mega SELF-TEST (one part at a time, from the Serial Monitor)
//
// Same pins as the real firmware (pins.h is an identical copy of firmware/mega_body/pins.h).
// Serial Monitor: 115200 baud, line ending "Newline". Type a test number + Enter; any key + Enter stops a test.
// Guide: docs/GuardianBot_v4.5_test_guide.md (section 2)
// Libraries (Library Manager): "VL53L0X" by Pololu, "SSD1306Ascii" by Bill Greiman. Board: Arduino Mega 2560.
// =============================================================================
#include <Arduino.h>
#include <Servo.h>
#include <Wire.h>
#include <EEPROM.h>
#include <VL53L0X.h>
#include <SSD1306Ascii.h>
#include <SSD1306AsciiWire.h>
#include "pins.h"

// v4.6: wheel / gyro direction bits, same as mega_body (EEPROM from the test bench, else pins.h)
uint8_t dirBits = DIR_BITS_DEFAULT;
bool dirEeprom = false;
int8_t sgn(uint8_t bit) { return (dirBits & bit) ? -1 : 1; }

static const char *TOF_NAME[8] = {"front", "front-left", "front-right", "left-front",
                                  "left-rear", "right-front", "right-rear", "back"};
static const uint8_t GYRO_ADDR = 0x69;
static const float ENC_CPR = 613.0f;         // same as mega_body.ino (9 Dec 2026 calibration) (update both after test 8)
static const uint8_t SPARE_SERVO_PIN = 12;   // bench only: SG90 signal on D12 (on the robot: plug it into SV_L)

VL53L0X tof[8];
bool tofOk[8];
SSD1306AsciiWire oled;
Servo sv;
volatile int32_t encL = 0, encR = 0;
volatile uint8_t encLState = 0, encRState = 0;
static const int8_t QDEC[16] = {0, +1, -1, 0, -1, 0, 0, +1, +1, 0, 0, -1, 0, -1, +1, 0};

void isrEncL() { encLState = ((encLState << 2) | ((PINE >> 4) & 0x03)) & 0x0F; encL += QDEC[encLState]; }
void isrEncR() { encRState = ((encRState << 2) | ((PIND >> 2) & 0x03)) & 0x0F; encR += QDEC[encRState]; }

// ---------------------------------------------------------------- small helpers
bool stopRequested() {                       // any key in the Serial Monitor stops a running test
  if (Serial.available()) { while (Serial.available()) Serial.read(); return true; }
  return false;
}
void waitKey(const __FlashStringHelper *msg) {
  Serial.println(msg);
  while (!Serial.available()) {}
  delay(20);
  while (Serial.available()) Serial.read();
}
void pf(const __FlashStringHelper *label, bool ok) {
  Serial.print(label); Serial.println(ok ? F("  -> PASS") : F("  -> FAIL"));
}
bool i2cPresent(uint8_t a) { Wire.beginTransmission(a); return Wire.endTransmission() == 0; }
void i2cWrite(uint8_t addr, uint8_t reg, uint8_t v) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.write(v); Wire.endTransmission();
}
// VNH5019 (v4.5): INA 1 / INB 0 = forward, 0 / 1 = reverse, 0 / 0 = brake. PWM by analogWrite (490 / 980 Hz is
// fine for a bench test; the real firmware uses 19.6 kHz).
void motor(int pwm, uint8_t pwmPin, uint8_t ina, uint8_t inb) {
  digitalWrite(ina, pwm > 0 ? HIGH : LOW);
  digitalWrite(inb, pwm < 0 ? HIGH : LOW);
  analogWrite(pwmPin, abs(pwm));
}

// ---------------------------------------------------------------- 1. I2C scan
void testI2C() {
  Serial.println(F("\n[1] I2C scan (SDA D20, SCL D21)"));
  uint8_t n = 0;
  for (uint8_t a = 1; a < 127; a++) {
    if (!i2cPresent(a)) continue;
    n++;
    Serial.print(F("  0x")); if (a < 16) Serial.print('0'); Serial.print(a, HEX);
    if (a == 0x29) Serial.print(F("  VL53L0X (not yet re-addressed)"));
    else if (a >= 0x30 && a <= 0x37) { Serial.print(F("  VL53L0X ")); Serial.print(TOF_NAME[a - 0x30]); }
    else if (a == 0x3C || a == 0x3D) Serial.print(F("  OLED"));
    else if (a == 0x68 || a == 0x69) Serial.print(F("  gyro (GY-50 L3G4200D = 0x69)"));
    Serial.println();
  }
  Serial.print(F("  devices found: ")); Serial.println(n);
  pf(F("  at least one device answers"), n > 0);
  if (n == 0) Serial.println(F("  -> check SDA/SCL not swapped, module VCC/GND, and the Mega GND = module GND"));
}

// ---------------------------------------------------------------- 2. ToF
void testToF() {
  Serial.println(F("\n[2] VL53L0X time-of-flight. Each sensor is woken through its own XSHUT pin (D30..D37)."));
  Serial.println(F("    A single sensor with NO XSHUT wire shows up as 'front' (it never sleeps)."));
  for (uint8_t i = 0; i < 8; i++) { pinMode(PIN_XSHUT[i], OUTPUT); digitalWrite(PIN_XSHUT[i], LOW); }
  delay(10);
  uint8_t found = 0;
  for (uint8_t i = 0; i < 8; i++) {
    pinMode(PIN_XSHUT[i], INPUT);            // release: the module pulls XSHUT up itself
    delay(3);
    tof[i].setTimeout(60);
    tofOk[i] = tof[i].init();
    if (tofOk[i]) {
      tof[i].setAddress(0x30 + i);
      tof[i].setMeasurementTimingBudget(33000);
      tof[i].startContinuous(0);
      found++;
    }
    Serial.print(F("  ")); Serial.print(i); Serial.print(' '); Serial.print(TOF_NAME[i]);
    Serial.print(F(" (XSHUT D")); Serial.print(PIN_XSHUT[i]); Serial.print(F("): "));
    Serial.println(tofOk[i] ? F("found") : F("-"));
  }
  Serial.print(F("  sensors found: ")); Serial.println(found);
  if (!found) Serial.println(F("  (a sensor without an XSHUT wire keeps its new address: unplug the Mega's USB to reset it)"));
  if (!found) { pf(F("  any VL53L0X"), false); return; }
  Serial.println(F("  Live distances in mm (hold a card at 100 mm and at 300 mm). Any key = stop."));
  uint16_t mn[8], mx[8];
  for (uint8_t i = 0; i < 8; i++) { mn[i] = 9999; mx[i] = 0; }
  while (!stopRequested()) {
    for (uint8_t i = 0; i < 8; i++) {
      if (!tofOk[i]) continue;
      uint16_t mm = tof[i].readRangeContinuousMillimeters();
      bool bad = tof[i].timeoutOccurred() || mm >= 8190;
      Serial.print(TOF_NAME[i]); Serial.print('='); Serial.print(bad ? 0 : mm); Serial.print(F("  "));
      if (!bad) { mn[i] = min(mn[i], mm); mx[i] = max(mx[i], mm); }
    }
    Serial.println();
    delay(150);
  }
  for (uint8_t i = 0; i < 8; i++) {
    if (!tofOk[i]) continue;
    Serial.print(F("  ")); Serial.print(TOF_NAME[i]); Serial.print(F(": min ")); Serial.print(mn[i]);
    Serial.print(F(" max ")); Serial.print(mx[i]);
    pf(F("  (readings changed by > 100 mm)"), mx[i] > mn[i] + 100 && mn[i] < 8190);
  }
}

// ---------------------------------------------------------------- 3. gyro
int16_t gyroZ() {
  Wire.beginTransmission(GYRO_ADDR); Wire.write(0x2C | 0x80);
  if (Wire.endTransmission(false) != 0) return 0;
  if (Wire.requestFrom(GYRO_ADDR, (uint8_t)2) != 2) return 0;
  uint8_t lo = Wire.read(), hi = Wire.read();
  return (int16_t)((hi << 8) | lo);
}
void testGyro() {
  Serial.println(F("\n[3] Gyro GY-50 (L3G4200D, 0x69)"));
  if (!i2cPresent(GYRO_ADDR)) {
    pf(F("  gyro answers at 0x69"), false);
    if (i2cPresent(0x68)) Serial.println(F("  -> found 0x68: tie the GY-50's SDO pin to VCC (the firmware uses 0x69)"));
    return;
  }
  i2cWrite(GYRO_ADDR, 0x20, 0x6F);           // 200 Hz, XYZ on
  i2cWrite(GYRO_ADDR, 0x23, 0x10);           // +-500 dps
  delay(100);
  Serial.println(F("  Keep it STILL for 2 s..."));
  float s = 0, s2 = 0;
  for (int i = 0; i < 400; i++) { float v = gyroZ(); s += v; s2 += v * v; delay(5); }
  float bias = s / 400, sd = sqrt(max(0.0f, s2 / 400 - bias * bias));
  Serial.print(F("  bias ")); Serial.print(bias, 1); Serial.print(F(" digits, noise ")); Serial.print(sd, 1);
  Serial.println(F(" digits"));
  pf(F("  bias under 300 and noise under 15"), fabs(bias) < 300 && sd < 15);
  Serial.println(F("  Now turn it exactly 90 deg to the LEFT (anticlockwise from above), then press a key."));
  float yaw = 0; uint32_t t = micros();
  while (!Serial.available()) {
    if (micros() - t >= 5000) {
      float dt = (micros() - t) * 1e-6f; t = micros();
      yaw += ((dirBits & 0x20) ? -1 : 1) * (gyroZ() - bias) * 0.0175f * dt;   // 0x20: gyro upside down
    }
  }
  stopRequested();
  Serial.print(F("  turned ")); Serial.print(yaw, 1); Serial.println(F(" deg"));
  pf(F("  between 85 and 95 deg (sign + = left)"), yaw > 85 && yaw < 95);
}

// ---------------------------------------------------------------- 4. OLED
void testOLED() {
  Serial.println(F("\n[4] OLED 128 x 32 (0x3C)"));
  if (!i2cPresent(0x3C)) { pf(F("  OLED answers at 0x3C"), false); return; }
  oled.begin(&Adafruit128x32, 0x3C);
  oled.setFont(System5x7);
  oled.clear();
  oled.println(F("GuardianBot OLED test"));
  oled.println(F("line 2 ............."));
  oled.println(F("line 3 ............."));
  oled.print(F("line 4  count "));
  for (int i = 0; i < 20 && !stopRequested(); i++) { oled.setCursor(84, 3); oled.print(i); oled.clearToEOL(); delay(150); }
  Serial.println(F("  You must see 4 lines and a counting number. (Judge by eye: PASS if readable)"));
}

// ---------------------------------------------------------------- 5. sonar
uint16_t sonarMm(uint8_t trig, uint8_t echo) {
  digitalWrite(trig, LOW); delayMicroseconds(3);
  digitalWrite(trig, HIGH); delayMicroseconds(10); digitalWrite(trig, LOW);
  unsigned long w = pulseIn(echo, HIGH, 25000UL);
  return w ? (uint16_t)(w / 5.83f) : 0;
}
void testSonar() {
  Serial.println(F("\n[5] HC-SR04 front (TRIG D39, ECHO D10). 0 = no echo. (v4.5: no back sonar)"));
  Serial.println(F("    Put a box 200 mm in front of it. Any key = stop."));
  pinMode(PIN_US_F_TRIG, OUTPUT);
  pinMode(PIN_US_F_ECHO, INPUT);
  uint16_t okF = 0, n = 0;
  while (!stopRequested()) {
    uint16_t f = sonarMm(PIN_US_F_TRIG, PIN_US_F_ECHO); delay(60);
    n++; okF += f > 0;
    Serial.print(F("  front ")); Serial.print(f); Serial.println(F(" mm"));
    delay(150);
  }
  pf(F("  front sonar gave echoes"), okF > n / 2);
}

// ---------------------------------------------------------------- 6. QTR-8RC
void qtrRead(uint16_t *us) {
  digitalWrite(PIN_QTR_LEDON, HIGH);
  PORTA = 0xFF; DDRA = 0xFF; delayMicroseconds(10);
  DDRA = 0x00; PORTA = 0x00;
  uint32_t t0 = micros(); uint8_t pending = 0xFF;
  for (uint8_t i = 0; i < 8; i++) us[i] = 2500;
  while (pending) {
    uint32_t dt = micros() - t0;
    if (dt >= 2500) break;
    uint8_t low = ~PINA & pending;
    if (low) { for (uint8_t i = 0; i < 8; i++) if (low & (1 << i)) us[i] = dt; pending &= ~low; }
  }
}
void testQTR() {
  Serial.println(F("\n[6] QTR-8RC (D22..D29, LEDON D38). Decay time in us: white short, black long."));
  Serial.println(F("    Hold it 3-5 mm over white paper, then slide a black line under it. Any key = stop."));
  pinMode(PIN_QTR_LEDON, OUTPUT);
  uint16_t mn[8], mx[8], us[8];
  for (uint8_t i = 0; i < 8; i++) { mn[i] = 9999; mx[i] = 0; }
  while (!stopRequested()) {
    qtrRead(us);
    Serial.print(F("  "));
    for (int8_t i = 7; i >= 0; i--) {        // print left -> right (sensor 1 = right-most)
      mn[i] = min(mn[i], us[i]); mx[i] = max(mx[i], us[i]);
      char b[7]; snprintf(b, sizeof(b), "%5u", us[i]); Serial.print(b);
    }
    Serial.println(F("   (left ... right)"));
    delay(200);
  }
  bool all = true;
  for (uint8_t i = 0; i < 8; i++) {
    bool ok = mn[i] < 800 && mx[i] > 1500;
    all &= ok;
    Serial.print(F("  sensor ")); Serial.print(i + 1); Serial.print(F(": white ")); Serial.print(mn[i]);
    Serial.print(F(" black ")); Serial.print(mx[i]); Serial.println(ok ? F("  ok") : F("  CHECK"));
  }
  pf(F("  every sensor saw white (< 800) and black (> 1500)"), all);
}

// ---------------------------------------------------------------- 7. TCS3200
uint16_t countEdges(uint8_t mask, uint16_t ms) {   // rising edges on PINB bit 'mask' in ms milliseconds
  uint16_t n = 0; uint8_t last = PINB & mask;
  uint32_t t0 = micros(), w = ms * 1000UL;
  while ((uint32_t)(micros() - t0) < w) {
    uint8_t now = PINB & mask;
    if (now && !last) n++;
    last = now;
  }
  return n;
}
void tcsRead(uint16_t *fl, uint16_t *fr) {
  static const uint8_t S2[4] = {LOW, HIGH, LOW, HIGH}, S3[4] = {LOW, HIGH, HIGH, LOW};   // R G B Clear
  for (uint8_t p = 0; p < 4; p++) {
    digitalWrite(PIN_TCS_S2, S2[p]); digitalWrite(PIN_TCS_S3, S3[p]); delay(2);
    fl[p] = countEdges(_BV(3), 6);     // floor OUT = D50 = PB3
    fr[p] = 0;                         // v4.5: no front sensor
  }
}
void testTCS() {
  Serial.println(F("\n[7] TCS3200 floor (OUT D50, LED D43); S2 D41, S3 D42. (v4.5: no front sensor)"));
  Serial.println(F("    Counts per 6 ms. Hold white, red, green and blue paper 8 mm from the lens. Any key = stop."));
  pinMode(PIN_TCS_S2, OUTPUT); pinMode(PIN_TCS_S3, OUTPUT);
  pinMode(PIN_TCS_FLOOR_OUT, INPUT);
  pinMode(PIN_TCS_FLOOR_LED, OUTPUT);
  digitalWrite(PIN_TCS_FLOOR_LED, HIGH);
  uint16_t fl[4], fr[4], mxF = 0;
  while (!stopRequested()) {
    tcsRead(fl, fr);
    mxF = max(mxF, fl[3]);
    char b[64];
    snprintf(b, sizeof(b), "  floor R%4u G%4u B%4u C%4u %s",
             fl[0], fl[1], fl[2], fl[3], fl[0] > fl[1] && fl[0] > fl[2] ? "red?  " : fl[1] > fl[0] && fl[1] > fl[2] ? "green?" : "");
    Serial.println(b);
    delay(250);
  }
  digitalWrite(PIN_TCS_FLOOR_LED, LOW);
  pf(F("  floor sensor counts (clear > 50 on white)"), mxF > 50);
  Serial.println(F("  Also check by eye: red paper -> R biggest, green -> G biggest, blue -> B biggest."));
}

// ---------------------------------------------------------------- 8. encoders
void encAttach() {
  pinMode(PIN_ENC_L_A, INPUT_PULLUP); pinMode(PIN_ENC_L_B, INPUT_PULLUP);
  pinMode(PIN_ENC_R_A, INPUT_PULLUP); pinMode(PIN_ENC_R_B, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L_A), isrEncL, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L_B), isrEncL, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R_A), isrEncR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R_B), isrEncR, CHANGE);
}
// v4.6: same wheel direction bits as mega_body (EEPROM from the test bench, else DIR_BITS_DEFAULT in pins.h)
// physical encoders: with DIR_SWAP (0x10) the plug called "left" is on the right wheel, so its sign bit is the right one
void encRead(int32_t &l, int32_t &r) { noInterrupts(); l = encL; r = encR; interrupts(); bool sw = dirBits & 0x10; l *= sgn(sw ? 0x08 : 0x04); r *= sgn(sw ? 0x04 : 0x08); }
void testEncoders() {
  Serial.println(F("\n[8] Encoders: left D2/D3, right D18/D19 (encoder VCC = 5 V)."));
  Serial.println(F("    Mark each tyre, turn each wheel 10 full turns FORWARD by hand (as if the robot drives"));
  Serial.println(F("    forward), then press a key."));
  noInterrupts(); encL = encR = 0; interrupts();
  uint32_t t = millis();
  while (!Serial.available()) {
    if (millis() - t > 500) { t = millis(); int32_t l, r; encRead(l, r);
      Serial.print(F("  left ")); Serial.print(l); Serial.print(F("   right ")); Serial.println(r); }
  }
  stopRequested();
  int32_t l, r; encRead(l, r);
  Serial.print(F("  counts per wheel turn: left ")); Serial.print(l / 10.0f, 0);
  Serial.print(F("  right ")); Serial.println(r / 10.0f, 0);
  pf(F("  both count UP when turned forward, within 10 % of each other"), l > 0 && r > 0 && fabs(l - r) < 0.1f * l);
  if (l < 0 || r < 0) Serial.println(F("  -> a wheel counts down: run the test bench 'Wheel direction' check (or swap its A / B wires)"));
  Serial.print(F("  -> if this differs from ")); Serial.print(ENC_CPR, 0);
  Serial.println(F(" by more than 2 %, put the new number in ENC_CPR (mega_body.ino and config.h)."));
}

// ---------------------------------------------------------------- 9. motors
void testMotors() {
  Serial.println(F("\n[9] Motors through 2 x VNH5019: left PWM D5 INA D7 INB D8, right PWM D6 INA D4 INB D40."));
  Serial.println(F("    VNH VIN = 3S through the fuse, VDD = 5 V, GND joined to the Mega. CS -> A3 / A4."));
  waitKey(F("    WHEELS IN THE AIR, battery ON. Press a key to start (each wheel: 2 s forward, 2 s back)."));
  pinMode(PIN_ML_PWM, OUTPUT); pinMode(PIN_MR_PWM, OUTPUT);
  pinMode(PIN_ML_INA, OUTPUT); pinMode(PIN_ML_INB, OUTPUT); pinMode(PIN_MR_INA, OUTPUT); pinMode(PIN_MR_INB, OUTPUT);
  struct { const __FlashStringHelper *name; uint8_t p, a, b, cs; bool left; } m[2] = {
    {F("left"), PIN_ML_PWM, PIN_ML_INA, PIN_ML_INB, PIN_ML_CS, true},
    {F("right"), PIN_MR_PWM, PIN_MR_INA, PIN_MR_INB, PIN_MR_CS, false}};
  bool okAll = true;
  for (uint8_t k = 0; k < 2; k++) {
    for (int dir = 1; dir >= -1; dir -= 2) {
      int32_t l0, r0, l1, r1; encRead(l0, r0);
      int ms = (m[k].left != ((dirBits & 0x10) != 0)) ? sgn(0x01) : sgn(0x02);   // motor direction bit (swap-aware)
      for (int p = 0; p <= 120; p += 10) { motor(ms * dir * p, m[k].p, m[k].a, m[k].b); delay(20); }
      delay(1500);
      int mA = (int)(analogRead(m[k].cs) * 34.9f);          // 0.14 V per A (rough at N20 currents)
      delay(200);
      motor(0, m[k].p, m[k].a, m[k].b); delay(300);
      encRead(l1, r1);
      int32_t d = m[k].left ? (l1 - l0) : (r1 - r0);
      bool ok = (dir > 0) ? d > 200 : d < -200;
      okAll &= ok;
      Serial.print(F("  ")); Serial.print(m[k].name); Serial.print(dir > 0 ? F(" forward: ") : F(" backward: "));
      Serial.print(d); Serial.print(F(" counts, CS ~")); Serial.print(mA); Serial.print(F(" mA"));
      Serial.println(ok ? F("  ok") : F("  WRONG"));
    }
  }
  pf(F("  both wheels turn both ways and their encoders agree"), okAll);
  if (!okAll) Serial.println(F("  -> wrong way: run the test bench 'Wheel direction' check (or swap the motor wires). Counts 0: encoder wires / 5 V."));
  Serial.println(F("  Also watch the wheel: 'forward' must turn it the way that drives the robot FORWARD."));
}

// ---------------------------------------------------------------- 10. servos
// each servo moves only inside its own range: claw grip 0..35, claw lift 0..20 (pins.h), tilt SG90 60..120
void sweep(uint8_t pin, const __FlashStringHelper *name, uint8_t lo, uint8_t hi, uint8_t rest) {
  Serial.print(F("  ")); Serial.print(name); Serial.print(F(" on D")); Serial.print(pin); Serial.print(F(": "));
  Serial.print(rest); Serial.print(F(" -> ")); Serial.print(lo); Serial.print(F(" -> ")); Serial.print(hi);
  Serial.print(F(" -> ")); Serial.print(rest); Serial.println(F(" deg"));
  sv.attach(pin, 500, 2500);
  const uint8_t a[4] = {rest, lo, hi, rest};
  for (uint8_t i = 0; i < 4; i++) { sv.write(a[i]); delay(900); }
  sv.detach();
}
void testServos() {
  Serial.println(F("\n[10] Servos. They need the 5.5 V servo supply (buck), NOT the Mega's USB 5 V."));
  waitKey(F("     Horns OFF the gripper arms the first time. Press a key."));
  sweep(PIN_SERVO_L, F("claw GRIP (30 open with the lift down, 0 closed)"), GRIP_MIN_DEG, GRIP_LOW_MAX_DEG, GRIP_MIN_DEG);   // 9 Dec: > 30 only with the lift up
  sweep(PIN_SERVO_R, F("claw LIFT (0 down, 34 max)"), LIFT_MIN_DEG, LIFT_MAX_DEG, LIFT_MIN_DEG);
  sweep(SPARE_SERVO_PIN, F("spare (SG90 tilt on the bench)"), 60, 120, 90);
  Serial.println(F("  Each servo must move smoothly to 3 positions, no buzzing at rest. (Judge by eye)"));
  Serial.println(F("  On the robot, test the SG90 by plugging it into SV_L for a moment."));
}

// ---------------------------------------------------------------- 11. keypad
void testKeys() {
  Serial.println(F("\n[11] Keypad K1..K4 = D47 D48 D49 D53 (COM to GND). Press each key. Any Serial key = stop."));
  for (uint8_t i = 0; i < 4; i++) pinMode(PIN_KEY[i], INPUT_PULLUP);
  uint8_t seen = 0, last = 0;
  while (!stopRequested()) {
    uint8_t k = 0;
    for (uint8_t i = 0; i < 4; i++) if (digitalRead(PIN_KEY[i]) == LOW) k |= 1 << i;
    if (k != last) {
      last = k; seen |= k;
      for (uint8_t i = 0; i < 4; i++) if (k & (1 << i)) { Serial.print(F("  K")); Serial.print(i + 1); Serial.println(F(" pressed")); }
    }
    if (seen == 0x0F) break;
    delay(20);
  }
  pf(F("  all four keys seen"), seen == 0x0F);
}

// ---------------------------------------------------------------- 12. LEDs + buzzer
void testOutputs() {
  Serial.println(F("\n[12] LEDs (blue A1, green A2) and buzzer (D9 through the BC547)."));
  pinMode(PIN_LED_BLUE, OUTPUT); pinMode(PIN_LED_GREEN, OUTPUT); pinMode(PIN_BUZZER, OUTPUT);
  for (uint8_t i = 0; i < 3; i++) {
    digitalWrite(PIN_LED_BLUE, HIGH); delay(300); digitalWrite(PIN_LED_BLUE, LOW);
    digitalWrite(PIN_LED_GREEN, HIGH); delay(300); digitalWrite(PIN_LED_GREEN, LOW);
    digitalWrite(PIN_BUZZER, HIGH); delay(150); digitalWrite(PIN_BUZZER, LOW); delay(250);
  }
  Serial.println(F("  You must see blue, green and hear a beep, three times. (Judge by eye/ear)"));
}

// ---------------------------------------------------------------- 13. battery
void testBattery() {
  Serial.println(F("\n[13] Battery voltage on A0 (20 k / 10 k divider = battery / 3)."));
  long s = 0;
  for (int i = 0; i < 32; i++) { s += analogRead(PIN_VBAT); delay(2); }
  float v = s / 32.0f * 5.0f * 3.0f / 1023.0f;
  Serial.print(F("  battery reads ")); Serial.print(v, 2); Serial.println(F(" V  (compare with your multimeter)"));
  pf(F("  between 9.0 and 12.8 V (3S)"), v > 9.0f && v < 12.8f);
  Serial.println(F("  If the meter differs by more than 0.1 V, note it: the Mega's 5 V may be a little off."));
}

// ---------------------------------------------------------------- 14. link echo (for the ESP32-S3 link test S5, or any 3.3 V UART echo)
void testLink() {
  Serial.println(F("\n[14] Link echo on Serial2 (TX2 D16 -> divider -> ESP RX, ESP TX -> shifter -> RX2 D17)."));
  Serial.println(F("     Run a link-test sender on the other board (for the S3 use test S5 with mega_body). Any key = stop."));
  Serial2.begin(57600);
  uint32_t n = 0, t = millis();
  while (!stopRequested()) {
    while (Serial2.available()) { Serial2.write(Serial2.read()); n++; }
    if (millis() - t > 1000) { t = millis(); Serial.print(F("  bytes echoed: ")); Serial.println(n); }
  }
  Serial2.end();
  pf(F("  bytes arrived from the ESP"), n > 0);
}

// ---------------------------------------------------------------- menu
void menu() {
  Serial.println(F("\n===== GuardianBot v4.6 Mega self-test ====="));
  Serial.println(F(" 1 I2C scan        2 ToF (VL53L0X)   3 gyro          4 OLED"));
  Serial.println(F(" 5 sonar (front)   6 QTR-8RC         7 colour (TCS)  8 encoders (by hand)"));
  Serial.println(F(" 9 motors          10 servos         11 keypad       12 LEDs + buzzer"));
  Serial.println(F(" 13 battery        14 link echo (S3 test)"));
  Serial.print(F("wheel direction bits 0x")); Serial.print(dirBits, HEX); Serial.println(dirEeprom ? F(" (EEPROM)") : F(" (pins.h default)"));
  if (dirBits & 0x10) Serial.println(F("LEFT/RIGHT SWAPPED: tests 8 and 9 name the plugs (VNH_L / ENC_L = the RIGHT wheel)."));
  Serial.println(F("Type a number + Enter:"));
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_ML_INA, OUTPUT); pinMode(PIN_ML_INB, OUTPUT); pinMode(PIN_MR_INA, OUTPUT); pinMode(PIN_MR_INB, OUTPUT);
  pinMode(PIN_ML_PWM, OUTPUT); pinMode(PIN_MR_PWM, OUTPUT);
  motor(0, PIN_ML_PWM, PIN_ML_INA, PIN_ML_INB); motor(0, PIN_MR_PWM, PIN_MR_INA, PIN_MR_INB);   // motors off unless test 9
  for (uint8_t i = 0; i < 8; i++) { pinMode(PIN_XSHUT[i], OUTPUT); digitalWrite(PIN_XSHUT[i], LOW); }
  Wire.begin();
  Wire.setClock(100000);                      // slow + safe for long bench wires
  Wire.setWireTimeout(3000, true);
  if (EEPROM.read(EEPROM_DIR_ADDR) == 0x5A) { dirBits = EEPROM.read(EEPROM_DIR_ADDR + 1) & 0x3F; dirEeprom = true; }
  encAttach();
  menu();
}

void loop() {
  if (!Serial.available()) return;
  int n = Serial.parseInt();
  while (Serial.available()) Serial.read();
  switch (n) {
    case 1: testI2C(); break;      case 2: testToF(); break;     case 3: testGyro(); break;
    case 4: testOLED(); break;     case 5: testSonar(); break;   case 6: testQTR(); break;
    case 7: testTCS(); break;      case 8: testEncoders(); break; case 9: testMotors(); break;
    case 10: testServos(); break;  case 11: testKeys(); break;   case 12: testOutputs(); break;
    case 13: testBattery(); break; case 14: testLink(); break;
    default: break;
  }
  menu();
}
