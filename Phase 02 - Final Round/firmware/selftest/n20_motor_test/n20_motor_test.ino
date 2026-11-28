// =============================================================================
// GuardianBot v4.2 - N20 encoder motor tester (Arduino Mega + DRV8833 or MC33926), for n20_tester_gui.py
//
// Driver 0 = DRV8833 (the robot's driver; wiring as sensor test guide A7 + A8), 31 kHz PWM, no current sense.
// Driver 1 = MC33926 dual carrier: 18 kHz PWM (its maximum is 20 kHz) + current feedback (FB, ~0.525 V per A)
//            + fault flag (SF). Wiring: docs/images/n20_motor_tester_mc33926_schematic.png (guide A13).
// Pins (pins.h is an identical copy of firmware/mega_body/pins.h):
//   channel A: IN1 D5, IN2 D6, encoder A D2, B D3   |  MC33926: FB -> A3, SF -> D12
//   channel B: IN1 D7, IN2 D8, encoder A D18, B D19 |  MC33926: FB -> A4, SF -> D11
//   D4 = DRV8833 SLP / MC33926 EN (high = on)
// Serial 115200. Lines:
//   P <pwm>  power -255..255 (capped by M)   S stop (coast)   B brake   Z zero count   C <0|1> channel
//   D <0|1>  driver DRV8833 / MC33926        M <max> PWM cap (default 205 = 80 %)    K keep-alive
//   R <pwm> <run_ms> <brake 0|1> <total_ms>  step test (count every 2 ms, sent as RD lines)   ? help
// Telemetry 50 / s: "T <micros> <count> <pwm> <errors> <channel> <fb_mV> <fault> <driver>"
//   fb_mV = average FB voltage over the last 20 ms (-1 with the DRV8833); fault 1 = MC33926 SF low.
// SAFETY: the motor stops (coast) if no command arrives for 500 ms. The GUI sends K every 100 ms.
// =============================================================================
#include <Arduino.h>
#include "pins.h"

static const uint8_t PIN_FB[2] = {A3, A4}, PIN_SF[2] = {12, 11};
volatile int32_t count = 0;
volatile uint32_t errors = 0;
volatile uint8_t encState = 0;
uint8_t ch = 0, driver = 0;                         // channel A/B, driver DRV8833 / MC33926
int pwm = 0, pwmCap = 205;
uint16_t top = 255;                                 // timer TOP: 255 -> 31 kHz (DRV8833), 442 -> 18 kHz (MC33926)
uint32_t lastCmd = 0, lastTele = 0, lastAdc = 0;
uint32_t fbSum = 0; uint16_t fbN = 0;

static const int8_t QDEC[16] = {0, +1, -1, 0, -1, 0, 0, +1, +1, 0, 0, -1, 0, -1, +1, 0};
inline void qstep(uint8_t now) {
  encState = ((encState << 2) | now) & 0x0F;
  count += QDEC[encState];
  if (encState == 3 || encState == 6 || encState == 9 || encState == 12) errors++;   // both lines changed at once
}
void isrA() { if (ch == 0) qstep((PINE >> 4) & 0x03); }                       // D2 = PE4 (A), D3 = PE5 (B)
void isrB() { if (ch == 1) qstep(((PIND >> 3) & 1) | ((PIND >> 1) & 2)); }   // D18 = PD3 (A), D19 = PD2 (B)

// ---- PWM on D5 (OC3A), D6 (OC4A), D7 (OC4B), D8 (OC4C): phase-correct, TOP = ICR, f = 16 MHz / (2 * TOP)
void pwmInit(uint16_t t) {
  top = t;
  TCCR3A = _BV(COM3A1) | _BV(WGM31);                // mode 10: phase correct, TOP = ICR3
  TCCR3B = _BV(WGM33) | _BV(CS30);
  ICR3 = top; OCR3A = 0;
  TCCR4A = _BV(COM4A1) | _BV(COM4B1) | _BV(COM4C1) | _BV(WGM41);
  TCCR4B = _BV(WGM43) | _BV(CS40);
  ICR4 = top; OCR4A = OCR4B = OCR4C = 0;
}
void duty(uint8_t pin, uint16_t d) {                // d = 0..top
  switch (pin) { case 5: OCR3A = d; break; case 6: OCR4A = d; break; case 7: OCR4B = d; break; case 8: OCR4C = d; break; }
}
uint8_t in1() { return ch ? PIN_BIN1 : PIN_AIN1; }
uint8_t in2() { return ch ? PIN_BIN2 : PIN_AIN2; }
uint16_t scale(int p) { return (uint32_t)abs(p) * top / 255; }

void drive(int p) {
  // DRV8833: PWM on one input, other LOW (coast in the off time); both LOW = coast.
  // MC33926: PWM on one input, other LOW (brake in the off time = steady current); stop = EN LOW (outputs off).
  pwm = constrain(p, -pwmCap, pwmCap);
  if (pwm > 0) { duty(in1(), scale(pwm)); duty(in2(), 0); }
  else if (pwm < 0) { duty(in1(), 0); duty(in2(), scale(pwm)); }
  else { duty(in1(), 0); duty(in2(), 0); }
  digitalWrite(PIN_DRV_SLEEP, (driver == 1 && pwm == 0) ? LOW : HIGH);
}
void brake() { pwm = 0; digitalWrite(PIN_DRV_SLEEP, HIGH); duty(in1(), top); duty(in2(), top); }   // both high = brake
void coastAll() { pwm = 0; duty(5, 0); duty(6, 0); duty(7, 0); duty(8, 0); digitalWrite(PIN_DRV_SLEEP, driver == 1 ? LOW : HIGH); }
void setDriver(uint8_t d) {
  driver = d ? 1 : 0;
  coastAll();
  pwmInit(driver ? 442 : 255);                      // MC33926 max 20 kHz -> 18.1 kHz; DRV8833 31.4 kHz
  coastAll();
}
int32_t readCount() { noInterrupts(); int32_t c = count; interrupts(); return c; }

// ---- step test: count every 2 ms
static const uint16_t RMAX = 400;
int32_t rec[RMAX];
void stepTest(int p, uint16_t runMs, bool brk, uint16_t totalMs) {
  uint16_t n = min((uint16_t)(totalMs / 2), RMAX);
  noInterrupts(); count = 0; interrupts();
  uint32_t t0 = micros();
  drive(p);
  bool stopped = false;
  for (uint16_t i = 0; i < n; i++) {
    while ((uint32_t)(micros() - t0) < (uint32_t)i * 2000UL) {}
    if (!stopped && (uint32_t)i * 2 >= runMs) { if (brk) brake(); else drive(0); stopped = true; }
    rec[i] = readCount();
  }
  if (brk) brake(); else drive(0);
  Serial.print(F("RD ")); Serial.print(n); Serial.print(F(" 2 ")); Serial.print(p); Serial.print(' ');
  Serial.print(runMs); Serial.print(' '); Serial.println(brk);
  for (uint16_t i = 0; i < n; i++) { Serial.print(rec[i]); Serial.print(i % 20 == 19 || i == n - 1 ? '\n' : ','); }
  Serial.println(F("RE"));
  lastCmd = millis();
}

void help() {
  Serial.println(F("# N20 tester: P <pwm> | S | B | Z | C <0|1> | D <0 DRV8833|1 MC33926> | M <max> | K | R <pwm> <run_ms> <brake> <total_ms>"));
  Serial.println(F("# use n20_tester_gui.py on the PC; motor stops 0.5 s after the last command"));
}

char line[48];
uint8_t ln = 0;
void command(char *s) {
  lastCmd = millis();
  char c = s[0];
  char *p = s + 1;
  long a = strtol(p, &p, 10), b = strtol(p, &p, 10), d = strtol(p, &p, 10), e = strtol(p, &p, 10);
  switch (c) {
    case 'P': drive(a); break;
    case 'S': drive(0); break;
    case 'B': brake(); break;
    case 'Z': noInterrupts(); count = 0; errors = 0; interrupts(); break;
    case 'C': coastAll(); ch = a ? 1 : 0; noInterrupts(); count = 0; errors = 0; encState = 0; interrupts(); break;
    case 'D': setDriver(a); break;
    case 'M': pwmCap = constrain(a, 0, 255); break;
    case 'R': stepTest(a, b, d, e); break;
    case 'K': break;
    case '?': help(); break;
    default: break;
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_AIN1, OUTPUT); pinMode(PIN_AIN2, OUTPUT); pinMode(PIN_BIN1, OUTPUT); pinMode(PIN_BIN2, OUTPUT);
  pinMode(PIN_DRV_SLEEP, OUTPUT); digitalWrite(PIN_DRV_SLEEP, LOW);
  pinMode(PIN_SF[0], INPUT_PULLUP); pinMode(PIN_SF[1], INPUT_PULLUP);
  setDriver(0);
  pinMode(PIN_ENC_L_A, INPUT_PULLUP); pinMode(PIN_ENC_L_B, INPUT_PULLUP);
  pinMode(PIN_ENC_R_A, INPUT_PULLUP); pinMode(PIN_ENC_R_B, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L_A), isrA, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L_B), isrA, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R_A), isrB, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R_B), isrB, CHANGE);
  help();
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (ln) { line[ln] = 0; command(line); ln = 0; } }
    else if (ln < sizeof(line) - 1) line[ln++] = c;
  }
  uint32_t now = millis();
  if (now - lastCmd > 500) {                        // safety: PC quiet -> coast, driver off
    if (pwm != 0) drive(0);
    digitalWrite(PIN_DRV_SLEEP, LOW);
  }
  if (driver == 1 && now != lastAdc) {              // MC33926 current feedback, about 1 sample per ms
    lastAdc = now;
    fbSum += analogRead(PIN_FB[ch]); fbN++;
  }
  if (now - lastTele >= 20) {
    lastTele = now;
    int32_t c = readCount();
    noInterrupts(); uint32_t e = errors; interrupts();
    long fbmV = -1;
    if (driver == 1) { fbmV = fbN ? (long)(fbSum * 5000UL / 1023UL / fbN) : 0; fbSum = 0; fbN = 0; }
    uint8_t fault = (driver == 1 && digitalRead(PIN_DRV_SLEEP) && !digitalRead(PIN_SF[ch])) ? 1 : 0;
    Serial.print(F("T ")); Serial.print(micros()); Serial.print(' '); Serial.print(c); Serial.print(' ');
    Serial.print(pwm); Serial.print(' '); Serial.print(e); Serial.print(' '); Serial.print(ch); Serial.print(' ');
    Serial.print(fbmV); Serial.print(' '); Serial.print(fault); Serial.print(' '); Serial.println(driver);
  }
}
