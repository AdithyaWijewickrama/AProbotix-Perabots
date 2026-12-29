from pathlib import Path
import os,difflib,shutil
base=Path(os.environ['MAZE_SRC'])/'firmware/esp32s3_brain'
out=Path('candidate')
out.mkdir(exist_ok=True)
diff=''
for name in ['esp32s3_brain.ino','web_debug.h']:
 old=(base/name).read_text(encoding='utf8')
 s=old
 def rep(a,b):
  global s
  assert s.count(a)==1,a
  s=s.replace(a,b)
 if name.endswith('ino'):
  rep('if (evidence[c][r].floorConfirmed || nSureOpen(c, r) >= 3) return false;', '''// A three-way junction may still hide an unmapped fourth edge.
  if (evidence[c][r].floorConfirmed) return false;''')
  rep('bool inGrid(int c, int r)', '''// Keep range votes for later recovery. A blocked passage is not proof of a wall.
bool blockedPassage(int c, int r, int h) {
  return (stalledEdges[c][r] & (1u << h)) != 0;
}
char edgeSymbol(int c, int r, int h) {
  int state = edge(c,r,h);
  if (state == WALL) return '#';
  if (blockedPassage(c,r,h)) return '!';
  return state == OPEN ? 'o' : '-';
}
bool inGrid(int c, int r)''')
  rep("int e = edge(c, r, hs[k]); ln[n++] = e == WALL ? '#' : e == OPEN ? 'o' : '-';", "ln[n++] = edgeSymbol(c, r, hs[k]);")
  rep('if (edge(c, r, h2) != OPEN || h2 ==', 'if (edge(c, r, h2) != OPEN || blockedPassage(c, r, h2) || h2 ==')
  rep('  int pick = -1; float pickSc = 1e9f;', '''  int pick = -1; float pickSc = 1e9f;
  // During floor exploration, finish a nearby branch with one observed way out.
  // Keep the current sample and the exit planner independent of the preference.
  const float branchBonus = bonus && !MAZE_CAMERA_ONLY && !cameraExploration &&
      !needed(c0,r0) ? 1.6f : 0.0f;''')
  rep('      if (sc < pickSc)', '''      if (branchBonus && bd <= 2.0f && !mazeVisited[c][r] &&
          abs(c-c0) + abs(r-r0) == 1 && nSureOpen(c,r) == 1)
        sc -= branchBonus;
      if (sc < pickSc)''')
  rep('bd > pickSc + bonusMax)', 'bd > pickSc + bonusMax + branchBonus)')
  rep('bool exploreGoal(int c, int r, int h) {','''bool exploreGoal(int c, int r, int h) {
  // The exit is visited by the final leg. It remains traversable if it leads to other cells.
  if (!MAZE_CAMERA_ONLY && !cameraExploration && c == END_C && r == END_R) return false;''')
 else:
  rep("""      int state = edge(c, r, h);
      e[1 + h] = state == WALL ? '#' : state == OPEN ? 'o' : '-';""", """      e[1 + h] = edgeSymbol(c, r, h);""")
  rep('if(s==="#"){g.setLineDash([]);', 'if(s==="!"){g.setLineDash([10,4]);g.strokeStyle="#d33129";g.lineWidth=6}else if(s==="#"){g.setLineDash([]);')
  rep('dotted = not known yet.', 'dotted = not known yet. Dashed red = blocked during travel, wall unverified.')
 (out/name).write_text(s,encoding='utf8')
 a='Phase 02 - Final Round/firmware/esp32s3_brain/'+name
 diff+=''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/'+a,tofile='b/'+a))
Path('maze-review.patch').write_bytes(diff.encode())
