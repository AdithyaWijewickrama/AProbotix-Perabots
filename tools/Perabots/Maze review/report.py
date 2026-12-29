from pathlib import Path
import json
from replay import b,route,stats,adj,maze,ref
assert maze(ref)==b
def address(p): return chr(64+p[0])+str(p[1])
last=list(map(address,route))
trial=Path('CANDIDATE.csv').read_text().splitlines()[3].split()
assert len(trial)==52 and len(set(trial))==36 and trial[-1]=='I4'
for x,y in zip(trial,trial[1:]):assert y in list(map(address,adj[(ord(x[0])-64,int(x[1]))]))
page="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GuardianBot | Maze review</title><style>
*{box-sizing:border-box}body{background:#f5f5ef;color:#132d35;font:16px/1.5 'Segoe UI',sans-serif;margin:0}main{width:min(100%,1020px);margin:auto;padding:26px 20px}h1{font-size:clamp(28px,4vw,40px);letter-spacing:-1.5px;margin:.15em 0}h2{font-size:19px;line-height:1.2}p{margin:8px 0 16px}small{font-weight:700;color:#006e68;letter-spacing:1.2px}.tabs,.row,.stats{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.row{justify-content:space-between}button{font:inherit;font-size:15px;font-weight:650;padding:9px 13px;cursor:pointer;color:inherit;border:1px solid #a8b8b8;border-radius:7px;background:#fff}button[aria-pressed=true]{background:#15333c;color:white}svg{display:block;width:100%;margin:12px 0;background:#163640;border-radius:12px}input[type=range]{flex:1;min-width:90px;accent-color:#007a6e}output{min-width:145px;text-align:right;font-variant-numeric:tabular-nums}.stats{gap:18px;margin-top:8px}.stats b{font-size:22px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:25px;margin-top:24px;border-top:1px solid #abc}.fine{font-size:14px;color:#485c62}.tag{color:#00756c;font-weight:700}label{cursor:pointer}li{margin-bottom:6px}@media(max-width:680px){.grid{grid-template-columns:1fr;gap:0}main{padding:16px 10px}output{min-width:110px}button{font-size:13px;padding:7px}}
</style></head><body><main>
<small>GUARDIANBOT &nbsp; / &nbsp; SECTION 2 &nbsp; / &nbsp; G9 LIVE</small>
<h1>Where the robot doubled back</h1>
<p>Both routes visit all 36 cells from A1 to I4. The robot made 42 repeat entries. An offline trial on the same layout made 16.</p>
<div class="row"><div class="tabs"><button id="last">Last run · reconstructed</button><button id="trial">Candidate · offline</button></div><label><input id="errors" type="checkbox" checked> Highlight earlier map errors</label></div>
<div class="stats" aria-live="polite" id="stats"></div>
<svg viewBox="0 0 940 440" id="field" role="img" aria-label="Nine by four maze, with cell entry counts and the path so far"></svg>
<div class="row"><button id="prev" aria-label="Previous cell">−</button><input aria-label="Trace the route one cell at a time" type="range" id="step" min="0"><button id="next" aria-label="Next cell">+</button><output id="pos"></output></div>
<p class="fine">Drag to trace the route. The dot marks the robot. Gold lines show travelled paths. Counts show total entries so far. White lines are walls. The two dashed red walls were shown open in the earlier run.</p>
<p class="tag" id="explain"></p>
<div class="grid"><div><h2>Why 42 repeats?</h2>
<p>The planner credited a cell one full movement step for each step farther from the exit. It could leave a nearby side branch unread and travel back to it later.</p>
<ul><li><b>B2</b> was left until after C4 and B3.</li><li><b>F2</b> was visited before F3 and F4 were explored. The robot returned there after H1.</li><li><b>H1</b> was reached at 134.9 s. Its neighbour H2 was first read at 224.4 s, after a trip to I1.</li></ul>
</div><div><h2>Why the earlier map was wrong</h2>
<p>The earlier run recorded a blocked northbound move at H2 and I3. Both boundaries still appeared open in the stored map. The turn counter used that map and returned 4 right, 3 left. Excluding the blocked edges restored 5 right, 4 left over 17 moves.</p>
<p>The final run matches all 59 interior boundaries. Its 17-move clue path describes the shortest route to the exit. The actual exploration took 77 moves.</p></div></div>
<h2>How to read the comparison</h2>
<p>The last route was reconstructed from first floor readings and the final map. It agrees with the turn sequence and repeat total. The coloured markers in the design were absent in the physical test.</p>
<p>The candidate gives less weight to distance from the exit, favours nearby branches and leaves the exit for the final leg. It excludes blocked connections from the clue path. A blocked connection remains distinct from a confirmed wall.</p>
<p class="fine">Host test with ideal cardinal readings, one decision per cell and no wheel slip. Repeats for one, two and three cells of visibility were 48, 42, 42 for the original and 30, 16, 16 for the candidate. Across 38 distinct maps × 3 ranges, 24 cases improved, 58 tied and 32 worsened. Total repeat entries fell from 1,995 to 1,958. The trial was tuned on these maps and has not been driven on the robot.</p>
<script>
const maps=DATA, paths=PATHS, $=s=>document.getElementById(s), box=$('step');
let mode=0;
function xy(k){return [70+(k.charCodeAt(0)-65)*100,70+(4-Number(k[1]))*100]}
function update(){
const i=Number(box.value),p=paths[mode].slice(0,i+1),hits={};
p.forEach(k=>hits[k]=(hits[k]||0)+1);
let cells='',walls='',labels='';
for(const [k,w] of Object.entries(maps)){
 const [x,y]=xy(k),n=hits[k]||0;
 cells+='<rect x="'+(x-50)+'" y="'+(y-50)+'" width="100" height="100" fill="'+(['#163640','#215663','#286a72','#207e79','#308b82','#338f88'][Math.min(5,n)])+'"/>';
 const sides=[[x-50,y-50,x+50,y-50],[x+50,y-50,x+50,y+50],[x+50,y+50,x-50,y+50],[x-50,y+50,x-50,y-50]];
 for(let j=0;j<4;j++){
 let [a,b,c,d]=sides[j],bad=$('errors').checked&&((j===0&&['H2','I3'].includes(k))||(j===2&&['H3','I4'].includes(k)));
 if((k==='I4'&&j===0)||(k==='A1'&&j===2))continue;
 walls+='<path d="M'+a+' '+b+'L'+c+' '+d+'" fill="none" stroke="'+(bad?'#ff7068':w[j]==='#'?'white':'#ffffff26')+'" stroke-width="'+(w[j]==='#'?6:1)+'" '+(bad?'stroke-dasharray="13 7"':'')+'/>';
 }
 labels+='<text x="'+(x-39)+'" y="'+(y-22)+'" fill="white" font-size="20">'+k+'</text>';
 if(n)labels+='<text x="'+(x+38)+'" y="'+(y+37)+'" text-anchor="end" fill="'+(n>1?'#ffdf85':'#cff1ee')+'" font-size="20" font-weight="bold">×'+n+'</text>'
}
const [x,y]=xy(p.at(-1));$('field').innerHTML=cells+walls+'<polyline points="'+p.map(k=>xy(k).join(',')).join(' ')+'" stroke="#ffcd6d" stroke-width="6" stroke-linejoin="round" fill="none"/>'+labels+'<circle cx="'+x+'" cy="'+y+'" r="12" fill="#ffcd6d" stroke="#112b37" stroke-width="4"/>';
const u=Object.keys(hits).length;$('stats').innerHTML='<span><b>'+u+'</b> unique</span><span><b>'+(p.length-u)+'</b> repeats</span><span><b>'+i+'</b> moves</span><span><b>'+(i*.25).toFixed(2)+'</b> m on grid</span>';
$('pos').textContent=p.at(-1)+' · '+i+' / '+box.max;
$('explain').textContent=mode?'Offline estimate with two-cell visibility. All 36 cells covered in 51 moves.':'Last run · 248.4 s. G1 was entered five times.';
}
function view(m){mode=m;box.max=paths[m].length-1;box.value=box.max;['last','trial'].forEach((k,i)=>$(k).setAttribute('aria-pressed',i===m));update()}
$('last').onclick=()=>view(0);$('trial').onclick=()=>view(1);$('prev').onclick=()=>{box.stepDown();update()};$('next').onclick=()=>{box.stepUp();update()};box.oninput=update;$('errors').onchange=update;view(0)
</script></main></body></html>"""
Path('Maze review.html').write_text(page.replace('=DATA','='+json.dumps({address(k):v for k,v in b.items()})).replace('=PATHS','='+json.dumps([last,trial])),encoding='utf8')
