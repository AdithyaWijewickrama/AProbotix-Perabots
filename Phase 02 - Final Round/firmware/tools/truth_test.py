#!/usr/bin/env python3
"""Ground-truth test of the real robot (brain web build v4.6s+, PC on the same Wi-Fi).

One move per call, so the user can measure between moves:
    python truth_test.py status                    # pose, encoders, gyro, battery, sensors
    python truth_test.py drive 500                 # straight 500 mm (- = back), odometry only
    python truth_test.py turn 90                   # spin on the spot (-180..180)
    python truth_test.py wheels 0.20 0.20 3000     # wheel speed test L R m/s for ms (WHEELS IN THE AIR)
    python truth_test.py watch 60                  # still robot: gyro drift / encoder counts over N s
Each move prints the firmware's own numbers (encoder distance per wheel, odometry, Mega gyro, brain heading) and
appends them to the CSV (--csv), with an empty column for the tape measurement."""
import argparse
import csv
import json
import math
import os
import time
import urllib.request

IP = '192.168.1.24'


def get(path, ip):
    return urllib.request.urlopen('http://%s%s' % (ip, path), timeout=5).read().decode('utf-8', 'replace')


def st(ip):
    return json.loads(get('/api/s', ip), strict=False)


def wait_idle(ip, t0, timeout=60):
    time.sleep(0.6)
    while time.time() - t0 < timeout:
        s = st(ip)
        if not s['running']:
            return s
        time.sleep(0.3)
    raise SystemExit('robot still busy after %d s' % timeout)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('cmd')
    a.add_argument('args', nargs='*')
    a.add_argument('--ip', default=IP)
    a.add_argument('--csv', default='')
    a.add_argument('--label', default='')
    o = a.parse_args()
    s0 = st(o.ip)
    cpr = s0.get('cpr', 613.0)
    mpt = 2 * math.pi * 0.0215 / cpr * 1000          # mm per tick (R_WHEEL 0.0215)
    if o.cmd == 'status':
        print(json.dumps({k: s0[k] for k in s0 if k not in ('rays', 'path', 'log')}))
        return
    t0 = time.time()
    if o.cmd == 'drive':
        print(get('/api/drive?mm=%d' % int(o.args[0]), o.ip))
    elif o.cmd == 'turn':
        print(get('/api/turn?d=%d' % int(o.args[0]), o.ip))
    elif o.cmd == 'wheels':
        print(get('/api/wheels?l=%s&r=%s&ms=%s' % tuple(o.args[:3]), o.ip))
    elif o.cmd == 'watch':
        time.sleep(float(o.args[0]))
    else:
        raise SystemExit('unknown command')
    s1 = wait_idle(o.ip, t0)
    dl, dr = s1['eL'] - s0['eL'], s1['eR'] - s0['eR']
    h0 = math.radians(s0['h'])
    dx, dy = s1['x'] - s0['x'], s1['y'] - s0['y']
    fwd = (dx * math.cos(h0) + dy * math.sin(h0)) * 1000
    side = (-dx * math.sin(h0) + dy * math.cos(h0)) * 1000
    dh = (s1['h'] - s0['h'] + 180) % 360 - 180
    dg = s1['gr'] - s0['gr']
    r = dict(t=time.strftime('%H:%M:%S'), cmd=o.cmd, arg=' '.join(o.args), label=o.label, ticksL=dl, ticksR=dr,
             mmL=round(dl * mpt, 1), mmR=round(dr * mpt, 1), odom_fwd_mm=round(fwd, 1), odom_side_mm=round(side, 1),
             brain_dh_deg=round(dh, 2), mega_gyro_deg=round(dg, 2), vbat=s1['vbat'], secs=round(time.time() - t0, 1))
    for k, v in r.items():
        print('%-14s %s' % (k, v))
    new = [l for l in s1['log'] if l not in s0['log']]
    for l in new[-6:]:
        print('  log:', l)
    if o.csv:
        ex = os.path.exists(o.csv)
        with open(o.csv, 'a', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(r) + ['tape'])
            if not ex:
                w.writeheader()
            w.writerow(r)


if __name__ == '__main__':
    main()
