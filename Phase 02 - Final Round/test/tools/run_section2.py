"""Run and score maze-only Webots scenarios against a fresh SIL brain."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "firmware" / "tools" / "fieldkit"))
import arena


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for run evidence")
    parser.add_argument("seeds", type=int, nargs="+")
    parser.add_argument("--brain", type=Path, required=True, help="SIL executable built with SIL_S2_ONLY")
    args = parser.parse_args()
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
        status = arena.run(folder, brain_binary=brain, section2_only=True)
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
        reached = report["reached_exit"] and abs(x - exit_x) <= 0.08 and abs(y - exit_y) <= 0.08
        steps = len(truth["clues"]["clue_path"]) - 1
        log_path = folder / "brain.log"
        log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
        result = {
            "seed": seed, **status, "reason": judge.get("reason"), "true_stop": [x, y],
            "reached_exit": bool(reached), "collisions": collisions, "duration_s": report["duration_s"],
            "clues": report["matches"], "expected_steps": steps, "route_steps": report["route_steps"],
            "missing_tiles": sorted(expected_tiles - tiles), "unexpected_tiles": sorted(tiles - expected_tiles),
            "link_losses": log.count("link lost - waiting for the Mega"),
            "other_section_started": "section 1 done" in log or "[S3]" in log,
        }
        result["passed"] = bool(
            status["webots_exit"] == 0 and result["reason"] == "Section 2 result" and reached
            and collisions == [] and report["matches"] and all(report["matches"].values())
            and report["route_steps"] == steps and tiles == expected_tiles
            and not result["link_losses"] and not result["other_section_started"]
        )
        results.append(result)
        (output / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result), flush=True)
    return 0 if all(result["passed"] for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
