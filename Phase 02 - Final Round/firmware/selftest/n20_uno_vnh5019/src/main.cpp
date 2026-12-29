// Bench tester for a classic 5 V Uno (ATmega328P) and one Pololu VNH5019 carrier.
#include <Arduino.h>
#include <util/atomic.h>

static const uint8_t INA = 4, INB = 5, PWM = 9;
static const uint8_t ENA = 7, ENB = 8, ARM = 10, CURRENT = A0;
static const uint8_t ENC_A = 2, ENC_B = 3, DRIVER_ID = 2;
static const uint16_t PWM_TOP = 444;  // Timer1 phase-correct: 16 MHz / (2 * 444), about 18 kHz
static const uint16_t FRAME_MS = 20, WATCHDOG_MS = 500;
static const uint16_t SAMPLE_US = 2000, MAX_SAMPLES = 400;

static const int8_t QDEC[16] = {0, 1, -1, 0, -1, 0, 0, 1, 1, 0, 0, -1, 0, -1, 1, 0};
volatile int32_t encoder = 0;
volatile uint32_t encoderErrors = 0;
volatile uint8_t lastAB = 0;

int16_t pwm = 0, cap = 0;
bool selected = false, enabled = false, fault = false;
uint32_t lastCommand = 0, enabledAt = 0, lastFrame = 0, lastAdc = 0;
uint16_t adcTotal = 0, adcCount = 0;
int16_t samples[MAX_SAMPLES];
struct StepTest {
  uint32_t started;
  uint16_t count, limit, driveMs;
  int16_t power;
  bool brake, active;
} stepTest = {};

uint8_t readAB() { return (PIND >> 2) & 3; }

void encoderISR() {
  uint8_t next = readAB();
  if ((lastAB ^ next) == 3) ++encoderErrors;
  else encoder += QDEC[(lastAB << 2) | next];
  lastAB = next;
}

int32_t readEncoder() {
  int32_t count;
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { count = encoder; }
  return count;
}

void zeroEncoder() {
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    lastAB = readAB();
    encoder = 0;
    encoderErrors = 0;
  }
}

bool armed() { return selected && cap > 0 && !fault && digitalRead(ARM) == LOW; }

void setEnable(bool on) {
  // DIAG can be pulled low by the driver. Release through the carrier pull-ups.
  pinMode(ENA, on ? INPUT : OUTPUT);
  pinMode(ENB, on ? INPUT : OUTPUT);
  if (on && !enabled) enabledAt = millis();
  enabled = on;
}

void coast() {
  OCR1A = 0;
  setEnable(false);
  digitalWrite(INA, LOW);
  digitalWrite(INB, LOW);
  pwm = 0;
}

void drive(int16_t demand) {
  if (!demand || !armed()) { coast(); return; }
  int16_t next = constrain(demand, -cap, cap);
  if (!pwm || (pwm > 0) != (next > 0)) {
    coast();
    digitalWrite(INA, next > 0);
    digitalWrite(INB, next < 0);
    setEnable(true);
  }
  pwm = next;
  OCR1A = (uint32_t)abs(pwm) * PWM_TOP / 255;
}

void brake() {
  coast();
  if (armed()) {
    setEnable(true);
    OCR1A = PWM_TOP;  // INA=INB=0 and PWM=1: brake to GND
  }
}

void stopTest() {
  stepTest.active = false;
  coast();
}

void serviceStep(uint32_t us) {
  if (!stepTest.active) return;
  uint32_t elapsed = us - stepTest.started;
  if (pwm && elapsed >= (uint32_t)stepTest.driveMs * 1000) {
    if (stepTest.brake) brake(); else coast();
  }
  if (elapsed < (uint32_t)stepTest.count * SAMPLE_US) return;
  int32_t count = readEncoder();
  samples[stepTest.count++] = constrain(count, -32768L, 32767L);
  if (stepTest.count != stepTest.limit) return;
  stopTest();
  Serial.print(F("RD ")); Serial.print(stepTest.count); Serial.print(F(" 2 "));
  Serial.print(stepTest.power); Serial.print(' '); Serial.print(stepTest.driveMs);
  Serial.print(' '); Serial.println(stepTest.brake);
  for (uint16_t i = 0; i < stepTest.count; ++i) {
    Serial.print(samples[i]);
    Serial.print(i % 20 == 19 || i + 1 == stepTest.count ? '\n' : ',');
  }
  Serial.println(F("RE"));
}

void help() {
  Serial.println(F("# Uno VNH5019: Z resets encoder, N prints CPR after 10 turns, ? help"));
  Serial.println(F("# GUI uses channel A and driver 2. Powered tests require D10-GND and a configured PWM cap."));
}

void command(char *line) {
  char *arg = line + 1;
  long a = strtol(arg, &arg, 10), b = strtol(arg, &arg, 10);
  long c = strtol(arg, &arg, 10), d = strtol(arg, &arg, 10);
  lastCommand = millis();
  switch (line[0]) {
    case 'S': stopTest(); break;
    case 'K': break;
    case 'D':
      stopTest();
      selected = a == DRIVER_ID;
      if (!selected) Serial.println(F("# Select VNH5019 (Uno) in the GUI"));
      break;
    case 'M':
      stopTest();
      cap = constrain(a, 0L, 255L);
      break;
    case 'C':
      stopTest();
      if (a != 0) Serial.println(F("# Uno tester has channel A only"));
      zeroEncoder();
      break;
    case 'Z': stopTest(); zeroEncoder(); break;
    case 'N': {
      int32_t count;
      uint32_t errors;
      ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { count = encoder; errors = encoderErrors; }
      Serial.print(F("# Count: ")); Serial.print(count);
      Serial.print(F("  Errors: ")); Serial.print(errors);
      Serial.print(F("  CPR after 10 turns: "));
      Serial.println(fabs(count / 10.0f), 1);
      break;
    }
    case 'P':
      stepTest.active = false;
      drive(constrain(a, -255L, 255L));
      break;
    case 'B': stepTest.active = false; brake(); break;
    case 'R':
      stopTest();
      if (!armed() || !a || b < 1 || d < 4 || b >= d || d > 800) break;
      zeroEncoder();
      drive(constrain(a, -255L, 255L));
      stepTest = {micros(), 0, uint16_t(d / 2), uint16_t(b), pwm, c != 0, true};
      break;
    case '?': help(); break;
  }
}

void setup() {
  pinMode(INA, OUTPUT);
  pinMode(INB, OUTPUT);
  pinMode(PWM, OUTPUT);
  pinMode(ARM, INPUT_PULLUP);
  digitalWrite(ENA, LOW);
  digitalWrite(ENB, LOW);
  coast();
  TCCR1A = _BV(COM1A1) | _BV(WGM11);
  TCCR1B = _BV(WGM13) | _BV(CS10);
  ICR1 = PWM_TOP;
  pinMode(ENC_A, INPUT_PULLUP);
  pinMode(ENC_B, INPUT_PULLUP);
  lastAB = readAB();
  attachInterrupt(digitalPinToInterrupt(ENC_A), encoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_B), encoderISR, CHANGE);
  Serial.begin(115200);
  help();
}

void loop() {
  static char line[48];
  static uint8_t length = 0;
  static bool overflow = false;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r' || ch == '\n') {
      if (length && !overflow) { line[length] = 0; command(line); }
      length = 0;
      overflow = false;
    } else if (length < sizeof(line) - 1) line[length++] = ch;
    else overflow = true;
  }

  uint32_t now = millis();
  if (enabled && now - enabledAt > 2 && (!digitalRead(ENA) || !digitalRead(ENB))) fault = true;
  if ((enabled || stepTest.active) && (!armed() || now - lastCommand > WATCHDOG_MS)) stopTest();
  serviceStep(micros());
  if (now != lastAdc && pwm) {
    lastAdc = now;
    adcTotal += analogRead(CURRENT);
    ++adcCount;
  }
  if (now - lastFrame < FRAME_MS) return;
  lastFrame = now;
  if (!stepTest.active) {
    int32_t count;
    uint32_t errors;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { count = encoder; errors = encoderErrors; }
    long mV = adcCount ? (5000UL * adcTotal) / (1023UL * adcCount) : 0;
    Serial.print(F("T ")); Serial.print(micros()); Serial.print(' '); Serial.print(count);
    Serial.print(' '); Serial.print(pwm); Serial.print(' '); Serial.print(errors);
    Serial.print(F(" 0 ")); Serial.print(mV); Serial.print(' '); Serial.print(fault);
    Serial.print(' '); Serial.print(DRIVER_ID);
    Serial.print(' '); Serial.println(armed());
  }
  adcTotal = adcCount = 0;
}
