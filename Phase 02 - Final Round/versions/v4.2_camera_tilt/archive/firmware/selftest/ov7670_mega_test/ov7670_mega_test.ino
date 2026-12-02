// =============================================================================
// GuardianBot v4.2 - OV7670 camera test on a spare Arduino Mega (until the ESP32-S3 arrives)
//
// 1  camera ID over SCCB (I2C)          -> PASS = 0x76 0x73 (the camera is alive)
// 2  frame / line / pixel-clock signals -> PASS = lines and bytes per line as expected for the zoom mode
// 3  picture: run ov7670_grab.py on the PC (asked for block by block with a checksum)
// 4  live preview: run ov7670_live.py on the PC
//      fast: continuous 40 x 30 grey video, ~3-4 frames/s ('w'; capture in assembly, sending overlaps capture)
//      slow: 80 x 60 grey with the zoom modes below, ~0.3-1 frame/s ('v')
// Zoom modes ('m' + digit, e.g. m3):
//   1 whole view  - camera scales the full 640 x 480 sensor down 4x -> 160 x 120   (~1 frame/s)
//   2 zoom x2     - middle 320 x 240 of the sensor, scaled 2x        -> 160 x 120   (~0.6 frame/s)
//   3 zoom x4     - middle 160 x 120, not scaled (1 pixel = 1 sensor pixel)          (~0.3 frame/s)
//   4 zoom x8     - middle  80 x  60, not scaled -> 80 x 60 (live preview at full sharpness)
//
// The OV7670 is a 3.3 V part. Wiring (guide: docs/GuardianBot_v4.2_sensor_test_guide.md, section A12):
//   3V3 -> Mega 3.3V   GND -> GND   RESET -> 3.3V   PWDN -> GND
//   SIOD -> D20 + 4.7k to 3.3V    SIOC -> D21 + 4.7k to 3.3V   (the Mega's own 5 V pull-ups are switched off)
//   XCLK <- D11 through 1.8k, and 3.3k from the camera's XCLK pin to GND (8 MHz, about 3.2 V)
//   D0..D7 -> D22..D29 (PORTA)    PCLK -> D37 (PC0)   HREF -> D36 (PC1)   VSYNC -> D35 (PC2)
// Serial: 115200 baud (the monitor and the scripts). Type 1, 2 or m1..m4 (+ Enter).
// =============================================================================
#include <Arduino.h>
#include <Wire.h>

static const uint8_t CAM = 0x21;                    // SCCB 7-bit address
#define PCLK_BIT  _BV(0)                            // PINC
#define HREF_BIT  _BV(1)
#define VSYNC_BIT _BV(2)
static const uint16_t BUF = 4800;                   // RAM for picture data (the Mega has 8 KB)
uint8_t buf[BUF];

// ---------------------------------------------------------------- zoom modes
// Sensor window around the same centre as mode 1 (x 500, y 250 in the OV7670's VGA timing units; the
// horizontal counter wraps at 784). Mode 1 = the classic QQVGA window 180..36 / 10..490.
struct Mode { uint16_t w, h; uint8_t clkrc, com3, com14, dcw, pclkdiv, outW, outH; };
const Mode MODES[5] = {
  {0, 0, 0, 0, 0, 0, 0, 0, 0},
  {640, 480, 0x09, 0x04, 0x1A, 0x22, 0xF2, 160, 120},   // 8 MHz / 10 = 0.8 MHz, scaled 4x, PCLK / 4 -> 200 kB/s
  {320, 240, 0x0F, 0x04, 0x19, 0x11, 0xF1, 160, 120},   // 8 MHz / 16 = 0.5 MHz, scaled 2x, PCLK / 2 -> 250 kB/s
  {160, 120, 0x1F, 0x00, 0x00, 0x11, 0xF0, 160, 120},   // 8 MHz / 32 = 250 kHz, not scaled        -> 250 kB/s
  { 80,  60, 0x1F, 0x00, 0x00, 0x11, 0xF0,  80,  60},
};
uint8_t mode = 1;
uint16_t W = 160, H = 120;                          // output size of the current mode

bool camWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(CAM); Wire.write(reg); Wire.write(val);
  return Wire.endTransmission() == 0;
}
int camRead(uint8_t reg) {                          // SCCB: write the register, STOP, then read
  Wire.beginTransmission(CAM); Wire.write(reg);
  if (Wire.endTransmission(true) != 0) return -1;
  if (Wire.requestFrom(CAM, (uint8_t)1) != 1) return -1;
  return Wire.read();
}

void xclkOn() {                                     // Timer1 toggles OC1A (D11) every cycle: 8 MHz
  pinMode(11, OUTPUT);
  TCCR1A = _BV(COM1A0);
  TCCR1B = _BV(WGM12) | _BV(CS10);
  OCR1A = 0;
}

bool setWindow(uint16_t w, uint16_t h) {            // centred window (register layout as in the Linux ov7670 driver)
  uint16_t hs = 500 - w / 2, he = (500 + w / 2) % 784, vs = 250 - h / 2, ve = 250 + h / 2;
  return camWrite(0x17, hs >> 3) && camWrite(0x18, he >> 3) && camWrite(0x32, 0x80 | ((he & 7) << 3) | (hs & 7)) &&
         camWrite(0x19, vs >> 2) && camWrite(0x1A, ve >> 2) && camWrite(0x03, ((ve & 3) << 2) | (vs & 3));
}

bool camSetup() {
  const Mode &m = MODES[mode];
  W = m.outW; H = m.outH;
  if (!camWrite(0x12, 0x80)) return false;          // reset all registers
  delay(100);
  bool ok = camWrite(0x12, 0x00)                    // COM7: YUV
         && camWrite(0x11, m.clkrc)                 // CLKRC: slow internal clock so the Mega keeps up
         && camWrite(0x0C, m.com3)                  // COM3: scaling (DCW) on / off
         && camWrite(0x3E, m.com14)                 // COM14: manual scaling + PCLK divider
         && camWrite(0x70, 0x3A) && camWrite(0x71, 0x35)
         && camWrite(0x72, m.dcw)                   // down-sample factor
         && camWrite(0x73, m.pclkdiv)               // DSP PCLK divider
         && camWrite(0xA2, 0x02)
         && camWrite(0x15, 0x20)                    // COM10: no PCLK during horizontal blanking
         && camWrite(0x13, 0xE7)                    // COM8: auto gain / exposure / white balance on
         && setWindow(m.w, m.h);
  delay(300);
  return ok;
}

// wait helpers with a timeout (loop counts, about 0.25 us each); false = timed out
inline bool waitHigh(uint8_t bit, uint32_t n) { while (!(PINC & bit)) if (!--n) return false; return true; }
inline bool waitLow(uint8_t bit, uint32_t n)  { while (PINC & bit)    if (!--n) return false; return true; }

// Wait for the next line (HREF high), then take its bytes at each PCLK rising edge until HREF falls.
// step 1: store every byte; step 2: byte i if (i & 1) == yOff -> dst[i / 2]; step 4: (i & 3) == yOff -> dst[i / 4].
// Kept tight: the first PCLK edge comes soon after HREF rises. dst may be null (count only).
uint8_t yOff = 0;                                   // which byte of Y U Y V is Y (0 or 1), live preview
uint16_t readLine(uint8_t *dst, uint16_t maxOut, uint8_t step) {
  const uint8_t mask = step - 1, want = step == 1 ? 0 : yOff;   // set up first: once HREF rises there is no time
  const uint8_t shift = step == 4 ? 2 : step == 2 ? 1 : 0;
  uint16_t i = 0;
  uint32_t guard = 4000000UL;
  while (!(PINC & HREF_BIT)) if (!--guard) return 0;
  guard = 2000000UL;
  while (--guard) {
    uint8_t c;
    do { c = PINC; } while ((c & PCLK_BIT) && (c & HREF_BIT));      // PCLK low (or line over)
    if (!(c & HREF_BIT)) break;
    do { c = PINC; } while (!(c & PCLK_BIT) && (c & HREF_BIT));     // rising edge: data valid
    if (!(c & HREF_BIT)) break;
    uint8_t b = PINA;
    if (dst && (i & mask) == want && (i >> shift) < maxOut) dst[i >> shift] = b;
    i++;
  }
  return i;
}

bool frameStart() {                                 // VSYNC pulse = frame start. Slow modes / dim light:
  return waitHigh(VSYNC_BIT, 40000000UL) && waitLow(VSYNC_BIT, 40000000UL);   // a frame can take seconds
}

void printMode() {
  static const char *const names[5] = {"", "1 whole view", "2 zoom x2", "3 zoom x4", "4 zoom x8"};
  Serial.print(F("  mode ")); Serial.print(names[mode]); Serial.print(F(" -> ")); Serial.print(W);
  Serial.print('x'); Serial.println(H);
}

// ---------------------------------------------------------------- 1. ID
void testId() {
  Serial.println(F("\n[1] Camera ID over SCCB (address 0x21)"));
  int pid = camRead(0x0A), ver = camRead(0x0B), midh = camRead(0x1C), midl = camRead(0x1D);
  if (pid < 0) {
    Serial.println(F("  no answer -> FAIL. Check 3V3/GND, RESET to 3.3V, PWDN to GND, SIOD=D20, SIOC=D21,"));
    Serial.println(F("  the two 4.7k pull-ups to 3.3V, and XCLK (the camera only answers while it gets its clock)."));
    return;
  }
  Serial.print(F("  PID 0x")); Serial.print(pid, HEX); Serial.print(F("  VER 0x")); Serial.print(ver, HEX);
  Serial.print(F("  maker 0x")); Serial.print(midh, HEX); Serial.println(midl, HEX);
  Serial.println(pid == 0x76 && ver == 0x73 ? F("  OV7670 found -> PASS") : F("  answers, but not the expected 0x76 0x73 -> CHECK"));
}

// ---------------------------------------------------------------- 2. signals
bool camReady = false;
bool expLocked = false;                             // auto exposure locked (COM8)?
void testSignals() {
  Serial.println(F("\n[2] Frame / line / pixel signals"));
  if (!camSetup()) { Serial.println(F("  setup failed (no SCCB answer) -> FAIL, run test 1")); return; }
  camReady = true; expLocked = false;
  printMode();
  noInterrupts();
  bool ok = frameStart();
  uint16_t lines = 0, bytes = 0;
  if (ok) {
    while (true) {                                  // count lines until the next VSYNC
      uint32_t n = 40000000UL;
      while (!(PINC & (HREF_BIT | VSYNC_BIT))) if (!--n) break;
      if (!n || (PINC & VSYNC_BIT)) break;
      lines++;
      if (lines == H / 2) bytes = readLine(nullptr, 0, 1);
      else waitLow(HREF_BIT, 400000UL);
    }
  }
  interrupts();
  uint32_t t0 = millis(); uint8_t frames = 0;
  while (millis() - t0 < 6000) { if (!frameStart()) break; frames++; }   // interrupts on: millis() runs
  Serial.print(F("  frames in 6 s: ")); Serial.print(frames);
  Serial.print(F("   lines per frame: ")); Serial.print(lines); Serial.print(F(" (expect ")); Serial.print(H);
  Serial.print(F(")   bytes in a line: ")); Serial.print(bytes); Serial.print(F(" (expect ")); Serial.print(2 * W);
  Serial.println(')');
  bool pass = frames >= 1 && lines >= H - H / 8 && lines <= H + H / 8 && bytes >= 2 * W - W / 4 && bytes <= 2 * W + W / 4;
  Serial.println(pass ? F("  -> PASS (the camera is sending pictures)") : F("  -> CHECK"));
  if (!frames) Serial.println(F("  no VSYNC: check VSYNC=D35 and XCLK"));
  else if (!pass) Serial.println(F("  signals present but odd counts: check HREF=D36, PCLK=D37; in zoom modes send us the numbers"));
}

// ---------------------------------------------------------------- 3. picture (for ov7670_grab.py)
// The PC asks for one block of lines at a time ('b' + block digit) and checks a checksum, so bytes lost
// on the USB link are simply asked for again. Whole lines (2 bytes per pixel); the PC keeps the Y bytes.
void grabBlock(uint8_t blk) {
  if (blk == 0 || !camReady) {
    if (!camSetup()) { Serial.println(F("ERR setup")); camReady = false; return; }
    camReady = true;
    delay(2500);                                    // let auto exposure / gain / white balance settle,
    camWrite(0x13, 0xE0);                           // then LOCK them (COM8): all blocks get the same exposure
    expLocked = true;
  }
  uint16_t lb = 2 * W, nl = BUF / lb;               // bytes per line, lines per block
  if (blk * nl >= H) return;
  uint16_t l0 = blk * nl, want = min(nl, (uint16_t)(H - l0));
  memset(buf, 0, BUF);
  noInterrupts();
  uint16_t got = 0;
  if (frameStart()) {
    for (uint16_t l = 0; l < l0 + want; l++) {
      if (l < l0) { if (!waitHigh(HREF_BIT, 4000000UL)) break; waitLow(HREF_BIT, 400000UL); continue; }
      if (readLine(buf + (l - l0) * lb, lb, 1) < lb - 8) break;
      got++;
    }
  }
  interrupts();
  if (got < want) {                                 // missed the frame or a line: the PC asks again
    Serial.print(F("BAD ")); Serial.print(blk); Serial.print(F(" lines ")); Serial.println(got);
    return;
  }
  uint16_t sum = 0;
  for (uint16_t i = 0; i < BUF; i++) sum += buf[i];
  Serial.print(F("BLK ")); Serial.print(blk); Serial.print(' '); Serial.print(W); Serial.print(' '); Serial.print(H);
  Serial.print(' '); Serial.print(nl); Serial.print(' '); Serial.print(BUF); Serial.print(' '); Serial.println(sum);
  Serial.write(buf, BUF);
  Serial.flush();
}

// ---------------------------------------------------------------- 4. live preview (for ov7670_live.py)
// Whole frame in one go -> 80 x 60 grey = 4800 bytes. Modes 1-3: every 2nd line, one Y byte per 2 pixels;
// mode 4 (80 x 60 output): every line, every Y byte = full sharpness.
// Commands between frames: 'x' stop, 'o' other byte order, 'e' exposure lock on/off, 'm' + digit zoom mode.
int readCmdDigit() {
  uint32_t t = millis();
  while (!Serial.available() && millis() - t < 1000) {}
  int d = Serial.read();
  return (d >= '0' && d <= '9') ? d - '0' : -1;
}
void setMode(int m) {
  if (m < 1 || m > 4) return;
  mode = m;
  W = MODES[mode].outW; H = MODES[mode].outH;
  camReady = false;
}
void live() {
  if (!camReady) {
    if (!camSetup()) { Serial.println(F("ERR setup")); return; }
    camReady = true;
    delay(1000);
  }
  camWrite(0x13, expLocked ? 0xE0 : 0xE7);
  while (true) {
    while (Serial.available()) {
      char c = Serial.read();
      if (c == 'x') return;
      if (c == 'o') yOff ^= 1;
      if (c == 'e') { expLocked = !expLocked; camWrite(0x13, expLocked ? 0xE0 : 0xE7); }
      if (c == 'm') {
        setMode(readCmdDigit());
        if (!camSetup()) { Serial.println(F("ERR setup")); return; }
        camReady = true;
        camWrite(0x13, expLocked ? 0xE0 : 0xE7);
      }
    }
    bool full = (W == 80);                          // mode 4: no decimation
    uint8_t step = full ? 2 : 4;
    memset(buf, 0, BUF);
    uint8_t got = 0;
    noInterrupts();
    if (frameStart()) {
      for (uint8_t l = 0; l < H; l++) {
        if (!full && (l & 1)) { if (!waitHigh(HREF_BIT, 4000000UL)) break; waitLow(HREF_BIT, 400000UL); continue; }
        uint8_t row = full ? l : l >> 1;
        if (readLine(buf + (uint16_t)row * 80, 80, step) < 2 * W - 8) break;
        got++;
      }
    }
    interrupts();
    if (got < 60) { Serial.print(F("BAD lines ")); Serial.println(got); continue; }
    uint16_t sum = 0;
    for (uint16_t i = 0; i < BUF; i++) sum += buf[i];
    Serial.print(F("FRM 80 60 4800 ")); Serial.print(sum); Serial.print(' '); Serial.print(yOff);
    Serial.print(' '); Serial.print(expLocked); Serial.print(' '); Serial.println(mode);
    Serial.write(buf, BUF);
    Serial.flush();
  }
}

// ---------------------------------------------------------------- 5. fast live video (for ov7670_live.py)
// Camera in QQVGA (160 x 120) but with a faster clock; the Mega keeps every 4th pixel (one Y byte out of 8)
// of every 4th line -> 40 x 30 = 1200 bytes. Interrupts are off for the whole frame; the PREVIOUS frame goes
// out on the USB serial port (written straight into UDR0) while the camera is between lines.
// Frame on the wire: A5 5A, frame number, flags (bit0 yOff, bit1 exposure locked, bits 4-7 speed), 1200 bytes,
// 16-bit sum (low byte first). Commands from the PC: x stop, o byte order, e exposure lock, + faster, - slower.
static const uint8_t FW = 40, FH = 30;
static const uint16_t FN = FW * FH;
static const uint8_t SPEED_CLKRC[5] = {0, 0x02, 0x03, 0x05, 0x09};   // 1 fastest (~3-4 frames/s) .. 4 slowest
uint8_t speed = 1;
uint8_t *const fbuf0 = buf, *const fbuf1 = buf + FN;  // two frame buffers inside buf (2400 of 4800 bytes)

// Wait for HREF (with a ~5 s time-out), then take one Y byte out of every 8 bytes: 40 samples.
// Every PCLK rising edge is counted in a tight loop (about 6 cycles per byte; speed 1 gives 24 cycles per byte;
// faster than that, the first byte of a line can be missed - tested in the simulator).
bool fastLine(uint8_t *dst, uint8_t yo) {
  uint8_t ok = 1, n = FW, t, outer = 255;
  uint16_t inner = 0;
  asm volatile(
    // ---- wait for HREF high with a time-out; the HREF test is unrolled so the line start is seen within
    //      ~3 cycles. Two copies of the wait: Y on even bytes (yo = 0) or odd bytes (yo = 1, let byte 0 go by).
    "   tst %[yo]           \n\t"
    "   brne 11f            \n\t"
    "1:                     \n\t"
    ".rept 8                \n\t"
    "   sbic %[pinc], 1     \n\t   rjmp 3f \n\t"
    ".endr                  \n\t"
    "   sbiw %[in], 1       \n\t   brne 1b \n\t"
    "   dec %[out]          \n\t   brne 1b \n\t"
    "   clr %[ok]           \n\t   rjmp 9f \n\t"
    "11:                    \n\t"
    ".rept 8                \n\t"
    "   sbic %[pinc], 1     \n\t   rjmp 12f \n\t"
    ".endr                  \n\t"
    "   sbiw %[in], 1       \n\t   brne 11b \n\t"
    "   dec %[out]          \n\t   brne 11b \n\t"
    "   clr %[ok]           \n\t   rjmp 9f \n\t"
    "12:                    \n\t"
    "4: sbic %[pinc], 0     \n\t   rjmp 4b \n\t"
    "5: sbis %[pinc], 0     \n\t   rjmp 5b \n\t"
    // ---- sample, then skip 7 bytes; 40 times
    "3:                     \n\t"
    "6: sbic %[pinc], 0     \n\t   rjmp 6b \n\t"
    "7: sbis %[pinc], 0     \n\t   rjmp 7b \n\t"
    "   in %[t], %[pina]    \n\t"
    "   st X+, %[t]         \n\t"
    "   dec %[n]            \n\t"
    "   breq 9f             \n\t"
    ".rept 7                \n\t"
    "8: sbic %[pinc], 0     \n\t   rjmp 8b \n\t"
    "0: sbis %[pinc], 0     \n\t   rjmp 0b \n\t"
    ".endr                  \n\t"
    "   rjmp 6b             \n\t"
    "9:                     \n\t"
    : [ok] "+r"(ok), [n] "+r"(n), [t] "=&r"(t), [out] "+r"(outer), [in] "+w"(inner), "+x"(dst)
    : [pinc] "I"(_SFR_IO_ADDR(PINC)), [pina] "I"(_SFR_IO_ADDR(PINA)), [yo] "r"(yo));
  return ok;
}

// ---- serial pump: used while interrupts are off (between lines)
uint8_t txHead[4], txTail[2];
const uint8_t *txData = nullptr;
uint16_t txPos = 0, txLen = 0;                      // txLen = 0: nothing to send
uint8_t rxCmd[4], rxN = 0;
inline void pump() {
  if (txPos < txLen && (UCSR0A & _BV(UDRE0))) {
    uint16_t p = txPos++;
    UDR0 = p < 4 ? txHead[p] : p < 4 + FN ? txData[p - 4] : txTail[p - 4 - FN];
  }
  if ((UCSR0A & _BV(RXC0)) && rxN < sizeof(rxCmd)) rxCmd[rxN++] = UDR0;
}
bool waitPump(uint8_t bit, bool high, uint32_t n) {  // wait for a slow signal while sending / receiving
  while (((PINC & bit) != 0) != high) { pump(); if (!--n) return false; }
  return true;
}

void fastLive() {
  mode = 1; W = 160; H = 120;
  if (!camSetup()) { Serial.println(F("ERR setup")); camReady = false; return; }
  camWrite(0x11, SPEED_CLKRC[speed]);
  camWrite(0x13, expLocked ? 0xE0 : 0xE7);
  camReady = false;                                 // the other tests set the camera up again
  delay(500);
  Serial.println(F("FAST 40 30"));
  Serial.flush();
  uint8_t cur = 0, frameNo = 0;
  bool running = true;
  while (running) {
    // ---- between frames, interrupts on: commands that need I2C
    while (Serial.available() && rxN < sizeof(rxCmd)) rxCmd[rxN++] = Serial.read();
    for (uint8_t i = 0; i < rxN; i++) {
      char c = rxCmd[i];
      if (c == 'x') running = false;
      else if (c == 'o') yOff ^= 1;
      else if (c == 'e') { expLocked = !expLocked; camWrite(0x13, expLocked ? 0xE0 : 0xE7); }
      else if ((c == '+' && speed > 1) || (c == '-' && speed < 4)) { speed += (c == '+') ? -1 : 1; camWrite(0x11, SPEED_CLKRC[speed]); }
    }
    rxN = 0;
    if (!running) break;
    // ---- one frame, interrupts off
    uint8_t *fb = cur ? fbuf1 : fbuf0;
    bool ok = true;
    noInterrupts();
    ok = waitPump(VSYNC_BIT, true, 40000000UL) && waitPump(VSYNC_BIT, false, 40000000UL);
    for (uint8_t l = 0; ok && l < 120; l++) {
      if ((l & 3) == 0) ok = fastLine(fb + (l >> 2) * FW, yOff);            // tight: no pumping here
      else ok = waitPump(HREF_BIT, true, 4000000UL);
      if (ok) ok = waitPump(HREF_BIT, false, 4000000UL);
    }
    interrupts();
    if (!ok) continue;
    // ---- frame complete: send it next (if the previous one is out), keep capturing into the other buffer
    if (txPos >= txLen) {
      uint16_t sum = 0;
      for (uint16_t i = 0; i < FN; i++) sum += fb[i];
      txHead[0] = 0xA5; txHead[1] = 0x5A; txHead[2] = frameNo++;
      txHead[3] = yOff | (expLocked << 1) | (speed << 4);
      txTail[0] = sum & 0xFF; txTail[1] = sum >> 8;
      txData = fb; txPos = 0; txLen = 4 + FN + 2;
      cur ^= 1;
    }
  }
  while (txPos < txLen) pump();                     // finish the frame being sent
  Serial.println(F("\nSTOPPED"));
}

void menu() {
  Serial.print(F("\n== OV7670 test on the Mega ==  1 camera ID   2 signals   m1..m4 zoom mode (now "));
  Serial.print(mode);
  Serial.println(F(")\n   picture: ov7670_grab.py   live: ov7670_live.py (close this monitor first)"));
}

void setup() {
  Serial.begin(115200);
  DDRA = 0; PORTA = 0;                              // D22..D29 inputs, no pull-ups (3.3 V camera data)
  DDRC &= ~(PCLK_BIT | HREF_BIT | VSYNC_BIT); PORTC &= ~(PCLK_BIT | HREF_BIT | VSYNC_BIT);
  xclkOn();
  Wire.begin();
  digitalWrite(SDA, LOW); digitalWrite(SCL, LOW);   // switch OFF the Mega's 5 V pull-ups: 4.7k to 3.3 V only
  Wire.setClock(100000);
  Wire.setWireTimeout(3000, true);
  delay(300);
  menu();
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == '1') { testId(); menu(); }
  else if (c == '2') { testSignals(); menu(); }
  else if (c == 'm') { setMode(readCmdDigit()); printMode(); }
  else if (c == 'v') live();                        // from ov7670_live.py (slow, zoom modes)
  else if (c == 'w') { fastLive(); menu(); }        // from ov7670_live.py (fast 40 x 30 video)
  else if (c == 'b') { int d = readCmdDigit(); if (d >= 0) grabBlock(d); }   // from ov7670_grab.py
}
