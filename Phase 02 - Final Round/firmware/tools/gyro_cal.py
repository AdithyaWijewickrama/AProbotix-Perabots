#!/usr/bin/env python3
"""Gyro check through the brain's web page (web builds, PC on the same Wi-Fi).

    python gyro_cal.py --secs 30 [--label still] [--ip 192.168.1.24]

Reads /api/s as fast as the Wi-Fi allows for --secs seconds. Prints the heading change (unwrapped, deg), the drift
rate (deg/min), the mean / noise / peak yaw rate (deg/s, gyro set to +-500 dps on the Mega) and how many readings.
Use it standing still (drift), while spinning the robot by hand (peak rate), and for a hand-turned 360 (scale)."""
import argparse
import json
import math
import time
import urllib.request


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--ip', default='192.168.1.24')
    a.add_argument('--secs', type=float, default=30)
    a.add_argument('--label', default='')
    o = a.parse_args()
    hs, gz, ts = [], [], []
    t0 = time.time()
    while time.time() - t0 < o.secs:
        try:
            d = json.loads(urllib.request.urlopen('http://%s/api/s' % o.ip, timeout=3).read().decode('utf-8', 'replace'),
                           strict=False)
            hs.append(d['h'])
            gz.append(d['gz'])
            ts.append(time.time() - t0)
        except Exception:
            pass
    if len(hs) < 2:
        print('no answer from the robot')
        return
    turn = 0.0
    for a1, a2 in zip(hs, hs[1:]):
        turn += (a2 - a1 + 180) % 360 - 180
    m = sum(gz) / len(gz)
    sd = math.sqrt(sum((x - m) ** 2 for x in gz) / len(gz))
    pk = max(gz, key=abs)
    print('%s: %d readings in %.1f s (one per %.2f s)' % (o.label, len(hs), ts[-1], ts[-1] / (len(hs) - 1)))
    print('heading change %+.1f deg (%+.2f deg/min)' % (turn, turn / ts[-1] * 60))
    print('yaw rate mean %+.2f, noise %.2f, peak %+.1f deg/s' % (m, sd, pk))


if __name__ == '__main__':
    main()
