// esp32s3_wifi_test - is the S3's Wi-Fi link itself OK? (11 Dec 2026)
// Home Wi-Fi from wifi_secrets.h (esp32s3_brain folder, not in git) + AP "GuardianBot-wifitest" (aprobotix26).
// Page: http://<IP>/  and  http://<IP>/ping (tiny text). Every 2 s prints signal, power-save mode, requests.
// Power save is ON for the first 60 s (Arduino default for STA+AP), then forced OFF, to compare.
#include <WiFi.h>
#include <WebServer.h>
#include "esp_wifi.h"
#if __has_include("wifi_secrets.h")
#include "wifi_secrets.h"
#endif

WebServer web(80);
uint32_t reqs = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\n=== ESP32-S3 Wi-Fi test ===");
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP("GuardianBot-wifitest", "aprobotix26");
  Serial.printf("AP GuardianBot-wifitest up: http://%s/\n", WiFi.softAPIP().toString().c_str());
#ifdef HOME_WIFI_SSID
  WiFi.begin(HOME_WIFI_SSID, HOME_WIFI_PASS);
  Serial.printf("joining %s", HOME_WIFI_SSID);
  for (uint32_t t0 = millis(); WiFi.status() != WL_CONNECTED && millis() - t0 < 15000; delay(500)) Serial.print(".");
  Serial.println();
  if (WiFi.status() == WL_CONNECTED)
    Serial.printf("HOME OK: http://%s/  channel %d\n", WiFi.localIP().toString().c_str(), WiFi.channel());
  else
    Serial.printf("HOME FAILED, status %d\n", (int)WiFi.status());
#else
  Serial.println("no wifi_secrets.h: AP only");
#endif
  web.on("/", []() {
    reqs++;
    Serial.printf("[%lu ms] GET / from %s\n", millis(), web.client().remoteIP().toString().c_str());
    web.send(200, "text/html", "<h1>ESP32-S3 Wi-Fi test OK</h1><p>uptime " + String(millis() / 1000) +
             " s, RSSI " + String(WiFi.RSSI()) + " dBm</p>");
  });
  web.on("/ping", []() { reqs++; web.send(200, "text/plain", "pong " + String(millis())); });
  web.onNotFound([]() { reqs++; web.send(404, "text/plain", "not found"); });
  web.begin();
}

void loop() {
  web.handleClient();
  static uint32_t last = 0; static bool psOff = false;
  if (!psOff && millis() > 60000) {
    psOff = true;
    esp_err_t e = esp_wifi_set_ps(WIFI_PS_NONE);
    Serial.printf(">>> power save forced OFF (err %d)\n", (int)e);
  }
  if (millis() - last >= 2000) {
    last = millis();
    wifi_ps_type_t ps = WIFI_PS_NONE; esp_wifi_get_ps(&ps);
    Serial.printf("t %3lu s  home %s  RSSI %d dBm  ch %d  powersave %s  AP clients %d  requests %lu\n",
                  millis() / 1000, WiFi.status() == WL_CONNECTED ? "OK " : "-- ", WiFi.RSSI(), WiFi.channel(),
                  ps == WIFI_PS_NONE ? "OFF" : ps == WIFI_PS_MIN_MODEM ? "MIN" : "MAX",
                  WiFi.softAPgetStationNum(), (unsigned long)reqs);
  }
  delay(2);
}
