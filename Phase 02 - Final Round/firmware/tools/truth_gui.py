#!/usr/bin/env python3
"""GuardianBot ground-truth tester - a window for the team (no Claude needed).

    python truth_gui.py            (PC on the same Wi-Fi as the robot; brain web build v4.6s or newer)

Every button runs the same tool as before (truth_test.py, s1_run_logger.py, s1_map_check.py) and the results go
into docs/ground_truth/results.json. Type the tape / angle / multimeter values in the table (double-click the
"real" cell). "Charts" rebuilds the website page (versions/build_site.py) and opens it in the browser.
Rules: wheels in the air for the wheel test; robot on the start mark + floor clear before a move; charge the
battery first (low battery = brown-outs and failed Wi-Fi uploads); keep the robot's web page closed during moves.
"""
import datetime
import json
import os
import subprocess
import sys
import threading
import tkinter as tk
import urllib.request
import webbrowser
from tkinter import messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))            # "Phase 02 - Final Round"
RES = os.path.join(ROOT, 'docs', 'ground_truth', 'results.json')
RUNS = os.path.join(ROOT, 'docs', 'runs')
PY = sys.executable
SENSORS = ['all', 'sonar F', 'ToF F', 'ToF FL', 'ToF FR', 'ToF LF', 'ToF LR', 'ToF RF', 'ToF RR', 'ToF B']
KEYS = {'f': 'distance along the start heading, mm', 's': 'sideways, mm (+ = left)', 'a': 'angle, deg (+ = left / CCW)',
        'v': 'volts', 'n': 'wheel turns'}


class App:
    def __init__(self, root):
        self.root, self.busy = root, False
        root.title('GuardianBot ground truth')
        top = ttk.Frame(root, padding=6)
        top.pack(fill='x')
        ttk.Label(top, text='Robot IP').pack(side='left')
        self.ip = tk.StringVar(value='192.168.1.24')
        ttk.Entry(top, textvariable=self.ip, width=15).pack(side='left', padx=4)
        self.status = tk.StringVar(value='-')
        ttk.Label(top, textvariable=self.status, width=95).pack(side='left', padx=8)
        tk.Button(top, text='STOP', bg='#d33', fg='white', font=('Segoe UI', 11, 'bold'), command=self.stop).pack(side='right')

        body = ttk.Frame(root, padding=6)
        body.pack(fill='both', expand=True)
        left = ttk.Frame(body)
        left.pack(side='left', fill='y')
        right = ttk.Frame(body)
        right.pack(side='left', fill='both', expand=True, padx=(8, 0))
        self.btns = []

        def box(title):
            f = ttk.LabelFrame(left, text=title, padding=5)
            f.pack(fill='x', pady=3)
            return f

        def row(parent):
            r = ttk.Frame(parent)
            r.pack(fill='x', pady=1)
            return r

        def button(parent, text, fn):
            b = ttk.Button(parent, text=text, command=fn)
            b.pack(side='left', padx=2)
            self.btns.append(b)
            return b

        f = box('Moves (robot on the start mark, floor clear)')
        r = row(f)
        for t, c in [('+500 mm', 'd500'), ('+1000 mm', 'd1000'), ('-500 mm', 'd-500')]:
            button(r, t, lambda c=c: self.move(c))
        r = row(f)
        for t, c in [('+90', 't90'), ('-90', 't-90'), ('180', 't180'), ('360 (4x90)', 't90,t90,t90,t90')]:
            button(r, t, lambda c=c: self.move(c))
        r = row(f)
        button(r, 'square 0.5 m left', lambda: self.move('d500,t90,d500,t90,d500,t90,d500,t90'))
        button(r, 'square right', lambda: self.move('d500,t-90,d500,t-90,d500,t-90,d500,t-90'))

        f = box('Still checks')
        r = row(f)
        ttk.Label(r, text='Battery: multimeter V').pack(side='left')
        self.bv = tk.StringVar()
        ttk.Entry(r, textvariable=self.bv, width=7).pack(side='left', padx=3)
        button(r, 'record', lambda: self.run(['bat', self.bv.get()], need=self.bv.get()))
        r = row(f)
        ttk.Label(r, text='ToF/sonar target at').pack(side='left')
        self.cm = tk.StringVar(value='20')
        ttk.Entry(r, textvariable=self.cm, width=5).pack(side='left', padx=3)
        ttk.Label(r, text='cm').pack(side='left')
        self.sens = ttk.Combobox(r, values=SENSORS, width=8, state='readonly')
        self.sens.set('all')
        self.sens.pack(side='left', padx=3)
        button(r, 'record', self.tof)
        r = row(f)
        ttk.Label(r, text='Encoders by hand:').pack(side='left')
        button(r, 'start count', lambda: self.run(['enc0']))
        self.turns = tk.StringVar(value='5')
        ttk.Entry(r, textvariable=self.turns, width=4).pack(side='left', padx=3)
        ttk.Label(r, text='turns').pack(side='left')
        button(r, 'stop + record', lambda: self.run(['enc1', self.turns.get()]))
        r = row(f)
        ttk.Label(r, text='Gyro:').pack(side='left')
        button(r, 'drift 60 s (keep still)', lambda: self.run(['drift', '60']))
        button(r, 'hand turn start', lambda: self.run(['gyro0']))
        button(r, 'hand turn stop', lambda: self.run(['gyro1']))
        r = row(f)
        ttk.Label(r, text='Wheels IN THE AIR, m/s').pack(side='left')
        self.ws = tk.StringVar(value='0.20')
        ttk.Entry(r, textvariable=self.ws, width=5).pack(side='left', padx=3)
        button(r, 'run 3 s', self.wheels)

        f = box('Section 1 run + map check')
        r = row(f)
        ttk.Label(r, text='layout seed17, boxes NOT placed:').pack(side='left')
        self.skip = tk.StringVar(value='')
        ttk.Entry(r, textvariable=self.skip, width=8).pack(side='left', padx=3)
        r = row(f)
        button(r, 'start Section 1 + record', self.s1)
        button(r, 'check last map again', lambda: self.mapcheck(self.last_map()))

        f = box('Results')
        r = row(f)
        button(r, 'Charts (website page)', self.charts)
        button(r, 'reload table', self.load_table)
        self.today = tk.BooleanVar(value=True)
        ttk.Checkbutton(r, text='today only', variable=self.today, command=self.load_table).pack(side='left')

        cols = ('n', 'test', 'meas', 'unit', 'fw', 'real', 'diff', 'pct')
        self.tree = ttk.Treeview(right, columns=cols, show='headings', height=18)
        for c, t, w in zip(cols, ['#', 'test', 'measurement', 'unit', 'firmware', 'real', 'diff', '% error'],
                           [40, 190, 190, 55, 80, 80, 70, 70]):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor='w' if c in ('test', 'meas') else 'e')
        self.tree.tag_configure('bad', foreground='#c43c3b')
        self.tree.tag_configure('mid', foreground='#b8860b')
        self.tree.tag_configure('good', foreground='#008300')
        self.tree.pack(fill='both', expand=True)
        self.tree.bind('<Double-1>', self.edit_real)
        ttk.Label(right, text='Double-click a row to type the real (measured) value.').pack(anchor='w')
        self.log = tk.Text(right, height=12, font=('Consolas', 9))
        self.log.pack(fill='both', expand=False, pady=(4, 0))
        self.load_table()
        self.poll()

    # ---- helpers
    def say(self, s):
        self.log.insert('end', s.rstrip() + '\n')
        self.log.see('end')

    def setbusy(self, b):
        self.busy = b
        for x in self.btns:
            x.state(['disabled'] if b else ['!disabled'])

    def api(self, path, timeout=4):
        return urllib.request.urlopen('http://%s%s' % (self.ip.get(), path), timeout=timeout).read().decode('utf-8', 'replace')

    def poll(self):
        if not self.busy:
            def work():
                try:
                    d = json.loads(self.api('/api/s'), strict=False)
                    v = [l for l in d.get('log', []) if 'brain v' in l]
                    s = '%s | Mega link %s | battery %.2f V | x %.3f y %.3f h %.1f | ticks %s / %s | %s' % (
                        d['state'], 'OK' if d['link'] else 'LOST', d['vbat'] / 1000, d['x'], d['y'], d['h'],
                        d.get('eL', '?'), d.get('eR', '?'), v[-1].split('brain ')[1][:12] if v else '')
                    if 'eL' not in d:
                        s += '  <- this brain has no test commands: upload esp32s3_brain_web v4.6s or newer'
                    if d['vbat'] and d['vbat'] < 11200:
                        s += '  <- CHARGE the battery'
                except Exception:
                    s = 'robot not answering (Wi-Fi? battery? wrong IP?)'
                self.root.after(0, self.status.set, s)
            threading.Thread(target=work, daemon=True).start()
        self.root.after(3000, self.poll)

    def run(self, args, need='x', confirm=None, after=None):
        if not need:
            messagebox.showinfo('Missing', 'Type the value first.')
            return
        if confirm and not messagebox.askyesno('Check', confirm):
            return
        self.setbusy(True)
        self.say('> truth_test.py ' + ' '.join(args))

        def work():
            p = subprocess.run([PY, os.path.join(HERE, 'truth_test.py')] + args + ['--ip', self.ip.get()],
                               capture_output=True, text=True, cwd=HERE)
            out = (p.stdout + p.stderr)[-3000:]
            self.root.after(0, self.done, out, after)
        threading.Thread(target=work, daemon=True).start()

    def done(self, out, after=None):
        self.say(out)
        self.setbusy(False)
        self.load_table()
        if after:
            after()

    def move(self, c):
        msg = 'Robot on the start mark, floor clear, USB cable out, web page closed?'
        self.run(['move', c], confirm=msg, after=lambda: self.say('Now measure and double-click the "real" cells (%s).' % ', '.join(
            v for k, v in KEYS.items() if k in 'fsa')))

    def tof(self):
        a = ['tof', self.cm.get()]
        if self.sens.get() != 'all':
            a += ['--only', self.sens.get()]
        self.run(a, need=self.cm.get())

    def wheels(self):
        self.run(['move', 'w' + self.ws.get()], confirm='WHEELS IN THE AIR and clear of fingers?')

    def stop(self):
        try:
            self.say('STOP: ' + self.api('/api/stop'))
        except Exception as e:
            self.say('STOP failed: %s' % e)

    # ---- Section 1
    def last_map(self):
        m = [f for f in os.listdir(RUNS) if f.endswith('_final.map')]
        return os.path.join(RUNS, sorted(m, key=lambda f: os.path.getmtime(os.path.join(RUNS, f)))[-1]) if m else ''

    def s1(self):
        if not messagebox.askyesno('Section 1', 'Robot on START (centre 12.5 cm from the right and start walls, facing '
                                   'away from the start wall), boxes placed, web page closed?'):
            return
        out = os.path.join(RUNS, datetime.datetime.now().strftime('%Y-%m-%d_%H%M_s1_run'))
        self.setbusy(True)
        self.say('> Section 1 started, recording to %s.*  (STOP stays active)' % out)

        def work():
            p = subprocess.run([PY, os.path.join(HERE, 's1_run_logger.py'), '--start', '--ip', self.ip.get(), '--out', out],
                               capture_output=True, text=True, cwd=ROOT)
            txt = (p.stdout + p.stderr)[-2000:]
            try:
                open(out + '_final.map', 'w').write(self.api('/api/map', 8))
            except Exception as e:
                txt += '\n(final map not read: %s)' % e
            self.root.after(0, self.s1_done, txt, out + '_final.map')
        threading.Thread(target=work, daemon=True).start()

    def s1_done(self, txt, mp):
        self.say(txt)
        self.setbusy(False)
        if os.path.exists(mp):
            self.mapcheck(mp)

    def mapcheck(self, mp):
        if not mp:
            self.say('no map yet')
            return
        a = [PY, os.path.join(HERE, 's1_map_check.py'), mp]
        if self.skip.get().strip():
            a += ['--skip', self.skip.get().strip()]
        p = subprocess.run(a, capture_output=True, text=True, cwd=ROOT)
        self.say('> map check %s\n%s' % (os.path.basename(mp), (p.stdout + p.stderr)[:2500]))

    # ---- results table
    def load_table(self):
        self.tree.delete(*self.tree.get_children())
        try:
            T = json.load(open(RES, encoding='utf-8'))['tests']
        except Exception as e:
            self.say('results.json: %s' % e)
            return
        today = datetime.date.today().isoformat()
        for n, t in enumerate(T):
            if self.today.get() and t.get('date') != today:
                continue
            for i, m in enumerate(t['m']):
                r, fw = m.get('real'), m.get('fw')
                d = None if r is None or fw is None else fw - r
                p = None if d is None or not r else 100 * d / abs(r)
                tag = '' if p is None else 'bad' if abs(p) > 5 else 'mid' if abs(p) > 2 else 'good'
                name = t['name'] + (' (INVALID)' if t.get('group') == 'invalid' else '')
                self.tree.insert('', 'end', iid='%d:%d' % (n, i), tags=(tag,), values=(
                    n if i == 0 else '', name if i == 0 else '', m['name'], m.get('unit', ''),
                    '' if fw is None else '%.2f' % fw, '' if r is None else r,
                    '' if d is None else '%.2f' % d, '' if p is None else '%.1f' % p))
        kids = self.tree.get_children()
        if kids:
            self.tree.see(kids[-1])

    def edit_real(self, ev):
        iid = self.tree.identify_row(ev.y)
        if not iid:
            return
        n, i = map(int, iid.split(':'))
        T = json.load(open(RES, encoding='utf-8'))['tests']
        m = T[n]['m'][i]
        k = m.get('key')
        if not k or m.get('fixed'):
            messagebox.showinfo('Fixed', 'This value is fixed by the test (no tape value needed).')
            return
        w = tk.Toplevel(self.root)
        w.title('Real value')
        ttk.Label(w, text='%s - %s\n%s:' % (T[n]['name'], m['name'], KEYS.get(k, k)), padding=8).pack()
        v = tk.StringVar(value='' if m.get('real') is None else str(m['real']))
        e = ttk.Entry(w, textvariable=v, width=12)
        e.pack(padx=8)
        e.focus()
        note = tk.StringVar()
        ttk.Label(w, text='note (optional)').pack()
        ttk.Entry(w, textvariable=note, width=40).pack(padx=8, pady=(0, 6))

        def ok(*_):
            try:
                float(v.get())
            except ValueError:
                messagebox.showinfo('Number', 'Type a number.')
                return
            w.destroy()
            a = ['real', str(n), '%s=%s' % (k, v.get())]
            if note.get().strip():
                a += ['--notes', note.get().strip()]
            self.run(a)
        e.bind('<Return>', ok)
        ttk.Button(w, text='Save', command=ok).pack(pady=6)

    def charts(self):
        p = subprocess.run([PY, os.path.join(ROOT, 'versions', 'build_site.py')], capture_output=True, text=True,
                           cwd=os.path.join(ROOT, 'versions'))
        self.say((p.stdout + p.stderr)[-300:])
        webbrowser.open('file:///' + os.path.join(ROOT, 'versions', '_site', 'ground_truth.html').replace('\\', '/'))


if __name__ == '__main__':
    root = tk.Tk()
    root.geometry('1250x720')
    App(root)
    root.mainloop()
