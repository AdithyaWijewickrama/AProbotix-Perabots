// web_debug.h - GuardianBot v4.6 brain TEST build only (env esp32s3_brain_web, -DWEB_DEBUG): Wi-Fi + a web page that
// shows what the brain is doing in Section 1 - its map, planned path, sensor rays, pose and log - and lets you
// start Section 1, stop, and change the cruising speed. NOT FOR COMPETITION RUNS (rule 4.2: no Wi-Fi). The
// competition env esp32s3_brain does not include this file.
//
// Wi-Fi: the home network from wifi_secrets.h (page http://guardianbot-brain.local) and its own network
// "GuardianBot-brain", page http://192.168.4.1. The access point is available when home Wi-Fi is unavailable.
#pragma once
#ifdef WEB_DEBUG
#include <atomic>
#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoOTA.h>               // v4.6c: firmware upload over Wi-Fi (PlatformIO env esp32s3_brain_web_ota)
extern float GS_WHITE, GS_BLACK;             // v4.6x3: defined later in the sketch (line sensor readout in /api/col)
bool lineReading(float &m, int &nd);

static WebServer bweb(80);
static const int WLOG_N = 60;
static char wlog[WLOG_N][120];
static int wlogHead = 0, wlogCount = 0;
static uint32_t wlogSeq = 0;
// v4.6t (team 10 Dec): LIGHT web page during runs - the page and the logger read only new log lines (?since=seq),
// Use bounded paths and a map snapshot during runs. webPollMaxUs = slowest page request in this run (us).
static std::atomic<uint32_t> webPollMaxUs{0};
bool saveClues(int nb, int ng, int R, int L);       // defined in the sketch, Section 3
bool loadClues(int &nb, int &ng, int &R, int &L);
static std::atomic<bool> webServeRun{false}, webRunStop{false};
static std::atomic<int> webOwner{0};  // 0 free, 1 control task, 2 HTTP task
static bool webWorkerServing = false;
static bool webTaskReady = false;
static char webState[24] = "READY";

// v4.6s (run 6 crash): breadcrumbs that survive a crash / watchdog restart (RTC memory): the last log line and the
// lowest free loop-task stack and internal heap seen. Printed after start-up when the S3 did not start normally.
RTC_NOINIT_ATTR static uint32_t rtcCrumbMagic, rtcCrumbStk, rtcCrumbHeap, rtcCrumbBlk;
RTC_NOINIT_ATTR static char rtcCrumbLog[120];
void webLog(const char *s) {
  snprintf(wlog[wlogHead], sizeof(wlog[0]), "[%6.1f] %s", tSim, s);
  memcpy(rtcCrumbLog, wlog[wlogHead], sizeof(rtcCrumbLog)); rtcCrumbMagic = 0xC0DE4601;
  wlogHead = (wlogHead + 1) % WLOG_N;
  if (wlogCount < WLOG_N) wlogCount++;
  wlogSeq++;
}
void webSetState(const char *s) { strncpy(webState, s, sizeof(webState) - 1); }

static const char BRAIN_PAGE[] PROGMEM = R"HTML(<!DOCTYPE html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>GuardianBot brain - sections</title>
<style>
body{margin:0;font:14px system-ui,sans-serif;background:#16181c;color:#e8e8e8}
header{display:flex;gap:10px;align-items:center;padding:8px 12px;background:#1f2228;position:sticky;top:0;z-index:2;flex-wrap:wrap}
h1{font-size:16px;margin:0 8px 0 0}.pill{border:1px solid #555;border-radius:12px;padding:2px 9px;font-size:12px}
.ok{border-color:#2e9d57;color:#5fd38d}.bad{border-color:#c44;color:#f77}
button{font:inherit;padding:6px 12px;border-radius:6px;border:1px solid #555;background:#2a2e36;color:#eee;cursor:pointer}
button.pri{background:#2a78d6;border-color:#2a78d6}button.stop{background:#d33;border-color:#d33;font-weight:700;margin-left:auto}
nav{display:flex;gap:6px;padding:8px 12px}nav button.on{background:#2a78d6}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:10px;padding:0 12px 12px}
.card{background:#1f2228;border-radius:8px;padding:10px 12px}.card h3{margin:0 0 8px;font-size:13px;letter-spacing:.05em;color:#aab}
.kv{display:grid;grid-template-columns:auto 1fr;gap:3px 12px}.kv span:nth-child(odd){color:#99a}
.note{color:#99a;font-size:12px}.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0}
pre{background:#0e0f12;border-radius:6px;padding:6px;height:300px;overflow:auto;font-size:11.5px;margin:0;white-space:pre-wrap}
canvas{width:100%;background:#fafafa;border-radius:6px}
</style></head><body>
<header><h1>GuardianBot brain</h1><span class="pill" id="st">-</span><span class="pill" id="link">-</span>
<span class="pill" id="bat">-</span><button class="stop" id="stop">STOP</button></header>
<nav class="row"><a href="#map" style="color:#9cf">Obstacle map</a> &nbsp; <a href="#maze" style="color:#9cf">Maze</a> &nbsp; <span id="updated">Connecting</span></nav>
<div style="padding:0 12px 12px">G9 LIVE R4 &nbsp;·&nbsp; K1 full course &nbsp;·&nbsp; K2 fast &nbsp;·&nbsp; K3 white calibration &nbsp;·&nbsp; K4 STOP<br>
Hold together, then release &nbsp; 1+2 field &nbsp;·&nbsp; 2+3 maze &nbsp;·&nbsp; 1+3 board &nbsp;·&nbsp; 1+2+3 self-check</div>
<div class="grid">
 <div class="card" style="grid-column:1/-1"><h3>Section 1 map (top view, START bottom-right, exit top-left)</h3>
  <canvas id="map" width="1220" height="680"></canvas>
  <div class="note">Live occupancy and planned route. Sensor rays appear when idle.</div>
  <div class="note">Grey = arena walls (from the rulebook), orange = obstacles the robot has sensed, blue = its planned path,
   thin lines = the 8 ToF + sonar beams now (red end = a hit), green = exit gap. If orange appears where there is nothing,
   that sensor gives false readings; if a box never turns orange, its sensor does not see it (black boxes reflect little IR).</div></div>
 <div class="card" style="grid-column:1/-1"><h3>Section 2 maze (live, like the simulation)</h3>
  <canvas id="maze" width="1220" height="560"></canvas>
  <div class="note">Live during the run (1 update a second). Thick black = wall the robot is sure of, thin grey = open,
   dotted = not known yet. Dashed red = blocked during travel, wall unverified. Cell fill = tile it decided (blue / green / light = floor, white = not decided). Orange = its planned route,
   blue circle = the robot. Red square = END.</div></div>
 <div class="card" style="grid-column:1/-1;display:none"><h3>Camera (what the brain uses, 48 x 32)</h3><label><input type="checkbox" id="camon"> show (idle only: during a run the pictures ran the S3 out of memory)</label>
  <div class="row"><img id="camr" style="width:47%;image-rendering:pixelated;border-radius:6px"><img id="camc" style="width:47%;image-rendering:pixelated;border-radius:6px"></div>
  <div class="note">Left: the camera picture after white balance. Right: what the colour rule makes of each pixel
   (blue / green = tile, grey = floor, black = unsure). Every 2 s while the robot is idle and the box is ticked.</div></div>
 <div class="card"><h3>Run</h3>
  <div class="row"><button class="pri" id="go">Start run</button></div>
  <div class="row"><label><input type="checkbox" id="s1only"> web start only — stop after Section 1</label></div>
  <div class="row">Cruise speed <input type="range" id="vmax" min="0.10" max="0.45" step="0.01"><b id="vmaxv">-</b> m/s</div>
  <div class="row">Acceleration <input type="range" id="acc" min="0.20" max="2.50" step="0.05"><b id="accv">-</b> m/s&sup2;</div>
  <div class="row">Braking <input type="range" id="brk" min="0.30" max="4.00" step="0.05"><b id="brkv">-</b> m/s&sup2;</div>
  <div class="row">Turn spin-up <input type="range" id="tacc" min="1.0" max="12.0" step="0.5"><b id="taccv">-</b> rad/s&sup2;</div>
  <div class="row">Turn speed <input type="range" id="tw" min="0.50" max="2.50" step="0.05"><b id="twv">-</b> rad/s</div>
  <div class="row"><button id="mdef">Motion defaults</button></div>
  <div class="row"><label for="wallgain">Maze wall-steering gain</label> <input type="range" id="wallgain" min="3.0" max="6.0" step="0.1" disabled><b id="wallgainv">-</b></div>
  <div class="note" id="wallgainmsg" role="status">Adjust while idle. Saved on the robot.</div>
  <div class="row">Test turn on the spot <button class="tt" data-d="-90">-90&deg;</button><button class="tt" data-d="-45">-45&deg;</button>
   <button class="tt" data-d="45">+45&deg;</button><button class="tt" data-d="90">+90&deg;</button></div>
  <div class="row"><label><input type="checkbox" id="fresh"> use the newest Mega data (v4.6g turn fix; untick = old way, before/after test only)</label></div>
  <div class="note">Test turn: robot on the floor, not running a section. One line per turn goes to the Brain log:
   peak rate, degrees past the target, end error, how old the Mega data got, peak wheel PWM.</div>
  <div class="note">These four are saved on the robot and work at once, even during a run. Wheels slip when it starts:
   lower Acceleration. Slides when it stops: lower Braking. Slips when a turn starts: lower Turn spin-up.
   Overshoots or wobbles at the end of a turn: lower Turn speed.</div>
  <div class="note">Put the robot on START (its centre 12.5 cm from the right wall and 12.5 cm from the near wall, facing away from the near wall), then Start.
   Keep still 1.4 s while it zeroes the gyro. STOP brakes at once and restarts the brain (the map is cleared).</div>
  <div class="kv" id="run"></div></div>
 <div class="card"><h3>Sensors (mm)</h3><div class="kv" id="sens"></div></div>
 <div class="card"><h3>Brain log</h3><pre id="log"></pre></div>
</div>
<script>
"use strict";
const $=s=>document.querySelector(s);let lastCam=0,MZ=null,S=null,map=null,lastMap=0,seq=0,LOG=[],wasRun=false;
const api=u=>fetch(u,{cache:"no-store"});
$("#go").onclick=()=>api("api/start?s1only="+($("#s1only").checked?1:0));
$("#stop").onclick=()=>api("api/stop");
$("#vmax").oninput=()=>{$("#vmaxv").textContent=(+$("#vmax").value).toFixed(2);api("api/set?k=vmax&v="+$("#vmax").value)};
const MOT=[["acc",2],["brk",2],["tacc",1],["tw",2]];
for(const[k,n]of MOT){$("#"+k).oninput=()=>{$("#"+k+"v").textContent=(+$("#"+k).value).toFixed(n)};
 $("#"+k).onchange=()=>api("api/set?k="+k+"&v="+$("#"+k).value);}
const wallGain = $("#wallgain");
wallGain.oninput=()=>{$("#wallgainv").textContent=(+wallGain.value).toFixed(1)};
wallGain.onchange=async()=>{
  try {
    const response=await api("api/set?k=wallgain&v="+wallGain.value);
    $("#wallgainmsg").textContent=response.ok?"Saved on the robot.":await response.text();
  } catch(e) { $("#wallgainmsg").textContent="Could not save the gain."; }
};
$("#mdef").onclick=()=>api("api/set?k=mdef");
for(const b of document.querySelectorAll(".tt"))b.onclick=()=>api("api/turn?d="+b.dataset.d);
$("#fresh").onchange=()=>api("api/set?k=fresh&v="+($("#fresh").checked?1:0));
document.addEventListener("keydown",e=>{if(e.code==="Space"){e.preventDefault();api("api/stop")}});
const kv=r=>r.map(([k,v])=>`<span>${k}</span><span>${v}</span>`).join("");
async function poll(){
 try{
  S=await (await api("api/s?since="+seq)).json();
  if(S.seq<seq)LOG=[];LOG=LOG.concat(S.log).slice(-300);seq=S.seq;
  if(wasRun&&!S.running)lastMap=0;wasRun=S.running;
  if(wasRun && S.t<1.5)lastMap=0;
  const mz=await api("api/maze");if(!mz.ok)throw Error("maze");MZ=await mz.json();
  if(!map||Date.now()-lastMap>(S.running&&S.y<1.36?900:4000)){
   const resp=await api("api/map");if(!resp.ok)throw Error("map");
   const t=await resp.text(),[nx,ny,cells]=t.split(",");
   if(!cells||cells.length!==nx*ny)throw Error("grid");
   map=t;lastMap=Date.now();
  }
  $("#updated").textContent="Updated "+new Date().toLocaleTimeString();
  $("#go").disabled=S.running||!S.link;
  if(false&&$("#camon").checked&&Date.now()-lastCam>2000){lastCam=Date.now();const q="&t="+Date.now();$("#camr").src="api/cam.bmp?cls=0"+q;$("#camc").src="api/cam.bmp?cls=1"+q;}
  render();
 }catch(e){$("#st").textContent="NO CONNECTION";$("#st").className="pill bad"}
 setTimeout(poll,document.hidden?2500:700);
}
function render(){
 $("#st").textContent=S.state+(S.running?" "+S.t.toFixed(1)+" s":"");$("#st").className="pill "+(S.running?"ok":"");
 $("#link").textContent=S.link?"Mega link ok":"Mega link LOST";$("#link").className="pill "+(S.link?"ok":"bad");
 $("#bat").textContent="battery "+(S.vbat/1000).toFixed(2)+" V";$("#bat").className="pill "+(S.vbat>10200?"ok":"bad");
 for(const[k,n]of MOT)if(document.activeElement!==$("#"+k)&&S[k]!==undefined){$("#"+k).value=S[k];$("#"+k+"v").textContent=S[k].toFixed(n)}
 wallGain.disabled=S.running||S.wallgain===undefined;
 if(document.activeElement!==wallGain&&S.wallgain!==undefined){wallGain.value=S.wallgain;$("#wallgainv").textContent=S.wallgain.toFixed(1)}
 if(S.fresh!==undefined)$("#fresh").checked=S.fresh;
 if(document.activeElement!==$("#vmax")){$("#vmax").value=S.vmax;$("#vmaxv").textContent=S.vmax.toFixed(2)}
 $("#run").innerHTML=kv([["pose",`x ${(S.x*100).toFixed(1)} cm, y ${(S.y*100).toFixed(1)} cm, heading ${S.h.toFixed(1)}°`],
  ["legs / replans / no-path spins",`${S.legs} / ${S.replans} / ${S.spins}`],["path left",`${S.path.length} points`],["time",S.t.toFixed(1)+" s"],["slowest page request (run)",(S.wmax/1000).toFixed(1)+" ms"]]);
 const N=["sonar front","ToF front","ToF front-left","ToF front-right","ToF left-front","ToF left-rear","ToF right-front","ToF right-rear","ToF back"];
 $("#sens").innerHTML=kv(N.map((n,i)=>[n,S.d[i]>=2400?"-":Math.round(S.d[i])]).concat([["yaw rate",S.gz.toFixed(1)+" °/s"]]));
 $("#log").textContent=LOG.join("\n");$("#log").scrollTop=1e9;
 draw();drawMaze();
}
function drawMaze(){
 if(!MZ)return;const c=$("#maze"),g=c.getContext("2d"),W=c.width,H=c.height,CL=MZ.cell,K=Math.min((W-40)/(MZ.cols*CL),(H-40)/(MZ.rows*CL));
 const X=x=>20+(x-MZ.x0)*K,Y=y=>H-20-(y-MZ.y0)*K,cs=CL*K;
 g.fillStyle="#fafafa";g.fillRect(0,0,W,H);
 for(let r=0;r<MZ.rows;r++)for(let cc=0;cc<MZ.cols;cc++){const e=MZ.cells[r*MZ.cols+cc],v=e[0];
  g.fillStyle=v==="B"?"#2449d8":v==="G"?"#1a9a4a":v==="."?"#e6e2d6":"#ffffff";
  const x=X(MZ.x0+cc*CL),y=Y(MZ.y0+(r+1)*CL);g.fillRect(x+2,y+2,cs-4,cs-4);
  g.fillStyle="#999";g.font="13px system-ui";g.fillText("c"+(cc+1)+" r"+(r+1),x+6,y+16);
  if(cc===MZ.endc&&r===MZ.endr){g.strokeStyle="#d33";g.lineWidth=3;g.strokeRect(x+8,y+8,cs-16,cs-16)}
  // edges N E S W
  const P=[[x,y,x+cs,y],[x+cs,y,x+cs,y+cs],[x,y+cs,x+cs,y+cs],[x,y,x,y+cs]];
  for(let k=0;k<4;k++){const s=e[1+k],[a,b,cx,d]=P[k];g.beginPath();g.moveTo(a,b);g.lineTo(cx,d);
   if(s==="!"){g.setLineDash([10,4]);g.strokeStyle="#d33129";g.lineWidth=6}else if(s==="#"){g.setLineDash([]);g.strokeStyle="#111";g.lineWidth=6}else if(s==="o"){g.setLineDash([]);g.strokeStyle="#ccc";g.lineWidth=1}
   else{g.setLineDash([4,6]);g.strokeStyle="#bbb";g.lineWidth=1}g.stroke()}
  g.setLineDash([])}
 if(MZ.path.length){g.strokeStyle="#f08a24";g.lineWidth=4;g.beginPath();g.moveTo(X(S.x),Y(S.y));
  for(const[cc,r]of MZ.path)g.lineTo(X(MZ.x0+(cc+.5)*CL),Y(MZ.y0+(r+.5)*CL));g.stroke()}
 if(S){const a=S.h*Math.PI/180;g.fillStyle="rgba(42,120,214,.35)";g.strokeStyle="#123";g.lineWidth=2;
  g.beginPath();g.arc(X(S.x),Y(S.y),0.075*K,0,7);g.fill();g.stroke();
  g.beginPath();g.moveTo(X(S.x),Y(S.y));g.lineTo(X(S.x+.1*Math.cos(a)),Y(S.y+.1*Math.sin(a)));g.stroke()}
}
function draw(){
 const c=$("#map"),g=c.getContext("2d"),W=c.width,H=c.height,K=W/2.44,Y=y=>H-y*K,X=x=>x*K;
 g.fillStyle="#fafafa";g.fillRect(0,0,W,H);
 if(map){const [nx,ny,cells]=map.split(",");const cw=W/+nx;
  for(let j=0;j<+ny;j++)for(let i=0;i<+nx;i++){const v=cells.charCodeAt(j*nx+i)-48;if(!v)continue;
   g.fillStyle=v===1?"#9aa0a6":"#f08a24";g.fillRect(i*cw,H-(j+1)*cw,cw+.5,cw+.5)}}
 g.strokeStyle="#2e9d57";g.lineWidth=6;g.beginPath();g.moveTo(X(.054),Y(1.22));g.lineTo(X(.294),Y(1.22));g.stroke();
 g.lineWidth=1;for(const r of S.rays){g.strokeStyle="rgba(80,80,80,.5)";g.beginPath();g.moveTo(X(r[0]),Y(r[1]));g.lineTo(X(r[2]),Y(r[3]));g.stroke();
  if(r[4]){g.fillStyle="#e33";g.beginPath();g.arc(X(r[2]),Y(r[3]),4,0,7);g.fill()}}
 if(S.path.length){g.strokeStyle="#2a78d6";g.lineWidth=3;g.beginPath();g.moveTo(X(S.x),Y(S.y));for(const p of S.path)g.lineTo(X(p[0]),Y(p[1]));g.stroke()}
 const a=S.h*Math.PI/180;g.fillStyle="rgba(42,120,214,.25)";g.strokeStyle="#123";g.lineWidth=2;
 g.beginPath();g.arc(X(S.x),Y(S.y),0.075*K,0,7);g.fill();g.stroke();
 g.beginPath();g.moveTo(X(S.x),Y(S.y));g.lineTo(X(S.x+.1*Math.cos(a)),Y(S.y+.1*Math.sin(a)));g.stroke();
}
poll();
</script></body></html>)HTML";

String webStatusJson(uint32_t since) {
  String s;
  s.reserve(webRunning ? 1500 : 6000);
  char b[640];
  snprintf(b, sizeof(b), "{\"state\":\"%s\",\"running\":%s,\"t\":%.2f,\"x\":%.4f,\"y\":%.4f,\"h\":%.2f,\"gz\":%.2f,\"vbat\":%u,"
           "\"eL\":%ld,\"eR\":%ld,\"gr\":%.2f,\"cpr\":%.1f,\"rw\":%.4f,\"ht\":%.4f,\"link\":%s,\"vmax\":%.2f,\"acc\":%.2f,\"brk\":%.2f,\"tacc\":%.1f,\"tw\":%.2f,\"wallgain\":%.1f,\"fresh\":%s,\"legs\":%d,\"replans\":%d,\"spins\":%d,\"stk\":%u,\"heap\":%u,\"blk\":%u,\"seq\":%u,\"wmax\":%u,\"d\":[",
           webState, webRunning ? "true" : "false", tSim, px, py, yaw * 57.2958f, tele.gz * 57.2958f, tele.vbat_mv,
           (long)tele.encL, (long)tele.encR, tele.yaw * 57.2958f, ENC_CPR, R_WHEEL, HALF_TRACK,
           WEB_LINK_OK() ? "true" : "false", V_MAX, WHEEL_ACC, WHEEL_BRK, TURN_ACC, TURN_WCAP, mazeWallGain, teleFresh ? "true" : "false", webLegs, webReplans, webSpins,
           (unsigned)rtcCrumbStk, (unsigned)rtcCrumbHeap, (unsigned)rtcCrumbBlk, (unsigned)wlogSeq, (unsigned)webPollMaxUs.load());
  s += b;
  bool firstD = true;
  for (int n = 0; n < N_SENS; n++) { if (n == US_BACK) continue; snprintf(b, sizeof(b), "%s%.0f", firstD ? "" : ",", D[n] * 1000); s += b; firstD = false; }
  s += "],\"rays\":[";
  bool first = true;
  for (int n = 0; n < N_SENS; n++) {
    if (n == US_BACK || webRunning) continue;            // v4.6t: no rays during a run
    float ox, oy, a; ray(n, ox, oy, a);
    float d = fminf(D[n], SENS[n].sonar ? 1.0f : 1.2f);
    bool hit = D[n] < rngMax(n);
    snprintf(b, sizeof(b), "%s[%.3f,%.3f,%.3f,%.3f,%d]", first ? "" : ",", ox, oy, ox + d * cosf(a), oy + d * sinf(a), hit ? 1 : 0);
    s += b; first = false;
  }
  s += "],\"path\":[";
  const int limit = webRunning ? 20 : 60;
  int step = max(1,(apathN+limit-1)/limit);
  first = true;
  for (int k = 0; k < apathN; k += step) {
    snprintf(b, sizeof(b), "%s[%.3f,%.3f]", first ? "" : ",", cellX(apath[k]), cellY(apath[k]));
    s += b; first = false;
  }
  s += "],\"log\":[";
  if (since > wlogSeq) since = 0;                // the client saw a log from before a restart: send all
  bool firstL = true;
  for (int i = 0; i < wlogCount; i++) {
    if (wlogSeq - wlogCount + 1 + i <= since) continue;
    const char *l = wlog[(wlogHead - wlogCount + i + WLOG_N) % WLOG_N];
    s += firstL ? "\"" : ",\""; firstL = false;
    for (const char *p = l; *p; p++) { if (*p == '"' || *p == '\\') s += '\\'; s += (*p >= 32 ? *p : ' '); }
    s += "\"";
  }
  s += "]}";
  return s;
}
void webStatus() {
  uint32_t since = bweb.hasArg("since") ? (uint32_t)bweb.arg("since").toInt() : 0;
  bweb.send(200, "application/json", webStatusJson(since));
}
String webMapText() {
  String s;
  s.reserve(NX * NY + 20);
  char b[24];
  snprintf(b, sizeof(b), "%d,%d,", NX, NY);
  s += b;
  for (int k = 0; k < NX * NY; k++) s += (char)('0' + (wallCell[k] ? 1 : occ[k] ? 2 : 0));
  return s;
}
void webMap() { bweb.send(200, "text/plain", webMapText()); }

// v4.6f: join the home Wi-Fi if wifi_secrets.h (not in git, copy wifi_secrets.example.h) gives HOME_WIFI_SSID /
// HOME_WIFI_PASS; page at http://guardianbot-brain.local (or the IP in the log). No home Wi-Fi within 10 s ->
// its own network GuardianBot-brain, http://192.168.4.1, as before.
#if __has_include("wifi_secrets.h")
#include "wifi_secrets.h"
#endif
static bool webHomeWifi = false;
static bool webDirectWifi = false;
// v4.6f (9 Dec): two Section 1 runs ended in a "software" restart = a web STOP nobody pressed. Remember who sent it
// (survives the restart, RTC memory) and print it in the log after start-up.
RTC_NOINIT_ATTR static uint32_t rtcStopMagic;
RTC_NOINIT_ATTR static char rtcStopWho[96];
void webLogLastStop() {
  if (rtcStopMagic == 0x5709AB01) { rtcStopWho[sizeof(rtcStopWho) - 1] = 0; logf_("last restart: %s", rtcStopWho); }
  rtcStopMagic = 0;
  esp_reset_reason_t r = esp_reset_reason();
  if (rtcCrumbMagic == 0xC0DE4601 && r != ESP_RST_POWERON && r != ESP_RST_SW) {
    char last[120]; memcpy(last, rtcCrumbLog, sizeof(last)); last[sizeof(last) - 1] = 0;
    logf_("before the restart: lowest free stack %u B, heap %u B (largest block %u B); last log: %s",
          (unsigned)rtcCrumbStk, (unsigned)rtcCrumbHeap, (unsigned)rtcCrumbBlk, last);
  }
  rtcCrumbMagic = 0;
}

String webMazeJson() {
  String m; m.reserve(1300); char b[126];
  snprintf(b, sizeof(b), "{\"cols\":%d,\"rows\":%d,\"cell\":%.3f,\"x0\":%.3f,\"y0\":%.3f,\"endc\":%d,\"endr\":%d,\"cells\":[",
           COLS, ROWS, CELL, MX0, MY0, END_C, END_R);
  m += b;
  for (int r = 0; r < ROWS; r++) for (int c = 0; c < COLS; c++) {
    char e[6];
    e[0] = seen[c][r] == BLUE ? 'B' : seen[c][r] == GREEN ? 'G' : seen[c][r] == FLOOR ? '.' : '?';
    for (int h = 0; h < 4; h++) {
      e[1 + h] = edgeSymbol(c, r, h);
    }
    e[5] = 0;
    m += (r || c) ? ",\"" : "\""; m += e; m += "\"";
  }
  m += "],\"cm\":[";
  for (int r = 0; r < ROWS; r++) for (int c = 0; c < COLS; c++) {
    snprintf(b, sizeof(b), "%s[%d,%d,%d,%d]", (r || c) ? "," : "", camMean[c][r][0], camMean[c][r][1], camMean[c][r][2], camMean[c][r][3]);
    m += b;
  }
  m += "],\"path\":[";
  for (int i = 0; i < pathN && i < 40; i++) {
    snprintf(b, sizeof(b), "%s[%d,%d]", i ? "," : "", pathC[i], pathR[i]); m += b;
  }
  m += "]}";
  return m;
}

// The control task publishes snapshots while driving. HTTP never owns live
// motion state and never holds a lock needed by the control loop during I/O.
struct RunSnapshot {
  char status[2048], maze[2048];
  char map[NX * NY + 24];
  char log[WLOG_N][120];
  uint32_t seq;
  int head, count;
  uint16_t camera[CAM_W * CAM_H];
  CamGain gain;
};
static RunSnapshot *runSnapshots = nullptr;
static portMUX_TYPE webSnapshotMux = portMUX_INITIALIZER_UNLOCKED;
static int publishedSnapshot = 0, readingSnapshot = -1;

void publishRunSnapshot() {
  if (!runSnapshots) return;
  portENTER_CRITICAL(&webSnapshotMux);
  int index = 0;
  while (index == publishedSnapshot || index == readingSnapshot) ++index;
  portEXIT_CRITICAL(&webSnapshotMux);
  RunSnapshot &s = runSnapshots[index];
  snprintf(s.status, sizeof(s.status), "%s", webStatusJson(wlogSeq).c_str());
  s.seq = wlogSeq; s.head = wlogHead; s.count = wlogCount;
  memcpy(s.log, wlog, sizeof(wlog));
  int used = snprintf(s.map, sizeof(s.map), "%d,%d,", NX, NY);
  for (int k = 0; k < NX * NY; k++) s.map[used + k] = '0' + (wallCell[k] ? 1 : occ[k] ? 2 : 0);
  s.map[used + NX * NY] = 0;
  snprintf(s.maze, sizeof(s.maze), "%s", webMazeJson().c_str());
  memcpy(s.camera, camImg, sizeof(s.camera));
  s.gain = camGain;
  portENTER_CRITICAL(&webSnapshotMux);
  publishedSnapshot = index;
  portEXIT_CRITICAL(&webSnapshotMux);
}
RunSnapshot &takeRunSnapshot() {
  portENTER_CRITICAL(&webSnapshotMux);
  readingSnapshot = publishedSnapshot;
  portEXIT_CRITICAL(&webSnapshotMux);
  return runSnapshots[readingSnapshot];
}
void releaseRunSnapshot() {
  portENTER_CRITICAL(&webSnapshotMux);
  readingSnapshot = -1;
  portEXIT_CRITICAL(&webSnapshotMux);
}
void sendRunStatus() {
  RunSnapshot &s = takeRunSnapshot();
  uint32_t since = bweb.hasArg("since") ? (uint32_t)bweb.arg("since").toInt() : 0;
  if (since > s.seq) since = 0;
  // Keep the response buffer in PSRAM too. A new polling client may request the entire log.
  static char *status = (char *)heap_caps_malloc(2048 + WLOG_N * 244, MALLOC_CAP_SPIRAM);
  if (!status || strlen(s.status) < 2) {
    releaseRunSnapshot();
    bweb.send(503, "text/plain", "status unavailable");
    return;
  }
  strcpy(status, s.status);
  char *out = status + strlen(status) - 2;
  bool first = true;
  for (int i = 0; i < s.count; ++i) {
    if (s.seq - s.count + 1 + i <= since) continue;
    if (!first) *out++ = ',';
    first = false;
    *out++ = '"';
    for (const char *p = s.log[(s.head - s.count + i + WLOG_N) % WLOG_N]; *p; ++p) {
      if (*p == '"' || *p == '\\') *out++ = '\\';
      *out++ = *p >= 32 ? *p : ' ';
    }
    *out++ = '"';
  }
  *out++ = ']';
  *out++ = '}';
  releaseRunSnapshot();
  bweb.send_P(200, "application/json", status, out - status);
}
void sendRunMap() {
  const char *map = takeRunSnapshot().map;
  bweb.send_P(200, "text/plain", map, strlen(map));
  releaseRunSnapshot();
}
void sendRunMaze() {
  const char *maze = takeRunSnapshot().maze;
  bweb.send_P(200, "application/json", maze, strlen(maze));
  releaseRunSnapshot();
}
void requestRunStop() {
  webRunStop.store(true);
  bweb.send(200, "text/plain", "stopping");
}
void webRoute(const char *uri, void (*idle)(), void (*active)() = nullptr) {
  bweb.on(uri, [idle, active]() {
    if (!webWorkerServing) idle();
    else if (active) active();
    else bweb.send(409, "text/plain", "available when idle");
  });
}
void webTask(void *) {
  for (;;) {
    int free = 0;
    if (webServeRun.load() && webOwner.compare_exchange_strong(free, 2)) {
      if (webServeRun.load()) {
        webWorkerServing = true;
        uint32_t started = micros();
        bweb.handleClient();
        uint32_t elapsed = micros() - started, peak = webPollMaxUs.load();
        if (elapsed > peak) webPollMaxUs.compare_exchange_strong(peak, elapsed);
        webWorkerServing = false;
      }
      webOwner.store(0);
    }
    vTaskDelay(1);
  }
}

void webBegin() {
#ifdef HOME_WIFI_SSID
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("guardianbot-brain");
  WiFi.begin(HOME_WIFI_SSID, HOME_WIFI_PASS);
  show("WIFI joining", HOME_WIFI_SSID);
  for (uint32_t t0 = millis(); WiFi.status() != WL_CONNECTED && millis() - t0 < 10000;) {
    out.vL = out.vR = 0; out.ctl = 0; sendCommand(); delay(20);   // keep the Mega link alive (it brakes on link loss)
  }
  webHomeWifi = WiFi.status() == WL_CONNECTED;
  if (webHomeWifi) {
    WiFi.setSleep(false);                       // faster page / log updates
    show("WIFI home", WiFi.localIP().toString().c_str());
  } else {
    WiFi.disconnect(true);
    logf_("home Wi-Fi %s not found in 10 s - using its own network GuardianBot-brain", HOME_WIFI_SSID);
  }
#endif
  if (!webHomeWifi) {
    WiFi.mode(WIFI_AP);
    webDirectWifi = WiFi.softAP("GuardianBot-brain", "aprobotix26");
    WiFi.setSleep(false);
  }
  auto home = []() { bweb.send_P(200, "text/html", BRAIN_PAGE); };
  webRoute("/", home, home);
  // v4.6x4: camera live view for calibration. /cam = page; /api/cam.bmp = the 48x32 brain picture (white-balanced),
  // ?cls=1 = what classify() makes of each pixel (blue / green / grey = floor / black = junk); /api/tilt?up=<rad above
  // the maze view> moves the tilt servo (only while idle).
  webRoute("/cam", []() {
    bweb.send(200, "text/html", F("<!doctype html><meta name=viewport content='width=device-width'><title>cam</title>"
      "<style>canvas,img{width:96vw;max-width:480px;image-rendering:pixelated;border:1px solid #888;display:block;margin:4px 0}"
      "body{font-family:sans-serif}</style><b>Camera 160x120 (live, idle only)</b> <span id=i></span><canvas id=f width=480 height=360></canvas>"
      "<b>Brain grid 48x32, classified</b> (blue/green = tile, grey = floor, black = junk)<img id=b>"
      "<div>Tilt above maze view: <input type=range id=t min=0 max=0.5 step=0.02 value=0><b id=tv>0</b> rad</div><pre id=c></pre>"
      "<fieldset><legend>Camera settings (live, lost on restart; tell Claude the best values)</legend>"
      "<label><input type=checkbox id=awb checked> auto white balance</label> <label><input type=checkbox id=agc checked> auto gain</label> "
      "<label><input type=checkbox id=aec checked> auto exposure</label><br>"
      "Saturation x<input type=range id=sat min=0.5 max=3 step=0.1 value=1><b id=satv>1.0</b> &nbsp;"
      "<label><input type=checkbox id=uva checked> auto UV saturation</label><br>"
      "Brightness <input type=range id=bri min=-100 max=100 step=5 value=0><b id=briv>0</b> &nbsp;"
      "Contrast <input type=range id=con min=16 max=160 step=4 value=64><b id=conv>64</b><br>"
      "Exposure (auto off) <input type=range id=exp min=1 max=255 step=1 value=60><b id=expv>60</b> &nbsp;"
      "Gain (auto off) <input type=range id=gai min=0 max=255 step=1 value=16><b id=gaiv>16</b>"
      "<div>Settings now: <code id=cs></code></div></fieldset>"
      "<p>Click the 160x120 picture: colour of a 5x5 patch there -> <b id=pk>-</b></p><script>"
      "const M=[0xB3,0xB3,0x00,0x3D,0xA7,0xE4];function W(r,v){return fetch('/api/camreg?r='+r+'&v='+v)}"
      "function cam(){const S=+sat.value,c8=0xE0|(agc.checked?4:0)|(awb.checked?2:0)|(aec.checked?1:0);"
      "const m=M.map(x=>Math.min(255,Math.round(x*S)));satv.textContent=S.toFixed(1);briv.textContent=bri.value;conv.textContent=con.value;"
      "expv.textContent=exp.value;gaiv.textContent=gai.value;const b=+bri.value,bv=b<0?(0x80|-b):b;"
      "let q=[[0x13,c8],[0x3D,uva.checked?0x40:0x00],[0x55,bv],[0x56,+con.value]];m.forEach((x,i)=>q.push([0x4F+i,x]));"
      "if(!aec.checked)q.push([0x10,+exp.value]);if(!agc.checked)q.push([0x00,+gai.value]);"
      "cs.textContent=q.map(([r,v])=>'0x'+r.toString(16)+'=0x'+v.toString(16)).join(' ');"
      "q.reduce((p,[r,v])=>p.then(()=>W(r,v)),Promise.resolve())}"
      "[awb,agc,aec,uva].forEach(e=>e.onchange=cam);[sat,bri,con,exp,gai].forEach(e=>e.onchange=cam);"
      "f.onclick=ev=>{const R=f.getBoundingClientRect(),x=Math.round((ev.clientX-R.left)/R.width*f.width),y=Math.round((ev.clientY-R.top)/R.height*f.height);"
      "const d=f.getContext('2d').getImageData(Math.max(0,x-7),Math.max(0,y-7),15,15).data;let r=0,g=0,b=0,n=0;"
      "for(let i=0;i<d.length;i+=4){r+=d[i];g+=d[i+1];b+=d[i+2];n++}r/=n;g/=n;b/=n;const mx=Math.max(r,g,b),mn=Math.min(r,g,b),dl=mx-mn;"
      "let h=0;if(dl){h=mx==r?((g-b)/dl)%6:mx==g?(b-r)/dl+2:(r-g)/dl+4;h=Math.round((h*60+360)%360)}"
      "pk.textContent='RGB '+[r,g,b].map(Math.round).join('/')+'  hue '+h+'  sat '+(mx?Math.round(dl/mx*100):0)+'%  value '+Math.round(mx/2.55)+'%'};"
      "function rgb(v){return[((v>>11)&31)*255/31,((v>>5)&63)*255/63,(v&31)*255/31]}"
      "function read(url){return fetch(url,{cache:'no-store',signal:AbortSignal.timeout(3500)})}"
      "async function loop(){if(document.hidden){setTimeout(loop,1000);return}"
      "try{const r=await read('/api/frame');if(r.status===409){i.textContent='Paused during run';c.textContent='';return}"
      "if(!r.ok)throw new Error('Frame HTTP '+r.status);const d=new DataView(await r.arrayBuffer());"
      "const W=d.getUint16(0,true),H=d.getUint16(2,true);if(W*H===0)throw new Error('Waiting for camera frame');"
      "if(d.byteLength!==4+W*H*2)throw new Error('Incomplete frame');"
      "const g=f.getContext('2d'),im=g.createImageData(W,H);"
      "for(let k=0;k<W*H;k++){const[x,y,z]=rgb(d.getUint16(4+2*k,true));im.data.set([x,y,z,255],k*4)}"
      "const t2=document.createElement('canvas');t2.width=W;t2.height=H;t2.getContext('2d').putImageData(im,0,0);"
      "g.imageSmoothingEnabled=false;g.drawImage(t2,0,0,f.width,f.height);i.textContent=W+'x'+H;"
      "const grid=await read('/api/cam.bmp?cls=1');if(grid.ok){const prev=b.src;b.src=URL.createObjectURL(await grid.blob());"
      "if(prev.startsWith('blob:'))URL.revokeObjectURL(prev)}"
      "const reading=await read('/api/col');if(!reading.ok)throw new Error('Readings HTTP '+reading.status);const j=await reading.json();"
      "c.textContent='Camera RGB '+j.camRGB.join(' / ')+'  '+j.cam+'\\nFloor RGB '+j.tcsRGB.join(' / ')+'  '+j.tcs"
      "+'\\nPixels '+JSON.stringify(j.camPix)+'  gain '+j.camGain.join(' / ')"
      "}catch(e){i.textContent=e.message;c.textContent='Waiting for fresh readings'}finally{setTimeout(loop,1000)}}loop();"
      "t.oninput=()=>{tv.textContent=t.value;fetch('/api/tilt?up='+t.value)}</script>"));
  });
  webRoute("/api/frame", []() {               // v4.6x4: test bench format: 4-byte w/h header + raw RGB565 (idle only)
    if (webRunning) { bweb.send(409, "text/plain", "running"); return; }
    camFullAskMs = millis();
    // in PSRAM: a 38 KB static buffer took the internal RAM Wi-Fi needs (v4.6x4 first upload never came back on Wi-Fi)
    static uint8_t *out = (uint8_t *)heap_caps_malloc(4 + 160 * 120 * 2, MALLOC_CAP_SPIRAM);
    if (!out) { bweb.send(500, "text/plain", "no psram"); return; }
    int w, h;
    portENTER_CRITICAL(&camMux);
    w = camFW; h = camFH;
    out[0] = w & 0xFF; out[1] = w >> 8; out[2] = h & 0xFF; out[3] = h >> 8;
    if (camFullBuf && w * h > 0) memcpy(out + 4, camFullBuf, w * h * 2);
    portEXIT_CRITICAL(&camMux);
    bweb.send_P(200, "application/octet-stream", (const char *)out, 4 + w * h * 2);
  });
  webRoute("/api/cam.bmp", []() {
    static uint8_t bmp[54 + CAM_W * CAM_H * 3];
    const uint32_t W = CAM_W, H = CAM_H, sz = sizeof(bmp);
    memset(bmp, 0, 54);
    bmp[0] = 'B'; bmp[1] = 'M'; memcpy(bmp + 2, &sz, 4); bmp[10] = 54; bmp[14] = 40;
    memcpy(bmp + 18, &W, 4); memcpy(bmp + 22, &H, 4); bmp[26] = 1; bmp[28] = 24;
    bool cls = bweb.arg("cls") == "1";
    for (int v = 0; v < CAM_H; v++) for (int u = 0; u < CAM_W; u++) {
      float r, g, b; camRGB(camImg[v * CAM_W + u], camGain, r, g, b);
      if (cls) {
        int k = classify(r, g, b);
        if (k == BLUE) { r = 0; g = 0; b = 255; } else if (k == GREEN) { r = 0; g = 200; b = 0; }
        else if (k == FLOOR) { r = g = b = 128; } else { r = g = b = 0; }
      }
      uint8_t *q = bmp + 54 + ((CAM_H - 1 - v) * CAM_W + u) * 3;   // BMP rows bottom-up, BGR
      q[0] = (uint8_t)constrain(b, 0, 255); q[1] = (uint8_t)constrain(g, 0, 255); q[2] = (uint8_t)constrain(r, 0, 255);
    }
    bweb.sendHeader("Cache-Control", "no-store");
    bweb.send_P(200, "image/bmp", (const char *)bmp, sizeof(bmp));
  });
  webRoute("/api/camreg", []() {              // v4.6x7: write one OV7670 register (live camera tuning; write-only bus)
    if (webRunning) { bweb.send(409, "text/plain", "running"); return; }
    sensor_t *sn = esp_camera_sensor_get();
    if (!sn) { bweb.send(500, "text/plain", "no camera"); return; }
    int r = strtol(bweb.arg("r").c_str(), nullptr, 0), v = strtol(bweb.arg("v").c_str(), nullptr, 0);
    if (r < 0 || r > 0xC9 || v < 0 || v > 255 || r == 0x12) { bweb.send(400, "text/plain", "bad"); return; }
    SCCB_Write(sn->slv_addr, (uint8_t)r, (uint8_t)v);
    logf_("camera reg 0x%02X = 0x%02X", r, v);
    bweb.send(200, "text/plain", "ok");
  });
  webRoute("/api/tilt", []() {
    if (webRunning) { bweb.send(409, "text/plain", "running"); return; }
    tiltSet(bweb.arg("up").toFloat()); bweb.send(200, "text/plain", "ok");
  });
  auto buildInfo = []() {
    char info[192];
    snprintf(info,sizeof(info),"{\"build\":\"G9-live-1230-r4\",\"S1_STUCK_CHECK\":%d,\"MAZE_UNREAD_RESCAN\":%d,\"liveMaps\":%s,\"floorOnly\":%s}",
             S1_STUCK_CHECK, MAZE_UNREAD_RESCAN, webTaskReady ? "true":"false",
             (!CAM_TILES && !MAZE_CAMERA_ONLY) ? "true":"false");
    bweb.send(200,"application/json",info);
  };
  webRoute("/api/build", buildInfo, buildInfo);
  webRoute("/api/s", webStatus, sendRunStatus);
  webRoute("/api/map", webMap, sendRunMap);
  auto camText = []() {               // v4.6x15: the 48 x 32 camera picture as text, for the terminal live view
    // one char per pixel: B / G = what classify() makes of it, else a brightness ramp " .:-=+*#%@" (dark -> bright).
    // Static buffer, sent without a String copy (the picture BMPs ran the S3 out of memory during runs).
    static char t[(CAM_W + 1) * CAM_H + 1];
    static const char RAMP[] = " .:-=+*#%@";
    const RunSnapshot *snap = webWorkerServing ? &takeRunSnapshot() : nullptr;
    int n = 0;
    for (int v = 0; v < CAM_H; v++) {
      for (int u = 0; u < CAM_W; u++) {
        float r, g, b; camRGB((snap ? snap->camera : camImg)[v * CAM_W + u], snap ? snap->gain : camGain, r, g, b);
        int k = classify(r, g, b);
        float m = fmaxf(r, fmaxf(g, b));
        t[n++] = k == BLUE ? 'B' : k == GREEN ? 'G' : RAMP[constrain((int)(m * 10 / 256), 0, 9)];
      }
      t[n++] = '\n';
    }
    t[n] = 0;
    if (snap) releaseRunSnapshot();
    bweb.sendHeader("Cache-Control", "no-store");
    bweb.send_P(200, "text/plain", t, n);
  };
  webRoute("/api/camtxt", camText, camText);
  auto camRaw = []() {               // v4.6x17: the 48 x 32 brain picture as raw RGB565 (3 KB) for the PC
    // live view (firmware/tools/cam_live.html). Static copy, sent without a String; the gains go in a header.
    static uint16_t t[CAM_W * CAM_H];
    const RunSnapshot *snap = webWorkerServing ? &takeRunSnapshot() : nullptr;
    memcpy(t, snap ? snap->camera : camImg, sizeof(t));
    CamGain gain = snap ? snap->gain : camGain;
    if (snap) releaseRunSnapshot();
    char gh[40];
    snprintf(gh, sizeof(gh), "%.3f,%.3f,%.3f,%d", gain.r, gain.g, gain.b, snap != nullptr);
    bweb.sendHeader("Access-Control-Allow-Origin", "*");
    bweb.sendHeader("Access-Control-Expose-Headers", "X-Cam");
    bweb.sendHeader("X-Cam", gh);
    bweb.sendHeader("Cache-Control", "no-store");
    bweb.send_P(200, "application/octet-stream", (const char *)t, sizeof(t));
  };
  webRoute("/api/camraw", camRaw, camRaw);
  webRoute("/api/maze", []() { bweb.send(200, "application/json", webMazeJson()); }, sendRunMaze);
  webRoute("/api/start", []() {
    if (bweb.hasArg("s1only")) webS1Only = bweb.arg("s1only").toInt() != 0;
    webStartReq = true; bweb.send(200, "text/plain", "ok");
  });
  webRoute("/api/col", []() {                  // v4.6x calibration check: floor TCS + camera (lower middle) colour now
    uint16_t c[4]; memcpy(c, (const void *)tele.tcsFloor, sizeof(c));
    float r, g, b; tcsRGB(c, whiteF, r, g, b);
    float cr = 0, cg = 0, cb = 0; int cn = 0;
    for (int v = CAM_H / 2; v < CAM_H; v++) for (int u = CAM_W / 4; u < 3 * CAM_W / 4; u++) {
      float pr, pg, pb; camRGB(camImg[v * CAM_W + u], camGain, pr, pg, pb); cr += pr; cg += pg; cb += pb; cn++;
    }
    if (cn) { cr /= cn; cg /= cn; cb /= cn; }
    int pc[4] = {0, 0, 0, 0};                 // whole picture: pixels per class (floor, blue, green, junk)
    for (int i = 0; i < CAM_W * CAM_H; i++) { float pr, pg, pb; camRGB(camImg[i], camGain, pr, pg, pb); int k = classify(pr, pg, pb); pc[k < 0 ? 3 : k]++; }
    const char *nm[] = {"floor", "BLUE", "GREEN"};
    int kt = classifyTcs(r, g, b), kc = classify(cr, cg, cb);
    char s[700];
    snprintf(s, sizeof(s), "{\"tcsRaw\":[%u,%u,%u,%u],\"tcsRGB\":[%.0f,%.0f,%.0f],\"tcs\":\"%s\",\"white\":[%.0f,%.0f,%.0f],"
             "\"camRGB\":[%.0f,%.0f,%.0f],\"cam\":\"%s\",\"camGain\":[%.2f,%.2f,%.2f],\"camPix\":{\"floor\":%d,\"blue\":%d,\"green\":%d,\"junk\":%d}}",
             c[0], c[1], c[2], c[3], r, g, b, kt < 0 ? "junk" : nm[kt], whiteF[0], whiteF[1], whiteF[2],
             cr, cg, cb, kc < 0 ? "junk" : nm[kc], camGain.r, camGain.g, camGain.b, pc[0], pc[1], pc[2], pc[3]);
    { int n = strlen(s) - 1;                  // v4.6x3: line sensors (white high, black low) + offset m (+ = left, mm)
      float m = 0; int nd = 0; bool on = lineReading(m, nd);
      n += snprintf(s + n, sizeof(s) - n, ",\"line\":[%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f],\"lineW\":%.0f,\"lineB\":%.0f,\"lineMmm\":%.1f,\"lineOn\":%d,\"lineN\":%d}",
                    GSV[0], GSV[1], GSV[2], GSV[3], GSV[4], GSV[5], GSV[6], GSV[7], GS_WHITE, GS_BLACK, on ? m * 1000 : 0.0f, on, nd); }
    bweb.send(200, "application/json", s);
  });
  // 30 Dec 2026: Section 3 practice. /api/clues shows the saved clues; ?b=1&g=4&r=3&l=2 saves new ones (idle only).
  // Same rule as the maze result (saveClues: all 1-9, all different). It never starts the robot: that is K1+K3.
  webRoute("/api/clues", []() {
    const bool any = bweb.hasArg("b") || bweb.hasArg("g") || bweb.hasArg("r") || bweb.hasArg("l");
    if (any) {
      const int b = bweb.arg("b").toInt(), g = bweb.arg("g").toInt(), r = bweb.arg("r").toInt(), l = bweb.arg("l").toInt();
      if (!saveClues(b, g, r, l)) { bweb.send(400, "text/plain", "Not saved: blue, green, right, left must be 1-9 and all different."); return; }
      logf_("practice clues set by hand: blue=%d green=%d right=%d left=%d", b, g, r, l);
    }
    int b = 0, g = 0, r = 0, l = 0;
    const bool ok = loadClues(b, g, r, l);
    char s[96];
    snprintf(s, sizeof(s), "{\"valid\":%s,\"blue\":%d,\"green\":%d,\"right\":%d,\"left\":%d}", ok ? "true" : "false", b, g, r, l);
    bweb.send(200, "application/json", s);
  });
  webRoute("/api/stop", []() {
    snprintf(rtcStopWho, sizeof(rtcStopWho), "web STOP from %s (%s) at %.1f s", bweb.client().remoteIP().toString().c_str(),
             bweb.header("User-Agent").substring(0, 48).c_str(), tSim);
    rtcStopMagic = 0x5709AB01;
    logf_("%s", rtcStopWho);
    webStopReq = true; bweb.send(200, "text/plain", "stopping");
  }, requestRunStop);
  webRoute("/api/turn", []() {                 // v4.6g test turn (only while idle)
    int d = constrain(bweb.arg("d").toInt(), -180, 180);
    if (!webRunning && d) webTurnReq = d;
    bweb.send(200, "text/plain", webRunning ? "busy" : "ok");
  });
  webRoute("/api/drive", []() {                // v4.6s truth test: straight drive, mm (- = back), only while idle
    int d = constrain(bweb.arg("mm").toInt(), -2000, 2000);
    if (!webRunning && d) webDriveReq = d;
    bweb.send(200, "text/plain", webRunning ? "busy" : "ok");
  });
  webRoute("/api/wheels", []() {               // v4.6s wheel speed test: l, r m/s, ms (WHEELS IN THE AIR)
    if (!webRunning) { webWheelL = constrain(bweb.arg("l").toFloat(), -0.5f, 0.5f); webWheelR = constrain(bweb.arg("r").toFloat(), -0.5f, 0.5f);
                       webWheelMs = constrain(bweb.arg("ms").toInt(), 200, 10000); }
    bweb.send(200, "text/plain", webRunning ? "busy" : "ok");
  });
  webRoute("/api/set", []() {
    String k = bweb.arg("k");
    if (k == "fresh") {
      teleFresh = bweb.arg("v").toInt() != 0;
      logf_("telemetry: %s", teleFresh ? "newest packet (v4.6g fix)" : "OLD way, one packet per step (before/after test only)");
    }
    if (k == "tofadd") {                      // v4.6k: add a correction (mm) to ToF offset i and save it ("tofo")
      int i = bweb.arg("i").toInt();
      if (i >= 0 && i < 8) {
        TOF_OFF_MM[i] = (int16_t)constrain(TOF_OFF_MM[i] + bweb.arg("v").toInt(), -150, 150);
        prefs.begin("gb", false); prefs.putBytes("tofo", TOF_OFF_MM, sizeof(TOF_OFF_MM)); prefs.end();
        logf_("ToF offsets saved: %d %d %d %d %d %d %d %d mm", TOF_OFF_MM[0], TOF_OFF_MM[1], TOF_OFF_MM[2], TOF_OFF_MM[3],
              TOF_OFF_MM[4], TOF_OFF_MM[5], TOF_OFF_MM[6], TOF_OFF_MM[7]);
      }
    }
    if (k == "vmax") V_MAX = constrain(bweb.arg("v").toFloat(), 0.10f, 0.45f);
    float v = bweb.arg("v").toFloat();
    if (k == "wallgain") {
      if (!(v >= MAZE_WALL_GAIN_MIN && v <= MAZE_WALL_GAIN_MAX)) {
        bweb.send(400, "text/plain", "Gain must be between 3.0 and 6.0.");
        return;
      }
      const float gain = roundf(v * 10.0f) / 10.0f;
      prefs.begin("gb", false);
      bool saved = prefs.putFloat("mazeWallGain", gain) == sizeof(gain);
      prefs.end();
      if (!saved) { bweb.send(500, "text/plain", "Could not save the gain."); return; }
      mazeWallGain = gain;
      logf_("Maze wall-steering gain saved: %.1f", mazeWallGain);
      bweb.send(200, "text/plain", "ok");
      return;
    }
    bool mot = true;
    if (k == "acc") setAccel(constrain(v, ACC_MIN, ACC_MAX));
    else if (k == "brk") setBrake(constrain(v, BRK_MIN, BRK_MAX));
    else if (k == "tacc") TURN_ACC = constrain(v, TACC_MIN, TACC_MAX);
    else if (k == "tw") TURN_WCAP = constrain(v, TW_MIN, TW_MAX);
    else if (k == "mdef") { setAccel(ACC_DEF); setBrake(BRK_DEF); TURN_ACC = TACC_DEF; TURN_WCAP = TW_DEF; }
    else mot = false;
    if (mot) {
      prefs.begin("gb", false);
      prefs.putFloat("acc", WHEEL_ACC); prefs.putFloat("brk", WHEEL_BRK);
      prefs.putFloat("tacc", TURN_ACC); prefs.putFloat("tw", TURN_WCAP);
      prefs.end();
      logf_("motion saved: acceleration %.2f, braking %.2f m/s^2, turn spin-up %.1f rad/s^2, turn speed %.2f rad/s",
            WHEEL_ACC, WHEEL_BRK, TURN_ACC, TURN_WCAP);
    }
    bweb.send(200, "text/plain", "ok");
  });
  static const char *hdrs[] = {"User-Agent"};
  bweb.collectHeaders(hdrs, 1);
  bweb.begin();
  runSnapshots = (RunSnapshot *)heap_caps_malloc(sizeof(RunSnapshot) * 3, MALLOC_CAP_SPIRAM);
  if (runSnapshots) {
    memset(runSnapshots, 0, sizeof(RunSnapshot) * 3);
    webTaskReady = xTaskCreatePinnedToCore(webTask, "http", 5120, nullptr, 1, nullptr, 0) == pdPASS;
  }
  if (!webTaskReady) logf_("HTTP during runs unavailable");
  ArduinoOTA.setHostname("guardianbot-brain");
  ArduinoOTA.setPassword("aprobotix26");
  ArduinoOTA.onStart([]() {                    // brake first: the upload stops the control loop for ~20 s
    out.vL = out.vR = 0; out.ctl = 0;
    for (int i = 0; i < 3; i++) { sendCommand(); delay(20); }
    show("OTA UPDATE", "do not switch off");
  });
  ArduinoOTA.begin();
  if (webHomeWifi)
    logf_("TEST BUILD: on home Wi-Fi, page http://%s or http://guardianbot-brain.local (not for competition)",
          WiFi.localIP().toString().c_str());
  if (webDirectWifi)
    logf_("TEST BUILD: direct Wi-Fi GuardianBot-brain, camera http://%s/cam", WiFi.softAPIP().toString().c_str());
  else
    logf_("TEST BUILD: direct Wi-Fi %s", webHomeWifi ? "off (on home Wi-Fi)" : "did not start");
}

// called every 20 ms control step and in the idle loop
void webPoll() {
  rtcCrumbStk = uxTaskGetStackHighWaterMark(NULL);                 // lowest free stack so far (bytes on the ESP32)
  rtcCrumbHeap = heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL);
  rtcCrumbBlk = heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL);
  if (webRunning && webTaskReady) {
    static uint32_t publishedAt = 0;
    uint32_t now = millis();
    if (!webServeRun.load() || now - publishedAt >= 650) {
      publishRunSnapshot();
      publishedAt = now;
      webServeRun.store(true);
    }
  } else {
    webServeRun.store(false);
    int free = 0;
    if (!webRunning && webOwner.compare_exchange_strong(free, 1)) {
      ArduinoOTA.handle();
      bweb.handleClient();
      webOwner.store(0);
    }
  }
  if (webRunStop.exchange(false)) {
    snprintf(rtcStopWho, sizeof(rtcStopWho), "web STOP during run at %.1f s", tSim);
    rtcStopMagic = 0x5709AB01;
    webStopReq = true;
  }
  if (webStopReq) {
    out.vL = out.vR = 0; out.ctl = 0;
    for (int i = 0; i < 5; i++) { sendCommand(); delay(20); }
    logf_("STOP from the web page - restarting the brain");
    delay(100);
    ESP.restart();
  }
}
#endif
