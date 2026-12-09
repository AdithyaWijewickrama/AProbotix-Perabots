"""
sil_drift.py - where did the brain's position go wrong? Reads a SIL pose trace (sil_runs/<tag>.csv from mega_sil)
and the brain log (<tag>.log), and lists every second in which the error between the brain's pose and the true
(Webots) pose grew by more than 2 cm, with the log lines of that second.

  python simulation/tools/sil_drift.py <tag> [<tag> ...]
"""
import csv
import math
import os
import re
import sys

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'controllers', 'mega_sil', 'sil_runs')


def main():
    for tag in sys.argv[1:]:
        rows = list(csv.DictReader(open(os.path.join(RUNS, tag + '.csv'))))
        logl = []
        for l in open(os.path.join(RUNS, tag + '.log'), errors='replace'):
            m = re.match(r'\[\s*([\d.]+)\]\s*(.*)', l)
            if m:
                logl.append((float(m.group(1)), m.group(2).rstrip()))
        print('=== %s: %d samples, final err %.3f m, max err %.3f m' % (
            tag, len(rows), float(rows[-1]['err_m']), max(float(r['err_m']) for r in rows)))
        prev = None
        for r in rows:
            bt, e = float(r['brain_t']), float(r['err_m'])
            if prev is None or bt - prev[0] >= 1.0:
                if prev is not None and e - prev[1] > 0.02:
                    print('  t %6.1f-%6.1f  err %.3f -> %.3f   brain (%.3f, %.3f) true (%.3f, %.3f) heading %s/%s' % (
                        prev[0], bt, prev[1], e, float(r['brain_x']), float(r['brain_y']), float(r['true_x']),
                        float(r['true_y']), r['brain_yaw_deg'], r['true_yaw_deg']))
                    for t, s in logl:
                        if prev[0] - 0.3 <= t <= bt and 'data age' not in s:
                            print('        [%6.2f] %s' % (t, s[:150]))
                prev = (bt, e)


if __name__ == '__main__':
    main()
