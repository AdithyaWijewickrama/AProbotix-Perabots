#!/usr/bin/env python3
"""GuardianBot v4.6 - automatic hardware test runner (Windows / Linux / macOS).

Finds the Mega and the ESP32-S3 on USB, uploads the self-test sketches with PlatformIO, sends the test commands,
and writes everything to hw_test_log.txt next to this file.

Run it from VS Code (open this file, press the Run button) or:  python hw_test_runner.py [options]
  --stages mega,s3,link   which parts to run (default: all three)
  --no-upload             skip the uploads (the sketches are already on the boards)
  --motion                also run the moving tests: Mega 10 (claw servos 0-35 / 0-20) and 9 (motors, WHEELS IN THE AIR)
  --mega COMx --s3 COMy   force the ports

Nothing moves unless --motion is given. The "link" stage uploads mega_body to the Mega (motors stay off: no brain commands).
"""
import argparse, datetime, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.dirname(HERE)
LOG_PATH = os.path.join(HERE, "hw_test_log.txt")
PENV = os.path.join(os.path.expanduser("~"), ".platformio", "penv")
PENV_PY = os.path.join(PENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(PENV, "bin", "python")

try:
    import serial                      # pyserial
    import serial.tools.list_ports
except ImportError:                    # use PlatformIO's own Python, which always has pyserial
    if os.path.exists(PENV_PY) and os.path.abspath(sys.executable) != os.path.abspath(PENV_PY):
        sys.exit(subprocess.call([PENV_PY, os.path.abspath(__file__)] + sys.argv[1:]))
    sys.exit("pyserial missing: pip install pyserial")

_log = open(LOG_PATH, "w", encoding="utf-8", errors="replace")


def log(s=""):
    print(s, flush=True)
    _log.write(s + "\n")
    _log.flush()


def find_pio():
    for c in (shutil.which("pio"), shutil.which("platformio"),
              os.path.join(PENV, "Scripts", "pio.exe"), os.path.join(PENV, "bin", "pio")):
        if c and os.path.exists(c):
            return c
    return None


def find_ports(force_mega, force_s3):
    mega = force_mega
    s3 = force_s3
    log("USB serial ports:")
    for p in serial.tools.list_ports.comports():
        vid = p.vid or 0
        pid = p.pid or 0
        log(f"  {p.device:8s} VID {vid:04X} PID {pid:04X}  {p.description}")
        if vid == 0x303A or (vid == 0x1A86 and pid in (0x55D3, 0x55D4)):  # S3 native USB, or the devkit's CH343
            s3 = s3 or p.device
        elif vid in (0x2341, 0x2A03, 0x0403, 0x10C4) or (vid == 0x1A86 and pid == 0x7523):
            mega = mega or p.device
    log(f"-> Mega: {mega}   ESP32-S3: {s3}")
    return mega, s3


def upload(pio, project_dir, env, port):
    log(f"\n##### upload {env} -> {port} ({os.path.relpath(project_dir, FW)})")
    t = time.time()
    cmd = [pio, "run", "-d", project_dir, "-e", env, "-t", "upload", "--upload-port", port]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    lines = p.stdout.splitlines()
    for ln in lines[-25:]:             # the tail is enough (sizes, upload result, errors)
        log("   | " + ln)
    log(f"   upload {'OK' if p.returncode == 0 else 'FAILED (code %d)' % p.returncode} in {time.time() - t:.0f} s")
    if p.returncode != 0:
        errs = [ln for ln in lines if "error" in ln.lower()][:15]
        for ln in errs:
            log("   ! " + ln)
    return p.returncode == 0


class Board:
    def __init__(self, port, name):
        self.name = name
        self.s = serial.Serial(port, 115200, timeout=0.05)
        self.buf = ""

    def read_for(self, secs, until=None):
        """Read for up to secs seconds; stop early once `until` appears in the new text."""
        t = time.time()
        got = ""
        line = ""
        while time.time() - t < secs:
            data = self.s.read(4096)
            if data:
                txt = data.decode("utf-8", errors="replace").replace("\r", "")
                got += txt
                line += txt
                while "\n" in line:
                    ln, line = line.split("\n", 1)
                    log(f"  {self.name}| {ln}")
                if until and until in got:
                    break
        if line:
            log(f"  {self.name}| {line}")
        return got

    def send(self, txt):
        log(f"\n>>> {self.name}: send {txt!r}")
        self.s.write(txt.encode())

    def close(self):
        self.s.close()


MEGA_MENU = "Type a number + Enter"


def mega_test(b, num, secs, note):
    log(f"\n===== Mega test {num}: {note}")
    b.send(f"{num}\n")
    got = b.read_for(secs, until=MEGA_MENU)
    tries = 0
    while MEGA_MENU not in got and tries < 4:       # still running: any key stops it (also answers "press Enter")
        b.send("x\n")
        got = b.read_for(6, until=MEGA_MENU)
        tries += 1


def run_mega(port, motion):
    b = Board(port, "MEGA")
    b.read_for(4, until=MEGA_MENU)                  # opening the port resets the Mega
    tests = [(1, 8, "I2C scan"), (13, 5, "battery"), (4, 6, "OLED"), (3, 12, "gyro (robot still)"),
             (2, 15, "8 x VL53L0X"), (5, 6, "front sonar"), (6, 6, "QTR-8RC"), (7, 8, "floor TCS3200"),
             (8, 5, "encoders (not turned)"), (11, 4, "keypad (not pressed)"), (12, 6, "LEDs + buzzer")]
    if motion:
        tests += [(10, 25, "claw servos GRIP 0-35, LIFT 0-20"), (9, 15, "motors - WHEELS IN THE AIR")]
    for num, secs, note in tests:
        mega_test(b, num, secs, note)
    b.close()


def run_s3(port):
    b = Board(port, "S3")
    b.read_for(5)
    for key, secs, note in [("i", 3, "chip, flash, PSRAM"), ("p", 15, "PSRAM test"), ("c", 20, "camera")]:
        log(f"\n===== S3 '{key}': {note}")
        b.send(key)
        b.read_for(secs)
        b.send("\n")                                 # stops anything still running
        b.read_for(3)
    b.close()


def run_link(port):
    b = Board(port, "S3")
    b.read_for(5)
    log("\n===== S3 'm': link test with the Mega running mega_body (12 s; nobody pressing keys)")
    b.send("m")
    b.read_for(16)
    b.send("\n")
    b.read_for(3)
    b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stages", default="mega,s3,link")
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--motion", action="store_true")
    ap.add_argument("--mega")
    ap.add_argument("--s3")
    a = ap.parse_args()
    stages = [x.strip() for x in a.stages.split(",") if x.strip()]
    log(f"GuardianBot v4.6 hardware test  {datetime.datetime.now():%Y-%m-%d %H:%M:%S}  stages={stages} "
        f"upload={not a.no_upload} motion={a.motion}  python={sys.executable}")
    pio = find_pio()
    log(f"PlatformIO: {pio}")
    mega, s3 = find_ports(a.mega, a.s3)
    sel = os.path.join(FW, "selftest")
    try:
        if "mega" in stages:
            if not mega:
                log("!! no Mega found - skipping the Mega stage")
            elif a.no_upload or (pio and upload(pio, os.path.join(sel, "mega_selftest"), "mega_selftest", mega)):
                run_mega(mega, a.motion)
        if "s3" in stages or "link" in stages:
            if not s3:
                log("!! no ESP32-S3 found - skipping the S3 stages")
            else:
                ok = a.no_upload or (pio and upload(pio, os.path.join(sel, "esp32s3_selftest"), "esp32s3_selftest", s3))
                if ok and "s3" in stages:
                    run_s3(s3)
                if ok and "link" in stages:
                    if not mega:
                        log("!! no Mega found - skipping the link stage")
                    elif a.no_upload or (pio and upload(pio, os.path.join(FW, "mega_body"), "mega_body", mega)):
                        time.sleep(3)
                        run_link(s3)
    except serial.SerialException as e:
        log(f"!! serial error: {e}  (is a serial monitor still open on that port? close it)")
    log("\nDONE")


if __name__ == "__main__":
    main()
