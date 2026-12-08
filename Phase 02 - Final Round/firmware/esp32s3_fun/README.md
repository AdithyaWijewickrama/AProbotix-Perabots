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

**Remote mode + Shy Robot (PC in control)**
- `python shy_robot.py 192.168.1.24` (add `--check` for a 3 s slow spin only). It reads the robot's sensors and
  drives the show: wake-up nod, 360° look-around with the ToF, face and sniff the nearest thing, 60 s shy game
  (hand < 12 cm in front = EEK + turn away; hand at the side = tickle wiggle), bye. Ctrl-C, STOP or K1/K4 ends it.
- API: `/api/remote?on=1|0`, `/api/rc?w=&tilt=&out=&l1=&l2=` (returns the sensor frame), `/api/sens`.
- The robot enforces the limits: spin ≤ 0.5 rad/s on the spot (no driving), tilt 60–90°, stop 0.3 s after the
  last command, kick guard, 3 min limit. No Mega change needed.

**Serenade (PC in control)**
- `python serenade.py 192.168.1.24`: finds a person by MOVEMENT (camera sees legs/feet; stop - look - turn), checks
  the front ToF/sonar (< 1.5 m), turns to face them and plays the Jingle Bells chorus RHYTHM (active one-pitch
  buzzer) with flashing LEDs and the claw chomping on each note (lift stays down), follows them while it plays, bows.
  Two songs, then it stops. API: `/api/song?n=on,off,...(ms)&chomp=1`.
