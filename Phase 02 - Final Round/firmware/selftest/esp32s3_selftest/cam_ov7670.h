// cam_ov7670.h - OV7670 camera on the ESP32-S3 N16R8 (identical copy in esp32s3_brain/ and esp32s3_testbench/)
// GuardianBot v4.1. The S3 lies flat on a vero carrier on the top deck, behind the camera mast; the camera
// connects through a 10 cm 18-wire ribbon. Keep it flat and in one piece; if the picture shows stripes,
// lower CAM_XCLK_HZ to 8 MHz. camSetup() below writes our own register set (see the note there).
//
// N16R8 notes: GPIO 35/36/37 belong to the octal PSRAM, 19/20 are USB, 0/3/45/46 are strapping pins,
// 43/44 are the USB-UART log. RESET is tied to 3V3 and PWDN to GND on the S3 carrier (saves two pins).
// SIOD / SIOC need 4.7 k pull-ups to 3V3 on most 18-pin OV7670 boards (they have none).
#pragma once
#ifndef SIL
#include "esp_camera.h"

#define CAM_PIN_D0    11
#define CAM_PIN_D1     9
#define CAM_PIN_D2     8
#define CAM_PIN_D3    10
#define CAM_PIN_D4    12
#define CAM_PIN_D5    18
#define CAM_PIN_D6    17
#define CAM_PIN_D7    16
#define CAM_PIN_PCLK  13
#define CAM_PIN_VSYNC  6
#define CAM_PIN_HREF   7
#define CAM_PIN_XCLK  15
#define CAM_PIN_SIOD   4
#define CAM_PIN_SIOC   5
#ifndef CAM_XCLK_HZ
#define CAM_XCLK_HZ 10000000    // 10 MHz: fine for QQVGA and kind to the ribbon; try 20 MHz for more fps
#endif
#ifndef CAM_SWAP_BYTES
#define CAM_SWAP_BYTES 0        // 0: bytes already in order (S3 capture + our camSetup). 1 gave rainbow bands on the test page
#endif
#ifndef CAM_VFLIP
#define CAM_VFLIP 0             // v4.6: camera UPRIGHT on the hand-drawn plate (header through its window); check on the test page
#endif
#ifndef CAM_LOCK              // v4.6x17: fixed camera settings (team, test bench on the maze, 10 Dec 2026)
#define CAM_LOCK 1              // 0 = old behaviour: auto gain / exposure / white balance stay on
#endif
#define CAM_LOCK_BRIGHT 5       // reg 0x55 (test bench brightness slider 5)
#define CAM_LOCK_CONTRAST 0x40  // reg 0x56 (slider 64)
#define CAM_LOCK_EXPOSURE 255   // reg 0x10 AECH (slider 255)
#define CAM_LOCK_GAIN 101       // reg 0x00 GAIN (slider 101)
#ifndef CAM_SPEED
#define CAM_SPEED 2             // 1: ~12 frames/s (PCLK 2.5 MHz)  2: ~24 (5 MHz, OK on 20 cm jumpers)  3: faster (10 MHz, needs the short ribbon)
#endif
#ifndef CAM_HMIRROR
#define CAM_HMIRROR 0           // v4.6: upright mount; set so the robot's left is on the LEFT of the picture
#endif

static uint16_t camPID = 0;     // 0x76 for the OV7670 (VER 0x73)

// Our own OV7670 setup, WRITE-ONLY, run right after esp_camera_init(). The library's OV7670 code reads registers
// back (CLKRC, COM8, MVFP) with a repeated-start read that the OV7670 does not support: it gets garbage (0xA1),
// divides the clock by 34 (2 frames/s) and the frames come out 160 x 96 ("cam_hal: FB-SIZE 30720 != 38400").
// These are the settings proven on the Mega camera test (ov7670_mega_test, mode 1; archived in versions/v4.2), with RGB565 output.
extern "C" int SCCB_Write(uint8_t slv_addr, uint8_t reg, uint8_t data);   // from the esp32-camera library
// Frame rate: XCLK on the wire stays 10 MHz; the camera's PLL (DBLV) and divider (CLKRC) set the internal clock.
inline void camSpeed(uint8_t a, int speed) {
  SCCB_Write(a, 0x6B, speed >= 2 ? 0x4A : 0x0A);               // DBLV: PLL x4 / off
  SCCB_Write(a, 0x11, speed == 2 ? 0x01 : 0x00);               // CLKRC: divide by 2 / 1
}
inline void camSetup(uint8_t a) {
  static const uint8_t R[][2] = {
    {0x12, 0x04},   // COM7: RGB
    {0x40, 0xD0},   // COM15: RGB565, full range
    {0x8C, 0x00},   // RGB444 off
    {0x15, 0x02},   // COM10: VSYNC negative, free-running PCLK (what the library's capture expects)
    {0x0C, 0x04},   // COM3: down-sampling (DCW) on
    {0x3E, 0x1A},   // COM14: manual scaling, PCLK / 4
    {0x70, 0x3A}, {0x71, 0x35},                 // scaling X / Y
    {0x72, 0x22},   // down-sample by 4 both ways -> 160 x 120
    {0x73, 0xF2},   // DSP PCLK / 4
    {0xA2, 0x02},   // PCLK delay
    {0x17, 180 >> 3}, {0x18, 36 >> 3}, {0x32, 0x80 | ((36 & 7) << 3) | (180 & 7)},   // HSTART 180, HSTOP 36
    {0x19, 10 >> 2}, {0x1A, 498 >> 2}, {0x03, ((498 & 3) << 2) | (10 & 3)},           // rows 10..498
    // rows 10..498 -> 122 lines. The S3 capture copies a frame in 5 blocks of 24 lines; with exactly 120 (or fewer)
    // lines the last block never completes and every frame is dropped ("cam_hal: FB-SIZE 30720 != 38400").
    // With 122 lines all 5 blocks fill and the 2 extra bottom lines are ignored (measured with key d, S2).
    {0x4F, 0xB3}, {0x50, 0xB3}, {0x51, 0x00}, {0x52, 0x3D}, {0x53, 0xA7}, {0x54, 0xE4}, {0x58, 0x9E},  // colour matrix
    {0x3D, 0x40},   // COM13: UV saturation auto
    {0x14, 0x6A},   // COM9: gain ceiling
    {0xB0, 0x84},   // colour fix (needed for good colours on the OV7670)
    {0x1E, (CAM_HMIRROR ? 0x20 : 0) | (CAM_VFLIP ? 0x10 : 0)},   // MVFP: mirror / flip
    // white balance / exposure helpers (the library writes these at start-up; our reset above erased them)
    {0x0D, 0x40},   // COM4: improves white balance
    {0x3B, 0x12},   // COM11: 50/60 Hz auto detect + exposure may be shorter than a frame
    {0x30, 0x00}, {0x31, 0x00},                 // HSYST / HSYEN: no HSYNC delays
    {0x43, 0x0A}, {0x44, 0xF0}, {0x45, 0x34}, {0x46, 0x58}, {0x47, 0x28}, {0x48, 0x3A},  // AWB tuning (AWBC1..6)
    {0x6C, 0x0A}, {0x6D, 0x55}, {0x6E, 0x11},   // AWBCTR3..1
    {0x6F, 0x9F},   // AWBCTR0: simple white balance (bitluni; fixes the strong green tint)
    {0x13, 0xE7},   // COM8: auto gain, exposure and white balance on
  };
  SCCB_Write(a, 0x12, 0x80);    // reset all registers
  delay(100);
  for (auto &r : R) SCCB_Write(a, r[0], r[1]);
  camSpeed(a, CAM_SPEED);
  delay(300);                   // let the new settings settle before the first frame
#if CAM_LOCK
  // v4.6x17 (10 Dec 2026, team + test bench on the real maze): auto exposure lifted the black floor to ~50 % and it
  // read green. With the auto loops OFF and these values the floor stays at ~10 % and the tiles separate cleanly
  // (green hue 108-136 sat >= 35 %, dark blue 200-285 sat >= 17 %). Auto white balance runs ~1.5 s first so the
  // red/blue gains settle, then everything is frozen (the bus is write-only, so the gains cannot be read back).
  delay(1500);
  SCCB_Write(a, 0x13, 0xE0);    // COM8: AGC, AWB and AEC off (fast AEC + banding bits kept)
  SCCB_Write(a, 0x3D, 0x00);    // COM13: auto UV saturation off
  SCCB_Write(a, 0x55, CAM_LOCK_BRIGHT);
  SCCB_Write(a, 0x56, CAM_LOCK_CONTRAST);
  SCCB_Write(a, 0x10, CAM_LOCK_EXPOSURE);   // AECH
  SCCB_Write(a, 0x00, CAM_LOCK_GAIN);       // GAIN
  delay(200);
#endif
}

inline bool camBegin() {
  camera_config_t c = {};
  // Arduino assigns the tilt servo channel 0 / timer 0. Reserve a separate pair for XCLK.
  c.ledc_channel = LEDC_CHANNEL_2; c.ledc_timer = LEDC_TIMER_1;
  c.pin_d0 = CAM_PIN_D0; c.pin_d1 = CAM_PIN_D1; c.pin_d2 = CAM_PIN_D2; c.pin_d3 = CAM_PIN_D3;
  c.pin_d4 = CAM_PIN_D4; c.pin_d5 = CAM_PIN_D5; c.pin_d6 = CAM_PIN_D6; c.pin_d7 = CAM_PIN_D7;
  c.pin_xclk = CAM_PIN_XCLK; c.pin_pclk = CAM_PIN_PCLK; c.pin_vsync = CAM_PIN_VSYNC; c.pin_href = CAM_PIN_HREF;
  c.pin_sccb_sda = CAM_PIN_SIOD; c.pin_sccb_scl = CAM_PIN_SIOC; c.pin_pwdn = -1; c.pin_reset = -1;
  c.xclk_freq_hz = CAM_XCLK_HZ;
  c.pixel_format = PIXFORMAT_RGB565;
  c.frame_size = FRAMESIZE_QQVGA;          // 160 x 120
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;
  if (esp_camera_init(&c) != ESP_OK) return false;
  sensor_t *s = esp_camera_sensor_get();
  camPID = s->id.PID;
  camSetup(s->slv_addr);
  return true;
}

static inline uint16_t camPix(const uint16_t *p, int i) {
  uint16_t v = p[i];
#if CAM_SWAP_BYTES
  v = (v >> 8) | (v << 8);
#endif
  return v;
}

// Average the frame into a gw x gh RGB565 grid over the centre crop that spans cropFov of a lens with
// lensHfov (radians). full (optional) receives the whole frame, byte order fixed (W*H words).
inline bool camGrab(uint16_t *grid, int gw, int gh, float cropFov, float lensHfov, uint16_t *full = nullptr,
                    int *fw = nullptr, int *fh = nullptr) {
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) return false;
  const int W = fb->width, H = fb->height;
  const uint16_t *px16 = (const uint16_t *)fb->buf;
  if (full) for (int i = 0; i < W * H; i++) full[i] = camPix(px16, i);
  if (fw) *fw = W;
  if (fh) *fh = H;
  int cw = cropFov >= lensHfov ? W : (int)(W * tanf(cropFov / 2) / tanf(lensHfov / 2));
  int ch = cw * gh / gw;
  if (ch > H) { ch = H; cw = ch * gw / gh; }
  int x0 = (W - cw) / 2, y0 = (H - ch) / 2;
  for (int gy = 0; gy < gh; gy++) {
    int ya = y0 + gy * ch / gh, yb = y0 + (gy + 1) * ch / gh;
    for (int gx = 0; gx < gw; gx++) {
      int xa = x0 + gx * cw / gw, xb = x0 + (gx + 1) * cw / gw;
      uint32_t r = 0, g = 0, b = 0, n = 0;
      for (int y = ya; y < yb; y++)
        for (int x = xa; x < xb; x++) {
          uint16_t v = camPix(px16, y * W + x);
          r += (v >> 11) & 0x1F; g += (v >> 5) & 0x3F; b += v & 0x1F; n++;
        }
      if (!n) n = 1;
      grid[gy * gw + gx] = ((r / n) << 11) | ((g / n) << 5) | (b / n);
    }
  }
  esp_camera_fb_return(fb);
  return true;
}
#endif

// white-balance gains (from K4 CAL on white paper) applied to an RGB565 pixel -> 0..255 floats
struct CamGain { float r = 1, g = 1, b = 1; };
static inline void camRGB(uint16_t v, const CamGain &k, float &r, float &g, float &b) {
  r = ((v >> 11) & 0x1F) * (255.0f / 31) * k.r;
  g = ((v >> 5) & 0x3F) * (255.0f / 63) * k.g;
  b = (v & 0x1F) * (255.0f / 31) * k.b;
  if (r > 255) r = 255;
  if (g > 255) g = 255;
  if (b > 255) b = 255;
}
