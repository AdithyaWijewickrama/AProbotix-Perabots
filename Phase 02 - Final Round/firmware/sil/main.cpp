#include "Arduino.h"
HardwareSerial Serial(0);
extern float px, py, yaw, tSim;
extern uint8_t occ[122 * 68], wallCell[122 * 68];   // must match NX/NY in esp32s3_brain.ino   // the brain's believed pose (esp32s3_brain.ino)
void silOnLinkWrite() {           // called on every write to the Mega link (once per control step)
  // the brain's pose as a 'P' frame on the link, so mega_sil.py gets it in step with the Webots time
  static float last = -1;
  if (tSim == last) return;
  last = tSim;
  static float lastMap = -1;           // the brain's map (occ + wallCell) to SIL_MAP once a sim second
  static const char *mp = getenv("SIL_MAP");
  if (mp && tSim - lastMap >= 1.0f) {
    lastMap = tSim;
    if (FILE *m = fopen(mp, "wb")) { fwrite(occ, 1, sizeof(occ), m); fwrite(wallCell, 1, sizeof(wallCell), m); fclose(m); }
  }
  float v[4] = {tSim, px, py, yaw};
  uint8_t f[4 + 16 + 1] = {0xA5, 0x5A, 'P', 16};
  memcpy(f + 4, v, 16);
  uint8_t s = 'P' + 16;
  for (int i = 0; i < 16; i++) s += f[4 + i];
  f[20] = s;
  if (::write(1, f, sizeof(f)) < 0) exit(0);
}
void setup();
void loop();
int main() {
#ifdef _WIN32
  _setmode(0, _O_BINARY);    // the link is a binary pipe: no CR/LF translation
  _setmode(1, _O_BINARY);
#endif
  setup(); for (;;) loop();
}
