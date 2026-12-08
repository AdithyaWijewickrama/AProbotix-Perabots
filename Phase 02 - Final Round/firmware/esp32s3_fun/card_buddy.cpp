// =============================================================================
// GuardianBot v4.6 - "Card Buddy" (FUN / TEST sketch for the ESP32-S3 brain board, NOT for competition: Wi-Fi on)
//
// Hold up a coloured card (blue, green or red) in front of the robot:
//   - the camera tilts up / down to keep the card in the middle of the picture (servo 60..90 deg only)
//   - with "wheels" on, the robot turns slowly ON THE SPOT to face the card (max 0.4 rad/s, never drives forward)
//   - card centred for 0.8 s -> a little dance: beep tune, green LED, camera nods, tiny +-5 deg wiggle
//   - card gone for 1.5 s -> it stops, blinks the blue LED and slowly looks up and down
// Safety: wheels OFF at power-up (camera, beeps and LEDs only); a gyro "kick" (> 1.5 rad/s) stops the wheels for 1.5 s,
// 3 kicks switch the wheels off; play stops by itself after 3 minutes; Mega link loss -> the Mega brakes.
//
// Keys (Mega keypad): K1 start / stop   K2 next colour   K3 wheels on / off   K4 stop
// Web page: http://guardianbot-brain.local (home Wi-Fi) or http://192.168.4.1 (its own network GuardianBot-brain)
// Uses the brain's headers from ../esp32s3_brain (protocol.h, config.h, cam_ov7670.h). Reads the brain's
// calibration (prefs "gb": lens, claw angles) but never writes it. Camera colours are used raw (gain 1, see setup()).
// =============================================================================
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoOTA.h>
#include <math.h>
#include <string.h>
#include "../esp32s3_brain/protocol.h"
#include "../esp32s3_brain/config.h"
#include "../esp32s3_brain/cam_ov7670.h"
#if __has_include("../esp32s3_brain/wifi_secrets.h")
#include "../esp32s3_brain/wifi_secrets.h"      // home Wi-Fi (git-ignored), see wifi_secrets.example.h
#endif

// ---------------------------------------------------------------- fun limits (keep it slow and small)
static const float W_MAX = 0.40f;          // rad/s top spin while following (task limit ~0.5)
static const float W_MIN = 0.20f;          // rad/s: slower than this the wheels may not move at all
static const float W_ACC = 1.0f;           // rad/s^2 spin-up / slow-down (gentle: turns kicked on 9 Dec)
static const float W_KP = 1.5f;            // rad/s per rad of heading error
static const float AIM_TOL = 0.06f;        // rad (3.4 deg): close enough, wheels stop
static const float KICK_GZ = 1.5f;         // rad/s: faster than this = a kick -> wheels stop
static const float WIGGLE_W = 0.30f;       // rad/s peak of the dance wiggle (+-4.4 deg)
static const float WIGGLE_T = 1.6f;        // s per wiggle (two wiggles)
static const uint32_t PLAY_MAX_MS = 180000;   // play stops by itself after 3 minutes
static const int MIN_PIX = 40;             // matching grid pixels (of 96 x 64) needed to "see" the card
// 9 Dec 2026: 96 x 64 grid (was the brain's 48 x 32: too coarse on the web page). The camera frame is 160 x 120.
#define GW 96
#define GH 64
static const float TILT_START = 80.0f;     // deg (90 = maze view looking at the floor, 60 = camera up)

// ---------------------------------------------------------------- state
HardwareSerial Link(2);
Preferences prefs;
WebServer web(80);
Telemetry tele;
Command out = {0, 0, GRIP_CLOSED, LIFT_DOWN, 0, 0};
CamGain camGain;
bool homeWifi = false;
uint32_t lastTeleMs = 0;

enum { ST_IDLE = 0, ST_SETTLE, ST_PLAY, ST_REMOTE };
int state = ST_IDLE;
uint32_t stateMs = 0, playMs = 0;
static const char *ST_NAME[] = {"IDLE", "KEEP STILL", "PLAY", "REMOTE"};
enum { C_BLUE = 0, C_GREEN, C_RED, C_N };
static const char *COL_NAME[] = {"BLUE", "GREEN", "RED"};
int target = C_BLUE;
float ratio = 1.35f;                        // the card colour must be this many times stronger than the other two
bool wheelsOn = false;
int kicks = 0;
uint32_t kickPauseUntil = 0;

float yaw = 0;                              // rad, CCW +, from the Mega gyro
float wCmd = 0;                             // rad/s, after the W_ACC slew
float tiltDeg = TILT_START;
float tiltSent = -1;
uint32_t outBase = 0, outSong = 0;          // OUT_* bits: steady part + the tune
volatile bool reqStart = false, reqStop = false, reqWheels = false;
volatile int reqCol = -1;
// remote mode (9 Dec 2026): a PC script reads /api/sens and sends /api/rc. Limits are enforced HERE, not by the PC.
static const float RC_W_MAX = 0.50f;       // rad/s, on the spot only (no forward driving in remote mode)
static const float RC_W_ACC = 1.5f;        // rad/s^2
static const uint32_t RC_TIMEOUT_MS = 300; // no /api/rc for 0.3 s -> wheels stop
volatile bool reqRemote = false;
float rcW = 0;
uint32_t rcMs = 0;
uint8_t rcOut = 0;
char rcL1[22] = "REMOTE", rcL2[22] = "";

// seeing the card
int seenPix = 0;
float seenU = 0, seenV = 0;                 // centroid, grid pixels
float aimYaw = 0;                           // heading that faces the card (yaw at the frame + its angle)
float angDeg = 0;
uint32_t lastSeenMs = 0, centredSinceMs = 0, danceMs = 0, cooldownUntil = 0;
bool seen = false, lost = true, dancing = false;
int dances = 0;
uint32_t frames = 0;
float fps = 0;

// ---------------------------------------------------------------- log (serial + web)
static const int LOG_N = 20;
static char logBuf[LOG_N][100];
static int logHead = 0, logCount = 0;
void logf_(const char *fmt, ...) {
  char b[100];
  va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof(b), fmt, ap); va_end(ap);
  Serial.printf("[%7.1f] %s\n", millis() / 1000.0f, b);
  snprintf(logBuf[logHead], sizeof(logBuf[0]), "[%6.1f] %s", millis() / 1000.0f, b);
  logHead = (logHead + 1) % LOG_N;
  if (logCount < LOG_N) logCount++;
}
static inline float wrapA(float a) {
  while (a > (float)M_PI) a -= 2 * (float)M_PI;
  while (a < -(float)M_PI) a += 2 * (float)M_PI;
  return a;
}
static inline float clampf(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }

// ---------------------------------------------------------------- camera task (core 0): 96 x 64 grid, full lens width
static uint16_t camGrid[GW * GH];
static volatile bool camGridNew = false;
static portMUX_TYPE camMux = portMUX_INITIALIZER_UNLOCKED;
uint16_t img[GW * GH];                // last frame (main loop copy)
uint8_t mask[GW * GH];                // 1 = card colour
bool camOk = false;
void cameraTask(void *) {
  static uint16_t g[GW * GH];
  for (;;) {
    if (!camGrab(g, GW, GH, LENS_HFOV, LENS_HFOV)) { vTaskDelay(5); continue; }
    portENTER_CRITICAL(&camMux);
    memcpy(camGrid, g, sizeof(g));
    camGridNew = true;
    portEXIT_CRITICAL(&camMux);
  }
}

// ---------------------------------------------------------------- Mega link
bool readTelemetry(uint32_t timeoutMs) {
  static uint8_t buf[128];
  static uint8_t st = 0, type = 0, len = 0, pos = 0;
  uint32_t t0 = millis();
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
          if (s == b && type == PKT_TELEMETRY && len == sizeof(Telemetry)) { memcpy(&tele, buf, sizeof(tele)); return true; }
        } break;
      }
    }
    delay(0);
  }
  return false;
}
void sendPacket(uint8_t type, const void *p, uint8_t n) {
  uint8_t f[4 + 64 + 1];
  f[0] = 0xA5; f[1] = 0x5A; f[2] = type; f[3] = n;
  memcpy(f + 4, p, n);
  uint8_t s = type + n;
  for (uint8_t i = 0; i < n; i++) s += f[4 + i];
  f[4 + n] = s;
  Link.write(f, 5 + n);
}
void sendCommand() { sendPacket(PKT_COMMAND, &out, sizeof(Command)); }
void show(const char *l1, const char *l2) {          // OLED, 2 x 21 characters (sent only when it changes)
  static TextMsg last;
  TextMsg m;
  memset(&m, ' ', sizeof(m));
  memcpy(m.line[0], l1, strnlen(l1, 21));
  memcpy(m.line[1], l2, strnlen(l2, 21));
  if (!memcmp(&last, &m, sizeof(m))) return;
  last = m;
  sendPacket(PKT_TEXT, &m, sizeof(m));
}

// ---------------------------------------------------------------- tunes (buzzer + LEDs, played in the background)
struct Note { uint8_t bits; uint16_t ms; };
static const Note T_HELLO[] = {{OUT_BUZZER, 60}, {0, 60}, {OUT_BUZZER, 60}};
static const Note T_FOUND[] = {{OUT_BUZZER | OUT_LED_GREEN, 40}};
static const Note T_LOST[]  = {{OUT_BUZZER | OUT_LED_BLUE, 300}};
static const Note T_DANCE[] = {{OUT_BUZZER | OUT_LED_GREEN, 80}, {OUT_LED_BLUE, 80}, {OUT_BUZZER | OUT_LED_GREEN, 80},
                               {OUT_LED_BLUE, 80}, {OUT_BUZZER | OUT_LED_GREEN, 80}, {OUT_LED_BLUE, 240},
                               {OUT_BUZZER | OUT_LED_GREEN | OUT_LED_BLUE, 400}};
static const Note T_KICK[]  = {{OUT_BUZZER | OUT_LED_BLUE, 150}, {0, 100}, {OUT_BUZZER | OUT_LED_BLUE, 150}, {0, 100},
                               {OUT_BUZZER | OUT_LED_BLUE, 150}};
static const Note *song = nullptr;
static Note rcSong[96];                     // remote mode: a rhythm sent by the PC (/api/song), active buzzer = one pitch
bool rcChomp = false;                       // claw chomps with the notes (lift stays down)
uint8_t gripOpenCal = 35;                   // calibrated GRIP_OPEN (prefs "grip"[0]); chomp opens to half of it
static int songN = 0, songI = 0;
static uint32_t songT = 0;
#define PLAY(t) do { song = t; songN = sizeof(t) / sizeof(Note); songI = 0; songT = millis(); } while (0)
void songTick() {
  outSong = 0;
  if (!song) return;
  while (songI < songN && millis() - songT >= song[songI].ms) { songT += song[songI].ms; songI++; }
  if (songI >= songN) { song = nullptr; return; }
  outSong = song[songI].bits;
}

// ---------------------------------------------------------------- tilt servo (S3 GPIO21), always 60..90 deg
void tiltWrite(float deg) {
  deg = clampf(deg, TILT_MIN_DEG, TILT_MAX_DEG);
  if (fabsf(deg - tiltSent) < 0.25f) return;
  tiltSent = deg;
  uint32_t us = 500 + (uint32_t)(deg / 180.0f * 2000.0f);
  ledcWrite(TILT_PIN, us * 16383UL / 20000UL);       // 50 Hz, 14-bit
}

// ---------------------------------------------------------------- web page
void webPoll();
static const char PAGE[] PROGMEM = R"HTML(<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Card Buddy</title>
<style>
body{margin:0;font:15px system-ui,sans-serif;background:#16181c;color:#e8e8e8}
header{padding:10px 14px;background:#1f2228;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
h1{font-size:18px;margin:0}.pill{border:1px solid #555;border-radius:12px;padding:2px 10px;font-size:13px}
main{padding:12px 14px;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.card{background:#1f2228;border-radius:8px;padding:10px 12px}
canvas{width:100%;max-width:480px;image-rendering:pixelated;background:#000;border-radius:6px}
button{font:inherit;padding:8px 14px;border-radius:6px;border:1px solid #555;background:#2a2e36;color:#eee;cursor:pointer;margin:3px 3px 3px 0}
button.on{background:#2a78d6;border-color:#2a78d6}#stop{background:#d33;border-color:#d33;font-weight:700}
#go{background:#2e9d57;border-color:#2e9d57;font-weight:700}
table{border-collapse:collapse}td{padding:2px 10px 2px 0}td:first-child{color:#aab}
pre{font-size:12px;max-height:220px;overflow:auto;margin:0;white-space:pre-wrap}
small{color:#99a}
</style></head><body>
<header><h1>Card Buddy</h1><span class="pill" id="st">-</span><span class="pill" id="lk">link</span>
<span class="pill" id="vb">-</span></header>
<main>
<div class="card"><canvas id="cv" width="96" height="64"></canvas><br>
<label><input type="checkbox" id="mk" checked> show what it sees as the card</label></div>
<div class="card">
<button id="go">Start</button><button id="stop">STOP</button><br>
Card colour: <button data-c="0">blue</button><button data-c="1">green</button><button data-c="2">red</button><br>
<button id="wh">wheels: off</button> <small>turn on only after a test with the wheels in the air</small><br>
Pickiness <input type="range" id="ra" min="1.1" max="2.2" step="0.05"> <span id="rav"></span>
<small>(lower = sees more, higher = fewer false hits)</small>
<table id="tb"></table></div>
<div class="card"><pre id="log"></pre></div>
</main>
<script>
const $=s=>document.querySelector(s),api=u=>fetch(u,{cache:"no-store"});
let S={},raBusy=0;
$("#go").onclick=()=>api("api/cmd?start=1");$("#stop").onclick=()=>api("api/cmd?stop=1");
$("#wh").onclick=()=>api("api/cmd?wheels="+(S.wheels?0:1));
document.querySelectorAll("[data-c]").forEach(b=>b.onclick=()=>api("api/cmd?col="+b.dataset.c));
$("#ra").oninput=()=>{raBusy=Date.now();$("#rav").textContent=(+$("#ra").value).toFixed(2);api("api/cmd?ratio="+$("#ra").value)};
document.addEventListener("keydown",e=>{if(e.code==="Space"){e.preventDefault();api("api/cmd?stop=1")}});
const cv=$("#cv"),cx=cv.getContext("2d"),id=cx.createImageData(96,64);
async function img(){
 try{const b=new Uint8Array(await (await api("api/img")).arrayBuffer());
 if(b.length>=96*64*3){const g=S.gain||[1,1,1];
  for(let i=0;i<96*64;i++){const v=b[2*i]|b[2*i+1]<<8;let r=(v>>11&31)*255/31*g[0],gg=(v>>5&63)*255/63*g[1],bl=(v&31)*255/31*g[2];
   if($("#mk").checked&&b[12288+i]){r=255;gg=0;bl=255}
   id.data.set([Math.min(255,r),Math.min(255,gg),Math.min(255,bl),255],4*i)}
  cx.putImageData(id,0,0);
  cx.strokeStyle="rgba(255,255,255,.35)";cx.lineWidth=.6;cx.beginPath();cx.moveTo(48,0);cx.lineTo(48,64);cx.moveTo(0,32);cx.lineTo(96,32);cx.stroke();
  if(S.seen){cx.strokeStyle="#ff0";cx.lineWidth=1;cx.beginPath();cx.arc(S.u+.5,S.v+.5,5,0,7);cx.stroke()}}}catch(e){}
 setTimeout(img,250)}
async function poll(){
 try{S=await (await api("api/s")).json();
 $("#st").textContent=S.state+(S.dancing?" - DANCE!":S.seen?" - sees "+S.col:" - looking for "+S.col);
 $("#lk").textContent=S.link?"Mega ok":"NO MEGA";$("#lk").style.color=S.link?"#5fd38d":"#f77";
 $("#vb").textContent=(S.vbat/1000).toFixed(2)+" V";
 $("#wh").textContent="wheels: "+(S.wheels?"ON":"off");$("#wh").className=S.wheels?"on":"";
 document.querySelectorAll("[data-c]").forEach(b=>b.className=(+b.dataset.c===S.ci)?"on":"");
 if(Date.now()-raBusy>2000){$("#ra").value=S.ratio;$("#rav").textContent=S.ratio.toFixed(2)}
 $("#tb").innerHTML=[["card pixels",S.pix],["card angle",S.ang.toFixed(1)+" deg"],["spin asked",S.w.toFixed(2)+" rad/s"],
  ["gyro",S.gz.toFixed(2)+" rad/s"],["heading",S.yaw.toFixed(0)+" deg"],["camera tilt",S.tilt.toFixed(1)+" deg"],
  ["dances",S.dances],["kicks",S.kicks],["camera",S.fps.toFixed(1)+" frames/s"]].map(r=>"<tr><td>"+r[0]+"</td><td>"+r[1]+"</td></tr>").join("");
 $("#log").textContent=S.log.join("\n");}catch(e){}
 setTimeout(poll,300)}
poll();img();
</script></body></html>)HTML";

void webStatus() {
  String s;
  s.reserve(3000);
  char b[600];
  snprintf(b, sizeof(b),
           "{\"state\":\"%s\",\"col\":\"%s\",\"ci\":%d,\"wheels\":%d,\"seen\":%d,\"dancing\":%d,\"pix\":%d,\"u\":%.1f,\"v\":%.1f,"
           "\"ang\":%.1f,\"w\":%.2f,\"gz\":%.2f,\"yaw\":%.0f,\"tilt\":%.1f,\"dances\":%d,\"kicks\":%d,\"fps\":%.1f,\"ratio\":%.2f,"
           "\"vbat\":%u,\"link\":%d,\"gain\":[%.2f,%.2f,%.2f],\"log\":[",
           ST_NAME[state], COL_NAME[target], target, wheelsOn, seen, dancing, seenPix, seenU, seenV, angDeg, wCmd, tele.gz,
           yaw * 57.2958f, tiltDeg, dances, kicks, fps, ratio, tele.vbat_mv, (millis() - lastTeleMs < 400) ? 1 : 0,
           camGain.r, camGain.g, camGain.b);
  s += b;
  for (int i = 0; i < logCount; i++) {
    const char *l = logBuf[(logHead - logCount + i + LOG_N) % LOG_N];
    s += i ? ",\"" : "\"";
    for (const char *p = l; *p; p++) { if (*p == '"' || *p == '\\') s += '\\'; s += (*p >= 32 ? *p : ' '); }
    s += "\"";
  }
  s += "]}";
  web.send(200, "application/json", s);
}
void webImg() {
  static uint8_t buf[GW * GH * 3];
  memcpy(buf, img, GW * GH * 2);              // RGB565, little endian
  memcpy(buf + GW * GH * 2, mask, GW * GH);
  web.send_P(200, "application/octet-stream", (const char *)buf, sizeof(buf));
}
void webCmd() {
  if (web.hasArg("start")) reqStart = true;
  if (web.hasArg("stop")) reqStop = true;
  if (web.hasArg("wheels")) { bool on = web.arg("wheels").toInt() != 0; if (on != wheelsOn) reqWheels = true; }
  if (web.hasArg("col")) { int c = web.arg("col").toInt(); if (c >= 0 && c < C_N) reqCol = c; }
  if (web.hasArg("ratio")) ratio = clampf(web.arg("ratio").toFloat(), 1.1f, 2.2f);
  web.send(200, "text/plain", "ok");
}
// remote mode: sensor streams out, commands in
void webSens() {
  char b[900];
  int n = snprintf(b, sizeof(b),
    "{\"state\":\"%s\",\"ms\":%lu,\"yaw\":%.1f,\"gz\":%.3f,\"tof\":[%u,%u,%u,%u,%u,%u,%u,%u],\"us\":%u,"
    "\"enc\":[%ld,%ld],\"ma\":[%u,%u],\"line\":[%u,%u,%u,%u,%u,%u,%u,%u],\"tcs\":[%u,%u,%u,%u],\"keys\":%u,"
    "\"vbat\":%u,\"link\":%d,\"tilt\":%.1f,\"w\":%.2f,\"kicks\":%d,\"cam\":{\"col\":\"%s\",\"seen\":%d,\"pix\":%d,"
    "\"u\":%.1f,\"v\":%.1f,\"ang\":%.1f,\"fps\":%.1f},\"song\":%d}",
    ST_NAME[state], (unsigned long)millis(), tele.yaw * 57.2958f, tele.gz, tele.tof[0], tele.tof[1], tele.tof[2], tele.tof[3],
    tele.tof[4], tele.tof[5], tele.tof[6], tele.tof[7], tele.us[0], (long)tele.encL, (long)tele.encR, tele.diag[1], tele.diag[2],
    tele.line[0], tele.line[1], tele.line[2], tele.line[3], tele.line[4], tele.line[5], tele.line[6], tele.line[7],
    tele.tcsFloor[0], tele.tcsFloor[1], tele.tcsFloor[2], tele.tcsFloor[3], tele.keys, tele.vbat_mv,
    (millis() - lastTeleMs < 400) ? 1 : 0, tiltDeg, wCmd, kicks, COL_NAME[target], seen, seenPix, seenU, seenV, angDeg, fps, song ? 1 : 0);
  web.send(200, "application/json", String(b).substring(0, n));
}
void webSong() {                                    // /api/song?n=on,off,on,off,... (ms)&chomp=1 (remote mode only)
  if (state == ST_REMOTE && web.hasArg("n")) {
    String a = web.arg("n");
    int k = 0, pos = 0;
    while (k < 96 && pos < (int)a.length()) {
      int c = a.indexOf(',', pos); if (c < 0) c = a.length();
      int ms = constrain(a.substring(pos, c).toInt(), 20, 3000);
      bool on = (k % 2) == 0;
      rcSong[k].bits = on ? (OUT_BUZZER | ((k / 2) % 2 ? OUT_LED_BLUE : OUT_LED_GREEN)) : 0;
      rcSong[k].ms = ms;
      k++; pos = c + 1;
    }
    rcChomp = web.hasArg("chomp") && web.arg("chomp").toInt();
    song = rcSong; songN = k; songI = 0; songT = millis();
    rcMs = millis();
  }
  webSens();
}
void webRemote() {                                  // /api/remote?on=1|0
  if (web.hasArg("on")) { if (web.arg("on").toInt()) reqRemote = true; else reqStop = true; }
  web.send(200, "text/plain", "ok");
}
void webRc() {                                      // /api/rc?w=rad/s&tilt=deg&out=bits&l1=..&l2=.. (only in remote mode)
  if (state == ST_REMOTE) {
    if (web.hasArg("w")) rcW = clampf(web.arg("w").toFloat(), -RC_W_MAX, RC_W_MAX);
    if (web.hasArg("tilt")) tiltDeg = clampf(web.arg("tilt").toFloat(), TILT_MIN_DEG, TILT_MAX_DEG);
    if (web.hasArg("out")) rcOut = web.arg("out").toInt() & (OUT_LED_BLUE | OUT_LED_GREEN | OUT_BUZZER);
    if (web.hasArg("l1")) strlcpy(rcL1, web.arg("l1").c_str(), sizeof(rcL1));
    if (web.hasArg("l2")) strlcpy(rcL2, web.arg("l2").c_str(), sizeof(rcL2));
    rcMs = millis();
  }
  webSens();
}
void webBegin() {
#ifdef HOME_WIFI_SSID
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("guardianbot-brain");
  WiFi.begin(HOME_WIFI_SSID, HOME_WIFI_PASS);
  show("CARD BUDDY", "joining Wi-Fi");
  for (uint32_t t0 = millis(); WiFi.status() != WL_CONNECTED && millis() - t0 < 10000;) {
    out.vL = out.vR = 0; out.ctl = 0; sendCommand(); delay(20);   // keep the Mega link alive (it brakes on link loss)
  }
  homeWifi = WiFi.status() == WL_CONNECTED;
  if (homeWifi) WiFi.setSleep(false);
  else { WiFi.disconnect(true); logf_("home Wi-Fi not found in 10 s - own network GuardianBot-brain"); }
#endif
  if (!homeWifi) { WiFi.mode(WIFI_AP); WiFi.softAP("GuardianBot-brain", "aprobotix26"); }
  web.on("/", []() { web.send_P(200, "text/html", PAGE); });
  web.on("/api/s", webStatus);
  web.on("/api/img", webImg);
  web.on("/api/cmd", webCmd);
  web.on("/api/sens", webSens);
  web.on("/api/remote", webRemote);
  web.on("/api/rc", webRc);
  web.on("/api/song", webSong);
  web.begin();
  ArduinoOTA.setHostname("guardianbot-brain");     // same name + password as the brain web build: one env uploads both
  ArduinoOTA.setPassword("aprobotix26");
  ArduinoOTA.onStart([]() {
    out.vL = out.vR = 0; out.ctl = 0; out.out = 0;
    for (int i = 0; i < 5; i++) { sendCommand(); delay(20); }
    show("OTA UPDATE", "do not switch off");
  });
  ArduinoOTA.begin();
  logf_("Card Buddy page: http://%s", homeWifi ? WiFi.localIP().toString().c_str() : "192.168.4.1");
}
void webPoll() {
  web.handleClient();
  if (state == ST_IDLE) ArduinoOTA.handle();       // uploads only while it is not playing
}

// ---------------------------------------------------------------- one 20 ms step
void step() {
  float v = wCmd * HALF_TRACK * 1000.0f;           // mm/s per wheel, on the spot: left back, right forward for CCW
  out.vL = (int16_t)lroundf(-v);
  out.vR = (int16_t)lroundf(v);
  out.out = outBase | outSong;
  sendCommand();
  out.ctl = 0;
  if (!readTelemetry(200)) {
    logf_("Mega link lost - waiting");
    wCmd = 0; out.vL = out.vR = 0;
    while (!readTelemetry(1000)) { sendCommand(); webPoll(); }
  }
  lastTeleMs = millis();
  yaw = tele.yaw;
  webPoll();
  songTick();
}

// ---------------------------------------------------------------- the card finder: one camera frame
bool isCard(uint16_t p) {
  float r, g, b;
  camRGB(p, camGain, r, g, b);
  float x = target == C_BLUE ? b : target == C_GREEN ? g : r;
  float o = target == C_BLUE ? fmaxf(r, g) : target == C_GREEN ? fmaxf(r, b) : fmaxf(g, b);
  return x > 45 && x > ratio * o + 8;
}
void lookAtFrame() {
  if (!camGridNew) return;
  portENTER_CRITICAL(&camMux);
  memcpy(img, camGrid, sizeof(img));
  camGridNew = false;
  portEXIT_CRITICAL(&camMux);
  frames++;
  int n = 0; float su = 0, sv = 0;
  for (int v = 0; v < GH; v++)
    for (int u = 0; u < GW; u++) {
      int i = v * GW + u;
      mask[i] = isCard(img[i]);
      if (mask[i]) { n++; su += u; sv += v; }
    }
  seenPix = n;
  if (n < MIN_PIX) { seen = false; return; }
  seen = true;
  seenU = su / n; seenV = sv / n;
  // horizontal: the picture spans LENS_HFOV; robot's left is on the left of the picture (GHMIRROR 0)
  float ex = (seenU + 0.5f - GW / 2.0f) / (GW / 2.0f);           // -1 (left) .. +1 (right)
  float ang = -atanf(ex * tanf(LENS_HFOV / 2));                       // rad, + = card to the left (CCW)
  angDeg = ang * 57.2958f;
  aimYaw = yaw + ang;
  // vertical: card below the middle -> camera down (bigger angle); 60 = up, 90 = down (TILT_DIR -1)
  float vfov = 2 * atanf(tanf(LENS_HFOV / 2) * GH / GW);
  float ey = (seenV + 0.5f - GH / 2.0f) / (GH / 2.0f);
  float angV = atanf(ey * tanf(vfov / 2)) * 57.2958f;               // deg below the middle
  if (state == ST_PLAY && !dancing && fabsf(angV) > 2.0f) tiltDeg = clampf(tiltDeg + 0.35f * angV, TILT_MIN_DEG, TILT_MAX_DEG);
  lastSeenMs = millis();
}

// ---------------------------------------------------------------- play
void stopPlay(const char *why) {
  wCmd = 0;
  for (int i = 0; i < 10; i++) step();             // wheels to 0
  outBase = 0; dancing = false; seen = false; rcChomp = false; out.servoL = GRIP_CLOSED; out.servoR = LIFT_DOWN;
  state = ST_IDLE; stateMs = millis();
  logf_("stopped: %s", why);
}
void playStep() {
  uint32_t now = millis();
  lookAtFrame();
  bool fresh = seen && now - lastSeenMs < 400;
  float wT = 0;

  if (dancing) {
    float t = (now - danceMs) / 1000.0f;
    if (t >= 2 * WIGGLE_T) { dancing = false; cooldownUntil = now + 5000; centredSinceMs = 0; }
    else {
      tiltDeg = clampf(tiltDeg, TILT_MIN_DEG + 6, TILT_MAX_DEG - 6);  // room to nod
      tiltWrite(tiltDeg + 6 * sinf(2 * (float)M_PI * t / (WIGGLE_T / 2)));
      if (wheelsOn) wT = WIGGLE_W * sinf(2 * (float)M_PI * t / WIGGLE_T);
    }
  }
  if (!dancing) {
    if (fresh) {
      if (lost) { lost = false; PLAY(T_FOUND); logf_("I see %s (%d px)", COL_NAME[target], seenPix); }
      outBase = OUT_LED_GREEN;
      float e = wrapA(aimYaw - yaw);
      if (wheelsOn && fabsf(e) > AIM_TOL) {
        wT = clampf(W_KP * e, -W_MAX, W_MAX);
        if (fabsf(wT) < W_MIN) wT = copysignf(W_MIN, wT);
      }
      bool centred = fabsf(e) < AIM_TOL * 1.5f || (!wheelsOn && fabsf(angDeg) < 12);
      if (!centred) centredSinceMs = 0;
      else if (!centredSinceMs) centredSinceMs = now;
      if (centredSinceMs && now - centredSinceMs > 800 && now > cooldownUntil) {
        dancing = true; danceMs = now; dances++;
        PLAY(T_DANCE);
        logf_("dance %d!", dances);
      }
    } else {
      centredSinceMs = 0;
      if (!lost && now - lastSeenMs > 1500) { lost = true; PLAY(T_LOST); logf_("where did it go?"); }
      if (lost) {                                    // blink blue, look slowly up and down (75..90 deg)
        outBase = (now / 500) % 2 ? OUT_LED_BLUE : 0;
        float tt = 82.5f + 7.5f * sinf(2 * (float)M_PI * (now - lastSeenMs) / 6000.0f);
        tiltDeg += clampf(tt - tiltDeg, -0.15f, 0.15f);
      } else outBase = 0;
    }
    tiltWrite(tiltDeg);
  }

  // safety: kicks, low battery, time limit
  if (now < kickPauseUntil) wT = 0;
  if (wheelsOn && fabsf(tele.gz) > KICK_GZ && now >= kickPauseUntil) {
    kicks++; kickPauseUntil = now + 1500; wCmd = 0; wT = 0;
    PLAY(T_KICK);
    logf_("KICK: gyro %.2f rad/s - wheels stopped (%d of 3)", tele.gz, kicks);
    if (kicks >= 3) { wheelsOn = false; logf_("3 kicks: wheels OFF"); }
  }
  if (!wheelsOn) wT = 0;
  float d = W_ACC * STEP_S;
  wCmd = clampf(wT, wCmd - d, wCmd + d);
  if (now < kickPauseUntil) wCmd = 0;

  char l1[24], l2[24];
  snprintf(l1, sizeof(l1), "%s %s%s", dancing ? "DANCE" : seen ? "SEE" : "FIND", COL_NAME[target], wheelsOn ? " W" : "");
  if (seen) snprintf(l2, sizeof(l2), "%dpx %+.0fdeg t%.0f", seenPix, angDeg, tiltDeg);
  else snprintf(l2, sizeof(l2), "K1 stop K2 col K3 whl");
  show(l1, l2);

  if (tele.flags & FLAG_LOWBAT) stopPlay("battery low");
  else if (now - playMs > PLAY_MAX_MS) stopPlay("3 minutes up");
}

// remote mode step: the PC asks, the robot checks the limits
void remoteStep() {
  uint32_t now = millis();
  lookAtFrame();
  bool fresh = now - rcMs < RC_TIMEOUT_MS;
  float wT = fresh ? rcW : 0;
  if (!fresh) rcOut &= ~OUT_BUZZER;                 // no stuck beeper if the PC goes quiet
  if (now < kickPauseUntil) wT = 0;
  if (fabsf(tele.gz) > KICK_GZ && now >= kickPauseUntil && fabsf(wCmd) > 0.01f) {
    kicks++; kickPauseUntil = now + 1500; wCmd = 0; wT = 0;
    PLAY(T_KICK);
    logf_("REMOTE KICK: gyro %.2f rad/s - wheels stopped (%d of 3)", tele.gz, kicks);
  }
  if (kicks >= 3) wT = 0;
  float d = RC_W_ACC * STEP_S;
  wCmd = clampf(wT, wCmd - d, wCmd + d);
  if (now < kickPauseUntil) wCmd = 0;
  outBase = rcOut;
  // claw chomp with the song: jaws open on each note, closed between; the lift never moves (stays LIFT_DOWN)
  out.servoR = LIFT_DOWN;
  out.servoL = (rcChomp && song && (outSong & OUT_BUZZER)) ? (uint8_t)max((int)GRIP_CLOSED, gripOpenCal / 2) : GRIP_CLOSED;
  tiltWrite(tiltDeg);
  show(rcL1, rcL2);
  if (tele.flags & FLAG_LOWBAT) stopPlay("battery low");
  else if (now - playMs > PLAY_MAX_MS) stopPlay("3 minutes up (remote)");
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  Serial.begin(115200);
  Link.setRxBufferSize(1024);
  Link.begin(LINK_BAUD, SERIAL_8N1, LINK_RX_PIN, LINK_TX_PIN);
  prefs.begin("gb", true);                          // read only: the brain's calibration
  // 9 Dec 2026: the brain's saved camera gains (cg 1.29 / 1.49 / 1.00) turned the picture green: the raw picture is
  // already neutral (camera auto white balance on; mean R 95 G 103 B 96). Card Buddy uses the raw colours (gain 1).
  float lens = prefs.getFloat("lens", 0);
  uint8_t grip[4];
  if (prefs.getBytes("grip", grip, 4) == 4 && grip[1] <= GRIP_LIMIT && grip[2] <= LIFT_LIMIT) {
    GRIP_CLOSED = grip[1]; LIFT_DOWN = grip[2];
    if (grip[0] <= GRIP_LIMIT) gripOpenCal = grip[0];
  }
  prefs.end();
  if (lens > 0.2f && lens < 2.5f) LENS_HFOV = lens;
  if (!(camGain.r > 0.2f && camGain.r < 5 && camGain.g > 0.2f && camGain.g < 5 && camGain.b > 0.2f && camGain.b < 5))
    camGain = CamGain();
  out.servoL = GRIP_CLOSED; out.servoR = LIFT_DOWN;   // claw stays closed and down
  ledcAttach(TILT_PIN, 50, 14);
  tiltWrite(tiltDeg);
  camOk = camBegin();
  if (camOk) xTaskCreatePinnedToCore(cameraTask, "cam", 4096, nullptr, 1, nullptr, 0);
  webBegin();
  logf_("Card Buddy ready: camera %s, lens %.2f rad, cam gains %.2f %.2f %.2f", camOk ? "ok" : "NOT FOUND", LENS_HFOV,
        camGain.r, camGain.g, camGain.b);
  logf_("K1 start/stop  K2 colour  K3 wheels  K4 stop. Wheels are OFF.");
  stateMs = millis();
}

void loop() {
  step();
  static uint8_t lastKeys = 0;
  uint8_t rise = tele.keys & ~lastKeys;
  lastKeys = tele.keys;
  if (reqStop || (rise & KEY_CAL)) { reqStop = false; if (state != ST_IDLE) stopPlay("STOP"); }
  if (reqRemote) {
    reqRemote = false;
    if (state == ST_IDLE) {
      state = ST_REMOTE; playMs = stateMs = millis(); rcW = 0; rcOut = 0; rcMs = 0; kicks = 0;
      strlcpy(rcL1, "REMOTE", sizeof(rcL1)); rcL2[0] = 0;
      logf_("REMOTE mode: PC in control (spin <= 0.5 rad/s, tilt 60-90, stops 0.3 s after the last command)");
    }
  }
  if (state == ST_REMOTE && (rise & KEY_START)) { stopPlay("K1"); return; }
  if (reqCol >= 0) { target = reqCol; reqCol = -1; lost = true; logf_("colour: %s", COL_NAME[target]); }
  if (rise & KEY_MAZE) { target = (target + 1) % C_N; lost = true; logf_("colour: %s", COL_NAME[target]); }
  if (reqWheels || (rise & KEY_S3)) {
    reqWheels = false;
    wheelsOn = !wheelsOn;
    if (wheelsOn) kicks = 0;
    wCmd = 0;
    logf_("wheels %s", wheelsOn ? "ON - max 0.4 rad/s on the spot" : "off");
  }
  if (reqStart || (rise & KEY_START)) {
    reqStart = false;
    if (state == ST_IDLE) {                         // keep still 1.4 s: the Mega re-measures the gyro bias
      state = ST_SETTLE; stateMs = millis();
      out.ctl = CTL_GYRO_CAL;
      PLAY(T_HELLO);
      logf_("start: keep still 1.4 s (gyro)");
    } else if (state == ST_PLAY) stopPlay("K1");
    return;
  }
  // camera alive?
  static uint32_t fpsMs = 0, fpsFrames = 0;
  if (millis() - fpsMs > 1000) {
    fps = (frames - fpsFrames) * 1000.0f / (millis() - fpsMs); fpsFrames = frames; fpsMs = millis();
  }
  if (state == ST_IDLE) {
    lookAtFrame();                                  // keep the web picture live
    char l2[24];
    snprintf(l2, sizeof(l2), "%s whl %s", COL_NAME[target], wheelsOn ? "ON" : "off");
    show(camOk ? "CARD BUDDY K1:play" : "CARD BUDDY no camera", l2);
    outBase = 0;
  } else if (state == ST_SETTLE) {
    lookAtFrame();
    show("CARD BUDDY", "keep still...");
    if (millis() - stateMs > 1400) {
      state = ST_PLAY; playMs = stateMs = millis(); lost = true; seen = false; dancing = false;
      centredSinceMs = 0; cooldownUntil = 0; tiltDeg = TILT_START;
      logf_("play: show me a %s card", COL_NAME[target]);
    }
  } else if (state == ST_REMOTE) remoteStep();
  else playStep();
}
