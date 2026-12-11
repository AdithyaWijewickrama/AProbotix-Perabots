"""Extract Section 2 evidence from hardware or simulator brain logs."""
import argparse
import json
from pathlib import Path
import re

FIELDS = ("blue", "green", "right", "left")
RESULT = re.compile(r"S2_RESULT blue=(\d+) green=(\d+) right=(\d+) left=(\d+) steps=(-?\d+) exit=([01]) seconds=([\d.]+)")
LEGACY = re.compile(r"\[S3\] clues: blue tiles=(\d+) green tiles=(\d+) right turns=(\d+) left turns=(\d+) \(path (-?\d+) cells\)")
TILE = re.compile(r"S2_TILE c(\d+) r(\d+) (BLUE|GREEN)")


def extract(text, expected=None):
    result = {"expected": {k: expected[k] for k in FIELDS} if expected else None, "detected": None,
              "tiles_counted": [], "reached_exit": None, "duration_s": None, "route_steps": None,
              "matches": None}
    summaries = list(RESULT.finditer(text))
    if summaries:
        last = summaries[-1]
        b, g, r, l, steps, reached = map(int, last.groups()[:6])
        for c, row, colour in TILE.findall(text[last.end():]):
            result["tiles_counted"].append({"column":int(c), "row":int(row), "colour":colour})
        result.update(detected=dict(zip(FIELDS, (b,g,r,l))), reached_exit=bool(reached),
                      duration_s=float(last[7]), route_steps=steps if steps >= 0 else None)
    else:
        legacy = LEGACY.findall(text)
        if legacy:
            *counts, steps = map(int, legacy[-1])
            result.update(detected=dict(zip(FIELDS, counts)), route_steps=steps if steps >= 0 else None)
            if steps < 0:
                result["reached_exit"] = False
    if result["expected"] is not None and result["detected"] is not None:
        result["matches"] = {k: result["expected"][k] == result["detected"][k] for k in FIELDS}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("log", type=Path)
    parser.add_argument("--scenario", type=Path, help="Optional scenario JSON with expected clues")
    args = parser.parse_args()
    expected = json.loads(args.scenario.read_text(encoding="utf-8"))["clues"] if args.scenario else None
    print(json.dumps(extract(args.log.read_text(encoding="utf-8",errors="replace"),expected),indent=2))
