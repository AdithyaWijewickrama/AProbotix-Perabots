"""Shy Robot - a little show for GuardianBot running Card Buddy (firmware/esp32s3_fun), driven from the PC.

The PC reads the robot's sensor streams (/api/sens, /api/rc) and sends spin / tilt / beeper / LEDs / OLED text.
The ROBOT enforces the limits: spin <= 0.5 rad/s on the spot (no driving), tilt 60..90 deg, stops 0.3 s after the
last command, kick guard, 3 minute limit. Ctrl-C here (or STOP / K1 / K4 on the robot) ends it.

  python shy_robot.py [robot-ip] [--check]      (--check: only a 3 s slow spin to check the remote path)

Show: wake up -> look around 360 deg with the ToF/sonar -> face the nearest thing and sniff it -> play "shy" for
60 s (hand close in front: EEK, turn away, hide; hand at the side: "that tickles" wiggle) -> say bye.
"""
import json, math, sys, time, urllib.parse, urllib.request

IP = next((a for a in sys.argv[1:] if not a.startswith("-")), "192.168.1.24")
BASE = f"http://{IP}"
BUZ, BLUE, GREEN = 0x10, 0x01, 0x02
TOF = ["front", "fl", "fr", "lf", "lr", "rf", "rr", "back"]


def get(path, **q):
    url = BASE + path + ("?" + urllib.parse.urlencode(q) if q else "")
    with urllib.request.urlopen(url, timeout=1.5) as r:
        body = r.read().decode()
    return json.loads(body) if body.startswith("{") else body


S = {}


def rc(w=0.0, tilt=None, out=0, l1=None, l2=None):
    """One command; returns the sensor frame. Call it at ~10 Hz or the robot stops by itself."""
    global S
    q = {"w": f"{w:.3f}", "out": out}
    if tilt is not None: q["tilt"] = f"{tilt:.1f}"
    if l1 is not None: q["l1"] = l1[:21]
    if l2 is not None: q["l2"] = l2[:21]
    for _ in range(3):
        try:
            S = get("/api/rc", **q)
            if S.get("state") != "REMOTE":
                raise SystemExit(f"robot left remote mode ({S.get('state')}) - stopped on the robot")
            return S
        except (OSError, ValueError):
            time.sleep(0.05)
    raise SystemExit("robot not answering")


def hold(sec, **kw):
    t0 = time.time()
    while time.time() - t0 < sec:
        rc(**kw); time.sleep(0.1)


def front_mm():
    t = S["tof"]
    return min(t[0], t[1], t[2], S["us"] if S["us"] > 40 else 2500)


def turn_by(deg, wmax=0.4, l1=None, l2=None, tilt=None, out=0, timeout=8):
    """Turn on the spot by deg (+ = left / CCW) using the gyro heading."""
    rc(0, l1=l1, l2=l2, tilt=tilt, out=out)
    target = S["yaw"] + deg
    t0 = time.time()
    while time.time() - t0 < timeout:
        e = target - S["yaw"]
        if abs(e) < 3:
            break
        w = max(-wmax, min(wmax, 1.5 * math.radians(e)))
        if abs(w) < 0.22: w = math.copysign(0.22, w)
        rc(w, tilt=tilt, out=out); time.sleep(0.1)
    hold(0.4, tilt=tilt)
    return target - S["yaw"]


def say(l1, l2=""):
    print(f"  OLED> {l1} | {l2}")
    rc(0, l1=l1, l2=l2)


def beeps(n, on=0.07, off=0.07, leds=GREEN, tilt=None):
    for _ in range(n):
        hold(on, out=BUZ | leds, tilt=tilt); hold(off, out=0, tilt=tilt)


def main():
    print(f"Shy Robot -> {BASE}")
    print("robot says:", get("/api/remote", on=1))
    time.sleep(0.3)
    rc(0, tilt=80, l1="REMOTE: PC here", l2="hello!")
    print(f"battery {S['vbat']/1000:.2f} V, heading {S['yaw']:.0f} deg, ToF {dict(zip(TOF, S['tof']))}, sonar {S['us']} mm")

    if "--check" in sys.argv:
        say("REMOTE CHECK", "slow spin 3 s")
        y0 = S["yaw"]
        hold(3.0, w=0.3)
        hold(1.0)
        print(f"check: turned {S['yaw']-y0:+.0f} deg in 3 s at 0.3 rad/s (expect about +45), kicks {S['kicks']}")
        say("CHECK DONE", f"{S['yaw']-y0:+.0f} deg")
        hold(1.0); get("/api/remote", on=0); return

    # 1. wake up
    say("*yawn*", "where am I?")
    for t in (88, 70, 88, 70, 80):
        hold(0.35, tilt=t)
    beeps(2)

    # 2. look around: one slow 360 with the front ToF + sonar
    say("SCANNING...", "nobody move")
    y0 = S["yaw"]; scan = []
    while S["yaw"] - y0 < 355:
        rc(0.4, tilt=80, out=BLUE if int(time.time() * 4) % 2 else 0)
        scan.append((S["yaw"] - y0, front_mm()))
        done = int((S["yaw"] - y0) / 3.6)
        rc(0.4, l2=f"{done:3d}%  near {front_mm():4d}mm")
        time.sleep(0.1)
    hold(0.6)
    near = min(scan, key=lambda a: a[1])
    print(f"scan: {len(scan)} readings, nearest thing {near[1]} mm at {near[0]:.0f} deg")
    far = [a for a in scan if a[1] >= 1200]
    print(f"      open directions (>1.2 m): {len(far)} of {len(scan)}")

    # 3. face the nearest thing and sniff it
    back = (near[0] - (S["yaw"] - y0) + 180) % 360 - 180
    say("ooh, what's that?", f"{near[1]} mm away")
    turn_by(back, l1="ooh, what's that?", tilt=80)
    for t in (90, 84, 90, 84, 90):
        hold(0.25, tilt=t, l1="*sniff sniff*", l2=f"{front_mm()} mm")
    beeps(1, on=0.3)

    # 4. shy game, 60 s
    say("I'm shy...", "don't come close!")
    print("shy game: put a hand within 12 cm in front (EEK) or at the side (tickle). 60 s.")
    t_end = time.time() + 60; eeks = tickles = 0; home = S["yaw"]
    while time.time() < t_end:
        rc(0, tilt=80, l1="I'm shy...", l2=f"{int(t_end-time.time()):2d}s  front {min(front_mm(),999):3d}mm")
        t = S["tof"]
        if front_mm() < 120:
            eeks += 1
            away = 45 if t[2] < t[1] else -45           # hand more on the right -> turn left, and back
            print(f"  EEK #{eeks}: something {front_mm()} mm in front -> turning {'left' if away > 0 else 'right'}")
            beeps(4, on=0.05, off=0.04, leds=BLUE)
            turn_by(away, wmax=0.5, l1="EEK!!", l2="don't touch me!", tilt=62, out=BLUE)
            hold(1.5, tilt=62, l1="*hiding*", l2="...", out=0)
            hold(1.0, tilt=75, l1="...is it gone?", l2="*peek*")
            turn_by(home - S["yaw"], wmax=0.3, l1="...is it gone?", l2="*peek*", tilt=80)
        elif min(t[3], t[5]) < 100:
            tickles += 1
            side = "left" if t[3] < t[5] else "right"
            print(f"  tickle #{tickles}: hand at the {side} side ({min(t[3], t[5])} mm)")
            for k in range(4):
                w = 0.45 if k % 2 == 0 else -0.45
                hold(0.35, w=w, tilt=70 if k % 2 else 85, out=BUZ | GREEN if k % 2 == 0 else BLUE,
                     l1="hee hee hee!", l2="that tickles!")
            hold(0.5, tilt=80)
            turn_by(home - S["yaw"], wmax=0.3, tilt=80, l1="phew", l2="")
        time.sleep(0.1)

    # 5. bye
    print(f"shy game over: {eeks} eeks, {tickles} tickles, kicks {S['kicks']}")
    say("that was fun!", f"{eeks} eek {tickles} tickle")
    beeps(3, leds=GREEN | BLUE)
    for t in (90, 70, 90):
        hold(0.3, tilt=t)
    say("bye!", "(back to Card Buddy)")
    hold(1.0)
    get("/api/remote", on=0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Ctrl-C: stopping")
    finally:
        try:
            get("/api/remote", on=0)
        except Exception:
            pass
