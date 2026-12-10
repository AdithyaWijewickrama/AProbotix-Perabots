"""
sil_turns.py - how far does the centre move during turns on the spot? Brain (wheel odometry) vs true (Webots).
Finds every stretch of the SIL pose trace where the heading changes and the true centre moves little, and prints
the brain's and the true centre displacement.   python simulation/tools/sil_turns.py <tag> [...]
"""
import csv
import math
import os
import sys

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'controllers', 'mega_sil', 'sil_runs')


def main():
    for tag in sys.argv[1:]:
        r = list(csv.DictReader(open(os.path.join(RUNS, tag + '.csv'))))
        f = lambda i, k: float(r[i][k])
        i, n, sb, st, worst = 0, 0, 0.0, 0.0, 0.0
        while i < len(r) - 1:
            j = i
            while j + 1 < len(r) and abs((f(j + 1, 'true_yaw_deg') - f(j, 'true_yaw_deg') + 180) % 360 - 180) > 3:
                j += 1
            if j > i:
                dyaw = (f(j, 'true_yaw_deg') - f(i, 'true_yaw_deg') + 180) % 360 - 180
                db = math.hypot(f(j, 'brain_x') - f(i, 'brain_x'), f(j, 'brain_y') - f(i, 'brain_y'))
                dt = math.hypot(f(j, 'true_x') - f(i, 'true_x'), f(j, 'true_y') - f(i, 'true_y'))
                if abs(dyaw) > 20 and dt < 0.03:
                    n += 1
                    sb += db
                    st += dt
                    worst = max(worst, db - dt)
                    if db - dt > 0.015:
                        print('  %s t %.1f turn %+.0f deg: brain centre moved %.0f mm, true %.0f mm' % (
                            tag, f(i, 'brain_t'), dyaw, db * 1000, dt * 1000))
                i = j
            else:
                i += 1
        print('%s: %d turns on the spot, mean centre move brain %.1f mm / true %.1f mm, worst extra %.0f mm' % (
            tag, n, 1000 * sb / max(n, 1), 1000 * st / max(n, 1), 1000 * worst))


if __name__ == '__main__':
    main()
