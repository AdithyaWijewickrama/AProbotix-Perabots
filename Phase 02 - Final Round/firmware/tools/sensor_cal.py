#!/usr/bin/env python3
"""Sensor range / noise check through the brain's web page (web builds, PC on the same Wi-Fi, robot standing still).

    python sensor_cal.py [--n 20] [--label "front 10 cm"] [--ip 192.168.1.24] [--csv docs/runs/sensor_cal.csv]

Reads /api/s n times (~0.25 s apart) and prints, per sensor, the mean, spread (sd), min and max in mm (2500 / 1200+
= no reading), plus the gyro rate (deg/s). Each call appends one row per sensor to the CSV with the label, so a
distance series (3, 5, 10 ... 120 cm) can be compared afterwards."""
import argparse
import json
import math
import os
import time
import urllib.request

NAMES = ['sonar F', 'ToF F', 'ToF FL', 'ToF FR', 'ToF LF', 'ToF LR', 'ToF RF', 'ToF RR', 'ToF B']   # /api/s "d" order


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--ip', default='192.168.1.24')
    a.add_argument('--n', type=int, default=20)
    a.add_argument('--label', default='')
    a.add_argument('--csv', default='')
    o = a.parse_args()
    rows, gz = [], []
    for _ in range(o.n):
        try:
            d = json.loads(urllib.request.urlopen('http://%s/api/s' % o.ip, timeout=4).read().decode('utf-8', 'replace'),
                           strict=False)
            rows.append(d['d'])
            gz.append(d['gz'])
        except Exception:
            pass
        time.sleep(0.25)
    if not rows:
        print('no answer from the robot')
        return
    out = []
    print('%-8s %7s %6s %6s %6s   (%d readings) %s' % ('sensor', 'mean', 'sd', 'min', 'max', len(rows), o.label))
    for i, n in enumerate(NAMES):
        v = [r[i] for r in rows]
        m = sum(v) / len(v)
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / len(v))
        print('%-8s %7.0f %6.1f %6.0f %6.0f' % (n, m, sd, min(v), max(v)))
        out.append('%s,%s,%.1f,%.1f,%.0f,%.0f' % (o.label, n, m, sd, min(v), max(v)))
    mg = sum(gz) / len(gz)
    print('gyro     %7.2f %6.2f %6.2f %6.2f deg/s' % (mg, math.sqrt(sum((x - mg) ** 2 for x in gz) / len(gz)), min(gz), max(gz)))
    out.append('%s,gyro,%.2f,%.2f,%.2f,%.2f' % (o.label, mg, math.sqrt(sum((x - mg) ** 2 for x in gz) / len(gz)), min(gz), max(gz)))
    if o.csv:
        new = not os.path.exists(o.csv)
        with open(o.csv, 'a') as f:
            if new:
                f.write('label,sensor,mean,sd,min,max\n')
            f.write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
