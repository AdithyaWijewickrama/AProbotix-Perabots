from pathlib import Path
import collections,re,json,os
ls=Path('GuardianBot-dashboard.log').read_text().split('start heading:')
def read(l):
 return {(x,int(y)):v[1:] for y,line in re.findall(r'\] r([1-4]) (.*)',l) for x,v in enumerate(line.split(),1)}
a,b=map(read,ls)
D=[(0,1),(1,0),(0,-1),(-1,0)]
adj={p:[(p[0]+dx,p[1]+dy) for d,(dx,dy) in enumerate(D) if b[p][d]=='o'] for p in b}
def bfs(p,ban=()):
 q=collections.deque([p]); paths={p:[p]}
 while q:
  u=q.popleft()
  for v in adj[u]:
   if v not in paths and {u,v}!=ban:paths[v]=paths[u]+[v];q.append(v)
 return paths
start,end=(1,1),(9,4)
paths={p:bfs(p) for p in b}
vis=[(int(x),int(y)) for x,y in re.findall('tile floor at c(\\d) r(\\d)',ls[-1])]
route=[vis[0]]
for p,k in zip(vis,vis[1:]):
 route+=paths[p][k][1:]
assert len(route)==78 and len(set(route))==len(vis)==36
first=[]
for p in route:
 if p not in first:first.append(p)
assert first==vis
def stats(trace):
 dirs=[0]+[D.index((c-a,d-b)) for (a,b),(c,d) in zip(trace,trace[1:])]
 return [ (h-j)%4 for h,j in zip(dirs,dirs[1:]) if j!=h]
turns=[int(s) for s in re.findall('turn ([+-]?[0-9]+) deg',ls[1])][3:]
actual=[round(k/90)%4 for k in turns]
assert actual[:3]+[(actual[3]+actual[4])%4]+actual[5:]==stats(route)
ref=json.loads(Path('../A4-photo-arena-2026-12-12/scenario.json').read_text())['maze']
print('All turns agree after grouping the two left turns at B3')
print('Order',route)
# For an undirected connected unicyclic graph, any connected spanning walk uses the full cycle
# or omits one cycle edge. For each possible support, duplicate a minimum set of edges for
# Euler trail parity. Duplicates in a minimal walk occur at most once per edge.
edges=[(p,k) for p in adj for k in adj[p] if p<k]
assert len(edges)==len(adj)==36
cycle=[e for e in edges if len(bfs(start,set(e)))==36]
def extra(skip,subject):
 # Choose whether one cycle edge needs a duplicate, then solve the other edges on the tree.
 tree=[e for e in edges if e!=skip]
 counts=collections.Counter(v for e in tree for v in e);counts.update([start,end])
 if subject==1:counts.update(skip)
 left=set(b);dups=[]
 while len(left)>1:
  e=next(p for p in left if len([k for k in adj[p] if k in left and {p,k}!=set(skip)])==1)
  par=next(k for k in adj[e] if k in left and {e,k}!=set(skip))
  if counts[e]%2:dups.append((e,par));counts[par]+=1
  left.remove(e)
 return tree+dups+[skip]*subject
best=min([extra(e,0) for e in cycle]+[extra(cycle[0],s) for s in (1,2)],key=len)
print('optimal all-cell walk',len(best),'edges, repeat entries',len(best)-35)
def enc(grid):return ''.join(grid[c,r] for r in range(1,5) for c in range(1,10))
def maze(j):
 h,v=j['h_walls'],j['v_walls']
 return {(c+1,r+1):''.join('#' if w else 'o' for w in (r==3 or [c,r+1] in h,c==8 or [c+1,r] in v,r==0 or [c,r] in h,c==0 or [c,r] in v)) for c in range(9) for r in range(4)}
if __name__=='__main__':
 assert maze(ref)==b
 cases={enc(b):'last'}
 for f in sorted((Path(os.environ['MAZE_SRC'])/'test/truth').glob('*.json')):
  m=json.loads(f.read_text()).get('maze',{})
  if m and 'v_walls' in m:cases.setdefault(enc(maze(m)),f.stem)
 Path('maps.txt').write_text(''.join(name+' '+s+'\n' for s,name in cases.items()))
 Path('previous.txt').write_text(enc(a)+'\n')
 print('Distinct layouts',len(cases))
