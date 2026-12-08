// wifi_secrets.example.h - copy to wifi_secrets.h (same folder, NOT in git) and fill in your home Wi-Fi.
// The web test builds (esp32s3_brain_web / _s1practice) then join it at boot: page http://guardianbot-brain.local
// or the IP in the Brain log / OLED. Without wifi_secrets.h, or if the home Wi-Fi is not found in 10 s, the robot
// makes its own network GuardianBot-brain (http://192.168.4.1) as before. The competition build has no Wi-Fi.
#pragma once
#define HOME_WIFI_SSID "your-home-wifi-name"
#define HOME_WIFI_PASS "your-home-wifi-password"
