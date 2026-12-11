"""Live run: watch a real brain run (practice web image) from the PC.

The Field Kit server is the only thing that talks to the robot. One poller thread sends strictly one request at a
time (a lock is held around every robot request, commands included) and writes every reply to disk. The browser
only polls the local server (/api/live/*).

Streams (brain endpoints, esp32s3_brain/web_debug.h):
  status  /api/s?since=<seq>  every 1 s, always on (pose, OLED state, running, log lines, rays + path when idle)
  maze    /api/maze           every 2 s (toggle)  - answers during a run (snapshot)
  map     /api/map            every 5 s (toggle)  - idle only here: during a run only /api/s and /api/maze are asked
  cam     /api/camraw         every 1 s (toggle), also during a run - 11 Dec: the brain sends the picture of its 1 s run
                              snapshot (a 3 KB copy, like /api/maze); the 10 Dec watchdog restarts were before snapshots
  col     /api/col            button, idle only   - the brain answers 409 during a run
While requests fail the intervals stretch (status 1 s -> 3 s).

Recording: running false -> true starts a run, labelled by the OLED text (SECTION 1 / MAZE ... / SECTION 3 ...).
running true -> false, or the robot clock going back (S3 restart), closes it. Files go to
docs/runs/<date>-<section>-<n>/ in the s1_run_logger.py formats (.log, .track.csv, .map) + maze, meta.json, raw.jsonl.
"""
import base64
from collections import deque
from datetime import datetime
import ipaddress
import json
import os
from pathlib import Path
import re
import struct
import sys
from threading import Event, Lock, Thread
from time import monotonic, sleep, time
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                       # Phase 02 - Final Round
RUNS = Path(os.environ.get("FIELDKIT_LIVE_RUNS") or ROOT / "docs" / "runs")   # override for fake-brain tests
DATA = ROOT / "offline-build" / "fieldkit"
sys.path.insert(0, str(HERE.parent))
from section2_clues import extract           # noqa: E402

HTTP = build_opener(ProxyHandler({}))
STREAMS = {"status": 1.0, "cam": 1.0, "maze": 2.0, "map": 5.0}   # seconds between requests when the link is good
TIMEOUT = {"status": 2.5, "maze": 3.0, "map": 4.0, "col": 4.0, "camraw": 4.0, "start": 4.0, "stop": 3.0}
RUN_STREAMS = {"status", "cam", "maze"}                    # the only streams requested during a run
TRACK_HEAD = "t,x,y,h,stack_free,heap_free_min,heap_block,web_max_us\n"   # s1_run_logger.py format
WINDOW = 30.0                                              # link quality window, s


def robot_address(text):
    """'192.168.1.24' or '127.0.0.1:8770' (the fake brain). Private or loopback IPv4 only."""
    text = (text or "").strip()
    host, _, port = text.partition(":")
    ip = ipaddress.IPv4Address(host)
    if not (ip.is_private or ip.is_loopback):
        raise ValueError("Enter the robot's private IPv4 address (or 127.0.0.1:<port> for the fake brain).")
    port = int(port) if port else 80
    if not 0 < port < 65536:
        raise ValueError("Invalid port.")
    return f"{ip}" + (f":{port}" if port != 80 else "")


def section_of(state):
    s = (state or "").upper()
    if "SECTION 3" in s or s.startswith("S3"):
        return "s3"
    if "MAZE" in s or "SECTION 2" in s:
        return "s2"
    if "SECTION 1" in s or s.startswith("S1"):
        return "s1"
    return None


def image_checksum():
    """The last verified ESP USB flash done by this Field Kit (may not be what is on the robot now)."""
    try:
        jobs = sorted(DATA.glob("usb-*"), key=lambda f: f.stat().st_mtime, reverse=True)
        manifest = json.loads((DATA / "usb" / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for folder in jobs:
        try:
            result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if result.get("verified") and str(result.get("target", "")).startswith("esp"):
            return {"target": result["target"], "usb_job": folder.name, "files": manifest.get(result["target"]),
                    "note": "last verified ESP flash from this PC; check it is the image on the robot"}
    return None


class Run:
    def __init__(self, ip, state, section, started_wall):
        self.ip, self.start_state, self.section = ip, state, section
        self.started = started_wall
        self.lines, self.track, self.raw = [], [], []
        self.map, self.maze, self.folder = None, None, None
        self.t0 = None

    def name(self):
        return self.folder.name if self.folder else None


def decode_cam(body, xcam):
    """/api/camraw: 48 x 32 RGB565 little endian; X-Cam 'r,g,b,snapshot' (gains, 1 = from the run snapshot)."""
    parts = (xcam or "1,1,1,0").split(",")
    gains = [float(v) for v in parts[:3]]
    px = struct.unpack("<%dH" % (48 * 32), body)
    rgb = []
    for v in px:
        rgb += [min(255, round(((v >> 11) & 31) * 255 / 31 * gains[0])),
                min(255, round(((v >> 5) & 63) * 255 / 63 * gains[1])),
                min(255, round((v & 31) * 255 / 31 * gains[2]))]
    return {"w": 48, "h": 32, "rgb": rgb, "gains": gains, "running": len(parts) > 3 and parts[3].strip() == "1",
            "t": time()}


class Live:
    def __init__(self, runs=RUNS, data=DATA):
        self.runs_dir, self.data = Path(runs), Path(data)
        self.lock = Lock()            # one robot request at a time
        self.mux = Lock()             # guards the fields below
        self.wake = Event()
        self.ip = None
        self.session = None
        self.on = {"cam": True, "maze": True, "map": True}
        self.due = {k: 0.0 for k in STREAMS}
        self.seq = 0
        self.status = None
        self.status_at = None
        self.lines = []               # this connection's log lines, in order
        self.map = None
        self.maze = None
        self.col = None
        self.cam = None
        self.requests = deque(maxlen=400)   # {t, path, ms, ok, code, err}
        self.fails = 0                # failures in a row
        self.run = None
        self.last_t = None
        self.last_saved = None
        self.stop_pending = 0
        self.stop_reply = None
        self.thread = None
        self.quit = Event()
        self.check_mark = None        # sensor check: readings before a hand turn / push

    # ------------------------------------------------------------------ HTTP to the robot (always one at a time)
    def _request(self, path, kind, binary=False, base=None):
        base = base or self.ip
        if not base:
            raise RuntimeError("Connect to the robot first.")
        url = f"http://{base}{path}"
        started = monotonic()
        entry = {"t": round(time(), 3), "path": path, "ms": None, "ok": False, "code": None, "err": None}
        body, headers = None, {}
        with self.lock:
            try:
                with HTTP.open(url, timeout=TIMEOUT.get(kind, 4.0)) as response:
                    body = response.read()
                    headers = dict(response.headers)
                    entry["code"] = response.status
                    entry["ok"] = True
            except HTTPError as error:
                entry["code"] = error.code
                entry["err"] = f"HTTP {error.code}"
                try:
                    body = error.read()
                except OSError:
                    body = b""
            except OSError as error:
                entry["err"] = type(error).__name__ + (": " + str(getattr(error, "reason", "")) if getattr(error, "reason", None) else "")
        entry["ms"] = round((monotonic() - started) * 1000, 1)
        with self.mux:
            self.requests.append(entry)
            if entry["ok"]:
                self.fails = 0
            elif entry["code"] is None:              # no answer (timeout / refused); a 409 still means the link works
                self.fails += 1
        self._record_raw(entry, body, headers, binary)
        print(f"live {datetime.now():%H:%M:%S} {path} {entry['code'] or entry['err']} {entry['ms']} ms", flush=True)
        return entry, body, headers

    def _record_raw(self, entry, body, headers, binary):
        if body is None:
            text = None
        elif binary and entry["ok"]:
            text = "base64:" + base64.b64encode(body).decode()
        else:
            text = body.decode("utf-8", "replace")
        row = dict(entry, body=text)
        if binary and headers.get("X-Cam"):
            row["x_cam"] = headers["X-Cam"]
        line = json.dumps(row) + "\n"
        try:
            if self.session:
                with self.session.open("a", encoding="utf-8") as stream:
                    stream.write(line)
            run = self.run
            if run and run.folder:
                with (run.folder / "raw.jsonl").open("a", encoding="utf-8") as stream:
                    stream.write(line)
            elif run:
                run.raw.append(line)
        except OSError:
            pass

    # ------------------------------------------------------------------ connect / poll
    def connect(self, ip):
        address = robot_address(ip)
        self.disconnect("reconnected")
        live_dir = self.data / "live"
        live_dir.mkdir(parents=True, exist_ok=True)
        with self.mux:
            self.ip = address
            self.session = live_dir / f"{datetime.now():%Y%m%d-%H%M%S}-{address.replace(':', '_')}.jsonl"
            self.seq, self.status, self.status_at, self.lines = 0, None, None, []
            self.map = self.maze = self.col = self.cam = None
            self.fails, self.last_t = 0, None
            self.check_mark = None
            self.requests.clear()
            self.due = {k: 0.0 for k in STREAMS}
        self.quit = Event()
        self.thread = Thread(target=self._loop, args=(self.quit,), daemon=True)
        self.thread.start()
        return {"ip": address, "session": self.session.name}

    def disconnect(self, reason="disconnected"):
        if self.thread:
            self.quit.set()
            self.wake.set()
            self.thread.join(timeout=8)
            self.thread = None
        if self.run:
            self._close(reason, fetch=False)
        with self.mux:
            self.ip = None
        return {"connected": False}

    def backoff(self):
        return min(3.0, 1.0 + self.fails) if self.fails else 1.0

    def _loop(self, quit):
        while not quit.is_set():
            if self.stop_pending:
                self._send_stop()
                continue
            now = monotonic()
            running = bool(self.status and self.status.get("running"))
            picked = None
            for name in ("status", "cam", "maze", "map"):
                if name != "status" and not self.on[name]:
                    continue
                if running and name not in RUN_STREAMS:
                    continue
                if now >= self.due[name]:
                    picked = name
                    break
            if picked is None:
                self.wake.wait(0.05)
                self.wake.clear()
                continue
            self.due[picked] = now + STREAMS[picked] * self.backoff()
            try:
                getattr(self, "_poll_" + picked)()
            except Exception as error:          # never let a bad reply kill the poller
                with self.mux:
                    self.requests.append({"t": round(time(), 3), "path": picked, "ms": 0, "ok": False, "code": None,
                                          "err": "parse: " + str(error)[:80]})
            # the poll took time: start counting the interval from its end so a slow link is not hammered
            self.due[picked] = max(self.due[picked], monotonic() + (STREAMS[picked] * self.backoff() if self.fails else 0))

    def _poll_status(self):
        entry, body, _ = self._request(f"/api/s?since={self.seq}", "status")
        if not entry["ok"]:
            return
        d = json.loads(body.decode("utf-8", "replace"), strict=False)
        with self.mux:
            new_seq = int(d.get("seq", 0))
            restarted_log = new_seq < self.seq
            self.seq = new_seq
            fresh = list(d.get("log", []))
            self.lines.extend(fresh)
            del self.lines[:-5000]
            prev, prev_t = self.status, self.last_t
            self.status, self.status_at = d, time()
            self.last_t = d.get("t", 0)
        self._watch_run(d, prev, prev_t, fresh, restarted_log)

    def _poll_maze(self):
        entry, body, _ = self._request("/api/maze", "maze")
        if entry["ok"]:
            maze = json.loads(body.decode("utf-8", "replace"))
            with self.mux:
                self.maze = maze
                if self.run:
                    self.run.maze = maze

    def _poll_cam(self):
        entry, body, headers = self._request("/api/camraw", "camraw", binary=True)
        if entry["ok"] and body and len(body) == 48 * 32 * 2:
            cam = decode_cam(body, headers.get("X-Cam"))
            with self.mux:
                self.cam = cam

    def _poll_map(self):
        entry, body, _ = self._request("/api/map", "map")
        if entry["ok"]:
            text = body.decode("utf-8", "replace").strip()
            if re.fullmatch(r"\d+,\d+,[0-9]+", text):
                with self.mux:
                    self.map = text
                    if self.run:
                        self.run.map = text

    # ------------------------------------------------------------------ run recording
    def _watch_run(self, d, prev, prev_t, fresh, restarted_log):
        running = bool(d.get("running"))
        t = float(d.get("t", 0))
        run = self.run
        if run:
            clock_back = prev_t is not None and t < prev_t - 1
            if clock_back and len(run.track) <= 3:
                # the brain sets running before it zeroes its clock: this is the run starting, not a restart
                run.track.clear()
                clock_back = False
            if not running or clock_back or restarted_log:
                if running and clock_back:
                    reason = "S3 restarted (clock went back while running)"
                elif clock_back or restarted_log:
                    reason = "S3 restarted (clock went back)"
                else:
                    reason = "run ended"
                if reason == "run ended":
                    self._sample(run, d, fresh)      # the final pose belongs to the run
                else:
                    run.lines.extend(fresh)
                self._close(reason, fetch=reason == "run ended")
                if running:                          # a new run is already going
                    self._open(d)
                return
            self._sample(run, d, fresh)
            if run.folder is None and (run.section or monotonic() - run.opened > 5):
                self._create_folder(run)
            self._flush(run)
        elif running:
            self._open(d)
            self._sample(self.run, d, fresh)

    def _open(self, d):
        run = Run(self.ip, d.get("state", ""), section_of(d.get("state")), datetime.now())
        run.opened = monotonic()
        run.maze, run.map = self.maze, self.map
        self.run = run
        if run.section:
            self._create_folder(run)

    def _sample(self, run, d, fresh):
        if run.section is None:
            run.section = section_of(d.get("state"))
        run.lines.extend(fresh)
        run.track.append((d.get("t", 0), d.get("x", 0), d.get("y", 0), d.get("h", 0), d.get("stk", ""),
                          d.get("heap", ""), d.get("blk", ""), d.get("wmax", "")))
        run.last_state = d.get("state", "")

    def _create_folder(self, run):
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        stem = f"{run.started:%Y-%m-%d}-{run.section or 'run'}-"
        n = 1 + max([int(m.group(1)) for f in self.runs_dir.glob(stem + "*")
                     if (m := re.fullmatch(re.escape(stem) + r"(\d+)", f.name))] or [0])
        run.folder = self.runs_dir / f"{stem}{n}"
        run.folder.mkdir()
        with (run.folder / "raw.jsonl").open("a", encoding="utf-8") as stream:
            stream.writelines(run.raw)
        run.raw = []

    def _flush(self, run, final=None):
        if not run.folder:
            return
        stem = run.folder / run.folder.name
        (stem.with_name(run.folder.name + ".log")).write_text("\n".join(run.lines) + "\n", encoding="utf-8")
        with open(stem.with_name(run.folder.name + ".track.csv"), "w", encoding="utf-8", newline="") as stream:
            stream.write(TRACK_HEAD + "".join("%s,%s,%s,%s,%s,%s,%s,%s\n" % p for p in run.track))
        if run.map:
            stem.with_name(run.folder.name + ".map").write_text(run.map, encoding="utf-8")
        if run.maze:
            stem.with_name(run.folder.name + ".maze.json").write_text(json.dumps(run.maze), encoding="utf-8")
        t = [p[0] for p in run.track]
        meta = {"ip": run.ip, "section": run.section, "start_text": run.start_state,
                "last_text": getattr(run, "last_state", ""), "started": run.started.isoformat(timespec="seconds"),
                "duration_s": round(t[-1] - t[0], 2) if len(t) > 1 else 0, "robot_t_end": t[-1] if t else None,
                "samples": len(run.track), "log_lines": len(run.lines), "open": final is None,
                "end_reason": final, "image": image_checksum(),
                "source": "Field Kit Live run (practice web image)"}
        if final:
            meta["ended"] = datetime.now().isoformat(timespec="seconds")
            meta["section2"] = extract("\n".join(run.lines))
        (run.folder / "meta.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")

    def _close(self, reason, fetch):
        run = self.run
        if not run:
            return
        if fetch and self.ip:
            # the run is over, the brain is idle again: the final map and maze are allowed now
            for kind, path in (("map", "/api/map"), ("maze", "/api/maze")):
                entry, body, _ = self._request(path, kind)
                if entry["ok"]:
                    text = body.decode("utf-8", "replace").strip()
                    if kind == "map" and re.fullmatch(r"\d+,\d+,[0-9]+", text):
                        run.map = self.map = text
                    elif kind == "maze":
                        try:
                            run.maze = self.maze = json.loads(text)
                        except ValueError:
                            pass
        if run.folder is None and run.track:
            self._create_folder(run)
        self._flush(run, final=reason)
        if run.folder:
            (run.folder / f"{run.folder.name}.section2.json").write_text(
                json.dumps(extract("\n".join(run.lines)), indent=2), encoding="utf-8")
        self.last_saved = {"name": run.name(), "reason": reason, "samples": len(run.track)}
        self.run = None

    # ------------------------------------------------------------------ commands
    def stop(self, ip=None):
        """STOP is always sent: even with no poller running (uses the given IP), and before any other request."""
        if not self.thread:
            base = robot_address(ip) if ip else self.ip
            return self._send_stop(base)
        self.stop_pending += 1
        self.wake.set()
        deadline = monotonic() + 10
        while self.stop_pending and monotonic() < deadline:
            sleep(0.02)
        return self.stop_reply

    def _send_stop(self, base=None):
        reply = {"sent": False}
        for _ in range(3):
            entry, body, _ = self._request("/api/stop", "stop", base=base)
            reply = {"sent": entry["ok"], "code": entry["code"], "err": entry["err"],
                     "reply": (body or b"").decode("utf-8", "replace")[:60]}
            if entry["ok"]:
                break
        self.stop_reply = reply
        self.stop_pending = 0
        return reply

    def _idle(self, why="the brain only answers it while idle"):
        if not self.ip:
            raise RuntimeError("Connect to the robot first.")
        if not self.status or not self.status_at or time() - self.status_at > 6:
            raise RuntimeError("No fresh status from the robot yet: wait for the link.")
        if self.status.get("running") or self.run:
            raise RuntimeError("Not during a run: " + why + ".")

    def start_s1(self, confirmed):
        if confirmed is not True:
            raise ValueError("Confirm the Section 1 start first.")
        self._idle()
        entry, body, _ = self._request("/api/start?s1only=1", "start")
        self.due["status"] = 0
        self.wake.set()
        return {"sent": entry["ok"], "code": entry["code"], "err": entry["err"],
                "reply": (body or b"").decode("utf-8", "replace")[:60]}

    def colour(self):
        self._idle("colour and camera requests during runs caused watchdog restarts on 10 Dec")
        entry, body, _ = self._request("/api/col", "col")
        if not entry["ok"]:
            raise RuntimeError("The robot did not answer /api/col (" + str(entry["err"]) + ").")
        self.col = json.loads(body.decode("utf-8", "replace"))
        return self.col

    def camera(self):
        if not self.ip:
            raise RuntimeError("Connect to the robot first.")
        entry, body, headers = self._request("/api/camraw", "camraw", binary=True)
        if not entry["ok"] or len(body) != 48 * 32 * 2:
            raise RuntimeError("The robot did not send a camera picture (" + str(entry["err"] or len(body)) + ").")
        cam = decode_cam(body, headers.get("X-Cam"))
        with self.mux:
            self.cam = cam
        return dict(cam, age=0.0)

    def set_stream(self, name, on):
        if name not in self.on:
            raise ValueError("Unknown stream.")
        self.on[name] = bool(on)
        if on:
            self.due[name] = 0
            self.wake.set()
        return dict(self.on)

    # ------------------------------------------------------------------ browser view
    def view(self, since=0):
        now = time()
        with self.mux:
            recent = [r for r in self.requests if now - r["t"] <= WINDOW]
            ok = [r for r in recent if r["ok"]]
            lat = [r["ms"] for r in ok]
            link_ok = bool(self.status_at and now - self.status_at < 4 and self.fails == 0)
            since = max(0, min(int(since), len(self.lines)))
            run = self.run
            return {
                "connected": self.ip is not None, "ip": self.ip, "link_ok": link_ok, "fails_in_row": self.fails,
                "status_age": round(now - self.status_at, 1) if self.status_at else None,
                "interval": self.backoff(), "streams": dict(self.on),
                "status": self.status, "map": self.map, "maze": self.maze,
                "cam": dict(self.cam, age=round(now - self.cam["t"], 1)) if self.cam else None,
                "lines": self.lines[since:], "line_count": len(self.lines),
                "quality": {"window_s": WINDOW, "requests": len(recent), "failed": len(recent) - len(ok),
                            "avg_ms": round(sum(lat) / len(lat), 1) if lat else None, "max_ms": max(lat) if lat else None,
                            "points": [[round(r["t"] - now, 2), r["ms"], r["ok"]] for r in recent]},
                "requests": list(self.requests)[-40:],
                "recording": {"name": run.name(), "section": run.section, "samples": len(run.track),
                              "track": run.track[-2000:]} if run else None,
                "last_saved": self.last_saved, "check_mark": self.check_mark,
                "session": self.session.name if self.session else None,
            }

    # ------------------------------------------------------------------ saved runs
    def saved(self):
        out = []
        if self.runs_dir.is_dir():
            for meta_file in sorted(self.runs_dir.glob("*/meta.json"), key=lambda f: f.stat().st_mtime, reverse=True):
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                except ValueError:
                    continue
                if meta.get("source", "").startswith("Field Kit Live run"):
                    out.append({"name": meta_file.parent.name, **{k: meta.get(k) for k in
                                ("section", "start_text", "started", "duration_s", "samples", "end_reason", "open")}})
        return out[:60]

    def load(self, name):
        if not re.fullmatch(r"\d{4}-\d\d-\d\d-[a-z0-9]+-\d+", name or ""):
            raise ValueError("Invalid run name.")
        folder = self.runs_dir / name
        if not (folder / "meta.json").is_file():
            raise FileNotFoundError("Run not found.")
        track = []
        csv_file = folder / f"{name}.track.csv"
        if csv_file.is_file():
            for row in csv_file.read_text(encoding="utf-8").splitlines()[1:]:
                p = row.split(",")
                try:
                    track.append([float(p[0]), float(p[1]), float(p[2]), float(p[3])])
                except (ValueError, IndexError):
                    pass
        read = lambda suffix: (folder / f"{name}{suffix}").read_text(encoding="utf-8") if (folder / f"{name}{suffix}").is_file() else None
        maze = read(".maze.json")
        return {"name": name, "meta": json.loads((folder / "meta.json").read_text(encoding="utf-8")), "track": track,
                "log": (read(".log") or "").splitlines(), "map": (read(".map") or "").strip() or None,
                "maze": json.loads(maze) if maze else None,
                "end_pose_check": json.loads((folder / "end-pose-check.json").read_text(encoding="utf-8"))
                if (folder / "end-pose-check.json").is_file() else None}


LIVE = Live()
