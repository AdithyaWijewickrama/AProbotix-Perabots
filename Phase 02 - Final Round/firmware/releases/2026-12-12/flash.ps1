# Flash one competition image to the ESP32-S3 brain over USB (12 Dec 2026).
# Usage (PowerShell, from this folder):
#   .\flash.ps1 A_9dc08b5_floor_signals            -> app only, port COM14 (keeps the saved calibration)
#   .\flash.ps1 G3_c2c1536_keys_floor -Port COM15
#   .\flash.ps1 A_9dc08b5_floor_signals -Full      -> bootloader + partitions + boot_app0 + app (blank or unknown S3)
# Close every serial monitor first. If it cannot connect: hold BOOT, tap RST, release BOOT, run it again (COM14).
param(
  [Parameter(Mandatory = $true)][string]$Image,
  [string]$Port = "COM14",
  [switch]$Full
)
$ErrorActionPreference = "Stop"
$dir = Join-Path $PSScriptRoot $Image
if (-not (Test-Path (Join-Path $dir "firmware.bin"))) { throw "No firmware.bin in $dir" }
$py = "D:\Programs\PlatformIO\penv\Scripts\python.exe"
$tool = "D:\Programs\PlatformIO\packages\tool-esptoolpy"   # the esptool package is in this folder
$env:PYTHONIOENCODING = "utf-8"
Push-Location $tool
try {
  if ($Full) {
    & $py -m esptool --chip esp32s3 --port $Port --baud 921600 write-flash `
      0x0 (Join-Path $dir "bootloader.bin") 0x8000 (Join-Path $dir "partitions.bin") `
      0xe000 (Join-Path $PSScriptRoot "boot_app0.bin") 0x10000 (Join-Path $dir "firmware.bin")
  } else {
    & $py -m esptool --chip esp32s3 --port $Port --baud 921600 write-flash 0x10000 (Join-Path $dir "firmware.bin")
  }
} finally { Pop-Location }
Write-Host "Done if you saw 'Hash of data verified'. Unplug USB; tap RST if the OLED stays dark."
