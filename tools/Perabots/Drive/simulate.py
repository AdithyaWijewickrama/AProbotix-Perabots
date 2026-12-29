"""A test double with no connection to the ESP. Only listens on the local test port."""
import bridge as b
from urllib.parse import parse_qs
b.HOST="127.0.0.1:8766"
b.URL="http://"+b.HOST
b.ESP="simulation"
b.correct_device=lambda:True
moves=[]
async def fake(path,timeout):
    await b.aio.sleep(.018)
    if path=='state':
        return b.json.dumps(dict(fw='test bench v4.6',net=dict(ip='simulation'),link=dict(ok=True,age=6,fps=50),
          cam=dict(fps=0),vbat=11790,resets=dict(drops=0),raw=False,routine=dict(running=False),cmd=dict(vl=0,vr=0))).encode()
    if path=='stop':
        moves.append([b.clock(),0,0])
        return b'stopped'
    assert path.startswith('cmd?')
    q=parse_qs(path.partition('?')[2])
    moves.append([b.clock(),int(q['vl'][0]),int(q['vr'][0])])
    return b'ok'
b.request=fake
async def history(req):
    return b.PlainTextResponse(b.json.dumps(moves))
b.app.add_route('/history',history)
if __name__=='__main__':
    b.uvicorn.run(b.app,host='127.0.0.1',port=8766,ws='wsproto',access_log=False)
