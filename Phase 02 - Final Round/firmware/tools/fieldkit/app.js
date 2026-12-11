"use strict";
const $ = id => document.getElementById(id);
const wait = t => new Promise(resolve => setTimeout(resolve, t));
const enc = encodeURIComponent;
function esc(s) { return String(s ?? "").replace(/[&<>"']/g, x => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[x]); }
let connected = false, activeBench = false, activeArena = false, activeUsb = false;
let benchId = null, grid = null, whiteLine = null, blackLine = null, lastTrajectory = null;
let scene = null, paths = {}, selectedBox = -1;
let loadedTargetInfo = {};
let competitionData = null;
const headers = {practice:["PRACTICE BENCH","Practice tests"],calibration:["CALIBRATION","Sensor calibration"],arena:["SIMULATION","Arena lab"],live:["PRACTICE WEB IMAGE","Live run"],
  library:["TELEMETRY","Run library"],competition:["FIRMWARE TEST RESULTS","Competition firmware"],usb:["LOCAL FLASHING","USB firmware"]};
const definition = {
  range:["Static","Place a flat target at a measured distance from the sensor face. Capture a near and a far result for each direction."],
  colour:["Static","Position the chosen swatch under the floor sensor. Capture all five swatches under venue light."],
  camera:["Static","Frame the labelled tile, background or board piece. Check focus, shadows, exposure and the classified overlay."],
  white:["Static","Place white paper under the floor sensor and in front of the camera. This action saves the bench white balance."],
  "line-sample":["Static","Place all eight QTR sensors over clean white, then black tape or a wide black reference."],
  stationary:["Static","Record an idle electrical and gyro baseline with the robot still."],
  drift:["Static","Keep the robot still for the gyro drift measurement."],
  turn90:["Floor","Clear the floor around the robot. The bench commands a 90° left turn and return."],
  drive1m:["Floor","Align both chassis centre marks. Allow 2 m clear and mark 1 m from the front bumper."],
  slip:["Floor","Use at least 2 m of clear floor. Measure actual braking distance with tape and observe wheel slip. Compare profiles using the same payload."],
  line:["Floor","Capture all eight sensors on white and black first. Place the robot over straight tape and confirm QTR channel orientation."],
  step:["Stand","Lift both wheels. The bench applies a speed step and records response."],
  dirspin:["Stand","Lift both wheels. Watch the selected wheel and record its actual direction in the notes."],
  deadzone:["Stand","Lift both wheels for 6 V breakaway PWM measurement."],
  kff:["Stand","Lift both wheels for the 6 V raw PWM sweep."],
  servo:["Static","Support the claw and clear the servo motion range. Move to a single pose, verify physically and record observations."],
};
const colourOptions = ["blue","white","green","red","black"];
async function api(name, data) {
  const res = await fetch(name, data === undefined ? {} : {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const value = await res.json();
  if (!res.ok) throw new Error(value.error || res.statusText);
  return value;
}
function showNotice(message, error=false) {
  $("notice").textContent = message;
  $("notice").classList.toggle("error",error);
  $("notice").hidden = !message;
}
function action(id, callback) {
  $(id).addEventListener("click", () => Promise.resolve().then(callback).catch(e => showNotice(e.message,true)));
}
function view(name) {
  const calibration = name === "calibration";
  for (const key of Object.keys(headers)) {
    if (key !== "calibration") $(key).hidden = key !== (calibration ? "practice" : name);
  }
  if (name === "practice" || calibration) {
    const check = $("check");
    const groups = [...check.querySelectorAll("optgroup")];
    const visible = groups[calibration ? 0 : 1];
    groups.forEach(group => {group.hidden = group !== visible; group.disabled = group !== visible;});
    if (!visible.contains(check.selectedOptions[0])) check.value = visible.querySelector("option").value;
    testFields();
  }
  for (const button of document.querySelectorAll("[data-view]")) {
    if (button.dataset.view === name) button.setAttribute("aria-current","page");
    else button.removeAttribute("aria-current");
  }
  $("section-name").textContent = headers[name][0];
  $("heading").textContent = headers[name][1];
  if (name === "arena" && !scene) generate().catch(e => showNotice(e.message,true));
  if (name === "live") liveEnter();
  if (name === "library") library().catch(e => showNotice(e.message,true));
  if (name === "competition") loadCompetition().catch(e => showNotice(e.message,true));
  if (name === "usb") scan().catch(e => showNotice(e.message,true));
}
document.querySelectorAll("[data-view]").forEach(b => b.addEventListener("click",()=>view(b.dataset.view)));

function currentIp() { return $("robot-ip").value.trim(); }
function checkButtons() {
  $("run-test").disabled = !connected || activeBench || activeUsb || (!$("ready-row").hidden && !$("ready").checked);
  $("stop").disabled = !connected || activeUsb;
  $("usb-boot-row").hidden = $("image").value === "mega";
  $("usb-latest").disabled = activeUsb;
  $("flash").disabled = activeBench || activeUsb || !$("usb-ready").checked || !$("port").value || !loadedTargetInfo[$("image").value];
}
$("ready").onchange = $("usb-ready").onchange = $("port").onchange = checkButtons;
$("robot-ip").oninput = () => {
  connected = false;
  $("connection").textContent = "Robot disconnected";
  $("connection").classList.remove("live");
  $("native").hidden = true;
  checkButtons();
};
action("connect",async () => {
  const robot = await api("/api/state?ip="+enc(currentIp()));
  connected = robot.link?.ok && robot.fw?.startsWith("test bench");
  if (!connected) throw new Error("The ESP test bench or Mega connection is unavailable.");
  $("connection").textContent = "Robot connected";
  $("connection").classList.add("live");
  $("bench-detail").textContent = "CPR "+robot.cal.cpr+" · Mega build "+robot.diag.ver+" · "+(robot.vbat/1000).toFixed(2)+" V battery · "+robot.link.fps+" frames/s";
  $("native").href = "http://"+currentIp()+"/";
  $("native").hidden = false;
  if (robot.cam?.ok) {
    const camera = await api("/api/grid?ip="+enc(currentIp()));
    drawCamera(camera);
  }
  checkButtons();
});
action("stop",async () => {
  await api("/api/stop",{ip:currentIp()});
  showNotice("Practice stop sent.");
});

function number(label,id,v,min,max,step=1) {
  return '<label>'+label+'<input id="'+id+'" type="number" min="'+min+'" max="'+max+'" step="'+step+'" value="'+v+'"></label>';
}
function select(label,id,options) {
  return '<label>'+label+'<select id="'+id+'">'+options.map(([key,text])=>'<option value="'+key+'">'+text+'</option>').join("")+'</select></label>';
}
function testFields() {
  const kind=$("check").value;
  const [arrangement,hint]=definition[kind];
  $("test-hint").textContent=hint;
  $("test-location").textContent=arrangement;
  $("ready").checked=false;
  $("ready-row").hidden=["range","colour","camera","line-sample"].includes(kind);
  $("ready-text").textContent=kind==="white"?"White target in place and permission to save white balance."
    : arrangement==="Floor"?"6 V supply confirmed. Robot on the floor, clear to move."
    : arrangement==="Stand"?"6 V supply confirmed. Robot secured with both wheels clear."
    :"Robot still and test area clear.";
  const colors=colourOptions.map(c=>[c,c[0].toUpperCase()+c.slice(1)]);
  const fields={
    range:select("Reference stage","label-option",[["near","Near"],["far","Far"]])+number("Reference (mm)","distance",100,30,2000)+
      select("Sensor facing target","range-index",["ToF front","ToF front-left","ToF front-right","ToF left-front","ToF left-rear","ToF right-front","ToF right-rear","ToF back","Sonar front","Sonar back"].map((name,i)=>[i,name])),
    colour:select("Swatch","label-option",colors),
    camera:select("Frame label","label-option",[...colors,["blue cylinder","Blue cylinder"],["green cube","Green cube"],["board","Board overview"],["floor","Arena floor"]]),
    "line-sample":select("Surface","label-option",[["white","White surface"],["black","Black reference"]]),
    slip:number("Acceleration (m/s²)","accel",0.4,0.2,1.5,0.05)+number("Braking (m/s²)","brake",0.7,0.25,1.5,0.05)+number("Top speed (mm/s)","speed",160,80,200),
    servo:number("Grip (°)","grip",15,0,30)+number("Lift (°)","lift",8,0,34)+number("Tilt (°)","tilt",108,60,115),
    line:select("QTR 1 physically on","line-order",[["","Select side"],["left","Robot left"],["right","Robot right"]]),
    dirspin:select("Wheel","side",[[0,"Left"],[1,"Right"]]),
  };
  $("test-fields").innerHTML=fields[kind] || "";
  checkButtons();
}
$("check").onchange=testFields;
testFields();

async function job(id, status, max=390, onUpdate) {
  for (let count=0;count<max;count++) {
    const response=await api("/api/job?id="+enc(id));
    status.textContent=response.state;
    if(onUpdate)await onUpdate(response);
    if (response.state!=="running") return response;
    await wait(900);
  }
  throw new Error("The operation is still running. Reopen its log from the library.");
}
function files(id,list,parent) {
  parent.innerHTML=list.map(f=>'<a download="'+esc(f)+'" href="/api/file?id='+enc(id)+'&amp;name='+enc(f)+'">'+esc(f)+'</a>').join("");
}
function statGrid(entries) {
  return '<div class="stat-grid">'+entries.map(([k,v])=>"<div><b>"+esc(v)+"</b><span>"+esc(k)+"</span></div>").join("")+"</div>";
}
function showResult(run,id) {
  benchId=id;
  $("result-title").textContent="Practice result";
  $("measure-card").hidden=!id || !run.frames;
  $("charts").hidden=!run.series?.length;
  $("result").classList.remove("muted");
  const observations=run.readings ? '<div class="table-wrap"><table><thead><tr><th>Sensor</th><th>Median</th><th>Spread</th><th>Valid</th><th>Error</th></tr></thead><tbody>'+
    run.readings.map(r=>'<tr><td>'+esc(r.label)+'</td><td>'+esc(r.median??"—")+'</td><td>'+esc(r.spread??"—")+'</td><td>'+esc(r.valid)+'</td><td>'+esc(r.error??"—")+'</td></tr>').join("")+"</tbody></table></div>" : "";
  const visual=run.camera_rgb ? statGrid([["Floor RGB",run.floor_rgb?.join(" / ")],["Camera centre RGB",run.camera_rgb.join(" / ")],["Camera frames/s",run.camera_fps]])+
    "<p>Centre classes "+esc(JSON.stringify(run.camera_classes))+"</p>" : "";
  const serial=run.frames ? statGrid([["Onboard frames",run.frames],["Peak L/R current",(run.peak_current_ma||[]).join(" / ")+" mA"],
    ["Minimum battery",(run.battery_min_mv/1000).toFixed(2)+" V"],["Startup yaw",run.startup_peak_deg+"°"],["Measured by wheels",run.distance_mm+" mm"],
    ["Largest sample gap",run.max_gap_ms+" ms"]]) : "";
  $("result").innerHTML="<p><strong>"+esc(run.label||run.type||"Recorded trace")+"</strong> "+esc(run.routine?.msg||run.reason||"")+"</p>"+
    observations+visual+serial+(run.profile_mm ? "<p>Commanded profile "+esc(run.profile_mm)+" mm · acceleration "+esc(run.accel_m_s2)+" m/s² · braking "+esc(run.brake_m_s2)+" m/s²</p>":"");
  if (id && connected && run.type==="range" && run.range_index<8 && run.readings[run.range_index].valid) {
    const button=document.createElement("button");
    button.textContent="Apply this ToF reference";
    $("result").append(button);
    button.onclick=async()=>{
      if(!window.confirm("Keep the reference target in the same position. Save the ToF offset now?"))return;
      try {
        const r=await api("/api/tof-offset",{id,ip:currentIp(),confirmed:true});
        showNotice("ToF offset saved at "+r.saved_offset+" mm.");
      } catch(e) {showNotice(e.message,true);}
    };
  }
  if (run.series?.length) drawTrace(run.series);
  lastTrajectory=run.type==="turn90"||run.type==="step"||run.type==="kff" ? null : run.trajectory;
  $("floor-path").hidden=!lastTrajectory?.length;
  if(lastTrajectory?.length) drawFloorPath(lastTrajectory);
  if (run.type==="line-sample") {
    if (run.label.startsWith("black")) blackLine=run.values;
    else if (run.label.startsWith("white")) whiteLine=run.values;
  }
  if (id) {
    for (const el of ["actual-distance","actual-left","load","slip","brake-distance","measurement-notes"]) $(el).value="";
  }
}
action("run-test",async () => {
  showNotice("");
  const kind=$("check").value, selection=$("label-option")?.value;
  const input=(id)=>$(id)?.value;
  const form={kind,ip:currentIp(),confirmed:$("ready").checked,label:[selection,$("run-name").value.trim()].filter(Boolean).join(" · ") || $("check").selectedOptions[0].text,
    distance:input("distance"),range_index:input("range-index"),accel:input("accel"),brake:input("brake"),speed:input("speed"),grip:input("grip"),lift:input("lift"),tilt:input("tilt"),
    white:whiteLine,black:blackLine,line_order:input("line-order"),side:Number(input("side")||0)};
  if (kind==="line" && (!whiteLine || !blackLine || !form.line_order)) throw new Error("Capture both QTR references and select the sensor orientation.");
  if (kind==="white" && !window.confirm("Save this white balance to the robot’s practice calibration?")) return;
  activeBench=true; checkButtons(); $("record-status").textContent="Recording";
  try {
    const {id}=await api("/api/practice",form);
    const result=await job(id,$("record-status"));
    if (result.result) showResult(result.result,id);
    files(id,result.files,$("result-files"));
    if (result.state==="error") throw new Error(result.message);
    if (kind==="camera" || kind==="colour") {
      const res=await fetch("/api/file?id="+enc(id)+"&name=camera-grid.json");
      if (res.ok) drawCamera((await res.json()).at(-1));
    }
  } finally {activeBench=false; $("ready").checked=false; checkButtons();}
});
action("save-notes",async () => {
  await api("/api/measurement",{id:benchId,distance:$("actual-distance").value,left:$("actual-left").value,load:$("load").value,slip:$("slip").value,braking_distance:$("brake-distance").value,notes:$("measurement-notes").value});
  if(lastTrajectory && $("actual-distance").value && $("actual-left").value)
    drawFloorPath(lastTrajectory,[Number($("actual-distance").value),Number($("actual-left").value)]);
  showNotice("Tape and setup observations saved with this trace.");
});

function drawCamera(data) {
  grid=data;
  $("camera-view").hidden=false;
  const c=$("camera"), ctx=c.getContext("2d");
  const sx=c.width/data.w, sy=c.height/data.h;
  const colours={B:"#3f83f8",G:"#29a366",F:"#bdae9f"};
  data.px.forEach((p,i)=>{
    const red=(p>>>11)*255/31, green=((p>>>5)&63)*255/63, blue=(p&31)*255/31;
    ctx.fillStyle=$("overlay").checked&&colours[data.cls[i]] || 'rgb('+red+','+green+','+blue+')';
    ctx.fillRect((i%data.w)*sx,Math.floor(i/data.w)*sy,Math.ceil(sx),Math.ceil(sy));
  });
}
$("overlay").onchange=()=>{if(grid) drawCamera(grid);};

function drawTrace(series) {
  const c=$("telemetry"), ctx=c.getContext("2d");
  const ts=series[0].ms, width=c.width-105, span=Math.max(1,series.at(-1).ms-ts);
  const blocks=[
    ["Current (mA)",[["#0b9283",r=>r.mA_L||0],["#8059b0",r=>r.mA_R||0]]],
    ["Heading (°)",[["#46823a",r=>r.yaw_deg-series[0].yaw_deg]]],
    ["PWM", [["#b46d22",r=>((r.pwm_LR&255)-128)*2],["#fb7f34",r=>(((r.pwm_LR>>>8)&255)-128)*2]]],
  ];
  ctx.clearRect(0,0,c.width,c.height);
  ctx.font="13px Segoe UI";
  blocks.forEach(([label, keys],i)=>{
    const y=12+i*83;
    const sets=keys.map(([col,fn])=>[col,series.map(fn)]);
    const all=sets.flatMap(s=>s[1]);
    const low=Math.min(0,...all), high=Math.max(1,...all);
    ctx.fillStyle="#506765"; ctx.fillText(label,8,y+14);
    ctx.fillText(Math.round(high),8,y+31); ctx.fillText(Math.round(low),8,y+65);
    ctx.strokeStyle="#ccdcd1";
    for(let j=0;j<=5;j++){const px=94+j*width/5;ctx.beginPath();ctx.moveTo(px,y);ctx.lineTo(px,y+68);ctx.stroke();}
    for(const [col, values] of sets) {
      ctx.beginPath(); ctx.strokeStyle=col; ctx.lineWidth=1.8;
      values.forEach((v,k)=>{const px=94+(series[k].ms-ts)*width/span, py=y+65-(v-low)*62/(high-low);if(k)ctx.lineTo(px,py);else ctx.moveTo(px,py);});
      ctx.stroke();
    }
  });
  ctx.fillStyle="#506765";ctx.fillText("0 s",94,270);ctx.fillText((span/1000).toFixed(1)+" s",c.width-47,270);
}

function drawFloorPath(path, actual) {
  const c=$("floor-trace"), ctx=c.getContext("2d");
  const span=Math.max(1100,actual?.[0]||0,...path.map(v=>Math.abs(v[0])));
  const offset=Math.max(35,Math.abs(actual?.[1]||0),...path.map(v=>Math.abs(v[1])));
  const x=p=>64+p*(c.width-88)/span, y=o=>c.height/2-o*65/offset;
  ctx.clearRect(0,0,c.width,c.height);
  ctx.strokeStyle="#aac5b8";ctx.beginPath();ctx.moveTo(x(0),y(0));ctx.lineTo(x(span),y(0));ctx.stroke();
  ctx.strokeStyle="#0b9283";ctx.lineWidth=2;ctx.beginPath();
  path.forEach(([px,py],i)=>{if(i)ctx.lineTo(x(px),y(py));else ctx.moveTo(x(px),y(py));});ctx.stroke();
  ctx.fillStyle="#506765";ctx.font="13px Segoe UI";
  ctx.fillText("+"+Math.round(offset)+" mm",5,y(offset)+5);
  ctx.fillText("centre",7,y(0)+5);
  ctx.fillText("−"+Math.round(offset)+" mm",5,y(-offset)+5);
  ctx.fillText("0 mm",x(0),c.height-12);ctx.fillText("1 m",x(1000)-12,c.height-12);
  if (actual) {
    ctx.strokeStyle="#a33338";const px=x(actual[0]),py=y(actual[1]);
    ctx.beginPath();ctx.moveTo(px-5,py-5);ctx.lineTo(px+5,py+5);ctx.moveTo(px-5,py+5);ctx.lineTo(px+5,py-5);ctx.stroke();
  }
}

function settings(includeLayout) {
  const form={seed:Number($("seed").value), start:$("start").value};
  if (includeLayout && scene) form.layout={obstacles:scene.obstacles,tiles:scene.maze.tiles,board:scene.board,
    v_walls:scene.maze.v_walls,h_walls:scene.maze.h_walls};
  const clues=["blue","green","right","left"].map(k=>$("clue-"+k).value);
  if(form.start==="s3"&&clues.some(Boolean))form.restart_clues=clues.map(Number);
  return form;
}
async function generate() {
  const r=await api("/api/preview",settings(false));
  scene=r.scenario; paths={}; selectedBox=-1; $("timeline").value=100; $("timeline").disabled=true;
  const clues=["blue","green","right","left"].map(k=>scene.clues[k]);
  $("arena-result").textContent=scene.start==="s3"&&new Set(clues).size!==4
    ? "Generated restart clues overlap. Enter four distinct clues for a valid Section 3 restart."
    : "Scenario ready for edits or a Webots run.";
  $("arena-files").innerHTML="";
  $("section2-report").hidden=true;
  $("simulate").disabled=false;
  $("save-layout").disabled=false;
  drawArena();
}
action("generate",generate);
action("save-layout",async()=>{
  const result=await api("/api/preview",{...settings(true),save:true,label:"Saved arena layout"});
  scene=result.scenario;
  drawArena();
  files(result.id,["scenario.json"],$("arena-files"));
  $("arena-result").textContent="Saved to the run library.";
});
$("start").onchange=()=>{$("restart-clues").hidden=$("start").value!=="s3";};
const m=$("map"), mc=m.getContext("2d"), scale=205, mapLeft=42,mapTop=30, mapHeight=3.66;
const xMap=x=>mapLeft+x*scale, yMap=y=>mapTop+(mapHeight-y)*scale;
function box(x,y,w,h,fill) {mc.fillStyle=fill;mc.fillRect(xMap(x),yMap(y+h),w*scale,h*scale);}
function line(x1,y1,x2,y2,col,width=1) {
  mc.strokeStyle=col;mc.lineWidth=width;mc.beginPath();mc.moveTo(xMap(x1),yMap(y1));mc.lineTo(xMap(x2),yMap(y2));mc.stroke();
}
function dot(x,y,r,col) {mc.fillStyle=col;mc.beginPath();mc.arc(xMap(x),yMap(y),r,0,2*Math.PI);mc.fill();}
// Fixed arena geometry (world frame, metres), shared by Arena lab and Live run.
function arenaPainter(canvas) {
  const c=canvas.getContext("2d"), X=x=>mapLeft+x*scale, Y=y=>mapTop+(mapHeight-y)*scale;
  const p={c,X,Y,
    box(x,y,w,h,fill){c.fillStyle=fill;c.fillRect(X(x),Y(y+h),w*scale,h*scale);},
    line(x1,y1,x2,y2,col,width=1){c.strokeStyle=col;c.lineWidth=width;c.beginPath();c.moveTo(X(x1),Y(y1));c.lineTo(X(x2),Y(y2));c.stroke();},
    dot(x,y,r,col){c.fillStyle=col;c.beginPath();c.arc(X(x),Y(y),r,0,2*Math.PI);c.fill();}};
  return p;
}
function arenaBase(p) {
  p.c.clearRect(0,0,p.c.canvas.width,p.c.canvas.height);
  p.box(0,0,2.44,3.66,"#fafdf8");
  p.box(0,1.22,2.44,1.22,"#e8efe9");
  p.box(0,2.44,2.44,1.22,"#f4f7ea");
  p.c.strokeStyle="#73928a";p.c.lineWidth=2;p.c.strokeRect(p.X(0),p.Y(3.66),2.44*scale,3.66*scale);
  p.line(0,1.22,2.44,1.22,"#71968b",2);
  p.line(0,2.44,2.44,2.44,"#71968b",2);
  for(let i=0;i<=9;i++)p.line(.095+i*.25,1.33,.095+i*.25,2.33,"#cbdad0");
  for(let j=0;j<=4;j++)p.line(.095,1.33+j*.25,2.345,1.33+j*.25,"#cbdad0");
}
function arenaTop(p) {
  p.line(2.21,2.44,2.21,3.05,"#556b63",3);p.line(.13,3.05,2.21,3.05,"#556b63",3);
  p.line(2.006,2.70,2.006,3.40,"#556b63",3);
  for(const xx of [.5,.9,1.3,1.7])p.line(xx,2.60,xx,3.50,"#556b63",2);
  for(const yy of [2.60,2.90,3.20,3.50])p.line(.5,yy,1.7,yy,"#556b63",2);
}
function arenaLabels(p) {
  p.dot(.13,3.05,6,"#963439");
  p.c.font="bold 13px Segoe UI";p.c.fillStyle="#4c6c62";
  for(const [name,y] of [["S1",.6],["S2",1.83],["S3",3.05]])p.c.fillText(name,14,p.Y(y));
}
// ---------------------------------------------------------------- Coordinate overlay (Arena lab + Live run)
// World frame = brain frame: origin at the Section 1 south-west inside corner, +X east (2.44 m), +Y north (3.66 m),
// heading 0 deg = +X, 90 deg = +Y (the start heading).
const COORDS={on:localStorage.getItem("fieldkit-coords")==="1"};
const BOARD_POS=(()=>{const M=[[6,1,8],[7,5,3],[2,9,4]],RX=[1.50,1.10,0.70],CY=[2.75,3.05,3.35],o={};
  M.forEach((row,i)=>row.forEach((n,j)=>{o[n]=[RX[i],CY[j]];}));return o;})();
const wrapDeg=a=>((a+180)%360+360)%360-180;
const bearing=(dx,dy)=>Math.atan2(dy,dx)*180/Math.PI;
function placeAt(x,y){
  if(x<0||x>2.44||y<0||y>3.66)return "outside the arena";
  const parts=[y<1.22?"Section 1":y<2.44?"Section 2":"Section 3"];
  const c=Math.floor((x-.095)/.25),r=Math.floor((y-1.33)/.25);
  if(c>=0&&c<9&&r>=0&&r<4&&x<=2.345&&y<=2.33)parts.push("maze c"+c+"r"+r);
  const b=Object.entries(BOARD_POS).find(([,p])=>Math.abs(x-p[0])<.19&&Math.abs(y-p[1])<.145);
  if(b)parts.push("board position "+b[0]);
  return parts.join(" · ");
}
function drawOverlay(P,pins){
  if(!COORDS.on)return;
  const c=P.c;c.save();
  for(let k=0;k*.25<=3.66+1e-9;k++){const y=k*.25,strong=k%2===0;P.line(0,y,2.44,y,strong?"rgba(30,90,160,.45)":"rgba(30,90,160,.18)",strong?1.2:1);}
  for(let k=0;k*.25<=2.44+1e-9;k++){const x=k*.25,strong=k%2===0;P.line(x,0,x,3.66,strong?"rgba(30,90,160,.45)":"rgba(30,90,160,.18)",strong?1.2:1);}
  c.font="10px Segoe UI";c.fillStyle="#1e5aa0";
  for(let k=0;k*.5<=2.44;k++){c.textAlign="center";c.fillText((k*.5).toFixed(1),P.X(k*.5),P.Y(0)+13);}
  c.fillText("x m",P.X(2.44)+14,P.Y(0)+13);
  c.textAlign="left";for(let k=0;k*.5<=3.66;k++)c.fillText((k*.5).toFixed(1),P.X(2.44)+4,P.Y(k*.5)+3);
  c.fillText("y m",P.X(2.44)+4,P.Y(3.66)-6);
  c.setLineDash([8,5]);P.line(0,1.22,2.44,1.22,"#1e5aa0",2);P.line(0,2.44,2.44,2.44,"#1e5aa0",2);c.setLineDash([]);
  c.fillText("y 1.22",P.X(2.44)-36,P.Y(1.22)-4);c.fillText("y 2.44",P.X(2.44)-36,P.Y(2.44)-4);
  c.font="9px Segoe UI";c.fillStyle="rgba(20,60,110,.8)";
  for(let r=0;r<4;r++)for(let cc=0;cc<9;cc++)c.fillText("c"+cc+"r"+r,P.X(.095+cc*.25)+3,P.Y(1.33+(r+1)*.25)+10);
  c.font="bold 12px Segoe UI";c.textAlign="center";
  for(const [n,[x,y]] of Object.entries(BOARD_POS)){c.strokeStyle="#1e5aa0";c.lineWidth=1.5;c.beginPath();c.arc(P.X(x),P.Y(y),10,0,2*Math.PI);c.stroke();c.fillStyle="#1e5aa0";c.fillText(n,P.X(x),P.Y(y)+4);}
  // origin + axes
  c.strokeStyle=c.fillStyle="#c0392b";c.lineWidth=2.5;
  const arrow=(x2,y2,label)=>{c.beginPath();c.moveTo(P.X(0),P.Y(0));c.lineTo(P.X(x2),P.Y(y2));c.stroke();
    const a=Math.atan2(P.Y(y2)-P.Y(0),P.X(x2)-P.X(0));c.beginPath();c.moveTo(P.X(x2),P.Y(y2));
    c.lineTo(P.X(x2)-9*Math.cos(a-.4),P.Y(y2)-9*Math.sin(a-.4));c.lineTo(P.X(x2)-9*Math.cos(a+.4),P.Y(y2)-9*Math.sin(a+.4));c.fill();
    c.font="bold 12px Segoe UI";c.textAlign="left";c.fillText(label,P.X(x2)+(x2?4:-6),P.Y(y2)-(y2?6:-14));};
  arrow(.3,0,"+X");arrow(0,.3,"+Y");
  c.beginPath();c.arc(P.X(0),P.Y(0),4,0,2*Math.PI);c.fill();c.font="11px Segoe UI";c.fillText("(0, 0)",P.X(0)+4,P.Y(0)+14);
  // compass: 0 deg = +X, 90 deg = +Y
  const cx=P.X(2.44)+40,cy=P.Y(3.25),R=20;c.strokeStyle="#1e5aa0";c.fillStyle="#1e5aa0";c.lineWidth=1.5;
  c.beginPath();c.arc(cx,cy,R,0,2*Math.PI);c.stroke();
  c.beginPath();c.moveTo(cx,cy);c.lineTo(cx+R,cy);c.moveTo(cx,cy);c.lineTo(cx,cy-R);c.stroke();
  c.font="10px Segoe UI";c.textAlign="center";c.fillText("0°",cx+R+9,cy+3);c.fillText("90°",cx,cy-R-4);c.fillText("180°",cx-R-11,cy+3);c.fillText("-90°",cx,cy+R+11);
  // pins
  (pins||[]).forEach((p,i)=>{c.fillStyle="#d35400";c.beginPath();c.arc(P.X(p[0]),P.Y(p[1]),5,0,2*Math.PI);c.fill();
    c.font="bold 11px Segoe UI";c.textAlign="left";c.fillText(String.fromCharCode(65+i)+" "+p[0].toFixed(3)+", "+p[1].toFixed(3),P.X(p[0])+7,P.Y(p[1])-6);});
  if(pins?.length===2){const [a,b]=pins;c.strokeStyle="#d35400";c.setLineDash([5,4]);c.lineWidth=2;c.beginPath();c.moveTo(P.X(a[0]),P.Y(a[1]));c.lineTo(P.X(b[0]),P.Y(b[1]));c.stroke();c.setLineDash([]);
    c.fillStyle="#7a2f00";c.font="bold 12px Segoe UI";c.textAlign="center";
    c.fillText(pinText(a,b),(P.X(a[0])+P.X(b[0]))/2,(P.Y(a[1])+P.Y(b[1]))/2-8);}
  c.restore();
}
function pinText(a,b){const dx=b[0]-a[0],dy=b[1]-a[1];return "A→B "+(Math.hypot(dx,dy)*1000).toFixed(0)+" mm, heading "+bearing(dx,dy).toFixed(1)+"°";}
function canvasPoint(canvas,e){
  const r=canvas.getBoundingClientRect(),s=Math.min(r.width/canvas.width,r.height/canvas.height);
  const px=(e.clientX-r.x-(r.width-s*canvas.width)/2)/s,py=(e.clientY-r.y-(r.height-s*canvas.height)/2)/s;
  return [(px-mapLeft)/scale,mapHeight-(py-mapTop)/scale];
}
const coordTip=document.createElement("div");coordTip.className="coord-tip";coordTip.hidden=true;document.body.appendChild(coordTip);
const coordCanvases=[];
function coordSetup(canvas,redraw,robotPose){
  const st={canvas,redraw,robotPose,pins:[]};coordCanvases.push(st);
  canvas.addEventListener("pointermove",e=>{
    if(!COORDS.on){coordTip.hidden=true;return;}
    const [x,y]=canvasPoint(canvas,e);
    let t="x "+x.toFixed(3)+"  y "+y.toFixed(3)+" m\n"+placeAt(x,y);
    const rp=robotPose&&robotPose();
    if(rp){const dx=x-rp[0],dy=y-rp[1],b=bearing(dx,dy);t+="\nfrom robot "+(Math.hypot(dx,dy)*1000).toFixed(0)+" mm, bearing "+b.toFixed(1)+"° ("+(wrapDeg(b-rp[2])>=0?"+":"")+wrapDeg(b-rp[2]).toFixed(1)+"° from its heading)";}
    if(st.pins.length===1){const a=st.pins[0];t+="\nfrom pin A "+(Math.hypot(x-a[0],y-a[1])*1000).toFixed(0)+" mm, heading "+bearing(x-a[0],y-a[1]).toFixed(1)+"°";}
    if(st.pins.length===2)t+="\n"+pinText(...st.pins);
    coordTip.textContent=t;coordTip.hidden=false;
    coordTip.style.left=Math.min(innerWidth-300,e.clientX+16)+"px";coordTip.style.top=(e.clientY+16)+"px";
  });
  canvas.addEventListener("pointerleave",()=>{coordTip.hidden=true;});
  return st;
}
function coordPin(st,e){
  const p=canvasPoint(st.canvas,e);
  if(p[0]<-.05||p[0]>2.5||p[1]<-.05||p[1]>3.7)return false;
  if(st.pins.length>=2)st.pins=[];
  st.pins.push(p);st.redraw();return true;
}
function coordToggle(on){
  COORDS.on=on;localStorage.setItem("fieldkit-coords",on?"1":"0");
  for(const id of ["coords-arena","coords-live"])$(id).checked=on;
  if(!on)coordTip.hidden=true;
  for(const st of coordCanvases)st.redraw();
}
document.addEventListener("keydown",e=>{if(e.key==="Escape"){for(const st of coordCanvases){if(st.pins.length){st.pins=[];st.redraw();}}}});
function drawArena(){drawArenaScene();if(scene)drawOverlay(arenaPainter(m),arenaCoords.pins);}
function drawArenaScene() {
  if(!scene) return;
  const P=arenaPainter(m);
  arenaBase(P);
  Object.entries(scene.maze.tiles).forEach(([p,colour])=>{
    const [a,b]=p.split(",").map(Number);box(.095+a*.25,1.33+b*.25,.25,.25,colour==="BLUE"?"#a7bff5":"#a8d5a6");
  });
  scene.maze.v_walls.forEach(([a,b])=>line(.095+a*.25,1.33+b*.25,.095+a*.25,1.58+b*.25,"#586f66",3));
  scene.maze.h_walls.forEach(([a,b])=>line(.095+a*.25,1.33+b*.25,.345+a*.25,1.33+b*.25,"#586f66",3));
  scene.obstacles.forEach(([x,y],i)=>box(x-.05,y-.05,.1,.1,i===selectedBox?"#0b9283":"#394b46"));
  arenaTop(P);
  for(const [cell,[x,y]] of Object.entries(scene.board_xy)) {
    const color=scene.board[cell];
    if(color==="BLUE")dot(x,y,13,"#87aef2");
    else if(color==="GREEN")box(x-.06,y-.06,.12,.12,"#68a477");
    mc.font="bold 13px Segoe UI";mc.fillStyle="#193730";mc.fillText(cell,xMap(x)-4,yMap(y)+5);
  }
  dot(...scene.start_pose.slice(0,2),5,"#086e64");
  arenaLabels(P);
  $("save-map").disabled=false;
  const tail=Math.max(paths.truth?.at(-1)?.[0]||0,paths.estimate?.at(-1)?.[0]||0);
  const t=tail*Number($("timeline").value)/100;
  for(const [key,color] of [["estimate","#bd7925"],["truth","#07988d"]]) {
    const track=paths[key]||[];
    mc.beginPath();mc.strokeStyle=color;mc.lineWidth=2.25;
    track.some(([stamp,x,y],i)=>{if(stamp>t)return true;if(i)mc.lineTo(xMap(x),yMap(y));else mc.moveTo(xMap(x),yMap(y));return false;});mc.stroke();
  }
  (paths.judge?.collisions||[]).forEach(([stamp,x,y])=>{if(stamp<=t)dot(x,y,3,"#b13d41");});
  $("time-readout").textContent=tail?t.toFixed(1)+" s":"Preview";
  $("layout-details").textContent=scene.obstacles.length+" boxes · "+Object.keys(scene.maze.tiles).length+" colour tiles · "+Object.keys(scene.board).length+" board pieces.";
  $("board-keys").innerHTML=[6,1,8,7,5,3,2,9,4].map(n=>'<button data-cell="'+n+'" class="'+esc(scene.board[n]||"")+'">'+n+'</button>').join("");
}
function cycle(target,k) {
  if(!target[k])target[k]="BLUE";else if(target[k]==="BLUE")target[k]="GREEN";else delete target[k];
}
function position(event) {
  const r=m.getBoundingClientRect(), s=Math.min(r.width/m.width,r.height/m.height);
  const px=(event.clientX-r.x-(r.width-s*m.width)/2)/s;
  const py=(event.clientY-r.y-(r.height-s*m.height)/2)/s;
  return [(px-mapLeft)/scale,mapHeight-(py-mapTop)/scale];
}
function mazeEdgeAt(x,y) {
  const c=(x-.095)/.25, r=(y-1.33)/.25;
  if(c<0||c>9||r<0||r>4)return null;
  const column=Math.round(c), row=Math.round(r);
  const dx=column>0&&column<9 ? Math.abs(c-column):Infinity;
  const dy=row>0&&row<4 ? Math.abs(r-row):Infinity;
  if(Math.min(dx,dy)>.24)return null;
  return dx<=dy ? ["v_walls",column,Math.min(3,Math.floor(r))] : ["h_walls",Math.min(8,Math.floor(c)),row];
}
let drag=null;
const arenaCoords=coordSetup(m,()=>drawArena(),null);
m.onpointerdown=e=>{
  if(!scene||activeArena)return;
  if(COORDS.on&&$("tool").value==="select"){       // overlay on: a click away from a box pins a point
    const [x,y]=position(e);
    if(!scene.obstacles.some(p=>Math.abs(x-p[0])<.065&&Math.abs(y-p[1])<.065)){coordPin(arenaCoords,e);return;}
  }
  const [x,y]=position(e);
  if(x<0||x>2.44||y<0||y>3.66)return;
  const tool=$("tool").value, nearest=scene.obstacles.findIndex(p=>Math.abs(x-p[0])<.065&&Math.abs(y-p[1])<.065);
  paths={};$("timeline").disabled=true;
  if(tool==="box"&&y<1.22&&scene.obstacles.length<43)scene.obstacles.push([Math.max(.05,Math.min(2.39,x)),Math.max(.05,Math.min(1.17,y))]);
  if(tool==="remove"&&nearest>=0)scene.obstacles.splice(nearest,1);
  if(tool==="select"){selectedBox=nearest;if(nearest>=0){drag=nearest;m.setPointerCapture(e.pointerId);}}
  if(tool==="tile"){
    const a=Math.floor((x-.095)/.25),b=Math.floor((y-1.33)/.25);
    if(a>=0&&a<9&&b>=0&&b<4)cycle(scene.maze.tiles,a+","+b);
  }
  if(tool==="wall"){
    const selected=mazeEdgeAt(x,y);
    if(selected) {
      const [key,a,b]=selected;
      const walls=scene.maze[key], index=walls.findIndex(([i,j])=>i===a && j===b);
      if(index<0) walls.push([a,b]); else walls.splice(index,1);
      $("arena-result").textContent="Maze wall edited. Run Webots to recalculate the route and clues.";
      $("section2-report").hidden=true;
    }
  }
  if(tool==="piece"){
    const match=Object.entries(scene.board_xy).find(([,p])=>Math.abs(x-p[0])<.19&&Math.abs(y-p[1])<.145);
    if(match)cycle(scene.board,match[0]);
  }
  drawArena();
};
m.onpointermove=e=>{
  if(drag===null)return;
  const [x,y]=position(e);scene.obstacles[drag]=[Math.max(.05,Math.min(2.39,x)),Math.max(.05,Math.min(1.17,y))];drawArena();
};
m.onpointerup=m.onpointercancel=()=>{drag=null;};
$("board-keys").onclick=e=>{if(scene&&e.target.dataset.cell&&!activeArena){cycle(scene.board,e.target.dataset.cell);paths={};drawArena();}};
$("tool").onchange=()=>{
  if($("tool").value==="wall") $("arena-result").textContent="Click near an internal grid edge to add or remove its wall.";
};
$("timeline").oninput=drawArena;
function arenaOutcome(data,id,info) {
  scene=data.scenario;paths=data.paths;
  $("seed").value=scene.seed;
  $("start").value=scene.start;
  $("start").onchange();
  $("save-layout").disabled=false;
  $("simulate").disabled=activeArena;
  $("timeline").disabled=!paths.truth?.length;
  $("timeline").value=100;
  drawArena();
  const j=paths.judge;
  $("arena-result").textContent=j
    ? "Stop reason: "+j.reason+" · Section crossings "+Object.entries(j.marks).map(([k,v])=>k+" "+v+" s").join(", ")+" · Contacts "+j.collisions.length
    : info.state==="ready" ? "Saved layout. Run Webots to see the route and recorded clues." : "Webots did not return a judge result.";
  const clues=data.section2;
  const report=$("section2-report");
  report.hidden=!clues?.expected;
  if(clues?.expected) {
    const cells=["blue","green","right","left"].map(k=>"<tr><td>"+k+"</td><td>"+esc(clues.expected[k])+"</td><td>"+
      esc(clues.detected?.[k]??"—")+"</td></tr>").join("");
    report.innerHTML="<h3>Section 2 clues</h3><table><thead><tr><th>Clue</th><th>Layout</th><th>Robot</th></tr></thead><tbody>"+cells+"</tbody></table>"+
      "<p class='muted'>"+(clues.restart?"Section 3 restart uses supplied clues.":clues.reached_exit===true?"Maze exit reached.":
      clues.reached_exit===false?"Maze exit was not reached.":"Clue capture is incomplete.")+"</p>";
  }
  files(id,info.files,$("arena-files"));
}
action("save-map",()=>{
  const link=document.createElement("a");
  link.download="guardianbot-arena.png";
  link.href=m.toDataURL("image/png");
  link.click();
});
async function openArenaRun(id) {
  if(activeArena)return;
  const [data,info]=await Promise.all([api("/api/arena-path?id="+enc(id)),api("/api/job?id="+enc(id))]);
  if (!data.scenario) throw new Error("This replay has no saved arena layout.");
  scene=data.scenario;
  view("arena");
  arenaOutcome(data,id,info);
}
action("reference-run",()=>openArenaRun("arena-verification"));
action("simulate",async()=>{
  if(activeArena)return;
  activeArena=true;$("simulate").disabled=true;$("generate").disabled=true;$("save-layout").disabled=true;
  try {
    const prepared=await api("/api/preview",settings(true));
    if(!prepared.scenario.legal_20cm_route&&!window.confirm("The boxes block the 20 cm route check. Run this stress scenario anyway?")) return;
    await api("/api/simulate",{id:prepared.id});
    $("arena-result").textContent="Webots is running the local SIL brain.";
    const info=await job(prepared.id,$("arena-status"));
    arenaOutcome(await api("/api/arena-path?id="+enc(prepared.id)),prepared.id,info);
    if(info.state==="error")throw new Error(info.message);
  }finally{activeArena=false;$("simulate").disabled=false;$("generate").disabled=false;$("save-layout").disabled=false;}
});

async function library() {
  const {jobs,archives}=await api("/api/history");
  $("archive").innerHTML=archives.map(a=>'<option>'+esc(a)+'</option>').join("");
  $("runs").innerHTML=jobs.map(run=>{
    const stats=run.stats, note=run.measure;
    return "<tr><td>"+esc(run.label)+"</td><td>"+esc(run.state)+"</td><td>"+esc(stats.peak_current_ma?.join(" / ")||"—")+"</td><td>"+
      (stats.battery_min_mv?(stats.battery_min_mv/1000).toFixed(2):"—")+"</td><td>"+esc(stats.startup_peak_deg==null?"—":stats.startup_peak_deg+"°")+
      "</td><td>"+esc(note.left==null||note.left===""?"—":note.left+" mm")+"</td><td>"+esc(note.slip||"—")+
      '</td><td><button data-id="'+esc(run.id)+'" data-mode="'+esc(run.mode)+'">Open</button></td></tr>';
  }).join("");
}
action("refresh-library",library);
$("runs").onclick=async e=>{
  const id=e.target.dataset.id;
  if(!id)return;
  try {
    const info=await api("/api/job?id="+enc(id));
    if(e.target.dataset.mode==="arena"){
      const data=await api("/api/arena-path?id="+enc(id));
      scene=data.scenario;view("arena");arenaOutcome(data,id,info);
    }else if(e.target.dataset.mode==="bench"&&info.result){
      view("practice");showResult(info.result,id);files(id,info.files,$("result-files"));
      for(const [field,input] of Object.entries({distance:"actual-distance",left:"actual-left",load:"load",slip:"slip",braking_distance:"brake-distance",notes:"measurement-notes"}))$(input).value=info.measure?.[field]??"";
      if(lastTrajectory && info.measure?.distance && info.measure?.left)drawFloorPath(lastTrajectory,[Number(info.measure.distance),Number(info.measure.left)]);
    }else if(e.target.dataset.mode==="usb" && !activeUsb){
      view("usb");await showUsbLog(id,info);
    }
  }catch(error){showNotice(error.message,true);}
};
action("open-archive",async()=>{
  const name=$("archive").value;
  if(!name)return;
  const run=await api("/api/replay?name="+enc(name));
  view("practice");showResult({...run,label:name},null);
  $("result-files").innerHTML='<a download="onboard.csv" href="/api/replay?view=csv&amp;name='+enc(name)+'">Original CSV</a>';
});

const evidenceSettings = {physical:"Current robot",historical:"Earlier robot",webots:"Webots"};
const layoutKey = label => label.trim().toLowerCase();
const seconds = value => value.toLocaleString("en",{maximumFractionDigits:2})+" s";

async function loadCompetition(preferredLayout) {
  competitionData = await api("/api/competition");
  const layout = $("competition-layout");
  const previous = preferredLayout ?? layout.value;
  const layouts = new Map(competitionData.runs.filter(r=>r.same_image).map(r=>[layoutKey(r.layout),r.layout]));
  layout.innerHTML = layouts.size
    ? [...layouts].map(([key,label])=>'<option value="'+esc(key)+'">'+esc(label)+'</option>').join("")
    : '<option value="">No physical attempts recorded</option>';
  layout.disabled = layouts.size === 0;
  if (layouts.has(previous)) layout.value = previous;
  const entries = Object.entries(competitionData.builds);
  const choices = $("competition-build");
  const choice = choices.value;
  choices.innerHTML = entries.filter(([,b])=>b.download).map(([key,b])=>
    '<option value="'+esc(key)+'">'+esc(b.name)+'</option>').join("");
  if ([...choices.options].some(o=>o.value===choice)) choices.value = choice;
  $("record-competition").disabled = !choices.value;
  $("competition-archive").innerHTML = entries.filter(([,b])=>b.source_url).map(([,b])=>
    '<li><a href="'+esc(b.source_url)+'" target="_blank" rel="noopener">'+esc(b.name)+
    '</a> <code>'+esc(b.commit.slice(0,7))+'</code><p class="muted">'+esc(b.notes)+'</p></li>').join("");
  renderCompetition();
}

function renderCompetition() {
  if (!competitionData) return;
  const {builds,runs} = competitionData;
  const layout = $("competition-layout").value;
  const matched = runs.filter(r=>r.same_image && layoutKey(r.layout)===layout);
  const physical = Object.entries(builds).filter(([,b])=>b.target).map(([key,build])=>{
    const attempts = matched.filter(r=>r.build===key);
    const clean = attempts.filter(r=>r.outcome==="pass");
    return {key,build,attempts:attempts.length,clean:clean.length,
      best:clean.length ? Math.min(...clean.map(r=>r.elapsed_s)) : null};
  });
  const qualified = physical.filter(r=>r.clean);
  const byRate = [...qualified].sort((a,b)=>b.clean/b.attempts-a.clean/a.attempts || b.attempts-a.attempts);
  const bySpeed = [...qualified].sort((a,b)=>a.best-b.best);
  const bestRate = byRate[0], fastest = bySpeed[0];
  const tiedRate = bestRate && byRate.filter(r=>r.clean*bestRate.attempts===bestRate.clean*r.attempts &&
    r.attempts===bestRate.attempts).map(r=>r.build.name).join(" / ");
  const tiedSpeed = fastest && bySpeed.filter(r=>r.best===fastest.best).map(r=>r.build.name).join(" / ");
  $("competition-summary").innerHTML =
    '<div><span class="muted">Highest observed clean-finish rate</span><b>'+
    (bestRate ? esc(tiedRate+" · "+bestRate.clean+"/"+bestRate.attempts) : "No verified clean finish")+
    '</b></div><div><span class="muted">Fastest clean finish</span><b>'+
    (fastest ? esc(tiedSpeed+" · "+seconds(fastest.best)) : "Waiting for a verified time")+'</b></div>';
  $("competition-packages").innerHTML = physical.map(({key,build,attempts,clean,best})=>{
    const readiness = build.staged ? "USB staged" : build.download ? "Download available" : "Image unavailable";
    const download = build.download ? '<a href="/api/competition-package?build='+enc(key)+'">Download USB ZIP</a>' : "";
    const selection = build.staged ? '<button type="button" data-firmware-target="'+esc(build.target)+'">Open USB firmware</button>' : "";
    const summary = attempts ? clean+" of "+attempts+" clean · "+(best===null ? "No clean time" : seconds(best)+" best") :
      "No physical attempts for this layout";
    return '<div class="competition-package"><div class="row"><h3>'+esc(build.name)+
      '</h3><span class="status">'+readiness+'</span></div><small class="muted">Commit <code>'+esc(build.commit.slice(0,7))+
      '</code> · Image SHA-256 <code>'+esc(build.sha256.slice(0,12))+'…</code></small><p>'+esc(build.notes)+'</p>'+
      '<p><b>'+esc(summary)+'</b></p><div class="row">'+download+selection+'</div></div>';
  }).join("");
  const filter = $("competition-filter").value;
  const visible = runs.filter(r=>filter==="all" || r.setting===filter);
  $("competition-runs").innerHTML = visible.map(r=>{
    const local = (r.local_files || []).map(kind=>'<a href="/api/competition-evidence?run='+enc(r.id)+'&amp;kind='+enc(kind)+'">'+
      (kind==="log" ? "Run log" : "Track CSV")+'</a>').join("");
    const replay = r.replay ? '<a href="/arena?run='+enc(r.replay)+'">Replay path</a>' : "";
    const source = r.source_url ? '<a href="'+esc(r.source_url)+'" target="_blank" rel="noopener">GitHub evidence</a>' : "";
    const name = r.build_name || builds[r.build].name;
    const time = r.elapsed_s == null ? "—" : esc(seconds(r.elapsed_s))+'<small>'+esc(r.clock)+'</small>';
    const previous = r.same_image === false ? '<small class="muted">Earlier image checksum</small>' : "";
    return '<tr><td><b>'+esc(name)+'</b><small>'+esc(r.label)+'</small>'+previous+'</td><td>'+
      esc(evidenceSettings[r.setting])+'<small>'+esc(r.scope)+'</small></td><td>'+time+'</td><td>'+
      esc(r.result)+'<small>'+esc(r.notes)+'</small></td><td><div class="evidence-links">'+
      (local+replay+source || "Team observation")+'</div></td></tr>';
  }).join("") || '<tr><td colspan="5">No runs in this view.</td></tr>';
}
$("competition-filter").onchange = $("competition-layout").onchange = renderCompetition;
$("competition-packages").onclick = event=>{
  const target = event.target.dataset.firmwareTarget;
  if (!target) return;
  $("image").value = target;
  $("usb-ready").checked = false;
  view("usb");
};
$("competition-form").onsubmit = async event=>{
  event.preventDefault();
  const form = event.currentTarget;
  const button = $("record-competition");
  if (button.disabled) return;
  button.disabled = true;
  try {
    const values = Object.fromEntries(new FormData(form));
    values.sha256 = competitionData.builds[values.build].sha256;
    const saved = await api("/api/competition-run",values);
    form.elements.elapsed_s.value = "";
    form.elements.outcome.value = "";
    form.elements.notes.value = "";
    $("competition-filter").value = "physical";
    await loadCompetition(layoutKey(saved.layout));
    showNotice("Saved the physical practice result.");
  } catch (error) {
    showNotice(error.message,true);
  } finally {
    button.disabled = !$("competition-build").value;
  }
};
action("read-installed",async()=>{
  const result = $("installed-esp");
  result.hidden = false;
  result.textContent = "Reading the ESP at "+currentIp()+"…";
  try {
    const state = await api("/api/state?ip="+enc(currentIp()));
    const link = state.link?.ok ? "Mega build "+state.diag.ver : "No Mega telemetry";
    const battery = state.link?.ok && state.vbat > 0 ? (state.vbat/1000).toFixed(2)+" V battery" : "Battery reading unavailable";
    result.textContent = [state.fw,state.cal?.cpr != null && "Saved "+state.cal.cpr+" CPR",link,battery]
      .filter(Boolean).join(" · ");
  } catch (error) {
    result.textContent = "ESP web status unavailable at "+currentIp()+".";
    throw error;
  }
});

async function scan(){
  loadedTargetInfo={};
  checkButtons();
  const [{ports,staged},usbPage]=await Promise.all([api("/api/ports"),fetch("/usb",{cache:"no-store"})]);
  loadedTargetInfo=staged;
  // Older server processes can see the shared manifest but only serve USB through the root page.
  if(!usbPage.ok){
    delete loadedTargetInfo["esp-exit-autonomous"];
    delete loadedTargetInfo["esp-exit-web"];
  }
  const image=$("image");
  const selectedTarget=image.value;
  for(const option of image.options)option.disabled=!loadedTargetInfo[option.value];
  if(!loadedTargetInfo[selectedTarget])image.selectedIndex=-1;
  $("port").innerHTML='<option value="">Select a port</option>'+ports.map(p=>'<option value="'+esc(p.port)+'">'+esc(p.port+" · "+p.description)+'</option>').join("");
  $("usb-description").textContent=usbPage.ok
    ? Object.keys(loadedTargetInfo).length+" packages staged. The competition image runs with Wi-Fi off. The web practice image keeps the robot dashboard."
    : "This Field Kit server is too old for the Section 1 exit packages. Open the updated USB firmware page to select them.";
  checkButtons();
}
action("ports",scan);
$("image").onchange=checkButtons;
async function showUsbLog(id,info) {
  const status=$("usb-status"), output=$("usb-console");
  status.hidden=false;
  status.textContent=info.result?.verified
    ? "USB flash verified · "+info.result.port+" · "+info.result.target+(info.result.mac?" · chip "+info.result.mac+" ("+info.result.board+")":"")+
      (info.result.restart?" · "+info.result.restart:"")
    : info.message || (info.state==="running" ? "USB uploader running…" : info.state);
  if(!info.files.includes("usb.log")){
    output.hidden=true;
    output.textContent="";
  }else{
    try {
      const response=await fetch("/api/file?id="+enc(id)+"&name=usb.log",{cache:"no-store"});
      if(!response.ok)throw new Error("Uploader log unavailable. Use the download link to try again.");
      const stdout=(await response.text()).replace(/\x1b\[[0-?]*[ -/]*[@-~]/g,"")
        .replace(/\r\n?/g,"\n").replace(/\n{3,}/g,"\n\n").trim();
      const follow=output.hidden || output.scrollHeight-output.scrollTop-output.clientHeight<24;
      output.hidden=false;
      output.textContent=stdout || "Waiting for uploader output…";
      if(follow)output.scrollTop=output.scrollHeight;
    }catch(error){
      output.hidden=false;
      output.textContent=error.message;
    }
  }
  if(info.state!=="running")files(id,info.files,$("usb-result"));
}
action("usb-latest",async()=>{
  const {jobs}=await api("/api/history");
  const latest=jobs.find(run=>run.mode==="usb");
  if(!latest)throw new Error("No USB upload jobs have been recorded.");
  const info=await api("/api/job?id="+enc(latest.id));
  if(!activeUsb)await showUsbLog(latest.id,info);
});
action("flash",async()=>{
  const esp=$("image").value!=="mega", manual=esp&&$("usb-manual-boot").checked;
  if(!window.confirm("Write the selected firmware to the single attached USB board now?"+
    (manual?"\n\nESP download mode first: hold BOOT, tap RST/EN, release BOOT. After the flash it restarts by itself (the COM port number can change).":"")))return;
  activeUsb=true;checkButtons();
  try {
    const {id}=await api("/api/usb",{target:$("image").value,port:$("port").value,confirmed:$("usb-ready").checked,
      manual_boot:!$("usb-boot-row").hidden && $("usb-manual-boot").checked});
    $("usb-result").replaceChildren();
    $("usb-console").hidden=true;
    const status=$("usb-status");
    status.hidden=false;
    const result=await job(id,status,150,info=>showUsbLog(id,info));
    if(result.state!=="done")throw new Error(result.message||"USB verification did not complete.");
    const r=result.result, other=r.mac&&r.board!=="robot S3";
    showNotice("USB flash verified on "+r.port+(r.mac?" · chip MAC "+r.mac+" ("+r.board+")":"")+"."+
      (other?" This is NOT the robot S3 (68:9d:d2:c1:48:38): check which board is plugged in.":""),other);
  }finally{activeUsb=false;$("usb-ready").checked=false;checkButtons();}
});

// ---------------------------------------------------------------- Live run (watch a real brain run; live.py polls)
const LV={timer:null,since:0,lines:[],data:null,replay:null,busy:false,shown:false};
const liveCanvas=$("live-map");
function liveIp(){return $("live-ip").value.trim();}
function liveEnter(){LV.shown=true;liveTick();liveRuns().catch(()=>{});}
function liveSchedule(){clearTimeout(LV.timer);LV.timer=setTimeout(liveTick,1000);}
async function liveTick(){
  if(LV.busy)return;LV.busy=true;
  try{
    const d=await api("/api/live/state?since="+LV.since);
    if(d.line_count<LV.since){LV.lines=[];LV.since=0;}
    LV.lines=LV.lines.concat(d.lines).slice(-3000);LV.since=d.line_count;
    LV.data=d;liveRender();
  }catch(e){$("live-link").textContent="Field Kit server not answering";$("live-link").className="status bad";}
  finally{LV.busy=false;}
  if(LV.data?.connected||!$("live").hidden)liveSchedule();
}
function liveHeader(d){
  const head=$("connection");
  if(d.connected){
    head.textContent=d.link_ok?"Robot connected":"Robot link lost";
    head.classList.toggle("live",d.link_ok);
  }else if(!connected){head.textContent="Robot disconnected";head.classList.remove("live");}
}
function liveRender(){
  const d=LV.data;if(!d)return;
  liveHeader(d);
  const S=d.status, running=!!S?.running;
  const link=$("live-link");
  link.textContent=!d.connected?"Not connected":d.link_ok?"Link OK · "+d.ip:"No answer "+(d.status_age??"–")+" s · "+d.ip;
  link.className="status "+(!d.connected?"":d.link_ok?"live":"bad");
  $("live-connect").disabled=false;$("live-disconnect").disabled=!d.connected;
  $("live-start").disabled=!d.connected||!d.link_ok||running||!!d.recording;
  $("live-col").disabled=!d.connected||!d.link_ok||running||!!d.recording;
  $("live-cam").disabled=!d.connected||!d.link_ok;
  liveCamera(d.cam);
  for(const k of ["cam","maze","map"])if(document.activeElement!==$("live-on-"+k))$("live-on-"+k).checked=d.streams[k];
  $("live-interval").textContent="status every "+d.interval+" s"+(d.interval>1?" (backing off)":"");
  const rec=$("live-rec");
  rec.textContent=d.recording?"Recording "+(d.recording.name||"("+(d.recording.section||"waiting for section")+")")+" · "+d.recording.samples:
    d.last_saved?"Saved "+d.last_saved.name+" ("+d.last_saved.reason+")":"Not recording";
  rec.className="status "+(d.recording?"live":"");
  if(S){
    const kv=[["OLED",S.state+(S.running?" · RUNNING":"")],["robot time",S.t.toFixed(1)+" s"],
      ["pose",`x ${S.x.toFixed(3)} m · y ${S.y.toFixed(3)} m · ${S.h.toFixed(1)}°`],
      ["battery",(S.vbat/1000).toFixed(2)+" V"+(S.vbat<10200?" LOW":"")],["Mega link",S.link?"ok":"LOST"],
      ["legs / replans / spins",S.legs+" / "+S.replans+" / "+S.spins],
      ["lowest stack / heap",S.stk+" B / "+S.heap+" B (block "+S.blk+")"],["slowest web request",(S.wmax/1000).toFixed(1)+" ms"],
      ["log seq",S.seq]];
    $("live-kv").innerHTML=kv.map(([k,v])=>"<span>"+esc(k)+"</span><span>"+esc(v)+"</span>").join("");
  }
  const q=d.quality;
  $("live-quality-text").textContent=q.requests?`Last ${q.window_s} s: ${q.requests} requests, ${q.failed} failed · avg ${q.avg_ms??"–"} ms · max ${q.max_ms??"–"} ms`:"No requests in the last 30 s.";
  drawQuality(q);
  $("live-requests").textContent=d.requests.slice().reverse().map(r=>new Date(r.t*1000).toTimeString().slice(0,8)+"  "+
    r.path.padEnd(22)+" "+String(r.code??r.err).padEnd(10)+" "+r.ms+" ms").join("\n");
  $("live-lines").textContent=LV.lines.length+" lines";
  scNow();
  if(!LV.replay){
    const log=$("live-log"),atEnd=log.scrollTop+log.clientHeight>=log.scrollHeight-8;
    log.textContent=LV.lines.join("\n");if(atEnd)log.scrollTop=log.scrollHeight;
    drawLive();
  }
}
function drawQuality(q){
  const c=$("live-quality"),g=c.getContext("2d"),W=c.width,H=c.height,top=2000;
  g.clearRect(0,0,W,H);g.fillStyle="#506765";g.font="11px Segoe UI";
  g.fillText("2 s",2,12);g.fillText("0",2,H-4);g.fillText("−30 s",28,H-4);g.fillText("now",W-24,H-4);
  g.strokeStyle="#d7e5df";g.beginPath();g.moveTo(28,H-16);g.lineTo(W,H-16);g.stroke();
  for(const [dt,ms,ok] of q.points){
    const x=28+(30+dt)*(W-34)/30,y=H-16-Math.min(ms,top)*(H-24)/top;
    if(ok){g.fillStyle="#0b9283";g.fillRect(x-2,y-2,4,4);}
    else{g.strokeStyle="#a33338";g.lineWidth=2;g.beginPath();g.moveTo(x-4,y-4);g.lineTo(x+4,y+4);g.moveTo(x-4,y+4);g.lineTo(x+4,y-4);g.stroke();g.lineWidth=1;}
  }
}
function liveMap(P,map){
  if(!map)return;
  const [nx,ny,cells]=map.split(","),N=+nx,G=2.44/N;
  for(let j=0;j<+ny;j++)for(let i=0;i<N;i++){
    const v=cells.charCodeAt(j*N+i)-48;
    if(v===2)P.box(i*G,j*G,G,G,"#e0913f");
    else if(v===1)P.box(i*G,j*G,G,G,"#9aa7a2");
  }
}
function liveMaze(P,MZ,pose){
  if(!MZ)return;
  const C=MZ.cell;
  MZ.cells.forEach((e,k)=>{
    const c=k%MZ.cols,r=Math.floor(k/MZ.cols),x=MZ.x0+c*C,y=MZ.y0+r*C;
    if(e[0]==="B")P.box(x+.02,y+.02,C-.04,C-.04,"#7f9ff0");
    else if(e[0]==="G")P.box(x+.02,y+.02,C-.04,C-.04,"#79c386");
    else if(e[0]===".")P.box(x+.02,y+.02,C-.04,C-.04,"#e6e2d6");
    const E=[[x,y+C,x+C,y+C],[x+C,y,x+C,y+C],[x,y,x+C,y],[x,y,x,y+C]];   // N E S W
    for(let h=0;h<4;h++)if(e[1+h]==="#")P.line(...E[h],"#20302b",4);
  });
  P.c.strokeStyle="#c23b3b";P.c.lineWidth=2;
  P.c.strokeRect(P.X(MZ.x0+MZ.endc*C+.04),P.Y(MZ.y0+(MZ.endr+1)*C-.04),(C-.08)*scale,(C-.08)*scale);
  if(MZ.path?.length&&$("live-draw-path").checked){
    P.c.strokeStyle="#8059b0";P.c.lineWidth=3;P.c.beginPath();
    let first=!pose;
    if(pose)P.c.moveTo(P.X(pose[0]),P.Y(pose[1]));
    for(const [c,r] of MZ.path){const x=P.X(MZ.x0+(c+.5)*C),y=P.Y(MZ.y0+(r+.5)*C);if(first)P.c.moveTo(x,y);else P.c.lineTo(x,y);first=false;}
    P.c.stroke();
  }
}
function liveRobot(P,x,y,h){
  const a=h*Math.PI/180;
  P.c.fillStyle="rgba(11,146,131,.25)";P.c.strokeStyle="#0b4f47";P.c.lineWidth=2;
  P.c.beginPath();P.c.arc(P.X(x),P.Y(y),.085*scale,0,2*Math.PI);P.c.fill();P.c.stroke();
  P.c.beginPath();P.c.moveTo(P.X(x),P.Y(y));P.c.lineTo(P.X(x+.12*Math.cos(a)),P.Y(y+.12*Math.sin(a)));P.c.stroke();
}
function liveTrack(P,track,upto){
  P.c.strokeStyle="#0b9283";P.c.lineWidth=2.25;P.c.beginPath();
  let last=null;
  for(const p of track){if(upto!==undefined&&p[0]>upto)break;if(last)P.c.lineTo(P.X(p[1]),P.Y(p[2]));else P.c.moveTo(P.X(p[1]),P.Y(p[2]));last=p;}
  P.c.stroke();return last;
}
function drawLive(){drawLiveScene();const P=arenaPainter(liveCanvas);sensorPoseGhost(P);drawOverlay(P,liveCoords.pins);}
function livePose(){
  if(LV.replay){const T=LV.replay.track;if(!T.length)return null;const t0=T[0][0],t=t0+(T.at(-1)[0]-t0)*$("live-timeline").value/1000;
    let last=T[0];for(const p of T){if(p[0]>t)break;last=p;}return [last[1],last[2],last[3]];}
  const S=LV.data?.status;return S?[S.x,S.y,S.h]:null;
}
const liveCoords=coordSetup(liveCanvas,()=>drawLive(),livePose);
liveCanvas.addEventListener("pointerdown",e=>{
  if(SC.armed){const [x,y]=canvasPoint(liveCanvas,e);sensorSetPose(x,y);return;}
  if(COORDS.on)coordPin(liveCoords,e);
});
function drawLiveScene(){
  const P=arenaPainter(liveCanvas);arenaBase(P);
  const R=LV.replay;
  if(R){
    liveMap(P,R.map);arenaTop(P);arenaLabels(P);P.dot(2.315,.125,5,"#086e64");
    const T=R.track,t0=T.length?T[0][0]:0,t1=T.length?T.at(-1)[0]:0,t=t0+(t1-t0)*$("live-timeline").value/1000;
    liveMaze(P,R.maze,null);
    const last=liveTrack(P,T,t);
    if(last)liveRobot(P,last[1],last[2],last[3]);
    $("live-time").textContent=(t-t0).toFixed(1)+" / "+(t1-t0).toFixed(1)+" s";
    $("live-pose").textContent=last?`x ${last[1].toFixed(2)} y ${last[2].toFixed(2)} · ${last[3].toFixed(0)}°`:"No samples";
    return;
  }
  const d=LV.data,S=d?.status;
  liveMap(P,d?.map);arenaTop(P);arenaLabels(P);P.dot(2.315,.125,5,"#086e64");
  liveMaze(P,d?.maze,S?[S.x,S.y]:null);
  if(d?.recording)liveTrack(P,d.recording.track.map(p=>[p[0],p[1],p[2],p[3]]));
  if(S){
    if($("live-draw-rays").checked)for(const r of S.rays||[]){
      P.line(r[0],r[1],r[2],r[3],"rgba(60,70,70,.45)",1);if(r[4])P.dot(r[2],r[3],3.5,"#a33338");
    }
    if($("live-draw-path").checked&&S.path?.length){
      P.c.strokeStyle="#8059b0";P.c.lineWidth=3;P.c.beginPath();P.c.moveTo(P.X(S.x),P.Y(S.y));
      for(const [x,y] of S.path)P.c.lineTo(P.X(x),P.Y(y));P.c.stroke();
    }
    liveRobot(P,S.x,S.y,S.h);
    $("live-pose").textContent=`x ${S.x.toFixed(2)} y ${S.y.toFixed(2)} · ${S.h.toFixed(0)}°`+(d.link_ok?"":" (old)");
  }
  $("live-time").textContent=d?.recording?"Live · recording":"Live";
}
action("live-connect",async()=>{
  LV.replay=null;LV.lines=[];LV.since=0;liveReplayUi();
  const r=await api("/api/live/connect",{ip:liveIp()});
  showNotice("Watching "+r.ip+". Replies are recorded in offline-build/fieldkit/live/"+r.session+".");
  liveTick();
});
action("live-disconnect",async()=>{await api("/api/live/disconnect",{});showNotice("Stopped watching the robot.");liveTick();});
action("live-stop",async()=>{
  const r=await api("/api/live/stop",{ip:liveIp()});
  showNotice(r?.sent?"STOP sent ("+r.reply+").":"STOP not confirmed ("+(r?.err||"no answer")+"): use the physical stop.",!r?.sent);
});
action("live-start",async()=>{
  if(!confirm("Start Section 1 (s1only=1) on "+liveIp()+"?\n\nWheels in the air for the first run of a new build.\nRobot on the START mark, field clear, someone at the physical stop."))return;
  const r=await api("/api/live/start",{confirmed:true});
  showNotice(r.sent?"Start sent. Recording begins when the robot reports running.":"Start not confirmed ("+(r.err||r.code)+").",!r.sent);
});
for(const k of ["cam","maze","map"])$("live-on-"+k).onchange=e=>api("/api/live/stream",{name:k,on:e.target.checked}).then(liveTick).catch(err=>showNotice(err.message,true));
$("live-draw-rays").onchange=$("live-draw-path").onchange=()=>drawLive();
action("live-col",async()=>{
  const c=await api("/api/live/col",{});
  $("live-col-out").innerHTML="Floor TCS: <b>"+esc(c.tcs)+"</b> raw "+esc(c.tcsRaw.join(" / "))+" · RGB "+esc(c.tcsRGB.join(" / "))+
    "<br>Camera (lower middle): <b>"+esc(c.cam)+"</b> RGB "+esc(c.camRGB.join(" / "))+" · pixels floor "+c.camPix.floor+
    ", blue "+c.camPix.blue+", green "+c.camPix.green+", junk "+c.camPix.junk;
});
// The robot's own 48 x 32 view (11 Dec 2026): polled by live.py every 1 s, also during runs (brain run snapshot).
function liveCamera(c){
  if(!c||c.t===LV.camT)return;
  LV.camT=c.t;
  const cv=$("live-camera"),g=cv.getContext("2d"),k=cv.width/c.w;
  for(let v=0;v<c.h;v++)for(let u=0;u<c.w;u++){const i=(v*c.w+u)*3;g.fillStyle=`rgb(${c.rgb[i]},${c.rgb[i+1]},${c.rgb[i+2]})`;g.fillRect(u*k,v*k,k,k);}
  $("live-cam-text").textContent=(c.running?"Run snapshot":"Live picture")+" · "+c.age+" s old · gains "+c.gains.map(x=>x.toFixed(2)).join(" / ");
}
action("live-cam",async()=>{liveCamera(await api("/api/live/cam",{}));});
async function liveRuns(){
  const {runs}=await api("/api/live/runs");
  $("live-runs").innerHTML=runs.length?runs.map(r=>'<option value="'+esc(r.name)+'">'+esc(r.name+" · "+(r.duration_s??0)+" s · "+(r.end_reason||"open"))+"</option>").join(""):"<option value=''>No saved runs yet</option>";
  $("live-load").disabled=!runs.length;
}
function liveReplayUi(){
  const on=!!LV.replay;
  $("live-timeline").disabled=!on;$("live-back").disabled=!on;
  $("live-map-title").textContent=on?"Replay "+LV.replay.name:"Live arena";
  $("endpose").hidden=!on;
  if(on){$("live-log").textContent=LV.replay.log.join("\n");
    const e=LV.replay.end_pose_check;
    $("ep-x").value=e?.measured.x??"";$("ep-y").value=e?.measured.y??"";$("ep-h").value=e?.measured.h??"";$("ep-note").value=e?.measured.note??"";
    $("ep-out").textContent=e?e.summary:"";}
}
action("live-refresh",liveRuns);
action("live-load",async()=>{
  const name=$("live-runs").value;if(!name)return;
  LV.replay=await api("/api/live/run?name="+enc(name));
  $("live-timeline").value=1000;liveReplayUi();drawLive();
});
action("live-back",()=>{LV.replay=null;liveReplayUi();liveRender();});
$("live-timeline").oninput=drawLive;
document.addEventListener("keydown",e=>{
  if(e.code==="Space"&&!$("live").hidden&&!/INPUT|SELECT|TEXTAREA|BUTTON/.test(document.activeElement?.tagName||"")){
    e.preventDefault();$("live-stop").click();
  }
});


// ---------------------------------------------------------------- Sensor check (Live run; sensor_check.py does the capture)
const SC={armed:false,mark:null,col:null};
const NA='<span class="sc-na">not reported by this firmware</span>';
const SC_TOF=["front","front-left","front-right","left-front","left-rear","right-front","right-rear","back"];
const SC_ROWS=[
  ...SC_TOF.map((n,i)=>({id:"tof"+i,label:"ToF "+n+" (mm)",now:S=>S.d?.[i+1]===undefined?null:S.d[i+1]>=2400?"no reading":S.d[i+1]})),
  {id:"sonar",label:"Front sonar (mm)",now:S=>S.d?.[0]===undefined?null:S.d[0]>=2400?"no echo":S.d[0]},
  {id:"battery",label:"Battery (V, meter)",step:"0.01",now:S=>S.vbat===undefined?null:(S.vbat/1000).toFixed(2)},
  {id:"floor_colour",label:"Floor colour under the TCS",colour:true,now:()=>SC.col?SC.col.tcs+" · RGB "+SC.col.tcsRGB.join("/"):"after a capture"},
  {id:"camera_colour",label:"Camera colour (lower middle)",colour:true,now:()=>SC.col?SC.col.cam+" · RGB "+SC.col.camRGB.join("/"):"after a capture"},
  {id:"line",label:"Line array: channels on black (1–8)",line:true,now:()=>SC.col?.line?SC.col.line.map(v=>v<(SC.col.lineW+SC.col.lineB)/2?"B":"w").join(""):"after a capture"},
  {id:"gyro_turn",label:"Gyro: turned by hand (°, + = anticlockwise)",now:S=>SC.mark&&S.h!==undefined?wrapDeg(S.h-SC.mark.h).toFixed(1)+"° (Mega "+(S.gr!==undefined&&SC.mark.gr!=null?wrapDeg(S.gr-SC.mark.gr).toFixed(1):"–")+"°)":"mark before first"},
  {id:"wheel_push",label:"Wheels: pushed by hand (mm)",now:S=>{if(!SC.mark)return "mark before first";if(S.eL===undefined)return null;
    const per=2*Math.PI*S.rw*1000/S.cpr;return "L "+((S.eL-SC.mark.eL)*per).toFixed(0)+" / R "+((S.eR-SC.mark.eR)*per).toFixed(0)+" mm";}},
];
function scBuild(){
  $("sc-rows").innerHTML=[
    '<tr><td>Pose x / y / heading</td><td>true pose above</td><td id="sc-now-pose"></td></tr>',
    ...SC_ROWS.map(r=>{
      let input;
      if(r.colour)input='<select id="sc-'+r.id+'"><option value="">—</option>'+["white","blue","green","red","black"].map(c=>"<option>"+c+"</option>").join("")+"</select>";
      else if(r.line)input='<label class="checkrow sc-line"><input type="checkbox" id="sc-line-on"><span>check</span></label>'+[...Array(8)].map((_,i)=>'<input type="checkbox" id="sc-line'+i+'" title="channel '+(i+1)+' on black">').join("");
      else input='<input id="sc-'+r.id+'" type="number" step="'+(r.step||"1")+'">';
      return "<tr><td>"+esc(r.label)+"</td><td>"+input+'</td><td id="sc-now-'+r.id+'"></td></tr>';
    })].join("");
}
scBuild();
function scNow(){
  const S=LV.data?.status;if(!S)return;
  $("sc-now-pose").innerHTML=S.x===undefined?NA:`${S.x.toFixed(3)} / ${S.y.toFixed(3)} m / ${S.h.toFixed(1)}°`;
  for(const r of SC_ROWS){const v=r.now(S);$("sc-now-"+r.id).innerHTML=v===null?NA:esc(v);}
  const running=!!S.running||!!LV.data.recording,ok=LV.data.connected&&LV.data.link_ok;
  $("sc-capture").disabled=$("sc-mark").disabled=!ok||running;
  $("sc-status").textContent=running?"Not during a run":ok?"Ready (idle)":"Connect first";
}
function scNum(id){const v=$(id).value;return v===""?null:Number(v);}
function sensorSetPose(x,y){$("sc-x").value=x.toFixed(3);$("sc-y").value=y.toFixed(3);SC.armed=false;$("sc-pick").textContent="Click on map";drawLive();}
function sensorPoseGhost(P){
  const x=scNum("sc-x"),y=scNum("sc-y"),h=scNum("sc-h");
  if(x===null||y===null)return;
  const c=P.c;c.save();c.setLineDash([6,4]);c.strokeStyle="#d35400";c.lineWidth=2;
  c.beginPath();c.arc(P.X(x),P.Y(y),.085*scale,0,2*Math.PI);c.stroke();
  if(h!==null){const a=h*Math.PI/180;c.beginPath();c.moveTo(P.X(x),P.Y(y));c.lineTo(P.X(x+.12*Math.cos(a)),P.Y(y+.12*Math.sin(a)));c.stroke();}
  c.restore();
}
for(const id of ["sc-x","sc-y","sc-h"])$(id).oninput=()=>drawLive();
$("sc-pick").onclick=()=>{SC.armed=!SC.armed;$("sc-pick").textContent=SC.armed?"Click the robot centre…":"Click on map";};
$("sc-start").onclick=()=>{$("sc-x").value="2.315";$("sc-y").value="0.125";$("sc-h").value="90";drawLive();};
action("sc-mark",async()=>{
  SC.mark=await api("/api/live/check/mark",{});
  $("sc-mark-out").textContent="Before: heading "+(SC.mark.h??"–")+"°, Mega yaw "+(SC.mark.gr??"–")+"°, encoders "+SC.mark.eL+" / "+SC.mark.eR+" ("+SC.mark.time+"). Now turn or push the robot by hand, then capture.";
});
action("sc-capture",async()=>{
  const measured={};
  for(const r of SC_ROWS){
    if(r.line){if($("sc-line-on").checked)measured.line=[...Array(8)].map((_,i)=>$("sc-line"+i).checked);continue;}
    const v=$("sc-"+r.id).value;if(v!=="")measured[r.id]=r.colour?v:Number(v);
  }
  const tol={};for(const k of ["tof","sonar","heading","pose","battery"])tol[k]=scNum("sc-tol-"+k);
  $("sc-status").textContent="Capturing…";
  const res=await api("/api/live/check/capture",{measured,tol,label:$("sc-label").value,
    true_pose:{x:scNum("sc-x"),y:scNum("sc-y"),h:scNum("sc-h")}});
  const R=res.reported_median;
  if(R.tcs!==undefined)SC.col={tcs:R.tcs,tcsRGB:(R.tcsRGB||[]).map(v=>Math.round(v)),cam:R.cam,camRGB:(R.camRGB||[]).map(v=>Math.round(v)),line:R.line,lineW:R.lineW,lineB:R.lineB};
  const cell=v=>v===null||v===undefined?"":v==="not reported by this firmware"?NA:esc(typeof v==="object"?JSON.stringify(v):v);
  $("sc-result").innerHTML="<h3>Result "+esc(res.name)+"</h3><div class='table-wrap'><table class='sc-table'><thead><tr><th>Reading</th><th>Measured</th><th>Robot (median)</th><th>Diff</th><th>±</th><th></th></tr></thead><tbody>"+
    res.rows.map(r=>"<tr title='"+esc(r.note)+"'><td>"+esc(r.name)+(r.unit?" ("+esc(r.unit)+")":"")+"</td><td>"+cell(r.measured)+"</td><td>"+cell(r.reported)+"</td><td>"+cell(r.diff)+"</td><td>"+cell(r.tol)+
      "</td><td class='"+(r.result==="PASS"?"pass":r.result==="FAIL"?"fail":"")+"'>"+(r.result||"")+"</td></tr>").join("")+
    "</tbody></table></div><p class='muted small'>Saved: "+esc(res.file)+"</p><label>Paste into the hw test log<textarea id='sc-summary' readonly></textarea></label>";
  $("sc-summary").value=res.summary;
  scNow();
});
action("ep-save",async()=>{
  if(!LV.replay)return;
  const r=await api("/api/live/endpose",{name:LV.replay.name,x:scNum("ep-x"),y:scNum("ep-y"),h:scNum("ep-h"),note:$("ep-note").value});
  LV.replay.end_pose_check=r;$("ep-out").textContent=r.summary;
});
$("coords-arena").checked=$("coords-live").checked=COORDS.on;
$("coords-arena").onchange=$("coords-live").onchange=e=>coordToggle(e.target.checked);

const entry = {"/arena":"arena","/live":"live","/calibration":"calibration","/competition":"competition","/usb":"usb"}[location.pathname];
const replayId = new URLSearchParams(location.search).get("run");
if (entry === "arena" && replayId) {
  openArenaRun(replayId).catch(error=>{view("arena");showNotice(error.message,true);});
} else {
  view(entry || "practice");
}
