"""GuardianBot Field Kit. Launch with Python from this checkout."""
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
from threading import Event, Lock, Thread
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
import webbrowser
import argparse

import arena
import bench
import competition
import flash
from live import LIVE
import sensor_check

HERE = Path(__file__).resolve().parent
DATA = arena.DATA
DATA.mkdir(exist_ok=True, parents=True)
PORT = 8765
DEVICE = Lock()
SIM = Lock()
ACTIVE = {}
STATIC = {"range", "colour", "camera", "line-sample"}
ARTIFACTS = {"camera-grid.json", "measure.json", "result.json", "telemetry.json", "onboard.csv", "previous-onboard.csv",
             "scenario.json", "section2.json", "true-path.csv", "judge.json", "odometry.csv", "brain.log", "brain-map.bin",
             "webots.log", "usb.log", "request.json", "tof-offset.json", "before.json", "after.json"}


def new_folder(kind, form):
    ident = f"{kind}-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:6]}"
    folder = DATA / ident
    folder.mkdir()
    bench.write_json(folder/"request.json",form)
    return ident, folder


def find(ident):
    if not ident or not re.fullmatch(r"[a-zA-Z0-9-]{1,85}",ident):
        raise ValueError("Invalid run identifier.")
    folder = DATA / ident
    if not folder.is_dir():
        raise FileNotFoundError("Run not found.")
    return folder


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def update_job(folder, state, **data):
    tmp = folder/"job.tmp"
    bench.write_json(tmp,{"state":state, **data})
    tmp.replace(folder/"job.json")


def start_worker(folder, worker, lock, robot=None):
    if not lock.acquire(blocking=False):
        raise RuntimeError("Another operation of this type is still running.")
    stop = Event()
    ACTIVE[folder.name] = (stop, robot)
    update_job(folder,"running")

    def execute():
        try:
            worker(stop)
            update_job(folder,"stopped" if stop.is_set() else "done")
        except Exception as error:
            update_job(folder,"error",message=str(error))
        finally:
            ACTIVE.pop(folder.name, None)
            lock.release()

    Thread(target=execute,daemon=True).start()


def history():
    jobs = []
    for folder in sorted(DATA.iterdir(),key=lambda f:f.stat().st_mtime,reverse=True):
        job = read_json(folder/"job.json") if folder.is_dir() else None
        if job:
            form = read_json(folder/"request.json",{})
            result = read_json(folder/"result.json",{})
            tags = read_json(folder/"measure.json",{})
            jobs.append({"id":folder.name,"label":form.get("label",folder.name),"mode":folder.name.split("-")[0],
                         "type":form.get("kind",""),"state":job["state"],"measure":tags,
                         "stats":{k:result[k] for k in ("frames","peak_current_ma","battery_min_mv","startup_peak_deg","distance_mm") if k in result}})
    return jobs[:100]


def archived():
    logs = sorted((arena.ROOT/"offline-build").glob("robot-drive1m-*onboard*.csv"))
    for folder in (arena.ROOT/"offline-build").glob("drive1m-bidirectional-*"):
        logs.extend(sorted(folder.glob("*.csv")))
    return {f.name if f.parent.name == "offline-build" else f"{f.parent.name}/{f.name}":f for f in logs}


def live_action(name, form):
    """Live run tab: the server is the only thing that talks to the brain (live.py)."""
    if name == "connect":
        return LIVE.connect(form["ip"])
    if name == "disconnect":
        return LIVE.disconnect()
    if name == "stream":
        return LIVE.set_stream(form["name"], form["on"] is True)
    if name == "start":
        return LIVE.start_s1(form.get("confirmed"))
    if name == "stop":
        return LIVE.stop(form.get("ip"))
    if name == "col":
        return LIVE.colour()
    if name == "cam":
        return LIVE.camera()
    if name == "check/mark":
        return sensor_check.mark(LIVE)
    if name == "check/capture":
        return sensor_check.capture(LIVE, form)
    if name == "endpose":
        return sensor_check.end_pose(LIVE, form)
    raise ValueError("Unknown live action.")


class Handler(BaseHTTPRequestHandler):
    def reply(self, value, status=200, kind="application/json; charset=utf-8", filename=None):
        payload = value if isinstance(value,bytes) else json.dumps(value,default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        self.route(False)

    def do_POST(self):
        self.route(True)

    def route(self, write):
        try:
            if self.headers.get("Host") not in (f"localhost:{PORT}",f"127.0.0.1:{PORT}"):
                raise PermissionError("Use the local Field Kit URL.")
            origin = self.headers.get("Origin")
            if write and origin not in (None,f"http://localhost:{PORT}",f"http://127.0.0.1:{PORT}"):
                raise PermissionError("Run actions are accepted only from the local dashboard.")
            url = urlsplit(self.path)
            name = url.path
            q = {k:v[0] for k,v in parse_qs(url.query).items()}
            if write:
                size = int(self.headers.get("Content-Length",0))
                if not 0 < size < 65536:
                    raise ValueError("Invalid request size.")
                self.reply(self.action(name,json.loads(self.rfile.read(size))))
            elif name in ("/","/calibration","/arena","/live","/competition","/usb","/app.js","/style.css"):
                file = HERE / (name[1:] if name in ("/app.js","/style.css") else "index.html")
                self.reply(file.read_bytes(),kind=mimetypes.guess_type(file)[0] or "application/octet-stream")
            elif name == "/api/state":
                self.reply(bench.Robot(q["ip"]).state())
            elif name == "/api/grid":
                self.reply(bench.Robot(q["ip"]).camera())
            elif name == "/api/live/state":
                self.reply(LIVE.view(int(q.get("since",0))))
            elif name == "/api/live/runs":
                self.reply({"runs":LIVE.saved()})
            elif name == "/api/live/run":
                self.reply(LIVE.load(q.get("name")))
            elif name == "/api/ports":
                self.reply({"ports":flash.ports(),"staged":read_json(flash.USB/"manifest.json",{})})
            elif name == "/api/competition":
                self.reply(competition.report())
            elif name == "/api/competition-package":
                ident = q["build"]
                self.reply(competition.bundle(ident), kind="application/zip", filename=f"guardianbot-{ident}-usb.zip")
            elif name == "/api/competition-evidence":
                run = next((r for r in competition.read_catalog()["runs"] if r["id"] == q["run"]), None)
                if run is None:
                    raise FileNotFoundError("Run evidence is unavailable.")
                file = competition.local_evidence(run, q["kind"])
                kind = "text/csv" if file.suffix == ".csv" else "text/plain"
                self.reply(file.read_bytes(),kind=f"{kind}; charset=utf-8",filename=file.name)
            elif name == "/api/history":
                self.reply({"jobs":history(),"archives":list(archived())})
            elif name == "/api/baseline":
                self.reply((DATA/"recorded-drive-comparison.csv").read_bytes(),kind="text/csv; charset=utf-8")
            elif name == "/api/replay":
                trace = archived()[q["name"]]
                self.reply(bench.inspect_csv(trace,897) if q.get("view") != "csv" else trace.read_bytes(),
                           kind="text/csv; charset=utf-8" if q.get("view") == "csv" else "application/json; charset=utf-8")
            elif name == "/api/job":
                folder = find(q["id"])
                job = read_json(folder/"job.json",{"state":"ready"})
                job.update({"files":sorted(f for f in ARTIFACTS if (folder/f).is_file()),
                            "result":read_json(folder/"result.json"),
                            "measure":read_json(folder/"measure.json")})
                self.reply(job)
            elif name == "/api/arena-path":
                folder = find(q["id"])
                self.reply({"scenario":read_json(folder/"scenario.json"),"paths":arena.paths(folder),
                            "section2":arena.section2(folder)})
            elif name == "/api/file":
                file = q["name"]
                if file not in ARTIFACTS:
                    raise FileNotFoundError("Export not found.")
                self.reply((find(q["id"])/file).read_bytes(),kind=mimetypes.guess_type(file)[0] or "application/octet-stream")
            else:
                self.reply({"error":"Page or action not found."},404)
        except (BrokenPipeError,ConnectionResetError):
            return
        except (ValueError,TypeError,KeyError,PermissionError,FileNotFoundError) as error:
            self.reply({"error":str(error)},400)
        except Exception as error:
            self.reply({"error":str(error)},503)

    def action(self, name, form):
        if name.startswith("/api/live/"):
            return live_action(name[10:], form)
        if name == "/api/competition-run":
            return competition.record(form)
        if name == "/api/practice":
            kind = form["kind"]
            if kind not in STATIC and kind not in bench.ROUTINES:
                raise ValueError("Unknown practice check.")
            robot = bench.Robot(form["ip"])
            ident, folder = new_folder("bench",form)
            runner = bench.sample_static if kind in STATIC else bench.run_recorded
            def worker(stop):
                publish = lambda value:bench.write_json(folder/"result.json",value)
                if kind in STATIC:
                    runner(robot,folder,form,publish)
                else:
                    runner(robot,folder,form,stop,publish)
            start_worker(folder,worker,DEVICE,robot)
            return {"id":ident}
        if name == "/api/stop":
            for stop,robot in list(ACTIVE.values()):
                if robot:
                    stop.set()
            bench.Robot(form["ip"]).get("stop")
            return {"stopped":True}
        if name == "/api/tof-offset":
            folder = find(form["id"])
            stored = read_json(folder/"result.json", {})
            request = read_json(folder/"request.json", {})
            index = stored.get("range_index",-1)
            if (stored.get("type") != "range" or not 0 <= index < 8 or form.get("confirmed") is not True
                    or request.get("ip") != form["ip"]):
                raise ValueError("Select a captured ToF reference from the connected robot.")
            robot = bench.Robot(form["ip"])
            if not DEVICE.acquire(blocking=False):
                raise RuntimeError("Wait for the active device operation.")
            try:
                before = robot.check(robot.state(), idle=True)
                if not 0 < before["tof"][index] < 1200:
                    raise RuntimeError("The selected ToF has no valid reading.")
                text = robot.get("tofzero",{"i":index,"ref":round(stored["reference"])}).decode()
                after = robot.state()
                response = {"sensor":index,"reference":stored["reference"],
                            "previous_offset":before["cal"]["tofo"][index],
                            "saved_offset":after["cal"]["tofo"][index],"reply":text}
                bench.write_json(folder/"tof-offset.json",response)
                return response
            finally:
                DEVICE.release()
        if name == "/api/measurement":
            folder = find(form["id"])
            if not folder.name.startswith("bench-"):
                raise ValueError("Select a practice recording.")
            fields = {k:form[k] for k in ("distance","left","load","slip","braking_distance","notes") if k in form}
            bench.write_json(folder/"measure.json",fields)
            return fields
        if name == "/api/preview":
            ident, folder = new_folder("arena",form)
            scenario = arena.prepare(folder,form)
            if form.get("save") is True:
                update_job(folder,"ready")
            return {"id":ident,"scenario":scenario}
        if name == "/api/simulate":
            folder = find(form["id"])
            if not (folder/"scenario.json").is_file():
                raise ValueError("Generate an arena first.")
            start_worker(folder,lambda _stop:bench.write_json(folder/"result.json",arena.run(folder)),SIM)
            return {"id":folder.name}
        if name == "/api/usb":
            if form.get("confirmed") is not True:
                raise ValueError("Confirm the one-board USB setup.")
            ident, folder = new_folder("usb",form)
            def worker(_stop):
                result = flash.flash(form["target"], form["port"], folder, manual_boot=form.get("manual_boot") is not False)
                bench.write_json(folder/"result.json",result)
            start_worker(folder,worker,DEVICE)
            return {"id":ident}
        raise ValueError("Unknown action.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser",action="store_true")
    parser.add_argument("--port",type=int,default=8765)
    args = parser.parse_args()
    PORT = args.port
    address = f"http://127.0.0.1:{PORT}/"
    with ThreadingHTTPServer(("127.0.0.1",PORT),Handler) as server:
        print(f"GuardianBot Field Kit  {address}",flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        server.serve_forever()
