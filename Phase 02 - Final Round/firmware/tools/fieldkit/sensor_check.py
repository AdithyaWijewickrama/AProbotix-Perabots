"""Sensor check for the Live run tab: compare hand-measured values with what the brain reports.

Idle only. A capture takes 10 samples over about 2 s (/api/s and /api/col, one request at a time through live.py)
and compares the median of each reading with the team's measurement. Saved to <runs>/sensor-checks/<date>-<n>.json.

What the brain reports (esp32s3_brain/web_debug.h, practice web image):
  /api/s   x, y (m), h (deg, fused yaw), gr (Mega gyro yaw, deg), d[9] mm (sonar front, then ToF front, front-left,
           front-right, left-front, left-rear, right-front, right-rear, back; >= 2400 = no reading), vbat (mV),
           eL / eR (encoder counts), cpr, rw (m)
  /api/col tcs (floor class), tcsRGB, tcsRaw, cam (camera class, lower middle), camRGB, line[8] (white high, black low),
           lineW, lineB
The colour classes only tell BLUE and GREEN apart: white, red and black fall into "floor" or "junk" (colour.h).
"""
from datetime import datetime
import json
from math import cos, hypot, pi, sin
import re
from statistics import median
from time import monotonic, sleep

TOF_NAMES = ["front", "front-left", "front-right", "left-front", "left-rear", "right-front", "right-rear", "back"]
COLOURS = ("white", "blue", "green", "red", "black")
# what the brain's classifiers make of each reference colour (colour.h classifyTcs / classify)
TCS_EXPECT = {"white": "junk", "black": "floor", "blue": "BLUE", "green": "GREEN", "red": "junk"}
CAM_EXPECT = {"white": "junk", "black": "floor", "blue": "BLUE", "green": "GREEN", "red": "floor"}
TOL = {"tof": 20.0, "sonar": 20.0, "heading": 3.0, "pose": 30.0, "battery": 0.2}
NOT_REPORTED = "not reported by this firmware"


def wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def med(values):
    values = [v for v in values if v is not None]
    return median(values) if values else None


def med_angle(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    ref = values[0]
    return wrap(ref + median(wrap(v - ref) for v in values))


def mode(values):
    values = [v for v in values if v is not None]
    return max(set(values), key=values.count) if values else None


def num(value):
    if value is None or value == "":
        return None
    return float(value)


def sample(live, count=10, span=2.0):
    """count samples of /api/s and /api/col over about span seconds; medians of every reading."""
    live._idle("a sensor check needs the robot still and idle")
    status, col = [], []
    t0 = monotonic()
    for k in range(count):
        entry, body, _ = live._request("/api/s?since=%d" % live.seq, "status")
        if entry["ok"]:
            d = json.loads(body.decode("utf-8", "replace"), strict=False)
            if d.get("running"):
                raise RuntimeError("The robot started running: sensor check stopped.")
            status.append(d)
        entry, body, _ = live._request("/api/col", "col")
        if entry["ok"]:
            col.append(json.loads(body.decode("utf-8", "replace")))
        wait = t0 + (k + 1) * span / count - monotonic()
        if wait > 0:
            sleep(wait)
    if not status:
        raise RuntimeError("No status answer from the robot during the capture.")
    first = status[0]
    get = lambda key: med([s.get(key) for s in status]) if key in first else None
    r = {"samples": len(status), "col_samples": len(col),
         "x": get("x"), "y": get("y"), "h": med_angle([s.get("h") for s in status]) if "h" in first else None,
         "gr": med_angle([s.get("gr") for s in status]) if "gr" in first else None,
         "vbat": get("vbat"), "eL": get("eL"), "eR": get("eR"), "cpr": get("cpr"), "rw": get("rw"),
         "d": [med([s["d"][i] for s in status if len(s.get("d", [])) > i]) for i in range(9)] if "d" in first else None,
         "state": first.get("state"), "link": first.get("link")}
    if col:
        c0 = col[0]
        r.update({"tcs": mode([c.get("tcs") for c in col]) if "tcs" in c0 else None,
                  "tcsRGB": [med([c["tcsRGB"][i] for c in col]) for i in range(3)] if "tcsRGB" in c0 else None,
                  "cam": mode([c.get("cam") for c in col]) if "cam" in c0 else None,
                  "camRGB": [med([c["camRGB"][i] for c in col]) for i in range(3)] if "camRGB" in c0 else None,
                  "line": [med([c["line"][i] for c in col]) for i in range(8)] if "line" in c0 else None,
                  "lineW": med([c.get("lineW") for c in col]) if "lineW" in c0 else None,
                  "lineB": med([c.get("lineB") for c in col]) if "lineB" in c0 else None})
    return r


def mark(live):
    """Readings before turning / pushing the robot by hand (3 quick samples)."""
    r = sample(live, count=3, span=0.6)
    live.check_mark = {k: r.get(k) for k in ("x", "y", "h", "gr", "eL", "eR", "cpr", "rw")}
    live.check_mark["time"] = datetime.now().isoformat(timespec="seconds")
    return live.check_mark


def row(name, unit, measured, reported, diff=None, tol=None, ok=None, note=""):
    return {"name": name, "unit": unit, "measured": measured, "reported": reported, "diff": diff, "tol": tol,
            "result": None if ok is None else ("PASS" if ok else "FAIL"), "note": note}


def compare(r, form, mark_before):
    m = form.get("measured", {})
    tol = dict(TOL, **{k: float(v) for k, v in (form.get("tol") or {}).items() if v not in (None, "")})
    rows = []

    def numeric(name, unit, meas, rep, t, scale=1.0, angle=False, note=""):
        if rep is None:
            rows.append(row(name, unit, meas, NOT_REPORTED, note=note))
            return
        nd = 3 if unit == "V" else 1
        rep = round(rep * scale, nd)
        if meas is None:
            rows.append(row(name, unit, None, rep, note=note))
            return
        diff = round(wrap(rep - meas) if angle else rep - meas, nd)
        rows.append(row(name, unit, meas, rep, diff, t, abs(diff) <= t, note))

    pose = form.get("true_pose") or {}
    numeric("pose x", "mm", None if num(pose.get("x")) is None else num(pose["x"]) * 1000, r.get("x"), tol["pose"], 1000)
    numeric("pose y", "mm", None if num(pose.get("y")) is None else num(pose["y"]) * 1000, r.get("y"), tol["pose"], 1000)
    numeric("pose heading", "deg", num(pose.get("h")), r.get("h"), tol["heading"], angle=True)
    d = r.get("d")
    for i, name in enumerate(TOF_NAMES):
        rep = d[i + 1] if d else None
        meas = num(m.get("tof%d" % i))
        if rep is not None and rep >= 2400:
            rows.append(row("ToF " + name, "mm", meas, "no reading", ok=False if meas is not None else None,
                            tol=tol["tof"] if meas is not None else None, note="the brain sends >= 2400 when the ToF sees nothing"))
        else:
            numeric("ToF " + name, "mm", meas, rep, tol["tof"])
    rep = d[0] if d else None
    meas = num(m.get("sonar"))
    if rep is not None and rep >= 2400:
        rows.append(row("sonar front", "mm", meas, "no echo", tol=tol["sonar"] if meas is not None else None,
                        ok=False if meas is not None else None))
    else:
        numeric("sonar front", "mm", meas, rep, tol["sonar"])
    numeric("battery", "V", num(m.get("battery")), None if r.get("vbat") is None else r["vbat"] / 1000.0, tol["battery"])

    for key, label, expect, cls, rgb in (("floor_colour", "floor colour (TCS)", TCS_EXPECT, "tcs", "tcsRGB"),
                                         ("camera_colour", "camera colour", CAM_EXPECT, "cam", "camRGB")):
        meas = m.get(key) or None
        rep = r.get(cls)
        rgbv = r.get(rgb)
        text = NOT_REPORTED if rep is None else rep + (" RGB %s" % "/".join("%.0f" % v for v in rgbv) if rgbv else "")
        if rep is None or meas is None:
            rows.append(row(label, "class", meas, text))
        else:
            want = expect[meas]
            rows.append(row(label, "class", meas, text, ok=rep == want,
                            note="the brain should say %s for %s (it only tells blue and green apart)" % (want, meas)))

    line_meas = m.get("line")
    line = r.get("line")
    if line is None or r.get("lineW") is None or r.get("lineB") is None:
        rows.append(row("line array (on black)", "8 ch", line_meas, NOT_REPORTED))
    else:
        mid = (r["lineW"] + r["lineB"]) / 2
        black = [v < mid for v in line]
        rep = "".join("B" if b else "w" for b in black) + " (values " + " ".join("%.0f" % v for v in line) + ")"
        if line_meas is None:
            rows.append(row("line array (on black)", "8 ch", None, rep))
        else:
            want = [bool(v) for v in line_meas]
            rows.append(row("line array (on black)", "8 ch", "".join("B" if b else "w" for b in want), rep,
                            ok=want == black, note="B = channel on black (value below the white/black midpoint %.0f)" % mid))

    turn = num(m.get("gyro_turn"))
    push = num(m.get("wheel_push"))
    if (turn is not None or push is not None) and not mark_before:
        rows.append(row("hand turn / push", "", None, "press 'Mark before' first", note="no before reading"))
    if mark_before and turn is not None:
        numeric("gyro: hand turn (fused heading)", "deg", turn,
                None if r.get("h") is None or mark_before.get("h") is None else wrap(r["h"] - mark_before["h"]),
                tol["heading"], angle=True)
        numeric("gyro: hand turn (Mega yaw gr)", "deg", turn,
                None if r.get("gr") is None or mark_before.get("gr") is None else wrap(r["gr"] - mark_before["gr"]),
                tol["heading"], angle=True)
    if mark_before and push is not None:
        enc = None
        if None not in (r.get("eL"), r.get("eR"), r.get("cpr"), r.get("rw"), mark_before.get("eL"), mark_before.get("eR")) and r["cpr"]:
            per = 2 * pi * r["rw"] * 1000 / r["cpr"]
            dl, dr = (r["eL"] - mark_before["eL"]) * per, (r["eR"] - mark_before["eR"]) * per
            enc = (abs(dl) + abs(dr)) / 2
            note = "left %.0f mm, right %.0f mm (signs depend on the direction bits)" % (dl, dr)
        else:
            note = ""
        numeric("wheels: hand push (encoders)", "mm", push, enc, tol["pose"], note=note)
        moved = None if None in (r.get("x"), r.get("y"), mark_before.get("x"), mark_before.get("y")) else \
            hypot(r["x"] - mark_before["x"], r["y"] - mark_before["y"]) * 1000
        numeric("wheels: hand push (pose change)", "mm", push, moved, tol["pose"],
                note="only if the brain integrates odometry while idle")
    return rows, tol


def summary(name, ip, rows, r):
    judged = [x for x in rows if x["result"]]
    passed = sum(x["result"] == "PASS" for x in judged)
    parts = []
    for x in judged:
        diff = "" if x["diff"] is None else " (%+g %s)" % (x["diff"], x["unit"])
        parts.append("%s measured %s, robot %s%s %s" % (x["name"], x["measured"], x["reported"], diff, x["result"]))
    text = ("Sensor check %s (Field Kit Live run, %s, robot idle, median of %d status / %d colour samples): %s. "
            "%d of %d checks passed." % (name, ip, r["samples"], r.get("col_samples", 0),
                                          "; ".join(parts) if parts else "no measured values entered", passed, len(judged)))
    return text


def capture(live, form):
    r = sample(live)
    rows, tol = compare(r, form, getattr(live, "check_mark", None))
    folder = live.runs_dir / "sensor-checks"
    folder.mkdir(parents=True, exist_ok=True)
    stem = datetime.now().strftime("%Y-%m-%d") + "-"
    n = 1 + max([int(mm.group(1)) for f in folder.glob(stem + "*.json")
                 if (mm := re.fullmatch(re.escape(stem) + r"(\d+)\.json", f.name))] or [0])
    name = "%s%d" % (stem, n)
    result = {"name": name, "time": datetime.now().isoformat(timespec="seconds"), "ip": live.ip,
              "label": form.get("label", ""), "true_pose": form.get("true_pose"), "measured": form.get("measured"),
              "tolerances": tol, "mark_before": getattr(live, "check_mark", None), "reported_median": r, "rows": rows}
    result["summary"] = summary(name, live.ip, rows, r)
    (folder / (name + ".json")).write_text(json.dumps(result, indent=2), encoding="utf-8")
    result["file"] = str(folder / (name + ".json"))
    return result


def end_pose(live, form):
    """Measured end pose of a saved run vs the brain's last estimate; stored in the run folder."""
    run = live.load(form["name"])
    if not run["track"]:
        raise ValueError("This run has no pose samples.")
    t, x, y, h = run["track"][-1]
    mx, my, mh = num(form.get("x")), num(form.get("y")), num(form.get("h"))
    if mx is None or my is None:
        raise ValueError("Enter the measured end x and y (m).")
    result = {"run": form["name"], "time": datetime.now().isoformat(timespec="seconds"),
              "measured": {"x": mx, "y": my, "h": mh, "note": form.get("note", "")},
              "brain_end": {"t": t, "x": x, "y": y, "h": h},
              "error_mm": {"x": round((x - mx) * 1000, 1), "y": round((y - my) * 1000, 1),
                           "distance": round(hypot(x - mx, y - my) * 1000, 1)},
              "error_deg": None if mh is None else round(wrap(h - mh), 1)}
    # the error along / across the robot's measured heading (e.g. parking offset at the maze opening)
    if mh is not None:
        a = mh * pi / 180
        dx, dy = x - mx, y - my
        result["error_mm"]["along_heading"] = round((dx * cos(a) + dy * sin(a)) * 1000, 1)
        result["error_mm"]["left_of_heading"] = round((-dx * sin(a) + dy * cos(a)) * 1000, 1)
    result["summary"] = ("Run %s end pose: measured x %.3f y %.3f m%s, brain estimate x %.3f y %.3f m heading %.1f° "
                         "-> error %.0f mm%s." % (form["name"], mx, my, "" if mh is None else " heading %.1f°" % mh,
                                                  x, y, h, result["error_mm"]["distance"],
                                                  "" if mh is None else ", %+.1f°" % result["error_deg"]))
    (live.runs_dir / form["name"] / "end-pose-check.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
