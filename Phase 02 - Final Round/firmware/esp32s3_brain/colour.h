// colour.h - colour classes for maze tiles (identical copy in esp32s3_brain/ and esp32s3_testbench/)
// Used for the camera grid (after camera white balance) and both TCS3200 sensors (after K4 white balance).
#pragma once
#include <math.h>
#include <stdint.h>

enum { FLOOR = 0, BLUE = 1, GREEN = 2, JUNK = -1 };

// TCS3200 counts (R, G, B, Clear per 6 ms window) -> 0..255 using the counts measured on white paper
inline void tcsRGB(const uint16_t *c, const float *white, float &r, float &g, float &b) {
  r = fminf(255.f, 255.f * c[0] / white[0]);
  g = fminf(255.f, 255.f * c[1] / white[1]);
  b = fminf(255.f, 255.f * c[2] / white[2]);
}

// v4.6x9 (10 Dec 2026, test bench camera check with the team's sheets): the OV7670 keeps the hue but washes the
// saturation out (green 165 deg / 28 %, maze dark blue 255 deg / 31 %, light blue 196 deg / 41 %; real sheets 70-90 %),
// and the camera cannot add saturation (its colour matrix clips above x1.1). The old ratio rule (B > 1.5 G + 15) never
// fired, so the rule is now hue + saturation. Light blue (not a maze colour) and grey / white stay JUNK.
// v4.6x17 (10 Dec 2026, real maze, camera LOCKED (cam_ov7670.h CAM_LOCK), team's test bench settings), measured:
//   dark blue tile near 59/64/89 hue 230 sat 33 % (pixels 200-285, sat >= 20 %), far: hue 209-254, sat >= 17 %
//   green tile near 50/149/59 hue 125 sat 66 % (pixels 108-136, sat >= 35 %, a few edge pixels to 166)
//   black floor ~26/19/17 (max < 30, value ~10 %), beige wall 179/148/127 hue 24
// Old rule (green 135-185, blue 215-280) was set with auto exposure on and missed the locked green (125).
inline int classify(float r, float g, float b) {
  float m = fmaxf(r, fmaxf(g, b)), d = m - fminf(r, fminf(g, b));
  // run 17 (v4.6x18): the black floor under the locked camera can be green-tinted (cell mean 26/39/25, some frames
  // brighter) and gave a false GREEN at c1 r3. Tiles: max 89-149 (far blue 89). Floor: max 26-45 -> floor below 60.
  if (m < 60) return FLOOR;
  if (d >= 0.15f * m) {
    float h = m == r ? fmodf((g - b) / d + 6.f, 6.f) : m == g ? (b - r) / d + 2.f : (r - g) / d + 4.f;
    h *= 60.f;                                                   // hue 0..360 deg
    if (h >= 195.f && h <= 290.f) return BLUE;                   // dark blue tile / piece
    if (h >= 95.f && h <= 170.f && d >= 0.25f * m) return GREEN;
    if ((h < 20.f || h > 340.f) && r > 100) return FLOOR;        // red start / end marks: not a tile
  }
  return JUNK;
}

// v4.6: the floor TCS3200 after K4 white balance. Ratio rule: the camera rule above has a fixed +15 margin that is too
// strict for the dimmer TCS blue (team test 7 Dec 2026, white 76/69/86: blue sheet -> 23/33/62, green sheet -> 44/103/50).
// White floor (all about 255) and the black line (all dark) are never BLUE or GREEN.
inline int classifyTcs(float r, float g, float b) {
  float m = fmaxf(r, fmaxf(g, b));
  if (m < 40) return FLOOR;                                  // dark: black line / nothing under the sensor
  if (b >= 40 && b > 1.4f * r && b > 1.4f * g) return BLUE;
  // 10 Dec 2026 (real maze, covered sensor): the shiny green tile reads ~69/92/39 (G only 1.3 x R) -> looser green rule;
  // black floor ~15/16/20 (< 40), blue tile ~27/29/65 (G < 50) cannot pass it
  if (g >= 50 && g > 1.2f * r && g > 1.8f * b) return GREEN;
  return JUNK;                                               // white floor, tile edges, anything unsure
}
