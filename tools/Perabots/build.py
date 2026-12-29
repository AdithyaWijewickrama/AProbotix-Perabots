from pathlib import Path
import csv,json,re
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
d=next(Path('.').glob('A4-*'))
items=[]
for f in ['Arena','Obstacles']:
 s=(d/f'simulation/protos/{f}_fieldkit.proto').read_text()
 for t,b,n in re.findall(r'Solid\s*\{\s*translation\s+([\d. -]+).*?geometry Box \{ size ([\d. ]+)\}.*?name "([^"]+)"',s,re.S):
  x,y,z,w,h,l=[round(float(i)*1000,2) for i in (t+' '+b).split()]
  if n.startswith('obstacle'):
   num=int(n.split('_')[-1])
   if 4<=num<=6:x+=6
   if 14<=num<=26:y+=6
  color='black'
  if 'floor' in n:color='charcoal' if y==1830 else 'white'
  elif n.startswith(('maze_wall','chamber_wall','s2_wall')):color='white'
  elif 'green' in n:color='green'
  elif 'blue' in n:color='blue'
  elif 'marker' in n or 'tile' in n:color='red'
  items.append((n,x,y,w,h,l,color))
for n,v in json.loads((d/'judge.json').read_text())['pieces'].items():
 x,y=v['start'][:2];items.append((n,round(x*1000),round(y*1000),50,50,50,'green' if 'green' in n else 'blue'))
print(len(items),items[-6:])
with open('Placement.csv','w',newline='') as f:
 a=csv.writer(f);a.writerow('Part Centre_X_mm Centre_Y_mm Width_mm Depth_mm Height_mm Colour'.split());a.writerows(items)
route=[(float(r['x'])*1000,float(r['y'])*1000) for r in csv.DictReader(open(d/'true-path.csv'))]
ink='142D40';teal='00776F';mut='456075';orange='FF9C16'
pal=dict(black='121D27',white='FFFFFF',charcoal='343F49',red='E64449',green='13AE68',blue='2467ED')
c=Canvas('Perabots.pdf');c.setTitle('PeraBots | Testing arena')
def col(s):return HexColor('#'+s)
def label(x,y,s,size=9,k=ink,b=False,align='left'):
 c.setFillColor(col(k));c.setFont('Helvetica-Bold' if b else 'Helvetica',size)
 getattr(c,dict(left='drawString',mid='drawCentredString',right='drawRightString')[align])(x*mm,y*mm,s)
def line(x,y,X,Y,k='C3D2D6',w=.6):
 c.setStrokeColor(col(k));c.setLineWidth(w);c.line(x*mm,y*mm,X*mm,Y*mm)
def page(i,name,subtitle):
 global W,H
 W,H=(210,297) if i==0 else (297,210)
 c.setPageSize((W*mm,H*mm))
 label(12,H-10,'PERABOTS    /    FIELD KIT                                      '+str(i+1)+'   OF   4',8,teal,True)
 label(W-12,H-10,'A4    /    PRINT AT 100%    /    1 : '+('15' if not i else '10'),8,mut,True,'right')
 label(12,H-21,name,22,ink,True);label(W-12,H-20,subtitle,10,mut,False,'right')
def draw(i):
 scale=10 if i else 15
 base=max(0,i-1)*1220
 X=lambda x:(W-2440/scale)/2+x/scale
 Y=lambda y:(57 if i else 24)+(y-base)/scale
 top=base+(1220 if i else 3660)
 c.saveState();p=c.beginPath();p.rect(X(-6)*mm,Y(base-6)*mm,2452/scale*mm,(top-base+12)/scale*mm);c.clipPath(p,stroke=0)
 for n,x,y,w,h,l,k in sorted(items,key=lambda a:0 if 'floor' in a[0] else 3 if a[5]>=50 else 1 if a[-1]=='red' else 2):
  c.setFillColor(col(pal[k]));c.setStrokeColor(col('B9CFDA' if l==100 else 'FFFFFF'));c.setLineWidth(.45)
  if 'cyl' in n:c.circle(X(x)*mm,Y(y)*mm,25*mm/scale,fill=1,stroke=1)
  else:c.rect(X(x-w/2)*mm,Y(y-h/2)*mm,w*mm/scale,h*mm/scale,fill=1,stroke=int(l==50 or n.startswith("obstacle")))
  if i==1 and 'obstacle' in n:label(X(x),Y(y)-1,n.split('_')[-1],8,'FFFFFF',True,'mid')
 if not i:
  c.setLineJoin(1);c.setLineCap(1);p=c.beginPath();p.moveTo(X(2315)*mm,Y(125)*mm)
  for x,y in route:p.lineTo(X(x)*mm,Y(y)*mm)
  for k,w in [('743900',2.7),(orange,1.65)]:
   c.setStrokeColor(col(k));c.setLineWidth(w);c.drawPath(p)
  for x,y in [(2315,125),(114,3058)]:
   c.setFillColor(col(orange));c.setStrokeColor(col(ink));c.setLineWidth(1);c.circle(X(x)*mm,Y(y)*mm,4,fill=1)
  x,y=X(2014),Y(2758)
  for j in [-1,1]:line(x-2,y-j*2,x+2,y+j*2,'BE1459',2.4)
  label(X(2080),Y(108),'START',9,ink,True,'right');label(X(131),Y(2870),'END',9,ink,True,'mid')
  for j in range(3):label(16,Y(610+1220*j),'0'+str(j+1),9,teal,True,'right')
 elif i==1:label(X(2315),Y(115),'START',9,'FFFFFF',True,'mid')
 elif i==2:
  for a in range(9):
   for b in range(4):label(X(220+250*a),Y(1455+250*b)-1,chr(65+a)+str(b+1),8,'FFFFFF',True,'mid')
 else:
  for row,ids in enumerate(['276','951','438']):
   for a,num in enumerate(ids):label(X(700+400*a),Y(2750+300*row)+6,num,9,mut,True,'mid')
 c.restoreState()
 if i:
  for v in ([0,220,470,720,970,1220,1470,1720,1970,2220,2440] if i==2 else [0,500,900,1300,1700,2006,2210,2440] if i==3 else [0,400,800,1200,1600,2000,2440]):
   label(X(v),51,str(v),8,mut,False,'mid');line(X(v),54,X(v),56,mut)
  for v in ([1220,1330,1580,1830,2080,2330,2440] if i==2 else [2440,2600,2900,3050,3200,3500,3660] if i==3 else [0,300,600,900,1220]):
   label(23,Y(v)-1,str(v),8,mut,False,'right')
  label(26.5,182,'X increases rightwards. Y increases upwards from the bottom left of the full arena. All dimensions are in mm.',8,mut)
def notes(cols):
 for j,(head,*lines) in enumerate(cols):
  x=14+92*j;line(x,45,x+85,45);label(x,39,head,10,teal,True)
  for z,s in enumerate(lines):label(x,33-z*5,s,8.6)
 c.showPage()
page(0,'Testing arena','2440 × 3660 mm   /   Three 2440 × 1220 panels')
draw(0)
line(12,16,22,16,orange,2);label(25,15,'Recorded robot path. Leave it off the floor.',9,ink,True)
label(12,9,'The run reached END with one collision at the pink X near the green pickup. Check clearance there during testing.',8.5)
c.showPage()
page(1,'01    Obstacle field','White floor   /   30 black cubes   /   100 mm sides')
draw(1)
cols=[]
for j in range(3):
 rows=[]
 for a in range(5):
  def entry(m):
   _,x,y,*_=items[[r[0] for r in items].index('obstacle_'+str(m))]
   return f'{m:02}     ( {x:g},  {y:g} )'
  rows.append((entry(j*10+a+1),entry(j*10+a+6)))
 for a,(u,v) in enumerate(rows):label(15+j*92,34-a*4.6,u);label(56+j*92,34-a*4.6,v)
 label(15+j*92,40,'Cube centres  /  X, Y',9,teal,True)
label(15,7,'Start at (2315, 125) facing +Y on a 250 mm red square. Shift from model: 4–6 right 6 mm, 14–26 up 6 mm. Keep the exit centred at X = 220.',9)
c.showPage()
page(2,'02    Labyrinth','Charcoal floor   /   9 × 4 cells   /   250 mm pitch')
draw(2)
notes([['Wall layout','Centre 12 mm thick, 100 mm high perimeter','walls on the panel edges. Use black dividers','at Y = 1220 and 2440. Leave openings at','X = 101–339 and 2080–2340 respectively.'],['Maze grid','Start at (95, 1330). Step 250 mm along each','axis. Fit white walls on the solid white lines.','The east wall sits at X = 2335. End the top','wall at X = 1990. Trim overlaps at joints.'],['Floor markers','Use 250 mm squares at B2, E3 and I1 in green','and D1 and G4 in blue. Leave labels off the floor.','Use red at I4 centred on (2210, 2205). Extend','red through both passages as shown.']])
page(3,'03    Nine-point board','White floor   /   20 mm black lines')
draw(3)
notes([['Tape the grid','Run four 1220 mm strips from X = 490 at','Y = 2600, 2900, 3200 and 3500. Cross with','920 mm strips from Y = 2590 at X = 500,','900, 1300 and 1700. Mark only the digit 1.'],['Connect the route','From (2210, 2440) go up to Y = 3050, then','left to X = 1700. Add a branch at X = 2006','from Y = 2700 to 3400. Run the finish line','from X = 500 to 240 at Y = 3050. Centre the','250 mm red finish square at (131, 3050).'],['Set the pieces','Place 50 mm green cubes at 3, 4 and the lower','pad. Place blue cylinders at 2, 5 and the upper','pad. Each is 50 mm tall and 50 mm across.','Centre 100 mm square pads at the ends of','the vertical branch.']])
c.save()

