// =============================================================================
// GuardianBot v4.6 - ESP32-S3 N16R8 "brain + eye" firmware (OV7670 camera on an SG90 tilt servo)
// PeraBots 2026 University Category, Final Round - The Nine Seals of Pera
//
// One ESP32-S3 (dual core, 8 MB octal PSRAM) with an OV7670 camera on the mast is the whole brain:
//   core 0: camera task - grabs 160x120 RGB565 frames, crops them to CAM_FOV and averages them to the
//           48x32 grid that the maze code projects onto the floor
//   core 1: the mission - a line-by-line port of simulation/controllers/main_controller
// The Arduino Mega 2560 does all real-time I/O and sends a telemetry frame every 20 ms
// (one frame = one step()). The brain sends wheel speeds, servo angles and OLED text back.
//
//   Section 1  occupancy grid (2 cm) from 8 VL53L0X + 2 HC-SR04, A* with a clearance cost,
//              straight 45-degree segments, wall-based position fixes
//   Section 2  9x4 maze: wall voting from every ray, heading fix from the side ToF pairs,
//              camera + floor TCS3200 tile votes, Dijkstra over (cell, heading) that only goes
//              where it can SEE possible dead ends, biased towards the exit
//   Section 3  clue decoding (tiles + turns of the shortest path), Lo Shu board, line following
//              on the QTR-8RC with crossing fixes, rear-pocket pick and place, ToF board
//              inspection, front TCS3200 colour check
//
// Keypad (on the Mega): K1 START (detects START area or maze entrance)   K2 same as K1
//                       K3 Section 3 restart with the clues saved in flash
//                       K4 CAL: white-balance both TCS3200 AND the camera (white paper under / in front)
// Board: "ESP32S3 Dev Module" (Arduino-ESP32 core 3.x): Flash Size 16MB, PSRAM "OPI PSRAM",
//        USB CDC On Boot "Enabled" (log on the USB-C "USB" port at 115200). Wi-Fi/BT never started.
// The web test page is a SEPARATE firmware (esp32s3_testbench): never flash it for a competition run.
// =============================================================================
#include <Arduino.h>
#include <Preferences.h>
#include <math.h>
#include <string.h>
#include "protocol.h"
#include "config.h"
#include "geometry_types.h"
#ifndef SIL
#include "esp_heap_caps.h"
#include "esp_system.h"   // v4.6f: esp_reset_reason() in the start-up log
// v4.6s (robot 10 Dec, run 6): the S3 restarted with "CRASH (panic)" in Section 1. Everything runs on the Arduino
// loop task (8 KB stack by default), and the web page handlers run deep inside it (runS1 -> step -> webPoll ->
// WebServer -> lwIP). A stack overflow is the likeliest panic: give it 16 KB. The web build records the lowest
// free stack / heap and prints them after a crash (web_debug.h).
#ifdef SET_LOOP_TASK_STACK_SIZE
SET_LOOP_TASK_STACK_SIZE(16 * 1024);
#endif
#endif
#include "cam_ov7670.h"

#define PI_F  3.14159265f
#define HP_F  1.57079633f

HardwareSerial Link(2);
void show(const char *l1, const char *l2);
#ifdef WEB_DEBUG
// test build only (web_debug.h): Wi-Fi page with the Section 1 map, path, sensors and log
void webLog(const char *s); void webPoll(); void webSetState(const char *s); void webBegin(); void webLogLastStop();
bool webRunning = false; uint32_t lastTeleMs = 0;
int webLegs = 0, webReplans = 0, webSpins = 0;
volatile bool webStartReq = false, webStopReq = false;
volatile int webTurnReq = 0;                   // v4.6g "Test turn" button: degrees to turn on the spot (0 = none)
volatile int webDriveReq = 0;                  // v4.6s truth test: drive straight this many mm (- = back)
volatile int webWheelMs = 0; volatile float webWheelL = 0, webWheelR = 0;   // v4.6s: wheel speed test (m/s, wheels in the air)
bool webS1Only = false;                        // stop after Section 1 (do not go on into the maze)
#define WEB_LINK_OK() (millis() - lastTeleMs < 400)   // a macro, not a function: a function here would make the
                                                      // .ino converter put every prototype above the struct types
#endif
#ifdef WEB_DEBUG
#define S1_LOG                   // Section 1 log lines (legs, no-path spins, stuck 3 legs)
#endif
#ifdef SIL
HardwareSerial CamPipe(3);       // software-in-the-loop: Webots camera frames arrive on a pipe
#ifndef WEB_DEBUG
#define S1_LOG                   // SIL: the same Section 1 log lines as the web test build (sil_s1.py counts them)
int webLegs = 0, webReplans = 0, webSpins = 0;
#endif
#endif

// big buffers go to the 8 MB PSRAM of the N16R8 (internal RAM is too small for the 2 cm A* grid)
void *bigAlloc(size_t n) {
#ifndef SIL
  void *p = heap_caps_malloc(n, MALLOC_CAP_SPIRAM);
  if (p) return p;
#endif
  return malloc(n);
}
Preferences prefs;

// ============================================================ state
float px = START_X, py = START_Y, yaw = HP_F, yawOff = HP_F;
float yawG = 0, lastTeleYaw = 0;               // v4.6r: Mega gyro heading with the per-direction scale (config.h GYRO_K_*)
float tSim = 0;
float D[N_SENS];
bool rangeFresh[N_SENS];
uint32_t rangeVoteMs[N_SENS];
void updateRanges(const Telemetry &t) {
  // Build 51 returns conversion freshness in the unused rear sonar slot on request.
  const bool tagged = (t.us[1] & RANGE_TAG_MASK) == RANGE_TAG;
  D[US_FRONT] = t.us[0] / 1000.0f;
  D[US_BACK] = tagged ? 2.50f : t.us[1] / 1000.0f;
  for (int n = 0; n < N_SENS; ++n) {
    if (n >= TOF_FRONT) {
      const int i = n - TOF_FRONT, mm = t.tof[i];
      D[n] = mm < 30 || mm >= 1200 ? 1.20f : fmaxf(0.001f, (mm + TOF_OFF_MM[i]) * 0.001f);
    }
    // Legacy senders do not distinguish conversions. Rate-limit their votes.
    if (tagged) rangeFresh[n] = n == US_FRONT ? (t.us[1] & RANGE_SONAR) != 0 :
                                 (n >= TOF_FRONT && (t.us[1] & (1u << (n - TOF_FRONT))));
    else rangeFresh[n] = (uint32_t)(t.ms - rangeVoteMs[n]) >= 40;
    if (rangeFresh[n]) rangeVoteMs[n] = t.ms;
  }
}
float GSV[N_GS];
Telemetry tele;
bool haveTele = false;
int32_t lastEncL = 0, lastEncR = 0;
bool firstStep = true;
float lastL = 0, lastR = 0;          // commanded wheel speeds, m/s
static constexpr uint8_t LIFT_REST_OFFSET = 5;  // Degrees above the calibrated down position at startup.
Command out = {0, 0, GRIP_CLOSED, LIFT_REST_OFFSET, 0, 0};
float whiteF[3] = {TCS_WHITE_DEFAULT, TCS_WHITE_DEFAULT, TCS_WHITE_DEFAULT};
float whiteX[3] = {TCS_WHITE_DEFAULT, TCS_WHITE_DEFAULT, TCS_WHITE_DEFAULT};   // TCS white balance (counts on white)
void (*senseHook)() = nullptr;
CamGain camGain;                     // camera white balance (K4 on white paper)

// ---- camera frames
uint16_t camImg[CAM_W * CAM_H];
bool camNew = false;
// 12 Dec (team: "remove the camera completely from Section 2"): true while Section 2 runs - the camera task grabs no
// frames and look() uses none. Section 1 (box check) and Section 3 (board look) keep the camera.
volatile bool camPause = false;
uint32_t camFrames = 0;
uint16_t camHi[CAM_HI_W * CAM_HI_H];  // Fix 4: 96 x 64 grid for the Section 3 board look (made only on request)
bool camHiNew = false;
volatile bool camHiReq = false;
#ifdef SIL
void camPoll() {                 // SIL: 'V' frames (48 x 32) and 'W' frames (96 x 64, board look) on a pipe
  static uint8_t buf[CAM_HI_W * CAM_HI_H * 2];
  static uint8_t st = 0, sum = 0, type = 0;
  static uint16_t len = 0, pos = 0;
  while (CamPipe.available()) {
    uint8_t b = CamPipe.read();
    switch (st) {
      case 0: if (b == 0xA5) st = 1; break;
      case 1: st = (b == 0x5A) ? 2 : 0; break;
      case 2: if (b == 'V' || b == 'W') { type = b; sum = b; st = 3; } else st = 0; break;
      case 3: sum += b; st = 4; break;
      case 4: len = b; sum += b; st = 5; break;
      case 5: len |= b << 8; sum += b; pos = 0;
        st = (len == (type == 'V' ? CAM_W * CAM_H * 2 : CAM_HI_W * CAM_HI_H * 2)) ? 6 : 0; break;
      case 6: buf[pos++] = b; sum += b; if (pos >= len) st = 7; break;
      case 7:
        if (b == sum) {
          if (type == 'V') { memcpy(camImg, buf, sizeof(camImg)); camNew = true; camFrames++; }
          else { memcpy(camHi, buf, sizeof(camHi)); camHiNew = true; }
        }
        st = 0; break;
    }
  }
}
#else
// ---- real camera: OV7670 on the S3 (cam_ov7670.h), task on core 0
static uint16_t camGrid[CAM_W * CAM_H];
static volatile bool camGridNew = false;
static uint16_t *camHiGrid = nullptr;          // PSRAM
static volatile bool camHiGridNew = false;
static portMUX_TYPE camMux = portMUX_INITIALIZER_UNLOCKED;
#ifdef WEB_DEBUG
// v4.6x4: full 160 x 120 picture for the /cam page (ported from the test bench), only while the page asks (not in runs)
uint16_t *camFullBuf = nullptr; int camFW = 0, camFH = 0; volatile uint32_t camFullAskMs = 0;
#endif
void cameraTask(void *) {
  static uint16_t grid[CAM_W * CAM_H];
  uint16_t *fo = nullptr; int fw = 0, fh = 0;
#ifdef WEB_DEBUG
  static uint16_t *full = (uint16_t *)heap_caps_malloc(160 * 120 * 2, MALLOC_CAP_SPIRAM);
  if (!camFullBuf) camFullBuf = (uint16_t *)heap_caps_malloc(160 * 120 * 2, MALLOC_CAP_SPIRAM);
#endif
  for (;;) {
    if (camPause) { vTaskDelay(20); continue; }   // Section 2: camera off
#ifdef WEB_DEBUG
    fo = (full && millis() - camFullAskMs < 2000) ? full : nullptr;
#endif
    if (camHiReq && camHiGrid) {                 // board look: one 96 x 64 grid per frame while requested
#ifdef WEB_DEBUG
      static uint16_t *hi = static_cast<uint16_t *>(heap_caps_malloc(CAM_HI_W * CAM_HI_H * sizeof(uint16_t), MALLOC_CAP_SPIRAM));
      if (!hi) { vTaskDelay(5); continue; }
#else
      static uint16_t hi[CAM_HI_W * CAM_HI_H];
#endif
      if (!camGrab(hi, CAM_HI_W, CAM_HI_H, CAM_FOV, LENS_HFOV)) { vTaskDelay(5); continue; }
      portENTER_CRITICAL(&camMux);
      memcpy(camHiGrid, hi, CAM_HI_W * CAM_HI_H * sizeof(uint16_t));
      camHiGridNew = true;
      portEXIT_CRITICAL(&camMux);
      continue;
    }
    if (!camGrab(grid, CAM_W, CAM_H, CAM_FOV, LENS_HFOV, fo, &fw, &fh)) { vTaskDelay(5); continue; }
    portENTER_CRITICAL(&camMux);
    memcpy(camGrid, grid, sizeof(grid));
    camGridNew = true;
#ifdef WEB_DEBUG
    if (fo && camFullBuf && fw * fh <= 160 * 120) { memcpy(camFullBuf, fo, fw * fh * 2); camFW = fw; camFH = fh; }
#endif
    portEXIT_CRITICAL(&camMux);
  }
}
void camPoll() {
  if (camHiGridNew) {
    portENTER_CRITICAL(&camMux);
    memcpy(camHi, camHiGrid, sizeof(camHi));
    camHiGridNew = false;
    portEXIT_CRITICAL(&camMux);
    camHiNew = true;
  }
  if (!camGridNew) return;
  portENTER_CRITICAL(&camMux);
  memcpy(camImg, camGrid, sizeof(camImg));
  camGridNew = false;
  portEXIT_CRITICAL(&camMux);
  camNew = true; camFrames++;
}
#endif

static inline float wrapA(float a) {
  while (a > PI_F) a -= 2 * PI_F;
  while (a < -PI_F) a += 2 * PI_F;
  return a;
}
static inline float clampf(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }

void logf_(const char *fmt, ...) {
  char buf[200];
  va_list ap; va_start(ap, fmt); vsnprintf(buf, sizeof(buf), fmt, ap); va_end(ap);
  Serial.printf("[%7.2f] %s\n", tSim, buf);
#ifdef WEB_DEBUG
  webLog(buf);
#endif
}

// ============================================================ link
// v4.6g (9 Dec 2026): the Mega sends telemetry every 20 ms whatever the brain does. The brain used to take ONE
// packet per step, so every slow step (web page request, log, planning) left packets waiting in the 1024-byte
// buffer, and the brain then ran on old yaw / gyro data for the rest of the run (up to ~12 packets = ~240 ms).
// Turns overshot 24-52 deg. Now every packet already waiting is read and the newest one is used.
// teleFresh = false brings back the old behaviour (web page switch, for before/after tests only).
bool teleFresh = true;
uint16_t teleStale = 0;        // fresh mode: old packets skipped in the last readTelemetry() call
uint16_t teleWait = 0;         // packets still waiting after the last read = how old the data in use is (x 20 ms)
bool readTelemetry(uint32_t timeoutMs) {
#ifdef SIL
  // Webots advances in lockstep with the brain. Host scheduling pauses can exceed
  // the hardware watchdog without any elapsed simulation time or missing packets.
  timeoutMs = max(timeoutMs, uint32_t(5000));
#endif
  static uint8_t buf[128];
  static uint8_t st = 0, type = 0, len = 0, pos = 0;
  uint32_t t0 = millis();
  uint16_t got = 0;
  while (millis() - t0 < timeoutMs) {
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
            static uint16_t lastDiag = 0;                  // v4.6: the Mega stopped a wheel that ran the wrong way
            uint16_t rise = tele.diag[0] & ~lastDiag & (DIAG_RUNAWAY_L | DIAG_RUNAWAY_R);
            lastDiag = tele.diag[0];
            if (rise) logf_("MEGA: %s wheel ran the wrong way and was stopped - check the wheel directions on the test bench",
                            (rise & DIAG_RUNAWAY_L) ? "LEFT" : "RIGHT");
            got++;
            if (!teleFresh) break;
          }
        } break;
      }
      if (got && !teleFresh) break;
    }
    if (got) {                               // fresh: the newest complete packet is in tele (a partial one waits)
      teleStale = got - 1;
      teleWait = Link.available() / (sizeof(Telemetry) + 5);
      return true;
    }
    delay(0);
  }
  return false;
}

void sendCommand() {
  uint8_t f[4 + sizeof(Command) + 1];
  f[0] = 0xA5; f[1] = 0x5A; f[2] = PKT_COMMAND; f[3] = sizeof(Command);
  memcpy(f + 4, &out, sizeof(Command));
  uint8_t s = PKT_COMMAND + sizeof(Command);
  for (uint8_t i = 0; i < sizeof(Command); i++) s += f[4 + i];
  f[4 + sizeof(Command)] = s;
  Link.write(f, sizeof(f));
}

// 12 Dec (team: "use the ESP light and beep everywhere"): non-blocking signals, run from step() so driving never waits.
//   ledSet(r, g, b, ms, blink): S3 board RGB LED (solid or 250 ms blink) for ms;  beep(n): n short beeps (90 ms, 200 ms apart)
//   Meaning: white = start / section change, blue / green = tile or majority or our side, yellow = calibrating, red = problem.
static uint8_t ledR = 0, ledG = 0, ledB = 0; static uint32_t ledStartMs = 0, ledDurMs = 0;
static bool ledActive = false, ledOn = false, ledBlink = false;
static uint8_t buzzLeft = 0; static uint32_t buzzNextMs = 0, buzzEndMs = 0;
void ledSet(uint8_t r, uint8_t g, uint8_t b, uint32_t ms, bool blink) {
  ledR = r; ledG = g; ledB = b; ledDurMs = ms; ledBlink = blink; ledStartMs = millis(); ledActive = true; ledOn = !ledOn;
}
void beep(int n) { buzzLeft = (uint8_t)n; buzzNextMs = millis(); }
#define LED_WHITE 70, 70, 70
#define LED_BLUE 0, 0, 90
#define LED_GREEN 0, 90, 0
#define LED_RED 90, 0, 0
#define LED_YELLOW 80, 60, 0
void ledTileBlink(bool blue) {
  if (blue) ledSet(LED_BLUE, 1500, true); else ledSet(LED_GREEN, 1500, true);
  beep(1);
}
void ledTick() {
  const uint32_t now = millis();
  if (buzzEndMs && now >= buzzEndMs) { out.out &= ~OUT_BUZZER; buzzEndMs = 0; }
  if (buzzLeft && !buzzEndMs && now >= buzzNextMs) { out.out |= OUT_BUZZER; buzzEndMs = now + 90; buzzNextMs = now + 200; buzzLeft--; }
#if defined(RGB_BUILTIN) && !defined(SIL)
  if (!ledActive) return;
  const uint32_t t = now - ledStartMs;
  const bool on = t < ledDurMs && (!ledBlink || (t / 250) % 2 == 0);
  if (on != ledOn) { rgbLedWrite(RGB_BUILTIN, on ? ledR : 0, on ? ledG : 0, on ? ledB : 0); ledOn = on; }
  if (t >= ledDurMs) { ledActive = false; if (ledOn) { rgbLedWrite(RGB_BUILTIN, 0, 0, 0); ledOn = false; } }
#endif
}

// ============================================================ step: one 20 ms control cycle
void step() {
  ledTick();
  out.vL = (int16_t)lroundf(lastL * 1000.0f);
  out.vR = (int16_t)lroundf(lastR * 1000.0f);
  out.ctl |= CTL_RANGE_FRESH;
  sendCommand();
  out.ctl = 0;
  if (!readTelemetry(200)) {
    logf_("link lost - waiting for the Mega");
    out.vL = out.vR = 0;
#ifdef WEB_DEBUG
    while (!readTelemetry(50)) { sendCommand(); camPoll(); webPoll(); }
#else
    while (!readTelemetry(1000)) sendCommand();
#endif
  }
#ifdef WEB_DEBUG
  lastTeleMs = millis();
#endif
  tSim += STEP_S * (1 + teleStale);           // skipped packets are 20 ms each of real time
  if (firstStep) yawG = tele.yaw;
  else { float dy = wrapA(tele.yaw - lastTeleYaw); yawG = wrapA(yawG + dy * (dy > 0 ? GYRO_K_CCW : GYRO_K_CW)); }
  lastTeleYaw = tele.yaw;
  float y2 = wrapA(yawG + yawOff);
  if (!firstStep) {
    float mpt = 2.0f * PI_F * R_WHEEL / ENC_CPR;
    float d = ((tele.encL - lastEncL) + (tele.encR - lastEncR)) * 0.5f * mpt;
    float mid = yaw + wrapA(y2 - yaw) * 0.5f;
    px += d * cosf(mid);
    py += d * sinf(mid);
  }
  firstStep = false;
  lastEncL = tele.encL; lastEncR = tele.encR; yaw = y2;
  updateRanges(tele);
#ifndef SIL
  // Require release once after boot so holding STOP cannot cause a reboot loop.
  static bool stopArmed = false;
  if (!(tele.keys & KEY_CAL)) {
    stopArmed = true;
  } else if (stopArmed) {
    lastL = lastR = 0;
    out.vL = out.vR = 0;
    out.ctl = 0;
    out.out &= ~(OUT_BUZZER | OUT_TCS_FLOOR | OUT_TCS_FRONT);
    sendCommand();
    show("STOPPED BY K4", "Restarting safely");
#if defined(RGB_BUILTIN) && !defined(SIL)
    rgbLedWrite(RGB_BUILTIN, 90, 0, 0);
#endif
    logf_("K4 STOP: wheel commands zeroed");
    for (int i = 0; i < 4; ++i) { delay(20); sendCommand(); }
    ESP.restart();
  }
#endif
  for (int i = 0; i < N_GS; i++) GSV[i] = QTR_TIMEOUT_US - tele.line[i];      // white high, black low
  camPoll();
#ifdef WEB_DEBUG
  webPoll();
#endif
}

float gyroZ() { return tele.gz; }
float rngMax(int n) { return SENS[n].maxr - 0.005f; }

// ============================================================ motion primitives
void wheels(float a, float b) {          // wheel linear speeds m/s with cap and slew
  float big = fmaxf(fabsf(a), fabsf(b));
  if (big > WHEEL_VMAX) { a *= WHEEL_VMAX / big; b *= WHEEL_VMAX / big; }
  // v4.6e: speeding up is limited to WHEEL_ACC, slowing down to WHEEL_BRK (both web sliders)
  float up = WHEEL_ACC * STEP_S, dn = WHEEL_BRK * STEP_S;
  float dA = (fabsf(a) > fabsf(lastL) && a * lastL >= 0) ? up : dn;
  float dB = (fabsf(b) > fabsf(lastR) && b * lastR >= 0) ? up : dn;
  a = clampf(a, lastL - dA, lastL + dA);
  b = clampf(b, lastR - dB, lastR + dB);
  lastL = a; lastR = b;
}
void setVW(float v, float w) {
  if (v != 0) w = fabsf(v) > 0.12f ? clampf(w, -W_RUN, W_RUN) : 0.0f;
  wheels(v - w * HALF_TRACK, v + w * HALF_TRACK);
}
void driveLR(float v, float w) { wheels(v - w * HALF_TRACK, v + w * HALF_TRACK); }

void fullStop() {
  while (fabsf(lastL) > 0.002f || fabsf(lastR) > 0.002f) {
    setVW(0, 0); step();
    if (senseHook) senseHook();
  }
}
void stopNow(int n = 4) { for (int i = 0; i < n; i++) { setVW(0, 0); step(); } }

extern bool carrying;
bool turnTo(float target, float tol = 0.02f) {
  fullStop();
  uint32_t n = 0;
  float wPrev = 0;
  // v4.6g turn report (one log line per turn): peak rate, how far past the target, data age, peak wheel PWM
  float e0 = wrapA(target - yaw), sgn0 = e0 >= 0 ? 1.0f : -1.0f, tStart = tSim;
  float tx0 = px, ty0 = py, yaw0 = yaw;                    // v4.6j: where the turn started
  float pkRate = 0, pkPast = 0;
  uint16_t pkWait = 0, sumStale = 0;
  int pkPwmL = 0, pkPwmR = 0;
  while (true) {
    step();
    if (senseHook) senseHook();
    float e = wrapA(target - yaw);
    pkRate = fmaxf(pkRate, fabsf(gyroZ()));
    pkPast = fmaxf(pkPast, -sgn0 * e);
    if (teleWait > pkWait) pkWait = teleWait;
    sumStale += teleStale;
    int pl = ((int)(tele.diag[3] & 0xFF) - 128) * 2, pr = ((int)(tele.diag[3] >> 8) - 128) * 2;
    if (abs(pl) > abs(pkPwmL)) pkPwmL = pl;
    if (abs(pr) > abs(pkPwmR)) pkPwmR = pr;
#if defined(SIL) && !defined(SIL_ROBOT)
    if (fabsf(e) < tol && fabsf(gyroZ()) < 0.3f) break;
#else
    float tl = fmaxf(tol, TURN_TOL_MIN);
    if (fabsf(e) < tl && fabsf(gyroZ()) < 0.15f) break;
#endif
    if (++n > 600) break;                                  // 8-10 s safety
    float w;
#if defined(SIL) && !defined(SIL_ROBOT)
    if (carrying)    // v4.3: the claw holds the piece by pad friction only: gentle spin-up, lower top speed
      w = fminf(fminf(CARRY_W, sqrtf(2 * CARRY_WACC * fabsf(e))), wPrev + CARRY_WACC * STEP_S);
    else
      w = fminf(TURN_WMAX, sqrtf(2 * TURN_ALPHA * fabsf(e)));
    w = fmaxf(w, 0.5f);
    wPrev = w;
    setVW(0, e > 0 ? w : -w);
#else
    // real robot: proportional on the error a lag ahead, gentle spin-up (and the carry limits when holding a piece)
    float ep = e - gyroZ() * TURN_LEAD;
    w = clampf(TURN_KP * ep, -TURN_WCAP, TURN_WCAP);
    if (carrying) w = clampf(w, -CARRY_W, CARRY_W);
    if (fabsf(e) >= tl && fabsf(w) < TURN_WMIN) w = (e > 0 ? TURN_WMIN : -TURN_WMIN);
    if (fabsf(e) < tl) w = 0;
    float acc = (carrying ? fminf(CARRY_WACC, TURN_ACC) : TURN_ACC) * STEP_S;  // spin-up limit, rad/s per step
    w = clampf(w, wPrev - acc, wPrev + acc);
    wPrev = w;
    setVW(0, w);
#endif
  }
  fullStop();
  // v4.6j: a turn on the spot cannot move the centre more than a pivot round one wheel (HALF_TRACK x angle).
  // Run 9 Dec: pinned against a box, one wheel spun while the other stalled - the average counted as
  // forward driving and put the robot 28 cm too far north (it said "at the gap", it was at y 0.86).
  // 12 Dec (team): "turn slipped - position put back" removed - it moved the believed position (loops afterwards).
  (void)tx0; (void)ty0; (void)yaw0;
  // two lines: the web log keeps about 110 characters per line
  logf_("turn %+.0f deg [%.1f/%.2f %s]: peak %.0f deg/s, past %.1f deg, end %+.1f deg, %.2f s",
        e0 * 57.2958f, TURN_ACC, TURN_WCAP, teleFresh ? "new" : "OLD", pkRate * 57.2958f, pkPast * 57.2958f,
        wrapA(target - yaw) * 57.2958f, tSim - tStart);
  logf_("  data age max %u ms, skipped %u, peak PWM L %d R %d", pkWait * 20u, sumStale, pkPwmL, pkPwmR);
  if (n > 600) { logf_("turn timed out"); return false; }
  return true;
}

void ray(int n, float &ox, float &oy, float &a) {
  float c = cosf(yaw), s = sinf(yaw);
  ox = px + c * SENS[n].x - s * SENS[n].y;
  oy = py + s * SENS[n].x + c * SENS[n].y;
  a = yaw + SENS[n].a;
}
bool nearCardinal(float tol) {
  float k = roundf(yaw / HP_F);
  return fabsf(wrapA(yaw - k * HP_F)) < tol;
}

// ---- Fix 4: camera tilt servo (SG90 / MG90S) on S3 GPIO21; up = rad above the maze view (0 .. TILT_MAX)
float tiltNow = 0;
void tiltSet(float up) {
  up = clampf(up, 0.0f, TILT_MAX);
  tiltNow = up;
#ifdef SIL
  int16_t mrad = (int16_t)lroundf(-up * 1000.0f);   // to the Webots emulator: the S3's own servo pin, not the Mega link
  uint8_t f[7] = {0xA5, 0x5A, 'S', 2, (uint8_t)(mrad & 0xFF), (uint8_t)((uint16_t)mrad >> 8), 0};
  f[6] = (uint8_t)(f[2] + f[3] + f[4] + f[5]);
  Link.write(f, sizeof(f));
#else
  float deg = clampf(TILT_DEG_MAZE + TILT_DIR * up * 57.2958f, TILT_MIN_DEG, TILT_MAX_DEG);   // 9 Dec 2026: 60..115 (79 = level)
  uint32_t us = 500 + (uint32_t)(deg / 180.0f * 2000.0f);
  ledcWrite(TILT_PIN, us * 16383UL / 20000UL);       // 50 Hz, 14-bit
#endif
}
void waitS(float sec) { for (int i = 0; i < (int)(sec / STEP_S); i++) { driveLR(0, 0); step(); } }

// ============================================================ colour
#include "colour.h"   // FLOOR / BLUE / GREEN / JUNK, tcsRGB(), classify(): shared with the test bench
// v4.6x2 (10 Dec 2026, real maze): the shiny green tiles often read grey to the covered TCS (42/48/41, 123/120/100), the
// black floor reads ~15-20 and blue stays clearly blue. In the maze (the only user of floorColour) anything bright that is
// not blue and not white is the green tile.
// The red course markers (entrance / exit pads): same rule floorColour() uses to keep them out of the tile counts.
bool floorIsRed() {
  uint16_t c[4]; memcpy(c, (const void *)tele.tcsFloor, sizeof(c));
  if (!(c[0] || c[1] || c[2] || c[3])) return false;
  float r, g, b; tcsRGB(c, whiteF, r, g, b);
  return r > 65 && r > 1.6f * g && r > 1.6f * b;
}
int floorColour() {
  uint16_t c[4]; memcpy(c, (const void *)tele.tcsFloor, sizeof(c));
  if (!(c[0] || c[1] || c[2] || c[3])) return JUNK;
  float r, g, b; tcsRGB(c, whiteF, r, g, b);
  // Red course markers and bright neutral references never count as green tiles.
  if (r > 65 && r > 1.6f * g && r > 1.6f * b) return FLOOR;
  int k = classifyTcs(r, g, b);
  if (MAZE_TCS_ON_DEMAND) return k;
  float m = fmaxf(r, fmaxf(g, b));
  if (k == JUNK && m < 230 && b < 1.2f * fmaxf(r, g)) k = GREEN;
  return k;
}
int frontColour() { return JUNK; }   // v4.5: no front TCS3200 (telemetry slot is now diag[])

// ============================================================ SECTION 2: maze model
static const int DC[4] = {0, 1, 0, -1}, DR[4] = {1, 0, -1, 0};
static const float HANG[4] = {HP_F, 0.0f, -HP_F, PI_F};
enum { UNK = 0, OPEN = 1, WALL = 2 };
int hz[COLS][ROWS + 1][2], vt[COLS + 1][ROWS][2];
// Track camera and legacy centred floor-sensor evidence independently.
struct TileEvidence {
  int8_t cameraClass, floorClass;
  uint8_t cameraStreak, floorStreak;
  bool floorConfirmed, cameraConfirmed, visit;
};
TileEvidence evidence[COLS][ROWS];
float lastMazeFrame = -100;
bool cameraExploration = false;
float mazeFloorOnSince = 0;
uint8_t camMean[COLS][ROWS][4];
int8_t seen[COLS][ROWS];          // -1 = not decided, else FLOOR/BLUE/GREEN
bool mapDirty = true, exploring = true;
bool rechecking = false;
uint8_t checkedWalls[COLS][ROWS], stalledEdges[COLS][ROWS];
bool connectsToExit[COLS][ROWS], unreadBeyond[COLS][ROWS];
bool mazeVisited[COLS][ROWS];
uint8_t drivenEdges[COLS][ROWS], routeChecked[COLS][ROWS];   // bit h: driven through / measured from the front
int routeChecks = 0, doubtC = -1, doubtR = -1, doubtH = -1;  // doubtC < 0 = no edge waiting for a check
int visitedCells, repeatEntries, lastVisitC, lastVisitR;
bool mazeHaveSample = false;
uint32_t mazeSampleMs = 0;

bool practiceWallLocked(const int *e) {
#ifdef PRACTICE_C4R1_WALL
  return e == vt[4][0];  // Known c4r1-c5r1 wall on the team's practice layout.
#else
  return false;
#endif
}

// A missing floor reading never becomes a fabricated floor vote. A later pass can still see it.
static bool deferredTile[COLS][ROWS];
void mazeInit() {
  memset(deferredTile, 0, sizeof(deferredTile));
  memset(mazeVisited, 0, sizeof(mazeVisited));
  visitedCells = repeatEntries = 0;
  lastVisitC = lastVisitR = -1;
  memset(checkedWalls, 0, sizeof(checkedWalls));
  memset(stalledEdges, 0, sizeof(stalledEdges));
  memset(drivenEdges, 0, sizeof(drivenEdges));
  memset(routeChecked, 0, sizeof(routeChecked));
  routeChecks = 0; doubtC = -1;
  mazeHaveSample = false;
  rechecking = false;
  exploring = true;
  memset(hz, 0, sizeof(hz)); memset(vt, 0, sizeof(vt)); memset(evidence, 0, sizeof(evidence));
  memset(camMean, 0, sizeof(camMean));
  lastMazeFrame = -100;
  cameraExploration = false;
  memset(seen, -1, sizeof(seen));
  for (int c = 0; c < COLS; c++) { hz[c][0][1] = hz[c][ROWS][1] = 999; }
  for (int r = 0; r < ROWS; r++) { vt[0][r][1] = vt[COLS][r][1] = 999; }
  if (practiceWallLocked(vt[4][0])) vt[4][0][1] = 3;
}
int st_(const int *e) { if (e[0] == 0 && e[1] == 0) return UNK; return e[1] > e[0] ? WALL : OPEN; }
int *edgeRef(int c, int r, int h) {
  if (h == 0) return hz[c][r + 1];
  if (h == 2) return hz[c][r];
  if (h == 1) return vt[c + 1][r];
  return vt[c][r];
}
int edge(int c, int r, int h) { return st_(edgeRef(c, r, h)); }
// Keep range votes for later recovery. A blocked passage is not proof of a wall.
bool blockedPassage(int c, int r, int h) {
  return (stalledEdges[c][r] & (1u << h)) != 0;
}
char edgeSymbol(int c, int r, int h) {
  int state = edge(c,r,h);
  if (state == WALL) return '#';
  if (blockedPassage(c,r,h)) return '!';
  return state == OPEN ? 'o' : '-';
}
bool inGrid(int c, int r) { return c >= 0 && c < COLS && r >= 0 && r < ROWS; }
void cellOf(float x, float y, int &c, int &r) { c = (int)floorf((x - MX0) / CELL); r = (int)floorf((y - MY0) / CELL); }
void centre(int c, int r, float &x, float &y) { x = MX0 + (c + 0.5f) * CELL; y = MY0 + (r + 0.5f) * CELL; }
void vote(int *e, bool wall) {
  if (practiceWallLocked(e)) return;
  int b = st_(e);
  e[wall ? 1 : 0]++;
  if (st_(e) != b) mapDirty = true;
}

// 30 Dec (missed wall c6 r3 - c7 r3): a reading a little past a wall line is not proof of an opening (pose + sensor
// error), so it gives no vote. Through a real opening a straight ray reads at least 22 cm further, a diagonal one less.
static const float RAY_WALL = 0.02f, RAY_OPEN = 0.12f, RAY_OPEN_DIAG = 0.08f;
void mazeRay(int n, bool fix) {
  float ox, oy, a; ray(n, ox, oy, a);
  float d = D[n], mx = rngMax(n);
  if (!rangeFresh[n] || !isfinite(d) || d <= TOF_MIN || d >= mx) return;
  if (SENS[n].sonar && (!nearCardinal(0.12f) || d > US_MAP_MAX)) return;
  if (!SENS[n].sonar && d > TOF_MAP_MAX) return;
  float L = d, ux = cosf(a), uy = sinf(a);
  const float open = fminf(fabsf(ux), fabsf(uy)) < 0.35f ? RAY_OPEN : RAY_OPEN_DIAG;
  if (fabsf(ux) > 1e-3f) {
    for (int k = 0; k <= COLS; k++) {
      float t = (MX0 + k * CELL - ox) / ux;
      if (t <= 0 || t > L + 0.03f) continue;
      float yy = oy + uy * t;
      int r = (int)floorf((yy - MY0) / CELL);
      if (r < 0 || r >= ROWS || fabsf(yy - MY0 - (r + 0.5f) * CELL) > 0.085f) continue;
      if (t < L - RAY_WALL) { if (t < L - open) vote(vt[k][r], false); }
      else {
        bool knownWall = vt[k][r][1] >= 3 && vt[k][r][1] > 2 * vt[k][r][0];
        vote(vt[k][r], true);
        if (fix && knownWall && fabsf(uy) < 0.06f) {
          float face = MX0 + k * CELL - copysignf(0.006f, ux), err = face - (ox + ux * d);
          if (fabsf(err) < 0.03f) px += 0.25f * err;
        }
      }
    }
  }
  if (fabsf(uy) > 1e-3f) {
    for (int k = 0; k <= ROWS; k++) {
      float t = (MY0 + k * CELL - oy) / uy;
      if (t <= 0 || t > L + 0.03f) continue;
      float xx = ox + ux * t;
      int c = (int)floorf((xx - MX0) / CELL);
      if (c < 0 || c >= COLS || fabsf(xx - MX0 - (c + 0.5f) * CELL) > 0.085f) continue;
      if (t < L - RAY_WALL) { if (t < L - open) vote(hz[c][k], false); }
      else {
        bool knownWall = hz[c][k][1] >= 3 && hz[c][k][1] > 2 * hz[c][k][0];
        vote(hz[c][k], true);
        if (fix && knownWall && fabsf(ux) < 0.06f) {
          float face = MY0 + k * CELL - copysignf(0.006f, uy), err = face - (oy + uy * d);
          if (fabsf(err) < 0.03f) py += 0.25f * err;
        }
      }
    }
  }
}

void recordTile(int c, int r, int colour, bool fromFloor) {
  TileEvidence &e = evidence[c][r];
  if (MAZE_CAMERA_ONLY && fromFloor && !(MAZE_TCS_ON_DEMAND && e.visit)) return;
  if (!fromFloor && e.floorConfirmed) return;
  int8_t &last = fromFloor ? e.floorClass : e.cameraClass;
  uint8_t &count = fromFloor ? e.floorStreak : e.cameraStreak;
  if (last != colour || colour == JUNK) count = 0;
  last = colour;
  if (colour == JUNK) return;
  if (count < 255) count++;
  // A dark or washed-out patch in the distance is insufficient to exclude a tile.
  if (fromFloor) {
    if (count < 3) return;
    e.floorConfirmed = true;
  } else {
    if (count < 4 || (!MAZE_CAMERA_ONLY && (colour == FLOOR || e.visit))) return;
    if (MAZE_CAMERA_ONLY) e.cameraConfirmed = true;
    if (!MAZE_CAMERA_ONLY && seen[c][r] >= 0 && seen[c][r] != colour) {
      e.visit = true;
      seen[c][r] = -1;
      mapDirty = true;
      return;
    }
  }
  if (!fromFloor && !MAZE_CAMERA_ONLY) e.visit = true;
  if (seen[c][r] == colour) return;
  seen[c][r] = colour;
  mapDirty = true;
  if (colour == BLUE || colour == GREEN) ledTileBlink(colour == BLUE);
  logf_("tile %s at c%d r%d (%s)", colour == BLUE ? "BLUE" : colour == GREEN ? "GREEN" : "floor",
        c + 1, r + 1, fromFloor ? "TCS" : "camera");
}

// pixel -> floor point table (every 2nd pixel), same as the Webots controller
#define MAX_PIX (CAM_W * CAM_H / 4)
int16_t pixIdx[MAX_PIX]; float pixGx[MAX_PIX], pixGy[MAX_PIX]; int nPix = 0;
void buildPix() {
  float f = (CAM_W / 2.0f) / tanf(CAM_FOV / 2);
  nPix = 0;
  for (int v = 1; v < CAM_H; v += 2)
    for (int u = 1; u < CAM_W; u += 2) {
      float x = f, y = -(u + 0.5f - CAM_W / 2.0f), z = -(v + 0.5f - CAM_H / 2.0f);
      float x2 = x * cosf(CAM_PITCH) + z * sinf(CAM_PITCH), z2 = -x * sinf(CAM_PITCH) + z * cosf(CAM_PITCH);
      if (z2 >= -0.05f * sqrtf(x * x + y * y + z * z)) continue;
      float t = -CAM_Z / z2, gx = CAM_X + t * x2, gy = CAM_Y + t * y;   // CAM_Y: camera off the centre line (as built -8 mm)
      if (gx < 0.75f && nPix < MAX_PIX) { pixIdx[nPix] = v * CAM_W + u; pixGx[nPix] = gx; pixGy[nPix] = gy; nPix++; }
    }
}

// is the centre of cell (c,r) visible from (cx,cy) through open walls only?
bool canSee(float cx, float cy, int tc, int tr) {
  float tx, ty; centre(tc, tr, tx, ty);
  int n = (int)(hypotf(tx - cx, ty - cy) / 0.04f) + 1;
  int pc = -1, pr = -1;
  for (int k = 0; k <= n; k++) {
    float f = (float)k / n;
    int c, r; cellOf(cx + (tx - cx) * f, cy + (ty - cy) * f, c, r);
    if (!inGrid(c, r)) { if (pc >= 0) return false; continue; }
    if (pc < 0) { if ((c != 0 || r != 0) && k > 0) return false; pc = c; pr = r; continue; }
    if (c != pc || r != pr) {
      int dc = c - pc, dr = r - pr;
      if (abs(dc) + abs(dr) != 1) return false;
      int h = 0; while (h < 4 && !(DC[h] == dc && DR[h] == dr)) h++;
      if (edge(pc, pr, h) != OPEN) return false;
      pc = c; pr = r;
    }
  }
  return true;
}

void look() {
  if (CAM_TILES && camNew) lastMazeFrame = tSim;
  cameraExploration = CAM_TILES && tSim - lastMazeFrame < 0.6f;
  if (camPause) { camNew = false; cameraExploration = false; }   // Section 2: no camera frames (floor sensor below still runs)
  if (fabsf(gyroZ()) > 1.0f || !cameraExploration) camNew = false;
  if (fabsf(gyroZ()) > 1.0f) {
    if (MAZE_TCS_ON_DEMAND) out.out &= ~OUT_TCS_FLOOR;
    return;
  }
  float c_ = cosf(yaw), s_ = sinf(yaw);
  if (camNew) {
    camNew = false;
    float camx = px + c_ * CAM_X - s_ * CAM_Y, camy = py + s_ * CAM_X + c_ * CAM_Y;
    int8_t ok[COLS][ROWS]; memset(ok, -1, sizeof(ok));
    // v4.6x13 (run 12: per-pixel votes = random blue / green on the black floor): add up every pixel of a cell's
    // middle, then judge the MEAN colour once per frame. Pixel noise (random hue in the dark) averages to grey;
    // a real tile keeps its colour. The 2 left-edge columns (purple stripe) are skipped.
    static float sR[COLS][ROWS], sG[COLS][ROWS], sB[COLS][ROWS]; static int sN[COLS][ROWS];
    memset(sR, 0, sizeof(sR)); memset(sG, 0, sizeof(sG)); memset(sB, 0, sizeof(sB)); memset(sN, 0, sizeof(sN));
    float wR = 0, wG = 0, wB = 0; int wn = 0;          // wall pixels (MAZE_CAM_WALLBAL)
    for (int i = 0; i < nPix; i++) {
      if (pixIdx[i] % CAM_W < 2) continue;
      float wx = px + c_ * pixGx[i] - s_ * pixGy[i], wy = py + s_ * pixGx[i] + c_ * pixGy[i];
      float fx = (wx - MX0) / CELL, fy = (wy - MY0) / CELL;
      int c = (int)floorf(fx), rr = (int)floorf(fy);
      if (!inGrid(c, rr) || fabsf(fx - c - 0.5f) > 0.36f || fabsf(fy - rr - 0.5f) > 0.36f) continue;
      if (ok[c][rr] < 0) ok[c][rr] = canSee(camx, camy, c, rr);
      if (!ok[c][rr]) continue;
      float r, g, b;
      camRGB(camImg[pixIdx[i]], camGain, r, g, b);
#ifdef MAZE_CAM_WALLBAL
      {                                  // 12 Dec (same as the S3 board-look fix): light grey pixels are wall faces -
        const float mx = fmaxf(r, fmaxf(g, b)), mn = fminf(r, fminf(g, b));   // they set the white balance and are
        if (mx >= 90 && mx - mn < 0.4f * mx) { wR += r; wG += g; wB += b; wn++; continue; }   // kept out of the cell
      }
#endif
      sR[c][rr] += r; sG[c][rr] += g; sB[c][rr] += b; sN[c][rr]++;
    }
    // Grey-world per frame: the black floor has a colour cast that changes with the light (run 12: the whole floor
    // looked green). With 3 or more cells in view, most of what is seen is floor: scale R G B so their mean is grey.
    float TR = 0, TG = 0, TB = 0; int nc = 0;
    for (int c = 0; c < COLS; c++) for (int rr = 0; rr < ROWS; rr++)
      if (sN[c][rr] >= CAM_CELL_MIN_PX) { TR += sR[c][rr] / sN[c][rr]; TG += sG[c][rr] / sN[c][rr]; TB += sB[c][rr] / sN[c][rr]; nc++; }
    float kr = 1, kg = 1, kb = 1;
#ifdef SIL
    const bool locked = false;
#else
    const bool locked = CAM_LOCK;
#endif
    if (!locked && nc >= 3 && TR > 1 && TG > 1 && TB > 1) {   // v4.6x17: off with the locked camera (it would
                                                                // pull a cell full of green tile towards grey)
      float l = (TR + TG + TB) / 3;
      kr = clampf(l / TR, 0.7f, 1.4f); kg = clampf(l / TG, 0.7f, 1.4f); kb = clampf(l / TB, 0.7f, 1.4f);
    }
#ifdef MAZE_CAM_WALLBAL
    if (wn >= 20 && wR > 0 && wG > 0 && wB > 0) {     // walls in view: make them neutral (works with the locked camera)
      const float l = (wR + wG + wB) / 3;
      kr = clampf(l / wR, 0.6f, 1.8f); kg = clampf(l / wG, 0.6f, 1.8f); kb = clampf(l / wB, 0.6f, 1.8f);
    }
#endif
    for (int c = 0; c < COLS; c++) for (int rr = 0; rr < ROWS; rr++) {
      int n = sN[c][rr];
      if (n < CAM_CELL_MIN_PX) continue;                     // too few pixels on this cell: no vote
      float r = fminf(255, kr * sR[c][rr] / n), g = fminf(255, kg * sG[c][rr] / n), b = fminf(255, kb * sB[c][rr] / n);
      camMean[c][rr][0] = (uint8_t)r; camMean[c][rr][1] = (uint8_t)g; camMean[c][rr][2] = (uint8_t)b; camMean[c][rr][3] = (uint8_t)min(n, 255);
      if (MAZE_CAMERA_ONLY) {
        float tx, ty;
        centre(c, rr, tx, ty);
        if (fmaxf(r, fmaxf(g, b)) < 8 || hypotf(tx - camx, ty - camy) > 0.47f ||
            fabsf(gyroZ()) > 0.45f) continue;
      }
      recordTile(c, rr, classify(r, g, b), false);
    }
  }
  if (!MAZE_CAMERA_ONLY || MAZE_TCS_ON_DEMAND) {
    float fx = (px + c_ * TCS_FLOOR_X - s_ * TCS_FLOOR_Y - MX0) / CELL;
    float fy = (py + s_ * TCS_FLOOR_X + c_ * TCS_FLOOR_Y - MY0) / CELL;
    const int c = (int)floorf(fx), r = (int)floorf(fy);
    const bool centred = inGrid(c, r) && fabsf(fx - c - 0.5f) <= 0.35f && fabsf(fy - r - 0.5f) <= 0.35f;
    bool sample = centred;
    if (MAZE_TCS_ON_DEMAND) {
      sample = centred && evidence[c][r].visit && !evidence[c][r].cameraConfirmed && !evidence[c][r].floorConfirmed;
      if (sample && !(out.out & OUT_TCS_FLOOR)) {
        mazeFloorOnSince = tSim;
        evidence[c][r].floorStreak = 0;
        out.out |= OUT_TCS_FLOOR;
        logf_("S2_TCS on at c%d r%d", c + 1, r + 1);
      } else if (!sample) {
        out.out &= ~OUT_TCS_FLOOR;
      }
      sample = sample && tSim - mazeFloorOnSince >= 0.12f;
    }
    if (sample && (tele.flags & FLAG_TCS_NEW)) recordTile(c, r, floorColour(), true);
  }

}

bool axisSens(int n) { return n == TOF_FRONT || n == TOF_LF || n == TOF_RF || n == TOF_BACK; }

// Two ToF sensors per side see the same straight wall: their difference is the robot's angle to it.
// Slowly removes gyro drift; does nothing while turning or without a wall close by.
void sideAlign() {
  if (!nearCardinal(0.15f) || fabsf(gyroZ()) > 0.2f) return;
  const int pr[2][2] = {{TOF_LF, TOF_LR}, {TOF_RF, TOF_RR}};
  for (int k = 0; k < 2; k++) {
    float df = D[pr[k][0]], dr = D[pr[k][1]];
    if ((rangeFresh[pr[k][0]] || rangeFresh[pr[k][1]]) && df > TOF_MIN && df < 0.20f && dr > TOF_MIN && dr < 0.20f && fabsf(df - dr) < 0.03f) {
      float theta = atan2f(dr - df, SIDE_PAIR_DX) * (k == 0 ? 1.0f : -1.0f);
      float kk = roundf(yaw / HP_F);
      float err = wrapA(yaw - kk * HP_F) - theta;
      yawOff -= 0.02f * err;
      yaw = wrapA(yaw - 0.02f * err);
    }
  }
}

void markEdge(uint8_t (*bits)[ROWS], int c, int r, int h) {   // set bit h on both sides of the edge
  bits[c][r] |= 1u << h;
  if (inGrid(c + DC[h], r + DR[h])) bits[c + DC[h]][r + DR[h]] |= 1u << ((h + 2) % 4);
}
void markStep(uint8_t (*bits)[ROWS], int c, int r) {             // the edge between the last cell centre and (c, r)
  for (int h = 0; h < 4; h++)
    if (lastVisitC >= 0 && c == lastVisitC + DC[h] && r == lastVisitR + DR[h]) markEdge(bits, lastVisitC, lastVisitR, h);
}
void mazeSense() {
  if (py < 1.2f || (mazeHaveSample && mazeSampleMs == tele.ms)) return;
  mazeHaveSample = true;
  mazeSampleMs = tele.ms;
#ifdef PRACTICE_S1
  bool fix = false;                              // no real walls: never correct the position from them
#else
  bool fix = nearCardinal(0.05f);
#endif
  if (fabsf(gyroZ()) < 0.35f) {
    for (int n = 0; n < N_SENS; n++) mazeRay(n, fix && axisSens(n));
  }
  sideAlign();
  int c, r;
  cellOf(px, py, c, r);
  if (inGrid(c, r) && (c != lastVisitC || r != lastVisitR)) {
    float cx, cy;
    centre(c, r, cx, cy);
    // The axle is 3 cm or more past the shared edge: that edge is proven open.
    if (fabsf(px - cx) < 0.085f && fabsf(py - cy) < 0.085f) {
      markStep(drivenEdges, c, r);
      // No later reading may turn it into a wall again (999 and more = fixed, like the border walls).
      for (int h = 0; h < 4; h++) if (drivenEdges[c][r] & (1u << h)) {
        int *e = edgeRef(c, r, h);
        if (e[0] < 100000) { e[0] = 100000; e[1] = 0; mapDirty = true; }
      }
    }
    // Count centre arrivals so jitter at a shared edge does not count as backtracking.
    if (fabsf(px - cx) < 0.06f && fabsf(py - cy) < 0.06f) {
      if (mazeVisited[c][r]) repeatEntries++;
      else { mazeVisited[c][r] = true; visitedCells++; }
      lastVisitC = c;
      lastVisitR = r;
      char cellStatus[22];
      snprintf(cellStatus, sizeof(cellStatus), "Cell C%d R%d", c + 1, r + 1);
      show("SECTION 2  MAZE", cellStatus);
#if defined(SIL) && (defined(SIL_S2_ONLY) || defined(SIL_REVERSE_DEAD_ENDS))
      logf_("S2_CELL column=%d row=%d", c + 1, r + 1);
#endif
    }
  }
  look();
}

int nOpen(int c, int r) { int k = 0; for (int h = 0; h < 4; h++) k += edge(c, r, h) == OPEN; return k; }
// Fix 2 (test plan): an opening counts as sure only with >= 3 'open' votes and more than twice as many 'open'
// as 'wall' votes. A single stray ray must not rule out a dead end (it hid a tile next to the exit).
bool sureOpen(int c, int r, int h) { const int *e = edgeRef(c, r, h); return e[0] >= 3 && e[0] > 2 * e[1]; }
// Fix 3 (test plan): same rule for walls - a single stray 'wall' vote sealed off 8 cells once.
bool sureWall(int c, int r, int h) { const int *e = edgeRef(c, r, h); return e[1] >= 3 && e[1] > 2 * e[0]; }
// 12 Dec (final run 3): c7 r4 (real BLUE dead end) had a false 'open' east edge although the robot got stuck there
// twice -> 2 openings -> the tile was ignored. An edge it could not drive through is not an opening here.
int nSureOpen(int c, int r) { int k = 0; for (int h = 0; h < 4; h++) k += sureOpen(c, r, h) && !(stalledEdges[c][r] & (1u << h)); return k; }
// Tiles are only in dead ends: a tile seen in a cell with 2+ sure openings is the camera spilling a neighbouring
// tile into it - don't count it twice.
bool tileCounts(int c, int r) {
  const bool confirmed = evidence[c][r].cameraConfirmed || evidence[c][r].floorConfirmed;
  return confirmed && (seen[c][r] == BLUE || seen[c][r] == GREEN) && nSureOpen(c, r) <= 1;
}

bool cameraSurveyedDeadEnd(int c, int r) {
  if (!MAZE_CAMERA_ONLY || !evidence[c][r].cameraConfirmed || !tileCounts(c, r) || (c == 0 && r == 0) ||
      (c == END_C && r == END_R) || nSureOpen(c, r) != 1) return false;
  for (int h = 0; h < 4; ++h) {
    if (!sureOpen(c, r, h) && !sureWall(c, r, h)) return false;
  }
  return true;
}
void tileTotals(int &nb, int &ng) {
  nb = ng = 0;
  for (int c = 0; c < COLS; c++) for (int r = 0; r < ROWS; r++) {
    if (tileCounts(c, r)) { nb += seen[c][r] == BLUE; ng += seen[c][r] == GREEN; }
    else if (seen[c][r] == BLUE || seen[c][r] == GREEN) logf_("tile at c%d r%d ignored: unconfirmed or not a dead end", c + 1, r + 1);
  }
}
bool needed(int c, int r) {
  if (deferredTile[c][r] && !MAZE_CAMERA_ONLY) return false;
  if (MAZE_CAMERA_ONLY) {
    return (!mazeVisited[c][r] && !cameraSurveyedDeadEnd(c, r)) ||
           (!evidence[c][r].cameraConfirmed && !evidence[c][r].floorConfirmed && nSureOpen(c, r) < 2);
  }
  // Inspect ambiguous two-opening cells too. A third confirmed opening rules out a dead end.
  // A three-way junction may still hide an unmapped fourth edge.
  if (evidence[c][r].floorConfirmed) return false;
  for (int h = 0; h < 4; h++) if (!sureWall(c, r, h)) return true;
  return false;
}

bool requestMazeFloorSample(int c, int r, int heading) {
  const int nc = c + DC[heading], nr = r + DR[heading];
  if (!inGrid(nc, nr) || !mazeVisited[nc][nr] || !sureOpen(c, r, heading) ||
      !needed(nc, nr) || evidence[nc][nr].visit) return false;
  evidence[nc][nr].visit = true;
  logf_("S2_TCS requested for c%d r%d after uncertain camera view", nc + 1, nr + 1);
  return true;
}

// Dijkstra over (cell, heading). Returns path length (states) into pathC/R/H, 0 = none.
#define NST (COLS * ROWS * 4)
int pathC[NST], pathR[NST], pathH[NST], pathN = 0;
float bonusArr[COLS][ROWS];
bool useBonus = false;
float bonusMax = 0;

void endBonus() {
  int dist[COLS][ROWS]; memset(dist, -1, sizeof(dist));
  int qc[COLS * ROWS], qr[COLS * ROWS], qh = 0, qt = 0;
  dist[END_C][END_R] = 0; qc[qt] = END_C; qr[qt++] = END_R;
  while (qh < qt) {
    int c = qc[qh], r = qr[qh++];
    for (int h = 0; h < 4; h++) {
      int nc = c + DC[h], nr = r + DR[h];
      if (inGrid(nc, nr) && dist[nc][nr] < 0 && edge(c, r, h) != WALL && !(stalledEdges[c][r] & (1u << h))) {
        dist[nc][nr] = dist[c][r] + 1; qc[qt] = nc; qr[qt++] = nr;
      }
    }
  }
  bonusMax = 0;
  for (int c = 0; c < COLS; c++) for (int r = 0; r < ROWS; r++) {
    connectsToExit[c][r] = dist[c][r] >= 0;
    // One step farther from the exit should not cancel the cost of an entire move.
    const float weight = (!MAZE_CAMERA_ONLY && !cameraExploration) ? 0.30f : 1.0f;
    bonusArr[c][r] = dist[c][r] < 0 ? 0 : weight * dist[c][r];
    bonusMax = fmaxf(bonusMax, bonusArr[c][r]);
  }
}

int sid(int c, int r, int h) { return (c * ROWS + r) * 4 + h; }
bool plan(int c0, int r0, int h0, bool (*goal)(int, int, int), bool allowUnk, bool bonus) {
  static float best[NST]; static int prev[NST]; static bool done[NST];
  for (int i = 0; i < NST; i++) { best[i] = 1e9f; prev[i] = -1; done[i] = false; }
  if (!inGrid(c0, r0)) { pathN = 0; return false; }
  int s0 = sid(c0, r0, h0);
  best[s0] = 0;
  int pick = -1; float pickSc = 1e9f;
  // During floor exploration, finish a nearby branch with one observed way out.
  // Keep the current sample and the exit planner independent of the preference.
  const float branchBonus = bonus && !MAZE_CAMERA_ONLY && !cameraExploration &&
      !needed(c0,r0) ? 1.0f : 0.0f;
  while (true) {                       // simple O(N^2) Dijkstra, 144 states
    int s = -1; float bd = 1e9f;
    for (int i = 0; i < NST; i++) if (!done[i] && best[i] < bd) { bd = best[i]; s = i; }
    if (s < 0) break;
    done[s] = true;
    int h = s % 4, r = (s / 4) % ROWS, c = s / 4 / ROWS;
    if (goal(c, r, h)) {
      float sc = bd - (bonus ? bonusArr[c][r] : 0);
      if (branchBonus && bd <= 2.0f && !mazeVisited[c][r] &&
          abs(c-c0) + abs(r-r0) == 1 && nSureOpen(c,r) == 1)
        sc -= branchBonus;
      if (sc < pickSc) { pick = s; pickSc = sc; }
      if (!bonus) break;
    }
    if (pick >= 0 && bonus && bd > pickSc + bonusMax + branchBonus) break;
    int nx[4]; float nk[4]; int nn = 0;
    nx[nn] = sid(c, r, (h + 1) % 4); nk[nn++] = 0.7f;
    nx[nn] = sid(c, r, (h + 3) % 4); nk[nn++] = 0.7f;
    nx[nn] = sid(c, r, (h + 2) % 4); nk[nn++] = 1.0f;
    int e = edge(c, r, h);
    if (!(stalledEdges[c][r] & (1u << h)) &&
        (e == OPEN || (allowUnk && (e == UNK || (e == WALL && !sureWall(c, r, h)))))) {
      int nc = c + DC[h], nr = r + DR[h];
      if (inGrid(nc, nr)) { nx[nn] = sid(nc, nr, h); nk[nn++] = e == OPEN ? 1.0f : 3.0f; }
    }
    for (int i = 0; i < nn; i++)
      if (bd + nk[i] < best[nx[i]]) { best[nx[i]] = bd + nk[i]; prev[nx[i]] = s; }
  }
  if (pick < 0) { pathN = 0; return false; }
  int tmp[NST], n = 0;
  for (int s = pick; s >= 0; s = prev[s]) tmp[n++] = s;
  pathN = n;
  for (int i = 0; i < n; i++) {
    int s = tmp[n - 1 - i];
    pathH[i] = s % 4; pathR[i] = (s / 4) % ROWS; pathC[i] = s / 4 / ROWS;
  }
  return true;
}
// stand where the camera looks at an undecided possible dead end 1 or 2 cells ahead
bool needsView(int c, int r) {
  return needed(c, r) && !evidence[c][r].visit;
}
bool exploreGoal(int c, int r, int h) {
  // The exit is visited by the final leg. It remains traversable if it leads to other cells.
  if (!MAZE_CAMERA_ONLY && !cameraExploration && c == END_C && r == END_R) return false;
  if (MAZE_CAMERA_ONLY) {
    if (!mazeVisited[c][r]) return needed(c, r);
    if (MAZE_TCS_ON_DEMAND && evidence[c][r].visit && needed(c, r)) return true;
    const int nc = c + DC[h], nr = r + DR[h];
    return inGrid(nc, nr) && mazeVisited[nc][nr] && sureOpen(c, r, h) && needed(nc, nr) &&
           !(MAZE_TCS_ON_DEMAND && evidence[nc][nr].visit);
  }
  if (!cameraExploration) return needed(c, r);
  if (evidence[c][r].visit && needed(c, r)) return true;
  int nc = c + DC[h], nr = r + DR[h];
  if (!inGrid(nc, nr) || sureWall(c, r, h)) return false;
  if (needsView(nc, nr)) return true;
  int fc = nc + DC[h], fr = nr + DR[h];
  return edge(c, r, h) == OPEN && inGrid(fc, fr) && edge(nc, nr, h) == OPEN && needsView(fc, fr);
}

// A viewpoint can be occluded or poorly lit. Switch only the affected targets
// to direct sampling, never synthesize a floor vote on a timeout.
void requestFloorVisit(int c, int r, int h) {
  for (int k = 0; k < 2; k++) {
    if (!inGrid(c, r) || sureWall(c, r, h)) break;
    bool open = edge(c, r, h) == OPEN;
    c += DC[h]; r += DR[h];
    if (!inGrid(c, r)) break;
    if (needed(c, r)) evidence[c][r].visit = true;
    if (!open) break;
  }
}

bool endGoal(int c, int r, int h) { return c == END_C && r == END_R; }

int tofCentreN = 0;                               // v4.6x: maze leg steps that steered on the side ToF walls (log)
void showMajority() {
  int nb, ng;
  tileTotals(nb, ng);
  const int led = nb > ng ? OUT_LED_BLUE : ng > nb ? OUT_LED_GREEN : 0;
  out.out = (out.out & ~(OUT_LED_BLUE | OUT_LED_GREEN)) | led;
  if (nb > ng) ledSet(LED_BLUE, 2500, false); else if (ng > nb) ledSet(LED_GREEN, 2500, false); else ledSet(LED_RED, 2500, true);
  beep(2);
  logf_("explored. blue=%d green=%d -> %s (ToF-centred steps %d)", nb, ng,
        nb == ng ? "no majority" : nb > ng ? "BLUE" : "GREEN", tofCentreN);
  // v4.6x3: the maze map in the log, one line per row (top row first): per cell colour (B G . = floor ? = not decided)
  // + its walls N E S W (# wall, o open, - unknown), e.g. "B#o##"
  for (int r = ROWS - 1; r >= 0; r--) {
    char ln[COLS * 6 + 8]; int n = snprintf(ln, sizeof(ln), "r%d ", r + 1);
    for (int c = 0; c < COLS; c++) {
      const int hs[4] = {0, 1, 2, 3};          // N E S W = heading indices (DC/DR: 0 +r, 1 +c, 2 -r, 3 -c)
      ln[n++] = seen[c][r] == BLUE ? 'B' : seen[c][r] == GREEN ? 'G' : seen[c][r] == FLOOR ? '.' : '?';
      for (int k = 0; k < 4; k++) { ln[n++] = edgeSymbol(c, r, hs[k]); }
      ln[n++] = ' ';
    }
    ln[n] = 0; logf_("%s", ln);
  }
}

// A false wall can hide unread dead ends even when the exit remains reachable.
void findUnreadBeyond(int startC, int startR) {
  bool reachable[COLS][ROWS] = {};
  int queue[COLS * ROWS];
  auto flood = [&](bool (&visited)[COLS][ROWS], int tail, const bool (*exclude)[ROWS]) {
    for (int head = 0; head < tail; ++head) {
      const int c = queue[head] / ROWS, r = queue[head] % ROWS;
      for (int h = 0; h < 4; ++h) {
        const int nc = c + DC[h], nr = r + DR[h];
        if (!inGrid(nc, nr) || (exclude && exclude[nc][nr]) || visited[nc][nr] ||
            sureWall(c, r, h) || (stalledEdges[c][r] & (1u << h))) continue;
        visited[nc][nr] = true;
        queue[tail++] = nc * ROWS + nr;
      }
    }
  };
  reachable[startC][startR] = true;
  queue[0] = startC * ROWS + startR;
  flood(reachable, 1, nullptr);
  memset(unreadBeyond, 0, sizeof(unreadBeyond));
  int tail = 0;
  for (int c = 0; c < COLS; ++c) for (int r = 0; r < ROWS; ++r) {
    if (!reachable[c][r] && needed(c, r)) {
      unreadBeyond[c][r] = true;
      queue[tail++] = c * ROWS + r;
    }
  }
  flood(unreadBeyond, tail, reachable);
}

// 12 Dec (team: "turns at walls that already completed", "stops at walls for no reason"): during exploration the
// robot went back to walls next to unread cells, turned to face each one and stood 0.5 s to re-measure it. Off by
// default now; the re-check of a wall that blocks the only way to the exit (recheckGoal, after exploring) is kept.
#ifndef MAZE_UNREAD_RESCAN
#define MAZE_UNREAD_RESCAN 0
#endif
bool needsBoundaryScan(int c, int r, int h) {
  return !(checkedWalls[c][r] & (1u << h)) &&
         (edge(c, r, h) == WALL || (stalledEdges[c][r] & (1u << h)));
}

bool unreadBoundaryGoal(int c, int r, int h) {
  const int nc = c + DC[h], nr = r + DR[h];
  return inGrid(nc, nr) && unreadBeyond[nc][nr] && !unreadBeyond[c][r] && needsBoundaryScan(c, r, h);
}

// Approach the reachable side of a disputed boundary, never route through it.
bool recheckGoal(int c, int r, int h) {
  int nc = c + DC[h], nr = r + DR[h];
  return inGrid(nc, nr) && connectsToExit[nc][nr] && !connectsToExit[c][r] &&
         needsBoundaryScan(c, r, h);
}

bool confirmOpening(int c, int r, int h, int clear, int blocked) {
  checkedWalls[c][r] |= 1u << h;
  if (clear < 3 || blocked || !inGrid(c + DC[h], r + DR[h])) return false;
  int *e = edgeRef(c, r, h);
  if (practiceWallLocked(e)) return false;
  e[0] = clear;
  e[1] = 0;
  stalledEdges[c][r] &= ~(1u << h);
  stalledEdges[c + DC[h]][r + DR[h]] &= ~(1u << ((h + 2) % 4));
  exploring = mapDirty = true;
  return true;
}

// Shortest route entrance -> exit (cells first, then turns), entering cell (0,0) heading +y. The clue counts come from
// it. unknownToo: unknown edges may be used as well. Returns the exit state or -1.
static int16_t mrCells[NST], mrTurns[NST], mrR[NST], mrL[NST], mrPrev[NST];
int mazeRoute(bool unknownToo) {
  static bool done[NST];
  for (int i = 0; i < NST; i++) { mrCells[i] = 9999; mrTurns[i] = 0; mrPrev[i] = -1; done[i] = false; }
  const int s0 = sid(0, 0, 0);
  mrCells[s0] = mrR[s0] = mrL[s0] = 0;
  while (true) {
    int s = -1;
    for (int i = 0; i < NST; i++) if (!done[i] && mrCells[i] < 9999 &&
        (s < 0 || mrCells[i] < mrCells[s] || (mrCells[i] == mrCells[s] && mrTurns[i] < mrTurns[s]))) s = i;
    if (s < 0) return -1;
    done[s] = true;
    const int h = s % 4, r = (s / 4) % ROWS, c = s / 4 / ROWS;
    if (c == END_C && r == END_R) return s;
    for (int h2 = 0; h2 < 4; h2++) {
      const int e = edge(c, r, h2);
      if (!(e == OPEN || (unknownToo && e == UNK)) || blockedPassage(c, r, h2) || h2 == (h + 2) % 4) continue;
      const int nc = c + DC[h2], nr = r + DR[h2];
      if (!inGrid(nc, nr)) continue;
      const int q = sid(nc, nr, h2), cells = mrCells[s] + 1, turns = mrTurns[s] + (h2 != h);
      if (!done[q] && (cells < mrCells[q] || (cells == mrCells[q] && turns < mrTurns[q]))) {
        mrCells[q] = cells; mrTurns[q] = turns; mrPrev[q] = s;
        mrR[q] = mrR[s] + (h2 == (h + 1) % 4); mrL[q] = mrL[s] + (h2 == (h + 3) % 4);
      }
    }
  }
}
// 30 Dec: the right / left clues used an opening the robot never drove through (c6 r3 - c7 r3, really a wall). After
// exploring, every such edge on the counted route is measured from the front before the robot leaves the maze.
static const int ROUTE_CHECK_MAX = 6;
// 30 Dec (team: "visited all the cells, why does it return to c4 r3"): an opening seen this clearly needs no check.
// Real opening c4 r4 - c4 r3: 774 open votes, 2 wall. False openings in maze_walls.cpp: at most 104 with no wall votes.
static const int ROUTE_SURE_VOTES = 200;
bool findDoubt(int c0, int r0, int h0) {
  doubtC = -1;
  if (routeChecks >= ROUTE_CHECK_MAX) return false;
  // Edges on the way out get proven by driving through them: no stop for those.
  uint8_t ahead[COLS][ROWS] = {};
  markStep(ahead, c0, r0);
  if (plan(c0, r0, h0, endGoal, false, false))
    for (int i = 1; i < pathN; i++) if (pathH[i] == pathH[i - 1]) markEdge(ahead, pathC[i - 1], pathR[i - 1], pathH[i]);
  for (int s = mazeRoute(true); s >= 0 && mrPrev[s] >= 0; s = mrPrev[s]) {
    const int h = s % 4, q = mrPrev[s], r = (q / 4) % ROWS, c = q / 4 / ROWS;
    if ((drivenEdges[c][r] | routeChecked[c][r] | ahead[c][r]) & (1u << h)) continue;
    const int *e = edgeRef(c, r, h);
    if (e[0] >= ROUTE_SURE_VOTES && e[1] * 50 <= e[0]) {
      markEdge(routeChecked, c, r, h);
      logf_("route opening c%d r%d h%d is sure (votes open %d wall %d) - not checked", c + 1, r + 1, h, e[0], e[1]);
      continue;
    }
    doubtC = c; doubtR = r; doubtH = h;                      // the one nearest the exit first
    return true;
  }
  return false;
}
bool doubtGoal(int c, int r, int h) {
  return (c == doubtC && r == doubtR && h == doubtH) ||
         (c == doubtC + DC[doubtH] && r == doubtR + DR[doubtH] && h == (doubtH + 2) % 4);
}
bool planRouteCheck(int c, int r, int h) {
  for (int n = 0; n < ROUTE_CHECK_MAX; n++) {
    if (doubtC < 0 && !findDoubt(c, r, h)) return false;
    if (plan(c, r, h, doubtGoal, false, false)) return true;
    markEdge(routeChecked, doubtC, doubtR, doubtH);          // cannot get there: keep the votes
    doubtC = -1;
  }
  return false;
}
// The check only changes the map on clear evidence: 3 or more readings that all agree.
void routeCheckResult(int clear, int blocked) {
  int *e = edgeRef(doubtC, doubtR, doubtH);
  const int was = st_(e), votesOpen = e[0], votesWall = e[1];
  if (blocked >= 3 && !clear) { e[0] = 0; e[1] = 20; }
  else if (clear >= 3 && !blocked) { e[0] = 20; e[1] = 0; }
  markEdge(routeChecked, doubtC, doubtR, doubtH);
  mapDirty = true; routeChecks++;
  logf_("route check c%d r%d h%d: clear %d blocked %d, was %s (votes open %d wall %d) -> %s", doubtC + 1, doubtR + 1, doubtH, clear, blocked,
        was == WALL ? "wall" : was == OPEN ? "open" : "unknown", votesOpen, votesWall, st_(e) == WALL ? "wall" : st_(e) == OPEN ? "open" : "unknown");
  doubtC = -1;
}
void rescanBoundary(int c, int r, int h) {
  int clear = 0, blocked = 0;
  float cx, cy;
  centre(c, r, cx, cy);
  float boundary = CELL / 2 + (cx - px) * DC[h] + (cy - py) * DR[h];
  // Exit recovery only. Use the current sample immediately, then at most six more frames.
  // A route check may take up to 0.5 s: it needs three readings that agree.
  const int frames = doubtC >= 0 ? 25 : 6;
  for (int i = 0; i <= frames; i++) {
    if (i) step();
    if (fabsf(wrapA(yaw - HANG[h])) > 0.08f || fabsf(gyroZ()) > 0.15f) continue;
    for (int n : {TOF_FRONT, US_FRONT}) {
      float d = D[n];
      if (!rangeFresh[n] || d <= 0 || d >= rngMax(n)) continue;
      float distance = d + SENS[n].x;
      if (distance <= boundary + 0.035f) blocked++;
      else if (distance > boundary + 0.08f) clear++;   // 30 Dec: also down a corridor longer than 80 cm
    }
    if (doubtC >= 0 ? (blocked >= 3 || clear >= 3) : (blocked || clear >= 3)) break;
  }
  if (doubtC >= 0) { routeCheckResult(clear, blocked); return; }
  bool opened = confirmOpening(c, r, h, clear, blocked);
  logf_("rescan c%d r%d h%d: clear %d blocked %d -> %s", c+1, r+1, h, clear, blocked, opened ? "open" : "keep wall");
}

// When only one path leads out of a branch, explore it before leaving this junction.
// Unknown edges remain possible in this flood. It never marks or opens a wall.
void branchPriority(int c, int r) {
  if (MAZE_CAMERA_ONLY || cameraExploration || needed(c,r) || (c==END_C && r==END_R)) return;
  bool toExit[COLS][ROWS] = {};
  int q[COLS*ROWS], head=0, tail=0;
  q[tail++]=END_C*ROWS+END_R; toExit[END_C][END_R]=true;
  while(head<tail) {
    const int id=q[head++], a=id/ROWS,b=id%ROWS;
    for(int d=0;d<4;d++) {
      int x=a+DC[d], y=b+DR[d];
      if(!inGrid(x,y) || (x==c && y==r) || toExit[x][y] ||
          sureWall(a,b,d) || blockedPassage(a,b,d)) continue;
      toExit[x][y]=true; q[tail++]=x*ROWS+y;
    }
  }
  for(int x=0;x<COLS;x++) for(int y=0;y<ROWS;y++) {
    if((x!=c || y!=r) && !toExit[x][y] && connectsToExit[x][y]) {
      bonusArr[x][y]+=7.2f;
      bonusMax=fmaxf(bonusMax,bonusArr[x][y]);
    }
  }
}
bool nextPlan(int c, int r, int h) {
  rechecking = false;
  if (!inGrid(c, r)) { pathN = 0; return false; }
  if (exploring) {
    endBonus();
    branchPriority(c,r);
    if (plan(c, r, h, exploreGoal, false, true)) return true;
    // Fix 3 (test plan): a possible dead end can lie behind openings not mapped yet. "No route through known
    // openings" is not "explored": try through unknown edges too (walls get found on the way).
    if (plan(c, r, h, exploreGoal, true, true)) return true;
#if MAZE_UNREAD_RESCAN
    findUnreadBeyond(c, r);
    if (plan(c, r, h, unreadBoundaryGoal, false, false)) { rechecking = true; return true; }
#endif
    if (MAZE_CAMERA_ONLY) {
      for (int col = 0; col < COLS; col++) for (int row = 0; row < ROWS; row++) {
        if (needed(col, row)) {
          logf_("unresolved camera or route at c%d r%d", col + 1, row + 1);
          return false;
        }
      }
    }
    exploring = false;
    showMajority();
  }
  if (planRouteCheck(c, r, h)) { rechecking = true; return true; }
  if (plan(c, r, h, endGoal, false, false)) return true;
  if (plan(c, r, h, endGoal, true, false)) return true;
  endBonus();
  rechecking = plan(c, r, h, recheckGoal, false, false);
  return rechecking;
}
int fwdCount() { int k = 0; for (int i = 1; i < pathN; i++) { if (pathH[i] != pathH[i - 1]) break; k++; } return k; }

// v4.6s4 (10 Dec 2026): maze legs used setVW(v, 0) - no heading hold, no centring - so an offset left by a turn
// (maze run 2: 4 cm east of the c6 centre after a turn) stayed and the robot hit the side wall. Same steering as
// driveLine(): heading error + cross-track error to the cell-centre line (lat > 0 = line to the left).
// v4.6s5: maze run 3 swung ~35 deg off the leg (pose jumps from wall fixes -> big cross-track error x 12) and hit
// the c4 r3 wall. Now the centring only bends the wanted heading, at most 12 deg, and the heading is held to that.
// v4.6x (10 Dec 2026): maze legs centre on the side WALLS seen by the side ToF pairs, not on the map line (runs 2-4
// pushed walls 4/2/12 times: wall fixes moved the pose, the robot steered to the wrong line). A side counts when both
// ToFs of its pair read a wall within 15 cm (a cell opening reads >= 30 cm) and agree within 3 cm. Both sides: equal
// distances; one side: half a cell from it (wall face 6 mm from the cell line). None: the map line (as before).
bool tofLat(float hd, float &lat) {
  const int pr[2][2] = {{TOF_LF, TOF_LR}, {TOF_RF, TOF_RR}};
  const float face = 0.5f * CELL - 0.006f;        // 0.119 m: robot centre to wall face when centred
  float cs = cosf(wrapA(yaw - hd));
  float dist[2]; bool ok[2];
  for (int k = 0; k < 2; k++) {
    float df = D[pr[k][0]], dr = D[pr[k][1]];
    // 12 Dec (runs 1, 2, 5): a wall nearer than ~3.5 cm reads under TOF_MIN and counted as no wall - the robot hit it.
    ok[k] = df > 0.001f && df < 0.15f && dr > 0.001f && dr < 0.15f && fabsf(df - dr) < 0.03f;
    dist[k] = (fabsf(SENS[pr[k][0]].y) + 0.5f * (df + dr)) * cs;
  }
  if (ok[0] && ok[1]) lat = 0.5f * (dist[0] - dist[1]);
  else if (ok[0]) lat = dist[0] - face;            // far from the left wall -> line to the left (lat > 0)
  else if (ok[1]) lat = face - dist[1];
  else return false;
  return true;
}

float mazeSpeed(float remaining) {
  // Slow the final approach so the nose stays short of a cell wall when braking.
  return fminf(fminf(V_MAX, 0.18f), sqrtf(2 * fminf(ACC, 0.55f) * remaining) + 0.01f);
}

bool frontBrakeNeeded() {
  const float v = fmaxf(0.0f, (lastL + lastR) * 0.5f);
  const float braking = v * 0.055f + v * v / (2.0f * fmaxf(0.20f, WHEEL_BRK));
  return D[US_FRONT] < US_STOP + braking || D[TOF_FRONT] < TOF_STOP + braking;
}

static constexpr float MAZE_WALL_GAIN_MIN = 3.0f, MAZE_WALL_GAIN_MAX = 6.0f;
static float mazeWallGain = 3.5f;

void mazeSteer(float v, float hd, float lat, bool walls) {
  float lateralGain = 3.0f;
  float tl;
  if (walls && fabsf(wrapA(yaw - hd)) < 0.35f && tofLat(hd, tl)) {
    lat = tl;
    lateralGain = mazeWallGain;
    if (fabsf(tl) > 0.025f && v > 0.10f) v = 0.10f;
    tofCentreN++;
  }
  float want = hd + clampf(lateralGain * lat, -0.21f, 0.21f);
  driveLR(v, clampf(4.0f * wrapA(want - yaw), -1.0f, 1.0f));
}

bool enterMaze() {
  senseHook = mazeSense;
#if defined(MAZE_CAM_WALLBAL) && !defined(SIL) && CAM_LOCK
  // 12 Dec (same technique as the S3 board look): fixed camera registers for the maze, independent of how the camera
  // white balance froze at power-on: exposure 255, gain 101 (the maze lock), red 0x38, blue 0x68 (found at S3).
  if (sensor_t *cs = esp_camera_sensor_get()) {
    SCCB_Write(cs->slv_addr, 0x13, 0xE0); SCCB_Write(cs->slv_addr, 0x10, 255); SCCB_Write(cs->slv_addr, 0x00, 101);
    SCCB_Write(cs->slv_addr, 0x02, 0x38); SCCB_Write(cs->slv_addr, 0x01, 0x68);
  }
#endif
  if (!turnTo(HP_F, 0.008f)) return false;
  float deadline = tSim + 12.0f;
  // 12 Dec (team: "check the maze entrance with the colour sensor - it goes inside but comes back"): the red entrance
  // pad (board 2 drawing: x = the opening, y 1.220-1.324) gives the y position exactly - when the floor sensor leaves the
  // red, the sensor is at y 1.324. Through the throat the side walls (same 23.8 cm as a cell) centre the robot.
  const float RED_PAD_END_Y = 1.324f;
  int redN = 0; bool redFix = false;
  while (true) {
    if (tSim >= deadline) { fullStop(); logf_("maze entrance: not in c1 r1 after 12 s at %.3f %.3f", px, py); return false; }
    step(); mazeSense();
    if (!redFix && (tele.flags & FLAG_TCS_NEW)) {
      if (floorIsRed()) redN++;
      else if (redN >= 2) {
        const float sy = py + sinf(yaw) * TCS_FLOOR_X + cosf(yaw) * TCS_FLOOR_Y, dy = RED_PAD_END_Y - sy;
        if (fabsf(dy) < 0.10f) { py += dy; logf_("maze entrance: floor sensor left the red pad - y %+.0f mm, now %.3f", dy * 1000, py); }
        else logf_("maze entrance: red pad edge %.0f mm from the believed spot - not used", dy * 1000);
        redFix = true;
      }
    }
    float rem = 1.455f - py;
    if (rem < 0.004f) break;
    float cx, cy; centre(0, 0, cx, cy);
    mazeSteer(mazeSpeed(rem), HP_F, px - cx, py > S1_H + 0.03f);   // heading +y: line to the left when cx < px
  }
  fullStop();
  logf_("maze entrance: in c1 r1 at %.3f %.3f (red pad %s, %d red readings)", px, py, redFix ? "used" : "NOT seen", redN);
  return true;
}

#if defined(SIL) && defined(SIL_REVERSE_DEAD_ENDS)
bool mazeRearClear(float clearance) {
  const float rear = D[TOF_BACK];
  return uint32_t(tele.ms - rangeVoteMs[TOF_BACK]) <= 160
      && rear > clearance && rear < rngMax(TOF_BACK);
}

// Keep the body facing the tile while retracing the confirmed entry corridor.
// Zero means the normal planner should handle this departure.
int reverseFromTile(int c, int r, int h) {
  const int rear = (h + 2) % 4, pc = c + DC[rear], pr = r + DR[rear];
  if (!tileCounts(c, r) || !inGrid(pc, pr) || !mazeVisited[pc][pr] || !sureOpen(c, r, rear) ||
      fabsf(wrapA(HANG[h] - yaw)) > 0.09f || !mazeRearClear(0.16f)) return 0;
  for (int d = 0; d < 4; d++) if (d != rear && !sureWall(c, r, d)) return 0;
  int first = 1;
  while (first < pathN && pathC[first] == c && pathR[first] == r) first++;
  if (first == pathN || pathC[first] != pc || pathR[first] != pr) return 0;
  int target = first;
  int cells = 1;
#ifdef SIL_REVERSE_CORRIDOR
  // Extend only through visited straight cells on the same planned leg. A
  // junction, unconfirmed side wall or unknown opening ends the reverse leg.
  while (target + 1 < pathN && pathH[target + 1] == rear) {
    const int tc = pathC[target], tr = pathR[target];
    const int nc = pathC[target + 1], nr = pathR[target + 1];
    if (nc != tc + DC[rear] || nr != tr + DR[rear] || !mazeVisited[nc][nr] ||
        !sureOpen(tc, tr, rear) || !sureWall(tc, tr, (rear + 1) % 4) ||
        !sureWall(tc, tr, (rear + 3) % 4)) break;
    target++;
    cells++;
  }
#endif
  const int tc = pathC[target], tr = pathR[target];
  int onward = target + 1;
  while (onward < pathN && pathC[onward] == tc && pathR[onward] == tr) onward++;
  const int nextHeading = pathH[min(onward, pathN - 1)];
  // Continuing straight back would merely postpone the U-turn.
  if (nextHeading == rear) return 0;
  float tx, ty;
  centre(tc, tr, tx, ty);
  const float ax = DC[h], ay = DR[h], deadline = tSim + 3.0f + 2.0f * cells;
  const float lateral = (px - tx) * ay - (py - ty) * ax;
  if (fabsf(lateral) > 0.035f) return 0;
  logf_("S2_REVERSE from c%d r%d to c%d r%d cells=%d", c + 1, r + 1, tc + 1, tr + 1, cells);
  while (tSim < deadline) {
    float rem = (px - tx) * ax + (py - ty) * ay;
    if (rem <= 0.006f) {
      fullStop();
      logf_("S2_REVERSE done at c%d r%d cells=%d", tc + 1, tr + 1, cells);
      return 1;
    }
    float lat = (px - tx) * ay - (py - ty) * ax;
    // Leave more clearance at speed. The wall beyond the parent centre can
    // legitimately be only about 50 mm from the rear sensor at the stop.
    const float rearMargin = 0.040f + 0.10f * fmaxf(fabsf(lastL), fabsf(lastR));
    if (!mazeRearClear(rearMargin) || fabsf(lat) > 0.042f ||
        fabsf(wrapA(HANG[h] - yaw)) > 0.18f) break;
    mazeSteer(-fminf(0.13f, mazeSpeed(rem)), HANG[h], -lat, false);
    step();
    mazeSense();
  }
  fullStop();
  logf_("S2_REVERSE stopped: rear %.0f mm, heading error %.1f degrees",
        D[TOF_BACK] * 1000, wrapA(HANG[h] - yaw) * 57.3f);
  return -1;
}
#endif

// If driving out of a cell repeatedly hits the static brake threshold, try another route
// without waiting for the six-second encoder recovery. Never convert a brake into a wall vote.
bool blockedDeparture(int c, int r, int h) {
  if (!inGrid(c,r) || !inGrid(c+DC[h],r+DR[h]) || fabsf(wrapA(yaw-HANG[h])) > 0.12f) return false;
  float cx, cy; centre(c,r,cx,cy);
  if (fabsf(px-cx)>0.075f || fabsf(py-cy)>0.075f) return false;
  return (rangeFresh[TOF_FRONT] && D[TOF_FRONT] > 0 && D[TOF_FRONT] < TOF_STOP) ||
         (rangeFresh[US_FRONT] && D[US_FRONT] > 0 && D[US_FRONT] < US_STOP);
}

bool runMaze() {
  const float deadline = tSim + 600.0f;
  int sc = -1, sr = -1, sh = -1, sn = 0;
  senseHook = mazeSense;
  int h = 0, wait = 0, closeC = -1, closeR = -1, closeH = -1;
  bool running = false;
  float lastMove = tSim, lx = px, ly = py;
  while (true) {
    step(); mazeSense();
    if (tSim >= deadline) { fullStop(); logf_("maze timeout"); return false; }
    int ax = DC[h], ay = DR[h];
    if (hypotf(px - lx, py - ly) > 0.03f) { closeH = -1; lastMove = tSim; lx = px; ly = py; }
    if (running) {
      int cc, cr; cellOf(px, py, cc, cr);
      cc = max(0, min(COLS - 1, cc)); cr = max(0, min(ROWS - 1, cr));
      float cx, cy; centre(cc, cr, cx, cy);
      float along = (px - cx) * ax + (py - cy) * ay;
      int dc, dr;
      if (py < MY0) { dc = 0; dr = 0; }
      else if (along > 0.02f && edge(cc, cr, h) == OPEN && !(stalledEdges[cc][cr] & (1u << h))) { dc = cc + ax; dr = cr + ay; }
      else { dc = cc; dr = cr; }
      bool ok = nextPlan(dc, dr, h);
      int k = ok ? fwdCount() : 0;
      float tx, ty; centre(dc + ax * k, dr + ay * k, tx, ty);
      float rem = (tx - px) * ax + (ty - py) * ay;
      if (rem > 0.004f) mazeSteer(mazeSpeed(rem), HANG[h], -(tx - px) * ay + (ty - py) * ax, py > MY0 + 0.05f);
      if (rem <= 0.004f || frontBrakeNeeded()) {
        if (rem > 0.004f && blockedDeparture(cc,cr,h)) {
          if (cc==closeC && cr==closeR && h==closeH) {
            stalledEdges[cc][cr] |= 1u << h;
            stalledEdges[cc+ax][cr+ay] |= 1u << ((h+2)%4);
            logf_("close boundary c%d r%d h%d, replanning",cc+1,cr+1,h);
            closeH = -1;
          } else { closeC=cc; closeR=cr; closeH=h; }
        } else if (rem <= 0.004f) closeH=-1;
        fullStop(); running = false; wait = 0;
      }
    } else {
      setVW(0, 0);
      int c, r; cellOf(px, py, c, r);
      if (!inGrid(c, r)) { logf_("pose outside maze"); return false; }
      if (!nextPlan(c, r, h)) { logf_("no path at c%d r%d", c + 1, r + 1); return false; }
      if (pathN == 1) {
        if (rechecking) {
          rescanBoundary(c, r, h);
          lastMove = tSim; wait = 0;
          continue;
        }
        if (c == END_C && r == END_R && !exploring) {
          float cx, cy;
          centre(c, r, cx, cy);
          bool atExit = fabsf(px - cx) <= 0.08f && fabsf(py - cy) <= 0.08f;
          if (!atExit) logf_("exit cell reached off centre at %.3f %.3f", px, py);
          return atExit;
        }
        wait++;
        if (MAZE_CAMERA_ONLY) {
          if (MAZE_TCS_ON_DEMAND && wait == 75 && requestMazeFloorSample(c, r, h)) {
            wait = 0;
            continue;
          }
          if (wait > 150) {
            logf_("no reliable camera reading from c%d r%d heading %d", c + 1, r + 1, h);
            return false;
          }
        } else if (needed(c, r) && (!cameraExploration || evidence[c][r].visit)) {
          // Floor colour is sampled in motion. At most 15 more frames (0.30 s)
          // for the existing three agreeing samples. No stationary wall scan or blind reversal.
          if (wait >= 15) {
            deferredTile[c][r] = true;
            logf_("no stable tile at c%d r%d, leaving unknown", c + 1, r + 1);
            wait = 0;
          }
        } else if (wait >= 25) {
          requestFloorVisit(c, r, h);
          wait = 0;
        }
        continue;
      }
#if defined(SIL) && defined(SIL_REVERSE_DEAD_ENDS)
      const int reversed = reverseFromTile(c, r, h);
      if (reversed < 0) return false;
      if (reversed > 0) {
        lastMove = tSim; lx = px; ly = py; wait = 0;
        continue;
      }
#endif
      h = pathH[1];
      float tErr = fabsf(wrapA(HANG[h] - yaw));
      if (tErr > 0.02f && !turnTo(HANG[h], 0.02f)) return false;
      // v4.6x3: a slow turn (4-6 s) is not "no progress" (run 5: 11 false wiggles). v4.6x6: only a real turn
      // (> 17 deg) - run 7 looped 75 s at c4 r2 with +1 deg turns and the stuck guard never fired.
      if (tErr > 0.3f) { lastMove = tSim; lx = px; ly = py; }
      running = true;
    }
    if (tSim - lastMove > 6.0f) {
      logf_("wiggle, no progress for 6s");
      {                                      // Two stalled attempts close the traversal, without claiming a physical wall.
        int cc, cr; cellOf(px, py, cc, cr);
        if (cc == sc && cr == sr && h == sh) sn++; else { sc = cc; sr = cr; sh = h; sn = 1; }
        if (sn >= 2 && inGrid(cc, cr)) {
          const int nc = cc + DC[h], nr = cr + DR[h];
          stalledEdges[cc][cr] |= 1u << h;
          if (inGrid(nc, nr)) stalledEdges[nc][nr] |= 1u << ((h + 2) % 4);
          sn = 0;
          logf_("stuck twice at c%d r%d heading %d: traversal blocked, wall unverified", cc + 1, cr + 1, h);
        }
      }
      for (int i = 0; i < 20 && D[TOF_BACK] > 0.10f && D[TOF_BACK] < rngMax(TOF_BACK); i++) {
        setVW(-0.08f, 0); step();
      }
      fullStop();
      lastMove = tSim; running = false;
    }
  }
}

// ============================================================ SECTION 1: grid + A*
#define G 0.02f
#define NX 122
#define NY 68
// v4.6h (9 Dec 2026): the real robot reaches 85 mm from its centre (team measurement), not 75 mm. Its left-front
// corner caught a box corner on the arena. All radii +10 mm (same 11 mm grid margin over the body as before).
static const float R_BODY = 0.085f;
static const float R_HARD = 0.096f, R_INF = 0.106f, R_SOFT = 0.15f;   // 85 mm body + grid margin (was 0.086 / 0.096 / 0.14)
uint8_t occ[NX * NY], wallCell[NX * NY];       // 8 KB each: internal RAM
uint8_t hitC[NX * NY];                         // v4.6d: how often a cell was seen (2 = obstacle, carved back to 0 = free)
bool clearDirty = false;                       // v4.6d: a cell was freed -> clearD must be rebuilt
float cellX(int k);
float cellY(int k);
float *clearD;                                 // 33 KB  (PSRAM)
bool newObs = false;
struct Off { int8_t di, dj; float dd; };
Off offs[300]; int nOff = 0;

void stamp(int i, int j) {
  for (int k = 0; k < nOff; k++) {
    int a = i + offs[k].di, b = j + offs[k].dj;
    if (a >= 0 && a < NX && b >= 0 && b < NY && offs[k].dd < clearD[b * NX + a]) clearD[b * NX + a] = offs[k].dd;
  }
}
void mark(int i, int j) {
  if (i < 0 || i >= NX || j < 0 || j >= NY || occ[j * NX + i]) return;
  occ[j * NX + i] = 1; hitC[j * NX + i] = 4; newObs = true;
  stamp(i, j);
}
// v4.6d: one sensor hit is not an obstacle yet - a cell needs 2 hits (a single noisy ToF/sonar reading
// used to close a gap for good, team test 8 Dec)
void hit(int i, int j) {
  if (i < 0 || i >= NX || j < 0 || j >= NY) return;
  int k = j * NX + i;
  if (occ[k]) { if (hitC[k] < 4) hitC[k]++; return; }
  if (++hitC[k] >= 2) mark(i, j);
}
// v4.6d: a ToF beam that reached further shows the cells before its hit are free: wear them down
// (a box ghost-placed into a gap by the 25 deg beam is removed once a beam looks straight through the gap)
void carve(int i, int j) {
  if (i < 0 || i >= NX || j < 0 || j >= NY) return;
  int k = j * NX + i;
  if (wallCell[k] || !hitC[k]) return;
  hitC[k]--;
  if (occ[k] && hitC[k] == 0) { occ[k] = 0; clearDirty = true; }
}
void rebuildClear() {
  for (int k = 0; k < NX * NY; k++) clearD[k] = 9.0f;
  for (int k = 0; k < NX * NY; k++) if (occ[k]) stamp(k % NX, k / NX);
  clearDirty = false;
}
void markRect(float x0, float y0, float x1, float y1) {
  for (int j = max(0, (int)(y0 / G)); j <= min(NY - 1, (int)(y1 / G)); j++)
    for (int i = max(0, (int)(x0 / G)); i <= min(NX - 1, (int)(x1 / G)); i++) mark(i, j);
}
void gridInit() {
  memset(occ, 0, sizeof(occ)); memset(hitC, 0, sizeof(hitC));
  for (int k = 0; k < NX * NY; k++) clearD[k] = 9.0f;
  nOff = 0;
  for (int dj = -8; dj <= 8; dj++) for (int di = -8; di <= 8; di++) {
    float dd = hypotf(di, dj) * G;
    if (dd <= R_SOFT + 1e-6f && nOff < 300) offs[nOff++] = {(int8_t)di, (int8_t)dj, dd};
  }
  markRect(0, 0, S1_W, 0.006f); markRect(0, 0, 0.006f, S1_H); markRect(S1_W - 0.006f, 0, S1_W, S1_H);
  markRect(0, S1_H - 0.006f, S1_GAP_L, S1_H + 0.14f); markRect(S1_GAP_R, S1_H - 0.006f, S1_W, S1_H + 0.14f);
  memcpy(wallCell, occ, sizeof(occ));
}

// drop sensed obstacles within rad (arena walls stay) and rebuild the clearance map
void forgetNear(float rad) {
  for (int k = 0; k < NX * NY; k++)
    if (!wallCell[k] && hypotf(cellX(k) - px, cellY(k) - py) < rad) { occ[k] = 0; hitC[k] = 0; }
  rebuildClear();
  newObs = true;
}

// 12 Dec (team, arena): camera box check in Section 1. The camera sits high on the robot and looks down at the white
// floor: black boxes are dark. Per image column the nearest dark pixel is where a box stands on the floor (its foot,
// projected with the floor table of buildPix). A frame is used only if the camera's box straight ahead agrees with
// the front ToF within 6 cm; then the columns of that same box (feet within 5 cm of their neighbour) are marked, 0.25 -
// 0.75 m ahead - its true width, where the 25 deg ToF beam smears it into gaps. Off: -DS1_CAM_BOXES=0.
#ifndef S1_CAM_BOXES
#define S1_CAM_BOXES 1
#endif
uint32_t s1CamFrames = 0, s1CamUsed = 0, s1CamMarks = 0;
void s1CamBoxes() {
#if S1_CAM_BOXES && !defined(PRACTICE_S1)
  if (!camNew || nPix == 0 || fabsf(tiltNow) > 0.01f) return;
  camNew = false;
  if (fabsf(gyroZ()) > 0.3f) return;                     // blurred while turning
  s1CamFrames++;
  static float footD[CAM_W], footY[CAM_W];
  static uint8_t bright[MAX_PIX];
  for (int u = 0; u < CAM_W; u++) footD[u] = 9;
  int hist[64] = {0};
  for (int i = 0; i < nPix; i++) {
    float r, g, b; camRGB(camImg[pixIdx[i]], camGain, r, g, b);
    int m = (int)fminf(255, fmaxf(r, fmaxf(g, b)));
    bright[i] = (uint8_t)m; hist[m >> 2]++;
  }
  int med = 0;
  for (int acc = 0; med < 63 && acc + hist[med] < nPix / 2; med++) acc += hist[med];
  const float th = fmaxf(40.0f, 0.55f * (med * 4 + 2));   // dark = under 55 % of the (white floor) median
  for (int i = 0; i < nPix; i++) {
    if (bright[i] >= th) continue;
    int u = pixIdx[i] % CAM_W;
    if (u < 2) continue;                                   // left edge columns read false colour (test bench)
    if (pixGx[i] < footD[u]) { footD[u] = pixGx[i]; footY[u] = pixGy[i]; }
  }
  const float front = D[TOF_FRONT];
  if (front <= TOF_MIN || front > 0.95f) return;
  const float tofAhead = SENS[TOF_FRONT].x + front;       // robot centre -> what the front ToF sees
  int u0 = -1; float best = 9;
  for (int u = 0; u < CAM_W; u++)
    if (footD[u] < 9 && fabsf(footY[u]) < 0.05f && fabsf(footD[u] - tofAhead) < best) { best = fabsf(footD[u] - tofAhead); u0 = u; }
  if (u0 < 0 || best > 0.06f) return;                     // camera and front ToF disagree: not used
  s1CamUsed++;
  const float c_ = cosf(yaw), s_ = sinf(yaw), WM = 0.06f;
  for (int dir = -1; dir <= 1; dir += 2) {
    float prev = footD[u0];
    for (int u = (dir < 0 ? u0 : u0 + 1); u >= 0 && u < CAM_W; u += dir) {
      if (footD[u] >= 9 || fabsf(footD[u] - prev) > 0.05f) break;   // end of this box
      prev = footD[u];
      if (footD[u] < 0.25f || footD[u] > 0.75f) continue;
      const float wx = px + c_ * footD[u] - s_ * footY[u], wy = py + s_ * footD[u] + c_ * footY[u];
      if (wx < WM || wx > S1_W - WM || wy < WM || wy > S1_H - WM) continue;   // the arena walls are black too
      hit((int)(wx / G), (int)(wy / G));
      s1CamMarks++;
    }
  }
  if (s1CamUsed % 50 == 1) logf_("S1 camera boxes: %lu frames, %lu agreed with the front ToF, %lu cells marked",
                                 (unsigned long)s1CamFrames, (unsigned long)s1CamUsed, (unsigned long)s1CamMarks);
#endif
}

void s1Sense() {
#ifdef PRACTICE_S1
  bool fix = false;                              // no real walls: never correct the position from them
#else
  bool fix = nearCardinal(0.05f);
#endif
  for (int n = 0; n < N_SENS; n++) {
    if (!rangeFresh[n]) continue;
    float d = D[n];
    if (d <= TOF_MIN && !SENS[n].sonar) continue;
    float ox, oy, a; ray(n, ox, oy, a);
    // v4.6d: free space along a valid ToF beam (not sonar: its 30 deg cone sees past box corners)
    if (!SENS[n].sonar && d < rngMax(n)) {
      float lim = fminf(d - 0.05f, S1_TOF_MAP);
      for (float t = 0.03f; t < lim; t += 0.015f) carve((int)((ox + t * cosf(a)) / G), (int)((oy + t * sinf(a)) / G));
    }
    if (d >= rngMax(n) || (SENS[n].sonar && d > S1_US_MAP)) continue;
    if (!SENS[n].sonar && d > S1_TOF_MAP) continue;      // v4.6d: 45 cm (the 25 deg beam is +-10 cm wide there)
    float hx = ox + d * cosf(a), hy = oy + d * sinf(a);
    if (fix && d > TOF_MIN && axisSens(n)) {
      const float faces[4] = {0.006f, S1_W - 0.006f, 0.006f, S1_H - 0.006f};
      for (int f = 0; f < 4; f++) {
        bool isx = f < 2;
        if (isx && fabsf(sinf(a)) < 0.06f && fabsf(hx - faces[f]) < 0.03f) px += 0.25f * (faces[f] - hx);
        else if (!isx && fabsf(cosf(a)) < 0.06f && fabsf(hy - faces[f]) < 0.03f &&
                 (faces[f] < 1 || hx < 0.09f || hx > 0.35f)) py += 0.25f * (faces[f] - hy);
      }
    }
    // v4.6l: hits within 4.5 cm of a wall face are the wall itself (beam width + 1-2 cm pose error), not a box.
    // Run 9 Dec: such hits lined the left wall and the gap mouth and closed the 4.6 cm the 85 mm body has there.
    // A real box that near a wall leaves no way past anyway; its far face is still mapped.
    const float WM = 0.045f;
    if (hx > WM && hx < S1_W - WM && hy > WM && hy < S1_H - WM) {
      hit((int)(hx / G), (int)(hy / G));
      if (SENS[n].sonar) hit((int)((hx + 0.01f * cosf(a)) / G), (int)((hy + 0.01f * sinf(a)) / G));
    }
  }
  s1CamBoxes();                                  // 12 Dec: camera box check (front ToF verified)
}

// A* -> path cells in apath (start excluded), returns count
int apath[NX * NY / 4], apathN = 0;
PQ *heap; int heapN = 0;                       // 100 KB (PSRAM)
void hpush(PQ e) { int i = heapN++; heap[i] = e; while (i && heap[(i - 1) / 2].f > heap[i].f) { PQ t = heap[i]; heap[i] = heap[(i - 1) / 2]; heap[(i - 1) / 2] = t; i = (i - 1) / 2; } }
PQ hpop() {
  PQ top = heap[0]; heap[0] = heap[--heapN]; int i = 0;
  while (true) {
    int l = 2 * i + 1, r = l + 1, m = i;
    if (l < heapN && heap[l].f < heap[m].f) m = l;
    if (r < heapN && heap[r].f < heap[m].f) m = r;
    if (m == i) break;
    PQ t = heap[i]; heap[i] = heap[m]; heap[m] = t; i = m;
  }
  return top;
}
static float *bestA; static int *prevA;         // 33 + 33 KB (PSRAM)
void gridAlloc() {
  clearD = (float *)bigAlloc(sizeof(float) * NX * NY);
  heap = (PQ *)bigAlloc(sizeof(PQ) * NX * NY);
  bestA = (float *)bigAlloc(sizeof(float) * NX * NY);
  prevA = (int *)bigAlloc(sizeof(int) * NX * NY);
}

bool astar(float sx, float sy, float gx, float gy, float hard = R_HARD) {
  int si = sx / G, sj = sy / G, gi = gx / G, gj = gy / G;
  int s = sj * NX + si, g = gj * NX + gi;
  // v4.6c: the robot may already stand closer than "hard" to something (it stopped next to a box, or a wall reading
  // landed near it). Cells within 10 cm of where it stands may then be used, at a high cost, so it can drive out
  // instead of finding "no path" for ever (team test 8 Dec: 30 x "no path" at the same spot).
  const int ESC = (int)(0.10f / G);
  // v4.6u (robot 10 Dec, run 8: touched boxes 8 and 1 although both were mapped): the escape zone let A* use ANY
  // cell near the start, even inside a box, and it moved with the robot - short legs (40, 38 mm) inched it through
  // a 12.7 cm gap between boxes 4 and 8. Now an escape cell must be no closer to anything than the robot is now
  // (1 cm grid slack): it can only drive out, never in. With good clearance at the start there is no escape zone.
  int sk = (si >= 0 && si < NX && sj >= 0 && sj < NY) ? sj * NX + si : -1;
  const float escMin = (sk >= 0 ? fminf(clearD[sk], hard) : hard) - 0.01f;
  for (int k = 0; k < NX * NY; k++) { bestA[k] = 1e9f; prevA[k] = -1; }
  bestA[s] = 0; heapN = 0; hpush({0, 0, s});
  static const int8_t DI[8] = {1, -1, 0, 0, 1, 1, -1, -1}, DJ[8] = {0, 0, 1, -1, 1, -1, 1, -1};
  while (heapN) {
    PQ e = hpop();
    if (e.k == g) {
      int n = 0;
      for (int k = g; k != s && k >= 0 && n < (int)(sizeof(apath) / sizeof(int)); k = prevA[k]) apath[n++] = k;
      for (int i = 0; i < n / 2; i++) { int t = apath[i]; apath[i] = apath[n - 1 - i]; apath[n - 1 - i] = t; }
      apathN = n;
      return true;
    }
    if (e.d > bestA[e.k] || heapN >= NX * NY - 8) continue;
    int i = e.k % NX, j = e.k / NX;
    for (int q = 0; q < 8; q++) {
      int a = i + DI[q], b = j + DJ[q];
      if (a < 0 || a >= NX || b < 0 || b >= NY) continue;
      int k2 = b * NX + a;
      float cl = clearD[k2];
      if (cl < hard && (abs(a - si) > ESC || abs(b - sj) > ESC || cl < escMin)) continue;
      float m = cl < R_INF ? 25.0f : cl < R_SOFT ? 1.0f + 2.5f * (R_SOFT - cl) / (R_SOFT - R_INF) : 1.0f;
      float d2 = e.d + (q < 4 ? 1.0f : 1.41421356f) * m;
      if (d2 < bestA[k2]) {
        bestA[k2] = d2; prevA[k2] = e.k;
        int adx = abs(a - gi), ady = abs(b - gj);
        hpush({d2 + max(adx, ady) + 0.41421356f * min(adx, ady), d2, k2});
      }
    }
  }
  apathN = 0;
  return false;
}
float cellX(int k) { return (k % NX + 0.5f) * G; }
float cellY(int k) { return (k / NX + 0.5f) * G; }

bool lineOk(float x0, float y0, float x1, float y1, float far = R_INF) {
  float L = hypotf(x1 - x0, y1 - y0);
  int n = (int)(L / 0.01f) + 1;
  // v4.6d: standing closer than R_HARD to something (after a stop next to a box), the first 8 cm may pass
  // cells as clear as the one it stands on, so it can drive away instead of "blocked" for ever
  int i0 = x0 / G, j0 = y0 / G;
  float nearT = R_HARD;
  if (i0 >= 0 && i0 < NX && j0 >= 0 && j0 < NY) nearT = fminf(R_HARD, clearD[j0 * NX + i0] - 0.001f);
  for (int k = 0; k <= n; k++) {
    float f = (float)k / n, x = x0 + (x1 - x0) * f, y = y0 + (y1 - y0) * f;
    int i = x / G, j = y / G;
    if (i < 0 || i >= NX || j < 0 || j >= NY) return false;
    if (clearD[j * NX + i] < (f * L < 0.08f ? nearT : far)) return false;
  }
  return true;
}
void pickSeg(float &hd, float &dist) {
  const float Q = PI_F / 4;
  for (int k = apathN - 1; k >= 0; k--) {
    float dx = cellX(apath[k]) - px, dy = cellY(apath[k]) - py, L = hypotf(dx, dy);
    if (L < 0.03f) break;
    float a = atan2f(dy, dx), q = roundf(a / Q) * Q;
    if (fabsf(L * sinf(a - q)) > 0.016f) continue;
    float d = L * cosf(a - q);
    if (lineOk(px, py, px + d * cosf(q), py + d * sinf(q))) { hd = wrapA(q); dist = d; return; }
  }
  int k = min(apathN - 1, 2);
  hd = atan2f(cellY(apath[k]) - py, cellX(apath[k]) - px);
  dist = hypotf(cellY(apath[k]) - py, cellX(apath[k]) - px);
}

const float S1_GX = 0.5f * (S1_GAP_L + S1_GAP_R), S1_EXIT_Y = S1_H + 0.055f;
#ifdef PRACTICE_S1
const float S1_GY = S1_H + 0.05f;
bool s1AtApproach() { return py > S1_H - 0.10f && fabsf(px - S1_GX) < 0.03f; }
#else
// Finish the grid route inside Section 1. Turn here with space between the chassis and divider.
const float S1_GY = S1_H - 0.12f;
bool s1AtApproach() { return fabsf(py - S1_GY) < 0.022f && fabsf(px - S1_GX) < 0.019f; }
#endif

// ---- v4.6i (9 Dec 2026): the robot got lost by ~35 cm (wheels turned while it hardly moved) and said
// "Section 1 done" at (0.22, 1.14) while it really stood at about (0.30, 0.79). Two checks:
// (1) stuck check while driving: the front range must shrink by the distance the wheels report;
// (2) exit check: before finishing, the ToF readings must fit the arena walls at the believed pose; if not,
//     search +-40 cm for the pose that fits best, move there and forget the (shifted) box map.

// distance from (ox, oy) along angle a to the arena walls (the exit gap counts as open: returns 9)
float s1WallDist(float ox, float oy, float a) {
  const float L = 0.006f, R = S1_W - 0.006f, B = 0.006f, T = S1_H - 0.006f;
  float c = cosf(a), s = sinf(a), tx = 9, ty = 9;
  if (c > 1e-4f) tx = (R - ox) / c; else if (c < -1e-4f) tx = (L - ox) / c;
  if (s > 1e-4f) ty = (T - oy) / s; else if (s < -1e-4f) ty = (B - oy) / s;
  if (ty < tx) {
    if (s > 0) { float hx = ox + ty * c; if (hx > S1_GAP_L && hx < S1_GAP_R) return 9; }
    return ty;
  }
  return tx;
}
// how badly the ToF readings Dm[] disagree with the walls if the robot stood at (x, y): readings LONGER than the
// wall distance are impossible (a box can only make them shorter). good = readings that match a wall.
float s1PoseBad(const float *Dm, float x, float y, int &good) {
  float c = cosf(yaw), s = sinf(yaw), bad = 0;
  good = 0;
  for (int n = TOF_FRONT; n <= TOF_BACK; n++) {
    float d = Dm[n];
    if (d <= TOF_MIN || d >= TOF_FAR_MAX) continue;
    float ox = x + c * SENS[n].x - s * SENS[n].y, oy = y + s * SENS[n].x + c * SENS[n].y;
    float e = s1WallDist(ox, oy, yaw + SENS[n].a);
    if (e > 1.2f) continue;                                // open gap or out of range: says nothing
    float r = d - e;
    if (r > 0.04f) bad += fminf(r, 0.30f);
    else if (r > -0.04f) good++;
  }
  return bad;
}
// v4.6o: the +-40 cm wall-fit search of the exit check, also used after a STUCK. Averages 6 readings standing still.
// Returns true if a pose with no impossible readings and at least 2 more matches lies more than 6 cm away.
// (plain out-parameters, no struct: the .ino converter puts prototypes above any type defined here)
bool s1Refit(float &bad, float &b2, float &bx, float &by, int &good, int &g2) {
  fullStop();
  float Dm[N_SENS] = {0};
  for (int k = 0; k < 6; k++) { step(); for (int n = 0; n < N_SENS; n++) Dm[n] += D[n] / 6.0f; }
  bad = s1PoseBad(Dm, px, py, good);
  // v4.6n: always search. Run 9 Dec: 2 matches here passed at once, but the real spot (21 cm back) matched 4-5.
  bx = px; by = py; float bs = 1e9f;
  for (float dy = -0.40f; dy <= 0.401f; dy += 0.02f)
    for (float dx = -0.40f; dx <= 0.401f; dx += 0.02f) {
      float x = px + dx, y = py + dy;
      if (x < R_BODY || x > S1_W - R_BODY || y < R_BODY || y > S1_H - R_BODY + 0.03f) continue;
      int g; float b = s1PoseBad(Dm, x, y, g);
      float sc = b - 0.03f * g + 0.02f * hypotf(dx, dy);   // fewest impossible readings, most matches, smallest jump
      if (sc < bs) { bs = sc; bx = x; by = y; }
    }
  b2 = s1PoseBad(Dm, bx, by, g2);
  return b2 < 0.04f && g2 >= good + 2 && hypotf(bx - px, by - py) > 0.06f;   // clearly better somewhere else
}
// v4.6o: something the ToFs cannot see stopped the robot (SIL 9 Dec: a 25 mm strip under every beam). Mark the
// cells just ahead as a blocker that "forget obstacles" keeps (wallCell 2), or the next plan drives into it again.
// Never in the last 6 cm before the exit wall (a wrong mark there would close the gap for good).
void s1MarkBlocker() {
  for (int k = -4; k <= 4; k++) {
    float aa = yaw + k * 0.17f, hx = px + (R_BODY + 0.02f) * cosf(aa), hy = py + (R_BODY + 0.02f) * sinf(aa);
    if (hx > 0.012f && hx < S1_W - 0.012f && hy > 0.012f && hy < S1_H - 0.06f) {
      int i = (int)(hx / G), j = (int)(hy / G);
      if (i < 0 || i >= NX || j < 0 || j >= NY) continue;
      if (!wallCell[j * NX + i]) wallCell[j * NX + i] = 2;
      hitC[j * NX + i] = 4; mark(i, j);
    }
  }
  clearDirty = true; newObs = true;
}
bool s1ExitOk() {
#ifdef PRACTICE_S1
  return true;                                             // no real walls on the practice carpet
#else
  float bad, b2, bx, by; int good, g2;
  // v4.6o (SIL 9 Dec): next to the gap small "better" fits are not reliable - a 3-match fit moved a correct pose 8 cm
  // sideways (ended 11 cm off), a 2-match one moved a robot already in the gap 19 cm back. The real losses were
  // 20-35 cm: move only for 3+ matches and more than 12 cm.
  bool better = s1Refit(bad, b2, bx, by, good, g2) && g2 >= 3 && hypotf(bx - px, by - py) > 0.12f;
  // v4.6o: already inside the gap passage (past the wall face at 1.214) with nothing impossible: the search cannot
  // place a robot there (SIL 9 Dec: a robot really at y 1.257 was moved 18 cm back into the field)
  if (bad < 0.08f && py > S1_H + 0.02f) better = false;
  // v4.6s (robot 10 Dec, run 6): at the gap mouth (0.221, 1.125) nothing was impossible (0.00 m off) but only 1
  // reading matched a wall, so a 3-match fit 12 cm south "won" - and the robot really was in the gap (the team saw it
  // stop at the Section 2 entrance). In the last 15 cm before the gap the walls the ToFs can see are few: with no
  // impossible reading, trust the pose. A real loss (v4.6i: 35 cm off) shows up as impossible readings (> 0.04 m).
  if (bad < 0.04f && py > S1_H - 0.15f && px > S1_GAP_L && px < S1_GAP_R) better = false;
  if (bad < 0.08f && !better) return true;
  logf_("S1 exit check: ToF do NOT fit the walls at %.3f %.3f (%d match, %.2f m off) - lost; best fit %.3f %.3f (%d match, %.2f m off): moved there, box map cleared",
        px, py, good, bad, bx, by, g2, b2);
  px = bx; py = by;
  forgetNear(9.0f);
  return false;
#endif
}

// Accept side-wall feedback only when the two ranges agree with the chamber width.
// In front of the divider either sensor can still be looking out across the open field.
bool s1OpeningOffset(float &offset) {
  const float left = D[TOF_LF], right = D[TOF_RF];
  const float angle = wrapA(yaw - HP_F);
  if (fabsf(angle) > 0.15f || left <= TOF_MIN || right <= TOF_MIN || left >= 0.12f || right >= 0.12f)
    return false;
  const float width = (SENS[TOF_LF].y - SENS[TOF_RF].y + left + right) * cosf(angle);
  if (fabsf(width - (CELL - 0.012f)) > 0.026f) return false;
  offset = 0.5f * (left - right) * cosf(angle);
  return true;
}

// v4.6t (11 Dec): only one chamber wall in range. The ToF reports anything nearer than 30 mm as "nothing", so the
// other side is too close: the robot is in the chamber but more than ~2.5 cm off centre. Offset from the wall seen.
bool s1OpeningOffsetOne(float &offset) {
  const float left = D[TOF_LF], right = D[TOF_RF];
  const float angle = wrapA(yaw - HP_F), c = cosf(angle), half = 0.5f * (CELL - 0.012f);
  const bool l = left > TOF_MIN && left < 0.12f, r = right > TOF_MIN && right < 0.12f;
  if (fabsf(angle) > 0.15f || l == r) return false;
  offset = l ? (SENS[TOF_LF].y + left) * c - half : half - (right - SENS[TOF_RF].y) * c;
  return fabsf(offset) < 0.06f;
}

// v4.6t: facing +Y at the approach point (12 cm before the divider) the left pair sees the west arena wall
// (x 0.006) about 15 cm away: an absolute x fix before entering. The physical K1 run (old build) hit the divider
// left of the opening. Both sensors must agree (a box gives a short, different reading); fixes over 8 cm are refused.
bool s1WestWallFix(float &dx) {
  float sum = 0; int n = 0;
  for (int i = 0; i < 12; i++) {
    step();
    float c[2]; int k = 0;
    for (int s = TOF_LF; s <= TOF_LR; s++) {
      const float d = D[s];
      float ox, oy, a; ray(s, ox, oy, a);
      if (d > TOF_MIN && d < 0.40f && cosf(a) < -0.95f) c[k++] = 0.006f - (ox + d * cosf(a));
    }
    if (k == 2 && fabsf(c[0] - c[1]) < 0.02f) { sum += 0.5f * (c[0] + c[1]); n++; }
  }
  if (n < 6) return false;
  dx = sum / n;
  return fabsf(dx) < 0.08f;
}

// Near the exit, correct lateral drift from two agreeing west-wall ranges.
bool s1NearExitWallFix() {
#ifdef PRACTICE_S1
  return false;
#else
  if (px > 0.90f || py < 0.80f || !nearCardinal(0.06f)) return false;
  fullStop();
  float ranges[N_SENS] = {0};
  for (int k = 0; k < 8; k++) {
    step();
    for (int n = 0; n < N_SENS; n++) ranges[n] += D[n] / 8.0f;
  }
  if (fabsf(gyroZ()) > 0.2f) return false;
  float fixes[N_SENS];
  int count = 0;
  for (int n = 0; n < N_SENS; n++) {
    if (n == US_BACK || ranges[n] <= TOF_MIN || ranges[n] > 0.70f) continue;
    float ox, oy, a;
    ray(n, ox, oy, a);
    const float c = cosf(a);
    if (c < -0.97f) fixes[count++] = 0.006f - (ox + ranges[n] * c);
  }
  for (int i = 0; i < count; i++) {
    for (int j = i + 1; j < count; j++) {
      if (fabsf(fixes[i] - fixes[j]) >= 0.03f || fabsf(fixes[i]) >= 0.30f || fabsf(fixes[j]) >= 0.30f) continue;
      const float dx = 0.5f * (fixes[i] + fixes[j]);
      if (fabsf(dx) < 0.01f || px + dx < R_BODY - 0.01f) return false;
      logf_("S1 near-exit west-wall fix at %.3f %.3f: %+.0f mm", px, py, dx * 1000);
      px += dx;
      if (fabsf(dx) > 0.05f) forgetNear(0.60f);
      return true;
    }
  }
  return false;
#endif
}

// 12 Dec (team): on "no path", before backing off and spinning 90 deg: if a ToF reads a long way (>= 0.70 m, or no
// echo) in a direction within 100 deg of the goal, turn there at once, check the front ToF and the sonar both see
// >= 0.30 m (a ToF also reads "no echo" for anything nearer than 3 cm), drive up to 40 cm through it, then replan.
// The direction nearest the goal wins. Returns true if it moved.
bool s1OpenDirEscape() {
  const float goal = atan2f(S1_GY - py, S1_GX - px);
  float best = 9, bestA = 0, bestD = 0;
  for (int n = TOF_FRONT; n <= TOF_BACK; n++) {
    const float d = D[n];
    if (d < 0.70f) continue;
    float ox, oy, a; ray(n, ox, oy, a);
    const float off = fabsf(wrapA(a - goal));
    if (off < 1.75f && off < best) { best = off; bestA = a; bestD = d >= rngMax(n) ? 1.0f : d; }
  }
  if (best > 8) return false;
  logf_("S1: no path - open %.0f mm at %.0f deg (goal %.0f deg): turning there", bestD * 1000, bestA * 57.3f, goal * 57.3f);
  turnTo(bestA, 0.02f);
  for (int i = 0; i < 4; i++) step();
  if (D[TOF_FRONT] < 0.30f || D[US_FRONT] < 0.30f || D[TOF_FL] < 0.12f || D[TOF_FR] < 0.12f) {
    logf_("S1: open direction not clear after the turn (front %.0f, sonar %.0f mm)", D[TOF_FRONT] * 1000, D[US_FRONT] * 1000);
    return false;
  }
  const float want = fminf(0.40f, bestD - 0.25f), x0 = px, y0 = py, deadline = tSim + 5.0f;
  while (true) {
    step();
    const float done = hypotf(px - x0, py - y0);
    if (done >= want || tSim >= deadline) break;
    if (D[TOF_FRONT] < 0.15f || D[US_FRONT] < 0.12f || D[TOF_FL] < 0.08f || D[TOF_FR] < 0.08f) break;
    mazeSteer(fminf(0.15f, sqrtf(2 * fminf(ACC, 0.30f) * (want - done)) + 0.02f), bestA, 0, false);
  }
  fullStop();
  logf_("S1: drove %.0f mm through the open direction, now at %.3f %.3f", hypotf(px - x0, py - y0) * 1000, px, py);
  newObs = true;
  return hypotf(px - x0, py - y0) > 0.05f;
}

// v4.6t: straight move along hd holding the heading; dist < 0 = reverse. Stops on the front ToF (forward) or the
// back ToF (reverse) and after 6 s. Used only for the short moves at the opening.
bool s1Straight(float hd, float dist, float vmax) {
  const float x0 = px, y0 = py, deadline = tSim + 6.0f, sg = dist >= 0 ? 1.0f : -1.0f, want = fabsf(dist);
  while (true) {
    step();
    const float rem = want - sg * ((px - x0) * cosf(hd) + (py - y0) * sinf(hd));
    if (rem <= 0.004f) break;
    if (tSim >= deadline || (sg > 0 ? D[TOF_FRONT] < 0.040f : D[TOF_BACK] < 0.050f)) { fullStop(); return false; }
    mazeSteer(sg * fminf(vmax, sqrtf(2 * fminf(ACC, 0.30f) * rem) + 0.01f), hd, 0, false);
  }
  fullStop();
  return true;
}

// A timed-out turn that still ended close to +Y is good enough (before v4.6t it stopped the whole run).
bool s1FaceUp() { return turnTo(HP_F, 0.012f) || fabsf(wrapA(yaw - HP_F)) < 0.035f; }

// v4.6t: up to 3 tries. Each: face +Y, x fix from the west wall, shift sideways onto the gap line, enter at
// <= 0.10 m/s, check centring with both side ToFs. Blocked or off centre -> back out to the approach point (with
// the chamber's offset as the new x when it was measured) and try again. Before v4.6t any failure ended the run.
bool s1ParkAtOpening() {
  senseHook = nullptr;
#ifdef PRACTICE_S1
  return turnTo(HP_F, 0.012f);  // The carpet setup has no chamber or divider.
#else
#ifdef SIL_S1_XERR
  px += SIL_S1_XERR;  // SIL test only: odometry x error at the approach point (the physical K1 failure)
  logf_("SIL test: x error %+.0f mm added at the approach point", SIL_S1_XERR * 1000);
#endif
  for (int attempt = 1; attempt <= 3; attempt++) {
    if (!s1FaceUp()) { logf_("S1 opening: turn to +Y failed at %.3f %.3f", px, py); continue; }
    float dx;
    if (py < S1_H - 0.05f && s1WestWallFix(dx)) {
      logf_("S1 opening: west wall puts x at %.3f (odometry %.3f)", px + dx, px);
      px += dx;
    }
    const float shift = S1_GX - px;
    // Under 2 cm the entry steering corrects it (Webots seed 1: an 11 mm shift cost 10 s of turning).
    if (fabsf(shift) > 0.020f && py <= S1_H - 0.10f) {   // room to turn: body radius 8.5 cm + 1 cm to the divider
      const float hd = shift > 0 ? 0.0f : PI_F;
      logf_("S1 opening: shifting %+.0f mm in x before entering", shift * 1000);
      if (turnTo(hd, 0.012f) || fabsf(wrapA(yaw - hd)) < 0.035f) s1Straight(hd, fabsf(shift), 0.08f);
      if (!s1FaceUp()) continue;
    }
    const float deadline = tSim + 8.0f;
    bool blocked = false;
    while (true) {
      step();
      const float remaining = S1_EXIT_Y - py;
      if (remaining <= 0.004f) break;
      if (tSim >= deadline || D[TOF_FRONT] < 0.050f || D[US_FRONT] < 0.050f ||
          D[TOF_FL] <= 0.037f || D[TOF_FR] <= 0.037f) { blocked = true; break; }
      float lateral = px - S1_GX;
      float sensed;
      if (py >= S1_H - 0.016f && (s1OpeningOffset(sensed) || s1OpeningOffsetOne(sensed))) lateral = sensed;
      mazeSteer(fminf(0.10f, sqrtf(2 * fminf(ACC, 0.30f) * remaining)), HP_F, lateral, false);
    }
    fullStop();
    float offset = 0;
    bool pair = false, one = false;
    if (blocked) logf_("S1 opening approach %d blocked or timed out at %.3f %.3f", attempt, px, py);
    else if (s1FaceUp()) {
      pair = s1OpeningOffset(offset);
      one = !pair && s1OpeningOffsetOne(offset);
      if (pair && fabsf(offset) <= 0.020f) {
        px = S1_GX + offset;   // the chamber wall measurement is the lateral fix handed to Section 2
        logf_("S1 opening centred: lateral %+.0f mm, heading %.1f deg, y %.3f, try %d", offset * 1000, yaw * 57.2958f, py, attempt);
        return true;
      }
      if (pair || one) px = S1_GX + offset;
      logf_("S1 opening try %d not centred at %.3f %.3f heading %.1f (%s %+.0f mm)", attempt, px, py, yaw * 57.2958f,
            pair ? "both walls" : one ? "one wall" : "no walls", offset * 1000);
      // Last try: inside the chamber with a wall measured beside it - Section 2 centres on the walls itself;
      // stopping here would lose the rest of the run.
      if (attempt == 3 && (pair || one)) {
        logf_("S1 opening accepted off centre: lateral %+.0f mm, heading %.1f deg", offset * 1000, yaw * 57.2958f);
        return true;
      }
    }
    if (attempt < 3 && py > S1_GY + 0.01f) {
      s1FaceUp();
      if (!s1Straight(HP_F, -(py - S1_GY), 0.10f)) logf_("S1 opening: back-out stopped early at %.3f %.3f", px, py);
    }
  }
  logf_("S1 opening alignment not confirmed after 3 tries at %.3f %.3f heading %.1f", px, py, yaw * 57.2958f);
  return false;
#endif
}
// front range for the stuck check: front ToF if it sees something, else the sonar; which = sensor used
#define S1_FAR 100
float s1FrontRange(int &which) {
  // v4.6k: only near ToF readings (< 60 cm): far ones jump by a few cm, which looked like "not moving" (two false
  // STUCK calls at 72 and 90 cm, run 9 Dec); the sonar is not used any more for the same reason
  if (D[TOF_FRONT] > TOF_MIN && D[TOF_FRONT] < 0.60f) { which = TOF_FRONT; return D[TOF_FRONT]; }
  // v4.6j: back ToF as a stand-in (run 9 Dec: the front looked through the exit gap and saw nothing).
  // Returned negative so it also "shrinks" when the robot moves forward.
  if (D[TOF_BACK] > TOF_MIN && D[TOF_BACK] < 0.60f) { which = TOF_BACK; return -D[TOF_BACK]; }
  // v4.6l: far readings (60-115 cm) again, but checked over 10 cm with a 4 cm margin (S1_FAR flag; noise +-2 cm).
  // Run 9 Dec: driving north into the gap the front saw nothing and the back wall was 80 cm away - no check at all,
  // and the robot ended 23 cm short of where it thought.
  if (D[TOF_FRONT] > TOF_MIN && D[TOF_FRONT] < TOF_FAR_MAX) { which = TOF_FRONT + S1_FAR; return D[TOF_FRONT]; }
  if (D[TOF_BACK] > TOF_MIN && D[TOF_BACK] < TOF_FAR_MAX) { which = TOF_BACK + S1_FAR; return -D[TOF_BACK]; }
  which = -1; return 0;
}
// v4.6o: the range of the sensor a stuck-check window started with (same sign rule as s1FrontRange); NAN if it
// has no reading now. SIL 9 Dec: against a low strip the robot rocked, the front ToF suddenly saw something,
// the window switched sensor and counted that as "moving" - the check never fired while the wheels slipped 25 cm.
float s1RangeOf(int which) {
  int n = which % S1_FAR;
  float d = D[n];
  if (d <= TOF_MIN || d >= TOF_FAR_MAX) return NAN;
  return n == TOF_BACK ? -d : d;
}

#ifndef S1_STUCK_CHECK
#define S1_STUCK_CHECK 0                             // 12 Dec (team): 1 = the old STUCK check + refit
#endif
int s1Escapes = 0, s1NoPathRun = 0;
bool runS1() {
  s1Escapes = 0; s1NoPathRun = 0;
  senseHook = s1Sense;
  int stuck = 0, fails = 0, noPath = 0, exitFails = 0;
  while (true) {
    if (s1AtApproach()) {
      if (s1ExitOk()) return s1ParkAtOpening();
      if (++exitFails >= 3) return false;
    }
    s1NearExitWallFix();                             // Correct lateral drift before planning near the exit.
    if (clearDirty) rebuildClear();
    bool ok = astar(px, py, S1_GX, S1_GY);
    if (!ok || apathN == 0) ok = astar(px, py, S1_GX, S1_GY, R_BODY + 0.003f);   // squeeze: body radius + 3 mm
    if (!ok || apathN == 0) {
      // v4.6c: escalate instead of spinning for ever: back off, then forget more and more of the sensed map
      noPath++;
      // 12 Dec (team: it looped in Section 1): an escape resets noPath when the next plan works, so the robot could
      // bounce between two spots for ever. At most 2 escapes per run; after that the forget / look-around steps below.
      if (noPath <= 4 && s1Escapes < 2 && s1OpenDirEscape()) { s1Escapes++; continue; }
      if (D[TOF_BACK] > 0.12f) {                     // back off 6 cm first if nothing is behind
        for (int i = 0; i < 25; i++) { setVW(-0.12f, 0); step(); s1Sense(); if (D[TOF_BACK] < 0.08f) break; }
        fullStop();
      }
      // 12 Dec (team: Section 1 looped too much): forget every time - 35 cm, 80 cm, then the whole map from the 3rd
      // no-path in a row (or always after 10 in this run) - and look around only on the first two (was up to 6 spins)
      s1NoPathRun++;
      float rad = (noPath >= 3 || s1NoPathRun > 10) ? 9.0f : noPath >= 2 ? 0.80f : 0.35f;
      if (++fails >= 1) {
        logf_("S1: no way out on the map at %.3f %.3f - forgetting obstacles within %.0f cm", px, py, rad * 100);
        // v4.6p (robot 9 Dec): STUCK blocker marks (wallCell 2) boxed the robot in for 100 s - the 80 cm forget clears them too
        if (rad >= 0.80f)
          for (int k = 0; k < NX * NY; k++)
            if (wallCell[k] == 2 && hypotf(cellX(k) - px, cellY(k) - py) < rad) { wallCell[k] = 0; occ[k] = 0; hitC[k] = 0; }
        forgetNear(rad); fails = 0;
#ifdef S1_LOG
        webReplans++;
#endif
      }
#ifdef S1_LOG
      webSpins++;
      logf_("S1: no path from %.3f %.3f - turning 90 deg to look around", px, py);
#endif
      // v4.6k: after forgetting the whole map, plan at once: turning first re-sensed the same cells and it spun
      // 20 times at one spot (run 9 Dec). The drive still stops at the front ToF / sonar if something is really there.
      if (rad > 1.0f && fails == 0) { newObs = false; continue; }
      {   // 12 Dec (team): look where the shortest path goes first - face the goal, then goal +90, goal -90, behind
        const float goal = atan2f(S1_GY - py, S1_GX - px), offs[4] = {0.0f, 1.57f, -1.57f, 3.14f};
        float target = wrapA(goal + offs[(noPath - 1) % 4]);
        if (fabsf(wrapA(target - yaw)) < 0.2f) target = wrapA(goal + offs[noPath % 4]);   // already facing it: next one
        turnTo(target);
      }
      newObs = false; continue;
    }
    fails = 0; noPath = 0;
    newObs = false;
    float hd, dist; pickSeg(hd, dist);
#ifdef S1_LOG
    webLegs++;
    logf_("S1 leg %d: at %.2f %.2f, turn to %.0f deg, drive %.0f mm (path %d cells)", webLegs, px, py, hd * 57.3f, dist * 1000, apathN);
#endif
    // v4.6d: the sensors always see something new while turning; replan only if the leg itself got blocked
    // (before, every turn was followed by a replan + a second identical leg: half the time stood still)
    if (fabsf(wrapA(hd - yaw)) > 0.01f) {
      turnTo(hd, 0.008f);
      if (clearDirty) rebuildClear();
      if (newObs && !lineOk(px, py, px + dist * cosf(hd), py + dist * sinf(hd), R_HARD)) continue;
    }
    newObs = false;
    float x0 = px, y0 = py, moved = 0;
    // v4.6i stuck check: every 6 cm the wheels report, the front range must have shrunk (it shrinks by exactly the
    // distance driven when the robot moves along its beam). Two windows in a row without that = stuck.
    int chkW = -1, stuckWin = 0; float chkR = 0, chkB = 0, chkM = 0, chkX = px, chkY = py, sx = px, sy = py;
    while (true) {
      step(); s1Sense();
      if (s1AtApproach()) break;
      moved = (px - x0) * cosf(hd) + (py - y0) * sinf(hd);
      float rem = dist - moved;
      if (rem < 0.004f) break;
      // v4.6d: stop only if the rest of the leg is really blocked (R_HARD) - the R_INF test stopped the short
      // fallback legs on their first step (legs 12-14: three replans in 0.3 s without moving)
      if (newObs) { newObs = false; if (clearDirty) rebuildClear(); if (!lineOk(px, py, x0 + dist * cosf(hd), y0 + dist * sinf(hd), R_HARD)) break; }
      if (frontBrakeNeeded()) break;
      if (!S1_STUCK_CHECK) {}                        // 12 Dec (team): stuck check removed (it put the position back / refit)
      else if (chkW < 0) { chkR = s1FrontRange(chkW); chkB = D[TOF_BACK]; chkM = moved; chkX = px; chkY = py; stuckWin = 0; }
      else if (moved - chkM >= (chkW >= S1_FAR ? 0.10f : 0.05f)) {   // v4.6j: 5 cm windows; v4.6l: 10 cm when far
        // v4.6o: the same sensor as at the window start (switching sensors counted as "moving")
        int w = chkW; float r = s1RangeOf(chkW);
        // v4.6q (robot 10 Dec, run 3): beyond 40 cm the 25 deg ToF cone can stay on the same box while the robot really
        // moves - false STUCKs put the pose back 3-4 cm each time and the map drifted ~15 cm. Far readings need a
        // second opinion: the back ToF growing with the wheels = moving; with no usable back reading, two windows.
        bool far = fabsf(r) > 0.40f;
        bool backOk = chkB > TOF_MIN && chkB < TOF_FAR_MAX && D[TOF_BACK] > TOF_MIN && D[TOF_BACK] < TOF_FAR_MAX;
        if (isnan(r)) stuckWin = 0;
        else if (chkR - r < (w >= S1_FAR ? 0.04f : 0.015f) && r - chkR < 0.03f) {
          if (far && backOk && D[TOF_BACK] - chkB > 0.6f * (moved - chkM)) {
#ifdef S1_LOG
            logf_("S1: front ToF stayed at %.0f mm but the back ToF moved %.0f mm with the wheels - not stuck", fabsf(r) * 1000, (D[TOF_BACK] - chkB) * 1000);
#endif
            stuckWin = 0;
          } else if (++stuckWin == 1) { sx = chkX; sy = chkY; }     // where it really was when it stopped moving
        } else stuckWin = 0;
        if (stuckWin >= (chkW == US_FRONT || (far && !backOk) ? 2 : 1)) {        // v4.6j: one ToF window is enough (legs are short)
          logf_("S1: STUCK at %.3f %.3f - wheels turned %.0f mm but the front %s stayed at %.0f mm; position put back to %.3f %.3f, backing off",
                px, py, (moved - chkM) * 1000 * stuckWin, w % S1_FAR == TOF_FRONT ? "ToF" : w % S1_FAR == TOF_BACK ? "back ToF" : "sonar", fabsf(r) * 1000, sx, sy);
          fullStop();
          px = sx; py = sy;
          // v4.6o: the window start is only a guess (SIL: already 14 cm too far). Standing against the blocker, fit
          // the walls; move if clearly better (the map, drawn from the wrong pose, is forgotten). Then mark the
          // blocker so the next plan goes round it, and back off by distance, not by steps.
          float fb, fb2, fx, fy; int fg, fg2;
          if (s1Refit(fb, fb2, fx, fy, fg, fg2) && fg2 >= 3) {
            logf_("S1: STUCK refit: walls fit %.3f %.3f better (%d match vs %d) - moved there, box map cleared", fx, fy, fg2, fg);
            px = fx; py = fy;
            forgetNear(9.0f);
          }
          s1MarkBlocker();
          { float bx0 = px, by0 = py;
            for (int i = 0; i < 60 && hypotf(px - bx0, py - by0) < 0.06f; i++) { setVW(-0.10f, 0); step(); s1Sense(); if (D[TOF_BACK] < 0.08f) break; } }
          fullStop();
          moved = 0.02f;                                     // not "stuck 3 legs without moving"
          break;
        }
        chkR = s1FrontRange(chkW); chkB = D[TOF_BACK]; chkM = moved; chkX = px; chkY = py;   // v4.6o: next window picks its sensor afresh
      }
      setVW(fminf(V_MAX, sqrtf(2 * ACC * rem) + 0.01f), 0);
    }
    fullStop();
    stuck = moved < 0.01f ? stuck + 1 : 0;
    if (stuck >= 3) {
#ifdef S1_LOG
      logf_("S1: stuck 3 legs at %.3f %.3f - backing up about 8 cm", px, py);
#endif
      for (int i = 0; i < 40; i++) { setVW(-0.10f, 0); step(); s1Sense(); if (D[TOF_BACK] < 0.08f) break; }
      fullStop(); stuck = 0;
    }
  }
}

#ifdef WEB_DEBUG
#include "web_debug.h"
#endif

// ============================================================ start detection
// At START the right pair looks into the east wall and the rear ToF sees the south wall.
// Use the measured angle only if those ranges still place the chassis near the START mark.
bool s1StartYaw(float frontRight, float rearRight, float back, float &offset) {
  if (frontRight <= TOF_MIN || rearRight <= TOF_MIN || back <= TOF_MIN ||
      frontRight >= 0.25f || rearRight >= 0.25f || back >= 0.25f) return false;
  const float angle = atan2f(frontRight - rearRight, SIDE_PAIR_DX);
  if (fabsf(angle) > 0.35f) return false;
  const float heading = HP_F + angle, c = cosf(heading), s = sinf(heading);
  const SensDef &right = SENS[TOF_RF], &rear = SENS[TOF_BACK];
  const float x = S1_W - 0.006f - (c * right.x - s * right.y + frontRight * cosf(heading + right.a));
  const float y = 0.006f - (s * rear.x + c * rear.y + back * sinf(heading + rear.a));
  if (fabsf(x - START_X) >= 0.06f || fabsf(y - START_Y) >= 0.06f) return false;
  offset = angle;
  return true;
}

// Fix 1 (test plan): the robot may be placed a little crooked, and the gyro only knows how far it has turned.
// While it stands still, the side ToF pairs give its angle to a straight wall beside it
// (the east wall in the START area, the chamber / maze walls at the maze entrance). Same signs as sideAlign().
void startHeading(bool mazeStart, int n = 15) {
  float sum[2] = {0, 0}; int cnt[2] = {0, 0};
  float rightFrontSum = 0, rightRearSum = 0, rearSum = 0;
  int startSamples = 0;
  const int pr[2][2] = {{TOF_LF, TOF_LR}, {TOF_RF, TOF_RR}};
  for (int i = 0; i < n; i++) {
    step();
    const float frontRight = D[TOF_RF], rearRight = D[TOF_RR], back = D[TOF_BACK];
    if (frontRight > TOF_MIN && rearRight > TOF_MIN && back > TOF_MIN &&
        frontRight < 0.25f && rearRight < 0.25f && back < 0.25f) {
      rightFrontSum += frontRight;
      rightRearSum += rearRight;
      rearSum += back;
      startSamples++;
    }
    for (int k = 0; k < 2; k++) {
      float df = D[pr[k][0]], dr = D[pr[k][1]];
      if (df > TOF_MIN && df < 0.25f && dr > TOF_MIN && dr < 0.25f) {
        sum[k] += atan2f(dr - df, SIDE_PAIR_DX) * (k == 0 ? 1.0f : -1.0f);
        cnt[k]++;
      }
    }
  }
  float th = 0;
  const bool startWalls = !mazeStart && startSamples > 0 && startSamples >= n / 2 &&
    s1StartYaw(rightFrontSum / startSamples, rightRearSum / startSamples, rearSum / startSamples, th);
  if (!startWalls) {
    int m = 0;
    for (int k = 0; k < 2; k++)
      if (cnt[k] > 0 && cnt[k] >= n / 2 && fabsf(sum[k] / cnt[k]) < 0.5f) { th += sum[k] / cnt[k]; m++; }
    if (!m) { logf_("start heading: no wall beside the robot - assuming it is straight"); return; }
    th /= m;
    // K2 starts in the straight maze throat, where close side pairs measure the placement angle.
    if (!mazeStart && fabsf(th) > 0.07f) {
      logf_("start heading: side ToF say %.1f deg off - too much to trust, assuming straight", th * 180.0f / PI_F);
      return;
    }
  }
  float k = roundf(yaw / HP_F);
  float c = wrapA(k * HP_F + th - yaw);
  yawOff += c;
  yaw = wrapA(yaw + c);
  logf_("start heading: placed %.1f deg off straight (%s)", th * 180.0f / PI_F,
        startWalls ? "east and south START walls" : "side ToF pairs");
}

int whereAmI(bool mazeStart = false) {
#ifdef PRACTICE_S1
  px = START_X; py = START_Y;                    // no walls to measure from: the robot is placed on the START mark
  logf_("PRACTICE S1: carpet %.2f x %.2f m, start pose %.3f %.3f facing +y", S1_W, S1_H, px, py);
  return 1;
#endif
  startHeading(mazeStart);
  float k = roundf(yaw / HP_F);
  turnTo(k * HP_F); stopNow(3);
  float wd[4] = {9, 9, 9, 9}, wox[4] = {0}, woy[4] = {0};
  const int ax[4] = {TOF_FRONT, TOF_LF, TOF_RF, TOF_BACK};
  for (int i = 0; i < 4; i++) {
    float ox, oy, a; ray(ax[i], ox, oy, a);
    int q = ((int)roundf(wrapA(a) / HP_F) % 4 + 4) % 4;
    wd[q] = D[ax[i]]; wox[q] = ox - px; woy[q] = oy - py;
  }
  float e = wd[0], w = wd[2], so = wd[3];
  const float sideWidth = e + w + wox[0] - wox[2];
  const bool mazeThroat = mazeStart && so > 0.15f && fabsf(sideWidth - (S1_GAP_R - S1_GAP_L)) < 0.035f;
  if ((mazeThroat || !(e < 0.3f && so < 0.3f)) && w < 0.3f) {
    // v4.6s3 (10 Dec 2026): the left ToF sees either the gap / maze left wall (S1_GAP_L) or, where that wall is
    // not beside it, the arena wall (x 0.006) - maze run 1 took the wrong one and started 9 cm off. Take the one
    // that puts the centre nearest the middle of the gap. With both throat walls
    // measured it is the gap wall for sure (29 Dec map: the two walls are only 48 mm apart, too close to guess).
    float xa = S1_GAP_L + w - wox[2], xb = 0.006f + w - wox[2];
    px = mazeThroat || fabsf(xa - S1_GX) <= fabsf(xb - S1_GX) ? xa : xb;
    logf_("maze entrance x: left ToF %.3f -> %.3f (gap wall) or %.3f (arena wall): using %.3f", w, xa, xb, px);
    turnTo(-HP_F, 0.01f); stopNow(3);
    const float southY = 1.214f + D[US_FRONT] + SENS[US_FRONT].x;
    if (mazeStart && fabsf(southY - 1.275f) > 0.06f) {
      // A ray down the gap can see a Section 1 box beyond the divider.
      py = 1.275f;
    } else {
      py = D[US_FRONT] < 0.3f ? southY : 1.275f;
    }
    logf_("starting at the maze entrance y~%.3f", py);
    return 2;
  }
  float xs = 2.434f - e - wox[0], ys = 0.006f + wd[3] - woy[3];
  logf_("start walls: right %.0f mm, back %.0f mm, front %.0f mm, left %.0f mm (sonar %.0f) -> x %.3f y %.3f",
        e * 1000, so * 1000, wd[1] * 1000, w * 1000, D[US_FRONT] * 1000, xs, ys);
  // v4.6c: trust the measurement only near the START mark (team test 8 Dec: 12-14 cm off -> map walls in the field)
  if (fabsf(xs - START_X) < 0.06f && fabsf(ys - START_Y) < 0.06f) { px = xs; py = ys; }
  else { px = START_X; py = START_Y; logf_("start walls disagree with the START mark by > 6 cm - using the mark"); }
  logf_("start pose %.3f %.3f", px, py);
  return 1;
}

// ============================================================ SECTION 3
static const float XT[4] = {0.50f, 0.90f, 1.30f, 1.70f};
static const float YL[4] = {2.60f, 2.90f, 3.20f, 3.50f};
static const float ROW_X[3] = {1.50f, 1.10f, 0.70f};
static const float COL_Y[3] = {2.75f, 3.05f, 3.35f};
static const int MAGIC[3][3] = {{6, 1, 8}, {7, 5, 3}, {2, 9, 4}};
P2 POS_CELL[10];
const P2 EXIT_JUNC = {2.21f, 3.05f}, COLLECT_JUNC = {2.006f, 3.05f}, BOARD_OUT = {0.50f, 3.05f}, END_PT = {0.13f, 3.05f};
const P2 COLLECT_G = {2.006f, 2.70f}, COLLECT_B = {2.006f, 3.40f};
Seg LINES[12]; int nLines = 0;
float GS_WHITE = 350, GS_BLACK = 0;
float GS_Y[N_GS];

void s3Init() {
  for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) POS_CELL[MAGIC[i][j]] = {ROW_X[i], COL_Y[j]};
  nLines = 0;
  LINES[nLines++] = {{2.21f, 2.44f}, {2.21f, 3.05f}};
  LINES[nLines++] = {{1.70f, 3.05f}, {2.21f, 3.05f}};
  LINES[nLines++] = {{2.006f, 2.70f}, {2.006f, 3.40f}};
  LINES[nLines++] = {{0.13f, 3.05f}, {0.50f, 3.05f}};
  for (int i = 0; i < 4; i++) LINES[nLines++] = {{0.50f, YL[i]}, {1.70f, YL[i]}};
  for (int i = 0; i < 4; i++) LINES[nLines++] = {{XT[i], 2.60f}, {XT[i], 3.50f}};
  for (int i = 0; i < N_GS; i++) GS_Y[i] = (i - (N_GS - 1) / 2.0f) * GS_PITCH;
}

float gsDark(int i) { float span = fmaxf(20.f, GS_WHITE - GS_BLACK); return clampf((GS_WHITE - GSV[i]) / span, 0, 1); }
bool lineReading(float &m, int &nd) {
  float s = 0, sy = 0; nd = 0;
  for (int i = 0; i < N_GS; i++) { float d = gsDark(i); s += d; sy += d * GS_Y[i]; nd += d > 0.5f; }
  if (s < 0.6f) { nd = 0; return false; }
  m = sy / s; return true;
}
bool calibrateLine() {
  float lo = 1e9, hi = -1e9, t0 = yaw;
  const float tg[3] = {t0 + 0.35f, t0 - 0.35f, t0};
  for (int k = 0; k < 3; k++) {
    if (!turnTo(wrapA(tg[k]), 0.03f)) return false;
    for (int i = 0; i < 3; i++) { step(); for (int j = 0; j < N_GS; j++) { lo = fminf(lo, GSV[j]); hi = fmaxf(hi, GSV[j]); } }
  }
  if (hi - lo > 60) { GS_WHITE = hi; GS_BLACK = lo; }
  logf_("[S3] line sensors calibrated: white=%.0f black=%.0f", GS_WHITE, GS_BLACK);
  return true;
}

void lineCorrect(const Seg &sg) {
  float L = hypotf(sg.b.x - sg.a.x, sg.b.y - sg.a.y), ux = (sg.b.x - sg.a.x) / L, uy = (sg.b.y - sg.a.y) / L;
  float nx = -uy, ny = ux, c = cosf(yaw), s = sinf(yaw), lx = -s, ly = c, den = nx * lx + ny * ly;
  if (fabsf(den) < 0.7f) return;
  float m; int nd;
  if (!lineReading(m, nd) || nd >= N_GS - 1) return;
  float sx = px + c * LINE_X, sy = py + s * LINE_X;
  float e = m - (-(nx * (sx - sg.a.x) + ny * (sy - sg.a.y)) / den);
  if (fabsf(e) < 0.07f) { px -= 0.25f * e * lx; py -= 0.25f * e * ly; }
}

uint32_t crossDone = 0;      // bit per line index
void crossingCorrect(float ux, float uy) {
  float m; int nd;
  lineReading(m, nd);
  if (nd < N_GS - 1) return;
  float c = cosf(yaw), s = sinf(yaw), sx = px + c * LINE_X, sy = py + s * LINE_X;
  for (int i = 0; i < nLines; i++) {
    const Seg &L = LINES[i];
    bool vert = fabsf(L.b.x - L.a.x) < 1e-6f;
    float err;
    if (fabsf(ux) > 0.9f && vert && sy >= fminf(L.a.y, L.b.y) - 0.01f && sy <= fmaxf(L.a.y, L.b.y) + 0.01f) err = L.a.x - sx;
    else if (fabsf(uy) > 0.9f && !vert && sx >= fminf(L.a.x, L.b.x) - 0.01f && sx <= fmaxf(L.a.x, L.b.x) + 0.01f) err = L.a.y - sy;
    else continue;
    if (fabsf(err) < 0.10f && !(crossDone & (1u << i))) {
      crossDone |= 1u << i;
      if (fabsf(ux) > 0.9f) px += 0.8f * err; else py += 0.8f * err;
    }
  }
}

bool onSeg(P2 p, P2 a, P2 b, float tol = 0.006f) {
  if (fabsf(a.x - b.x) < 1e-6f) return fabsf(p.x - a.x) < tol && p.y >= fminf(a.y, b.y) - tol && p.y <= fmaxf(a.y, b.y) + tol;
  return fabsf(p.y - a.y) < tol && p.x >= fminf(a.x, b.x) - tol && p.x <= fmaxf(a.x, b.x) + tol;
}
// 12 Dec (team: use the QTR in Section 3 every time): a leg counts as 'on the tape' when its end lies on a line, it
// runs within 15 deg of that line and starts within 12 cm of it (segOf needs the start within 6 cm of the segment).
int segOfFollow(P2 p, P2 q) {
  const float L = hypotf(q.x - p.x, q.y - p.y);
  if (L < 0.01f) return -1;
  const float ux = (q.x - p.x) / L, uy = (q.y - p.y) / L;
  for (int i = 0; i < nLines; i++) {
    const Seg &S = LINES[i];
    if (!onSeg(q, S.a, S.b, 0.006f)) continue;
    const float dl = hypotf(S.b.x - S.a.x, S.b.y - S.a.y);
    if (dl < 1e-6f) continue;
    const float dx = (S.b.x - S.a.x) / dl, dy = (S.b.y - S.a.y) / dl;
    if (fabsf(ux * dy - uy * dx) > 0.26f) continue;
    if (fabsf((p.x - S.a.x) * dy - (p.y - S.a.y) * dx) > 0.12f) continue;
    return i;
  }
  return -1;
}
int segOf(P2 p, P2 q) {
  // 12 Dec (team: line sensors every time): start may be 6 cm off the tape (was 3) after a turn or a pick-up
  for (int i = 0; i < nLines; i++) if (onSeg(p, LINES[i].a, LINES[i].b, 0.06f) && onSeg(q, LINES[i].a, LINES[i].b, 0.006f)) return i;
  return -1;
}
void stopDrive() { while (fabsf(lastL) > 0.002f || fabsf(lastR) > 0.002f) { driveLR(0, 0); step(); } driveLR(0, 0); step(); }

// Fix 4: Section 3 speeds (were 0.12 .. 0.20 m/s and stopped at every crossing)
static const float S3_V = 0.25f, S3_ACC = 1.2f, CARRY_V = 0.16f, CARRY_ACC = 0.6f, INSPECT_V = 0.20f;
bool carrying = false;
// v4.6x8 (10 Dec 2026): real line following in Section 3. The robot drove the MAP line and the line array only nudged
// the pose (lineCorrect 25 %), so it ran off the tape centre (team, runs 5/6/8). Now, on a map segment going forward
// with the line seen and no crossing under the array (1..5 dark channels), the cross-track error comes from the tape:
// lat = m - LINE_X * sin(e) (array 67 mm ahead of the axle). A small integral removes the offset a gyro heading error
// leaves with the 4*e term (2 deg -> ~1 cm). No line / crossing / reversing / follow=false: the map, as before.
// Only on while lineFollowS3 is set (Section 3 sets it after the line calibration), so Section 1/2 drive as before.
// 30 Dec 2026 (team: "it does not use the line arrays"): the leg used to aim from its start point to its end point.
// Starting beside the tape (the maze exit is now 36 mm left of it) tilted that aim, and 4*e fought the tape: the robot
// ran 12-15 mm beside it and lost it at the edge of the array. Now a tape leg aims along the TAPE, and the tape offset
// becomes a heading offset (critically damped at every speed). Test: offline-tests/line_follow.cpp.
static const float LF_K = 1.1f, LF_KMAX = 8.0f, LF_WANT = 0.30f;   // rad per m = LF_K / v (max LF_KMAX), limit rad
// Tape not seen for 0.8 s on a tape leg: stop and look for it, turning up to 34 deg to each side, then correct the
// position from it. Near the tape centre the steady offset also corrects the gyro heading (LF_YAW rad per m and s).
static const float LF_YAW = 3.0f, LF_YAW_MAX = 0.10f;
bool lineFollowS3 = false;
uint32_t lfSteps = 0, lfAll = 0;                    // log: steps steered on the tape / all Section 3 drive steps
bool findTape(const Seg &sg, float hd) {
  const float look[4] = {-0.3f, -0.6f, 0.3f, 0.6f};
  const float L = hypotf(sg.b.x - sg.a.x, sg.b.y - sg.a.y), nx = -(sg.b.y - sg.a.y) / L, ny = (sg.b.x - sg.a.x) / L;
  bool found = false;
  for (int k = 0; k < 4 && !found; k++) {
    if (!turnTo(wrapA(hd + look[k]), 0.03f)) return false;
    step();
    float m; int nd;
    if (!lineReading(m, nd) || nd < 1 || nd > N_GS - 3) continue;
    const float c = cosf(yaw), s = sinf(yaw), sx = px + c * LINE_X - s * m, sy = py + s * LINE_X + c * m;
    const float d = nx * (sx - sg.a.x) + ny * (sy - sg.a.y);    // where the seen tape lies beside the map line
    if (fabsf(d) > 0.10f) continue;
    px -= d * nx; py -= d * ny; found = true;
    logf_("[S3] tape found again %+.0f mm beside the believed line", d * 1000);
  }
  if (!found) logf_("[S3] tape not found near %.2f %.2f - going on with the encoders", px, py);
  return turnTo(wrapA(hd), 0.012f);
}
bool driveLine(float tx, float ty, float vMax = S3_V, bool reverse = false, bool follow = true, float stopTol = 0.004f) {
  crossDone = 0;
  float x0 = px, y0 = py, L = hypotf(tx - x0, ty - y0);
  if (L < stopTol) return true;
  float ux = (tx - x0) / L, uy = (ty - y0) / L;
  int sg = follow ? segOf({x0, y0}, {tx, ty}) : -1;
  if (follow && sg < 0) sg = segOfFollow({x0, y0}, {tx, ty});
  const bool onTape = lineFollowS3 && sg >= 0 && !reverse;
  if (onTape) {                                       // aim along the tape, not from the start point to the end point
    const Seg &S = LINES[sg];
    const float dl = hypotf(S.b.x - S.a.x, S.b.y - S.a.y), dir = (S.b.x - S.a.x) * ux + (S.b.y - S.a.y) * uy < 0 ? -1.0f : 1.0f;
    ux = dir * (S.b.x - S.a.x) / dl; uy = dir * (S.b.y - S.a.y) / dl;
  }
  float hd = atan2f(uy, ux) + (reverse ? PI_F : 0);
  if (fabsf(wrapA(hd - yaw)) > 0.06f && !turnTo(wrapA(hd), 0.012f)) return false;
  float lfLast = 0;
  int lfLost = 99;                                    // steps since the tape was last seen
  int lfDry = 0; bool lfSearched = false;             // steps without any tape under the array / one search per leg
  float lfYaw = 0;                                    // heading correction learned from the tape in this leg
  bool arrived = false;
  for (int n = 0; n < 3000; n++) {
    step();
    if (sg >= 0) { lineCorrect(LINES[sg]); crossingCorrect(ux, uy); }
    float rem = (tx - px) * ux + (ty - py) * uy;
    if (rem < stopTol) { arrived = true; break; }
    float lat = -(tx - px) * uy + (ty - py) * ux, e = wrapA(hd - yaw);
    if (onTape) {
      lfAll++;
      float m; int nd;
      if (fabsf(e) < 0.50f && lineReading(m, nd) && nd >= 1 && nd <= N_GS - 3) {   // 12 Dec: 0.35 -> 0.50 rad
        lat = m - LINE_X * sinf(e);
        if (fabsf(lat) < 0.015f && fabsf(e) < 0.12f) {  // settled on the tape: a steady offset is a heading error
          const float dy = clampf(-LF_YAW * lat * STEP_S, -LF_YAW_MAX - lfYaw, LF_YAW_MAX - lfYaw);
          lfYaw += dy; yawOff += dy; yaw = wrapA(yaw + dy); e = wrapA(hd - yaw);
        }
        lfSteps++;
        lfLast = lat; lfLost = 0;
      } else if (++lfLost * STEP_S < 0.25f && fabsf(e) < 0.50f) {
        lat = lfLast;                                  // brief loss (crossing, gap, dust): keep the tape offset
        lfSteps++;
      }
      lfDry = lineReading(m, nd) ? 0 : lfDry + 1;
      if (!lfSearched && lfDry * STEP_S > 0.8f && rem > 0.08f) {
        lfSearched = true; lfDry = 0; lfLost = 99;
        stopDrive();
        if (!findTape(LINES[sg], hd)) return false;
        continue;
      }
    }
    float acc = carrying ? CARRY_ACC : S3_ACC;       // Fix 4: gentle starts (no wheel spin), gentler with a piece
    // 12 Dec (team: Section 3 jumped at the start): speed up at <= 0.5 m/s^2 (was acc + 0.01 m/s a step ~ 1.7 m/s^2)
    const float up = fminf(acc, 0.3f) * STEP_S + 0.002f;   // 12 Dec: very slow start (~0.4 m/s^2)
    float v = fminf(fminf(carrying ? CARRY_V : vMax, sqrtf(2 * acc * rem) + 0.015f), fabsf(lastL + lastR) * 0.5f + up);
    const float steer = onTape ? 4.0f * (e + clampf(fminf(LF_KMAX, LF_K / fmaxf(v, 0.05f)) * lat, -LF_WANT, LF_WANT))
                               : 4.0f * e + 12.0f * lat;
    driveLR(reverse ? -v : v, clampf(steer, -1.5f, 1.5f));
  }
  stopDrive();
  if (!arrived) logf_("line drive timed out on way to %.2f %.2f", tx, ty);
  return arrived;
}

// ---- route graph on the black lines (Dijkstra over node + arrival direction)
#define MAXN 64
P2 nodes[MAXN]; int nNodes = 0;
int addNode(P2 p) {
  p.x = roundf(p.x * 10000) / 10000; p.y = roundf(p.y * 10000) / 10000;
  for (int i = 0; i < nNodes; i++) if (fabsf(nodes[i].x - p.x) < 1e-4f && fabsf(nodes[i].y - p.y) < 1e-4f) return i;
  if (nNodes < MAXN) nodes[nNodes++] = p;
  return nNodes - 1;
}
P2 snapP(P2 p) {
  P2 best = p; float bd = 1e9;
  for (int i = 0; i < nLines; i++) {
    const Seg &L = LINES[i]; P2 q;
    if (fabsf(L.b.x - L.a.x) < 1e-6f) q = {L.a.x, clampf(p.y, fminf(L.a.y, L.b.y), fmaxf(L.a.y, L.b.y))};
    else q = {clampf(p.x, fminf(L.a.x, L.b.x), fmaxf(L.a.x, L.b.x)), L.a.y};
    float d = hypotf(q.x - p.x, q.y - p.y);
    if (d < bd) { bd = d; best = q; }
  }
  return best;
}
int routeOut[MAXN], routeN = 0;
bool route(P2 a, P2 b) {
  a = snapP(a); b = snapP(b);
  nNodes = 0;
  for (int i = 0; i < nLines; i++) { addNode(LINES[i].a); addNode(LINES[i].b); }
  for (int i = 0; i < 4; i++) { for (int j = 0; j < 4; j++) addNode({XT[i], YL[j]}); for (int j = 0; j < 3; j++) addNode({XT[i], COL_Y[j]}); }
  for (int i = 0; i < 3; i++) for (int j = 0; j < 4; j++) addNode({ROW_X[i], YL[j]});
  addNode(COLLECT_JUNC);
  int ia = addNode(a), ib = addNode(b);
  // adjacency: consecutive nodes along each line
  static int adj[MAXN][8]; static float adjW[MAXN][8]; static int nAdj[MAXN];
  memset(nAdj, 0, sizeof(nAdj));
  for (int l = 0; l < nLines; l++) {
    int on[MAXN], n = 0;
    for (int i = 0; i < nNodes; i++) if (onSeg(nodes[i], LINES[l].a, LINES[l].b)) on[n++] = i;
    for (int i = 1; i < n; i++) for (int j = i; j > 0; j--) {
      float dj = hypotf(nodes[on[j]].x - LINES[l].a.x, nodes[on[j]].y - LINES[l].a.y);
      float dk = hypotf(nodes[on[j - 1]].x - LINES[l].a.x, nodes[on[j - 1]].y - LINES[l].a.y);
      if (dj < dk) { int t = on[j]; on[j] = on[j - 1]; on[j - 1] = t; } else break;
    }
    for (int i = 0; i + 1 < n; i++) {
      int p = on[i], q = on[i + 1];
      float d = hypotf(nodes[p].x - nodes[q].x, nodes[p].y - nodes[q].y);
      if (nAdj[p] < 8) { adj[p][nAdj[p]] = q; adjW[p][nAdj[p]++] = d; }
      if (nAdj[q] < 8) { adj[q][nAdj[q]] = p; adjW[q][nAdj[q]++] = d; }
    }
  }
  // Dijkstra over (node, arrival direction 0..4), 0.08 m penalty per turn
  const int ND = 5;
  static float best[MAXN * 5]; static int prev[MAXN * 5]; static bool done[MAXN * 5];
  for (int i = 0; i < MAXN * ND; i++) { best[i] = 1e9; prev[i] = -1; done[i] = false; }
  best[ia * ND + 4] = 0;
  int goal = -1;
  while (true) {
    int s = -1; float bd = 1e9;
    for (int i = 0; i < nNodes * ND; i++) if (!done[i] && best[i] < bd) { bd = best[i]; s = i; }
    if (s < 0) break;
    done[s] = true;
    int n = s / ND, hd = s % ND;
    if (n == ib) { goal = s; break; }
    for (int k = 0; k < nAdj[n]; k++) {
      int m = adj[n][k];
      float dx = nodes[m].x - nodes[n].x, dy = nodes[m].y - nodes[n].y;
      int h2 = fabsf(dx) > fabsf(dy) ? (dx > 0 ? 0 : 1) : (dy > 0 ? 2 : 3);
      float d2 = bd + adjW[n][k] + (hd != 4 && hd != h2 ? 0.08f : 0);
      if (d2 < best[m * ND + h2]) { best[m * ND + h2] = d2; prev[m * ND + h2] = s; }
    }
  }
  if (goal < 0) { routeN = 0; return false; }
  int tmp[MAXN * 5], n = 0;
  for (int s = goal; s >= 0; s = prev[s]) tmp[n++] = s / ND;
  routeN = n;
  for (int i = 0; i < n; i++) routeOut[i] = tmp[n - 1 - i];
  return true;
}
bool go(P2 t, float vMax = S3_V) {
  if (!route({px, py}, t)) { logf_("[S3] no route to %.2f %.2f", t.x, t.y); return false; }
  // Fix 4: keep only the turning points, so the robot drives straight through crossings without stopping
  int k[MAXN], n = 0;
  k[n++] = routeOut[0];
  for (int i = 1; i < routeN; i++) {
    int q = routeOut[i];
    if (n >= 2) {
      P2 a = nodes[k[n - 2]], b = nodes[k[n - 1]], c = nodes[q];
      bool same = (fabsf(a.x - b.x) < 1e-4f && fabsf(b.x - c.x) < 1e-4f) || (fabsf(a.y - b.y) < 1e-4f && fabsf(b.y - c.y) < 1e-4f);
      if (same && segOf(a, c) >= 0) { k[n - 1] = q; continue; }
    }
    k[n++] = q;
  }
  // 30 Dec: after the pickup the robot stood a few mm past the junction and turned back to its exact point first.
  int first = 1;
  while (first < n - 1 && hypotf(nodes[k[first]].x - px, nodes[k[first]].y - py) < 0.02f) first++;
  for (int i = first; i < n; i++)
    if (!driveLine(nodes[k[i]].x, nodes[k[i]].y, vMax)) return false;
  return true;
}

// ---- clues
bool mazeClues(int &nb, int &ng, int &R, int &L, int *steps = nullptr) {
  tileTotals(nb, ng);
  const int res = mazeRoute(false);
  R = res >= 0 ? mrR[res] : 0; L = res >= 0 ? mrL[res] : 0;
  if (steps) *steps = res >= 0 ? mrCells[res] : -1;
  return res >= 0;
}

void logSection2(bool reachedExit, float start) {
  int nb, ng, right, left, steps;
  mazeClues(nb, ng, right, left, &steps);
  logf_("S2_RESULT blue=%d green=%d right=%d left=%d steps=%d exit=%d seconds=%.1f",
        nb, ng, right, left, steps, reachedExit, tSim - start);
  logf_("S2_VISITS unique=%d repeat_entries=%d", visitedCells, repeatEntries);
  for (int c = 0; c < COLS; ++c) for (int r = 0; r < ROWS; ++r) {
    if (!tileCounts(c, r)) continue;
    logf_("S2_TILE c%d r%d %s", c+1, r+1, seen[c][r] == BLUE ? "BLUE" : "GREEN");
    if (cameraSurveyedDeadEnd(c, r) && !mazeVisited[c][r])
      logf_("S2_REMOTE c%d r%d read and mapped without driving to centre", c+1, r+1);
  }
}

int board[10];   // 0 empty, BLUE, GREEN
int winningCell(int clan, int line[3]) {
  int lines[8][3];
  int n = 0;
  for (int j = 0; j < 3; j++) { lines[n][0] = MAGIC[0][j]; lines[n][1] = MAGIC[1][j]; lines[n++][2] = MAGIC[2][j]; }  // along the entry
  for (int i = 0; i < 3; i++) { for (int j = 0; j < 3; j++) lines[n][j] = MAGIC[i][j]; n++; }
  lines[n][0] = 6; lines[n][1] = 5; lines[n++][2] = 4;
  lines[n][0] = 8; lines[n][1] = 5; lines[n++][2] = 2;
  for (int k = 0; k < n; k++) {
    int mine = 0, empty = 0, e = 0;
    for (int j = 0; j < 3; j++) { if (board[lines[k][j]] == clan) mine++; else if (!board[lines[k][j]]) { empty++; e = lines[k][j]; } }
    if (mine == 2 && empty == 1) { memcpy(line, lines[k], sizeof(int) * 3); return e; }
  }
  return 0;
}

// ---- v4.3 claw: servoL = grip, servoR = lift
static const uint8_t LIFT_GRIP_CLEAR = 11;       // the grip may pass 30 deg only with the lift at this angle or higher
void gripSet(bool closed, float sec = 0.5f) {
  out.servoL = closed ? GRIP_CLOSED : GRIP_OPEN;
  waitS(sec);
}
void liftSet(bool up, float sec = 0.5f) {
  out.servoR = up ? LIFT_UP : LIFT_DOWN;
  waitS(sec);
}
bool pickPiece(int clan) {
  P2 cp = clan == BLUE ? COLLECT_B : COLLECT_G;
  float sgn = cp.y > COLLECT_JUNC.y ? 1 : -1;
  if (!go(COLLECT_JUNC) || !driveLine(cp.x, cp.y - sgn * 0.135f, 0.10f) ||
      !turnTo(wrapA(atan2f(-sgn, 0)), 0.01f)) return false;
  const uint8_t pickupLowOpen = 30;
  if (LIFT_UP >= LIFT_GRIP_CLEAR) {
    liftSet(true, 0.5f);
    out.servoL = GRIP_LIMIT;
    waitS(0.5f);
  }
  // Narrow the open jaws before lowering so they clear the chassis.
  out.servoL = pickupLowOpen;
  waitS(0.3f);
  liftSet(false, 0.3f);
  if (!driveLine(cp.x, cp.y - sgn * POCKET_OFF, 0.05f, true, false)) return false;
  gripSet(true, 0.6f);
  liftSet(true, 0.6f);                           // carry it 15 mm above the floor
  carrying = true;
  logf_("[S3] picked %s piece", clan == BLUE ? "BLUE" : "GREEN");
  if (clan == BLUE) ledSet(LED_BLUE, 1200, false); else ledSet(LED_GREEN, 1200, false);
  beep(1);
  return driveLine(COLLECT_JUNC.x, COLLECT_JUNC.y);
}
bool placePiece(int pos) {
  if (pos < 1 || pos > 9 || board[pos]) return false;
  P2 c = POS_CELL[pos];
  float ax = c.x + 0.20f;
  if (!go({ax, c.y}) || !turnTo(0.0f, 0.008f) ||
      !driveLine(c.x + POCKET_OFF, c.y, 0.05f, true, false)) return false;
  liftSet(false, 0.6f);                          // set it down, then let go
  gripSet(false, 0.5f);
  // 30 Dec (team): open the jaws more at the release. 30 deg is the limit with the lift down, so once the piece stands
  // free raise the lift and open to the 50 deg limit before driving away (same order as the pickup).
  if (LIFT_UP >= LIFT_GRIP_CLEAR) {
    liftSet(true, 0.6f);
    out.servoL = GRIP_LIMIT;
    waitS(0.6f);
  }
  carrying = false;
  logf_("[S3] piece released in position %d at (%.2f, %.2f)", pos, c.x, c.y);
  ledSet(LED_WHITE, 1200, true);
  beep(2);
  if (!driveLine(ax, c.y, 0.08f, false, false)) return false;
  gripSet(true, 0.5f);                           // close before lowering: the jaws may not pass 30 deg with the lift down
  liftSet(false, 0.3f);
  return true;
}

// ---- inspection: drive the two inner long lines, the side ToF pairs find occupied cells
int inspectBoard(int occOut[10]) {
  int hits[10] = {0};
  for (int k = 0; k < 2; k++) {
    float y = k == 0 ? 2.90f : 3.20f;
    if (!go({1.70f, y}) || !turnTo(PI_F, 0.01f)) return -1;
    const float tx = 0.52f;
    Seg sg = {{0.50f, y}, {1.70f, y}};
    int nStep = 0, nNear[4] = {0, 0, 0, 0}; float dMin[4] = {9, 9, 9, 9};   // v4.6x14: run 10 found 0 with pieces there
    for (int n = 0; px > tx + 0.004f && n < 3000; n++) {
      step(); lineCorrect(sg); nStep++;
      for (int s = TOF_LF; s <= TOF_RR; s++) {
        if (!rangeFresh[s]) continue;
        float d = D[s];
        if (d > TOF_MIN) dMin[s - TOF_LF] = fminf(dMin[s - TOF_LF], d);
        if (d >= 0.20f || d <= TOF_MIN) continue;
        nNear[s - TOF_LF]++;
        float ox, oy, a; ray(s, ox, oy, a);
        float hx = ox + d * cosf(a), hy = oy + d * sinf(a);
        for (int p = 1; p <= 9; p++) if (hypotf(hx - POS_CELL[p].x, hy - POS_CELL[p].y) < 0.06f) hits[p]++;
      }
      float e = wrapA(PI_F - yaw), lat = -(y - py);
      driveLR(fminf(carrying ? CARRY_V : INSPECT_V, sqrtf(2 * 1.2f * (px - tx)) + 0.015f), clampf(4 * e + 12 * lat, -1.5f, 1.5f));
    }
    stopDrive();
    if (px > tx + 0.004f) return -1;
    logf_("[S3] inspection pass y=%.2f (pose y %.3f): %d steps; side ToF < 20 cm: %d/%d/%d/%d, min %.0f/%.0f/%.0f/%.0f mm (sensors %d..%d)",
          y, py, nStep, nNear[0], nNear[1], nNear[2], nNear[3], dMin[0] * 1000, dMin[1] * 1000, dMin[2] * 1000, dMin[3] * 1000, TOF_LF, TOF_RR);
  }
  logf_("[S3] inspection hits per position 1-9: %d %d %d %d %d %d %d %d %d", hits[1], hits[2], hits[3], hits[4], hits[5], hits[6], hits[7], hits[8], hits[9]);
  int n = 0;
  for (int p = 1; p <= 9; p++) if (hits[p] >= 3) occOut[n++] = p;    // 50 Hz here vs 60 Hz in the simulation
  logf_("[S3] inspection: %d occupied positions", n);
  return n;
}
// ---- Fix 4: camera board look. The tilt servo lifts the camera 14 deg; from the exit junction the 96 x 64 grid
// shows the whole board. Pitch and heading are fitted to the black grid lines first (servo, floor and odometry are
// never exact), then every blue / green blob's lowest pixel gives the piece's foot on the floor -> its cell.
static const float PIECE_H = 0.05f, PIECE_R = 0.025f;
// v4.2: the servo shaft is 26 mm behind and 11 mm above the lens, so the lens moves when the camera tilts
static const float LOOK_X = TILT_PX + (CAM_X - TILT_PX) * cosf(TILT_LOOK) - (CAM_Z - TILT_PZ) * sinf(TILT_LOOK);
static const float LOOK_Z = TILT_PZ + (CAM_X - TILT_PX) * sinf(TILT_LOOK) + (CAM_Z - TILT_PZ) * cosf(TILT_LOOK);
static bool camHit(float u, float v, float pitch, float zp, const CamPose &P, float &wx, float &wy) {
  float f = (CAM_HI_W / 2.0f) / tanf(CAM_FOV / 2);
  float x = f, y = -(u + 0.5f - CAM_HI_W / 2.0f), z = -(v + 0.5f - CAM_HI_H / 2.0f);
  float x2 = x * cosf(pitch) + z * sinf(pitch), z2 = -x * sinf(pitch) + z * cosf(pitch);
  if (z2 >= -1e-6f) return false;
  float t = (zp - LOOK_Z) / z2, gx = LOOK_X + t * x2, gy = CAM_Y + t * y;
  float c = cosf(P.yaw), s_ = sinf(P.yaw);
  wx = P.x + c * gx - s_ * gy; wy = P.y + s_ * gx + c * gy;
  return true;
}
static bool camProject(float wx, float wy, float cp, float sp, const CamPose &P, float cy_, float sy_, int &u, int &v) {
  float dx = wx - P.x, dy = wy - P.y;
  float X = cy_ * dx + sy_ * dy - LOOK_X, Y = -sy_ * dx + cy_ * dy - CAM_Y, Z = -LOOK_Z;
  float x = X * cp - Z * sp, z = X * sp + Z * cp;
  if (x <= 0.01f) return false;
  float f = (CAM_HI_W / 2.0f) / tanf(CAM_FOV / 2);
  u = (int)lroundf(CAM_HI_W / 2.0f - f * Y / x - 0.5f); v = (int)lroundf(CAM_HI_H / 2.0f - f * z / x - 0.5f);
  return u >= 0 && u < CAM_HI_W && v >= 0 && v < CAM_HI_H;
}
static uint8_t bLab[CAM_HI_H][CAM_HI_W], bDark[CAM_HI_H][CAM_HI_W];
// 12 Dec (robot S3 runs): the fit searched only +-0.08 rad (+-4.6 deg) and ended on its lower edge (9.7 / 10.0 deg
// for 14.3 nominal) in 3 of 4 runs -> the real pitch was outside, every piece foot landed off its cell -> "nothing".
// Now a coarse pass over +-0.20 rad (0.01 steps), then a fine pass +-0.012 rad (0.002 steps) round the coarse best.
static float boardScore(const CamPose &Q, float p) {
  float cy_ = cosf(Q.yaw), sy_ = sinf(Q.yaw), cp = cosf(p), sp = sinf(p), sc = 0;
  for (int L = 0; L < 8; L++) {
    int nk = L < 4 ? 22 : 30;
    for (int k = 0; k < nk; k++) {
      float wx = L < 4 ? XT[L] : 1.68f - 0.04f * k, wy = L < 4 ? 2.62f + 0.04f * k : YL[L - 4];
      float ox = L < 4 ? 0.08f : 0, oy = L < 4 ? 0 : 0.06f;
      int u0, v0, u1, v1, u2, v2;
      if (!camProject(wx, wy, cp, sp, Q, cy_, sy_, u0, v0) || !camProject(wx - ox, wy - oy, cp, sp, Q, cy_, sy_, u1, v1) ||
          !camProject(wx + ox, wy + oy, cp, sp, Q, cy_, sy_, u2, v2)) continue;
      sc += bDark[v0][u0] - 0.5f * (bDark[v1][u1] + bDark[v2][u2]);
    }
  }
  return sc;
}
static void boardCalibrate(CamPose &P, float &pitch) {
  const float p0 = pitch;
  float best = -1e9f, bp = pitch, by = 0;
  for (int iy = -2; iy <= 2; iy++) {
    CamPose Q = P; Q.yaw += 0.02f * iy;
    for (int i = 0; i <= 40; i++) {
      float p = p0 - 0.20f + 0.01f * i, sc = boardScore(Q, p);
      if (sc > best) { best = sc; bp = p; by = 0.02f * iy; }
    }
  }
  {
    CamPose Q = P; Q.yaw += by;
    const float pc = bp;
    for (int i = 0; i <= 12; i++) {
      float p = pc - 0.012f + 0.002f * i, sc = boardScore(Q, p);
      if (sc > best) { best = sc; bp = p; }
    }
  }
  if (fabsf(bp - p0) > 0.19f) logf_("[S3] board pitch fit at the search edge (%.1f deg, nominal %.1f): camera tilt off?", bp * 57.2958f, p0 * 57.2958f);
  pitch = bp; P.yaw += by;
}
// pieces in one frame -> votes[pos][0 blue, 1 green]
static void boardFrame(CamPose P, float pitch, int votes[10][2], float &pitchFit) {
  // 12 Dec (robot picture at S3): the locked camera made the white board pink (R and B high, G low) -> green pieces
  // read blue or nothing. Balance every frame on its own bright pixels (the white board): white -> neutral grey.
  float wR = 0, wG = 0, wB = 0; int wn = 0;
  for (int i = 0; i < CAM_HI_W * CAM_HI_H; i++) {
    float r, g, b; camRGB(camHi[i], camGain, r, g, b);
    if (fmaxf(r, fmaxf(g, b)) > 110) { wR += r; wG += g; wB += b; wn++; }
  }
  float kR = 1, kG = 1, kB = 1;
  if (wn > 200 && wR > 0 && wG > 0 && wB > 0) {
    const float l = (wR + wG + wB) / 3;
    kR = clampf(l / wR, 0.6f, 1.8f); kG = clampf(l / wG, 0.6f, 1.8f); kB = clampf(l / wB, 0.6f, 1.8f);
  }
  // 12 Dec (robot picture at S3, facing the board): overexposed - white 255, the black grid lines only 145-195, so the
  // fixed 'dark < 90' found no lines and the pitch fit was random. Dark = below 78 % of this frame's median brightness.
  // (no per-pixel buffer: a 6 KB static array starved the web server of internal RAM -> idle panics / watchdog)
  int hist[256] = {0};
  for (int i = 0; i < CAM_HI_W * CAM_HI_H; i++) {
    float r, g, b; camRGB(camHi[i], camGain, r, g, b);
    int m = (int)fminf(255, fmaxf(r * kR, fmaxf(g * kG, b * kB)));
    hist[m]++;
  }
  int med = 0;
  for (int acc = 0; med < 255 && acc + hist[med] < CAM_HI_W * CAM_HI_H / 2; med++) acc += hist[med];
  const float darkTh = fmaxf(60.0f, 0.78f * med);
  for (int v = 0; v < CAM_HI_H; v++)
    for (int u = 0; u < CAM_HI_W; u++) {
      float r, g, b; camRGB(camHi[v * CAM_HI_W + u], camGain, r, g, b);
      r = fminf(255, r * kR); g = fminf(255, g * kG); b = fminf(255, b * kB);
      // board pieces (robot picture): blue ~ (145,145,231), green reads teal ~ (109,178,169) - G barely above B
      const float mx = fmaxf(r, fmaxf(g, b)), mn = fminf(r, fminf(g, b));
      int k = 0;
      if (mx - mn > 35) {
        // with the board-look camera settings (boardLook) pieces are ~40-65 % of the white level, the grid lines darker
        if (mx >= 0.4f * med && b > 1.3f * r && b > 1.2f * g) k = BLUE;
        else if (mx >= 0.4f * med && g > 1.15f * r && g >= 0.85f * b) k = GREEN;
      }
      bLab[v][u] = k && u >= 2 ? k : 0;   // v4.6x8: left edge columns read false blue (test bench)
      bDark[v][u] = mx < darkTh ? 1 : 0;
    }
  boardCalibrate(P, pitch);
  pitchFit = pitch;
  for (int v = 1; v < CAM_HI_H - 1; v++) for (int u = 0; u < CAM_HI_W; u++)          // close 1-pixel noise gaps
    if (!bLab[v][u] && bLab[v - 1][u] && bLab[v - 1][u] == bLab[v + 1][u]) bLab[v][u] = bLab[v - 1][u];
  for (int v = 0; v < CAM_HI_H; v++) for (int u = 1; u < CAM_HI_W - 1; u++)
    if (!bLab[v][u] && bLab[v][u - 1] && bLab[v][u - 1] == bLab[v][u + 1]) bLab[v][u] = bLab[v][u - 1];
  static uint8_t seenPx[CAM_HI_H][CAM_HI_W];
  static int16_t stk[CAM_HI_W * CAM_HI_H];
  static int8_t colTop[CAM_HI_W], colBot[CAM_HI_W];
  memset(seenPx, 0, sizeof(seenPx));
  float cx0 = P.x + LOOK_X * cosf(P.yaw), cy0 = P.y + LOOK_X * sinf(P.yaw);
  for (int v0 = 0; v0 < CAM_HI_H; v0++)
    for (int u0 = 0; u0 < CAM_HI_W; u0++) {
      int k = bLab[v0][u0];
      if (!k || seenPx[v0][u0]) continue;
      memset(colTop, -1, sizeof(colTop)); memset(colBot, -1, sizeof(colBot));
      int ns = 0, npx = 0;
      stk[ns++] = v0 * CAM_HI_W + u0; seenPx[v0][u0] = 1;
      while (ns) {
        int i = stk[--ns], u = i % CAM_HI_W, v = i / CAM_HI_W;
        npx++;
        if (colTop[u] < 0 || v < colTop[u]) colTop[u] = v;
        if (colBot[u] < 0 || v > colBot[u]) colBot[u] = v;
        for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) {
          int a = u + du, b = v + dv;
          if (a >= 0 && a < CAM_HI_W && b >= 0 && b < CAM_HI_H && !seenPx[b][a] && bLab[b][a] == k) { seenPx[b][a] = 1; stk[ns++] = b * CAM_HI_W + a; }
        }
      }
      if (npx < 6) continue;                      // v4.6x8: was 2; green specks on black line edges (a piece ~50 px at 1 m)
      for (int u = 0; u < CAM_HI_W; u++) {
        if (colBot[u] < 0) continue;
        float hx, hy;
        if (!camHit(u, colBot[u] + 0.5f, pitch, 0.0f, P, hx, hy)) continue;
        float ux = hx - cx0, uy = hy - cy0, n = hypotf(ux, uy);
        if (n < 1e-6f) continue;
        float cx = hx + PIECE_R * ux / n, cy = hy + PIECE_R * uy / n;
        int best = 1; float bd = 1e9f;
        for (int q = 1; q <= 9; q++) { float d = hypotf(POS_CELL[q].x - cx, POS_CELL[q].y - cy); if (d < bd) { bd = d; best = q; } }
        if (bd < 0.13f) votes[best][k == BLUE ? 0 : 1]++;
      }
    }
}
// empty cells in the shadow of a seen piece (same bearing, farther, inside its shadow)
// fills seen[1..9] with BLUE / GREEN / 0; true only if all 4 pieces (2 + 2) were found
int boardLook(int seen[10]) {
  memset(seen, 0, 10 * sizeof(int));
  if (!turnTo(PI_F, 0.01f)) return -1;
  tiltSet(TILT_LOOK);
#if !defined(SIL) && CAM_LOCK
  // 12 Dec (robot at S3, live register test): the maze lock (exposure 255, gain 101, frozen white balance) turned the
  // white board pink and clipped red. Board look: exposure 140, gain 40, red 0x38, blue 0x68, AGC/AEC/AWB off.
  if (sensor_t *cs = esp_camera_sensor_get()) {
    SCCB_Write(cs->slv_addr, 0x13, 0xE0); SCCB_Write(cs->slv_addr, 0x10, 140); SCCB_Write(cs->slv_addr, 0x00, 40);
    SCCB_Write(cs->slv_addr, 0x02, 0x38); SCCB_Write(cs->slv_addr, 0x01, 0x68);
  }
#endif
  camHiReq = true;
  waitS(0.8f);                                   // servo move, settle and new camera settings
  int tally[10][2]; memset(tally, 0, sizeof(tally));
  float pitchFit = CAM_PITCH - TILT_LOOK;
  int frames = 0;
  // 12 Dec (team): one view missed pieces - look from 3 tilts x 3 headings (+-0.15 rad) and add up the votes
  const float tilts[3] = {TILT_LOOK - 0.08f, TILT_LOOK, TILT_LOOK + 0.08f}, turns[3] = {-0.15f, 0.0f, 0.15f};
  for (int ti = 0; ti < 3; ti++) for (int hi = 0; hi < 3; hi++) {
    if (!turnTo(wrapA(PI_F + turns[hi]), 0.012f) && fabsf(wrapA(yaw - PI_F - turns[hi])) > 0.04f) continue;
    tiltSet(tilts[ti]);
    waitS(0.35f);
    CamPose P = {px, py, yaw};
    camHiNew = false;
    for (int j = 0; j < 15 && !camHiNew; j++) { driveLR(0, 0); step(); }
    if (!camHiNew) continue;
    int votes[10][2] = {};
    boardFrame(P, CAM_PITCH - tilts[ti], votes, pitchFit);
    for (int q = 1; q <= 9; q++) {
      if (votes[q][0] >= 2 && votes[q][0] > votes[q][1]) tally[q][0]++;
      if (votes[q][1] >= 2 && votes[q][1] > votes[q][0]) tally[q][1]++;
    }
    frames++;
  }
  turnTo(PI_F, 0.012f);
  camHiReq = false;
  tiltSet(0);
  int nb = 0, ng = 0;
  for (int q = 1; q <= 9; q++) {
    if (tally[q][0] < 3 && tally[q][1] < 3) continue;   // 12 Dec: 9 views now (was 3 frames, >= 2)
    seen[q] = tally[q][0] >= tally[q][1] ? BLUE : GREEN;
    seen[q] == BLUE ? nb++ : ng++;
  }
  char txt[40]; int k = 0;
  for (int q = 1; q <= 9; q++) if (seen[q]) k += snprintf(txt + k, sizeof(txt) - k, "%d:%c ", q, seen[q] == BLUE ? 'B' : 'G');
  txt[k] = 0;
  logf_("[S3] camera board look (%d frames, fitted pitch %.1f deg): %s", frames, pitchFit * 57.2958f, k ? txt : "nothing");
  if (nb == 2 && ng == 2) { ledSet(LED_WHITE, 1000, false); beep(1); } else { ledSet(LED_YELLOW, 1000, true); }
  { char l1[22]; snprintf(l1, sizeof(l1), "CAM %dB %dG %df", nb, ng, frames); show(l1, k ? txt : "nothing"); waitS(2.0f); }   // 12 Dec: OLED
  if (nb == 2 && ng == 2) return 1;
  logf_("[S3] camera board look incomplete -> the ToF inspection decides");
  return 0;
}

bool usableClues(int nb, int ng, int R, int L) {
  return nb != ng && nb >= 1 && nb <= 9 && ng >= 1 && ng <= 9 &&
         R >= 1 && R <= 9 && L >= 1 && L <= 9;
}

bool completeClues(int nb, int ng, int R, int L) {
  return usableClues(nb, ng, R, L) && nb != R && nb != L && ng != R && ng != L && R != L;
}

bool loadClues(int &nb, int &ng, int &R, int &L) {
  uint8_t saved[4] = {};
  if (!prefs.begin("gb", true)) return false;
  if (prefs.getBytes("clues1", saved, sizeof(saved)) == sizeof(saved)) {
    nb = saved[0]; ng = saved[1]; R = saved[2]; L = saved[3];
  } else {
    nb = prefs.getInt("nb", 0); ng = prefs.getInt("ng", 0);
    R = prefs.getInt("R", 0); L = prefs.getInt("L", 0);
  }
  prefs.end();
  return completeClues(nb, ng, R, L);
}

bool saveClues(int nb, int ng, int R, int L) {
  if (!completeClues(nb, ng, R, L) || !prefs.begin("gb", false)) return false;
  uint8_t saved[] = {(uint8_t)nb, (uint8_t)ng, (uint8_t)R, (uint8_t)L};
  bool savedAll = prefs.putBytes("clues1", saved, sizeof(saved)) == sizeof(saved);
  prefs.end();
  return savedAll;
}

// Complete clues corroborated by ToF occupancy can resolve an incomplete
// camera scan. Otherwise fill from the camera and any remaining usable clues.
bool resolveBoard(const int camera[10], const int occupied[10], int count) {
  if (count != 4) return false;
  int clueBlue = 0, clueGreen = 0;
  for (int i = 0; i < count; ++i) {
    clueBlue += board[occupied[i]] == BLUE;
    clueGreen += board[occupied[i]] == GREEN;
  }
  if (clueBlue == 2 && clueGreen == 2) {
    logf_("[S3] ToF corroborated all four clue positions");
    return true;
  }
  int candidate[10] = {}, blue = 0, green = 0, unknown = 0;
  for (int i = 0; i < count; ++i) {
    int p = occupied[i];
    candidate[p] = camera[p] ? camera[p] : board[p];
    blue += candidate[p] == BLUE;
    green += candidate[p] == GREEN;
    unknown += candidate[p] == 0;
  }
  if (blue > 2 || green > 2 || (unknown && blue < 2 && green < 2)) return false;
  for (int i = 0; i < count; ++i) {
    int p = occupied[i];
    if (!candidate[p]) candidate[p] = blue == 2 ? GREEN : BLUE;
  }
  memcpy(board, candidate, sizeof(candidate));
  return true;
}

void stopSection3(const char *reason) {
  lineFollowS3 = false;
  stopDrive();
  logf_("[S3] stopped: %s", reason);
  show("SECTION 3 STOPPED", reason);
  ledSet(LED_RED, 4000, true);
  beep(3);
}

void runPhase3(bool restart) {
  senseHook = nullptr;
  logf_("========== SECTION 3: BATTLE OF THE TWO GUARDIANS ==========");
  int nb, ng, R, L;
  bool cluesGuessed = false;                     // turn counts clamped to 1..9 = not a sure board
  if (restart) {
    if (!loadClues(nb, ng, R, L)) return stopSection3("No restart clues");
    logf_("[S3] restart - clues from flash: blue=%d green=%d right=%d left=%d", nb, ng, R, L);
  } else if (!mazeClues(nb, ng, R, L)) {
    return stopSection3("Invalid maze clues");
  } else if (!usableClues(nb, ng, R, L)) {
    // 12 Dec (final run 3): exit reached, blue 2 green 1 but left turns 0 -> Section 3 did nothing. Play anyway:
    // turn counts clamped to 1..9; a colour tie or a missing colour still stops it.
    const int R0 = R, L0 = L;
    R = R < 1 ? 1 : R > 9 ? 9 : R; L = L < 1 ? 1 : L > 9 ? 9 : L;
    cluesGuessed = true;
    if (!usableClues(nb, ng, R, L)) return stopSection3("Invalid maze clues");
    logf_("[S3] maze turn clues out of range (right %d left %d) - playing with right %d left %d", R0, L0, R, L);
  } else if (!completeClues(nb, ng, R, L)) {
    logf_("[S3] overlapping clues, inspecting board and retaining previous restart clues");
  } else if (!saveClues(nb, ng, R, L)) {
    return stopSection3("Clue write failed");
  }
  int clan = nb >= ng ? BLUE : GREEN;
  out.out = (out.out & ~(OUT_LED_BLUE | OUT_LED_GREEN)) | (clan == BLUE ? OUT_LED_BLUE : OUT_LED_GREEN);
  logf_("[S3] robot plays for the %s", clan == BLUE ? "Blue Sentinels (cylinder)" : "Green Keepers (cube)");
  if (clan == BLUE) ledSet(LED_BLUE, 2000, true); else ledSet(LED_GREEN, 2000, true);
  beep(1);
  {
    char l1[24], l2[24];
    snprintf(l1, sizeof(l1), "B%d G%d R%d L%d", nb, ng, R, L);
    snprintf(l2, sizeof(l2), "S3 %s", clan == BLUE ? "BLUE cylinder" : "GREEN cube");
    show(l1, l2);
  }

  memset(board, 0, sizeof(board));
  int clueCol[4] = {BLUE, GREEN, BLUE, GREEN}, clueVal[4] = {nb, ng, R, L};
  bool incomplete = false;
  for (int i = 0; i < 4; i++) {
    int v = clueVal[i];
    if (v >= 1 && v <= 9 && !board[v]) { board[v] = clueCol[i]; logf_("[S3] clue %d -> position %d", i + 1, v); }
    else { incomplete = true; logf_("[S3] clue %d value %d unusable", i + 1, v); }
  }

  out.out &= ~OUT_TCS_FLOOR;
  if (!turnTo(HP_F, 0.01f) || !driveLine(S3_EXIT_X, 2.44f, 0.08f, false, false) ||
      !calibrateLine()) return stopSection3("Board approach failed");
  lineFollowS3 = true; lfSteps = lfAll = 0;      // v4.6x8: steer on the tape from here to the END
  if (!driveLine(EXIT_JUNC.x, EXIT_JUNC.y, 0.10f)) return stopSection3("Board approach failed");   // 12 Dec: slow, on the tape
  int seenB[10];
  int clueLine[3];
  // 12 Dec (team): "do not go for checks if the clues give the correct order" - four usable clues place all four
  // pieces; with a winning move from them, no camera board look and no ToF inspection.
  if (!incomplete && !cluesGuessed && winningCell(clan, clueLine)) {
    logf_("[S3] the clues give the whole board - no board look, no inspection");
  } else {
    int lookResult = boardLook(seenB);
    if (lookResult < 0) return stopSection3("Board turn failed");
    if (lookResult == 1) {
      memcpy(board, seenB, sizeof(board));
    } else {
      for (int p = 1; p <= 9; ++p)
        if (seenB[p] && seenB[p] != board[p]) incomplete = true;
      int lines[3];
      if (incomplete || !winningCell(clan, lines)) {
        int occupied[10];
        int count = inspectBoard(occupied);
        if (!resolveBoard(seenB, occupied, count)) return stopSection3("Board unresolved");
      }
    }
  }
  int line[3] = {0, 0, 0};
  int win = winningCell(clan, line);
  if (!win) return stopSection3("No winning move");
  logf_("[S3] winning move: position %d completes %d-%d-%d", win, line[0], line[1], line[2]);
  char target[22];
  snprintf(target, sizeof(target), "Winning cell %d", win);
  show(clan == BLUE ? "S3 PICK BLUE" : "S3 PICK GREEN", target);
  if (!pickPiece(clan)) return stopSection3("Pickup route failed");
  show("S3 PLACE PIECE", target);
  if (!placePiece(win)) return stopSection3("Placement failed");
  show("S3 GO TO END", target);
  if (!go(BOARD_OUT) || !driveLine(END_PT.x, END_PT.y)) return stopSection3("END route failed");
  lineFollowS3 = false;
  logf_("[S3] reached the END zone  t=%.1fs (line following: %lu of %lu drive steps on the tape)", tSim,
        (unsigned long)lfSteps, (unsigned long)lfAll);
  { char l2[24]; snprintf(l2, sizeof(l2), "END C%d  %.1f s", win, tSim); show("MISSION COMPLETE", l2); }
  if (clan == BLUE) ledSet(LED_BLUE, 8000, true); else ledSet(LED_GREEN, 8000, true);
  beep(3);
  logf_("==================== MISSION COMPLETE ====================");
  out.out |= OUT_BUZZER; waitS(0.5f); out.out &= ~OUT_BUZZER;
}

// ============================================================ white balance (CAL button)
void whiteBalance() {
  out.out |= OUT_TCS_FLOOR;                    // v4.5: floor sensor only (whiteX is kept but unused)
  float f[3] = {0, 0, 0}; int n = 0;
  for (int i = 0; i < 100 && n < 20; i++) {
    step();
    if (tele.flags & FLAG_TCS_NEW) { for (int k = 0; k < 3; k++) { f[k] += tele.tcsFloor[k]; } n++; }
  }
  // v4.6x5 (maze run 6): a white balance on too dim a surface (40/30/31; good white paper = 85/80/99) made the black
  // floor look like tiles in 17 cells. Refuse a floor white below 60 counts per channel and keep the old one.
  if (n && f[0] / n >= 60 && f[1] / n >= 60 && f[2] / n >= 60) { for (int k = 0; k < 3; k++) whiteF[k] = fmaxf(1, f[k] / n); }
  else { logf_("white balance floor REJECTED (%.0f %.0f %.0f < 60: not white paper?) - kept %.0f %.0f %.0f", n ? f[0] / n : 0, n ? f[1] / n : 0, n ? f[2] / n : 0, whiteF[0], whiteF[1], whiteF[2]);
         show("CAL: TCS REJECTED", "use white paper"); ledSet(LED_RED, 3000, true); for (int b = 0; b < 3; b++) { out.out |= OUT_BUZZER; waitS(0.1f); out.out &= ~OUT_BUZZER; waitS(0.1f); } }
  // camera: average the lower middle of the picture (the white paper on the floor in front of the robot)
  float cr = 0, cg = 0, cb = 0; int cn = 0;
  for (int v = CAM_H / 2; v < CAM_H; v++)
    for (int u = CAM_W / 4; u < 3 * CAM_W / 4; u++) {
      uint16_t p = camImg[v * CAM_W + u];
      float r, g, b; camRGB(p, CamGain(), r, g, b);
      cr += r; cg += g; cb += b; cn++;
    }
  if (cn && cr > 30 * cn && cg > 30 * cn && cb > 30 * cn) {
    float m = fmaxf(cr, fmaxf(cg, cb));
    camGain.r = m / cr; camGain.g = m / cg; camGain.b = m / cb;     // equalise the three channels on white
  }
  prefs.begin("gb", false);
  prefs.putBytes("wF", whiteF, sizeof(whiteF)); prefs.putBytes("wX", whiteX, sizeof(whiteX));
  prefs.putBytes("cg", &camGain, sizeof(camGain));
  prefs.end();
  logf_("camera gains R %.2f G %.2f B %.2f", camGain.r, camGain.g, camGain.b);
  logf_("white balance floor %.0f %.0f %.0f  front %.0f %.0f %.0f", whiteF[0], whiteF[1], whiteF[2], whiteX[0], whiteX[1], whiteX[2]);
  out.out &= ~OUT_TCS_FRONT;
}

// ============================================================ OLED text (2 x 21 characters, shown by the Mega)
void show(const char *l1, const char *l2) {
#ifdef WEB_DEBUG
  webSetState(l1);
#endif
  static char last[42];
  TextMsg m;
  memset(&m, ' ', sizeof(m));
  memcpy(m.line[0], l1, strnlen(l1, 21));
  memcpy(m.line[1], l2, strnlen(l2, 21));
  if (!memcmp(last, &m, sizeof(m))) return;
  memcpy(last, &m, sizeof(m));
  uint8_t f[4 + sizeof(TextMsg) + 1];
  f[0] = 0xA5; f[1] = 0x5A; f[2] = PKT_TEXT; f[3] = sizeof(TextMsg);
  memcpy(f + 4, &m, sizeof(m));
  uint8_t s = PKT_TEXT + sizeof(TextMsg);
  for (uint8_t i = 0; i < sizeof(TextMsg); i++) s += f[4 + i];
  f[4 + sizeof(TextMsg)] = s;
  Link.write(f, sizeof(f));
}

// ============================================================ calibration saved by the test bench (esp32s3_testbench)
void loadCalibration() {
  prefs.begin("gb", true);
  float cpr = prefs.getFloat("cpr", 0), lens = prefs.getFloat("lens", 0);
  uint8_t grip[4];
  if (prefs.getBytes("grip", grip, 4) == 4) {
    if (grip[0] <= GRIP_LIMIT && grip[1] <= GRIP_LIMIT && grip[2] <= LIFT_LIMIT && grip[3] <= LIFT_LIMIT) {
      GRIP_OPEN = grip[0]; GRIP_CLOSED = grip[1]; LIFT_DOWN = grip[2]; LIFT_UP = grip[3];
    } else {
      logf_("calibration: saved grip/lift %u %u %u %u outside the limits (grip 0-%u, lift 0-%u): using the defaults",
            grip[0], grip[1], grip[2], grip[3], GRIP_LIMIT, LIFT_LIMIT);
    }
  }
  prefs.getBytes("tofo", TOF_OFF_MM, sizeof(TOF_OFF_MM));
  float acc = prefs.getFloat("acc", 0), brk = prefs.getFloat("brk", 0), tacc = prefs.getFloat("tacc", 0),
        tw = prefs.getFloat("tw", 0);
  float wallGain = prefs.getFloat("mazeWallGain", mazeWallGain);
  prefs.end();
  if (acc >= ACC_MIN && acc <= ACC_MAX) setAccel(acc);
  if (brk >= BRK_MIN && brk <= BRK_MAX) setBrake(brk);
  if (tacc >= TACC_MIN && tacc <= TACC_MAX) TURN_ACC = tacc;
  if (tw >= TW_MIN && tw <= TW_MAX) TURN_WCAP = tw;
  if (wallGain >= MAZE_WALL_GAIN_MIN && wallGain <= MAZE_WALL_GAIN_MAX) mazeWallGain = wallGain;
  if (cpr > 100) ENC_CPR = cpr;
  if (lens > 0.2f && lens < 2.5f) { LENS_HFOV = lens; CAM_FOV = lens < 0.90f ? lens : 0.90f; }
  out.servoL = GRIP_CLOSED;
  out.servoR = min<int>(LIFT_LIMIT, LIFT_DOWN + LIFT_REST_OFFSET);
  logf_("Lift startup angle: %u deg", out.servoR);
  logf_("calibration: acceleration %.2f m/s^2, braking %.2f m/s^2, turn spin-up %.1f rad/s^2, turn speed %.2f rad/s",
        WHEEL_ACC, WHEEL_BRK, TURN_ACC, TURN_WCAP);
  logf_("calibration: ENC_CPR %.0f  lens %.2f rad  grip %u/%u  lift %u/%u", ENC_CPR, LENS_HFOV, GRIP_OPEN, GRIP_CLOSED,
        LIFT_DOWN, LIFT_UP);
}

// ============================================================ main
void setup() {
  Serial.begin(115200);
#ifdef WEB_DEBUG
  webLogLastStop();
#endif
  Link.setRxBufferSize(1024);
  Link.begin(LINK_BAUD, SERIAL_8N1, LINK_RX_PIN, LINK_TX_PIN);
#ifdef SIL
  // camera frames come from the Webots emulator
  loadCalibration();
#else
  loadCalibration();
#ifdef WEB_DEBUG
  // Reserve internal Wi-Fi buffers before starting the camera DMA driver.
  webBegin();
#endif
  camHiGrid = (uint16_t *)bigAlloc(CAM_HI_W * CAM_HI_H * 2);
  ledcAttach(TILT_PIN, 50, 14);                  // Fix 4: camera tilt servo
  if (camBegin()) { xTaskCreatePinnedToCore(cameraTask, "cam", 4096, nullptr, 1, nullptr, 0); logf_("camera PID 0x%02X", camPID); }
  else logf_("CAMERA NOT FOUND - tiles will come from the floor colour sensor only");
  if (!psramFound()) logf_("NO PSRAM: set Tools > PSRAM > OPI PSRAM (N16R8)");
#endif
  gridAlloc();
  buildPix();
  prefs.begin("gb", true);
  prefs.getBytes("wF", whiteF, sizeof(whiteF));
  prefs.getBytes("wX", whiteX, sizeof(whiteX));
  prefs.getBytes("cg", &camGain, sizeof(camGain));
  prefs.end();
  mazeInit(); gridInit(); s3Init();
  tiltSet(0);
  delay(500);
#if defined(WEB_DEBUG) && defined(SIL)
  webBegin();
#endif
  {                                              // v4.6f (9 Dec): why the S3 started - an S3 restart ended a Section 1 run
    esp_reset_reason_t r = esp_reset_reason();
    logf_("S3 start reason: %s (%d)", r == ESP_RST_POWERON ? "power on / RST button" : r == ESP_RST_BROWNOUT ? "BROWN-OUT: supply dipped" :
          r == ESP_RST_PANIC ? "CRASH (panic)" : (r == ESP_RST_INT_WDT || r == ESP_RST_TASK_WDT || r == ESP_RST_WDT) ? "WATCHDOG" :
          r == ESP_RST_SW ? "software / upload" : "other", (int)r);
  }
  logf_("GuardianBot ready (maze colour: %s)", MAZE_TCS_ON_DEMAND ? "camera, TCS on demand" :
        (MAZE_CAMERA_ONLY ? "camera only" : (CAM_TILES ? "camera and TCS" : "TCS floor sensor only")));
  ledSet(LED_WHITE, 800, false); beep(1);              // 12 Dec: ready signal
}

void loop() {
  // idle: keep the Mega alive, wait for a key
  setVW(0, 0); step();
  static bool keepRunDisplay = false;
  uint8_t k = tele.keys;
  // 12 Dec (team: key combos for quick section tests): K1-K3 act when RELEASED, with every key held during the press:
  //   K1 full run · K2 full run FAST · K3 calibration · K1+K2 Section 1 only · K2+K3 Section 2 only (entrance throat)
  //   K1+K3 Section 3 only (saved clues, robot in the exit cell) · K1+K2+K3 self-check.  K4 = STOP at once (step()).
  // A key held through power-up or a stop must not launch a run on release.
  static bool keypadReady = false;
  if (!keypadReady) { keypadReady = (k == 0); return; }
  static uint8_t keysHeld = 0;
  uint8_t act = 0;
  if (k & (KEY_START | KEY_MAZE | KEY_S3)) {
    if (!keysHeld) keepRunDisplay = false;            // new press: back to the menu line
    keysHeld |= k & (KEY_START | KEY_MAZE | KEY_S3);
  }
  else if (keysHeld) { act = keysHeld; keysHeld = 0; }
  const int testOnly = act == (KEY_START | KEY_MAZE) ? 1 : act == (KEY_MAZE | KEY_S3) ? 2 : act == (KEY_START | KEY_S3) ? 3 : 0;
  char l2[24];
  static uint32_t lastFrames = 0, lastCheck = 0;
  static bool camAlive = false;
  if (millis() - lastCheck > 1000) { camAlive = camFrames != lastFrames; lastFrames = camFrames; lastCheck = millis(); }
  snprintf(l2, sizeof(l2), "cam %s ToF %s", camAlive ? "ok" : "--", (tele.flags & FLAG_TOF_OK) ? "ok" : "CHECK");
#ifdef WEB_DEBUG
  if (!keepRunDisplay && (millis() / 3000) % 2) {
    const String ip = webHomeWifi ? WiFi.localIP().toString() : WiFi.softAPIP().toString();
    snprintf(l2,sizeof(l2),"IP %s",ip.c_str());
  }
#endif
#ifdef FAST_DEFAULT
  if (!keepRunDisplay) show("1FAST 2NORM 3CAL 4STP", l2);
#else
  if (!keepRunDisplay) show("1GO 2FAST 3CAL 4STOP", l2);
#endif   // combos: 1+2 S1, 2+3 S2, 1+3 S3, 1+2+3 check

  if (k & KEY_CAL) return;       // Ignore START or dashboard motion while K4 is held.
#ifdef WEB_DEBUG
  const bool dashboardStart = webStartReq;
  if (dashboardStart) { webStartReq = false; act = KEY_START; }      // "Start Section 1" on the web page = K1
  if (webTurnReq) {                             // v4.6g: turn on the spot from where it stands; the report goes to the log
    float d = webTurnReq * (PI_F / 180.0f);
    webTurnReq = 0; webRunning = true;
    turnTo(wrapA(yaw + d), 0.012f);
    webRunning = false;
  }
  if (webDriveReq) {                            // v4.6s truth test: straight drive on odometry only (no line / wall fixes)
    float d = webDriveReq / 1000.0f, h = yaw;
    int32_t l0 = tele.encL, r0 = tele.encR; float x0 = px, y0 = py, g0 = tele.yaw;
    webDriveReq = 0; webRunning = true;
    driveLine(px + d * cosf(h), py + d * sinf(h), S3_V, d < 0, false);
    for (int i = 0; i < 25; i++) step();        // 0.5 s settle so the last ticks arrive
    float mpt = 2.0f * PI_F * R_WHEEL / ENC_CPR;
    logf_("test drive %+.0f mm: ticks L %ld R %ld = %.1f / %.1f mm, odom %.1f mm fwd %.1f mm side, gyro %+.2f deg",
          d * 1000, (long)(tele.encL - l0), (long)(tele.encR - r0), (tele.encL - l0) * mpt * 1000, (tele.encR - r0) * mpt * 1000,
          ((px - x0) * cosf(h) + (py - y0) * sinf(h)) * 1000, (-(px - x0) * sinf(h) + (py - y0) * cosf(h)) * 1000,
          (tele.yaw - g0) * 57.2958f);
    webRunning = false;
  }
  if (webWheelMs) {                             // v4.6s wheel speed test: hold wheels(L, R), measure the last 60 %
    int ms = webWheelMs; webWheelMs = 0; webRunning = true;
    int n = ms / 20, n0 = n * 2 / 5; int32_t l0 = 0, r0 = 0;
    uint32_t m0 = 0; for (int i = 0; i < n; i++) { wheels(webWheelL, webWheelR); step(); if (i == n0) { l0 = tele.encL; r0 = tele.encR; m0 = millis(); } }
    float mpt = 2.0f * PI_F * R_WHEEL / ENC_CPR, tm = (millis() - m0) / 1000.0f;   // real time, not 20 ms per step
    logf_("wheel test set %.3f / %.3f m/s: measured L %.3f R %.3f m/s (%ld / %ld ticks in %.2f s)", webWheelL, webWheelR,
          (tele.encL - l0) * mpt / tm, (tele.encR - r0) * mpt / tm, (long)(tele.encL - l0), (long)(tele.encR - r0), tm);
    fullStop();
    webRunning = false;
  }
#endif
  // 12 Dec (team): K1 = full run (normal speeds), K2 = full run FAST, K3 = calibration (white paper), K4 = STOP.
  if (act == (KEY_START | KEY_MAZE | KEY_S3)) {          // 12 Dec: K1+K2+K3 = self-check, result stays on the OLED
    int nt = 0; for (int n = TOF_FRONT; n <= TOF_BACK; n++) nt += D[n] > TOF_MIN && D[n] < 1.19f;
    int cb = 0, cg = 0, cr = 0, cl = 0; const bool have = loadClues(cb, cg, cr, cl);
    char a[24], b[24];
    snprintf(a, sizeof(a), "CHK ToF %d/8 cam %s", nt, camAlive ? "ok" : "--");
    if (have) snprintf(b, sizeof(b), "clue B%d G%d R%d L%d", cb, cg, cr, cl); else snprintf(b, sizeof(b), "no saved clues");
    show(a, b); keepRunDisplay = true;
    const bool ok = nt >= 3 && camAlive && (tele.flags & FLAG_TOF_OK);
    ledSet(ok ? 0 : 90, ok ? 90 : 0, 0, 3000, !ok); beep(ok ? 1 : 3);
    logf_("self-check: %d of 8 ToFs see < 1.2 m, camera %s, ToF flag %s, clues %s", nt, camAlive ? "ok" : "--",
          (tele.flags & FLAG_TOF_OK) ? "ok" : "CHECK", have ? b : "none");
    return;
  }
  if (act == KEY_S3) {
    show("CAL: white paper", "under + in front");
    ledSet(LED_YELLOW, 4000, false);
    waitS(1.0f);
    whiteBalance();
    show("CAL done", "1GO 2FAST 3CAL 4STOP");
    ledSet(LED_WHITE, 800, false);
    beep(1);
    waitS(1.5f);
    return;
  }
  if (act == KEY_START || act == KEY_MAZE || testOnly) {
    keepRunDisplay = true;
    const bool s3 = testOnly == 3;              // K1+K3: Section 3 only, from the saved clues
    static float nV = -1, nAcc, nBrk, nTacc, nTw;     // the normal (K1) settings, saved once
    if (nV < 0) { nV = V_MAX; nAcc = WHEEL_ACC; nBrk = WHEEL_BRK; nTacc = TURN_ACC; nTw = TURN_WCAP; }
    V_MAX = nV; setAccel(nAcc); setBrake(nBrk); TURN_ACC = nTacc; TURN_WCAP = nTw;
    bool fast = act == KEY_MAZE;
#ifdef FAST_DEFAULT
    fast = act != KEY_MAZE;                            // fast build: K1 and the tests fast, K2 = normal speed
#endif
    if (fast) {                                        // faster (braking kept; maze legs keep their 0.18 m/s cap)
      V_MAX = fminf(0.30f, nV + 0.05f); setAccel(fmaxf(nAcc, 0.35f)); TURN_ACC = fmaxf(nTacc, 2.5f); TURN_WCAP = fmaxf(nTw, 0.90f);
      logf_("K2 FAST: cruise %.2f m/s, acceleration %.2f, turn spin-up %.1f, turn speed %.2f", V_MAX, WHEEL_ACC, TURN_ACC, TURN_WCAP);
    }
#ifdef WEB_DEBUG
    webRunning = true; webLegs = webReplans = webSpins = 0; webPollMaxUs.store(0);
#endif
    camPause = false;
    show(testOnly == 1 ? "TEST S1 only" : testOnly == 2 ? "TEST S2 only" : testOnly == 3 ? "TEST S3 only" :
         fast ? "GO FAST" : "GO", "keep still 1.4 s");
    if (testOnly) ledSet(LED_YELLOW, 1400, false); else ledSet(LED_WHITE, 1400, false);
    beep(testOnly ? 3 : fast ? 2 : 1);
    out.out = MAZE_CAMERA_ONLY && act == KEY_MAZE ? 0 : OUT_TCS_FLOOR;
    out.ctl = CTL_ZERO_ODOM | CTL_GYRO_CAL;
    for (int i = 0; i < 70; i++) step();                // gyro bias re-measure (robot still, 1.4 s)
    firstStep = true; yawOff = HP_F; tSim = 0;
    step();
    if (s3) {
      px = MX0 + (END_C + 0.5f) * CELL; py = MY0 + (END_R + 0.5f) * CELL;
      runPhase3(true);
    } else {
      mazeInit(); gridInit(); pathN = apathN = 0; exploring = true;
      const bool mazeRequested = testOnly == 2;         // K1 / K2 find START or the entrance; K2+K3 needs the throat
      int sec = whereAmI(mazeRequested);
      if (testOnly == 1 && sec != 1) {                  // K1+K2 test needs the START mark
        fullStop(); senseHook = nullptr; out.out &= ~OUT_TCS_FLOOR;
#ifdef WEB_DEBUG
        webRunning = false;
#endif
        show("TEST S1: not at", "START - place it"); ledSet(LED_RED, 3000, true); beep(3);
        return;
      }
      if (mazeRequested && sec != 2) {
        fullStop();
        logSection2(false, tSim);
        logf_("maze incomplete, saved clues retained: entrance not identified");
        show("MAZE INCOMPLETE", "Check start pose");
        ledSet(LED_RED, 4000, true);
        beep(3);
        senseHook = nullptr;
        out.out &= ~OUT_TCS_FLOOR;
#ifdef WEB_DEBUG
        webRunning = false;
#endif
        return;
      }
      show(sec == 1 ? "SECTION 1" : "MAZE ENTRANCE START", "");
      if (sec == 1) {
        if (!runS1()) {
          fullStop();
          senseHook = nullptr;
          out.out &= ~OUT_TCS_FLOOR;
          show("SECTION 1 STOPPED", "Check maze opening");
#ifdef WEB_DEBUG
          webRunning = false;
#endif
          return;
        }
        logf_("section 1 done t=%.1fs", tSim);
        if (testOnly == 1) {                            // K1+K2 test: stop at the maze opening
          fullStop(); senseHook = nullptr; out.out &= ~OUT_TCS_FLOOR;
#ifdef WEB_DEBUG
          webRunning = false;
#endif
          char a[24], b[24]; snprintf(a, sizeof(a), "S1 DONE %.1f s", tSim); snprintf(b, sizeof(b), "at %.2f %.2f", px, py);
          show(a, b); ledSet(LED_WHITE, 2000, true); beep(2);
          return;
        }
#if defined(SIL) && defined(SIL_S1_ONLY)
        senseHook = nullptr;
        out.out &= ~OUT_TCS_FLOOR;
        return;
#endif
      }
#ifdef WEB_DEBUG
      if (dashboardStart && webS1Only && sec == 1) {
        fullStop();
        char r1[24], r2[24];
        snprintf(r1, sizeof(r1), "S1 DONE %.1f s", tSim);
        snprintf(r2, sizeof(r2), "at %.2f %.2f", px, py);
        logf_("SECTION 1 finished: %.1f s, %d legs, %d no-path spins, end %.3f %.3f, slowest page request %.1f ms", tSim, webLegs, webSpins, px, py, webPollMaxUs.load() / 1000.0f);
        out.out |= OUT_BUZZER | OUT_LED_GREEN; waitS(0.6f); out.out &= ~OUT_BUZZER;
        show(r1, r2); waitS(3.0f); out.out &= ~OUT_LED_GREEN;
        senseHook = nullptr; out.out &= ~OUT_TCS_FLOOR; webRunning = false;
        return;
      }
#endif
#ifdef PRACTICE_S1
      fullStop();
      char r1[24], r2[24];
      snprintf(r1, sizeof(r1), "S1 DONE %.1f s", tSim);
      snprintf(r2, sizeof(r2), "at %.2f %.2f", px, py);
      logf_("PRACTICE S1 finished: %.1f s, end pose %.3f %.3f, heading %.0f deg", tSim, px, py, yaw * 57.3f);
      out.out |= OUT_BUZZER | OUT_LED_GREEN; waitS(0.6f); out.out &= ~OUT_BUZZER;
      show(r1, r2);
      waitS(5.0f); out.out &= ~OUT_LED_GREEN;
      senseHook = nullptr; out.out &= ~OUT_TCS_FLOOR;
      return;
#endif
      show("SECTION 2 maze", "");
      camPause = true; camNew = false;                  // 12 Dec (team): no camera in Section 2
      ledSet(LED_WHITE, 1000, true);
      beep(1);
      if (MAZE_CAMERA_ONLY) out.out &= ~OUT_TCS_FLOOR;
      const float mazeStart = tSim;
      const bool reachedExit = enterMaze() && runMaze();
      camPause = false;                                 // Section 3 board look needs the camera again
      logSection2(reachedExit, mazeStart);
      senseHook = nullptr;
      out.out &= ~OUT_TCS_FLOOR;
      if (reachedExit) {
        logf_("section 2 maze done t=%.1fs", tSim);
        beep(2);
#if defined(SIL) && defined(SIL_S2_ONLY)
        fullStop();
#else
        if (testOnly == 2) {                            // K2+K3 test: stop after the maze exit
          fullStop();
          int tb, tg; tileTotals(tb, tg);
          char a[24], b[24]; snprintf(a, sizeof(a), "S2 DONE %.0f s", tSim); snprintf(b, sizeof(b), "blue %d green %d", tb, tg);
          show(a, b);
        } else {
          runPhase3(false);
        }
#endif
      } else {
        fullStop();
        logf_("maze incomplete, saved clues retained");
        show("MAZE INCOMPLETE", "Check route / tiles");
        ledSet(LED_RED, 4000, true);
        beep(3);
      }
    }
    senseHook = nullptr;
    out.out &= ~(OUT_TCS_FLOOR | OUT_TCS_FRONT);
#ifdef WEB_DEBUG
    webRunning = false;
#endif
  }
}
