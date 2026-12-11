"""Run the repository's replayable Webots scenarios from the local field kit."""
import csv
from hashlib import sha256
import json
import os
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "offline-build" / "fieldkit"
sys.path.insert(0, str(ROOT / "test" / "tools"))
import gen
sys.path.insert(0, str(ROOT / "firmware" / "tools"))
from section2_clues import extract

MAGIC = gen.MAGIC
WEBOTS = Path(os.environ.get("WEBOTS_EXE", r"C:\Program Files\Webots\msys64\mingw64\bin\webots.exe"))
BRAIN = DATA / "brain_sil_verified.exe"
if not BRAIN.is_file():
    BRAIN = DATA / "brain_sil_robot.exe"
SOURCES = ROOT / "simulation"
COLOURS = {"BLUE", "GREEN"}
FIELDKIT_ENCODER_CPR = 897


def validate_layout(form):
    seed = int(form.get("seed", 0))
    start = form.get("start", "full")
    if not 0 <= seed <= 999999 or start not in ("full", "maze", "s3"):
        raise ValueError("Use a seed from 0 to 999999 and a valid section.")
    layout = {}
    custom = form.get("layout") or {}
    if "obstacles" in custom:
        obstacles = custom["obstacles"]
        if len(obstacles) > 43:
            raise ValueError("This arena supports up to 43 boxes.")
        layout["obstacles"] = []
        for x, y in obstacles:
            x, y = round(float(x), 3), round(float(y), 3)
            if not (0.05 <= x <= 2.39 and 0.05 <= y <= 1.17):
                raise ValueError("Keep each 100 mm box fully inside Section 1.")
            layout["obstacles"].append([x, y])
    if "tiles" in custom:
        layout["tiles"] = {}
        for k, value in custom["tiles"].items():
            if not re.fullmatch(r"[0-8],[0-3]", k) or value not in COLOURS:
                raise ValueError("Choose a valid blue or green maze cell.")
            layout["tiles"][k] = value
    for key, bounds in (("v_walls", (1, gen.COLS - 1, 0, gen.ROWS - 1)),
                        ("h_walls", (0, gen.COLS - 1, 1, gen.ROWS - 1))):
        if key in custom:
            first, last, lower, upper = bounds
            walls = set()
            for edge in custom[key]:
                if (len(edge) != 2 or any(type(value) is not int for value in edge)
                        or not first <= edge[0] <= last or not lower <= edge[1] <= upper):
                    raise ValueError("Choose an internal grid edge for each maze wall.")
                walls.add(tuple(edge))
            layout[key] = sorted(walls)
    if "board" in custom:
        layout["board"] = {}
        for k, value in custom["board"].items():
            if not re.fullmatch(r"[1-9]", k) or value not in COLOURS:
                raise ValueError("Choose a valid blue or green board cell.")
            layout["board"][k] = value
    return seed, start, layout


def prepare(folder, form):
    seed, start, layout = validate_layout(form)
    sim = folder / "simulation"
    truth = gen.build("fieldkit", seed, start, output=sim, layout=layout)
    restart = form.get("restart_clues")
    if restart:
        values = tuple(int(value) for value in restart)
        if start != "s3" or len(values) != 4 or len(set(values)) != 4 or not all(1 <= v <= 9 for v in values):
            raise ValueError("A Section 3 restart needs four distinct clues from 1 to 9.")
        truth["clues"].update(zip(("blue","green","right","left"), values))
        truth["clan"] = "BLUE" if values[0] > values[1] else "GREEN"
        truth["winning_cells"] = gen.winning_cells({int(k):v for k,v in truth["board"].items()},truth["clan"])
        truth["restart_source"] = "manual"
    truth["board_xy"] = gen.POS_CELL
    truth["simulation_profile"] = {"acc":0.20,"brk":0.90,"turn_acc":1.5,"turn_cap":0.60,"encoder_cpr":FIELDKIT_ENCODER_CPR,
                                   "floor_sensor":"Rendered RGB when available, geometric RGBC fallback on a black frame"}
    (folder / "scenario.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return truth


def run(folder, *, brain_binary=BRAIN, section2_only=False, leave_open=False):
    sim = folder / "simulation"
    world = sim / "worlds" / "fieldkit.wbt"
    if not WEBOTS.is_file() or not brain_binary.is_file():
        raise RuntimeError("The local Webots executable or compiled SIL brain is unavailable.")
    brain = folder / "firmware" / "sil" / "brain_sil.exe"
    brain.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(brain_binary, brain)
    shutil.copy2(SOURCES / "protos" / "GuardianBot.proto", sim / "protos")
    judge = sim / "controllers" / "judge"
    control = sim / "controllers" / "mega_sil"
    judge.mkdir(parents=True, exist_ok=True)
    control.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "test" / "tools" / "judge.py", judge)
    code = (SOURCES / "controllers" / "mega_sil" / "mega_sil.py").read_text(encoding="utf-8")
    # A complete camera frame must fit while the simulated brain reads its pipe.
    pipe = """if os.name == 'nt':
    import ctypes
    import msvcrt
    from ctypes import wintypes
    read_handle, write_handle = wintypes.HANDLE(), wintypes.HANDLE()
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    if not kernel.CreatePipe(ctypes.byref(read_handle), ctypes.byref(write_handle), None, 65536):
        raise ctypes.WinError(ctypes.get_last_error())
    cam_r = msvcrt.open_osfhandle(read_handle.value, os.O_RDONLY | os.O_BINARY)
    cam_w = msvcrt.open_osfhandle(write_handle.value, os.O_WRONLY | os.O_BINARY)
else:
    cam_r, cam_w = os.pipe()"""
    code = code.replace("cam_r, cam_w = os.pipe()", pipe, 1)
    text = world.read_text(encoding="utf-8").replace("../../simulation/protos/GuardianBot.proto", "../protos/GuardianBot.proto")
    text = text.replace("https://raw.githubusercontent.com/cyberbotics/webots/R2025a/", "webots://")
    truth = json.loads((folder / "scenario.json").read_text(encoding="utf-8"))
    if section2_only and truth["start"] != "maze":
        raise ValueError("Section 2 verification requires a maze start.")
    # Run the hardware turning controller with the latest logged conservative motion settings.
    floor_layout = (folder / "scenario.json").resolve().as_posix()
    encoder_cpr = truth.get("simulation_profile", {}).get("encoder_cpr", FIELDKIT_ENCODER_CPR)
    args = f'"tag=fieldkit" "acc=0.20" "brk=0.90" "tacc=1.5" "tw=0.60" "cpr={encoder_cpr}" "floor-layout={floor_layout}"'
    if section2_only:
        args += ' "maze-console"'
    if truth["start"] == "s3":
        args += ' "section3"'
        text = re.sub(r'\n  controllerArgs \[ "section3" "clues=[0-9,]+" \]', '', text)
        clues = truth["clues"]
        insert = (
            "        if section3:\n"
            f"            for key, val in zip(('nb', 'ng', 'R', 'L'), {tuple(clues[k] for k in ('blue','green','right','left'))!r}):\n"
            "                f.write(b'%s 4\\n' % key.encode() + struct.pack('<i', val) + b'\\n')\n"
        )
        code = code.replace("if trace:\n    trace.write", insert + "if trace:\n    trace.write", 1)
    elif truth["start"] == "maze":
        code = code.replace("btn = 1 if 10 <= k < 16 and not section3 else 0",
                            "btn = 2 if 10 <= k < 16 else 0", 1)
    (control / "mega_sil.py").write_text(code, encoding="utf-8")
    text = text.replace('controller "test_runner"', f'controller "mega_sil"\n  controllerArgs [ {args} ]\n  supervisor TRUE')
    judge_args = ''
    if section2_only:
        judge_args = '\n  controllerArgs [ "section2-only"' + (' "leave-open"' if leave_open else '') + ' ]'
    text += f'\nRobot {{\n  name "judge"\n  controller "judge"{judge_args}\n  supervisor TRUE\n}}\n'
    world.write_text(text, encoding="utf-8")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = [str(WEBOTS), "--batch", "--mode=fast", "--no-rendering", "--minimize", "--stdout", "--stderr", f"--port={port}", str(world)]
    log = folder / "webots.log"
    if leave_open:
        command = [str(WEBOTS), "--mode=fast", f"--port={port}", str(world)]
        process = subprocess.Popen(command, cwd=sim, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0)
        deadline = time.monotonic() + 600
        result_path = judge / "judge_result.json"
        while not result_path.is_file() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.25)
        exit_code = "left open" if result_path.is_file() and process.poll() is None else process.poll()
    else:
        try:
            with log.open("wb") as stream:
                result = subprocess.run(command, cwd=sim, stdout=stream, stderr=subprocess.STDOUT, timeout=600 if section2_only else 330)
                exit_code = result.returncode
        except subprocess.TimeoutExpired:
            exit_code = "wall-clock timeout"
    for source, dest in ((judge / "judge_path.csv", "true-path.csv"), (judge / "judge_result.json", "judge.json"),
                         (control / "sil_runs" / "fieldkit.csv", "odometry.csv"),
                         (control / "sil_runs" / "fieldkit.log", "brain.log"),
                         (control / "sil_runs" / "fieldkit.map", "brain-map.bin")):
        if source.is_file():
            shutil.copy2(source, folder / dest)
    clues = section2(folder)
    (folder / "section2.json").write_text(json.dumps(clues, indent=2), encoding="utf-8")
    return {"webots_exit": exit_code, "judge_complete": (folder / "judge.json").is_file(), "encoder_cpr": encoder_cpr,
            "brain_sha256": sha256(brain.read_bytes()).hexdigest()}


def section2(folder):
    truth = json.loads((folder / "scenario.json").read_text(encoding="utf-8"))
    log = folder / "brain.log"
    if truth["start"] == "s3":
        return {"restart":True, "expected":{k:truth["clues"][k] for k in ("blue","green","right","left")}, "detected":None}
    return extract(log.read_text(encoding="utf-8",errors="replace") if log.is_file() else "", truth["clues"])


def paths(folder):
    output = {}
    for filename, key, fields in (
        ("true-path.csv", "truth", ("t","x","y")),
        ("odometry.csv", "estimate", ("t_sim","brain_x","brain_y"))
    ):
        path = folder / filename
        if not path.is_file():
            continue
        with path.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        step = max(1, len(rows) // 3500)
        output[key] = [[round(float(row[f]), 4) for f in fields] for row in rows[::step] if all(row.get(f) for f in fields)]
    if (folder / "judge.json").is_file():
        output["judge"] = json.loads((folder / "judge.json").read_text(encoding="utf-8"))
    return output
