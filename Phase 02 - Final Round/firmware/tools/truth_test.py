#!/usr/bin/env python3
"""Ground-truth tests of the real robot (brain web build v4.6s+, PC on the same Wi-Fi). Every test is saved in
docs/ground_truth/results.json (shown on the website page ground_truth.html); the measured ("real") values are
added afterwards with `real`. Only real measurements go in.

    python truth_test.py status
    python truth_test.py bat 11.12                 # multimeter volts vs the robot's reading
    python truth_test.py tof 20 [--only "ToF F"]   # target at 20 cm from the sensor faces, 10 readings each
    python truth_test.py enc0                      # start of a hand-turn encoder count ...
    python truth_test.py enc1 5                    # ... end: the wheels were turned 5 turns
    python truth_test.py gyro0 / gyro1             # hand turn of the robot (Mega gyro), real angle with `real`
    python truth_test.py drift 60                  # robot still for 60 s
    python truth_test.py move d500                 # drive +500 mm (d-500 = back), t90 = spin +90 (CCW), w0.2 = wheel
    python truth_test.py move d500,t90,d500,t90    #   test 3 s at 0.2 m/s (WHEELS IN THE AIR); a list = one test
    python truth_test.py real <n> f=498 s=-12 a=88.5   # measured values for test n (n = number printed; -1 = last)
Keys for `real`: f = distance along the start heading (mm), s = sideways (mm, + = left), a = angle (deg, + = CCW),
v = volts, n = wheel turns."""
import argparse
import json
import math
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(HERE, '..', '..', 'docs', 'ground_truth', 'results.json'))
MARK = os.path.join(HERE, '.truth_mark.json')       # start snapshot of enc0 / gyro0 (not in git)
NAMES = ['sonar F', 'ToF F', 'ToF FL', 'ToF FR', 'ToF LF', 'ToF LR', 'ToF RF', 'ToF RR', 'ToF B']
IP = '192.168.1.24'


def st():
    for k in range(4):                        # Wi-Fi drops the odd request: retry
        try:
            return json.loads(urllib.request.urlopen('http://%s/api/s' % IP, timeout=5).read().decode('utf-8', 'replace'), strict=False)
        except Exception:
            if k == 3:
                raise
            time.sleep(0.3)


def call(path):
    return urllib.request.urlopen('http://%s%s' % (IP, path), timeout=5).read().decode()


def load():
    return json.load(open(RES, encoding='utf-8'))


def save(d):
    json.dump(d, open(RES, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def add(t):
    d = load()
    t.setdefault('date', time.strftime('%Y-%m-%d'))
    t['id'] = time.strftime('%Y-%m-%d %H:%M:%S ') + t['name']
    t.setdefault('notes', '')
    d['tests'].append(t)
    save(d)
    n = len(d['tests']) - 1
    print('saved as test %d: %s' % (n, t['name']))
    for m in t['m']:
        print('   %-26s firmware %9.2f %-7s real %s' % (m['name'], m['fw'], m.get('unit', ''), m.get('real')))


def snap(s):
    return dict(t=time.time(), eL=s['eL'], eR=s['eR'], gr=s['gr'], h=s['h'], x=s['x'], y=s['y'])


def rel(a, b, s):
    mpt = 2 * math.pi * s['rw'] / s['cpr'] * 1000
    h = math.radians(a['h'])
    dx, dy = (b['x'] - a['x']) * 1000, (b['y'] - a['y']) * 1000
    return dict(fwd=dx * math.cos(h) + dy * math.sin(h), left=-dx * math.sin(h) + dy * math.cos(h),
                L=(b['eL'] - a['eL']) * mpt, R=(b['eR'] - a['eR']) * mpt, gyro=b['gr'] - a['gr'],
                brain=(b['h'] - a['h'] + 540) % 360 - 180,
                enc=((b['eR'] - a['eR']) - (b['eL'] - a['eL'])) * mpt / (2 * s['ht'] * 1000) * 57.2958)


COLS = ['t', 'fwd', 'left', 'L', 'R', 'gyro', 'enc', 'brain']


def row(a, b, s):
    r = rel(a, b, s)
    return [round(b['t'] - a['t'], 2)] + [round(r[k], 1) for k in COLS[1:]]


def record_until_idle(a, s0, rows, t_min=0.0, timeout=90):
    seen, t0 = False, time.time()
    while time.time() - t0 < timeout:
        time.sleep(0.5)                       # slow polling: page requests can stall the 20 ms loop
        try:
            s = st()
        except Exception:
            continue
        rows.append(row(a, snap(s), s0))
        if s['running']:
            seen = True
        elif (seen or time.time() - t0 > 2.5) and time.time() - t0 > t_min:
            return s
    raise SystemExit('robot still busy after %d s' % timeout)


def main():
    global IP
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd')
    ap.add_argument('args', nargs='*')
    ap.add_argument('--ip', default=IP)
    ap.add_argument('--only', default='')
    ap.add_argument('--notes', default='')
    o = ap.parse_args()
    IP = o.ip
    c, A = o.cmd, o.args
    if c == 'real':
        d = load()
        t = d['tests'][int(A[0])]
        for kv in A[1:]:
            k, v = kv.split('=')
            v = float(v)
            for m in t['m']:
                if m.get('key') == k and m.get('fixed') is None:
                    m['real'] = v
            if k in ('f', 's'):
                t.setdefault('real_end', {})['fwd' if k == 'f' else 'left'] = v
        if o.notes:
            t['notes'] = (t.get('notes', '') + ' ' + o.notes).strip()
        save(d)
        for m in t['m']:
            r = m.get('real')
            e = '' if r in (None, 0) else '  %+.1f %%' % (100 * (m['fw'] - r) / abs(r))
            print('   %-26s firmware %9.2f  real %s  diff %s%s' % (m['name'], m['fw'], r, '' if r is None else round(m['fw'] - r, 2), e))
        return
    s = st()
    if not s['link']:
        raise SystemExit('Mega link LOST - check the Mega power / link')
    if c == 'status':
        print({k: s[k] for k in s if k not in ('rays', 'path', 'log')})
        return
    if c == 'bat':
        v = [st()['vbat'] / 1000 for _ in range(5)]
        add(dict(group='battery', name='battery', notes=o.notes,
                 m=[dict(name='battery', key='v', fw=round(sum(v) / 5, 3), real=float(A[0]), unit='V')]))
    elif c == 'tof':
        cm = float(A[0])
        acc = [[] for _ in NAMES]
        for _ in range(10):
            for i, x in enumerate(st()['d']):
                if x < 2400:
                    acc[i].append(x)
            time.sleep(0.25)
        m = []
        for i, n in enumerate(NAMES):
            if (not o.only or n in o.only.split(',')) and acc[i]:
                mu = sum(acc[i]) / len(acc[i])
                sd = math.sqrt(sum((x - mu) ** 2 for x in acc[i]) / len(acc[i]))
                m.append(dict(name=n, fw=round(mu, 1), sd=round(sd, 1), real=cm * 10, unit='mm'))
        add(dict(group='tof', name='range: target at %g cm' % cm, notes=o.notes, m=m))
    elif c in ('enc0', 'gyro0'):
        json.dump(snap(s), open(MARK, 'w'))
        print('start saved - now turn, then run %s1' % c[:-1])
    elif c == 'enc1':
        a, N = json.load(open(MARK)), float(A[0])
        dl, dr = s['eL'] - a['eL'], s['eR'] - a['eR']
        add(dict(group='enc', name='hand turns: %g' % N, notes=o.notes, m=[
            dict(name='left wheel turns', key='n', fw=round(dl / s['cpr'], 3), real=N, unit='turns'),
            dict(name='right wheel turns', key='n', fw=round(dr / s['cpr'], 3), real=N, unit='turns'),
            dict(name='left ticks per turn', fw=round(dl / N, 1), real=s['cpr'], fixed=1, unit='ticks'),
            dict(name='right ticks per turn', fw=round(dr / N, 1), real=s['cpr'], fixed=1, unit='ticks')]))
    elif c == 'gyro1':
        a = json.load(open(MARK))
        r = rel(a, snap(s), s)
        add(dict(group='gyro', name='hand turn', notes=o.notes, m=[
            dict(name='angle (Mega gyro)', key='a', fw=round(r['gyro'], 2), real=None, unit='deg'),
            dict(name='angle (brain heading)', key='a', fw=round(r['brain'], 2), real=None, unit='deg')]))
    elif c == 'drift':
        a, rows = snap(s), []
        t_end = time.time() + float(A[0])
        while time.time() < t_end:
            time.sleep(0.5)
            rows.append(row(a, snap(st()), s))
        r = rel(a, snap(st()), s)
        add(dict(group='gyro', name='still %g s' % float(A[0]), notes=o.notes, series=dict(cols=COLS, rows=rows), m=[
            dict(name='gyro drift', fw=round(r['gyro'] * 60 / float(A[0]), 3), real=0, fixed=1, unit='deg/min'),
            dict(name='encoder movement', fw=round(r['L'] + r['R'], 1), real=0, fixed=1, unit='mm')]))
    elif c == 'move':
        steps = A[0].split(',')
        a, rows = snap(s), [[0, 0, 0, 0, 0, 0, 0, 0]]
        for k in steps:
            if k[0] == 'd':
                call('/api/drive?mm=%d' % int(float(k[1:])))
            elif k[0] == 't':
                call('/api/turn?d=%d' % int(float(k[1:])))
            elif k[0] == 'w':
                call('/api/wheels?l=%s&r=%s&ms=3000' % (k[1:], k[1:]))
            s1 = record_until_idle(a, s, rows)
        time.sleep(0.4)
        s1 = st()
        rows.append(row(a, snap(s1), s))
        r = rel(a, snap(s1), s)
        logs = [l for l in s1['log'] if 'test drive' in l or l.split('] ')[-1].startswith('turn ') or 'wheel test' in l]
        if len(steps) == 1 and steps[0][0] == 'd':
            name, g = 'drive %s mm' % steps[0][1:], 'drive'
            m = [dict(name='distance (odometry)', key='f', fw=round(r['fwd'], 1), real=None, unit='mm'),
                 dict(name='distance left wheel', key='f', fw=round(r['L'], 1), real=None, unit='mm'),
                 dict(name='distance right wheel', key='f', fw=round(r['R'], 1), real=None, unit='mm'),
                 dict(name='sideways (+ left)', key='s', fw=round(r['left'], 1), real=None, unit='mm'),
                 dict(name='heading change (gyro)', key='a', fw=round(r['gyro'], 2), real=None, unit='deg')]
        elif len(steps) == 1 and steps[0][0] == 't':
            name, g = 'spin %s deg' % steps[0][1:], 'turn'
            m = [dict(name='angle (Mega gyro)', key='a', fw=round(r['gyro'], 2), real=None, unit='deg'),
                 dict(name='angle (brain heading)', key='a', fw=round(r['brain'], 2), real=None, unit='deg'),
                 dict(name='angle (encoders)', key='a', fw=round(r['enc'], 2), real=None, unit='deg'),
                 dict(name='centre moved (odometry)', fw=round(math.hypot(r['fwd'], r['left']), 1), real=0, fixed=1, unit='mm')]
        elif len(steps) == 1 and steps[0][0] == 'w':
            name, g = 'wheels %s m/s (in the air)' % steps[0][1:], 'motor'
            n = len(rows)
            i0 = int(n * 0.4)
            i1 = max(i0 + 1, n - 4)
            dt = (rows[i1][0] - rows[i0][0]) or 1
            v = float(steps[0][1:]) * 1000
            vl = (rows[i1][3] - rows[i0][3]) / dt
            vr = (rows[i1][4] - rows[i0][4]) / dt
            wl = [l for l in s1['log'] if 'wheel test' in l]      # the robot's own steady-part measurement wins
            if wl:
                import re
                vl, vr = [float(x) * 1000 for x in re.search(r'measured L ([\d.-]+) R ([\d.-]+)', wl[-1]).groups()]
            m = [dict(name='left speed', fw=round(vl, 1), real=v, fixed=1, unit='mm/s'),
                 dict(name='right speed', fw=round(vr, 1), real=v, fixed=1, unit='mm/s')]
        else:
            name, g = 'sequence ' + A[0], 'drive'
            m = [dict(name='end along start heading', key='f', fw=round(r['fwd'], 1), real=None, unit='mm'),
                 dict(name='end sideways (+ left)', key='s', fw=round(r['left'], 1), real=None, unit='mm'),
                 dict(name='total turn (Mega gyro)', key='a', fw=round(r['gyro'], 2), real=None, unit='deg')]
        add(dict(group=g, name=name, notes=o.notes, m=m, series=dict(cols=COLS, rows=rows), firmware_log=logs[-len(steps) * 2:]))
        for l in logs[-len(steps):]:
            print('  log:', l)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
