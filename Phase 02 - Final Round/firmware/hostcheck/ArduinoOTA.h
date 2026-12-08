#pragma once
#include "Arduino.h"
struct ArduinoOTAClass {
  ArduinoOTAClass &setHostname(const char *) { return *this; }
  ArduinoOTAClass &setPassword(const char *) { return *this; }
  template <class F> ArduinoOTAClass &onStart(F) { return *this; }
  template <class F> ArduinoOTAClass &onEnd(F) { return *this; }
  template <class F> ArduinoOTAClass &onError(F) { return *this; }
  void begin() {}
  void handle() {}
};
static ArduinoOTAClass ArduinoOTA;
