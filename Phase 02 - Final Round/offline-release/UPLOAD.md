# GuardianBot offline firmware candidate

The build files in this folder come from the local `chatgpt/offline-fixes` branch. The source is in the adjacent `firmware` directory. Upload after fixing the motor fault.

| File | Board | Use |
|---|---|---|
| `guardianbot-esp32s3-camera-remote-897.factory.bin` | ESP32-S3 N16R8 | Autonomous 897 CPR build. Reads maze tiles with the camera and skips confirmed coloured dead ends. Webots tested. Physical validation pending. |
| `guardianbot-esp32s3-section1-exit-897.factory.bin` | ESP32-S3 N16R8 | Autonomous candidate with the centred +Y Section 1 handoff, maze recovery and 897 CPR |
| `guardianbot-esp32s3-section1-exit-camera.factory.bin` | ESP32-S3 N16R8 | Current web practice target with direct Wi-Fi and live camera/floor readings |
| `guardianbot-esp32s3-section1-exit-web.factory.bin` | ESP32-S3 N16R8 | Same exit alignment with the practice web interface |
| `guardianbot-esp32s3-section1-897.factory.bin` | ESP32-S3 N16R8 | Autonomous candidate with the Section 1 START-corner heading fix and 897 CPR |
| `guardianbot-esp32s3-section1-web.factory.bin` | ESP32-S3 N16R8 | Same Section 1 changes with the practice web interface |
| `guardianbot-esp32s3-web.factory.bin` | ESP32-S3 N16R8 | Autonomous brain with the bench dashboard and live run snapshots |
| `guardianbot-esp32s3-section2-897.factory.bin` | ESP32-S3 N16R8 | Updated autonomous candidate with 897 CPR, maze boundary recovery and clue logs |
| `guardianbot-esp32s3-section2-web.factory.bin` | ESP32-S3 N16R8 | Same Section 2 changes with the practice web interface |
| `guardianbot-esp32s3-competition-897.factory.bin` | ESP32-S3 N16R8 | Earlier autonomous comparison build |
| `guardianbot-esp32s3.factory.bin` | ESP32-S3 N16R8 | Earlier autonomous brain with Wi-Fi disabled |
| `guardianbot-mega-6v-897cpr.hex` | Arduino Mega 2560 | Body firmware for the regulated 6 V N20 pair, with 897 default CPR, PWM_MIN 54 and KFF 0.22 |
| `guardianbot-mega-build51.hex` | Arduino Mega 2560 | Earlier body firmware with per-conversion range telemetry |
| `guardianbot-esp32s3-testbench.factory.bin` | ESP32-S3 N16R8 | Earlier diagnostic sketch |
| `guardianbot-esp32s3-testbench-forward-ramp.factory.bin` | ESP32-S3 N16R8 | Drive 1 m with a 0.5 s forward-speed ramp and capped full gyro correction. Uses 897 default CPR, the 6 V test levels and the existing Wi-Fi configuration. |
| `guardianbot-esp32s3-testbench-ramp.factory.bin` | ESP32-S3 N16R8 | Earlier comparison build, with the 0.5 s ramp applied to both forward speed and steering. |

The brain can communicate with Mega build 50. Build 51 supplies the measurement freshness checks in full. The copied web source has the AP fallback configuration. An optional `wifi_secrets.h` can be created from the example in the copied brain directory and built locally for home Wi-Fi.

## Upload later using PlatformIO over USB

1. Switch off the robot and disconnect the battery. Close serial monitors. Connect one board at a time. For the ESP32-S3, unplug its external 5 V PWR lead during USB flashing as in the team handoff.
2. Open PowerShell in `D:\UoR\Perabots\Final\chatgpt\Phase 02 - Final Round`. List the USB ports and note the COM port for each board. Connect the Mega first.
3. Run the Mega upload below with its actual port. Then disconnect the Mega USB cable.
4. Connect the ESP32-S3 native USB port and use one of the ESP commands below. If Windows does not show the ESP port, hold BOOT and tap RST, release BOOT, then list ports again. Tap RST after a successful upload if it remains silent.
5. Disconnect USB before restoring the robot's external power connections. On a bench power-up, check that the brain reports **offline candidate 1**, checks the Mega link, and shows READY. Verify sensors and calibration before starting a run.

```powershell
Set-Location -LiteralPath 'D:\UoR\Perabots\Final\chatgpt\Phase 02 - Final Round'
$pio = 'C:\Users\Admin\.platformio\penv\Scripts\pio.exe'
& $pio device list

# Mega 2560. Replace COM7 with the Mega's port.
& $pio run -d firmware/mega_body -e mega_body -t upload --upload-port COM7

# ESP32-S3. Replace COM11 with the ESP's port. Choose one.
& $pio run -d firmware/esp32s3_brain -e esp32s3_brain_web -t upload --upload-port COM11
# & $pio run -d firmware/esp32s3_brain -e esp32s3_brain -t upload --upload-port COM11
```

Use the normal upload target to preserve ESP calibration in NVS and Mega calibration in EEPROM. Avoid a full chip erase. For a tool that accepts a single ESP image, the supplied factory binary starts at address `0x0`. The Mega file is Intel HEX.

## Offline verification

Run `bash offline-tests/run.sh` from the copied Phase 02 directory with the Webots MinGW compiler on PATH. See the saved build and test results in `offline-build`. The mission tests use saved maps and mocked movement. Actual sensor behaviour, Wi-Fi timing and claw placement require a robot test later.

Camera-only remote tile build SHA-256 `ef7113c04ed65e1fb757a01fe33f1200c1ae016ae1672ef67104c931c93a1de6`.
