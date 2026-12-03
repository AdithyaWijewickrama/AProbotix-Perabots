"""
claw_check.py - clearance sweep of the v4.3 acrylic claw + lift against the robot parts it lives next to.
Every part is a prism: (name, shapely polygon in x-y, z0, z1); vertical acrylic plates are sliced into 1 mm columns.
Prints every overlap > 0.05 mm^2 / 0.05 mm and the smallest gaps. Run: python claw_check.py
"""
from shapely.geometry import Point, box as sbox
import claw_geometry as G
import claw_acrylic as A

R = 75.0


def circle(x, y, r):
    return Point(x, y).buffer(r, 48)


def robot_fixed():
    """Robot parts near the claw (guardianbot_geometry.py, simulation/make_guardianbot.py, acrylic_v4.5/make_full_acrylic.py)."""
    out = []
    base = circle(0, 0, R).difference(sbox(-80, -31, -8, 31))
    for (x, y) in G.RODS:                                            # v4.3 holes in the base deck
        base = base.difference(circle(x, y, G.ROD_D / 2 + 0.05))
    for (x0, x1) in G.HOLDER_TABS_X:
        base = base.difference(sbox(x0 - 0.1, G.HOLDER_Y[0] - 0.1, x1 + 0.1, G.HOLDER_Y[1] + 0.1))
    out.append(("base deck", base, 12.5, 15.5))
    out.append(("PCB deck (+3 mm solder/wire allowance)", circle(0, 0, 72), 67.0, 71.6))
    for s in (1, -1):
        sy = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
        y0, y1 = sy(53, 71); out.append(("wheel %+d" % s, sbox(-21.5, y0, 21.5, y1), 0, 43))
        y0, y1 = sy(22.0, 51.0); out.append(("N20 motor+encoder %+d" % s, sbox(-6.5, y0, 6.5, y1), 15.0, 28.0))
        y0, y1 = sy(36.0, 46.0); out.append(("N20 clamp %+d" % s, sbox(-15, y0, 15, y1), 15.5, 28.0))
        for x in (-11.0, 11.0):
            out.append(("N20 clamp screw head %+d" % s, circle(x, s * 41.0, 2.5), 28.0, 30.0))
        out.append(("standoff rear %+d" % s, circle(-30, s * 55, 3.5), 15.5, 70))
        out.append(("standoff front %+d" % s, circle(60, s * 30, 3.5), 15.5, 70))
        y0, y1 = sy(55.0, 66.0)
        for x in (30, -36):
            out.append(("side ToF post x%d %+d" % (x, s), sbox(x - 6.5, y0, x + 6.5, y1), 15.5, 53))
    out.append(("ballast bay (v4.5: 3S is on the tray)", sbox(21, -36, 55, 36), 15.5, 23.5))
    out.append(("buck LM2596 (5 V)", sbox(25.5, 0.5, 46.5, 43.5), 46.0, 60.0))
    out.append(("buck HW-319 (5.5 V)", sbox(25.5, -43.5, 46.5, -0.5), 46.0, 60.0))
    return out


# ---------------------------------------------------------------- claw parts
def jaw_parts(side, a_deg, h):
    """Jaw at angle a (deg, + = open) and lift h: acrylic arm + fin, and the rubber pad."""
    out = []
    for p in A.parts():
        if p.group == "jaw_" + side:
            out += A.to_prisms(p, h, a_deg)
    s = 1 if side == "left" else -1
    y0, y1 = (G.FIN_IN, G.FIN_IN + G.PAD_T) if s > 0 else (-G.FIN_IN - G.PAD_T, -G.FIN_IN)
    from shapely import affinity
    pad = affinity.rotate(sbox(G.PAD_X[0], y0, G.PAD_X[1], y1), -s * a_deg, origin=G.PIVOTS[side])
    out.append(("%s jaw pad" % side, pad, G.FIN_Z[0] + 2 + h, G.FIN_Z[1] - 2 + h))
    return [("%s %s" % (side, n) if not n.startswith(side) else n, g, z0, z1) for (n, g, z0, z1) in out]


def carrier_parts(h):
    out = []
    for p in A.parts():
        if p.group == "carrier":
            out += A.to_prisms(p, h)
    hx = G.STANDOFF_HEX / 2 / 0.866
    for (x, y) in G.STANDOFFS:
        out.append(("carrier standoff", circle(x, y, hx), G.LOWER_PLATE_Z[1] + h, G.PLATE_Z0 + h))
    rx, ry = G.PIVOTS["right"]
    out.append(("right-jaw pivot standoff", circle(rx, ry, hx), G.PLATE_Z0 + G.PLATE_T + h, G.GEAR_Z0 + h))
    cx, cy, cz = G.GRIP_CASE_X, G.GRIP_CASE_Y, G.GRIP_CASE_Z
    out.append(("grip SG90 case", sbox(cx[0], cy[0], cx[1], cy[1]), cz[0] + h, cz[1] + h))
    tl = (G.SG90_TAB_L - G.SG90_L) / 2
    out.append(("grip SG90 front tab", sbox(cx[1], cy[0], cx[1] + tl, cy[1]), G.PLATE_Z0 - G.SG90_TAB_T + h, G.PLATE_Z0 + h))
    out.append(("grip SG90 front tab nut", circle(G.GRIP_TAB_HOLE[0], G.GRIP_TAB_HOLE[1], 2.3), G.PLATE_Z0 + G.PLATE_T + h,
                G.PLATE_Z0 + G.PLATE_T + 1.6 + h))
    return out


def lift_fixed_parts(theta):
    out = []
    for p in A.parts():
        if p.group == "fixed":
            out += A.to_prisms(p)
    for i, (x, y) in enumerate(G.RODS):
        out.append(("rod %d" % i, circle(x, y, G.ROD_D / 2), G.ROD_Z[0], G.ROD_Z[1]))
    cx, cy, cz = G.LIFT_CASE_X, G.LIFT_CASE_Y, G.LIFT_CASE_Z
    out.append(("lift SG90 case", sbox(cx[0], cy[0], cx[1], cy[1]), cz[0], cz[1]))
    tl = (G.SG90_TAB_L - G.SG90_L) / 2
    out.append(("lift SG90 tabs", sbox(cx[0], G.LIFT_TAB_Y - G.SG90_TAB_T, cx[1], G.LIFT_TAB_Y), cz[0] - tl, cz[1] + tl))
    # horn (x-z plane, ~6 mm wide arm + 7 mm hub): sampled along its length as small prisms
    px, pz = G.pin_xz(theta)
    sx, sz = G.LIFT_SHAFT
    for i in range(7):
        f = i / 6.0
        x, z = sx + (px - sx) * f, sz + (pz - sz) * f
        w = 3.5 if i == 0 else 3.0
        out.append(("lift horn", sbox(x - w, G.LIFT_HORN_Y[0], x + w, G.LIFT_HORN_Y[1]), z - w, z + w))
    out.append(("lift pin", sbox(px - G.LIFT_PIN_D / 2, G.LIFT_PIN_Y[0], px + G.LIFT_PIN_D / 2, G.LIFT_PIN_Y[1]),
                pz - G.LIFT_PIN_D / 2, pz + G.LIFT_PIN_D / 2))
    return out


def piece(h):
    return [("50 mm piece", sbox(G.PIECE_X[0], -G.PIECE / 2, G.PIECE_X[1], G.PIECE / 2), h, G.PIECE + h)]


def overlap(a, b):
    zo = min(a[3], b[3]) - max(a[2], b[2])
    if zo <= 0.05:
        return 0.0, zo
    return a[1].intersection(b[1]).area, zo


# parts that are meant to touch / pass through each other
JOINTS = [("rod", "stop_ring"), ("rod", "bridge"), ("rod", "base deck"), ("lift_holder", "lift_bridge"),
          ("lift_holder", "base deck"), ("lift SG90 tabs", "lift SG90 case"), ("lift SG90 tabs", "lift_holder"),
          ("lift_stop_ring", "base deck")]


def is_joint(a, b):
    return any((x in a and y in b) or (x in b and y in a) for x, y in JOINTS)


def check(verbose=True):
    problems = set()
    gaps = {}
    for h in (0.0, 5.0, 10.0, G.LIFT):
        theta = G.theta_for_lift(h)
        for a in (-G.JAW_SQUEEZE_DEG, 0.0, G.JAW_OPEN_DEG / 2, G.JAW_OPEN_DEG):
            if a == G.JAW_OPEN_DEG and h > 0:
                continue   # v4.6: fully open only with the lift down (firmware: liftSet(down) before gripSet(open)); lifted
                           # 10 mm, the right jaw opened the full 15 deg would touch the lift horn (0.4 mm2)
            jl, jr = jaw_parts("left", a, h), jaw_parts("right", a, h)
            moving = jl + jr + carrier_parts(h)
            fixed = robot_fixed() + lift_fixed_parts(theta)
            pairs = [(m, f) for m in moving for f in fixed]
            if a >= 0:
                pairs += [(m, p) for m in moving for p in piece(h)]
            pairs += [(x, y) for x in jl for y in jr]          # the gears roll on each other (1:1, mirror)
            pairs += [(x, y) for x in jl + jr for y in carrier_parts(h)]
            for m, f in pairs:
                ar, zo = overlap(m, f)
                if ar > 0.05:
                    problems.add((m[0], f[0], h, a, round(ar, 2), round(zo, 2)))
                elif zo > 0.05:
                    d = m[1].distance(f[1])
                    k = (m[0], f[0])
                    gaps[k] = min(gaps.get(k, 99), d)
    # lift horn + pin sweep, against the carrier/jaws (except the ledge it pushes) and every fixed part
    newf = [p for p in lift_fixed_parts(G.LIFT_THETA) if p[0] not in ("lift horn", "lift pin")]
    for t in list(range(-55, 50, 5)) + [G.LIFT_THETA]:
        h = max(0.0, G.lift_for_theta(t))
        hp = [p for p in lift_fixed_parts(t) if p[0] in ("lift horn", "lift pin")]
        # rule (firmware + guide): the jaws are only opened with the lift fully down (horn at its bottom end)
        jaw = G.JAW_OPEN_DEG if t <= -40 else -G.JAW_SQUEEZE_DEG
        for a in hp:
            for f in carrier_parts(h) + jaw_parts("right", jaw, h) + robot_fixed() + newf:
                if "ledge" in f[0] or (a[0] == "lift horn" and f[0] == "lift SG90 case"):
                    continue
                ar, zo = overlap(a, f)
                if ar > 0.05:
                    problems.add((a[0], f[0], "theta %d" % t, "", round(ar, 2), round(zo, 2)))
    # new fixed parts against the robot and each other
    for i, a in enumerate(newf):
        for f in robot_fixed() + newf[i + 1:]:
            if a[0] == f[0] or is_joint(a[0], f[0]):
                continue
            ar, zo = overlap(a, f)
            if ar > 0.05:
                problems.add((a[0], f[0], "fixed", "", round(ar, 2), round(zo, 2)))
    if verbose:
        print("lift %.1f mm, horn theta +-%.1f deg, ledge underside z %.1f (down)" % (G.LIFT, G.LIFT_THETA, G.LEDGE_Z0))
        print("arm (gear) layers z %.1f..%.1f down, %.1f..%.1f up (limit %.0f)" % (G.GEAR_Z0, G.GEAR_Z1, G.GEAR_Z0 + G.LIFT,
                                                                                   G.GEAR_Z1 + G.LIFT, G.CLEAR_UNDER_DECK))
        print("\nCOLLISIONS:" if problems else "\nno collisions")
        for p in sorted(problems, key=str)[:60]:
            print("  ", p)
        print("\nsmallest gaps < 1 mm:")
        for k, d in sorted(gaps.items(), key=lambda kv: kv[1]):
            if 0.0 < d < 1.0:
                print("   %5.2f mm  %s  <->  %s" % (d, k[0], k[1]))
    return problems


if __name__ == "__main__":
    check()
