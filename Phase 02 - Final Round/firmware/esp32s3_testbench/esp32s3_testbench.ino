// =============================================================================
// GuardianBot v4.6 - ESP32-S3 TEST BENCH firmware (web page over Wi-Fi)  -  NOT FOR COMPETITION RUNS
//
// Flash this instead of esp32s3_brain to test the robot from a phone or laptop:
//   v4.6f: like the fun sketch, it first joins the home Wi-Fi from esp32s3_brain/wifi_secrets.h (git-ignored) and
//   shows its address on the OLED; if that network is not found in 10 s (or there is no wifi_secrets.h):
//   1. join the Wi-Fi network "GuardianBot-test" (password below)
//   2. open http://192.168.4.1
// Tabs: Sensors (live), Drive (joystick, servos, camera tilt, outputs), Tests (v4.6: robot check, wheel directions,
// motors / PWM_MIN / KFF, speed-loop step, gyro turn + drift, encoders by hand, tilt sweep, report), Camera (OV7670
// picture, 48x32 grid, white balance, lens FOV), Calibrate (1 m drive -> ENC_CPR, 360 deg spin, claw, ToF offsets), Log.
// Calibration is saved in the S3 flash ("gb" namespace) and the brain firmware loads it at start-up.
//
// Rule 4.2 (no remote control): Wi-Fi exists ONLY in this firmware. Re-flash esp32s3_brain before any run.
// The Mega (mega_body v4.6) talks the same Command / Telemetry frames; the test bench also uses CTL_RAW_PWM (raw
// motor PWM, no speed loop) and PKT_CONFIG (wheel direction bits saved in the Mega EEPROM).
// Safety: if the page stops sending for 300 ms the wheels stop; the Mega stops on its own after 250 ms.
// Board settings: as esp32s3_brain ("ESP32S3 Dev Module", 16MB flash, OPI PSRAM, USB CDC On Boot).
// =============================================================================
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoOTA.h>
#include <math.h>
#include <string.h>
#include "protocol.h"
#include "colour.h"
#include "cam_ov7670.h"
#include "esp_heap_caps.h"
#include "esp_system.h"
#if __has_include("../esp32s3_brain/wifi_secrets.h")
#include "../esp32s3_brain/wifi_secrets.h"      // home Wi-Fi (git-ignored), see wifi_secrets.example.h
#endif
#include "web_page.h"           // index.html, made by tools/make_page_h.py from web/index.html

// ---------------------------------------------------------------- settings
static const char *AP_SSID = "GuardianBot-test";
static const char *AP_PASS = "aprobotix26";       // at least 8 characters
#define LINK_RX_PIN 41
#define LINK_TX_PIN 42
#define LINK_BAUD 250000UL
static const float R_WHEEL = 0.0215f, HALF_TRACK = 0.0645f;   // 9 Dec 2026 as built (user: wheel edges 147, wheel 18 assumed); R_WHEEL = effective
static const int V_LIMIT = 600;                   // mm/s, hard cap on anything the page asks for
static const int PWM_LIMIT = 255;                 // raw PWM command range
static const int TB_PWM_MAX = 120;                // 6 V motor calibration test ceiling
#define TILT_PIN 21                               // camera tilt SG90 (deck TILT header, signal via T21)
static const int TILT_MIN = 60, TILT_MAX = 115;   // 9 Dec 2026 (team): 60 = up stop, 115 = down stop, 79 = level
static const int TILT_MAZE = 108;                 // maze view = 28.6 deg down = 79 + 29 (brain config.h TILT_DEG_MAZE)
static const int GRIP_MAX = 50, LIFT_MAX = 34;    // claw limits (pins.h, 9 Dec); "full range" on the page lifts all three to 0..180
static const int GRIP_LOW_MAX = 30, LIFT_CLEAR = 11;   // grip <= 30 while the lift is below 11 (the Mega times the moves)
static const uint32_t FULL_HOLD_MS = 1000;        // full range ends 1 s after the page stops asking for it
static const uint32_t DEADMAN_MS = 300;
#define CAM_W 48
#define CAM_H 32
static const float CROP_FOV = 0.90f;              // same crop as the brain (CAM_FOV)
static const int LOG_MAX = 3000;                  // 60 s at 50 Hz

HardwareSerial Link(2);
WebServer web(80);
bool homeWifi = false;
String ipStr() { return homeWifi ? WiFi.localIP().toString() : WiFi.softAPIP().toString(); }
Preferences prefs;

// ---------------------------------------------------------------- calibration (shared with the brain)
struct Cal {
  float cpr = 897, lens = 0.90f;      // Counts per output revolution for the current 6 V pair
  uint8_t grip[4] = {35, 0, 0, 20};      // claw: grip open, grip closed, lift down, lift up (7 Dec 2026 limits)
  int16_t tofo[8] = {-5, -32, -10, -10, -38, -19, -10, -63};   // robot values 10 Dec 2026 (brain config.h TOF_OFF_MM)
  float whiteF[3] = {300, 300, 300}, whiteX[3] = {300, 300, 300};   // whiteX: old front sensor, kept for the flash layout
  CamGain cam;
} cal;
void calLoad() {
  prefs.begin("gb", true);
  cal.cpr = prefs.getFloat("cpr", cal.cpr);
  cal.lens = prefs.getFloat("lens", cal.lens);
  prefs.getBytes("grip", cal.grip, 4);
  prefs.getBytes("tofo", cal.tofo, sizeof(cal.tofo));
  prefs.getBytes("wF", cal.whiteF, sizeof(cal.whiteF));
  prefs.getBytes("wX", cal.whiteX, sizeof(cal.whiteX));
  prefs.getBytes("cg", &cal.cam, sizeof(cal.cam));
  prefs.end();
}
void calSave() {
  prefs.begin("gb", false);
  prefs.putFloat("cpr", cal.cpr);
  prefs.putFloat("lens", cal.lens);
  prefs.putBytes("grip", cal.grip, 4);
  prefs.putBytes("tofo", cal.tofo, sizeof(cal.tofo));
  prefs.putBytes("wF", cal.whiteF, sizeof(cal.whiteF));
  prefs.putBytes("wX", cal.whiteX, sizeof(cal.whiteX));
  prefs.putBytes("cg", &cal.cam, sizeof(cal.cam));
  prefs.end();
}

// ---------------------------------------------------------------- link to the Mega
Telemetry tele = {};
uint32_t teleMs = 0, teleCount = 0, teleBad = 0, teleFps = 0;
Command cmd = {0, 0, 90, 90, 0, 0};
uint32_t webCmdMs = 0, rawMs = 0;
int16_t webVL = 0, webVR = 0, rawL = 0, rawR = 0;
uint8_t ctlEdge = 0;                              // CTL_ZERO_ODOM / CTL_GYRO_CAL for the next frame only
bool rawMode = false;                             // CTL_RAW_PWM held while a raw test runs
// ---- v4.6f servos: on / off (SERVO_OFF = no pulses, limp), full range 0..180 for tests, speed limit (deg/s).
// The page sets targets; servoTick() moves the real outputs toward them at servoSpd every 20 ms.
// A stuck servo pulls ~0.7 A: moving slowly and switching it off (limp) keeps the rails up.
int tiltDeg = TILT_MAZE;                          // what the tilt servo gets now (SERVO_OFF = limp)
int tgtL = SERVO_OFF, tgtR = SERVO_OFF, tgtT = TILT_MAZE; // targets from the page: claw limp until switched on
float curL = -1, curR = -1, curT = TILT_MAZE;            // -1 = off (next move jumps: the real position is unknown)
int servoSpd = 90;                                // deg/s, 0 = no limit
uint32_t fullMs = 0;                              // last time the page asked for full range
bool fullOn() { return fullMs && millis() - fullMs < FULL_HOLD_MS; }
void tiltOut(int deg) {
  tiltDeg = deg;
  if (deg == SERVO_OFF) { ledcWrite(TILT_PIN, 0); return; }   // no pulses -> limp
  ledcWrite(TILT_PIN, (500 + deg * 2000 / 180) * 16383UL / 20000UL);   // 50 Hz, 14-bit
}
int clampServo(int v, int lo, int hi) { return v == SERVO_OFF ? SERVO_OFF : constrain(v, fullOn() ? 0 : lo, fullOn() ? 180 : hi); }
int slew(float &cur, int tgt, float step) {
  if (tgt == SERVO_OFF) { cur = -1; return SERVO_OFF; }
  if (cur < 0 || step <= 0 || fabsf(tgt - cur) <= step) cur = tgt;
  else cur += tgt > cur ? step : -step;
  return (int)lroundf(cur);
}
void servoTick() {                                // every 20 ms
  tgtL = clampServo(tgtL, 0, GRIP_MAX); tgtR = clampServo(tgtR, 0, LIFT_MAX); tgtT = clampServo(tgtT, TILT_MIN, TILT_MAX);
  if (!fullOn() && tgtL != SERVO_OFF && tgtL > GRIP_LOW_MAX && (tgtR == SERVO_OFF || tgtR < LIFT_CLEAR)) tgtL = GRIP_LOW_MAX;   // interlock
  float step = servoSpd * 0.02f;
  cmd.servoL = slew(curL, tgtL, step);
  cmd.servoR = slew(curR, tgtR, step);
  int t = slew(curT, tgtT, step);
  if (t != tiltDeg) tiltOut(t);
}
void tiltWrite(int deg) { tgtT = deg; }           // routines / old callers: a target like the page's

// ---- v4.6f resets: why the S3 last started, and how often the Mega restarted (its millis() went back)
const char *s3Reset = "?";
uint32_t megaResets = 0, megaResetAt = 0, linkDrops = 0;
const char *resetName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON: return "power on";   case ESP_RST_EXT: return "reset pin";  case ESP_RST_SW: return "software / upload";
    case ESP_RST_PANIC: return "crash";        case ESP_RST_INT_WDT: case ESP_RST_TASK_WDT: case ESP_RST_WDT: return "watchdog";
    case ESP_RST_BROWNOUT: return "BROWN-OUT (supply dipped)"; case ESP_RST_DEEPSLEEP: return "deep sleep";
    case ESP_RST_USB: return "USB"; default: return "other";
  }
}
// Mega diag[] (v4.6 body): direction bits, run-away, raw, firmware version, motor mA, PWM
int diagPwm(int k) { return ((int)((tele.diag[3] >> (8 * k)) & 0xFF) - 128) * 2; }

float vMeasL = 0, vMeasR = 0;
int32_t prevEncL = 0, prevEncR = 0;
uint32_t prevEncMs = 0;

void sendFrame(uint8_t type, const void *p, uint8_t n) {
  uint8_t f[4 + 64 + 1];
  f[0] = 0xA5; f[1] = 0x5A; f[2] = type; f[3] = n;
  memcpy(f + 4, p, n);
  uint8_t s = type + n;
  for (uint8_t i = 0; i < n; i++) s += f[4 + i];
  f[4 + n] = s;
  Link.write(f, n + 5);
}
void showText(const char *l1, const char *l2) {
  TextMsg m;
  memset(&m, ' ', sizeof(m));
  memcpy(m.line[0], l1, strnlen(l1, 21));
  memcpy(m.line[1], l2, strnlen(l2, 21));
  sendFrame(PKT_TEXT, &m, sizeof(m));
}
// the Mega's current bits: DIR_* 0-3 + swap + gyro flip
uint8_t curBits() {
  return (tele.diag[0] & 0x0F) | ((tele.diag[0] & DIAG_SWAP) ? DIR_SWAP : 0) | ((tele.diag[0] & DIAG_GYROFLIP) ? DIR_GYRO : 0);
}
void sendDir(uint8_t bits, bool save, uint16_t cpr = 0) {
  ConfigMsg c = {CONFIG_MAGIC, (uint8_t)(bits & 0x3F), (uint8_t)(save ? 1 : 0), cpr};
  sendFrame(PKT_CONFIG, &c, sizeof(c));
}
void onTelemetry();
void linkPoll() {
  static uint8_t buf[128], st = 0, type = 0, len = 0, pos = 0;
  while (Link.available()) {
    uint8_t b = Link.read();
    switch (st) {
      case 0: if (b == 0xA5) st = 1; break;
      case 1: st = (b == 0x5A) ? 2 : 0; break;
      case 2: type = b; st = 3; break;
      case 3: len = b; pos = 0; st = (len <= sizeof(buf)) ? (len ? 4 : 5) : 0; break;
      case 4: buf[pos++] = b; if (pos >= len) st = 5; break;
      case 5: {
        uint8_t s = type + len;
        for (uint8_t i = 0; i < len; i++) s += buf[i];
        st = 0;
        if (s == b && type == PKT_TELEMETRY && len == sizeof(Telemetry)) {
          memcpy(&tele, buf, sizeof(tele));
          teleMs = millis(); teleCount++;
          onTelemetry();
        } else teleBad++;
      } break;
    }
  }
}

// ---------------------------------------------------------------- camera (core 0)
static uint16_t *camFull = nullptr;               // 160 x 120 RGB565 (PSRAM)
static uint16_t camGridBuf[CAM_W * CAM_H];
static int camFW = 160, camFH = 120;
static volatile uint32_t camFrames = 0;
static portMUX_TYPE camMux = portMUX_INITIALIZER_UNLOCKED;
bool camOk = false;
void cameraTask(void *) {
  static uint16_t grid[CAM_W * CAM_H];
  uint16_t *full = (uint16_t *)heap_caps_malloc(160 * 120 * 2, MALLOC_CAP_SPIRAM);
  for (;;) {
    int w = 0, h = 0;
    if (!full || !camGrab(grid, CAM_W, CAM_H, CROP_FOV < cal.lens ? CROP_FOV : cal.lens, cal.lens, full, &w, &h)) { vTaskDelay(5); continue; }
    portENTER_CRITICAL(&camMux);
    memcpy(camGridBuf, grid, sizeof(grid));
    if (camFull && w * h <= 160 * 120) { memcpy(camFull, full, w * h * 2); camFW = w; camFH = h; }
    camFrames++;
    portEXIT_CRITICAL(&camMux);
  }
}

// ---------------------------------------------------------------- telemetry log (PSRAM)
struct LogRow { Telemetry t; int16_t vl, vr; uint8_t sl, sr; };
LogRow *logBuf = nullptr;
int logRows = 0, logWant = 0;
bool logOn = false;

// ---------------------------------------------------------------- routines (run here, 50 Hz, on each telemetry frame)
// v4.6 adds: dirspin (wheel direction check), deadzone (PWM_MIN), kff (feed-forward), step (speed loop), turn90,
// drift (gyro still 10 s), verify (closed-loop forward check after the direction bits are saved).
enum { R_NONE, R_DRIVE1M, R_SPIN360, R_WB, R_DIRSPIN, R_DEADZONE, R_KFF, R_STEP, R_TURN90, R_DRIFT, R_VERIFY };
int routine = R_NONE, rPhase = 0, rSide = 0;
uint32_t rT0 = 0, rTp = 0;
int32_t rEnc0L = 0, rEnc0R = 0;
float rYaw0 = 0, rAcc[8], rVal[8];
int rN = 0, rCnt = 0;
char rName[12] = "", rMsg[220] = "-";
bool rResult = false, rSettled = false;
float mmPerTick() { return 2 * PI * R_WHEEL * 1000.0f / cal.cpr; }

// samples for the page's charts (step, kff, turn90, drift): t ms + 5 values (sampCols names them)
struct Sample { int16_t t, a, b, c, d, e; };
static const int SAMP_MAX = 400;
Sample samp[SAMP_MAX];
int nSamp = 0;
char sampCols[80] = "";
void addSample(int a, int b, int c, int d, int e = 0) {
  if (nSamp < SAMP_MAX) samp[nSamp++] = {(int16_t)(millis() - rT0), (int16_t)a, (int16_t)b, (int16_t)c, (int16_t)d, (int16_t)e};
}

void startRoutine(const String &n, int side) {
  rPhase = 0; rT0 = rTp = millis(); rResult = false; rSettled = false; rN = 0; rCnt = 0; rSide = side ? 1 : 0;
  memset(rAcc, 0, sizeof(rAcc)); memset(rVal, 0, sizeof(rVal));
  rEnc0L = tele.encL; rEnc0R = tele.encR; rYaw0 = tele.yaw;
  nSamp = 0; sampCols[0] = 0;
  rawMode = false; rawL = rawR = 0;
  static const char *names[] = {"", "drive1m", "spin360", "wb", "dirspin", "deadzone", "kff", "step", "turn90", "drift", "verify"};
  routine = R_NONE;
  for (int i = 1; i <= R_VERIFY; i++) if (n == names[i]) routine = i;
  if (routine == R_NONE) return;
  strncpy(rName, n.c_str(), sizeof(rName) - 1);
  if (routine == R_STEP) strcpy(sampCols, "target,vL,vR,pwmL,pwmR");
  if (routine == R_KFF) strcpy(sampCols, "pwm,vL,vR,mA_L,mA_R");
  if (routine == R_TURN90 || routine == R_DRIFT) strcpy(sampCols, "yaw_x10,gz_x10,encYaw_x10,0,0");
  snprintf(rMsg, sizeof(rMsg), "running...");
}
void stopRoutine(const char *why) {
  if (routine != R_NONE && why) snprintf(rMsg, sizeof(rMsg), "%s", why);
  routine = R_NONE;
  rawMode = false;
  cmd.vL = cmd.vR = 0;
}
void finish(bool ok) { rResult = ok; routine = R_NONE; rawMode = false; cmd.vL = cmd.vR = 0; }
void setRaw(int l, int r) { rawMode = true; cmd.vL = (int16_t)constrain(l, -PWM_LIMIT, PWM_LIMIT); cmd.vR = (int16_t)constrain(r, -PWM_LIMIT, PWM_LIMIT); }

void routineStep() {
  float dl = (tele.encL - rEnc0L) * mmPerTick(), dr = (tele.encR - rEnc0R) * mmPerTick();
  float dyaw = (tele.yaw - rYaw0) * 57.2958f;
  float encYaw = (dr - dl) / (2 * HALF_TRACK * 1000.0f) * 57.2958f;   // rotation the encoders see
  uint32_t t = millis() - rT0;
  if (tele.diag[0] & (DIAG_RUNAWAY_L | DIAG_RUNAWAY_R)) {
    snprintf(rMsg, sizeof(rMsg), "STOPPED: the Mega's run-away guard tripped (%s wheel turned the wrong way). Run the wheel direction check.",
             (tele.diag[0] & DIAG_RUNAWAY_L) ? "left" : "right");
    finish(false); return;
  }
  // v4.6c: gyro routines first stand still 1.3 s, so the Mega re-zeroes its gyro (it does that after 1 s still)
  if ((routine == R_DRIVE1M || routine == R_SPIN360 || routine == R_TURN90) && !rSettled) {
    cmd.vL = cmd.vR = 0;
    if (t < 1300) { snprintf(rMsg, sizeof(rMsg), "keeping still 1.3 s (gyro zero)..."); return; }
    rSettled = true; rT0 = rTp = millis(); rEnc0L = tele.encL; rEnc0R = tele.encR; rYaw0 = tele.yaw; nSamp = 0;
    return;
  }
  if (routine == R_DRIVE1M) {
    float d = (dl + dr) / 2, left = 1000 - d;
    if (left <= 0 || t > 15000) {
      snprintf(rMsg, sizeof(rMsg), "Done: encoders say %.0f mm (L %.0f, R %.0f), heading drift %.1f deg. Measure the real distance below.",
               d, dl, dr, dyaw);
      finish(true); return;
    }
    float v = fminf(200, fmaxf(40, left * 1.5f));
    if (fabsf(dyaw) > 25) {                         // v4.6: heading running away = steering the wrong way
      snprintf(rMsg, sizeof(rMsg), "STOPPED: heading ran away to %.0f deg while driving straight. Wheels and gyro disagree (see Turn 90).", dyaw);
      finish(false); return;
    }
    // t starts after the stationary gyro settle. Ramp the forward speed over 500 ms.
    const float forward = v * fminf(1.0f, t / 500.0f);
    // Keep the 4 mm/s per degree gyro gain and limit steering to forward wheel targets.
    const float steer = constrain(-dyaw * 4.0f, -forward, forward);
    cmd.vL = (int16_t)(forward - steer);
    cmd.vR = (int16_t)(forward + steer);
    snprintf(rMsg, sizeof(rMsg), "driving... %.0f mm", d);
  } else if (routine == R_SPIN360) {
    if (dyaw < -20 || (t > 3000 && fabsf(dyaw) < 5)) {   // v4.6: turning the wrong way (or not at all) -> stop
      snprintf(rMsg, sizeof(rMsg), "STOPPED: told to turn LEFT but the gyro saw %.0f deg (encoders %.0f deg). Wheels and gyro disagree: "
               "left / right swapped (Tests > 2: Swap left / right) or the gyro is upside down.", dyaw, encYaw);
      finish(false); return;
    }
    float left = 360 - dyaw;
    if (left <= 0.5f || t > 15000) {
      float track = (dr - dl) / (2 * PI * dyaw / 360.0f) / 2;
      snprintf(rMsg, sizeof(rMsg), "Done: gyro %.1f deg. Encoders imply half-track %.1f mm (design 62). "
               "If the robot does not face the start direction, the gyro scale is off.", dyaw, track);
      finish(true); return;
    }
    float w = fminf(120, fmaxf(25, left * 1.2f)) * PI / 180;    // rad/s
    int16_t v = (int16_t)(w * HALF_TRACK * 1000);
    cmd.vL = -v; cmd.vR = v;
    snprintf(rMsg, sizeof(rMsg), "turning... %.0f deg", dyaw);
  } else if (routine == R_WB) {
    cmd.vL = cmd.vR = 0;
    cmd.out |= OUT_TCS_FLOOR;
    if (t < 300) return;                            // settle
    if (tele.flags & FLAG_TCS_NEW) { for (int k = 0; k < 3; k++) rAcc[k] += tele.tcsFloor[k]; rN++; }
    if (rN >= 15) {
      for (int k = 0; k < 3; k++) cal.whiteF[k] = fmaxf(1, rAcc[k] / rN);
      float cr = 0, cg = 0, cb = 0; int cn = 0;
      portENTER_CRITICAL(&camMux);
      for (int v = CAM_H / 2; v < CAM_H; v++)
        for (int u = CAM_W / 4; u < 3 * CAM_W / 4; u++) {
          float r, g, b; camRGB(camGridBuf[v * CAM_W + u], CamGain(), r, g, b);
          cr += r; cg += g; cb += b; cn++;
        }
      portEXIT_CRITICAL(&camMux);
      if (camOk && cr > 30 * cn && cg > 30 * cn && cb > 30 * cn) {
        float m = fmaxf(cr, fmaxf(cg, cb));
        cal.cam.r = m / cr; cal.cam.g = m / cg; cal.cam.b = m / cb;
      }
      calSave();
      cmd.out &= ~OUT_TCS_FLOOR;
      snprintf(rMsg, sizeof(rMsg), "Saved. Floor white R %.0f G %.0f B %.0f, camera gains %.2f/%.2f/%.2f",
               cal.whiteF[0], cal.whiteF[1], cal.whiteF[2], cal.cam.r, cal.cam.g, cal.cam.b);
      finish(true);
    }
  } else if (routine == R_DIRSPIN) {
    // raw +90 PWM on one wheel for 0.7 s (with the Mega's current direction bits), then report the encoder change
    if (t < 700) { setRaw(rSide ? 0 : 90, rSide ? 90 : 0); snprintf(rMsg, sizeof(rMsg), "spinning the %s wheel...", rSide ? "right" : "left"); return; }
    setRaw(0, 0);
    if (t < 1100) return;                           // let it stop, counts settle
    rVal[0] = rSide ? tele.encR - rEnc0R : tele.encL - rEnc0L;
    rVal[1] = rSide;
    snprintf(rMsg, sizeof(rMsg), "%s wheel: encoder changed by %+.0f counts. Which way did the wheel turn?", rSide ? "Right" : "Left", rVal[0]);
    finish(true);
  } else if (routine == R_DEADZONE) {
    // ramp raw PWM +40/s on each wheel in turn until it turns (> 15 mm/s for 3 frames): PWM_MIN
    float v = fabsf(rSide ? vMeasR : vMeasL);
    float tp = (millis() - rTp) / 1000.0f;
    int pwm = (int)(tp * 40);
    if (rPhase == 0 || rPhase == 2) {
      rCnt = v > 15 ? rCnt + 1 : 0;
      if (rCnt >= 3 || pwm > TB_PWM_MAX) {
        rVal[rSide] = rCnt >= 3 ? pwm : -1;
        setRaw(0, 0); rPhase++; rTp = millis(); rCnt = 0;
      } else setRaw(rSide ? 0 : pwm, rSide ? pwm : 0);
      snprintf(rMsg, sizeof(rMsg), "%s wheel: PWM %d, %.0f mm/s", rSide ? "right" : "left", pwm, v);
    } else if (rPhase == 1) {
      setRaw(0, 0);
      if (tp > 0.8f) { rPhase = 2; rSide = 1; rTp = millis(); }
    } else {
      setRaw(0, 0);
      int m = (int)fmaxf(rVal[0], rVal[1]);
      if (rVal[0] < 0 || rVal[1] < 0)
        snprintf(rMsg, sizeof(rMsg), "A wheel did not turn up to PWM %d (left %.0f, right %.0f; -1 = never). Check VIN, the motor wires and the encoder.", TB_PWM_MAX, rVal[0], rVal[1]);
      else
        snprintf(rMsg, sizeof(rMsg), "Wheels start turning at PWM left %.0f, right %.0f. In mega_body.ino set PWM_MIN = %d.", rVal[0], rVal[1], m);
      rVal[2] = m;
      finish(rVal[0] >= 0 && rVal[1] >= 0);
    }
  } else if (routine == R_KFF) {
    // 6 V calibration sweep: each PWM is held 1.5 s and averaged over the last 0.7 s.
    static const int LV[4] = {40, 65, 90, TB_PWM_MAX};
    static float sumL[4], sumR[4];
    static int cntK[4];
    if (rPhase == 0) { memset(sumL, 0, sizeof(sumL)); memset(sumR, 0, sizeof(sumR)); memset(cntK, 0, sizeof(cntK)); rPhase = 1; }
    int lvl = t / 1500;
    if (lvl >= 4) {
      setRaw(0, 0);
      float vl[4], vr[4];
      for (int i = 0; i < 4; i++) { vl[i] = cntK[i] ? sumL[i] / cntK[i] : 0; vr[i] = cntK[i] ? sumR[i] / cntK[i] : 0; }
      float k[2] = {0, 0}, a[2] = {0, 0};
      for (int w = 0; w < 2; w++) {                 // least squares PWM = a + k * v over the levels that moved
        const float *vv = w ? vr : vl;
        float sx = 0, sy = 0, sxx = 0, sxy = 0; int n = 0;
        for (int i = 0; i < 4; i++) if (vv[i] > 30) { sx += vv[i]; sy += LV[i]; sxx += vv[i] * vv[i]; sxy += vv[i] * LV[i]; n++; }
        if (n >= 2 && n * sxx - sx * sx > 1) { k[w] = (n * sxy - sx * sy) / (n * sxx - sx * sx); a[w] = (sy - k[w] * sx) / n; }
      }
      rVal[0] = k[0]; rVal[1] = k[1]; rVal[2] = a[0]; rVal[3] = a[1];
      float km = (k[0] + k[1]) / 2;
      float mis = (vl[3] + vr[3]) > 0 ? 200.0f * fabsf(vl[3] - vr[3]) / (vl[3] + vr[3]) : 0;
      rVal[4] = mis;
      snprintf(rMsg, sizeof(rMsg), "Speeds at PWM 40/65/90/120: L %.0f/%.0f/%.0f/%.0f, R %.0f/%.0f/%.0f/%.0f mm/s. "
               "KFF %.3f (L %.3f, R %.3f), offset %.0f PWM, L/R differ %.0f %%. In mega_body.ino set KFF = %.2ff.",
               vl[0], vl[1], vl[2], vl[3], vr[0], vr[1], vr[2], vr[3], km, k[0], k[1], (a[0] + a[1]) / 2, mis, km);
      finish(k[0] > 0 && k[1] > 0);
      return;
    }
    setRaw(LV[lvl], LV[lvl]);
    if (t % 1500 >= 800) { sumL[lvl] += fabsf(vMeasL); sumR[lvl] += fabsf(vMeasR); cntK[lvl]++; }
    addSample(LV[lvl], (int)vMeasL, (int)vMeasR, tele.diag[1], tele.diag[2]);
    snprintf(rMsg, sizeof(rMsg), "PWM %d: L %.0f, R %.0f mm/s, %u / %u mA", LV[lvl], vMeasL, vMeasR, tele.diag[1], tele.diag[2]);
  } else if (routine == R_STEP) {
    // closed loop: 250 mm/s for 1.5 s, then 0 for 0.7 s
    int tgt = t < 1500 ? 250 : 0;
    cmd.vL = cmd.vR = tgt;
    addSample(tgt, (int)vMeasL, (int)vMeasR, diagPwm(0), diagPwm(1));
    if (t >= 2200) {
      // rise time to 90 %, overshoot, mean of the last 0.5 s of the step
      float rise[2] = {-1, -1}, peak[2] = {0, 0}, mean[2] = {0, 0}; int nm = 0;
      for (int i = 0; i < nSamp; i++) {
        if (samp[i].t >= 1500) break;
        for (int w = 0; w < 2; w++) {
          float v = w ? samp[i].c : samp[i].b;
          if (rise[w] < 0 && v >= 225) rise[w] = samp[i].t;
          peak[w] = fmaxf(peak[w], v);
        }
        if (samp[i].t >= 1000) { mean[0] += samp[i].b; mean[1] += samp[i].c; nm++; }
      }
      if (nm) { mean[0] /= nm; mean[1] /= nm; }
      for (int w = 0; w < 2; w++) { rVal[3 * w] = rise[w]; rVal[3 * w + 1] = (peak[w] - 250) / 2.5f; rVal[3 * w + 2] = mean[w]; }
      bool ok = rise[0] > 0 && rise[1] > 0 && rise[0] < 600 && rise[1] < 600 && fabsf(mean[0] - 250) < 25 && fabsf(mean[1] - 250) < 25;
      snprintf(rMsg, sizeof(rMsg), "Target 250 mm/s. Left: 90 %% after %.0f ms, overshoot %.0f %%, holds %.0f. Right: %.0f ms, %.0f %%, %.0f. %s",
               rise[0], rVal[1], mean[0], rise[1], rVal[4], mean[1],
               ok ? "Good." : "Slow or off target: check ENC_CPR / KFF / PWM_MIN, or a wheel rubbing (-1 ms = never reached 225).");
      finish(ok);
    } else snprintf(rMsg, sizeof(rMsg), "step... L %.0f R %.0f mm/s", vMeasL, vMeasR);
  } else if (routine == R_TURN90) {
    // gyro turn +90, pause, back to 0
    float tgt = rPhase == 0 ? 90 : 0;
    float err = tgt - dyaw;
    if (dyaw < -20 || dyaw > 120 || (t > 3000 && rPhase == 0 && fabsf(dyaw) < 5)) {   // v4.6: wrong way / not turning
      snprintf(rMsg, sizeof(rMsg), "STOPPED: told to turn LEFT but the gyro saw %.0f deg (encoders %.0f deg). Wheels and gyro disagree: "
               "left / right swapped (Tests > 2: Swap left / right) or the gyro is upside down.", dyaw, encYaw);
      finish(false); return;
    }
    addSample((int)(dyaw * 10), (int)(tele.gz * 572.958f), (int)(encYaw * 10), 0);
    if (rPhase < 2 && fabsf(err) < 0.7f && fabsf(tele.gz * 57.3f) < 3) {
      if (rPhase == 0) { rVal[0] = dyaw; rVal[1] = encYaw; }
      else { rVal[2] = dyaw; rVal[3] = encYaw; }
      rPhase++; rTp = millis();
    }
    if (rPhase == 2 || t > 12000) {
      cmd.vL = cmd.vR = 0;
      float ratio = fabsf(rVal[0]) > 1 ? rVal[1] / rVal[0] : 0;
      snprintf(rMsg, sizeof(rMsg), "Gyro turn: +%.1f deg (encoders saw %.1f), back to %.1f deg (encoders %.1f). Encoder/gyro = %.2f "
               "(1.00 ideal; > 1 = wheels slip or HALF_TRACK too small, < 1 = ENC_CPR too big). %s",
               rVal[0], rVal[1], rVal[2], rVal[3], ratio, t > 12000 ? "TIMED OUT." : "");
      finish(t <= 12000 && fabsf(rVal[2]) < 2);
      return;
    }
    float w = constrain(err * 2.5f, -90.0f, 90.0f);
    if (fabsf(w) < 12 && fabsf(err) >= 0.7f) w = err > 0 ? 12 : -12;
    if (fabsf(err) < 0.7f) w = 0;
    int16_t v = (int16_t)(w * PI / 180 * HALF_TRACK * 1000);
    cmd.vL = -v; cmd.vR = v;
    snprintf(rMsg, sizeof(rMsg), "turning to %.0f... %.1f deg", tgt, dyaw);
  } else if (routine == R_DRIFT) {
    cmd.vL = cmd.vR = 0;
    addSample((int)(dyaw * 10), (int)(tele.gz * 572.958f), 0, 0);
    rAcc[0] += tele.gz * 57.2958f; rAcc[1] += tele.gz * 57.2958f * tele.gz * 57.2958f; rN++;
    if (t >= 10000) {
      float mean = rAcc[0] / rN, sd = sqrtf(fmaxf(0, rAcc[1] / rN - mean * mean));
      rVal[0] = dyaw * 6; rVal[1] = sd;
      snprintf(rMsg, sizeof(rMsg), "Robot still 10 s: yaw moved %.2f deg = %.1f deg/min, rate noise %.2f deg/s. %s", dyaw, dyaw * 6, sd,
               fabsf(dyaw * 6) < 2 ? "Good." : "Too much drift: keep it still, then press 'Re-measure gyro bias' (Drive tab).");
      finish(fabsf(dyaw * 6) < 2);
    } else snprintf(rMsg, sizeof(rMsg), "keep the robot still... %lu s", (unsigned long)(t / 1000));
  } else if (routine == R_VERIFY) {
    // closed loop 150 mm/s for 1 s: both wheels must count up and nothing may trip
    cmd.vL = cmd.vR = t < 1000 ? 150 : 0;
    if (t >= 1400) {
      float l = tele.encL - rEnc0L, r = tele.encR - rEnc0R;
      rVal[0] = l; rVal[1] = r;
      bool ok = l > 100 && r > 100;
      snprintf(rMsg, sizeof(rMsg), "Forward 1 s at 150 mm/s: left %+.0f, right %+.0f counts (%.0f / %.0f mm). %s", l, r, dl, dr,
               ok ? "PASS: both wheels drive forward and count up. Now check by eye that the robot went FORWARD."
                  : "FAIL: a wheel counted down or did not move. Run the direction check again.");
      finish(ok);
    }
  }
}

// called for every telemetry frame (50 Hz): speeds, routines, deadman, command out, log
void onTelemetry() {
  uint32_t now = millis();
  if (prevEncMs) {
    float dt = (now - prevEncMs) / 1000.0f;
    if (dt > 0.005f) {
      vMeasL = 0.6f * vMeasL + 0.4f * (tele.encL - prevEncL) * mmPerTick() / dt;
      vMeasR = 0.6f * vMeasR + 0.4f * (tele.encR - prevEncR) * mmPerTick() / dt;
    }
  }
  prevEncL = tele.encL; prevEncR = tele.encR; prevEncMs = now;
  static uint32_t lastMegaMs = 0, lastFrameAt = 0;
  if (lastMegaMs > 2000 && tele.ms + 1000 < lastMegaMs) { megaResets++; megaResetAt = now; Serial.println("Mega restarted (its clock went back)"); }
  if (lastFrameAt && now - lastFrameAt > 500) linkDrops++;
  lastMegaMs = tele.ms; lastFrameAt = now;
  if (routine != R_NONE) routineStep();
  else if (now - rawMs <= DEADMAN_MS) { rawMode = true; cmd.vL = rawL; cmd.vR = rawR; }      // page: raw PWM held
  else if (now - webCmdMs > DEADMAN_MS) { rawMode = false; cmd.vL = cmd.vR = 0; }
  else { rawMode = false; cmd.vL = webVL; cmd.vR = webVR; }
  cmd.ctl = ctlEdge | (rawMode ? CTL_RAW_PWM : 0) | (fullOn() ? CTL_SERVO_FULL : 0);
  sendFrame(PKT_COMMAND, &cmd, sizeof(cmd));
  ctlEdge = 0;
  if (logOn && logBuf) {
    logBuf[logRows] = {tele, cmd.vL, cmd.vR, cmd.servoL, cmd.servoR};
    if (++logRows >= logWant) logOn = false;
  }
}

// ---------------------------------------------------------------- web API (same as tools/testbench_sim)
String jarr(const uint16_t *a, int n) { String s = "["; for (int i = 0; i < n; i++) { if (i) s += ","; s += a[i]; } return s + "]"; }
String jarr16(const int16_t *a, int n) { String s = "["; for (int i = 0; i < n; i++) { if (i) s += ","; s += a[i]; } return s + "]"; }
String jf3(const float *a) { char b[64]; snprintf(b, sizeof(b), "[%.0f,%.0f,%.0f]", a[0], a[1], a[2]); return b; }
int argi(const char *k, int d) { return web.hasArg(k) ? web.arg(k).toInt() : d; }

void hState() {
  float fr, fg, fb;
  uint16_t cf[4];
  memcpy(cf, (const void *)tele.tcsFloor, sizeof(cf));
  tcsRGB(cf, cal.whiteF, fr, fg, fb);
  static uint32_t lastFrames = 0, lastT = 0, camFps = 0;
  if (millis() - lastT >= 1000) { camFps = camFrames - lastFrames; lastFrames = camFrames; lastT = millis(); }
  uint16_t us[2], tof[8], line[8];
  memcpy(us, (const void *)tele.us, sizeof(us)); memcpy(tof, (const void *)tele.tof, sizeof(tof)); memcpy(line, (const void *)tele.line, sizeof(line));
  char b[700];
  String s;
  s.reserve(2000);
  snprintf(b, sizeof(b), "{\"fw\":\"test bench v4.6\",\"ms\":%lu,\"link\":{\"ok\":%s,\"fps\":%lu,\"bad\":%lu,\"age\":%lu},"
           "\"enc\":[%ld,%ld],\"v\":[%d,%d],\"yaw\":%.2f,\"gz\":%.2f,\"vbat\":%u,\"keys\":%u,\"flags\":%u,",
           (unsigned long)tele.ms, (millis() - teleMs < 300) ? "true" : "false", (unsigned long)teleFps, (unsigned long)teleBad,
           (unsigned long)(millis() - teleMs), (long)tele.encL, (long)tele.encR, (int)vMeasL, (int)vMeasR,
           tele.yaw * 57.2958f, tele.gz * 57.2958f, tele.vbat_mv, tele.keys, tele.flags);
  s += b;
  s += "\"us\":" + jarr(us, 2) + ",\"tof\":" + jarr(tof, 8) + ",\"line\":" + jarr(line, 8);
  s += ",\"tcsFloor\":" + jarr(cf, 4);
  snprintf(b, sizeof(b), ",\"floorRGB\":[%.0f,%.0f,%.0f],\"floorCls\":%d,"
           "\"diag\":{\"bits\":%u,\"swap\":%u,\"gflip\":%u,\"ver\":%u,\"mA\":[%u,%u],\"pwm\":[%d,%d]},\"raw\":%s,\"tilt\":%d,"
           "\"cmd\":{\"vl\":%d,\"vr\":%d,\"sl\":%u,\"sr\":%u,\"out\":%u},\"cam\":{\"ok\":%s,\"pid\":%u,\"fps\":%lu},\"psram\":%u,",
           fr, fg, fb, classifyTcs(fr, fg, fb), tele.diag[0] & 0xFF, (tele.diag[0] & DIAG_SWAP) ? 1 : 0, (tele.diag[0] & DIAG_GYROFLIP) ? 1 : 0, DIAG_VER(tele.diag[0]), tele.diag[1], tele.diag[2],
           diagPwm(0), diagPwm(1), rawMode ? "true" : "false", tiltDeg, cmd.vL, cmd.vR, cmd.servoL, cmd.servoR, cmd.out,
           camOk ? "true" : "false", camPID, (unsigned long)camFps, (unsigned)ESP.getPsramSize());
  s += b;
  snprintf(b, sizeof(b), "\"routine\":{\"name\":\"%s\",\"running\":%s,\"result\":%s,\"msg\":\"%s\",\"val\":[%.3f,%.3f,%.3f,%.3f,%.3f,%.3f],\"samples\":%d},"
           "\"log\":{\"on\":%s,\"rows\":%d},\"cal\":{\"cpr\":%.1f,\"lens\":%.4f,\"grip\":[%u,%u,%u,%u],\"tofo\":",
           rName, routine != R_NONE ? "true" : "false", rResult ? "true" : "false", rMsg, rVal[0], rVal[1], rVal[2], rVal[3], rVal[4], rVal[5],
           nSamp, logOn ? "true" : "false", logRows, cal.cpr, cal.lens, cal.grip[0], cal.grip[1], cal.grip[2], cal.grip[3]);
  s += b;
  s += jarr16(cal.tofo, 8) + ",\"whiteF\":" + jf3(cal.whiteF) + "}";
  snprintf(b, sizeof(b), ",\"servo\":{\"tgt\":[%d,%d,%d],\"full\":%s,\"spd\":%d},\"resets\":{\"s3\":\"%s\",\"up\":%lu,\"mega\":%lu,"
           "\"megaAgo\":%ld,\"megaUp\":%lu,\"drops\":%lu},\"net\":{\"home\":%s,\"ip\":\"%s\",\"rssi\":%d}}",
           tgtL, tgtR, tgtT, fullOn() ? "true" : "false", servoSpd, s3Reset, (unsigned long)(millis() / 1000), (unsigned long)megaResets,
           megaResets ? (long)((millis() - megaResetAt) / 1000) : -1L, (unsigned long)(tele.ms / 1000), (unsigned long)linkDrops,
           homeWifi ? "true" : "false", ipStr().c_str(), homeWifi ? (int)WiFi.RSSI() : 0);
  s += b;
  web.send(200, "application/json", s);
}
void hCmd() {
  webVL = constrain(argi("vl", 0), -V_LIMIT, V_LIMIT);
  webVR = constrain(argi("vr", 0), -V_LIMIT, V_LIMIT);
  // v4.6f servos: 255 = off (limp); full=1 (sent every 100 ms) allows 0..180, else grip 0..55 / lift 0..40 / tilt 60..90
  if (argi("full", 0)) fullMs = millis();
  if (web.hasArg("spd")) servoSpd = constrain(argi("spd", 90), 0, 600);
  if (web.hasArg("sl")) tgtL = clampServo(argi("sl", 0), 0, GRIP_MAX);     // grip (bigger = more open, 0 = closed)
  if (web.hasArg("sr")) tgtR = clampServo(argi("sr", 0), 0, LIFT_MAX);     // lift (0 = down, bigger = up)
  if (web.hasArg("tilt")) tgtT = clampServo(argi("tilt", TILT_MAZE), TILT_MIN, TILT_MAX);   // 108 = maze view, 79 = level, 60 = up
  if (routine != R_WB) cmd.out = argi("out", cmd.out) & 0x1F;
  webCmdMs = millis();
  if ((webVL || webVR) && routine != R_NONE) stopRoutine("stopped: you took over the wheels");
  web.send(200, "text/plain", "ok");
}
void hServoOff() { tgtL = tgtR = tgtT = SERVO_OFF; servoTick(); web.send(200, "text/plain", "servos off"); }
void hStop() { webVL = webVR = 0; rawL = rawR = 0; rawMs = 0; stopRoutine("STOPPED"); web.send(200, "text/plain", "stopped"); }
void hCtl() {
  if (argi("zero", 0)) ctlEdge |= CTL_ZERO_ODOM;
  if (argi("gyro", 0)) ctlEdge |= CTL_GYRO_CAL;
  web.send(200, "text/plain", "ok");
}
// raw motor PWM while the page holds a button (deadman 0.3 s): /api/raw?l=-255..255&r=-255..255
void hRaw() {
  if (routine != R_NONE) stopRoutine("stopped: raw motor test");
  rawL = constrain(argi("l", 0), -PWM_LIMIT, PWM_LIMIT); rawR = constrain(argi("r", 0), -PWM_LIMIT, PWM_LIMIT);
  rawMs = millis();
  web.send(200, "text/plain", "ok");
}
// wheel direction bits to the Mega: /api/dir?bits=0..15&save=1
void hDir() {
  if (DIAG_VER(tele.diag[0]) < 46) { web.send(409, "text/plain", "the Mega runs an old mega_body (no direction bits): flash mega_body v4.6"); return; }
  sendDir((uint8_t)argi("bits", curBits()), argi("save", 0) != 0, (uint16_t)cal.cpr);
  web.send(200, "text/plain", "sent");
}
// chart samples of the last routine
void hRdata() {
  String s;
  s.reserve(nSamp * 34 + 100);
  s = "{\"name\":\""; s += rName; s += "\",\"cols\":\""; s += sampCols; s += "\",\"rows\":[";
  char b[48];
  for (int i = 0; i < nSamp; i++) {
    snprintf(b, sizeof(b), "%s[%d,%d,%d,%d,%d,%d]", i ? "," : "", samp[i].t, samp[i].a, samp[i].b, samp[i].c, samp[i].d, samp[i].e);
    s += b;
  }
  s += "]}";
  web.send(200, "application/json", s);
}
void hFrame() {
  static uint8_t out[4 + 160 * 120 * 2];
  int w, h;
  portENTER_CRITICAL(&camMux);
  w = camFW; h = camFH;
  out[0] = w & 0xFF; out[1] = w >> 8; out[2] = h & 0xFF; out[3] = h >> 8;
  if (camFull) memcpy(out + 4, camFull, w * h * 2);
  portEXIT_CRITICAL(&camMux);
  web.send_P(200, "application/octet-stream", (const char *)out, 4 + w * h * 2);
}
void hCamReg() {   // live camera tuning: write one OV7670 register (write-only bus; 0x12 = reset is refused)
  sensor_t *sn = esp_camera_sensor_get();
  if (!camOk || !sn) { web.send(500, "text/plain", "no camera"); return; }
  int r = strtol(web.arg("r").c_str(), nullptr, 0), v = strtol(web.arg("v").c_str(), nullptr, 0);
  if (r < 0 || r > 0xC9 || v < 0 || v > 255 || r == 0x12) { web.send(400, "text/plain", "bad"); return; }
  SCCB_Write(sn->slv_addr, (uint8_t)r, (uint8_t)v);
  web.send(200, "text/plain", "ok");
}
void hGrid() {
  static uint16_t g[CAM_W * CAM_H];
  portENTER_CRITICAL(&camMux);
  memcpy(g, camGridBuf, sizeof(g));
  portEXIT_CRITICAL(&camMux);
  String s;
  s.reserve(CAM_W * CAM_H * 7 + 200);
  s = "{\"w\":48,\"h\":32,\"px\":[";
  char cls[CAM_W * CAM_H + 1];
  for (int i = 0; i < CAM_W * CAM_H; i++) {
    if (i) s += ",";
    s += g[i];
    float r, gg, b; camRGB(g[i], cal.cam, r, gg, b);
    int k = classify(r, gg, b);
    cls[i] = k == BLUE ? 'B' : k == GREEN ? 'G' : k == FLOOR ? 'F' : '.';
  }
  cls[CAM_W * CAM_H] = 0;
  char b[160];
  snprintf(b, sizeof(b), "],\"cls\":\"%s", "");
  s += b; s += cls;
  float crop = CROP_FOV < cal.lens ? CROP_FOV : cal.lens;
  snprintf(b, sizeof(b), "\",\"gain\":[%.3f,%.3f,%.3f],\"lens\":%.4f,\"crop\":%.4f}", cal.cam.r, cal.cam.g, cal.cam.b, cal.lens, crop);
  s += b;
  web.send(200, "application/json", s);
}
void hRoutine() {
  String nm = web.arg("name");
  if (DIAG_VER(tele.diag[0]) < 46 && !(nm == "wb") && !(nm == "drift")) {
    web.send(409, "text/plain", "flash mega_body v4.6 first"); return;
  }
  webVL = webVR = 0; rawMs = 0;
  startRoutine(nm, argi("side", 0));
  web.send(200, "text/plain", "ok");
}
void hSet() {
  String k = web.arg("key");
  if (k == "cpr") {
    cal.cpr = constrain(web.arg("val").toFloat(), 100.0f, 20000.0f);
    if (DIAG_VER(tele.diag[0]) >= 46) sendDir(curBits(), true, (uint16_t)(cal.cpr + 0.5f));   // the Mega's speed loop too
  }
  else if (k == "lens") cal.lens = constrain(web.arg("val").toFloat(), 0.2f, 2.5f);
  else if (k == "grip") { int i = argi("i", -1); if (i >= 0 && i < 4) cal.grip[i] = constrain(argi("val", 0), 0, i == 0 ? GRIP_LOW_MAX : i == 1 ? GRIP_MAX : LIFT_MAX); }   // open is used with the lift down: <= 30
  else { web.send(400, "text/plain", "unknown key"); return; }
  calSave();
  web.send(200, "text/plain", "saved");
}
void hTofZero() {
  int i = argi("i", -1), ref = argi("ref", 100);
  if (i < 0 || i > 7 || tele.tof[i] >= 1200) { web.send(400, "text/plain", "no reading"); return; }
  cal.tofo[i] = (int16_t)(ref - (int)tele.tof[i]);
  calSave();
  web.send(200, "text/plain", "saved");
}
void hLog() {
  if (!logBuf) { web.send(500, "text/plain", "no PSRAM"); return; }
  logWant = constrain(argi("secs", 30), 1, 60) * 50;
  logRows = 0; logOn = true;
  web.send(200, "text/plain", "recording");
}
void hLogCsv() {
  web.setContentLength(CONTENT_LENGTH_UNKNOWN);
  web.send(200, "text/csv", "");
  web.sendContent("ms,encL,encR,yaw_deg,gz_dps,us_f,us_b,tof_f,tof_fl,tof_fr,tof_lf,tof_lr,tof_rf,tof_rr,tof_b,"
                  "q1,q2,q3,q4,q5,q6,q7,q8,fR,fG,fB,fC,diag_bits,mA_L,mA_R,pwm_LR,vbat_mv,keys,flags,cmd_vl,cmd_vr,servo_l,servo_r\n");
  char b[320];
  for (int i = 0; i < logRows; i++) {
    const Telemetry &t = logBuf[i].t;
    int n = snprintf(b, sizeof(b), "%lu,%ld,%ld,%.2f,%.2f,%u,%u", (unsigned long)t.ms, (long)t.encL, (long)t.encR,
                     t.yaw * 57.2958f, t.gz * 57.2958f, t.us[0], t.us[1]);
    for (int k = 0; k < 8; k++) n += snprintf(b + n, sizeof(b) - n, ",%u", t.tof[k]);
    for (int k = 0; k < 8; k++) n += snprintf(b + n, sizeof(b) - n, ",%u", t.line[k]);
    for (int k = 0; k < 4; k++) n += snprintf(b + n, sizeof(b) - n, ",%u", t.tcsFloor[k]);
    for (int k = 0; k < 4; k++) n += snprintf(b + n, sizeof(b) - n, ",%u", t.diag[k]);
    snprintf(b + n, sizeof(b) - n, ",%u,%u,%u,%d,%d,%u,%u\n", t.vbat_mv, t.keys, t.flags, logBuf[i].vl, logBuf[i].vr,
             logBuf[i].sl, logBuf[i].sr);
    web.sendContent(b);
  }
  web.sendContent("");
}

// ---------------------------------------------------------------- Wi-Fi (v4.6f: home network first, like the fun sketch)
void wifiStart() {
#ifdef HOME_WIFI_SSID
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("guardianbot-brain");
  WiFi.begin(HOME_WIFI_SSID, HOME_WIFI_PASS);
  showText("TEST BENCH", "joining home Wi-Fi");
  for (uint32_t t0 = millis(); WiFi.status() != WL_CONNECTED && millis() - t0 < 10000;) { linkPoll(); delay(50); }
  homeWifi = WiFi.status() == WL_CONNECTED;
  if (homeWifi) WiFi.setSleep(false);
  else { WiFi.disconnect(true); Serial.println("home Wi-Fi not found in 10 s - own network " + String(AP_SSID)); }
#endif
  if (!homeWifi) { WiFi.mode(WIFI_AP); WiFi.softAP(AP_SSID, AP_PASS); }
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  Serial.begin(115200);
  Link.setRxBufferSize(1024);
  Link.begin(LINK_BAUD, SERIAL_8N1, LINK_RX_PIN, LINK_TX_PIN);
  calLoad();
  s3Reset = resetName(esp_reset_reason());
  cmd.servoL = cmd.servoR = SERVO_OFF;                    // v4.6f: claw limp until the page switches it on
  ledcAttach(TILT_PIN, 50, 14);
  tiltOut(TILT_MAZE);                                     // camera at the maze view
  camFull = (uint16_t *)heap_caps_malloc(160 * 120 * 2, MALLOC_CAP_SPIRAM);
  logBuf = (LogRow *)heap_caps_malloc(sizeof(LogRow) * LOG_MAX, MALLOC_CAP_SPIRAM);
  camOk = camBegin();
  if (camOk) xTaskCreatePinnedToCore(cameraTask, "cam", 4096, nullptr, 1, nullptr, 0);
  Serial.printf("test bench: PSRAM %u bytes, camera %s (PID 0x%02X)\n", (unsigned)ESP.getPsramSize(), camOk ? "ok" : "NOT FOUND", camPID);
  wifiStart();
  web.on("/", []() { web.send_P(200, "text/html", INDEX_HTML); });
  web.on("/api/state", hState);
  web.on("/api/cmd", hCmd);
  web.on("/api/stop", hStop);
  web.on("/api/servooff", hServoOff);
  web.on("/api/ctl", hCtl);
  web.on("/api/frame", hFrame);
  web.on("/api/grid", hGrid);
  web.on("/api/camreg", hCamReg);
  web.on("/api/routine", hRoutine);
  web.on("/api/set", hSet);
  web.on("/api/tofzero", hTofZero);
  web.on("/api/log", hLog);
  web.on("/api/log.csv", hLogCsv);
  web.on("/api/raw", hRaw);
  web.on("/api/dir", hDir);
  web.on("/api/rdata", hRdata);
  web.begin();
  ArduinoOTA.setHostname("guardianbot-brain");       // v4.6f: same name as the brain web build and the fun sketch:
                                                      // envs *_ota (192.168.4.1) or *_ota_home (home Wi-Fi) upload any of them
  ArduinoOTA.setPassword("aprobotix26");
  ArduinoOTA.onStart([]() { stopRoutine("OTA update"); rawMs = 0; webCmdMs = 0; cmd.vL = cmd.vR = 0; showText("OTA UPDATE", "do not switch off"); });
  ArduinoOTA.begin();
  Serial.printf("test bench page: http://%s (%s)\n", ipStr().c_str(), homeWifi ? "home Wi-Fi" : AP_SSID);
}

void loop() {
  linkPoll();
  web.handleClient();
  if (routine == R_NONE) ArduinoOTA.handle();
  static uint32_t lastServo = 0;
  if (millis() - lastServo >= 20) { lastServo = millis(); servoTick(); }
  static uint32_t lastS = 0, lastCount = 0;
  if (millis() - lastS >= 1000) {
    teleFps = teleCount - lastCount; lastCount = teleCount; lastS = millis();
    char l2[22];
    snprintf(l2, sizeof(l2), "%s %s", ipStr().c_str(), homeWifi ? "" : (WiFi.softAPgetStationNum() ? "PAGE" : ""));
    showText("TEST FIRMWARE WIFI ON", l2);
    if (millis() - teleMs > 1000) Serial.println("no telemetry from the Mega - check the link cable");
    // v4.6c: once the Mega answers, give it the saved encoder counts per turn (its speed loop uses them)
    static bool cprSent = false;
    if (!cprSent && millis() - teleMs < 300 && DIAG_VER(tele.diag[0]) >= 46) { sendDir(curBits(), true, (uint16_t)(cal.cpr + 0.5f)); cprSent = true; }
  }
  delay(1);
}
