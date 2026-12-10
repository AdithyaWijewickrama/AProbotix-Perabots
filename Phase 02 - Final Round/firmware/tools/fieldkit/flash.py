"""Local USB firmware staging and verified one-board flash operations."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from arena import ROOT, DATA

PIO = Path.home() / ".platformio"
USB = DATA / "usb"
ESP_PARTITIONS = ("0x0000", "0x8000", "0xe000", "0x10000")
ESP_FILES = ("bootloader.bin", "partitions.bin", "boot_app0.bin", "firmware.bin")
TARGETS = ("esp-competition", "esp-practice", "mega")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage():
    manifest = {}
    for target, env in (("esp-competition", "esp32s3_brain"), ("esp-practice", "esp32s3_testbench")):
        folder = USB / target
        folder.mkdir(parents=True, exist_ok=True)
        build = ROOT / "firmware" / env / ".pio" / "build" / env
        boot = PIO / "packages" / "framework-arduinoespressif32" / "tools" / "partitions" / "boot_app0.bin"
        for name in ESP_FILES:
            shutil.copy2(boot if name == "boot_app0.bin" else build/name, folder/name)
        manifest[target] = {name:sha(folder/name) for name in ESP_FILES}
        if target == "esp-competition":
            shutil.copy2(build/"firmware.factory.bin", ROOT/"offline-release"/"guardianbot-esp32s3-competition-897.factory.bin")
    folder = USB / "mega"
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT/"offline-release"/"guardianbot-mega-6v-897cpr.hex",folder/"firmware.hex")
    manifest["mega"] = {"firmware.hex":sha(folder/"firmware.hex")}
    (USB/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    return manifest


def ports():
    from serial.tools.list_ports import comports
    return [{"port":p.device,"description":p.description,"vid":p.vid,"pid":p.pid} for p in comports()]


def flash(target, port, folder):
    if target not in TARGETS:
        raise ValueError("Select one of the staged firmware targets.")
    connected = ports()
    ids = (0x2341,0x0042) if target == "mega" else (0x303A,0x1001)
    if len(connected) != 1 or (connected[0]["vid"],connected[0]["pid"]) != ids or connected[0]["port"] != port:
        raise RuntimeError("Connect just the expected Arduino Mega or Espressif native USB device and refresh the port list.")
    package = USB / target
    manifest = json.loads((USB/"manifest.json").read_text(encoding="utf-8"))
    if not all(sha(package/file) == expected for file,expected in manifest[target].items()):
        raise RuntimeError("Firmware did not match its staged checksum.")
    if target == "mega":
        tool = PIO / "packages" / "tool-avrdude"
        command = [str(tool/"avrdude.exe"),"-C",str(tool/"avrdude.conf"),"-p","atmega2560","-c","wiring","-P",port,
                   "-b","115200","-D","-U","flash:w:firmware.hex:i"]
    else:
        command = [str(PIO/"penv"/"Scripts"/"esptool.exe"),"--chip","esp32s3","--port",port,"--baud","921600",
                   "--before","default-reset","--after","hard-reset","write-flash","-z","--flash-mode","dio",
                   "--flash-freq","80m","--flash-size","detect"]
        for addr, file in zip(ESP_PARTITIONS,ESP_FILES):
            command.extend([addr,str(package/file)])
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
    return {"verified":True,"target":target,"port":port}
