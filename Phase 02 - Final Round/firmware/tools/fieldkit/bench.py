"""Read and record the real GuardianBot practice test bench."""
from collections import Counter
import csv
import io
import ipaddress
import json
from math import cos, fmod, pi, radians, sin
from statistics import median, pstdev
import struct
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

RANGE_NAMES = ["front", "front-left", "front-right", "left-front", "left-rear", "right-front", "right-rear", "back"]
COLOURS = ("blue", "white", "green", "red", "black")
ROUTINES = {
    "stationary": (4, "static"), "drive1m": (19, "floor"), "turn90": (17, "floor"),
    "step": (5, "stand"), "deadzone": (12, "stand"), "kff": (9, "stand"),
    "dirspin": (5, "stand"), "drift": (13, "static"), "slip": (9, "floor"),
    "line": (6, "floor"), "servo": (8, "static"), "white": (6, "static"),
}
HTTP = build_opener(ProxyHandler({}))


class Robot:
    def __init__(self, address):
        ip = ipaddress.IPv4Address(address)
        if not any(ip in ipaddress.ip_network(prefix) for prefix in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")):
            raise ValueError("Enter the practice robot's private IPv4 address.")
        self.base = f"http://{ip}"

    def get(self, name, fields=None, timeout=4):
        query = "?" + urlencode(fields) if fields else ""
        with HTTP.open(self.base + "/api/" + name + query, timeout=timeout) as response:
            return response.read()

    def state(self):
        try:
            return json.loads(self.get("state"))
        except HTTPError as error:
            if error.code == 404 and self.is_brain():
                raise RuntimeError(BRAIN_IMAGE) from None
            raise

    def is_brain(self):
        """The brain web image (esp32s3_brain_web / S1 exit web practice) answers /api/s, the test bench does not."""
        try:
            return "running" in json.loads(self.get("s", timeout=3))
        except (OSError, ValueError):
            return False

    def check(self, state, idle=False):
        if not state.get("fw", "").startswith("test bench") or not state.get("link", {}).get("ok"):
            raise RuntimeError("Connect the ESP test bench and wait for a live Mega link.")
        if idle and (state["routine"]["running"] or any(state["diag"]["pwm"]) or state["cmd"]["vl"] or state["cmd"]["vr"]):
            raise RuntimeError("Wait for the wheels and test routine to stop.")
        return state

    def camera(self):
        try:
            return json.loads(self.get("grid"))
        except HTTPError as error:
            if error.code != 404:
                raise
        # the brain web image: the same 48 x 32 picture (gains in the X-Cam header), in the test bench grid format
        with HTTP.open(self.base + "/api/camraw", timeout=4) as response:
            raw, xcam = response.read(), response.headers.get("X-Cam") or "1,1,1"
        return brain_grid(raw, tuple(float(v) for v in xcam.split(",")[:3]))


BRAIN_IMAGE = ("This robot runs the brain web image (Section 1/2/3 practice), not the test bench: it has no /api/state. "
               "Watch it in the Live run tab (pose, log, maze and camera, also during runs). Calibration and Practice "
               "need the esp32s3_testbench image.")


def classify(r, g, b):
    """esp32s3_brain/colour.h classify(): F floor, B blue, G green, . junk."""
    m, d = max(r, g, b), max(r, g, b) - min(r, g, b)
    if m < 60:
        return "F"
    if d >= 0.15 * m:
        h = fmod((g - b) / d + 6, 6) if m == r else (b - r) / d + 2 if m == g else (r - g) / d + 4
        h *= 60
        if 195 <= h <= 290:
            return "B"
        if 95 <= h <= 170 and d >= 0.25 * m:
            return "G"
        if (h < 20 or h > 340) and r > 100:
            return "F"
    return "."


def brain_grid(raw, gains=(1.0, 1.0, 1.0)):
    """/api/camraw (48 x 32 RGB565, little endian) -> the test bench /api/grid JSON."""
    w, h = 48, 32
    if len(raw) != w * h * 2:
        raise RuntimeError("The brain sent %d camera bytes, expected %d." % (len(raw), w * h * 2))
    px = list(struct.unpack("<%dH" % (w * h), raw))
    cls = "".join(classify(min(255, (v >> 11 & 31) * 255 / 31 * gains[0]), min(255, (v >> 5 & 63) * 255 / 63 * gains[1]),
                           min(255, (v & 31) * 255 / 31 * gains[2])) for v in px)
    return {"w": w, "h": h, "px": px, "cls": cls, "gain": list(gains), "source": "brain /api/camraw"}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")


def summary_fields(samples, key, count, limit=None):
    stats = []
    for i in range(count):
        values = [s[key][i] for s in samples if limit is None or 0 < s[key][i] < limit]
        stats.append({"median":round(median(values), 2), "spread":round(pstdev(values), 2), "valid":len(values)}
                     if values else {"median":None, "spread":None, "valid":0})
    return stats


def read_retry(load):
    for attempt in range(3):
        try:
            return load()
        except OSError:
            if attempt == 2:
                raise
            sleep(.3)


def sample_static(robot, folder, form, publish):
    kind = form["kind"]
    label = form["label"]
    samples = []
    for _ in range(8):
        samples.append(robot.check(read_retry(robot.state), idle=True))
        sleep(.22)
    result = {"type":kind, "label":label, "count":len(samples)}
    if kind == "range":
        distance = float(form["distance"])
        if not 30 <= distance <= 2000:
            raise ValueError("Measure a reference from 30 to 2000 mm.")
        stats = summary_fields(samples, "tof", 8, 1200) + summary_fields(samples, "us", 2, 2500)
        names = [f"ToF {n}" for n in RANGE_NAMES] + ["Sonar front", "Sonar back"]
        chosen = int(form["range_index"])
        if not 0 <= chosen < len(names):
            raise ValueError("Select the sensor facing the reference target.")
        result["range_index"], result["reference"] = chosen, distance
        result["readings"] = [
            {"label":n, **s, "reference":distance if i == chosen else None,
             "error":round(s["median"]-distance, 1) if i == chosen and s["median"] is not None else None}
            for i, (n, s) in enumerate(zip(names, stats))
        ]
    elif kind == "line-sample":
        result["readings"] = [{"label":f"QTR {i+1}", **s} for i,s in enumerate(summary_fields(samples, "line", 8))]
        result["values"] = [r["median"] for r in result["readings"]]
    elif kind in ("colour", "camera"):
        result["readings"] = [{"label":n, **s} for n,s in zip(("TCS red", "TCS green", "TCS blue", "TCS clear"),
                                                            summary_fields(samples, "tcsFloor", 4))]
        result["floor_rgb"] = [s["median"] for s in summary_fields(samples, "floorRGB", 3)]
        result["floor_classes"] = dict(Counter(s["floorCls"] for s in samples))
        if kind == "camera" or samples[-1].get("cam", {}).get("ok"):
            grids = [read_retry(robot.camera)]
            for _ in range(2):
                try:
                    sleep(.25)
                    grids.append(robot.camera())
                except OSError:
                    break
            write_json(folder / "camera-grid.json", grids)
            last = grids[-1]
            w, h = last["w"], last["h"]
            indices = [r*w+c for r in range(h//4,3*h//4) for c in range(w//4,3*w//4)]
            roi = [last["px"][i] for i in indices]
            result["camera_rgb"] = [round(median((p >> shift & mask)*255/mask for p in roi), 1)
                                    for shift,mask in ((11,31),(5,63),(0,31))]
            result["camera_classes"] = dict(Counter(last["cls"][i] for i in indices))
            result["camera_fps"] = samples[-1]["cam"]["fps"]
    else:
        raise ValueError("Choose a range, colour, camera or line sensor measurement.")
    write_json(folder / "telemetry.json", samples)
    publish(result)


def summarise_csv(content, cpr):
    records = list(csv.DictReader(io.StringIO(content)))
    if not records:
        raise RuntimeError("The onboard log contains no samples.")
    start = next((i for i,r in enumerate(records) if int(r["cmd_vl"]) or int(r["cmd_vr"])), 0)
    first = records[max(start-1,0)]
    yaw = float(first["yaw_deg"])
    start_ms = int(records[start]["ms"])
    startup = [r for r in records[start:] if int(r["ms"])-start_ms <= 500]
    final = records[-1]
    scale = 43*pi/cpr
    fields = ["ms","encL","encR","yaw_deg","gz_dps","vbat_mv","mA_L","mA_R","pwm_LR","cmd_vl","cmd_vr","servo_l","servo_r"]
    series = [{k:float(r[k]) for k in fields if r.get(k) is not None} for r in records]
    x = y = 0.0
    trajectory = [[0.0,0.0]]
    zero = max(0,start-1)
    for a,b in zip(series[zero:],series[zero+1:]):
        length = ((b["encL"]-a["encL"])+(b["encR"]-a["encR"]))*scale/2
        heading = radians((a["yaw_deg"]+b["yaw_deg"])/2-yaw)
        x += length*cos(heading)
        y += length*sin(heading)
        trajectory.append([round(x,2),round(y,2)])
    return {
        "frames":len(records), "first_500ms_frames":len(startup),
        "startup_peak_deg":round(max(abs(float(r["yaw_deg"])-yaw) for r in startup), 2),
        "duration_ms":int(final["ms"])-int(first["ms"]),
        "distance_mm":round(sum(int(final[k])-int(first[k]) for k in ("encL","encR"))*scale/2, 2),
        "peak_current_ma":[max(r.get(k,0) for r in series) for k in ("mA_L","mA_R")],
        "battery_min_mv":min(r["vbat_mv"] for r in series),
        "max_gap_ms":max((b["ms"]-a["ms"] for a,b in zip(series,series[1:])),default=0),
        "series":series, "trajectory":trajectory,
    }


def profile(robot, form, stopped):
    accel, brake = float(form["accel"]), float(form["brake"])
    top = int(form["speed"])
    if not (.2 <= accel <= 1.5 and .25 <= brake <= 1.5 and 80 <= top <= 200):
        raise ValueError("Choose acceleration 0.2–1.5, braking 0.25–1.5, and speed 80–200 mm/s.")
    up = top/(1000*accel)
    down = top/(1000*brake)
    hold = .6
    start = monotonic()
    while (t := monotonic()-start) < up+hold+down and not stopped.is_set():
        speed = min(top, t*accel*1000, (up+hold+down-t)*brake*1000)
        robot.get("cmd", {"vl":round(speed), "vr":round(speed)}, timeout=.6)
        sleep(.075)
    return {"profile_mm":round(top*(hold+(up+down)/2), 1), "accel_m_s2":accel, "brake_m_s2":brake, "speed_mm_s":top}


def line_track(robot, form, stopped):
    white, black = [float(v) for v in form["white"]], [float(v) for v in form["black"]]
    if len(white) != 8 or len(black) != 8 or any(b-w < 30 for w,b in zip(white,black)):
        raise ValueError("Capture all eight sensors on white and on black first.")
    # Raw Mega QTR times rise on black. Channel 1 must be on the chosen side.
    if form.get("line_order") not in ("left", "right"):
        raise ValueError("Confirm which side QTR channel 1 is on.")
    sign = 1 if form["line_order"] == "left" else -1
    observed = []
    started = monotonic()
    while monotonic()-started < 2.5 and not stopped.is_set():
        s = robot.check(robot.state())
        darkness = [max(0,min(1,(v-w)/(b-w))) for v,w,b in zip(s["line"],white,black)]
        total = sum(darkness)
        if total < .55 or total > 6.5:
            return {"tracked_samples":len(observed), "reason":"Line lost or all sensors dark. Stop."}
        center = sign*sum((3.5-i)*d for i,d in enumerate(darkness))/total
        steer = round(max(-20,min(20,center*9)))
        observed.append(round(center, 2))
        robot.get("cmd", {"vl":55-steer, "vr":55+steer}, timeout=.6)
        sleep(.055)
    return {"tracked_samples":len(observed), "peak_error_sensor_pitches":max(map(abs,observed),default=0),
            "reason":"Stopped" if stopped.is_set() else "Timed practice line check completed"}


def run_recorded(robot, folder, form, stopped, publish):
    name = form["kind"]
    duration, arrangement = ROUTINES[name]
    if form.get("confirmed") is not True:
        raise ValueError(f"Confirm the {arrangement} setup for this practice test.")
    before = robot.check(robot.state(), idle=True)
    if before.get("cal", {}).get("cpr") != 897:
        raise RuntimeError("The installed pair should show the saved 897 CPR before running this check.")
    if before["log"]["on"]:
        raise RuntimeError("The bench is already recording.")
    if before["log"]["rows"]:
        (folder / "previous-onboard.csv").write_bytes(robot.get("log.csv",timeout=14))
    result = {"type":name,"label":form["label"]}
    write_json(folder / "before.json", before)
    assert robot.get("log", {"secs":duration}).strip() == b"recording"
    samples = []
    try:
        if name == "slip":
            result.update(profile(robot, form, stopped))
        elif name == "line":
            result.update(line_track(robot, form, stopped))
        elif name == "servo":
            values = {"sl":int(form["grip"]), "sr":int(form["lift"]), "tilt":int(form["tilt"])}
            if not (0 <= values["sl"] <= 30 and 0 <= values["sr"] <= 34 and 60 <= values["tilt"] <= 115):
                raise ValueError("Use the practice servo limits printed in the panel.")
            robot.get("cmd", values)
            stopped.wait(1.4)
            result["servo_command_deg"] = values
            result["actual_servo_state"] = robot.state().get("servo")
        elif name == "stationary":
            stopped.wait(2.5)
        else:
            routine = "wb" if name == "white" else name
            args = {"name":routine}
            if name == "dirspin":
                args["side"] = int(form.get("side",0) == 1)
            if robot.get("routine",args).strip() != b"ok":
                raise RuntimeError("The bench did not accept the routine.")
            limit = monotonic()+duration-.5
            while monotonic() < limit and not stopped.wait(.42):
                try:
                    s = robot.check(robot.state())
                except TimeoutError:
                    continue
                samples.append(s)
                if s["ms"] < before["ms"] or s["cal"]["cpr"] != 897:
                    raise RuntimeError("Bench reset or calibration changed during the run.")
                if s["routine"]["name"] == routine and not s["routine"]["running"]:
                    result["routine"] = s["routine"]
                    break
            if "routine" not in result and not stopped.is_set():
                raise RuntimeError("Routine completion was not confirmed within its expected time.")
    finally:
        try:
            if arrangement != "static" or name == "white":
                robot.get("stop")
            if name == "servo":
                robot.get("servooff")
            limit = monotonic()+duration+3
            while True:
                s = robot.state()
                if not s["log"]["on"] or monotonic() > limit:
                    break
                sleep(.45)
            raw = robot.get("log.csv",timeout=16)
            (folder / "onboard.csv").write_bytes(raw)
            result.update(summarise_csv(raw.decode("utf-8"),897))
            result["stopped"] = not any(s["diag"]["pwm"]) and not s["routine"]["running"]
            result["recording_complete"] = not s["log"]["on"] and s["log"]["rows"] == result["frames"]
            write_json(folder / "after.json",s)
        finally:
            write_json(folder / "telemetry.json",samples)
            publish(result)


def inspect_csv(file, cpr):
    return summarise_csv(file.read_text(encoding="utf-8-sig"),cpr)
