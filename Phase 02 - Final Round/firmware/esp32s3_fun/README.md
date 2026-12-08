# Card Buddy (fun / test sketch for the S3 brain board)

Not for competition: it uses Wi-Fi. The Mega keeps running `mega_body`.

Hold up a **blue, green or red card** in front of the robot.

| What it does | |
|---|---|
| Camera tilts to keep the card in the middle | always, servo 60–90° only |
| Turns **on the spot** to face the card | only with **wheels ON**, max 0.4 rad/s, never drives forward |
| Card centred 0.8 s → **dance** | beep tune, LEDs, camera nods, ±4° wiggle (wheels ON) |
| Card gone 1.5 s | stops, blinks blue, looks slowly up and down |

**Keys:** K1 start / stop · K2 next colour · K3 wheels on/off · K4 stop.
**Web page:** http://guardianbot-brain.local (or the IP on the OLED / log). Own network if no home Wi-Fi:
`GuardianBot-brain`, password `aprobotix26`, http://192.168.4.1. The page shows the camera grid (card pixels in
magenta), Start / STOP (space bar = STOP), colour, wheels, and a "pickiness" slider.

**Safety**
- Wheels are **OFF** at power-up. First run with the wheels **in the air**.
- Gyro faster than 1.5 rad/s = "kick": wheels stop 1.5 s; after 3 kicks the wheels switch off.
- Play stops by itself after 3 minutes, or on low battery.

**Upload** (PlatformIO project in this folder)
- USB: env `esp32s3_fun` (unplug the S3 PWR 5 V lead while on USB).
- Wi-Fi: env `esp32s3_fun_ota` (home Wi-Fi) or `esp32s3_fun_ota_ap` (own network). Same upload name and password
  as `esp32s3_brain_web`.
- **Back to the brain:** upload `esp32s3_brain_web_ota_home` / `esp32s3_brain_web` from `esp32s3_brain/`.

Uses the brain's headers from `../esp32s3_brain` (protocol.h, config.h, cam_ov7670.h) and its home Wi-Fi file
`wifi_secrets.h` (git-ignored). It reads the brain's calibration (lens, claw angles) and never
changes it. Camera colours are used raw: the brain's saved camera gains made the picture green (9 Dec).
