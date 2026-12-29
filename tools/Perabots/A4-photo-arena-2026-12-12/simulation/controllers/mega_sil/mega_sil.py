"""
mega_sil.py - software-in-the-loop test of the REAL robot firmware.

This Webots controller plays the part of the Arduino Mega (firmware/mega_body):
every 16 ms it sends a binary Telemetry frame (firmware/mega_body/protocol.h) to
the ESP32-S3 brain - compiled for the PC by firmware/sil/build_sil.sh - and
applies the Command frame the brain sends back (wheel speeds, servos, LEDs).
It also plays the brain's OV7670 camera task: every 4th step it sends
the 48x32 camera grid as an RGB565 'V' frame, one frame late (real latency).
So the exact C++ that will be flashed to the ESP32-S3 drives the simulated robot.

Use: build the brain (firmware/sil/build_sil.sh), set the robot's controller to
"mega_sil" (controllerArgs "section3" = hold CAL+START for a Section 3 restart).

Section 1 study (9 Dec 2026), controllerArgs (robot node with supervisor TRUE, see simulation/tools/sil_s1.py):
  s1only      stop the run (and quit Webots) when the brain logs "section 1 done"
  tmax=<s>    give up after this many simulated seconds
  tag=<name>  write sil_runs/<name>.log (brain log) and sil_runs/<name>.csv (brain pose vs true pose, 4 per s)
  wslip=<f>   wheels report f x the real turn (f > 1 = slipping/pinned wheels that spin faster than the robot moves)
  brain=<exe> brain binary in firmware/sil (default brain_sil[.exe]; e.g. brain_sil_robot.exe = -DSIL_ROBOT build)
  acc= brk= tacc= tw=   motion prefs for the brain (as the web page sliders save them), written to sil_runs/<tag>.prefs
  cpr=                encoder counts per wheel turn for both the emulated Mega and brain prefs (requires tag)
Works on Linux and on Windows (brain_sil.exe from Webots' MinGW; the camera pipe goes over an inherited handle).
"""
import json
import math
import os
import queue
import struct
import subprocess
import sys
import threading
from controller import Supervisor

HERE = os.path.dirname(os.path.abspath(__file__))
BRAIN = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'firmware', 'sil',
                                      'brain_sil.exe' if os.name == 'nt' else 'brain_sil'))
TELE = struct.Struct('<Iiiff2H8H8H4H4HHBBB')     # firmware/mega_body/protocol.h (v4.0)
CMD = struct.Struct('<hhBBBB')
ENC_CPR, R_WHEEL = 613.0, 0.0215       # 9 Dec 2026: the brain's ENC_CPR (config.h) is 613 now (was 2800 for the old motors)
# ---- v4.3 claw: servo degrees -> model (same defaults as esp32s3_brain/config.h)
GRIP_OPEN_DEG, GRIP_CLOSED_DEG, LIFT_DOWN_DEG, LIFT_UP_DEG = 35, 0, 0, 20   # 7 Dec 2026 limits
JAW_OPEN_RAD, JAW_CLOSED_RAD = -0.262, 0.035


def claw_from_servos(sl, sr, g=(GRIP_OPEN_DEG, GRIP_CLOSED_DEG, LIFT_DOWN_DEG, LIFT_UP_DEG)):
    """(left jaw rad, lift m) from the grip servo (L) and lift servo (R) angles. Both are linear between the saved
    end points (7 Dec 2026: the lift servo only travels 0..20 deg, so DOWN..UP maps straight to 0..15 mm)."""
    f = max(0.0, min(1.0, (sl - g[0]) / float(g[1] - g[0] or 1)))
    jaw = JAW_OPEN_RAD + f * (JAW_CLOSED_RAD - JAW_OPEN_RAD)
    h = 0.015 * (sr - g[2]) / float(g[3] - g[2] or 1)
    return jaw, max(0.0, min(0.015, h))

robot = Supervisor()
me = robot.getSelf()                          # None when the robot node has supervisor FALSE (no true pose then)
ARGS = dict(a.split('=', 1) if '=' in a else (a, '1') for a in sys.argv[1:])
S1ONLY = 's1only' in ARGS
TMAX = float(ARGS.get('tmax', '0'))
TAG = ARGS.get('tag')
WSLIP = float(ARGS.get('wslip', '1'))
if 'brain' in ARGS:
    BRAIN = os.path.join(os.path.dirname(BRAIN), ARGS['brain'])
PREFS = {k: float(ARGS[k]) for k in ('acc', 'brk', 'tacc', 'tw', 'cpr') if k in ARGS}
if 'cpr' in PREFS:
    if not TAG or not 100 < PREFS['cpr'] <= 20000:
        raise ValueError("Choose a valid encoder CPR and a tag for the shared brain preferences.")
    ENC_CPR = PREFS['cpr']
# Field Kit headless layout proxy for the 4x4 floor camera when Webots returns a zero frame.
MAZE_TILES = None
if "floor-layout" in ARGS:
    with open(ARGS["floor-layout"], encoding="utf-8") as layout_stream:
        MAZE_TILES = json.load(layout_stream)["maze"]["tiles"]
TS = int(robot.getBasicTimeStep())
dev = robot.getDevice
lm, rm = dev('left_wheel_motor'), dev('right_wheel_motor')
for m in (lm, rm):
    m.setPosition(float('inf'))
    m.setVelocity(0)
le, re_ = dev('left_wheel_sensor'), dev('right_wheel_sensor')
imu, gyro = dev('imu'), dev('gyro')
US = [dev('us_front')]                       # v4.5: no back sonar (mega_body reports 2500 mm)
TOF = [dev(n) for n in ('tof_front', 'tof_fl', 'tof_fr', 'tof_lf', 'tof_lr', 'tof_rf', 'tof_rr', 'tof_back')]
GS = [dev('gs%d' % i) for i in range(8)]
tf = dev('tcs_floor')                        # v4.5: no front TCS3200 (mega_body reports zeros)
cam = dev('cam')
cam.enable(TS)
cam_hi, cam_tilt = dev('cam_hi'), dev('cam_tilt')     # Fix 4: board-look grid and the tilt servo on the S3's GPIO21
tilt_up = False
for d in [le, re_, imu, gyro, tf] + US + TOF + GS:
    d.enable(TS)
gl, gr = dev('grip_left'), dev('grip_right')
lift = dev('claw_lift')
led_b, led_g = dev('led_blue'), dev('led_green')

section3 = 'section3' in sys.argv[1:]
RUNS = os.path.join(HERE, 'sil_runs')
if TAG:
    os.makedirs(RUNS, exist_ok=True)
log = open(os.path.join(RUNS, TAG + '.log') if TAG else os.path.join(HERE, 'sil_log.txt'), 'w')
# The judge can end Webots before this controller closes its trace.
trace = open(os.path.join(RUNS, TAG + '.csv'), 'w', buffering=1) if TAG else None
benv = dict(os.environ)
if TAG:                                      # fresh prefs per run (sil_prefs.bin format of firmware/sil/Preferences.h)
    benv['SIL_MAP'] = os.path.join(RUNS, TAG + '.map')
    benv['SIL_PREFS'] = os.path.join(RUNS, TAG + '.prefs')
    with open(benv['SIL_PREFS'], 'wb') as f:
        for k, v in sorted(PREFS.items()):
            f.write(b'%s 4\n' % k.encode() + struct.pack('<f', v) + b'\n')
if trace:
    trace.write('t_sim,brain_t,brain_x,brain_y,brain_yaw_deg,true_x,true_y,true_yaw_deg,err_m,tof_front,tof_back,wheel_mm\n')
cam_r, cam_w = os.pipe()                     # camera stream: the brain reads fd SIL_CAM_FD
if os.name == 'nt':                          # Windows: no pass_fds; hand the pipe's HANDLE to the child
    import msvcrt
    h = msvcrt.get_osfhandle(cam_r)
    os.set_handle_inheritable(h, True)
    si = subprocess.STARTUPINFO()
    si.lpAttributeList = {'handle_list': [h]}
    brain = subprocess.Popen([BRAIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             cwd=HERE, bufsize=0, startupinfo=si, env=dict(benv, SIL_CAM_FD=str(h)))
else:
    brain = subprocess.Popen([BRAIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             cwd=HERE, bufsize=0, pass_fds=(cam_r,), env=dict(benv, SIL_CAM_FD=str(cam_r)))
os.close(cam_r)
bpose = [None]                               # newest pose (t, x, y, yaw) from the brain ('P' frames on the link)
s1done = [None]                              # the brain's "section 1 done" line


def brain_log():
    """The brain's Serial log (stderr): copy to the log file, keep its pose, spot the end of Section 1."""
    for raw in iter(brain.stderr.readline, b''):
        line = raw.decode('ascii', 'replace').rstrip()
        log.write(line + '\n')
        log.flush()
        if 'maze-console' in ARGS and ('S2_' in line or 'section 2 maze done' in line or 'maze incomplete' in line or '[S3]' in line):
            print(line, flush=True)
        if 'section 1 done' in line or 'SECTION 1 finished' in line:
            s1done[0] = line


threading.Thread(target=brain_log, daemon=True).start()


def true_pose():
    if not me:
        return None
    x, y, _ = me.getPosition()
    m = me.getOrientation()
    return x, y, math.atan2(m[3], m[0])


def trace_row():
    tp, bp = true_pose(), bpose[0]
    if not (trace and tp and bp):
        return None
    err = math.hypot(tp[0] - bp[1], tp[1] - bp[2])
    trace.write('%.3f,%.3f,%.4f,%.4f,%.1f,%.4f,%.4f,%.1f,%.4f,%d,%d,%.0f\n' % (robot.getTime(), bp[0], bp[1], bp[2],
                math.degrees(bp[3]), tp[0], tp[1], math.degrees(tp[2]), err, TOF[0].getValue(), TOF[7].getValue(),
                1000 * R_WHEEL * (le.getValue() + re_.getValue()) / 2))
    return err
cam_seq = 0
cam_pending = None
camera_out = queue.Queue(maxsize=1)


def write_camera():
    # A board-look packet can exceed an OS pipe buffer. Keep pipe backpressure
    # off the Webots step loop, which must keep sending telemetry to the brain.
    try:
        while True:
            remaining = memoryview(camera_out.get())
            while remaining:
                remaining = remaining[os.write(cam_w, remaining):]
    except OSError:
        pass  # The brain closed the pipe.
    finally:
        os.close(cam_w)


threading.Thread(target=write_camera, daemon=True).start()


def cam_frame(c=None, kind='V'):
    """Webots BGRA image -> 'V' (48x32) or 'W' (96x64 board look) frame with little-endian RGB565 pixels."""
    global cam_seq
    img = (c or cam).getImage()
    if not img:
        return b''
    out = bytearray()
    for i in range(0, len(img), 4):
        b, g, r = img[i], img[i + 1], img[i + 2]
        v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        out += bytes((v & 0xFF, v >> 8))
    hdr = bytes([0xA5, 0x5A, ord(kind), cam_seq & 0xFF, len(out) & 0xFF, len(out) >> 8])
    cam_seq += 1
    s = (sum(hdr[2:]) + sum(out)) & 0xFF
    return hdr + bytes(out) + bytes([s])


def rgb(cam):
    img = cam.getImage()
    w, h = cam.getWidth(), cam.getHeight()
    r = g = b = 0
    for y in range(h):
        for x in range(w):
            r += cam.imageGetRed(img, w, x, y)
            g += cam.imageGetGreen(img, w, x, y)
            b += cam.imageGetBlue(img, w, x, y)
    n = w * h
    r, g, b = r // n, g // n, b // n
    return [r, g, b, r + g + b]


def floor_sample():
    values = rgb(tf)
    if values[-1] or MAZE_TILES is None:
        return values
    pose = true_pose()
    if pose is None:
        return values
    x, y, a = pose
    # Sensor position in the robot frame. Return RGBC only; no cell labels go to the brain.
    x += .021 * math.cos(a) + .001 * math.sin(a)
    y += .021 * math.sin(a) - .001 * math.cos(a)
    c, r = math.floor((x - .095) / .25), math.floor((y - 1.33) / .25)
    if not (0 <= c < 9 and 0 <= r < 4):
        return values
    colour = MAZE_TILES.get(f"{c},{r}", "FLOOR")
    if (c, r) == (8, 3):
        colour = "RED"
    red, green, blue = {"BLUE": (38, 53, 127), "GREEN": (55, 111, 43),
                        "FLOOR": (18, 21, 23), "RED": (160, 34, 22)}[colour]
    return [red, green, blue, red + green + blue]


def frame(t, payload):
    s = (t + len(payload) + sum(payload)) & 0xFF
    return bytes([0xA5, 0x5A, t, len(payload)]) + payload + bytes([s])


rx = bytearray()


def set_tilt(rad):
    global tilt_up
    if cam_tilt:
        cam_tilt.setPosition(max(-0.506, min(0.0, rad)))
    up = rad < -0.05
    if up and not tilt_up and cam_hi:
        cam_hi.enable(TS)
    if not up and tilt_up and cam_hi:
        cam_hi.disable()
    tilt_up = up


def read_commands():
    """Block until at least one Command frame has arrived; return the newest one."""
    global rx
    newest = None
    while True:
        while True:                                   # parse every complete frame in the buffer
            i = rx.find(b'\xa5\x5a')
            if i < 0:
                rx = rx[-1:]
                break
            rx = rx[i:]
            if len(rx) < 5 + CMD.size:
                break
            t, n = rx[2], rx[3]
            if t == 0x58 and n == 42:                 # OLED text from the brain: show it in the console
                if len(rx) < 47:
                    break
                txt = bytes(rx[4:46]).decode('ascii', 'replace')
                print('OLED | %s | %s' % (txt[:21].rstrip(), txt[21:].rstrip()), flush=True)
                rx = rx[47:]
                continue
            if t == 0x50 and n == 16:                # SIL only: the brain's pose (t, x, y, yaw), firmware/sil/main.cpp
                if len(rx) < 21:
                    break
                if (t + n + sum(rx[4:20])) & 0xFF == rx[20]:
                    bpose[0] = list(struct.unpack('<4f', bytes(rx[4:20])))
                rx = rx[21:]
                continue
            if t == 0x53 and n == 2:                 # Fix 4: tilt servo angle from the S3 (its own pin, not the Mega)
                if len(rx) < 7:
                    break
                if (t + n + rx[4] + rx[5]) & 0xFF == rx[6]:
                    set_tilt(struct.unpack('<h', bytes(rx[4:6]))[0] / 1000.0)
                rx = rx[7:]
                continue
            if t != 0x43 or n != CMD.size:
                rx = rx[2:]
                continue
            body = bytes(rx[4:4 + n])
            if (t + n + sum(body)) & 0xFF == rx[4 + n]:
                newest = CMD.unpack(body)
            rx = rx[5 + n:]
        if newest is not None:
            return newest
        chunk = os.read(brain.stdout.fileno(), 4096)
        if not chunk:
            return None
        rx += chunk


enc0 = [0.0, 0.0]
yaw0 = 0.0
yaw_unwrapped = 0.0
prev_yaw = None
last_ctl = 0
k = 0
while robot.step(TS) != -1:
    k += 1
    y = imu.getRollPitchYaw()[2]
    if prev_yaw is not None:
        yaw_unwrapped += (y - prev_yaw + math.pi) % (2 * math.pi) - math.pi
    prev_yaw = y
    btn = 1 if 125 <= k < 138 and not section3 else 0   # K1 = START
    if section3 and 10 <= k < 16:
        btn |= 4                                      # K3 = Section 3 restart
    ticks = [int(WSLIP * (le.getValue() - enc0[0]) / (2 * math.pi) * ENC_CPR), int(WSLIP * (re_.getValue() - enc0[1]) / (2 * math.pi) * ENC_CPR)]
    us = [min(2500, int(d.getValue())) for d in US] + [2500]   # [front, back = none]
    tof = [max(30, min(1200, int(d.getValue()))) for d in TOF]
    # QTR-8RC: decay time in us, short on white, long (2500) on black; the model reads 0..1023 white-high
    line = [int(2500 - 2.2 * max(0, min(1023, d.getValue()))) for d in GS]
    floor_period = 3 if MAZE_TILES is not None else 2
    flags = 0x02 | 0x08 | (0x04 if k % floor_period == 0 else 0)
    p = TELE.pack(k * TS, ticks[0], ticks[1], yaw_unwrapped - yaw0, gyro.getValues()[2],
                  *us, *tof, *line, *floor_sample(), 0, 0, 0, 0, 12000, btn, flags, k & 0xFF)
    if k % 4 == 0:
        if cam_pending:
            try:
                camera_out.put_nowait(cam_pending)
            except queue.Full:
                pass  # Drop a whole frame rather than delaying motor telemetry.
        cam_pending = cam_frame()
        if tilt_up and cam_hi:                        # the camera task makes a 96x64 grid while the board look asks
            cam_pending += cam_frame(cam_hi, 'W')
    try:
        brain.stdin.write(frame(0x54, p))
    except BrokenPipeError:
        break
    c = read_commands()
    if c is None:
        break
    vl, vr, sl, sr, out, ctl = c
    if ctl & 1 and not last_ctl & 1:
        enc0 = [le.getValue(), re_.getValue()]
        yaw0 = yaw_unwrapped
    last_ctl = ctl
    lm.setVelocity(max(-31, min(31, vl / 1000.0 / R_WHEEL)))
    rm.setVelocity(max(-31, min(31, vr / 1000.0 / R_WHEEL)))
    jaw, h = claw_from_servos(sl, sr)
    gl.setPosition(jaw)
    gr.setPosition(-jaw)
    lift.setPosition(h)
    led_b.set(1 if out & 1 else 0)
    led_g.set(1 if out & 2 else 0)
    if k % 16 == 0:
        trace_row()
    if (S1ONLY and s1done[0]) or (TMAX and robot.getTime() > TMAX):
        err = trace_row()
        tp, bp = true_pose(), bpose[0]
        res = 'S1RESULT tag=%s t=%.1f done=%s brain=(%.3f,%.3f,%.0f) true=(%.3f,%.3f,%.0f) err=%.3f' % (
            TAG, robot.getTime(), 'yes' if s1done[0] else 'TIMEOUT', bp[1], bp[2], math.degrees(bp[3]),
            tp[0], tp[1], math.degrees(tp[2]), err if err is not None else -1)
        print(res, flush=True)
        log.write(res + '\n')
        log.flush()
        if trace:
            trace.close()
        brain.kill()
        robot.simulationQuit(0)
        break
brain.kill()
