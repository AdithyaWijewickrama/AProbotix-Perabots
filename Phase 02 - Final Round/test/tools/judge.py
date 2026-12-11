"""judge.py - neutral supervisor added only to the throwaway test copies (Phase B of docs/TEST_PLAN.md).

Records, without touching the robot:
  judge_path.csv   every 48 ms: t, x, y, yaw, v (m/s), w (rad/s) of the true robot
  judge_result.json section times, collisions (body contact above 5.5 cm), where every game piece ended,
                   where the robot stopped and why the run ended
Section marks: s1 = robot centre past y 1.30 (inside the maze), s2 = past y 2.46 (out of the maze),
end = within 10 cm of the END point (0.13, 3.05). The run ends 3 s after END, after 60 s without moving,
or at 600 s.
"""
import json
import math
from pathlib import Path
import sys
from controller import Supervisor

section2_only = "section2-only" in sys.argv[1:]
sections23 = "sections23" in sys.argv[1:]
leave_open = "leave-open" in sys.argv[1:]
section2_log = Path("../mega_sil/sil_runs/fieldkit.log")

s = Supervisor()
TS = int(s.getBasicTimeStep())
root = s.getRoot().getField("children")
bot, pieces = None, {}
for i in range(root.getCount()):
    n = root.getMFNode(i)
    if n.getTypeName() == "GuardianBot":
        bot = n
    elif n.getTypeName() == "Solid":
        f = n.getField("name")
        nm = f.getSFString() if f else ""
        if nm.startswith(("board_", "collect_")):
            pieces[nm] = n
start_pos = {k: n.getPosition()[:2] for k, n in pieces.items()}
out = open("judge_path.csv", "w")
out.write("t,x,y,yaw,v,w\n")
t, k = 0.0, 0
marks, colls, in_coll = {}, [], False
last_move, last_p = 0.0, None
reason = ""
while s.step(TS) != -1:
    t += TS / 1000.0
    k += 1
    x, y, _ = bot.getPosition()
    R = bot.getOrientation()
    yaw = math.atan2(R[3], R[0])
    vel = bot.getVelocity()
    if k % 3 == 0:
        v = vel[0] * math.cos(yaw) + vel[1] * math.sin(yaw)
        out.write("%.3f,%.4f,%.4f,%.4f,%.3f,%.3f\n" % (t, x, y, yaw, v, vel[5]))
    if "s1" not in marks and y > 1.30:
        marks["s1"] = round(t, 2)
    if "s2" not in marks and y > 2.46:
        marks["s2"] = round(t, 2)
    if "end" not in marks and math.hypot(x - 0.13, y - 3.05) < 0.10:
        marks["end"] = round(t, 2)
    contact_height = 0.006 if section2_only else 0.055
    hit = t > 1 and any(c.getPoint()[2] > contact_height for c in bot.getContactPoints(True))
    if hit and not in_coll:
        colls.append([round(t, 2), round(x, 3), round(y, 3)])
    in_coll = hit
    if last_p is None or math.hypot(x - last_p[0], y - last_p[1]) > 0.02:
        last_p, last_move = (x, y), t
    if (section2_only or sections23) and k % 16 == 0 and section2_log.is_file():
        # The completion line comes after the clue summary and all tile records.
        log = section2_log.read_bytes()
        if b"maze incomplete, saved clues retained" in log or (section2_only and b"section 2 maze done" in log):
            reason = "Section 2 result"
        elif sections23 and b"[S3] stopped:" in log:
            reason = "Section 3 stopped"
        elif sections23 and b"MISSION COMPLETE" in log and "end" in marks:
            reason = "reached END"
    if not (section2_only or sections23) and "end" in marks and t - marks["end"] > 3:
        reason = "reached END"
    elif not reason and t - last_move > 60:
        reason = "no movement for 60 s"
    elif not reason and t > (625 if section2_only else 600):
        reason = "time limit 625 s" if section2_only else "time limit 600 s"
    if reason:
        moved = {}
        for nm, n in pieces.items():
            px, py, pz = n.getPosition()
            moved[nm] = {"start": [round(v, 3) for v in start_pos[nm]], "end": [round(px, 3), round(py, 3), round(pz, 3)]}
        res = {"marks": marks, "collisions": colls, "stopped_at": [round(x, 3), round(y, 3)], "t": round(t, 2),
               "reason": reason, "pieces": moved}
        out.close()
        print("JUDGE RESULT", json.dumps(res["marks"]), "collisions=%d" % len(colls), reason, flush=True)
        pending = Path("judge_result.tmp")
        pending.write_text(json.dumps(res, indent=1), encoding="utf-8")
        pending.replace("judge_result.json")
        for _ in range(10):
            s.step(TS)
        if leave_open:
            print("Run finished. Webots is paused for inspection.", flush=True)
            s.simulationSetMode(Supervisor.SIMULATION_MODE_PAUSE)
            while s.step(TS) != -1:
                pass
        else:
            s.simulationQuit(0)
        break
