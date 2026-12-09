"""
sil_s1.py - Section 1 software-in-the-loop runs (9 Dec 2026 position-loss study).

Makes a copy of worlds/perabots_arena.wbt with the robot on the "mega_sil" controller (the real brain firmware,
firmware/sil/brain_sil[.exe]) and a chosen box layout, runs Webots headless until the brain says
"section 1 done", and prints one result line per run: time, legs, no-path spins, STUCK / exit-check events,
the brain's end pose and the true end pose (Webots supervisor).

  python simulation/tools/sil_s1.py normal pin_mid ...      (layout names: see LAYOUTS)
  python simulation/tools/sil_s1.py --list
  options: --tmax 400  --wslip 1.0  --keep (keep the generated world)  --suffix _x (added to the run tag)
           --robot    real robot motion (brain_sil_robot = build_sil.sh -DSIL_ROBOT; acc 0.35, spin-up 1.5, turn 0.6 rad/s)
           --asbuilt  Webots robot = the team's measured robot (protos/GuardianBotAsBuilt.proto, generated)
           --brain <exe in firmware/sil>   --motion acc=..,brk=..,tacc=..,tw=..

Outputs: simulation/controllers/mega_sil/sil_runs/<tag>.log (brain log) and <tag>.csv (pose trace, 4 per s).
The original perabots_arena.wbt is never changed.
"""
import os
import math
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
WORLDS = os.path.join(SIM, 'worlds')
RUNS = os.path.join(SIM, 'controllers', 'mega_sil', 'sil_runs')
WEBOTS = os.environ.get('WEBOTS_EXE') or (r'C:\Program Files\Webots\msys64\mingw64\bin\webots.exe' if os.name == 'nt'
                                          else 'webots')

# Box layouts. Each entry: list of (op, name_or_None, x, y[, sx, sy, h]): ('move', 'obstacle_17', x, y),
# ('add', None, x, y) a 10 cm box, ('del', 'obstacle_n', 0, 0), or ('low', None, x, y, sx, sy, h) a low block that
# is under every ToF beam (lowest beam 30 mm as built, 40 mm in the model) - "something low the ToFs miss".
SOUTH_WALL = [('add', None, 0.66, y) for y in (0.06, 0.16, 0.26, 0.36)]   # closes the south route (y < 0.4, x 0.66)
LAYOUTS = {
    'normal': [],
    # robot runs went through the middle (legs at (0.77, 0.82), (0.55, 0.75), (0.3-0.5, 0.8-1.0)): force that route
    'mid': SOUTH_WALL,
    # middle route with the boxes there 3-4 cm closer together (the robot brushes / gets pinned)
    'mid_tight': SOUTH_WALL + [('move', 'obstacle_39', 0.471, 0.935), ('move', 'obstacle_40', 0.366, 0.905),
                               ('move', 'obstacle_17', 0.478, 0.77)],
    # a low strip (25 mm high) across the last drive north at x 0.10-0.34, y 0.95: wheels slip, ToFs see nothing
    'low_exit': [('low', None, 0.22, 0.95, 0.26, 0.02, 0.025)],
    # the same strip on the left half only (x 0.06-0.20): there is a way past on the right
    'low_exit_left': [('low', None, 0.13, 0.95, 0.14, 0.02, 0.025)],
    'mid_low_exit': SOUTH_WALL + [('low', None, 0.22, 0.95, 0.26, 0.02, 0.025)],
    # a low strip in the middle passage (x 0.25-0.45 at y 1.00)
    'mid_low_mid': SOUTH_WALL + [('low', None, 0.35, 1.00, 0.20, 0.02, 0.025)],
}


def seeded17(seed=17):
    # 17 boxes of 10 cm, seeded spread (no team layout recorded): centres >= 0.12 m from the walls, >= 0.30 m apart
    # (>= 20 cm free between boxes; the robot is 17 cm wide), the START area (x > 2.0, y < 0.45) and the exit
    # approach (x < 0.45, y > 0.80) kept clear.
    import random
    r = random.Random(seed)
    out = []
    while len(out) < 17:
        x, y = r.uniform(0.12, 2.32), r.uniform(0.12, 1.10)
        if (x > 2.0 and y < 0.45) or (x < 0.45 and y > 0.80):
            continue
        if all(math.hypot(x - a, y - b) >= 0.30 for a, b in out):
            out.append((round(x, 3), round(y, 3)))
    return [('clear', None, 0, 0)] + [('add', None, x, y) for x, y in out]


LAYOUTS['seed17'] = seeded17()


def read_boxes():
    t = open(os.path.join(SIM, 'protos', 'Obstacles.proto')).read()
    out = []
    for m in re.finditer(r'translation ([\d.\-]+) ([\d.\-]+) ([\d.\-]+).*?name "(\w+)"', t, re.S):
        out.append([m.group(4), float(m.group(1)), float(m.group(2))])
    return out


def box_node(name, x, y, sx=0.1, sy=0.1, h=0.1):
    return ('Solid { translation %.4f %.4f %.4f children [ Shape { appearance PBRAppearance { baseColor 0.02 0.02 0.02 '
            'roughness 1 metalness 0 } geometry Box { size %.3f %.3f %.3f } } ] name "%s" boundingObject Box { size %.3f %.3f %.3f } }'
            % (x, y, h / 2, sx, sy, h, name, sx, sy, h))


# Robot as built (team's measurements, 9 Dec 2026, origin/fw/as-built-geometry hardware/as_built/README.md):
# (old text in GuardianBot.proto, new text). Sensor x/y/z in m (robot frame), wheel centres 64.5 mm, 917 g.
ASBUILT = [
    ('translation 0.06800 0.00000 0.05800\n      rotation 0 0 1 0.00000\n      name "tof_front"',
     'translation 0.07200 0.00000 0.04255\n      rotation 0 0 1 0.00000\n      name "tof_front"'),
    ('translation 0.05000 0.04600 0.05800', 'translation 0.05470 0.04900 0.03010'),
    ('translation 0.05000 -0.04600 0.05800', 'translation 0.05470 -0.04900 0.03010'),
    ('translation 0.03000 0.06200 0.04000', 'translation 0.04000 0.06160 0.03010'),
    ('translation -0.03800 0.06200 0.04000', 'translation -0.03800 0.06160 0.03010'),
    ('translation 0.03000 -0.06200 0.04000', 'translation 0.04000 -0.06160 0.03010'),
    ('translation -0.03800 -0.06200 0.04000', 'translation -0.03800 -0.06160 0.03010'),
    ('translation -0.06600 0.00000 0.08100', 'translation -0.07200 0.00000 0.08800'),
    ('anchor 0.00000 0.06200 0.02150', 'anchor 0.00000 0.06450 0.02150'),
    ('anchor 0.00000 -0.06200 0.02150', 'anchor 0.00000 -0.06450 0.02150'),
    ('translation 0.00000 0.06200 0.02150\n        rotation 1 0 0 1.5708', 'translation 0.00000 0.06450 0.02150\n        rotation 1 0 0 1.5708'),
    ('translation 0.00000 -0.06200 0.02150\n        rotation 1 0 0 1.5708', 'translation 0.00000 -0.06450 0.02150\n        rotation 1 0 0 1.5708'),
    ('      mass 0.696\n', '      mass 0.885\n'),      # 917 g with the two wheels and the claw parts
]


def asbuilt_proto():
    src = open(os.path.join(SIM, 'protos', 'GuardianBot.proto')).read().replace('\r\n', '\n')
    for a, b in ASBUILT:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    us = re.search(r'translation ([\d.\-]+) ([\d.\-]+) ([\d.\-]+)\n(\s*rotation[^\n]*\n)?\s*name "us_front"', src)
    src = src[:us.start(1)] + '0.06900' + src[us.end(1):us.start(3)] + '0.07270' + src[us.end(3):]   # sonar x 68.9, centre z 72.7
    # body radius 85 mm (measured; the brain's R_BODY) instead of the 75 mm base plate - the base plate is the only
    # collision shape of the body, so the model robot had 1 cm more room than the real one on every side
    i = src.index('boundingObject Group { children [ IndexedFaceSet')
    j = src.index('physics Physics {', i)
    body = re.sub(r'point \[([^\]]*)\]', lambda m: 'point [ ' + ', '.join(
        '%.5f %.5f %s' % (float(x) * 85 / 75, float(y) * 85 / 75, z) for x, y, z in (q.split() for q in m.group(1).split(','))) + ' ]',
        src[i:j])
    assert body.count('radius 0.0750') == 1
    src = src[:i] + body.replace('radius 0.0750', 'radius 0.0850') + src[j:]
    src = src.replace('PROTO GuardianBot [', 'PROTO GuardianBotAsBuilt [')
    path = os.path.join(SIM, 'protos', 'GuardianBotAsBuilt.proto')
    new = ('#VRML_SIM R2025a utf8\n# GENERATED by simulation/tools/sil_s1.py --asbuilt from GuardianBot.proto '
           '(robot as built, 9 Dec 2026). Do not edit.\n' + src.split('\n', 1)[1])
    if not os.path.exists(path) or open(path).read() != new:     # parallel runs: write only when it changes
        open(path, 'w').write(new)


def make_world(tag, layout, args, asbuilt=False):
    boxes = read_boxes()
    for op, name, x, y, *dim in LAYOUTS[layout]:
        if op == 'clear':
            boxes.clear()
        elif op == 'add':
            boxes.append(['extra_%d' % len(boxes), x, y])
        elif op == 'low':
            boxes.append(['low_%d' % len(boxes), x, y] + dim)
        else:
            b = [b for b in boxes if b[0] == name][0]
            if op == 'del':
                boxes.remove(b)
            else:
                b[1], b[2] = x, y
    w = open(os.path.join(WORLDS, 'perabots_arena.wbt')).read()
    w = w.replace('Obstacles {\n}', '# ---- Section 1 boxes (layout "%s", written by simulation/tools/sil_s1.py) ----\n' % layout +
                  '\n'.join(box_node(*b) for b in boxes))
    assert 'Obstacles {' not in w
    w = w.replace('  controller "main_controller"',
                  '  controller "mega_sil"\n  controllerArgs [ %s ]\n  supervisor TRUE' % ' '.join('"%s"' % a for a in args))
    w = w.replace('follow ""', 'follow "team_robot"')
    if asbuilt:
        asbuilt_proto()
        w = w.replace('EXTERNPROTO "../protos/GuardianBot.proto"', 'EXTERNPROTO "../protos/GuardianBotAsBuilt.proto"')
        w = w.replace('\nGuardianBot {', '\nGuardianBotAsBuilt {')
    path = os.path.join(WORLDS, 'sil_s1_%s.wbt' % tag)
    open(path, 'w').write(w)
    return path


def summarize(tag):
    log = open(os.path.join(RUNS, tag + '.log'), errors='replace').read()
    res = re.search(r'S1RESULT .*', log)
    legs = len(re.findall(r'S1 leg \d+', log))
    spins = len(re.findall(r'S1: no path from', log))
    stuck = len(re.findall(r'S1: STUCK', log))
    stuck3 = len(re.findall(r'stuck 3 legs', log))
    slip = len(re.findall(r'turn slipped', log))
    exitok = len(re.findall(r'S1 exit check: ToF fit', log))
    exitmove = len(re.findall(r'S1 exit check: ToF do NOT fit', log))
    return '%s | legs %d | no-path %d | STUCK %d | stuck3 %d | turn-slip %d | exit ok %d / moved %d' % (
        res.group(0) if res else tag + ' NO RESULT', legs, spins, stuck, stuck3, slip, exitok, exitmove)


def main():
    a = sys.argv[1:]
    if not a or '--list' in a:
        print('layouts:', ', '.join(LAYOUTS))
        return
    opt = {'--tmax': '400', '--wslip': '1.0', '--suffix': '', '--brain': '', '--motion': ''}
    flags = {f for f in ('--keep', '--asbuilt', '--robot') if f in a}
    keep = '--keep' in flags
    names = []
    i = 0
    while i < len(a):
        if a[i] in opt:
            opt[a[i]] = a[i + 1]
            i += 2
        elif a[i] in flags:
            i += 1
        else:
            names.append(a[i])
            i += 1
    for layout in names:
        tag = layout + opt['--suffix']
        args = ['s1only', 'tmax=%s' % opt['--tmax'], 'tag=%s' % tag, 'wslip=%s' % opt['--wslip']]
        if '--robot' in flags:     # real robot motion: -DSIL_ROBOT build + the team's slider values on the robot (9 Dec)
            args += ['brain=brain_sil_robot' + ('.exe' if os.name == 'nt' else ''), 'acc=0.35', 'tacc=1.5', 'tw=0.6']
        if opt['--brain']:
            args.append('brain=' + opt['--brain'])
        if opt['--motion']:        # e.g. --motion acc=0.6,brk=0.9,tacc=5,tw=1.6
            args += opt['--motion'].split(',')
        world = make_world(tag, layout, args, '--asbuilt' in flags)
        cmd = [WEBOTS, '--batch', '--mode=fast', '--stdout', '--stderr', '--minimize', '--no-rendering', world]
        p = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
        if p.returncode:
            print(p.stdout[-2000:], p.stderr[-2000:])
        print(summarize(tag), flush=True)
        if not keep:
            os.remove(world)


if __name__ == '__main__':
    main()
