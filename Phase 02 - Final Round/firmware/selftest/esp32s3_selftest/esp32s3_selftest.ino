// =============================================================================
// GuardianBot v4.2 - ESP32-S3 N16R8 first test (sensor test guide, Phase S: S1, S2, S4, S5 loopback)
// Upload, open the serial monitor at 115200 (USB port, "USB CDC On Boot" enabled) and press a key:
//   i  board info again (chip, flash, PSRAM)          p  PSRAM test (writes and checks 4 MB)
//   c  camera: start, ID, one picture as a text map + average colour (repeat c for a new picture)
//   s  camera signal check (press RST first, before c): XCLK/PCLK/line/frame rates and D0-D7
//   r  after c: timing in picture mode + exact lines per frame
//   f  after c: camera speed 1 -> 2 -> 3 (about 7 / 14 / 25 frames/s), checks each
//   d  after c: diagnose (frames/s, lines, bytes per line) + fix: a little more than 120 lines so frames are accepted
//   t  tilt servo on GPIO21: 90 -> 60 -> 120 -> 90 degrees
//   l  link loopback: put a jumper from GPIO42 (TX) to GPIO41 (RX), sends 2000 bytes at 250000 baud
//   m  S5 link test with Mega 1 (mega_body): 10 s, both directions (Mega TX2 through the 1k8 / 3k3 divider!)  ? help
// cam_ov7670.h is an identical copy of firmware/esp32s3_brain/cam_ov7670.h (same pins as the robot).
// =============================================================================
#include <Arduino.h>
#include "esp_heap_caps.h"
#include <algorithm>
#include "driver/pulse_cnt.h"
#include "driver/ledc.h"
#include "esp_log.h"
#include "cam_ov7670.h"
#include "protocol.h"                 // identical copy of firmware/mega_body/protocol.h

#define LINK_RX_PIN 41
#define LINK_TX_PIN 42
#define LINK_BAUD 250000UL
#define TILT_PIN 21
HardwareSerial Link(2);
bool camOn = false;

void info() {
  uint32_t fl = ESP.getFlashChipSize(), ps = ESP.getPsramSize();
  Serial.printf("\nchip %s rev %d, %d cores, %lu MHz, MAC %012llX\n", ESP.getChipModel(), ESP.getChipRevision(),
                ESP.getChipCores(), (unsigned long)ESP.getCpuFreqMHz(), ESP.getEfuseMac());
  Serial.printf("flash %lu MB  %s\n", (unsigned long)(fl >> 20), fl >= (16UL << 20) ? "PASS" : "FAIL (need 16 MB: N16R8)");
  Serial.printf("PSRAM %lu MB  %s\n", (unsigned long)(ps >> 20), ps >= (7UL << 20) ? "PASS" : "FAIL (need 8 MB OPI: board = N16R8, PSRAM = OPI)");
}

void psramTest() {
  const size_t N = 4UL << 20;
  uint32_t *b = (uint32_t *)heap_caps_malloc(N, MALLOC_CAP_SPIRAM);
  if (!b) { Serial.println("PSRAM test: FAIL (cannot get 4 MB)"); return; }
  uint32_t t0 = millis(), bad = 0;
  for (size_t i = 0; i < N / 4; i++) b[i] = i * 2654435761UL;
  for (size_t i = 0; i < N / 4; i++) if (b[i] != i * 2654435761UL) bad++;
  free(b);
  Serial.printf("PSRAM test: 4 MB in %lu ms, %lu bad words  %s\n", (unsigned long)(millis() - t0), (unsigned long)bad, bad ? "FAIL" : "PASS");
}

void camera() {
  if (!camOn) {
    camOn = camBegin();
    Serial.printf("camera start: %s, PID 0x%02X  %s\n", camOn ? "ok" : "FAILED", camPID,
                  camPID == 0x76 ? "PASS (OV7670)" : "FAIL (check SIOD 4 / SIOC 5, 4.7k pull-ups to 3V3, XCLK 15, 3V3 + GND)");
    if (!camOn) return;
    delay(1500);                                       // let auto exposure settle
  }
  static uint16_t g[48 * 32];
  for (int k = 0; k < 3; k++) camGrab(g, 48, 32, 1.0f, 1.0f);  // drop old frames
  if (!camGrab(g, 48, 32, 1.0f, 1.0f)) { Serial.println("no picture: FAIL (check D0-D7, PCLK 13, VSYNC 6, HREF 7)"); return; }
  const char *ramp = " .:-=+*#%@";
  CamGain k; float R = 0, G = 0, B = 0;
  for (int y = 0; y < 32; y++) {
    for (int x = 0; x < 48; x++) {
      float r, gg, b; camRGB(g[y * 48 + x], k, r, gg, b); R += r; G += gg; B += b;
      int l = (int)((r + gg + b) / 3 / 25.6f); Serial.print(ramp[constrain(l, 0, 9)]); Serial.print(ramp[constrain(l, 0, 9)]);
    }
    Serial.println();
  }
  Serial.printf("average R %.0f G %.0f B %.0f  (hold red / green / blue paper in front: that colour must be highest)\n",
                R / 1536, G / 1536, B / 1536);
}

// ---- camera timing measurements with the pulse counter (PCNT): counts rising edges on a pin for ms milliseconds.
// Works next to the camera driver (the GPIO matrix lets two peripherals read one pin).
int64_t edges(int pin, int ms) {
  pcnt_unit_config_t uc = {}; uc.low_limit = -1; uc.high_limit = 30000; uc.flags.accum_count = 1;
  pcnt_unit_handle_t u = nullptr; pcnt_channel_handle_t ch = nullptr;
  if (pcnt_new_unit(&uc, &u) != ESP_OK) return -1;
  if (pin == CAM_PIN_VSYNC || pin == CAM_PIN_HREF) {            // slow lines: ignore spikes coupled in from PCLK / data
    pcnt_glitch_filter_config_t gf = {}; gf.max_glitch_ns = 1000;
    pcnt_unit_set_glitch_filter(u, &gf);
  }
  pcnt_chan_config_t cc = {}; cc.edge_gpio_num = pin; cc.level_gpio_num = -1;
  pcnt_new_channel(u, &cc, &ch);
  pcnt_channel_set_edge_action(ch, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_HOLD);
  pcnt_unit_add_watch_point(u, 30000);
  pcnt_unit_enable(u); pcnt_unit_clear_count(u); pcnt_unit_start(u);
  delay(ms);
  int c = 0; pcnt_unit_get_count(u, &c);
  pcnt_unit_stop(u); pcnt_unit_disable(u); pcnt_unit_remove_watch_point(u, 30000);
  pcnt_del_channel(ch); pcnt_del_unit(u);
  return c;
}

// Prints XCLK, PCLK, line and frame rates, lines per frame and PCLK per line; returns false if a timing line is dead.
bool timing(bool xclkToo) {
  double pclk = edges(CAM_PIN_PCLK, 100) * 10.0;
  double lines = edges(CAM_PIN_HREF, 200) * 5.0;
  double frames = (double)edges(CAM_PIN_VSYNC, 1500) / 1.5;
  double xclk = xclkToo ? edges(CAM_PIN_XCLK, 100) * 10.0 : -1;   // last: reading the XCLK pin may stop its output
  if (xclkToo) Serial.printf("  XCLK  GPIO%-2d %8.2f MHz   (should be 10.00)\n", CAM_PIN_XCLK, xclk / 1e6);
  Serial.printf("  PCLK  GPIO%-2d %8.2f MHz   %s\n", CAM_PIN_PCLK, pclk / 1e6, pclk > 1e5 ? "OK" : "DEAD");
  Serial.printf("  HREF  GPIO%-2d %8.0f lines/s %s\n", CAM_PIN_HREF, lines, lines > 100 ? "OK" : "DEAD");
  Serial.printf("  VSYNC GPIO%-2d %8.1f frames/s %s\n", CAM_PIN_VSYNC, frames, frames > 0.4 ? "OK" : "DEAD");
  if (frames > 0.4 && lines > 100 && pclk > 1e5)
    Serial.printf("  -> %.0f lines per frame, %.0f PCLK per line\n", lines / frames, pclk / lines);
  return frames > 0.4 && lines > 100 && pclk > 1e5;
}

// ---- s: camera signal check (before c: press RST first). Runs XCLK at 10 MHz itself.
void signalCheck() {
  if (camOn) { Serial.println("signal check: press RST first (the camera driver already owns the pins), then s"); return; }
  if (!ledcAttach(CAM_PIN_XCLK, 10000000, 1)) { Serial.println("could not start XCLK"); return; }
  ledcWrite(CAM_PIN_XCLK, 1);                                    // 10 MHz square wave
  delay(500);                                                    // camera wakes up and streams (default: VGA)
  Serial.println("signal check. Point the camera at a lit, busy scene.");
  bool ok = timing(true);
  Serial.println("  (before c the camera runs its power-on default: the rates only need to be non-zero here)");
  // data lines: count changes by polling for 0.2 s, compare with the median
  const int dp[8] = {CAM_PIN_D0, CAM_PIN_D1, CAM_PIN_D2, CAM_PIN_D3, CAM_PIN_D4, CAM_PIN_D5, CAM_PIN_D6, CAM_PIN_D7};
  for (int i = 0; i < 8; i++) pinMode(dp[i], INPUT);
  uint32_t cnt[8] = {0}, prev = REG_READ(GPIO_IN_REG), t0 = micros();
  for (uint32_t n = 0;; n++) {
    uint32_t now = REG_READ(GPIO_IN_REG), chg = now ^ prev; prev = now;
    if (chg) for (int i = 0; i < 8; i++) if (chg & (1UL << dp[i])) cnt[i]++;
    if ((n & 1023) == 0 && micros() - t0 > 200000) break;
  }
  uint32_t srt[8]; memcpy(srt, cnt, sizeof(srt)); std::sort(srt, srt + 8); uint32_t med = (srt[3] + srt[4]) / 2;
  for (int i = 0; i < 8; i++) {
    bool weak = cnt[i] < med / 10 || cnt[i] < 20;
    ok &= !weak;
    Serial.printf("  D%d    GPIO%-2d %8lu changes  %s\n", i, dp[i], (unsigned long)cnt[i], weak ? "WEAK / DEAD (far fewer than the others)" : "OK");
  }
  ledcDetach(CAM_PIN_XCLK);
  Serial.println(ok ? "all lines OK. Press RST, then c." : "fix the lines marked DEAD / WEAK (right GPIO? loose? replace the wire), then RST and s again.");
}

extern "C" int SCCB_Write(uint8_t slv_addr, uint8_t reg, uint8_t data);     // from the esp32-camera library
// NOTE: reading registers back (SCCB_Read) returns garbage (0xA1) on our OV7670, so everything here only WRITES.

// Exact lines per frame: count HREF pulses between two VSYNC edges (polling, both are slow enough)
int linesExact() {
  const uint32_t vm = 1UL << CAM_PIN_VSYNC, hm = 1UL << CAM_PIN_HREF;
  uint32_t p = REG_READ(GPIO_IN_REG), t0 = millis();
  bool started = false; int n = 0;
  while (millis() - t0 < 1500) {
    uint32_t q = REG_READ(GPIO_IN_REG);
    if ((q & vm) && !(p & vm)) { if (started) return n; started = true; n = 0; }
    if (started && (q & hm) && !(p & hm)) n++;
    p = q;
  }
  return -1;
}

void writeWindow(uint8_t ad, int st, int sp) {
  SCCB_Write(ad, 0x19, st >> 2); SCCB_Write(ad, 0x1A, sp >> 2); SCCB_Write(ad, 0x03, ((sp & 3) << 2) | (st & 3));
}


// PCLK edges counted only while HREF is high = bytes in the lines (PCNT edge + level input)
int64_t edgesWhileHigh(int edgePin, int levelPin, int ms) {
  pcnt_unit_config_t uc = {}; uc.low_limit = -1; uc.high_limit = 30000; uc.flags.accum_count = 1;
  pcnt_unit_handle_t u = nullptr; pcnt_channel_handle_t ch = nullptr;
  if (pcnt_new_unit(&uc, &u) != ESP_OK) return -1;
  pcnt_chan_config_t cc = {}; cc.edge_gpio_num = edgePin; cc.level_gpio_num = levelPin;
  pcnt_new_channel(u, &cc, &ch);
  pcnt_channel_set_edge_action(ch, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_HOLD);
  pcnt_channel_set_level_action(ch, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_HOLD);   // count only while HREF high
  pcnt_unit_add_watch_point(u, 30000);
  pcnt_unit_enable(u); pcnt_unit_clear_count(u); pcnt_unit_start(u);
  delay(ms);
  int c = 0; pcnt_unit_get_count(u, &c);
  pcnt_unit_stop(u); pcnt_unit_disable(u); pcnt_unit_remove_watch_point(u, 30000);
  pcnt_del_channel(ch); pcnt_del_unit(u);
  return c;
}

int linesMedian() { int a = linesExact(), b = linesExact(), c = linesExact(); return std::max(std::min(a, b), std::min(std::max(a, b), c)); }

bool framesAccepted() {                                         // the driver only hands out frames of exactly 38400 bytes
  for (int k = 0; k < 2; k++) { camera_fb_t *fb = esp_camera_fb_get(); if (fb) { esp_camera_fb_return(fb); return true; } }
  return false;
}

// ---- f: frame-rate speed 1 -> 2 -> 3 -> 1 (after c). Prints rate, lines, bytes per line, accepted?, picture.
int speedNow = CAM_SPEED;
void speedStep() {
  if (!camOn) { Serial.println("press c first, then f"); return; }
  speedNow = speedNow % 3 + 1;
  uint8_t ad = esp_camera_sensor_get()->slv_addr;
  esp_log_level_set("cam_hal", ESP_LOG_NONE);
  camSpeed(ad, speedNow); delay(600);
  double f = (double)edges(CAM_PIN_VSYNC, 1000);
  int L = linesMedian();
  double lines1s = (double)edges(CAM_PIN_HREF, 1000), bytes1s = (double)edgesWhileHigh(CAM_PIN_PCLK, CAM_PIN_HREF, 1000);
  bool acc = framesAccepted();
  esp_log_level_set("cam_hal", ESP_LOG_ERROR);
  Serial.printf("speed %d: %.0f frames/s, %d lines, %.0f bytes per line, frames %s\n", speedNow, f, L,
                lines1s > 0 ? bytes1s / lines1s : 0, acc ? "ACCEPTED" : "NOT accepted");
  if (acc) camera();                                           // text picture: look for noise / stripes
  Serial.printf("good if: frames accepted, 122 lines, 320 bytes, clean picture. Set CAM_SPEED %d in cam_ov7670.h to keep it.\n", speedNow);
}

// ---- d: diagnose + fix (after c). The S3 capture copies a frame in 5 blocks of 24 lines; with fewer than 120 lines
// the last block never fills and every frame is dropped as 30720 bytes. So the camera must send a little MORE than
// 120 lines (121..130): the extra bottom lines are ignored and the frame is accepted.
void diagFix() {
  if (!camOn) { Serial.println("press c first, then d"); return; }
  esp_log_level_set("cam_hal", ESP_LOG_NONE);
  uint8_t ad = esp_camera_sensor_get()->slv_addr;
  double f = (double)edges(CAM_PIN_VSYNC, 1000);
  int L = linesMedian();
  double lines1s = (double)edges(CAM_PIN_HREF, 1000);
  double bytes1s = (double)edgesWhileHigh(CAM_PIN_PCLK, CAM_PIN_HREF, 1000);
  double bpl = lines1s > 0 ? bytes1s / lines1s : 0;
  Serial.printf("now: %.0f frames/s, %d lines per frame, %.0f bytes per line  (needed: >= 120 lines, 320 bytes)\n", f, L, bpl);
  if (f < 6) Serial.println("  frames/s is low: our camSetup() settings may not have been applied");
  if (bpl > 0 && (bpl < 310 || bpl > 330)) Serial.println("  line width is wrong too: send this output to Claude");
  int okY = -1, okSp = -1, okL = 0;
  const int stops[] = {490, 498, 506};
  for (int sp : stops) {
    writeWindow(ad, 10, sp);
    for (int ysc = 0x35; ysc <= 0x4A && okY < 0; ysc++) {
      SCCB_Write(ad, 0x71, ysc); delay(200);
      int n = linesMedian();
      bool acc = n >= 121 && n <= 130 && framesAccepted();
      Serial.printf("  rows 10..%d, vertical scale 0x%02X: %d lines%s\n", sp, ysc, n, acc ? "  -> frames ACCEPTED" : "");
      if (acc) { okY = ysc; okSp = sp; okL = n; }
      if (n > 135) break;                                        // only gets bigger from here
    }
    if (okY >= 0) break;
  }
  esp_log_level_set("cam_hal", ESP_LOG_ERROR);
  if (okY < 0) { Serial.println("no setting gave accepted frames  FAIL - send this whole output to Claude"); return; }
  Serial.printf("PASS: %d lines per frame, frames accepted. Now press c for the picture.\n", okL);
  Serial.printf("values: SCALING_YSC 0x%02X  rows 10..%d  (send these to Claude)\n", okY, okSp);
}


// ---- r: after c: timing while the driver runs, plus the camera registers the driver wrote
void regCheck() {
  if (!camOn) { Serial.println("press c first (r checks the camera after the driver started it)"); return; }
  Serial.println("timing in picture mode (needed for 160 x 120 RGB565: 120 lines per frame):");
  timing(false);
  Serial.printf("  exact lines in one frame: %d\n", linesExact());
}


void servo(int deg) { ledcWrite(TILT_PIN, (500 + deg * 2000 / 180) * 16383UL / 20000UL); }
void tilt() {
  int seq[] = {90, 75, 60, 75, 90};                    // v4.6: the tilt servo is limited to 60..90 deg
  for (int d : seq) { Serial.printf("tilt %d deg%s\n", d, d == 90 ? " (maze view)" : d == 60 ? " (camera fully up)" : ""); servo(d); delay(800); }
  Serial.println("tilt done: smooth both ways, no buzz at 90, 60 = camera tilted UP, wires never pull");
}

void loopback() {
  while (Link.available()) Link.read();
  uint32_t ok = 0, t0 = millis();
  for (int i = 0; i < 2000; i++) {
    Link.write((uint8_t)(i * 7));
    uint32_t t = micros();
    while (!Link.available() && micros() - t < 2000) {}
    if (Link.available() && Link.read() == (uint8_t)(i * 7)) ok++;
  }
  Serial.printf("loopback: %lu of 2000 bytes back in %lu ms  %s\n", (unsigned long)ok, (unsigned long)(millis() - t0),
                ok == 2000 ? "PASS" : "FAIL (jumper GPIO42 -> GPIO41?)");
}

// ---- m: S5 link test with Mega 1 running mega_body (10 s). Mega -> S3: decodes telemetry (50 / s, checksums,
// lost frames, keys, encoders, battery). S3 -> Mega: sends Command frames 20 / s (wheels 0, servos 90 = the Mega's
// own start values) that blink the Mega's blue LED, and writes "S3 LINK OK" on the OLED.
void sendFrame(uint8_t type, const void *p, uint8_t n) {
  uint8_t h[4] = {0xA5, 0x5A, type, n}, sum = type + n;
  for (uint8_t i = 0; i < n; i++) sum += ((const uint8_t *)p)[i];
  Link.write(h, 4); Link.write((const uint8_t *)p, n); Link.write(sum);
}

void listenMega() {
  while (Link.available()) Link.read();
  TextMsg tm; memset(&tm, ' ', sizeof(tm));
  memcpy(tm.line[0], "S3 LINK OK", 10); memcpy(tm.line[1], "S5 link test", 12);
  sendFrame(PKT_TEXT, &tm, sizeof(tm));
  Serial.println("S5 link test, 10 s: press K1..K4 and turn a wheel by hand now. Watch the Mega's blue LED.");
  uint8_t st = 0, type = 0, len = 0, pos = 0, buf[128];
  uint32_t t0 = millis(), lastSec = t0, lastCmd = 0, good = 0, bad = 0, lost = 0, goodSec = 0, sent = 0;
  int lastSeq = -1; uint8_t keysSeen = 0; bool encInit = false, encMoved = false; int32_t e0L = 0, e0R = 0;
  Telemetry t = {};
  while (millis() - t0 < 10000) {
    while (Link.available()) {
      uint8_t c = Link.read();
      switch (st) {
        case 0: if (c == 0xA5) st = 1; break;
        case 1: st = (c == 0x5A) ? 2 : 0; break;
        case 2: type = c; st = 3; break;
        case 3: len = c; pos = 0; st = (len <= sizeof(buf)) ? (len ? 4 : 5) : 0; break;
        case 4: buf[pos++] = c; if (pos >= len) st = 5; break;
        case 5: {
          uint8_t sum = type + len; for (uint8_t i = 0; i < len; i++) sum += buf[i];
          if (sum != c) bad++;
          else if (type == PKT_TELEMETRY && len == sizeof(Telemetry)) {
            memcpy(&t, buf, sizeof(t)); good++; goodSec++;
            if (lastSeq >= 0) lost += (uint8_t)(t.seq - lastSeq - 1);
            lastSeq = t.seq; keysSeen |= t.keys;
            if (!encInit) { e0L = t.encL; e0R = t.encR; encInit = true; }
            else if (abs(t.encL - e0L) > 20 || abs(t.encR - e0R) > 20) encMoved = true;
          }
          st = 0;
        } break;
      }
    }
    uint32_t now = millis();
    if (now - lastCmd >= 50) {                                 // 20 commands / s: blue LED toggles every 0.5 s
      lastCmd = now;
      Command cm = {0, 0, 90, 90, (uint8_t)(((now - t0) / 500) % 2 ? OUT_LED_BLUE : 0), 0};
      sendFrame(PKT_COMMAND, &cm, sizeof(cm)); sent++;
    }
    if (now - lastSec >= 1000) {
      lastSec = now;
      Serial.printf("  %2lu s: %2lu msg/s  bad %lu  lost %lu | battery %u mV  keys K1-K4 %c%c%c%c  enc L %ld R %ld  gyro %s  ToF %s\n",
                    (unsigned long)((now - t0) / 1000), (unsigned long)goodSec, (unsigned long)bad, (unsigned long)lost,
                    t.vbat_mv, (t.keys & 1) ? '1' : '-', (t.keys & 2) ? '2' : '-', (t.keys & 4) ? '3' : '-', (t.keys & 8) ? '4' : '-',
                    (long)t.encL, (long)t.encR, (t.flags & FLAG_GYRO_OK) ? "ok" : "--", (t.flags & FLAG_TOF_OK) ? "all ok" : "--");
      goodSec = 0;
    }
  }
  Command off = {0, 0, 90, 90, 0, 0}; sendFrame(PKT_COMMAND, &off, sizeof(off));
  bool rxOk = good >= 450 && bad == 0 && lost <= 2;
  Serial.printf("Mega -> S3: %lu messages in 10 s (expect ~500), %lu bad, %lu lost  %s\n", (unsigned long)good,
                (unsigned long)bad, (unsigned long)lost,
                rxOk ? "PASS" : (good ? "FAIL (bad/lost: check the 1k8/3k3 divider and GND)" : "FAIL (nothing: Mega TX2 D16 -> 1k8 -> GPIO41, mega_body running?)"));
  Serial.printf("keys seen: K1 %s  K2 %s  K3 %s  K4 %s   wheel turned: %s\n", (keysSeen & 1) ? "yes" : "no", (keysSeen & 2) ? "yes" : "no",
                (keysSeen & 4) ? "yes" : "no", (keysSeen & 8) ? "yes" : "no", encMoved ? "yes" : "no");
  Serial.printf("S3 -> Mega: %lu commands sent. PASS if the Mega's blue LED blinked (and the OLED shows S3 LINK OK).\n"
                "  No blink: GPIO42 -> Mega RX2 (D17), common GND.\n", (unsigned long)sent);
}

void help() { Serial.println("keys: i info  p PSRAM  c camera  s camera signals (after RST)  r camera timing (after c)  f camera speed (after c)  d camera diagnose+fix (after c)  t tilt servo  l loopback (jumper 42->41)  m link test with Mega (S5)  ? help"); }

void setup() {
  Serial.begin(115200);
  Serial.setDebugOutput(true);                       // camera driver error messages appear in the monitor
  esp_log_level_set("*", ESP_LOG_ERROR);
  uint32_t t = millis(); while (!Serial && millis() - t < 3000) {}
  Link.begin(LINK_BAUD, SERIAL_8N1, LINK_RX_PIN, LINK_TX_PIN);
  ledcAttach(TILT_PIN, 50, 14); servo(90);
  Serial.println("\n=== GuardianBot ESP32-S3 self-test ===");
  info(); help();
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'i') info(); else if (c == 'p') psramTest(); else if (c == 'c') camera(); else if (c == 's') signalCheck(); else if (c == 'r') regCheck(); else if (c == 'd') diagFix(); else if (c == 'f') speedStep(); else if (c == 't') tilt();
  else if (c == 'l') loopback(); else if (c == 'm') listenMega(); else if (c == '?') help();
}
