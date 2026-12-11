"""Field Kit against three mock ESPs: the test bench, the brain web image (practice / S1 exit web) and a stalled Wi-Fi.

    python -B offline-tests/fieldkit_link_test.py

Why (11 Dec 2026): the test bench worked with Field Kit and the Section 1 exit web practice image did not. The test
bench serves /api/state + /api/grid; the brain web image serves /api/s, /api/maze, /api/camraw (web_debug.h) and has
neither. These tests pin down what Field Kit must do with each, without a robot:
  1. test bench: state and camera grid read (the case that already worked);
  2. brain web image: Calibration says clearly that this is the brain image (not a timeout / bare 404), and the camera
     grid comes from /api/camraw;
  3. Live run tab: the camera picture keeps coming DURING a run (from the brain's 1 s snapshot) and is recorded;
  4. stalled Wi-Fi (TCP accepted, no answer): Live backs off and reports the link down, nothing crashes.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
from threading import Thread
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "firmware" / "tools" / "fieldkit"
sys.path.insert(0, str(KIT))
TMP = Path(tempfile.mkdtemp(prefix="fieldkit-link-"))
os.environ["FIELDKIT_LIVE_RUNS"] = str(TMP / "runs")
import bench  # noqa: E402
import live  # noqa: E402

W, H = 48, 32


def rgb565(r, g, b):
    return (r * 31 // 255) << 11 | (g * 63 // 255) << 5 | (b * 31 // 255)


class TestBench(BaseHTTPRequestHandler):
    """The routes of esp32s3_testbench.ino that Field Kit uses."""
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/api/state"):
            body = json.dumps({"fw": "test bench v4.6", "link": {"ok": True}, "routine": {"running": False},
                               "diag": {"pwm": [0, 0]}, "cmd": {"vl": 0, "vr": 0}, "cam": {"ok": True, "fps": 9.5}})
        elif self.path.startswith("/api/grid"):
            px = [rgb565(20, 20, 20)] * (W * H)
            body = json.dumps({"w": W, "h": H, "px": px, "cls": "F" * (W * H), "gain": [1, 1, 1]})
        else:
            self.send_error(404)
            return
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_port(port, seconds=10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("mock did not start on %d" % port)


class Stalled:
    """Accepts TCP connections and never answers (the brain's Wi-Fi while its camera task starved it)."""
    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(16)
        self.port = self.sock.getsockname()[1]
        self.held = []
        Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            self.held.append(conn)


class FieldKitLink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bench_srv = ThreadingHTTPServer(("127.0.0.1", 0), TestBench)
        Thread(target=cls.bench_srv.serve_forever, daemon=True).start()
        cls.brain_port = free_port()
        # the fake brain: the same routes and run rules as web_debug.h; speed 6 -> the scripted run lasts ~13 s
        cls.brain = subprocess.Popen([sys.executable, "-B", str(KIT / "fake_brain.py"), "--port", str(cls.brain_port),
                                      "--speed", "6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wait_port(cls.brain_port)
        cls.stalled = Stalled()

    @classmethod
    def tearDownClass(cls):
        cls.bench_srv.shutdown()
        cls.brain.terminate()
        cls.brain.wait(5)

    def robot(self, port):
        r = bench.Robot("192.168.1.24")          # bench.Robot only takes a private IPv4; point it at the mock
        r.base = "http://127.0.0.1:%d" % port
        return r

    # 1 ---------------------------------------------------------------- test bench (worked before)
    def test_1_test_bench_state_and_camera(self):
        r = self.robot(self.bench_srv.server_address[1])
        r.check(r.state(), idle=True)
        grid = r.camera()
        self.assertEqual((grid["w"], grid["h"], len(grid["px"])), (W, H, W * H))

    # 2 ---------------------------------------------------------------- brain web image in Calibration / Practice
    def test_2a_brain_image_is_named_not_a_bare_404(self):
        r = self.robot(self.brain_port)
        with self.assertRaises(RuntimeError) as err:
            r.check(r.state())
        self.assertIn("brain", str(err.exception).lower(), "Field Kit must say the robot runs the brain web image")
        self.assertIn("live run", str(err.exception).lower(), "and point to the Live run tab")

    def test_2b_brain_image_camera_grid_from_camraw(self):
        grid = self.robot(self.brain_port).camera()
        self.assertEqual((grid["w"], grid["h"], len(grid["px"]), len(grid["cls"])), (W, H, W * H, W * H))
        self.assertIn("B", grid["cls"], "the fake brain's blue square must classify as BLUE")

    # 3 ---------------------------------------------------------------- Live run tab: camera during the run
    def test_3_live_camera_during_run(self):
        lv = live.Live(runs=TMP / "runs", data=TMP / "data")
        lv.connect("127.0.0.1:%d" % self.brain_port)
        try:
            end = time.monotonic() + 8
            while time.monotonic() < end and not (lv.status and "t" in lv.status):
                time.sleep(0.1)
            self.assertTrue(lv.status, "no status from the fake brain")
            lv._request("/api/start", "start")
            pictures_running = 0
            end = time.monotonic() + 10
            while time.monotonic() < end:
                time.sleep(0.25)
                v = lv.view()
                cam = v.get("cam")
                if v["status"] and v["status"].get("running") and cam and cam.get("running"):
                    pictures_running += 1
            self.assertGreaterEqual(pictures_running, 3, "Live must keep showing the camera while the robot runs")
            frames = [r for r in lv.requests if r["path"] == "/api/camraw" and r["ok"]]
            self.assertGreaterEqual(len(frames), 3, "Live must poll /api/camraw by itself, not only on a button")
        finally:
            lv.disconnect()
        raw = list((TMP / "runs").glob("*/raw.jsonl"))
        self.assertTrue(raw and any("/api/camraw" in f.read_text(encoding="utf-8") for f in raw),
                        "the run recording must keep the camera pictures")

    # 4 ---------------------------------------------------------------- stalled Wi-Fi
    def test_4_stalled_wifi_backs_off(self):
        lv = live.Live(runs=TMP / "runs-stall", data=TMP / "data-stall")
        lv.connect("127.0.0.1:%d" % self.stalled.port)
        try:
            time.sleep(7)
            v = lv.view()
            self.assertFalse(v["link_ok"])
            self.assertGreaterEqual(v["fails_in_row"], 1)
            self.assertGreater(v["interval"], 1.0, "Live must back off on a stalled link")
            self.assertTrue(all(not r["ok"] for r in lv.requests))
        finally:
            lv.disconnect()


if __name__ == "__main__":
    unittest.main(verbosity=2)
