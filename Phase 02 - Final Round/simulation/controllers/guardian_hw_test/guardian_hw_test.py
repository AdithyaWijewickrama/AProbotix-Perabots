"""
guardian_hw_test.py - GuardianBot v4.3 claw + lift self-test (Webots controller, runs as a Supervisor).

World: worlds/guardian_hw_test.wbt (robot just in front of the blue collection cylinder, rear towards it).
For the blue cylinder, then the green cube (the robot is moved next to it):
  1. lift down, jaws open, reverse until the piece is against the stop fingers
  2. close the jaws, lift 15 mm           -> PASS if the piece is 13..17 mm off the floor
  3. drive 20 cm and turn 180 deg          -> PASS if it is still held and still lifted
  4. lift down, open, drive 10 cm away     -> PASS if the piece is back on the floor, upright, behind the robot
The supervisor reads the pieces' real positions; the robot itself only uses its own devices.
Same sequence as the bench test in docs/GuardianBot_v4.3_claw_guide.md.
"""
import math
import os
from controller import Supervisor

R_WHEEL, HALF_TRACK = 0.0215, 0.062
POCKET_OFF = 0.0385                       # piece centre behind the axle when it touches the stop fingers (v4.5d: claw 4 mm back)
GRIP_OPEN, GRIP_CLOSED = -0.262, 0.035    # jaw rad (left; the right jaw gets the negative)
LIFT_DOWN, LIFT_UP = 0.0, 0.015

robot = Supervisor()
TS = int(robot.getBasicTimeStep())
lm, rm = robot.getDevice("left_wheel_motor"), robot.getDevice("right_wheel_motor")
for m in (lm, rm):
    m.setPosition(float("inf"))
    m.setVelocity(0)
le, re_ = robot.getDevice("left_wheel_sensor"), robot.getDevice("right_wheel_sensor")
imu = robot.getDevice("imu")
grip_l, grip_r = robot.getDevice("grip_left"), robot.getDevice("grip_right")
grip_s = robot.getDevice("grip_left_sensor")
lift = robot.getDevice("claw_lift")
lift_s = robot.getDevice("claw_lift_sensor")
for d in (le, re_, imu, grip_s, lift_s):
    d.enable(TS)

me = robot.getSelf()
root = robot.getRoot().getField("children")
pieces = {}
for i in range(root.getCount()):
    n = root.getMFNode(i)
    f = n.getField("name")
    if f is not None and f.getSFString().startswith("collect_"):
        pieces[f.getSFString()] = n

results = []


def step(n=1):
    for _ in range(n):
        if robot.step(TS) == -1:
            raise SystemExit


def wait(sec):
    step(max(1, int(sec * 1000 / TS)))


def drive(dist, v=0.10):
    """Straight move on the encoders (dist > 0 forward)."""
    l0, r0 = le.getValue(), re_.getValue()
    w = math.copysign(v / R_WHEEL, dist)
    lm.setVelocity(w)
    rm.setVelocity(w)
    while abs((le.getValue() - l0 + re_.getValue() - r0) * 0.5 * R_WHEEL) < abs(dist):
        step()
    lm.setVelocity(0)
    rm.setVelocity(0)
    wait(0.3)


def yaw():
    return imu.getRollPitchYaw()[2]


DBG = os.environ.get("CLAW_DEBUG")
_jl = me.getFromProtoDef("CLAW_JAW_LEFT")
_jr = me.getFromProtoDef("CLAW_JAW_RIGHT")
_cur = [None]


def dbg(tag):
    if DBG and _cur[0] is not None:
        Rm = me.getOrientation()
        ja = lambda j: math.degrees(math.atan2(j.getOrientation()[3], j.getOrientation()[0]) - math.atan2(Rm[3], Rm[0]))
        print("   [%s] wz %.2f piece %s jawL %.2f jawR %.2f" % (tag, me.getVelocity()[5], ["%.1f" % v for v in piece_state(_cur[0])], ja(_jl), ja(_jr)))


def turn(angle):
    target = yaw() + angle
    k = 0
    while True:
        k += 1
        if k % 3 == 0:
            dbg("turn")
        e = (target - yaw() + math.pi) % (2 * math.pi) - math.pi
        if abs(e) < 0.01:
            break
        w = max(0.4, min(2.0, 3.0 * abs(e))) * (1 if e > 0 else -1)
        lm.setVelocity(-w * HALF_TRACK / R_WHEEL)
        rm.setVelocity(w * HALF_TRACK / R_WHEEL)
        step()
    lm.setVelocity(0)
    rm.setVelocity(0)
    wait(0.3)


def grip(pos, sec=0.5):
    grip_l.setPosition(pos)
    grip_r.setPosition(-pos)
    wait(sec)


def lift_to(h, sec=0.5):
    lift.setPosition(h)
    wait(sec)


def piece_state(node):
    """(height of its bottom above the floor mm, tilt deg, distance behind the robot axle mm, sideways mm)."""
    p = node.getPosition()
    R = node.getOrientation()
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, R[8]))))
    rp = me.getPosition()
    rR = me.getOrientation()
    dx, dy = p[0] - rp[0], p[1] - rp[1]
    fwd = dx * rR[0] + dy * rR[3]                 # robot x axis in the world
    side = dx * rR[1] + dy * rR[4]                # robot y axis
    return (p[2] - 0.025) * 1000.0, tilt, -fwd * 1000.0, side * 1000.0


def check(name, ok, detail):
    results.append((name, ok))
    print("  %-46s %s   %s" % (name, "PASS" if ok else "FAIL", detail))


def run(label, node):
    print("\n== %s ==" % label)
    _cur[0] = node
    lift_to(LIFT_DOWN, 0.3)
    grip(GRIP_OPEN)
    h, t, back, side = piece_state(node)
    drive(-(back - POCKET_OFF * 1000.0 + 1.0) / 1000.0, 0.05)        # reverse onto the piece (+1 mm push)
    h, t, back, side = piece_state(node)
    check("piece between the jaws, against the stops", abs(back - POCKET_OFF * 1000) < 4 and abs(side) < 4,
          "%.1f mm behind the axle, %.1f mm sideways" % (back, side))
    grip(GRIP_CLOSED, 0.6)
    check("jaws closed on the piece", grip_s.getValue() < GRIP_CLOSED - 0.005,
          "jaw at %.3f rad (commanded %.3f: stopped by the piece)" % (grip_s.getValue(), GRIP_CLOSED))
    lift_to(LIFT_UP, 0.8)
    h, t, back, side = piece_state(node)
    check("lifted 15 mm", 13.0 < h < 17.0 and t < 5, "bottom %.1f mm above the floor, tilt %.1f deg, lift sensor %.1f mm"
          % (h, t, lift_s.getValue() * 1000))
    drive(0.20, 0.16)                                  # away from the collection point (not into the arena wall)
    turn(math.pi)
    h, t, back, side = piece_state(node)
    check("still held after 20 cm at 0.16 m/s + 180 deg turn", 13.0 < h < 17.0 and abs(back - POCKET_OFF * 1000) < 5,
          "bottom %.1f mm, %.1f mm behind the axle, tilt %.1f deg" % (h, back, t))
    lift_to(LIFT_DOWN, 0.6)
    grip(GRIP_OPEN, 0.5)
    drive(0.10, 0.10)
    h, t, back, side = piece_state(node)
    check("set down and released", abs(h) < 1.5 and t < 3 and back > 100,
          "bottom %.1f mm, tilt %.1f deg, %.0f mm behind the axle" % (h, t, back))
    grip(GRIP_CLOSED, 0.3)


step(5)
MOVIE = os.environ.get("CLAW_MOVIE")               # headless video of the test (needs rendering on)
if MOVIE:
    robot.movieStartRecording(MOVIE, 960, 540, 0, 90, 1, False)
run("blue cylinder (collection point)", pieces["collect_blue_cyl"])
# second piece: put the robot 133 mm north of the green cube, facing north, so its rear pocket faces the cube
cube = pieces["collect_green_cube"]
p = cube.getPosition()
me.getField("translation").setSFVec3f([p[0], p[1] + 0.133, 0.0])
me.getField("rotation").setSFRotation([0, 0, 1, math.pi / 2])      # facing +y: the rear pocket faces the cube (-y)
me.resetPhysics()
wait(0.5)
run("green cube (collection point)", cube)

ok = all(r[1] for r in results)
print("\nCLAW SELF-TEST: %s (%d/%d checks passed)" % ("PASS" if ok else "FAIL", sum(r[1] for r in results), len(results)))
lm.setVelocity(0)
rm.setVelocity(0)
import os                                           # noqa: E402
if MOVIE:
    robot.movieStopRecording()
    while not robot.movieIsReady():
        step()
    print("movie ready:", robot.movieFailed() and "FAILED" or MOVIE)
if os.environ.get("CLAW_TEST_QUIT"):                # headless runs: close Webots with the result
    robot.simulationQuit(0 if ok else 1)
while robot.step(TS) != -1:
    pass
