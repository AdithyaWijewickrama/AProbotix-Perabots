from pathlib import Path
import json,re
def load(fn):
 return {(row[0],int(row[1])):list(map(int,row[2:])) for line in Path(fn+'.csv').read_text().splitlines() if len(row:=line.split(','))==5}
a,b=load('BASELINE'),load('CANDIDATE')
assert len(a)==len(b)==114
for d in [1,2,3,0]:
 sub=[i for i in a if not d or i[1]==d]
 print(d, 'repeats/turns/coverage',*[tuple(sum(t[i][k] for i in sub) for k in [0,1,2]) for t in [a,b]], 'better/same/worse', [sum((b[i][0]-a[i][0])*sign>0 if sign else b[i][0]==a[i][0] for i in sub) for sign in [-1,0,1]])
print('lost visits', [i for i in a if a[i][2]!=b[i][2]])
