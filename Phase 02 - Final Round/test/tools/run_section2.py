"""Run and score maze-only Webots scenarios against a fresh SIL brain."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "firmware" / "tools" / "fieldkit"))
import arena


def count_visits(trace):
    """Count distinct cell centre arrivals from the judge's true positions."""
    if not trace.is_file():
        return None
    visited = set()
    previous = None
    repeats = 0
    with trace.open(newline="", encoding="utf-8") as stream:
        for sample in csv.DictReader(stream):
            fx = (float(sample["x"]) - arena.gen.MX0) / arena.gen.CELL - 0.5
            fy = (float(sample["y"]) - arena.gen.MY0) / arena.gen.CELL - 0.5
            c, r = round(fx), round(fy)
            if (0 <= c < arena.gen.COLS and 0 <= r < arena.gen.ROWS
                    and max(abs(fx - c), abs(fy - r)) * arena.gen.CELL < 0.06
                    and (c, r) != previous):
                previous = c, r
                repeats += previous in visited
                visited.add(previous)
    return {"unique": len(visited), "repeat_entries": repeats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for run evidence")
    parser.add_argument("seeds", type=int, nargs="+")
    parser.add_argument("--brain", type=Path, required=True, help="SIL executable built with SIL_S2_ONLY")
    parser.add_argument("--leave-open", action="store_true", help="Show Webots and pause at the result")
    parser.add_argument("--include-section3", action="store_true", help="Continue through Section 3 from the maze")
    args = parser.parse_args()
    if args.leave_open and len(args.seeds) != 1:
        parser.error("--leave-open takes one seed")
    output = args.output.resolve()
    brain = args.brain.resolve()
    if not brain.is_file():
        parser.error(f"SIL executable missing: {brain}")
    output.mkdir(parents=True)
    results = []
    for seed in args.seeds:
        folder = output / f"seed-{seed}"
        folder.mkdir()
        truth = arena.prepare(folder, {"seed": seed, "start": "maze"})
        status = arena.run(folder, brain_binary=brain, section2_only=not args.include_section3,
                           sections23=args.include_section3, leave_open=args.leave_open)
        report = arena.section2(folder)
        judge = json.loads((folder / "judge.json").read_text()) if status["judge_complete"] else {}
        x, y = judge.get("stopped_at", (0, 0))
        col, row = arena.gen.END
        exit_x = arena.gen.MX0 + (col + 0.5) * arena.gen.CELL
        exit_y = arena.gen.MY0 + (row + 0.5) * arena.gen.CELL
        expected_tiles = set()
        for key, colour in truth["maze"]["tiles"].items():
            c, r = map(int, key.split(","))
            expected_tiles.add((c + 1, r + 1, colour))
        tiles = {(tile["column"], tile["row"], tile["colour"]) for tile in report["tiles_counted"]}
        collisions = judge.get("collisions")
        reached = report["reached_exit"] and (
            "s2" in judge.get("marks", {}) if args.include_section3 else
            abs(x - exit_x) <= 0.08 and abs(y - exit_y) <= 0.08
        )
        steps = len(truth["clues"]["clue_path"]) - 1
        log_path = folder / "brain.log"
        log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
        visits = re.search(r"S2_VISITS unique=(\d+) repeat_entries=(\d+)", log)
        reverse_lengths = [int(cells) for cells in re.findall(r"S2_REVERSE done at c\d+ r\d+ cells=(\d+)", log)]
        result = {
            "seed": seed, **status, "reason": judge.get("reason"), "true_stop": [x, y],
            "reached_exit": bool(reached), "collisions": collisions, "duration_s": report["duration_s"],
            "clues": report["matches"], "expected_steps": steps, "route_steps": report["route_steps"],
            "missing_tiles": sorted(expected_tiles - tiles), "unexpected_tiles": sorted(tiles - expected_tiles),
            "link_losses": log.count("link lost - waiting for the Mega"),
            "other_section_started": "section 1 done" in log or "[S3]" in log,
            "true_visits": count_visits(folder / "true-path.csv"),
            "brain_visits": dict(zip(("unique", "repeat_entries"), map(int, visits.groups()))) if visits else None,
            "reverse_exits": log.count("S2_REVERSE done"),
            "longest_reverse_cells": max(reverse_lengths, default=0),
            "reverse_stops": log.count("S2_REVERSE stopped"),
        }
        maze_passed = bool(
            status["webots_exit"] in (0, "left open") and reached and report["matches"] and all(report["matches"].values())
            and report["route_steps"] == steps and tiles == expected_tiles
            and not result["link_losses"] and not result["reverse_stops"]
        )
        if args.include_section3:
            match = re.search(r"camera board look \((\d+) frames", log)
            frames = int(match[1]) if match else 0
            collection = "collect_blue_cyl" if truth["clan"] == "BLUE" else "collect_green_cube"
            end = judge.get("pieces", {}).get(collection, {}).get("end")
            placed = [p for p in truth["winning_cells"] if end and math.dist(end[:2], truth["board_xy"][p]) < 0.09]
            result.update(camera_board_frames=frames, placed_winning_cells=placed,
                          mission_complete="MISSION COMPLETE" in log)
            result["passed"] = bool(maze_passed and frames and placed and result["mission_complete"]
                                    and result["reason"] == "reached END" and "section 1 done" not in log)
        else:
            result["passed"] = bool(maze_passed and collisions == [] and result["reason"] == "Section 2 result"
                                    and not result["other_section_started"])
        results.append(result)
        (output / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result), flush=True)
    return 0 if all(result["passed"] for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
