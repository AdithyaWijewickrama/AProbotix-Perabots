"""Serenade - GuardianBot finds a human, turns to face them and plays them a song (Card Buddy remote mode).

  python serenade.py [robot-ip]          Ctrl-C (or STOP / K1 / K4 on the robot) ends it.

How it tracks: the camera sits low and even at its highest tilt it sees mostly floor, so a person is LEGS + FEET.
The robot stands still, the PC compares camera frames (96 x 64) and looks for what MOVED; it turns on the spot to
face the movement (stop - look - turn, so its own turning is never mistaken for a person), and the front ToF /
sonar must see something within 1.5 m. Facing someone -> the song (played ON the robot in 20 ms steps: the buzzer is
an active one-pitch buzzer, so it is the RHYTHM of Jingle Bells, public domain), LEDs flash, the claw chomps on every
note (lift stays down), and it keeps turning to follow you while it plays. Then a bow.

All limits are enforced by the robot: spin <= 0.5 rad/s on the spot (no driving), tilt 60..90, stop 0.3 s after
the last command, kick guard, 3 minute limit.
"""
import json, math, struct, sys, time, urllib.parse, urllib.request

IP = next((a for a in sys.argv[1:] if not a.startswith("-")), "192.168.1.24")
BASE = f"http://{IP}"
W, H, HFOV = 96, 64, 0.90
TILT = 62                         # deg: camera as high as it goes (60 = up), sees legs further away
BEAT = 0.40                       # s per beat (150 bpm)
S = {}


def get(path, raw=False, **q):
    url = BASE + path + ("?" + urllib.parse.urlencode(q) if q else "")
    with urllib.request.urlopen(url, timeout=2) as r:
        b = r.read()
    return b if raw else (json.loads(b) if b[:1] == b"{" else b.decode())


def rc(w=0.0, tilt=TILT, out=0, l1=None, l2=None):
    global S
    q = {"w": f"{w:.3f}", "out": out, "tilt": f"{tilt:.1f}"}
    if l1 is not None: q["l1"] = l1[:21]
    if l2 is not None: q["l2"] = l2[:21]
    for _ in range(3):
        try:
            S = get("/api/rc", **q)
            if S.get("state") != "REMOTE":
                raise SystemExit(f"robot left remote mode ({S.get('state')})")
            return S
        except (OSError, ValueError):
            time.sleep(0.05)
    raise SystemExit("robot not answering")


def hold(sec, **kw):
    t0 = time.time()
    while time.time() - t0 < sec:
        rc(**kw); time.sleep(0.1)


def turn_by(deg, wmax=0.40, **kw):
    rc(0, **kw)
    target = S["yaw"] + deg
    t0 = time.time()
    while time.time() - t0 < 6:
        e = target - S["yaw"]
        if abs(e) < 3: break
        w = max(-wmax, min(wmax, 1.5 * math.radians(e)))
        if abs(w) < 0.22: w = math.copysign(0.22, w)
        rc(w, **kw); time.sleep(0.1)
    hold(0.5, **kw)                 # stand still: the camera settles before the next look


def frame():
    b = get("/api/img", raw=True)
    px = struct.unpack("<%dH" % (W * H), b[:2 * W * H])
    return [0.3 * ((v >> 11) & 31) * 255 / 31 + 0.59 * ((v >> 5) & 63) * 255 / 63 + 0.11 * (v & 31) * 255 / 31 for v in px]


def look(n=4, **kw):
    """Robot still: n frames ~0.15 s apart -> (moving pixels, centroid u, v) of the biggest change."""
    best = (0, 0, 0)
    prev = None
    for _ in range(n):
        rc(0, **kw)
        f = frame()
        if prev:
            moved = [(i % W, i // W) for i in range(W * H) if abs(f[i] - prev[i]) > 22]
            if 0 < len(moved) < 0.35 * W * H and len(moved) > best[0]:     # > 35 % = light / exposure change
                best = (len(moved), sum(m[0] for m in moved) / len(moved), sum(m[1] for m in moved) / len(moved))
        prev = f
        time.sleep(0.12)
    return best


def angle_of(u):
    return -math.degrees(math.atan((u + 0.5 - W / 2) / (W / 2) * math.tan(HFOV / 2)))   # + = left


def someone_ahead():
    t = S["tof"]
    return min(t[0], t[1], t[2], S["us"] if S["us"] > 40 else 2500)


def jingle():
    """Jingle Bells chorus rhythm (public domain, 1857) -> on/off ms list for /api/song."""
    l1 = [1, 1, 2, 1, 1, 2, 1, 1, 1.5, .5, 4]
    l2 = [1, 1, 1.5, .5, 1, 1, 1, .5, .5, 1, 1, 1, 1, 2, 2]
    ms = []
    for d in l1 + l2 + l1 + [4]:
        on = max(60, int(d * BEAT * 1000 * 0.55))
        ms += [on, int(d * BEAT * 1000) - on]
    return ms


def main():
    global S
    print(f"Serenade -> {BASE}")
    get("/api/remote", on=1); time.sleep(0.3)
    rc(0, l1="looking for", l2="a human...")
    print(f"battery {S['vbat']/1000:.2f} V. Stand 0.5-1.5 m in front of it and move your feet a little.")
    songs, t_start, last_song, quiet, song_on = 0, time.time(), 0, 0, False
    while time.time() - t_start < 150 and (songs < 2 or song_on):
        n, u, v = look()
        ahead = someone_ahead()
        if n >= 25:
            quiet = 0
            ang = angle_of(u)
            print(f"  movement: {n:4d} px at {ang:+5.1f} deg, front {ahead} mm" + ("  [song playing]" if S.get("song") else ""))
            if abs(ang) > 6:
                turn_by(ang, l1="I see you!" if not S.get("song") else "a song for you!", l2=f"{ang:+.0f} deg")
                continue
            if songs < 2 and not S.get("song") and ahead < 1500 and time.time() - last_song > 25:
                songs += 1; last_song = time.time()
                print(f"  facing a human ({ahead} mm) -> SONG #{songs}")
                rc(0, l1="a song for you!", l2="*jingle jingle*")
                S = get("/api/song", n=",".join(map(str, jingle())), chomp=1)
                song_on = True
        else:
            quiet += 1
            if not S.get("song") and quiet >= 3:      # nobody moving: look around in 30 deg steps
                print(f"  nobody moving - turning 30 deg to look (front {ahead} mm)")
                turn_by(30, l1="hello?", l2="anyone there?")
                quiet = 0
        if song_on and not S.get("song"):             # song just finished -> bow
            song_on = False
            print("  song done -> bow")
            for t in (80, 90, 62):
                hold(0.4, tilt=t, l1="thank you!", l2="*bows*", out=0x02)
    print(f"done: {songs} song(s), kicks {S['kicks']}")
    hold(0.5, l1="bye human!", l2="")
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
