"""Fake brain: serves the practice web image's JSON endpoints with a scripted Section 1 run.

    python fake_brain.py [--port 8770] [--speed 1] [--loss 0.0] [--restart-at 0]

Then in the Field Kit Live run tab connect to 127.0.0.1:8770. For developing and testing the tab without the robot.
Answers one request at a time (like the ESP); a dropped request just never gets an answer. Each request is printed (the fake brain's request log).
Same rules as esp32s3_brain/web_debug.h: during a run /api/s and /api/maze answer from a snapshot, rays and path
are empty, /api/col and /api/start answer 409, /api/stop stops the run.
--loss p: a request is not answered for 6 s with probability p (the robot's Wi-Fi packet loss).
--restart-at T: the "S3" restarts T s into the run (clock and log seq go back to 0, not running).
--speed k: run k times faster than real time (the run is about 75 s at 1).
"""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from math import atan2, cos, degrees, hypot, radians, sin
import random
import struct
from threading import Lock
from time import monotonic, sleep
from urllib.parse import parse_qs, urlsplit

G, NX, NY = 0.02, 122, 68
START = (2.315, 0.125, 90.0)
BOXES = [(1.95, 0.40), (1.25, 0.30), (1.20, 0.75), (0.65, 0.55), (0.45, 1.00), (2.10, 0.95)]
ROUTE = [(2.315, 0.125), (2.315, 0.62), (1.62, 0.62), (1.62, 0.98), (0.80, 0.98), (0.80, 0.80), (0.22, 0.80), (0.22, 1.20)]
V, W = 0.15, 90.0                     # m/s, deg/s
SENS = [(0.069, 0, 0, True), (0.072, 0, 0, False), (0.0547, 0.049, 45, False), (0.0547, -0.049, -45, False),
        (0.040, 0.0616, 90, False), (-0.038, 0.0616, 90, False), (0.040, -0.0616, -90, False),
        (-0.038, -0.0616, -90, False), (-0.072, 0, 180, False)]


def plan():
    """Timeline of (t, x, y, heading, leg) samples every 0.05 s along ROUTE (turn in place, then drive)."""
    out, t = [], 0.0
    x, y, h = START
    for leg, (tx, ty) in enumerate(ROUTE[1:], 1):
        want = degrees(atan2(ty - y, tx - x))
        turn = (want - h + 180) % 360 - 180
        for k in range(1, int(abs(turn) / W / 0.05) + 1):
            t += 0.05
            out.append((t, x, y, h + turn * k * 0.05 * W / abs(turn), leg))
        h = want
        dist = hypot(tx - x, ty - y)
        n = int(dist / V / 0.05)
        x0, y0 = x, y
        for k in range(1, n + 1):
            t += 0.05
            out.append((t, x0 + (tx - x0) * k / n, y0 + (ty - y0) * k / n, h, leg))
        x, y = tx, ty
        out.append((t, x, y, h, leg))
    return out


PLAN = plan()
RUN_LEN = PLAN[-1][0]


def wall_cells():
    walls = bytearray(NX * NY)
    for j in range(NY):
        for i in range(NX):
            x, y = (i + .5) * G, (j + .5) * G
            if x < .04 or x > 2.40 or y < .04 or (1.20 < y and not (0.101 < x < 0.339)):
                walls[j * NX + i] = 1
    return walls


WALLS = wall_cells()


def box_hit(x, y):
    return any(abs(x - bx) <= .05 and abs(y - by) <= .05 for bx, by in BOXES)


def range_of(px, py, ph, s):
    """Distance from a sensor to the first box or wall along its ray (m), 2.5 if nothing within 1.2."""
    a = radians(ph)
    ox, oy = px + s[0] * cos(a) - s[1] * sin(a), py + s[0] * sin(a) + s[1] * cos(a)
    b = radians(ph + s[2])
    for k in range(1, 121):
        d = k * .01
        x, y = ox + d * cos(b), oy + d * sin(b)
        if box_hit(x, y) or not (0 < x < 2.44 and 0 < y < 1.22 or 0.101 < x < 0.339 and y < 1.36):
            return ox, oy, b, d
    return ox, oy, b, 2.5


class Brain:
    def __init__(self, speed, restart_at):
        self.speed, self.restart_at = speed, restart_at
        self.boot = monotonic()
        self.log, self.seq = [], 0
        self.running, self.state = False, "READY 1:GO 3:S3 4:CAL"
        self.run_t0 = None
        self.pose = START
        self.occ = bytearray(NX * NY)
        self.legs = 0
        self.t_idle = 0.0
        self.ended_at = None
        self.enc = [0, 0]                    # encoder counts; /fake/push moves them (fake only, not on the brain)
        self.gyro = 0.0                      # Mega yaw offset from hand turns
        self.say("fake brain up (Field Kit test server, not the robot)")

    def say(self, text):
        self.seq += 1
        self.log.append((self.seq, text))
        del self.log[:-60]                   # the brain keeps the newest WLOG_N lines

    def clock(self):
        return (monotonic() - self.boot) * self.speed

    def update(self):
        now = self.clock()
        if not self.running:
            if self.ended_at is not None and now - self.ended_at > 3:
                self.state, self.ended_at = "READY 1:GO 3:S3 4:CAL", None
            return
        t = now - self.run_t0
        if t < 1.4:                              # "GO  keep still 1.4 s": clock not yet reset
            self.state = "GO"
            return
        t -= 1.4
        if self.restart_at and t > self.restart_at:
            self.__init__(self.speed, 0)          # S3 restart: clock, log and map back to zero, not running
            self.say("last restart: fake watchdog restart for testing")
            return
        self.state = "SECTION 1"
        i = min(len(PLAN) - 1, int(t / 0.05))
        _, x, y, h, leg = PLAN[i]
        while self.legs < leg:
            self.legs += 1
            (fx, fy), (tx, ty) = ROUTE[self.legs - 1], ROUTE[self.legs]
            self.say("S1 leg %d: at %.2f %.2f, turn to %.0f deg, drive %.0f mm (path %d cells)" %
                     (self.legs, fx, fy, degrees(atan2(ty - fy, tx - fx)), hypot(tx - fx, ty - fy) * 1000, 40 + self.legs * 7))
        h = (h + 180) % 360 - 180               # the brain reports -180..180
        self.pose = (x, y, h)
        self.t_run = t
        for s in SENS[1:]:
            ox, oy, b, d = range_of(x, y, h, s)
            if d < .45:
                i2, j2 = int((ox + d * cos(b)) / G), int((oy + d * sin(b)) / G)
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        if 0 <= i2 + di < NX and 0 <= j2 + dj < NY:
                            self.occ[(j2 + dj) * NX + i2 + di] = 1
        if i == len(PLAN) - 1:
            self.say("S1 opening centred: lateral +4 mm, heading 90.2 deg, y %.3f" % y)
            self.say("section 1 done t=%.1fs" % t)
            self.say("SECTION 1 finished: %.1f s, %d legs, 0 no-path spins, end %.3f %.3f, slowest page request 41.0 ms"
                     % (t, self.legs, x, y))
            self.state = "S1 DONE %.1f s" % t
            self.running, self.ended_at = False, self.clock()

    def start(self):
        self.running, self.run_t0, self.legs = True, self.clock(), 0
        self.occ = bytearray(NX * NY)
        self.pose = START
        self.t_run = 0
        self.state = "GO"
        self.say("start: Section 1 only (s1only=1)")

    def stop(self, who):
        self.say("web STOP from %s at %.1f s" % (who, getattr(self, "t_run", 0)))
        if self.running:
            self.running, self.ended_at = False, self.clock()
            self.state = "SECTION 1 STOPPED"

    def t(self):
        return getattr(self, "t_run", 0.0) if (self.running or self.ended_at is not None or self.legs) else self.clock()

    def status(self, since):
        x, y, h = self.pose
        if since > self.seq:
            since = 0
        d = [round(range_of(x, y, h, s)[3] * 1000) for s in SENS]
        d = [v if v >= 2400 else v + random.randint(-4, 4) for v in d]   # sensor noise
        rays, path = [], []
        if not self.running:
            for s in SENS:
                ox, oy, b, dist = range_of(x, y, h, s)
                dd = min(dist, 1.0 if s[3] else 1.2)
                rays.append([round(ox, 3), round(oy, 3), round(ox + dd * cos(b), 3), round(oy + dd * sin(b), 3),
                             1 if dist < 1.2 else 0])
            path = [[round(px, 3), round(py, 3)] for px, py in ROUTE]
        return {"state": self.state, "running": self.running, "t": round(self.t(), 2), "x": round(x, 4), "y": round(y, 4),
                "h": round(h, 2), "gz": 0.0, "vbat": 11800 + random.randint(-20, 20), "eL": self.enc[0], "eR": self.enc[1],
                "gr": round((h + 0.4 * self.gyro / 90 + 180) % 360 - 180, 2), "cpr": 613.0,
                "rw": 0.0215, "ht": 0.0645, "link": True, "vmax": 0.25, "acc": 0.6, "brk": 0.9, "tacc": 5.0, "tw": 1.6,
                "fresh": True, "legs": self.legs, "replans": 0, "spins": 0, "stk": 2100, "heap": 61000, "blk": 30000,
                "seq": self.seq, "wmax": 41000, "d": d, "rays": rays, "path": path,
                "log": [text for n, text in self.log if n > since]}

    def map(self):
        return "%d,%d,%s" % (NX, NY, "".join("1" if WALLS[k] else "2" if self.occ[k] else "0" for k in range(NX * NY)))

    def maze(self):
        cells = ["?----"] * 36
        cells[0] = "?#-o#"
        return {"cols": 9, "rows": 4, "cell": 0.25, "x0": 0.095, "y0": 1.33, "endc": 8, "endr": 3, "cells": cells,
                "cm": [[0, 0, 0, 0]] * 36, "path": [[0, 0], [0, 1], [1, 1]]}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass

    def send(self, code, body, kind="application/json", headers=()):
        data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        brain = self.server.brain
        url = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        lost = random.random() < self.server.loss
        print("%s fake brain %-22s %s%s" % (datetime.now().strftime("%H:%M:%S"), self.path[:22],
                                            "running" if brain.running else "idle", "  (dropped)" if lost else ""), flush=True)
        if lost:
            sleep(6)
            return
        with self.server.one:
            self.answer(brain, url, q)

    def answer(self, brain, url, q):
        brain.update()
        busy = brain.running
        p = url.path
        if p == "/api/s":
            self.send(200, brain.status(int(q.get("since", 0) or 0)))
        elif p == "/api/maze":
            self.send(200, brain.maze())
        elif p == "/api/map":
            self.send(200, brain.map(), "text/plain")
        elif p == "/fake/push" and not busy:          # fake only: the robot turned / pushed by hand
            mm, deg = float(q.get("mm", 0)), float(q.get("deg", 0))
            x, y, h = brain.pose
            a = radians(h)
            brain.pose = (x + mm / 1000 * cos(a), y + mm / 1000 * sin(a), (h + deg + 180) % 360 - 180)
            counts = round(mm / (2 * 3.14159265 * 21.5) * 613)
            brain.enc = [brain.enc[0] + counts, brain.enc[1] + counts]
            brain.gyro += deg
            self.send(200, "pushed", "text/plain")
        elif p == "/api/stop":
            brain.stop(self.client_address[0])
            self.send(200, "stopping", "text/plain")
        elif busy and p in ("/api/start", "/api/col"):
            self.send(409, "available when idle", "text/plain")
        elif p == "/api/start":
            brain.start()
            self.send(200, "ok", "text/plain")
        elif p == "/api/col":
            self.send(200, {"tcsRaw": [812, 640, 590, 2100], "tcsRGB": [180, 176, 171], "tcs": "junk",
                            "white": [1, 1, 1], "camRGB": [150, 148, 140], "cam": "floor", "camGain": [1.1, 1.0, 1.3],
                            "camPix": {"floor": 1400, "blue": 60, "green": 20, "junk": 56},
                            "line": [900, 880, 410, 150, 130, 870, 905, 890], "lineW": 900, "lineB": 120, "lineMmm": 0, "lineOn": 0, "lineN": 0})
        elif p == "/api/camraw":
            px = []
            for v in range(32):
                for u in range(48):
                    r, g, b = (4, 12, 26) if 18 <= u < 30 and 12 <= v < 24 else (20, 40 + v, 18)
                    px.append((r << 11) | (g << 5) | b)
            self.send(200, struct.pack("<%dH" % len(px), *px), "application/octet-stream",
                      [("X-Cam", "1.100,1.000,1.300,%d" % busy)])
        else:
            self.send(404, "not found", "text/plain")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--port", type=int, default=8770)
    a.add_argument("--speed", type=float, default=1.0)
    a.add_argument("--loss", type=float, default=0.0)
    a.add_argument("--restart-at", type=float, default=0.0)
    o = a.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", o.port), Handler)
    server.one = Lock()
    server.brain = Brain(o.speed, o.restart_at)
    server.loss = o.loss
    print("fake brain on http://127.0.0.1:%d  (scripted Section 1, %.0f s at speed 1)" % (o.port, RUN_LEN + 1.4), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
