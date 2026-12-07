// =============================================================================
// GuardianBot v4.2 - FAKE BRAIN for the second Arduino Mega
//
// Stands in for the ESP32-S3 until it arrives: talks to the REAL mega_body firmware over the link
// (same protocol.h, 250000 baud), shows its telemetry and drives it from the Serial Monitor.
// Wiring (3 + 1 wires), see versions/v4.2_camera_tilt/archive/docs/GuardianBot_v4.2_sensor_test_guide.md (Phase C):
//   fake-brain TX2 (D16) -> robot LINK pin 4 (ESP_TX)   |  bench, no perfboard: -> robot Mega RX2 (D17)
//   fake-brain RX2 (D17) <- robot LINK pin 3 (ESP_RX)   |  bench:              <- robot Mega TX2 (D16)
//   fake-brain 3.3V      -> robot LINK pin 5 (+3V3)     |  bench: not needed
//   fake-brain GND       -  robot LINK pin 2 (GND)      |  bench: GND - GND
// Serial Monitor: 115200 baud, any line ending. Keys (+ Enter):
//   w forward  s back  a turn left  d turn right  x stop   + / - speed     (moves stop by themselves after 5 s)
//   o claw open  c claw close  u lift up  j lift down   b blue LED  g green LED  z beep  f colour-sensor LEDs
//   r zero encoders + yaw   y re-measure gyro bias   p print on/off   m drive 1 m   t turn 360 deg   h help
// Board: Arduino Mega 2560 (this one is the brain; the other Mega runs firmware/mega_body).
// =============================================================================
#include <Arduino.h>
#include "protocol.h"           // identical copy of firmware/mega_body/protocol.h

static const uint32_t LINK_BAUD = 250000UL;   // = pins.h LINK_BAUD
static const float ENC_CPR = 2800.0f, WHEEL_D = 43.0f, MM_PER_TICK = PI * WHEEL_D / ENC_CPR;
static const uint8_t GRIP_OPEN = 35, GRIP_CLOSED = 0, LIFT_DOWN = 0, LIFT_UP = 20;     // claw limits 7 Dec 2026: L = grip, R = lift

Command cmd = {0, 0, GRIP_CLOSED, LIFT_DOWN, 0, 0};
Telemetry tele;
bool haveTele = false, printOn = true;
uint32_t goodPk = 0, badPk = 0, lastGood = 0, moveUntil = 0;
int16_t speed = 150;                                  // mm/s
enum { IDLE, DRIVE1M, TURN360 } job = IDLE;
float jobYaw0 = 0, jobEnc0 = 0;
uint32_t ctlOff = 0;

// ---------------------------------------------------------------- link
void sendFrame(uint8_t type, const void *p, uint8_t n) {
  uint8_t s = type + n;
  Serial2.write(0xA5); Serial2.write(0x5A); Serial2.write(type); Serial2.write(n);
  const uint8_t *b = (const uint8_t *)p;
  for (uint8_t i = 0; i < n; i++) { Serial2.write(b[i]); s += b[i]; }
  Serial2.write(s);
}
void sendText(const char *l1, const char *l2) {
  TextMsg t;
  memset(&t, ' ', sizeof(t));
  memcpy(t.line[0], l1, min(strlen(l1), (size_t)21));
  memcpy(t.line[1], l2, min(strlen(l2), (size_t)21));
  sendFrame(PKT_TEXT, &t, sizeof(t));
}

uint8_t rx[96], rxPos = 0, rxLen = 0, rxType = 0;
enum { H1, H2, TYPE, LEN, DATA, SUM } st = H1;
void linkPoll() {
  while (Serial2.available()) {
    uint8_t b = Serial2.read();
    switch (st) {
      case H1: if (b == 0xA5) st = H2; break;
      case H2: st = (b == 0x5A) ? TYPE : H1; break;
      case TYPE: rxType = b; st = LEN; break;
      case LEN: rxLen = b; rxPos = 0; st = (b && b <= sizeof(rx)) ? DATA : H1; break;
      case DATA: rx[rxPos++] = b; if (rxPos >= rxLen) st = SUM; break;
      case SUM: {
        uint8_t s = rxType + rxLen;
        for (uint8_t i = 0; i < rxLen; i++) s += rx[i];
        if (s == b && rxType == PKT_TELEMETRY && rxLen == sizeof(Telemetry)) {
          memcpy(&tele, rx, sizeof(tele)); haveTele = true; goodPk++; lastGood = millis();
        } else badPk++;
        st = H1;
      } break;
    }
  }
}

// ---------------------------------------------------------------- display (non-blocking: a blocking print
// would let the 64-byte Serial2 buffer overflow and drop telemetry frames)
float encMm(int32_t t) { return t * MM_PER_TICK; }
char pbuf[560];
uint16_t plen = 0, ppos = 0;
void padd(const char *s) { while (*s && plen < sizeof(pbuf)) pbuf[plen++] = *s++; }
void ppump() { while (ppos < plen && Serial.availableForWrite() > 0) Serial.write(pbuf[ppos++]); }
void printTele() {
  if (ppos < plen) return;                         // previous block still going out
  plen = ppos = 0;
  static uint32_t lastGoodCount = 0, lastT = 0;
  uint32_t now = millis();
  float rate = (goodPk - lastGoodCount) * 1000.0f / max(1UL, now - lastT);
  lastGoodCount = goodPk; lastT = now;
  if (!haveTele || now - lastGood > 500) {
    char e[140];
    snprintf(e, sizeof(e), "NO TELEMETRY from the robot (good %lu, bad %lu) - check TX/RX crossed, GND, 3.3V, mega_body running\r\n",
             goodPk, badPk);
    padd(e);
    return;
  }
  char b[160];
  snprintf(b, sizeof(b), "link %2d/s bad %lu | L %6ld mm R %6ld mm | yaw %6d.%d deg | bat %u mV | keys %c%c%c%c | %s %s %s",
           (int)rate, badPk, (long)encMm(tele.encL), (long)encMm(tele.encR), (int)(tele.yaw * 57.3f),
           abs((int)(tele.yaw * 573.0f)) % 10, tele.vbat_mv,
           tele.keys & 1 ? '1' : '.', tele.keys & 2 ? '2' : '.', tele.keys & 4 ? '3' : '.', tele.keys & 8 ? '4' : '.',
           tele.flags & FLAG_GYRO_OK ? "gyro-ok" : "GYRO-MISSING", tele.flags & FLAG_TOF_OK ? "tof-8/8" : "tof<8",
           tele.flags & FLAG_LOWBAT ? "LOW-BATTERY" : "");
  padd(b); padd("\r\n");
  snprintf(b, sizeof(b), "  sonar F %4u B %4u | ToF F %4u FL %4u FR %4u LF %4u LR %4u RF %4u RR %4u B %4u",
           tele.us[0], tele.us[1], tele.tof[0], tele.tof[1], tele.tof[2], tele.tof[3], tele.tof[4], tele.tof[5],
           tele.tof[6], tele.tof[7]);
  padd(b); padd("\r\n");
  snprintf(b, sizeof(b), "  line (left..right) %4u %4u %4u %4u %4u %4u %4u %4u | TCS floor %u %u %u %u  front %u %u %u %u",
           tele.line[7], tele.line[6], tele.line[5], tele.line[4], tele.line[3], tele.line[2], tele.line[1], tele.line[0],
           tele.tcsFloor[0], tele.tcsFloor[1], tele.tcsFloor[2], tele.tcsFloor[3],
           tele.tcsFront[0], tele.tcsFront[1], tele.tcsFront[2], tele.tcsFront[3]);
  padd(b); padd("\r\n");
}
void help() {
  Serial.println(F("\n== FAKE BRAIN == w/s/a/d move, x stop, +/- speed, o/c claw, u/j lift, b/g LEDs, z beep,"));
  Serial.println(F("   f colour LEDs, r zero odometry, y gyro bias, p print on/off, m drive 1 m, t turn 360, h help"));
  Serial.print(F("   speed now ")); Serial.print(speed); Serial.println(F(" mm/s. WHEELS IN THE AIR for the first try."));
}

// ---------------------------------------------------------------- control
void setMove(int16_t l, int16_t r) { cmd.vL = l; cmd.vR = r; moveUntil = millis() + 5000; job = IDLE; }
void handleKey(char k) {
  switch (k) {
    case 'w': setMove(speed, speed); break;
    case 's': setMove(-speed, -speed); break;
    case 'a': setMove(-speed / 2, speed / 2); break;
    case 'd': setMove(speed / 2, -speed / 2); break;
    case 'x': case ' ': setMove(0, 0); moveUntil = 0; break;
    case '+': speed = min(400, speed + 50); Serial.print(F("speed ")); Serial.println(speed); break;
    case '-': speed = max(50, speed - 50); Serial.print(F("speed ")); Serial.println(speed); break;
    case 'o': cmd.servoL = GRIP_OPEN; break;
    case 'c': cmd.servoL = GRIP_CLOSED; break;
    case 'u': cmd.servoR = LIFT_UP; break;
    case 'j': cmd.servoR = LIFT_DOWN; break;
    case 'b': cmd.out ^= OUT_LED_BLUE; break;
    case 'g': cmd.out ^= OUT_LED_GREEN; break;
    case 'f': cmd.out ^= OUT_TCS_FLOOR | OUT_TCS_FRONT; break;
    case 'z': cmd.out |= OUT_BUZZER; break;
    case 'r': cmd.ctl |= CTL_ZERO_ODOM; ctlOff = millis() + 100; break;   // the body acts on the bit going 0 -> 1
    case 'y': cmd.ctl |= CTL_GYRO_CAL; ctlOff = millis() + 100; Serial.println(F("gyro bias: keep the robot still 2 s")); break;
    case 'p': printOn = !printOn; break;
    case 'm': if (haveTele) { job = DRIVE1M; jobEnc0 = encMm(tele.encL + tele.encR) / 2; jobYaw0 = tele.yaw;
                Serial.println(F("driving 1 m (measure the real distance, then set ENC_CPR)")); } break;
    case 't': if (haveTele) { job = TURN360; jobYaw0 = tele.yaw; Serial.println(F("turning 360 deg on the gyro")); } break;
    case 'h': help(); break;
    default: break;
  }
}
void jobs() {
  if (job == DRIVE1M) {
    float d = encMm(tele.encL + tele.encR) / 2 - jobEnc0;
    float corr = (tele.yaw - jobYaw0) * 300.0f;           // keep the heading with the gyro
    int16_t v = d < 850 ? speed : 80;
    cmd.vL = v + corr; cmd.vR = v - corr; moveUntil = millis() + 500;
    if (d >= 1000) { cmd.vL = cmd.vR = 0; job = IDLE; Serial.print(F("done: encoders say ")); Serial.print(d, 0);
      Serial.println(F(" mm. Measured more? ENC_CPR is too high (new = 2800 x 1000 / measured).")); }
  } else if (job == TURN360) {
    float a = (tele.yaw - jobYaw0) * 57.3f;
    int16_t v = a < 320 ? 120 : 50;
    cmd.vL = -v; cmd.vR = v; moveUntil = millis() + 500;
    if (a >= 360) { cmd.vL = cmd.vR = 0; job = IDLE; Serial.print(F("done: gyro says ")); Serial.print(a, 1);
      Serial.println(F(" deg. The robot must face where it started (+-3 deg).")); }
  }
}

void setup() {
  Serial.begin(115200);
  Serial2.begin(LINK_BAUD);
  help();
}

void loop() {
  static uint32_t tCmd = 0, tPrint = 0, tText = 0, beepOff = 0;
  linkPoll();
  ppump();
  while (Serial.available()) {
    char k = Serial.read();
    if (k == '\n' || k == '\r') continue;
    handleKey(k);
    if (k == 'z') beepOff = millis() + 200;
  }
  uint32_t now = millis();
  if (beepOff && now > beepOff) { cmd.out &= ~OUT_BUZZER; beepOff = 0; }
  if (ctlOff && now > ctlOff) { cmd.ctl = 0; ctlOff = 0; }
  if (haveTele) jobs();
  if (moveUntil && now > moveUntil && job == IDLE) { cmd.vL = cmd.vR = 0; moveUntil = 0; }
  if (now - tCmd >= 20) { tCmd = now; sendFrame(PKT_COMMAND, &cmd, sizeof(cmd)); }        // 50 Hz, watchdog 250 ms
  if (now - tText >= 2000) { tText = now; sendText("FAKE BRAIN (Mega 2)", "w a s d x  m t  h"); }
  if (printOn && now - tPrint >= 500) { tPrint = now; printTele(); }
}
