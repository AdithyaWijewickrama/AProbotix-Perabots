#include "Arduino.h"
HardwareSerial Serial(0);
extern float px, py, yaw, tSim;   // the brain's believed pose (esp32s3_brain.ino)
void silOnLinkWrite() {           // called on every write to the Mega link (once per control step)
  // the brain's pose as a 'P' frame on the link, so mega_sil.py gets it in step with the Webots time
  static float last = -1;
  if (tSim == last) return;
  last = tSim;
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
