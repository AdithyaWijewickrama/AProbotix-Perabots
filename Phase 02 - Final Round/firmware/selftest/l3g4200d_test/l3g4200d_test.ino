// l3g4200d_test.ino - GuardianBot: test and calibrate the GY-50 (L3G4200D) gyro on its own.
//
// Board: Arduino Mega 2560 or Arduino Uno / Nano (pick the env in platformio.ini: l3g4200d_test = Mega, uno = Uno).
// Serial monitor: 115200 baud. Type a number + Enter. Press Enter again to stop a running test.
//
// Wiring (GY-50 -> board):          Mega    Uno / Nano
//   VCC -> 5V                         5V      5V     (the GY-50 has its own 3.3 V regulator and I2C pull-ups)
//   GND -> GND                        GND     GND
//   SDA                               D20     A4     (on the Uno also the pin marked SDA next to AREF)
//   SCL                               D21     A5     (on the Uno also the pin marked SCL next to AREF)
//   SDO -> leave open on most GY-50s (pulled up -> address 0x69). If the scan finds 0x68, wire SDO -> VCC.
//   CS, INT1, INT2 (DRDY) -> not connected
//
// Settings = the robot firmware (mega_body): 200 Hz output, 50 Hz bandwidth, +-500 dps, 17.5 mdps per count,
// address 0x69, yaw from the Z axis. Positive Z = turning LEFT (anticlockwise seen from above) with the chip UP.
//
// Menu
//   1  find the gyro (I2C scan, WHO_AM_I = 0xD3)
//   2  bias + noise, all 3 axes (keep it still, 5 s)
//   3  live rates in deg/s (X Y Z) + temperature
//   4  turn test: integrate Z while you turn it 90 deg left (anticlockwise), shows the angle live
//   5  SCALE calibration: turn it exactly N full turns (360 deg each), gives the scale factor
//   6  drift test: 60 s still, yaw drift in deg/min
//   7  built-in self-test (the chip moves its own sensor), PASS / FAIL
//   8  save the calibration to EEPROM      9  show the saved calibration      0  erase it
//
// What to copy into the robot (firmware/mega_body/mega_body.ino) after test 5:
//   const float GYRO_SCALE = <value printed> * (PI / 180.0f);
// The bias does not need copying: mega_body learns it at every power-on and whenever the wheels stand still.

#include <Wire.h>
#include <EEPROM.h>

// ---------------------------------------------------------------- registers
const uint8_t REG_WHO_AM_I = 0x0F;   // reads 0xD3
const uint8_t REG_CTRL1 = 0x20, REG_CTRL2 = 0x21, REG_CTRL3 = 0x22, REG_CTRL4 = 0x23, REG_CTRL5 = 0x24;
const uint8_t REG_OUT_TEMP = 0x26, REG_STATUS = 0x27, REG_OUT_X_L = 0x28;
const uint8_t AUTO_INC = 0x80;       // set the MSB of the register address to read several bytes in a row

const float MDPS_500 = 17.5f;        // mdps per count at +-500 dps (datasheet)
const float ODR_HZ = 200.0f;

uint8_t addr = 0x69;
bool found = false;

// calibration (RAM copy; test 8 stores it)
struct Cal {
  uint16_t magic;                    // 0x6C33 = valid
  float bias[3];                     // counts
  float scaleZ;                      // deg/s per count for Z (datasheet 0.0175)
  float noiseZ;                      // counts, standard deviation
  int8_t tempAtCal;                  // raw OUT_TEMP when the bias was measured
};
Cal cal = {0x6C33, {0, 0, 0}, MDPS_500 / 1000.0f, 0, 0};
const int EE_ADDR = 0x100;           // away from the start of EEPROM (other sketches may use it)

// ---------------------------------------------------------------- I2C helpers
bool wr(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

int rd(uint8_t reg) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom(addr, (uint8_t)1) != 1) return -1;
  return Wire.read();
}

bool readXYZ(int16_t v[3]) {
  Wire.beginTransmission(addr);
  Wire.write(REG_OUT_X_L | AUTO_INC);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, (uint8_t)6) != 6) return false;
  for (int i = 0; i < 3; i++) {
    uint8_t lo = Wire.read(), hi = Wire.read();
    v[i] = (int16_t)((hi << 8) | lo);
  }
  return true;
}

// wait for the next new sample (STATUS ZYXDA), so every sample is exactly one 5 ms step
bool nextSample(int16_t v[3]) {
  uint32_t t0 = millis();
  while (millis() - t0 < 50) {
    int s = rd(REG_STATUS);
    if (s < 0) return false;
    if (s & 0x08) return readXYZ(v);
  }
  return false;
}

int8_t readTemp() { return (int8_t)rd(REG_OUT_TEMP); }   // 1 count per deg C, sign is opposite: higher = colder

bool gyroSetup() {
  bool ok = wr(REG_CTRL1, 0x6F);     // ODR 200 Hz, cut-off 50 Hz, power on, X Y Z enabled
  ok &= wr(REG_CTRL2, 0x00);         // high-pass filter off
  ok &= wr(REG_CTRL3, 0x00);         // no interrupts
  ok &= wr(REG_CTRL4, 0x90);         // BDU = 1 (high and low byte from the same sample), +-500 dps, self-test off
  ok &= wr(REG_CTRL5, 0x00);         // FIFO off, high-pass off
  delay(300);                        // the datasheet's turn-on time at 200 Hz is about 250 ms
  int16_t v[3];
  for (int i = 0; i < 20; i++) nextSample(v);   // throw away the first samples
  return ok;
}

// ---------------------------------------------------------------- serial helpers
bool stopRequested() {
  bool s = false;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') s = true;
  }
  return s;
}

long readNumber(long def) {
  // digits only; Backspace / Delete removes the last digit (a corrected "9" -> "4" used to read as 9)
  char buf[8];
  uint8_t n = 0;
  while (true) {
    while (!Serial.available()) {}
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (n) break; else continue; }
    if (c == 8 || c == 127) { if (n) n--; continue; }
    if (c >= '0' && c <= '9' && n < sizeof(buf) - 1) buf[n++] = c;
  }
  buf[n] = 0;
  return n ? atol(buf) : def;
}

void waitEnter() {
  while (Serial.available()) Serial.read();
  while (true) {
    if (Serial.available()) {
      char c = Serial.read();
      if (c == '\n' || c == '\r') break;
    }
  }
  delay(20);
  while (Serial.available()) Serial.read();
}

void readMean(float m[3], int n);

bool needGyro() {
  if (!found) Serial.println(F("Gyro not found: run test 1 first (check the wiring)."));
  return found;
}

// ---------------------------------------------------------------- 1: find it
void testFind() {
  Serial.println(F("\n--- 1. I2C scan ---"));
  int n = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.print(F("  found 0x")); Serial.print(a, HEX);
      if (a == 0x69) Serial.print(F("  <- L3G4200D (SDO high, the robot's address)"));
      if (a == 0x68) Serial.print(F("  <- L3G4200D with SDO low (the robot needs 0x69: wire SDO -> VCC)"));
      Serial.println();
      n++;
    }
  }
  if (n == 0) {
#if defined(__AVR_ATmega328P__)
    Serial.println(F("  nothing found: check VCC/GND, SDA = A4, SCL = A5, and that SDA/SCL are not swapped. FAIL"));
#else
    Serial.println(F("  nothing found: check VCC/GND, SDA = D20, SCL = D21, and that SDA/SCL are not swapped. FAIL"));
#endif
    found = false;
    return;
  }
  found = false;
  const uint8_t tryAddr[2] = {0x69, 0x68};
  for (uint8_t i = 0; i < 2; i++) {
    addr = tryAddr[i];
    int who = rd(REG_WHO_AM_I);
    if (who == 0xD3) { found = true; break; }
  }
  if (!found) {
    Serial.println(F("  no device answered WHO_AM_I = 0xD3 at 0x68 / 0x69. FAIL"));
    return;
  }
  Serial.print(F("  WHO_AM_I = 0xD3 at 0x")); Serial.print(addr, HEX); Serial.println(F("  -> L3G4200D"));
  if (gyroSetup()) Serial.println(F("  set up: 200 Hz, +-500 dps. PASS"));
  else { Serial.println(F("  writing the control registers failed. FAIL")); found = false; }
  if (found && addr == 0x68) Serial.println(F("  NOTE: works here, but the robot firmware expects 0x69."));
}

// ---------------------------------------------------------------- 2: bias and noise
void testBias() {
  if (!needGyro()) return;
  Serial.println(F("\n--- 2. Bias + noise: put the gyro on the table, don't touch it. Measuring 10 s ... ---"));
  Serial.println(F("  (power it 2 minutes first: the bias moves while the chip warms up)"));
  const int N = 2000;
  double s[3] = {0, 0, 0}, ss[3] = {0, 0, 0};
  int16_t mn[3] = {32767, 32767, 32767}, mx[3] = {-32768, -32768, -32768};
  int16_t v[3];
  int got = 0;
  for (int i = 0; i < N; i++) {
    if (!nextSample(v)) continue;
    for (int k = 0; k < 3; k++) {
      s[k] += v[k]; ss[k] += (double)v[k] * v[k];
      if (v[k] < mn[k]) mn[k] = v[k];
      if (v[k] > mx[k]) mx[k] = v[k];
    }
    got++;
  }
  if (got < N * 0.9) { Serial.println(F("  too many missed samples: loose wire? FAIL")); return; }
  const char *ax = "XYZ";
  bool ok = true;
  for (int k = 0; k < 3; k++) {
    double m = s[k] / got, sd = sqrt(max(0.0, ss[k] / got - m * m));
    cal.bias[k] = m;
    if (k == 2) cal.noiseZ = sd;
    Serial.print(F("  ")); Serial.print(ax[k]);
    Serial.print(F(": bias ")); Serial.print(m, 1); Serial.print(F(" counts = "));
    Serial.print(m * MDPS_500 / 1000.0, 2); Serial.print(F(" deg/s, noise "));
    Serial.print(sd, 1); Serial.print(F(" counts = ")); Serial.print(sd * MDPS_500 / 1000.0, 3);
    Serial.print(F(" deg/s, min ")); Serial.print(mn[k]); Serial.print(F(" max ")); Serial.println(mx[k]);
    if (fabs(m) > 300 || sd > 45) ok = false;
  }
  cal.tempAtCal = readTemp();
  Serial.print(F("  samples ")); Serial.print(got); Serial.print(F(", temperature reading ")); Serial.println(cal.tempAtCal);
  Serial.println(ok ? F("  PASS (bias under 300 counts, noise under 45 counts = 0.8 deg/s on every axis; a GY-50 is typically 25-35)")
                    : F("  FAIL: bias over 300 counts or noise over 45 counts. Was it moving? Repeat on a solid table, away from fans."));
  Serial.println(F("  The new bias is in use now. Test 8 saves it."));
}

// ---------------------------------------------------------------- 3: live
void testLive() {
  if (!needGyro()) return;
  Serial.println(F("\n--- 3. Live rates in deg/s, bias removed (Enter = stop). Turn it by hand. ---"));
  Serial.println(F("     X        Y        Z    temp"));
  int16_t v[3];
  uint32_t last = 0;
  while (!stopRequested()) {
    if (!nextSample(v)) continue;
    if (millis() - last < 100) continue;
    last = millis();
    char buf[60];
    float r[3];
    for (int k = 0; k < 3; k++) r[k] = (v[k] - cal.bias[k]) * MDPS_500 / 1000.0f;
    r[2] = (v[2] - cal.bias[2]) * cal.scaleZ;
    dtostrf(r[0], 8, 2, buf); Serial.print(buf); Serial.print(' ');
    dtostrf(r[1], 8, 2, buf); Serial.print(buf); Serial.print(' ');
    dtostrf(r[2], 8, 2, buf); Serial.print(buf); Serial.print(F("   "));
    Serial.println(readTemp());
  }
}

// integrate Z until Enter; prints the angle every 0.2 s; returns degrees
float integrateZ(bool live) {
  int16_t v[3];
  float ang = 0;
  uint32_t last = millis();
  while (!stopRequested()) {
    if (!nextSample(v)) continue;
    ang += (v[2] - cal.bias[2]) * cal.scaleZ / ODR_HZ;
    if (live && millis() - last > 200) {
      last = millis();
      Serial.print(F("  angle ")); Serial.print(ang, 1); Serial.println(F(" deg"));
    }
  }
  return ang;
}

// ---------------------------------------------------------------- 4: turn test
void testTurn() {
  if (!needGyro()) return;
  Serial.println(F("\n--- 4. Turn test ---"));
  Serial.println(F("  Line the gyro board up with the edge of a book. Keep it flat, chip UP."));
  Serial.println(F("  Press Enter, turn it exactly 90 deg LEFT (anticlockwise from above), then press Enter."));
  waitEnter();
  Serial.println(F("  measuring ... turn now"));
  float a = integrateZ(true);
  Serial.print(F("  result: ")); Serial.print(a, 1); Serial.println(F(" deg"));
  if (a > 85 && a < 95) Serial.println(F("  PASS (85 - 95 deg)"));
  else if (a < -85 && a > -95) Serial.println(F("  FAIL: negative = the gyro is upside down (on the robot it must lie chip UP) or you turned right"));
  else Serial.println(F("  FAIL: not 85 - 95 deg. Run test 2 first (bias), then test 5 (scale)."));
}

// ---------------------------------------------------------------- 5: scale calibration
void testScale() {
  if (!needGyro()) return;
  Serial.println(F("\n--- 5. Scale calibration ---"));
  Serial.println(F("  Run test 2 first if you haven't (it sets the bias)."));
  Serial.print(F("  How many full turns will you make? (1-10, Enter = 2): "));
  long n = readNumber(2);
  if (n < 1 || n > 10) n = 2;
  Serial.println(n);
  Serial.println(F("  Put a tape mark on the table and on the board (or turn it on a lazy susan / office chair)."));
  Serial.println(F("  Press Enter, turn it LEFT (anticlockwise) exactly that many turns at a steady speed,"));
  Serial.println(F("  stop on the mark, then press Enter. Keep the turn rate under 500 deg/s (more than 1.5 s per turn)."));
  waitEnter();
  Serial.println(F("  measuring ... turn now"));
  float saveScale = cal.scaleZ;
  cal.scaleZ = MDPS_500 / 1000.0f;                 // measure against the datasheet value
  int16_t v[3];
  double sumCounts = 0, sumAbsZ = 0, sumAbsXY = 0, maxAng = 0, minAng = 0;
  long clipped = 0;
  uint32_t last = millis();
  while (!stopRequested()) {
    if (!nextSample(v)) continue;
    double z = v[2] - cal.bias[2];
    sumCounts += z;
    sumAbsZ += fabs(z);
    sumAbsXY += fabs(v[0] - cal.bias[0]) + fabs(v[1] - cal.bias[1]);
    double a = sumCounts * cal.scaleZ / ODR_HZ;
    if (a > maxAng) maxAng = a;
    if (a < minAng) minAng = a;
    if (v[2] > 28000 || v[2] < -28000) clipped++;
    if (millis() - last > 500) {
      last = millis();
      Serial.print(F("  ")); Serial.print(a, 0); Serial.println(F(" deg"));
    }
  }
  double degData = sumCounts * (MDPS_500 / 1000.0) / ODR_HZ;
  double degTrue = 360.0 * n;
  Serial.print(F("  datasheet scale says ")); Serial.print(degData, 1);
  Serial.print(F(" deg, the real turn was ")); Serial.print(degTrue, 0); Serial.println(F(" deg"));
  if (clipped) { Serial.println(F("  FAIL: you turned faster than 500 deg/s, repeat slower")); cal.scaleZ = saveScale; return; }
  if (sumAbsXY > sumAbsZ * 0.5) {
    Serial.println(F("  FAIL: the board tilted / wobbled a lot (big X and Y rates). Tape it FLAT on a turntable,"));
    Serial.println(F("  lazy susan or office chair seat and turn only that, round its vertical axis."));
    cal.scaleZ = saveScale;
    return;
  }
  // back and forth: the angle went more than 60 deg past where it ended, in either direction
  if (maxAng - (degData > 0 ? degData : 0) > 60 || (degData < 0 ? degData : 0) - minAng > 60) {
    Serial.print(F("  FAIL: it turned back the other way (went up to ")); Serial.print(maxAng, 0);
    Serial.print(F(" / down to ")); Serial.print(minAng, 0);
    Serial.println(F(" deg). Turn in ONE direction only, LEFT, no going back."));
    Serial.println(F("  Tip: 1 or 2 turns are enough; give the USB cable slack so it doesn't pull it back."));
    cal.scaleZ = saveScale;
    return;
  }
  if (fabs(degData) < degTrue * 0.5) {
    Serial.println(F("  FAIL: far too small. Turned the wrong way (right = negative), fewer turns than you typed,"));
    Serial.println(F("  or the board is not flat."));
    cal.scaleZ = saveScale;
    return;
  }
  double sc = (MDPS_500 / 1000.0) * degTrue / fabs(degData);   // deg/s per count
  double err = (fabs(degData) / degTrue - 1.0) * 100.0;
  cal.scaleZ = sc;
  Serial.print(F("  error of the datasheet scale: ")); Serial.print(err, 2); Serial.println(F(" %"));
  Serial.print(F("  calibrated scale: ")); Serial.print(sc, 6); Serial.println(F(" deg/s per count (datasheet 0.017500)"));
  Serial.println(fabs(err) < 5 ? F("  PASS (within 5 % of the datasheet)") : F("  CHECK: more than 5 % off. Repeat; if it stays, use this value."));
  Serial.println(F("  For the robot, in firmware/mega_body/mega_body.ino:"));
  Serial.print(F("    const float GYRO_SCALE = ")); Serial.print(sc, 6); Serial.println(F("f * (PI / 180.0f);"));
  Serial.println(F("  Test 8 saves it here; test 4 now uses it."));
}

// ---------------------------------------------------------------- 6: drift
void testDrift() {
  if (!needGyro()) return;
  Serial.println(F("\n--- 6. Drift: don't touch it. 10 s to measure the bias now, then 60 s (Enter = stop early) ---"));
  float m[3];
  readMean(m, 2000);                              // the bias of THIS moment (it moves while the chip warms up)
  for (int k = 0; k < 3; k++) cal.bias[k] = m[k];
  Serial.print(F("  bias now X Y Z: ")); Serial.print(m[0], 1); Serial.print(' '); Serial.print(m[1], 1);
  Serial.print(' '); Serial.print(m[2], 1); Serial.println(F(" counts (in use from now on)"));
  int16_t v[3];
  float ang = 0;
  uint32_t t0 = millis(), last = t0;
  while (millis() - t0 < 60000UL && !stopRequested()) {
    if (!nextSample(v)) continue;
    ang += (v[2] - cal.bias[2]) * cal.scaleZ / ODR_HZ;
    if (millis() - last > 5000) {
      last = millis();
      Serial.print(F("  ")); Serial.print((millis() - t0) / 1000); Serial.print(F(" s: yaw "));
      Serial.print(ang, 2); Serial.println(F(" deg"));
    }
  }
  float mins = (millis() - t0) / 60000.0f;
  float rate = mins > 0.05f ? ang / mins : 0;
  Serial.print(F("  drift ")); Serial.print(rate, 2); Serial.println(F(" deg/min"));
  Serial.println(fabs(rate) < 3 ? F("  PASS (under 3 deg/min; the robot also re-learns the bias while it stands still)")
                                : F("  FAIL: over 3 deg/min. Run test 2 again with the gyro warmed up (2 min powered)."));
  int8_t t = readTemp();
  Serial.print(F("  temperature reading now ")); Serial.print(t); Serial.print(F(", at the bias test "));
  Serial.println(cal.tempAtCal);
}

// ---------------------------------------------------------------- 7: self-test
void readMean(float m[3], int n) {
  int16_t v[3];
  double s[3] = {0, 0, 0};
  int got = 0;
  for (int i = 0; i < n; i++) if (nextSample(v)) { for (int k = 0; k < 3; k++) s[k] += v[k]; got++; }
  for (int k = 0; k < 3; k++) m[k] = got ? s[k] / got : 0;
}

void testSelf() {
  if (!needGyro()) return;
  Serial.println(F("\n--- 7. Built-in self-test (keep it still) ---"));
  float off[3], on0[3], on1[3];
  readMean(off, 200);
  wr(REG_CTRL4, 0x92);                       // self-test 0 (+), +-500 dps, BDU
  delay(100); readMean(on0, 200);
  wr(REG_CTRL4, 0x96);                       // self-test 1 (-)
  delay(100); readMean(on1, 200);
  wr(REG_CTRL4, 0x90);                       // back to normal
  delay(100);
  // datasheet: self-test output change at +-500 dps is about 200 dps (typical) on every axis
  const char *ax = "XYZ";
  bool ok = true;
  for (int k = 0; k < 3; k++) {
    float d0 = (on0[k] - off[k]) * MDPS_500 / 1000.0f, d1 = (on1[k] - off[k]) * MDPS_500 / 1000.0f;
    bool axOk = fabs(d0) > 100 && fabs(d0) < 400 && fabs(d1) > 100 && fabs(d1) < 400 && d0 * d1 < 0;
    Serial.print(F("  ")); Serial.print(ax[k]); Serial.print(F(": self-test + ")); Serial.print(d0, 0);
    Serial.print(F(" deg/s, - ")); Serial.print(d1, 0); Serial.println(axOk ? F(" deg/s  ok") : F(" deg/s  BAD"));
    ok &= axOk;
  }
  Serial.println(ok ? F("  PASS (each axis moves about 200 deg/s both ways, as the datasheet says)")
                    : F("  FAIL: an axis does not respond. Was it moving? Repeat; if it stays, the chip is damaged."));
}

// ---------------------------------------------------------------- 8 / 9 / 0: EEPROM
void calSave() {
  EEPROM.put(EE_ADDR, cal);
  Serial.println(F("\nSaved to EEPROM (bias, scale, noise)."));
}
void calShow() {
  Cal c;
  EEPROM.get(EE_ADDR, c);
  if (c.magic != 0x6C33) { Serial.println(F("\nNo calibration saved yet.")); return; }
  Serial.println(F("\nSaved calibration:"));
  Serial.print(F("  bias X Y Z (counts): ")); Serial.print(c.bias[0], 1); Serial.print(' ');
  Serial.print(c.bias[1], 1); Serial.print(' '); Serial.println(c.bias[2], 1);
  Serial.print(F("  Z scale: ")); Serial.print(c.scaleZ, 6); Serial.println(F(" deg/s per count"));
  Serial.print(F("  Z noise: ")); Serial.print(c.noiseZ, 1); Serial.println(F(" counts"));
  Serial.print(F("  robot line: const float GYRO_SCALE = ")); Serial.print(c.scaleZ, 6); Serial.println(F("f * (PI / 180.0f);"));
}
void calErase() {
  Cal c = {0, {0, 0, 0}, 0, 0, 0};
  EEPROM.put(EE_ADDR, c);
  cal = {0x6C33, {0, 0, 0}, MDPS_500 / 1000.0f, 0, 0};
  Serial.println(F("\nCalibration erased; using the datasheet scale and zero bias."));
}

// ---------------------------------------------------------------- menu
void menu() {
  Serial.println(F("\n===== L3G4200D (GY-50) test + calibration ====="));
  Serial.println(F(" 1 find the gyro       2 bias + noise      3 live rates"));
  Serial.println(F(" 4 90 deg turn test    5 scale calibration 6 drift (60 s)"));
  Serial.println(F(" 7 built-in self-test  8 save to EEPROM    9 show saved   0 erase"));
  Serial.print(F("> "));
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setClock(400000);              // the L3G4200D does 400 kHz
  delay(200);
  Cal c;
  EEPROM.get(EE_ADDR, c);
  if (c.magic == 0x6C33 && c.scaleZ > 0.01f && c.scaleZ < 0.03f) cal = c;
#if defined(__AVR_ATmega328P__)
  Serial.println(F("\nGuardianBot - L3G4200D gyro test (Uno). Wiring: VCC 5V, GND, SDA A4, SCL A5."));
#else
  Serial.println(F("\nGuardianBot - L3G4200D gyro test (Mega). Wiring: VCC 5V, GND, SDA D20, SCL D21."));
#endif
  testFind();
  menu();
}

void loop() {
  if (!Serial.available()) return;
  long cmd = readNumber(-1);
  switch (cmd) {
    case 1: testFind(); break;
    case 2: testBias(); break;
    case 3: testLive(); break;
    case 4: testTurn(); break;
    case 5: testScale(); break;
    case 6: testDrift(); break;
    case 7: testSelf(); break;
    case 8: calSave(); break;
    case 9: calShow(); break;
    case 0: calErase(); break;
    default: break;
  }
  menu();
}
