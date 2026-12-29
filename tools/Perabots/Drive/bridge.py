"""Local drive bridge. Run using the PlatformIO Python environment."""
import asyncio as aio
import json, math, time, subprocess, webbrowser, sys
from pathlib import Path
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, PlainTextResponse
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocketDisconnect
import uvicorn

HOST = '127.0.0.1:8765'
URL = 'http://' + HOST
ESP = '192.168.1.34'
MAC = '94-a9-90-30-aa-d8'
BASE = Path(__file__).resolve().parent
clock = time.monotonic
busy = False

async def request(path, timeout):
    async with aio.timeout(timeout):
        reader, writer = await aio.open_connection(ESP, 80)
        try:
            writer.write(f'GET /api/{path} HTTP/1.1\r\nHost: {ESP}\r\nConnection: close\r\n\r\n'.encode())
            await writer.drain()
            headers = (await reader.readuntil(b'\r\n\r\n')).decode('latin1').splitlines()
            if headers[0].split()[1] != '200':
                raise ValueError('ESP HTTP error')
            length = int(next(h.split(':')[1] for h in headers if h.lower().startswith('content-length:')))
            if length<1 or length>16384: raise ValueError('Unexpected response')
            return await reader.readexactly(length)
        finally:
            writer.close()

def correct_device():
    out=subprocess.check_output(['arp.exe','-a',ESP],creationflags=subprocess.CREATE_NO_WINDOW,timeout=2)
    return MAC.encode() in out.lower()

def ramp(old, goal, dt):
    # Apply a common acceleration limit to both wheels. Never ramp a stop.
    if goal == (0,0): return goal
    change=max(abs(a-b) for a,b in zip(old,goal))
    k=min(1, 1400*max(.01,min(.08,dt))/max(change,1))
    return tuple(round(a+(b-a)*k) for a,b in zip(old,goal))

class Drive:
    def __init__(self, ws):
        self.ws=ws
        self.wake=aio.Event()
        self.goal=self.sent=(0,0)
        self.last=self.checked=self.verified=self.tx=0.
        self.armed=self.moving=self.stopping=False
        self.status={'ready':False,'reason':'Checking robot'}

    def halt(self, reason='', force=False):
        self.goal=(0,0)
        self.stopping |= self.moving or force
        self.wake.set()
        if reason:
            self.armed=False
            self.status.update(ready=False, reason=reason)
            self.checked=0

    async def receive(self):
        while True:
            m=await self.ws.receive_json()
            kind=m.get('type')
            if kind=='stop':
                self.halt(force=clock()-self.verified<15)
                continue
            if kind=='off':
                self.halt('Controls paused')
                continue
            if abs(time.time()*1000-m['at'])>150:
                self.halt('Stale input')
                continue
            if kind=='arm':
                if self.status['ready'] and clock()-self.checked<2 and not self.stopping:
                    self.armed=True
                    self.wake.set()
                continue
            if kind!='drive' or not self.armed or self.stopping: continue
            wheels=(m['l'],m['r'])
            if not all(type(v) is int and abs(v)<=360 for v in wheels):
                self.halt('Invalid speed')
                continue
            if wheels==(0,0):
                self.halt()
                continue
            now=clock()
            if not self.status['ready'] or now-self.checked>2 or (self.moving and now-self.last>.155):
                self.halt('Check connection')
                continue
            self.last=now
            if wheels!=self.goal:
                self.goal=wheels
                self.wake.set()

    async def brake(self):
        self.sent=(0,0)
        for _ in range(2):
            try:
                if (await request('stop',.20)).strip()==b'stopped':
                    self.stopping=self.moving=False
                    self.checked=0
                    return
            except Exception: pass
        self.stopping=self.moving=False
        self.halt('Stop unconfirmed')

    async def telemetry(self):
        t=clock()
        r=json.loads(await request('state', .14 if self.moving else .65))
        elapsed=round((clock()-t)*1000)
        if r['fw']!='test bench v4.6' or r['net']['ip']!=ESP: raise ValueError('Identity')
        if not self.verified or t-self.verified>10 and not self.moving:
            if not await aio.to_thread(correct_device):
                self.verified=0
                raise ValueError('Address changed')
        self.verified=clock()
        link=r['link']
        self.status.update(ms=elapsed,battery=round(r['vbat']/1000,2),fps=link['fps'],
                           camera=r['cam']['fps'],drops=r['resets']['drops'])
        if not link['ok'] or link['age']>160 or link['fps']<25:
            self.halt('Mega link unstable')
        elif elapsed>200:
            self.halt('Slow Wi-Fi')
        elif r['routine']['running'] or r['raw'] or (not self.moving and (r['cmd']['vl'] or r['cmd']['vr'])):
            self.halt('Other controls active')
        else:
            self.status.update(ready=True,reason='')
        self.checked=clock()

    async def publish(self):
        await self.ws.send_json(dict(self.status,armed=self.armed,left=self.sent[0],right=self.sent[1]))

    async def run(self):
        while True:
            self.wake.clear()
            now=clock()
            if self.goal!=(0,0) and now-self.last>.15: self.halt('Input paused')
            if self.stopping:
                await self.brake()
                await self.publish()
                continue
            delay=.8
            try:
                if self.goal!=(0,0):
                    if not self.armed or now-self.checked>2: self.halt('Check link');continue
                    if self.moving and now-self.tx>.21: self.halt('Slow response');continue
                    if self.moving and now-self.tx<.047:
                        delay=.047-(now-self.tx)
                    else:
                        wheels=ramp(self.sent,self.goal,now-self.tx if self.moving else .055)
                        self.moving=True
                        self.tx=now
                        result=await request(f'cmd?vl={wheels[0]}&vr={wheels[1]}',.175)
                        if result.strip()!=b'ok': raise ValueError('Command failed')
                        self.sent=wheels
                        self.status['ms']=round(1000*(clock()-now))
                        if not self.stopping and now-self.checked>.95 and clock()-now<.07:
                            await self.telemetry()
                        if self.stopping:continue
                        await self.publish()
                        delay=max(0,.065-(clock()-now))
                else:
                    if now-self.checked>.65:
                        await self.telemetry()
                    await self.publish()
            except (ValueError,KeyError,OSError,EOFError,StopIteration,RuntimeError):
                self.halt('Connection interrupted')
                if self.stopping:continue
                self.checked=0
                self.wake.clear()
                await self.publish()
            if self.stopping:continue
            if delay>0:
                try: await aio.wait_for(self.wake.wait(),delay)
                except TimeoutError: pass

async def socket(ws):
    global busy
    if ws.headers.get('host')!=HOST or ws.headers.get('origin')!=URL: return await ws.close()
    await ws.accept()
    if busy:
        await ws.send_json({'ready':False,'reason':'Another drive tab is open'})
        return await ws.close()
    busy=True
    d=Drive(ws)
    tasks=[aio.create_task(d.receive()),aio.create_task(d.run())]
    try:
        await aio.wait(tasks,return_when=aio.FIRST_COMPLETED)
    finally:
        for task in tasks: task.cancel()
        await aio.gather(*tasks,return_exceptions=True)
        try:
            if d.moving or d.stopping: await d.brake()
        finally: busy=False

async def home(req):
    if req.headers.get('host')!=HOST: return PlainTextResponse('Wrong host',400)
    return HTMLResponse((BASE/'drive.html').read_text('utf-8'),headers={
        'Cache-Control':'no-store','X-Frame-Options':'DENY',
        'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src ws://"+HOST+"; frame-ancestors 'none'"})

app=Starlette(routes=[Route('/',home),WebSocketRoute('/drive',socket)])
if __name__=='__main__':
    uvicorn.run(app,host='127.0.0.1',port=8765,log_config=None,access_log=False,ws='wsproto',proxy_headers=False)
