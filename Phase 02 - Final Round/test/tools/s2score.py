"""Score Section 2 Field Kit Webots runs: python s2score.py <run folder> ... (folder holds scenario.json, brain.log).
Prints maze-done time, S2_RESULT clues (+exit flag) vs expected, tiles seen vs true, false / missed walls, rescans, stalls."""
import json, re, sys
from pathlib import Path
for f in map(Path, sys.argv[1:]):
    sc = json.loads((f / "scenario.json").read_text())
    mz = sc["maze"]
    vw = {tuple(e) for e in mz["v_walls"]}; hw = {tuple(e) for e in mz["h_walls"]}
    log = (f / "brain.log").read_text(errors="replace") if (f / "brain.log").is_file() else ""
    rows = {}
    for m in re.finditer(r"\] r(\d) ((?:\S{5} ){9})", log):
        rows[int(m.group(1)) - 1] = m.group(2).split()      # last block wins
    false_w = []; missed_w = []; unk = 0
    def truth(c, r, h):   # h: 0 N, 1 E, 2 S, 3 W
        if h == 0: return r == 3 or (c, r + 1) in hw
        if h == 2: return r == 0 or (c, r) in hw
        if h == 1: return c == 8 or (c + 1, r) in vw
        return c == 0 or (c, r) in vw
    if rows:
        for r in range(4):
            for c in range(9):
                cell = rows[r][c]
                for h in (0, 1):                         # each internal edge once (N and E)
                    if (h == 0 and r == 3) or (h == 1 and c == 8): continue
                    s = cell[1 + h]; t = truth(c, r, h)
                    if s == '-': unk += 1
                    elif s == '#' and not t: false_w.append(f"c{c+1}r{r+1}{'NE'[h]}")
                    elif s == 'o' and t: missed_w.append(f"c{c+1}r{r+1}{'NE'[h]}")
    tiles = re.findall(r"tile (BLUE|GREEN) at c(\d) r(\d) \((?:TCS|camera)\)", log)
    found = sorted({f"{k[0]}c{k[1]}r{k[2]}" for k in tiles})
    true_t = sorted(f"{v}c{int(k.split(',')[0])+1}r{int(k.split(',')[1])+1}" for k, v in mz["tiles"].items())
    m = re.search(r"\[\s*([\d.]+)\] section 2 maze done", log)
    ex = re.findall(r"explored\. blue=(\d+) green=(\d+)", log)
    clue = re.findall(r"S2_RESULT blue=(\d+) green=(\d+) right=(\d+) left=(\d+) steps=\d+ exit=(\d)", log)
    s2 = json.loads((f / "section2.json").read_text()) if (f / "section2.json").is_file() else {}
    print(f"== {f.name}: maze done {m.group(1) if m else '-'} s; clues {clue[-1] if clue else '-'} "
          f"expected {sc['clues']['blue']},{sc['clues']['green']},{sc['clues']['right']},{sc['clues']['left']}")
    print(f"   tiles seen {found} | true {true_t}")
    print(f"   walls: false {false_w} missed {missed_w} unknown {unk}; rescans {len(re.findall('rescan c', log))}; "
          f"stalls {len(re.findall('stall', log))}")
