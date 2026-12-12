"""Local USB firmware staging and verified one-board flash operations."""
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess

from arena import ROOT
from competition import ESP_REGIONS, USB, package_parts, read_catalog

# PlatformIO core: PLATFORMIO_CORE_DIR (team PC: D:\Programs\PlatformIO), else the default ~/.platformio
PIO = Path(os.environ.get("PLATFORMIO_CORE_DIR") or Path.home() / ".platformio")
EXIT_WEB = {
    "target": "esp-exit-web",
    "image": "guardianbot-esp32s3-section1-exit-camera.factory.bin",
    "sha256": "a302c965a7559e67434dfc21a50f6b9cabe43e47daeb722140bb868c0783aefe",
}
# Known boards by chip MAC (esptool prints it). 11 Dec 2026: a flash went to another S3 on COM19 unnoticed.
KNOWN_ESP = {"68:9d:d2:c1:48:38": "robot S3"}
TARGETS = ("esp-exit-autonomous", "esp-exit-web", "esp-competition", "esp-competition-baseline", "esp-practice", "mega")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage():
    manifest = {}
    for build in (*read_catalog()["builds"].values(), EXIT_WEB):
        if not build.get("target"):
            continue
        try:
            parts = package_parts(build)
        except FileNotFoundError:
            continue
        target = build["target"]
        folder = USB / target
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in parts.items():
            (folder / name).write_bytes(data)
        manifest[target] = {name:sha(folder/name) for name in parts}
    folder = USB / "esp-practice"
    folder.mkdir(parents=True, exist_ok=True)
    build = ROOT / "firmware" / "esp32s3_testbench" / ".pio" / "build" / "esp32s3_testbench"
    boot = PIO / "packages" / "framework-arduinoespressif32" / "tools" / "partitions" / "boot_app0.bin"
    for name in ESP_REGIONS:
        shutil.copy2(boot if name == "boot_app0.bin" else build/name, folder/name)
    manifest["esp-practice"] = {name:sha(folder/name) for name in ESP_REGIONS}
    folder = USB / "mega"
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT/"offline-release"/"guardianbot-mega-6v-897cpr.hex",folder/"firmware.hex")
    manifest["mega"] = {"firmware.hex":sha(folder/"firmware.hex")}
    temporary = USB / "manifest.tmp"
    temporary.write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    temporary.replace(USB / "manifest.json")
    return manifest


def ports():
    from serial.tools.list_ports import comports
    return [{"port":p.device,"description":p.description,"vid":p.vid,"pid":p.pid}
            for p in comports() if p.vid is not None]


def flash(target, port, folder, manual_boot=False):
    if target not in TARGETS:
        raise ValueError("Select one of the staged firmware targets.")
    connected = ports()
    ids = (0x2341,0x0042) if target == "mega" else (0x303A,0x1001)
    if len(connected) != 1 or (connected[0]["vid"],connected[0]["pid"]) != ids or connected[0]["port"] != port:
        raise RuntimeError("Connect just the expected Arduino Mega or Espressif native USB device and refresh the port list.")
    package = USB / target
    manifest = json.loads((USB/"manifest.json").read_text(encoding="utf-8"))
    files = manifest.get(target, {})
    required = {"firmware.hex"} if target == "mega" else ESP_REGIONS.keys()
    if files.keys() != required or not all(sha(package/file) == expected for file,expected in files.items()):
        raise RuntimeError("Firmware did not match its staged checksum.")
    if target == "mega":
        tool = PIO / "packages" / "tool-avrdude"
        command = [str(tool/"avrdude.exe"),"-C",str(tool/"avrdude.conf"),"-p","atmega2560","-c","wiring","-P",port,
                   "-b","115200","-D","-U","flash:w:firmware.hex:i"]
    else:
        # Manual download mode (BOOT + RST by hand) is the one that works on the robot's S3 native USB (11 Dec).
        # watchdog-reset starts the new app by itself afterwards (no-reset left it "Staying in bootloader" until
        # RST was tapped). The USB port number can change when the app starts.
        reset = ["--before","no-reset","--after","watchdog-reset","--baud","460800"] if manual_boot else [
            "--before","default-reset","--after","hard-reset","--baud","921600"]
        command = [str(PIO/"penv"/"Scripts"/"esptool.exe"),"--chip","esp32s3","--port",port,*reset,
                   "write-flash","-z","--flash-mode","dio",
                   "--flash-freq","80m","--flash-size","detect"]
        for file, (address, _size) in ESP_REGIONS.items():
            command.extend([hex(address),str(package/file)])
    log = folder / "usb.log"
    with log.open("wb") as stream:
        code = subprocess.run(command, cwd=package, stdout=stream, stderr=subprocess.STDOUT, timeout=120,
                              env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")).returncode
    if code:
        raise RuntimeError("USB flashing did not finish. Read usb.log before trying again.")
    text = log.read_text(encoding="utf-8",errors="replace")
    verified = "bytes of flash verified" in text if target == "mega" else text.count("Hash of data verified") >= 4
    if not verified:
        raise RuntimeError("The uploader did not confirm flash verification.")
    result = {"verified":True,"target":target,"port":port}
    if target != "mega":
        result.update(esp_board(text))
        result["restart"] = "watchdog reset: the app starts by itself" if manual_boot else "hard reset"
    return result


def esp_board(text):
    """Chip MAC from the esptool output and whether it is a known board."""
    found = re.search(r"MAC:\s*([0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5})", text)
    mac = found.group(1).lower() if found else None
    return {"mac":mac, "board":KNOWN_ESP.get(mac, "unknown board, not the robot S3" if mac else "MAC not found in the log")}
