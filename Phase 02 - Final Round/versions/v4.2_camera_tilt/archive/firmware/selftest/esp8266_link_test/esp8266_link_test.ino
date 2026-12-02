// =============================================================================
// GuardianBot v4.2 - ESP8266 LINK TEST (stands in for the 3.3 V ESP32-S3 until it arrives)
//
// Tests the Mega <-> ESP level-shifter circuit on the perfboard (2N7000 / BS170 / BC547 + divider):
// the ESP8266 sends numbered bytes, the Mega (mega_selftest, test 14) echoes them back, and this sketch
// counts what returns. Result on this board's Serial Monitor (115200 baud).
// Wiring (NodeMCU / Wemos D1 mini pin names):
//   D1 (GPIO5)  = ESP TX -> perfboard LINK pin 4 (ESP_TX)
//   D2 (GPIO4)  = ESP RX <- perfboard LINK pin 3 (ESP_RX)
//   3V3         -> perfboard LINK pin 5 (+3V3)   (the shifter needs the ESP's 3.3 V, as with the S3)
//   GND         -  perfboard LINK pin 2 (GND)
//   Leave LINK pin 1 (5V) empty: the ESP8266 is powered from its USB cable.
// Board: "NodeMCU 1.0 (ESP-12E Module)" or "LOLIN(WEMOS) D1 R2 & mini" (esp8266 core).
// =============================================================================
#include <Arduino.h>
#include <SoftwareSerial.h>

SoftwareSerial link(4, 5);        // RX = GPIO4 (D2), TX = GPIO5 (D1)
static const uint32_t BAUD = 57600;   // = mega_selftest test 14

void setup() {
  Serial.begin(115200);
  link.begin(BAUD);
  pinMode(LED_BUILTIN, OUTPUT);
  delay(300);
  Serial.println(F("\nGuardianBot link test: start mega_selftest test 14 on the Mega"));
}

void loop() {
  static uint8_t next = 0;
  static uint32_t sent = 0, good = 0, bad = 0, t = 0;
  // send one byte, wait up to 20 ms for the echo
  link.write(next);
  sent++;
  uint32_t t0 = millis();
  while (!link.available() && millis() - t0 < 20) { yield(); }
  if (link.available()) {
    uint8_t b = link.read();
    if (b == next) good++; else bad++;
    while (link.available()) link.read();
  } else bad++;
  next++;
  digitalWrite(LED_BUILTIN, (good / 32) & 1);    // blinks while echoes come back
  if (millis() - t > 1000) {
    t = millis();
    Serial.print(F("sent ")); Serial.print(sent); Serial.print(F("  good ")); Serial.print(good);
    Serial.print(F("  bad ")); Serial.print(bad);
    if (sent < 100) Serial.println();
    else if (bad * 100 <= sent) Serial.println(F("  -> PASS (both directions of the link circuit work)"));
    else if (good == 0) Serial.println(F("  -> FAIL: nothing comes back. Check D1/D2 not swapped, 3V3 + GND, Mega test 14 running"));
    else Serial.println(F("  -> FAIL: errors. Check the shifter transistor legs and R3-R6 values"));
  }
}
