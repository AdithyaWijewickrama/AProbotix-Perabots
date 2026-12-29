from build import items
from itertools import combinations
for a,b in combinations([r for r in items if r[5]==100],2):
 if any(r[0].startswith("obstacle") for r in [a,b]) and all(abs(a[i]-b[i])<(a[i+2]+b[i+2])/2-.001 for i in [1,2]):print(a,b)
