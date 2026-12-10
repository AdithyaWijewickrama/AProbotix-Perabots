"""
n20_tester_gui.py - real-time N20 encoder motor tester (Arduino Mega or Uno bench firmware).

Needs Python 3 + pyserial:   pip install pyserial
Run:                         python n20_tester_gui.py
Close the Arduino Serial Monitor first (the port can only be open once).

Drivers: DRV8833 and MC33926 on the Mega; one VNH5019 carrier on the Uno.
Pick the driver in the top bar.
Tabs:  Live (numbers, power slider, live RPM + current charts)  |  Tests 1-5  |  Compare motors (ranking, best pair,
values for mega_body). Results are saved per motor in results/<name>.json next to this script.
Guide: docs/GuardianBot_v4.5_test_guide.md, section 3 (full GUI description: versions/v4.2_camera_tilt/archive/docs/GuardianBot_v4.2_sensor_test_guide.md, A13).
"""
import collections
import csv
import json
import math
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
WHEEL_D_MM = 43.0
VNH5019 = 2
FB_V_PER_A = {1: 0.525, VNH5019: 0.140}
DRIVERS = ["DRV8833 (Mega)", "MC33926 (current sense)", "VNH5019 (Uno)"]
RUN_MS = 300                                           # step test: power on for 300 ms, then 500 ms to stop
DEFAULT_CPR = 613.0
G = 9.81
COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#17becf", "#8c564b", "#e377c2"]


# =============================================================================================== serial link
def estimate_current(samples):
    """Estimate battery and winding current from PWM-averaged feedback."""
    if not samples:
        return None
    driver = samples[-1][8]
    volts_per_amp = FB_V_PER_A.get(driver)
    if not volts_per_amp:
        return None
    samples = [sample for sample in samples if sample[6] >= 0 and sample[8] == driver]
    if not samples:
        return None
    battery = sum(sample[6] for sample in samples) / len(samples) / 1000 / volts_per_amp
    duty = sum(abs(sample[3]) for sample in samples) / len(samples) / 255
    return battery, battery / duty if duty >= 0.12 else None


class Link:
    """A reader thread keeps telemetry history. RD blocks (step tests) go to
    a queue. A keep-alive thread sends K every 100 ms (the tester stops the motor 0.5 s after the last command)."""

    def __init__(self):
        self.port = None
        # (pc_time, mcu_us, count, pwm, errors, channel, fb_mV, fault, driver, armed)
        self.hist = collections.deque(maxlen=3000)
        self.rd = queue.Queue()
        self.lock = threading.Lock()
        self.running = False
        self.last_line = ""

    def open(self, name):
        import serial
        self.port = serial.Serial(name, 115200, timeout=0.05)
        time.sleep(2.2)                                 # allow the tester to restart
        self.port.reset_input_buffer()
        self.hist.clear()
        self.running = True
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._keepalive, daemon=True).start()

    def close(self):
        if self.port:
            try:
                self.send("S")
                time.sleep(0.1)
            except Exception:
                pass
        self.running = False
        time.sleep(0.15)
        if self.port:
            self.port.close()
        self.port = None

    def send(self, s):
        if self.port:
            with self.lock:
                self.port.write((s + "\n").encode())

    def _keepalive(self):
        while self.running:
            try:
                self.send("K")
            except Exception:
                pass
            time.sleep(0.1)

    def _reader(self):
        buf, block = b"", None
        while self.running:
            try:
                buf += self.port.read(4096)
            except Exception:
                break
            *lines, buf = buf.split(b"\n")
            for raw in lines:
                l = raw.decode(errors="replace").strip()
                if not l:
                    continue
                self.last_line = l
                if block is not None:
                    if l == "RE":
                        self.rd.put(block)
                        block = None
                    else:
                        block["counts"] += [int(v) for v in l.split(",") if v.strip().lstrip("-").isdigit()]
                elif l.startswith("T "):
                    p = l.split()
                    if len(p) >= 6:
                        try:
                            v = [int(x) for x in p[1:10]]
                            v += [-1, 0, 0, 0][len(v) - 5:]
                            self.hist.append((time.time(), *v))
                        except ValueError:
                            pass
                elif l.startswith("RD "):
                    p = [int(v) for v in l.split()[1:]]
                    block = {"n": p[0], "dt_ms": p[1], "pwm": p[2], "run_ms": p[3], "brake": p[4], "counts": []}

    # ---- helpers
    def latest(self):
        return self.hist[-1] if self.hist else None

    def cps_between(self, t0, t1):
        """Average counts per second from telemetry with pc_time in [t0, t1] (uses the Mega's micros)."""
        pts = [h for h in list(self.hist) if t0 <= h[0] <= t1]
        if len(pts) < 2:
            return None
        du = (pts[-1][1] - pts[0][1]) & 0xFFFFFFFF
        return (pts[-1][2] - pts[0][2]) / (du / 1e6) if du else None

    def current_between(self, t0, t1):
        return estimate_current([h for h in list(self.hist) if t0 <= h[0] <= t1])

    def current_now(self, window=0.2):
        now = time.time()
        return self.current_between(now - window, now)

    def cps_now(self, window=0.1):
        now = time.time()
        return self.cps_between(now - window - 0.03, now)


# =============================================================================================== plot widget
class Plot(tk.Canvas):
    """Small line / point chart on a Canvas: autoscale, grid, axis labels, legend."""

    def __init__(self, master, title="", xlabel="", ylabel="", **kw):
        super().__init__(master, bg="white", highlightthickness=1, highlightbackground="#bbb", **kw)
        self.title, self.xlabel, self.ylabel = title, xlabel, ylabel
        self.series = []                                # dicts: name colour xs ys style
        self.fixed_x = None
        self.fixed_y = None
        self.bind("<Configure>", lambda e: self.redraw())

    def set(self, series, title=None, xlabel=None, ylabel=None, xlim=None, ylim=None):
        self.series = series
        if title is not None:
            self.title = title
        if xlabel is not None:
            self.xlabel = xlabel
        if ylabel is not None:
            self.ylabel = ylabel
        self.fixed_x, self.fixed_y = xlim, ylim
        self.redraw()

    @staticmethod
    def _ticks(lo, hi, n=6):
        if hi <= lo:
            hi = lo + 1
        raw = (hi - lo) / n
        mag = 10 ** math.floor(math.log10(raw))
        step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), default=mag * 10)
        start = math.floor(lo / step) * step
        t, out = start, []
        while t <= hi + step * 0.01:
            out.append(round(t, 10))
            t += step
        return out

    def redraw(self):
        self.delete("all")
        W, H = self.winfo_width(), self.winfo_height()
        if W < 50 or H < 50:
            return
        L, R, T, B = 58, 12, 26, 40
        xs = [x for s in self.series for x in s["xs"]]
        ys = [y for s in self.series for y in s["ys"]]
        x0, x1 = (min(xs), max(xs)) if xs else (0, 1)
        y0, y1 = (min(ys + [0]), max(ys + [0])) if ys else (0, 1)
        if self.fixed_x:
            x0, x1 = self.fixed_x
        if self.fixed_y:
            y0, y1 = self.fixed_y
        if x1 - x0 < 1e-9:
            x1 = x0 + 1
        if y1 - y0 < 1e-9:
            y1 = y0 + 1
        pad = (y1 - y0) * 0.06
        if not self.fixed_y:
            y0, y1 = y0 - (pad if y0 < 0 else 0), y1 + pad
        X = lambda v: L + (v - x0) / (x1 - x0) * (W - L - R)
        Y = lambda v: H - B - (v - y0) / (y1 - y0) * (H - T - B)
        for t in self._ticks(x0, x1):
            if x0 <= t <= x1:
                self.create_line(X(t), T, X(t), H - B, fill="#eee")
                self.create_text(X(t), H - B + 12, text=("%g" % t), font=("Segoe UI", 8))
        for t in self._ticks(y0, y1):
            if y0 <= t <= y1:
                self.create_line(L, Y(t), W - R, Y(t), fill="#eee")
                self.create_text(L - 6, Y(t), text=("%g" % t), anchor="e", font=("Segoe UI", 8))
        if y0 < 0 < y1:
            self.create_line(L, Y(0), W - R, Y(0), fill="#999")
        self.create_rectangle(L, T, W - R, H - B, outline="#888")
        self.create_text(W / 2, 12, text=self.title, font=("Segoe UI", 10, "bold"))
        self.create_text(W / 2, H - 10, text=self.xlabel, font=("Segoe UI", 9))
        self.create_text(12, H / 2, text=self.ylabel, angle=90, font=("Segoe UI", 9))
        ly = T + 8
        for s in self.series:
            pts = [(X(x), Y(y)) for x, y in zip(s["xs"], s["ys"]) if x0 <= x <= x1]
            col = s.get("color", "black")
            if s.get("style", "line") == "line" and len(pts) > 1:
                self.create_line(*[c for p in pts for c in p], fill=col, width=s.get("width", 2))
            if s.get("style") in ("points", "linepoints"):
                if s.get("style") == "linepoints" and len(pts) > 1:
                    self.create_line(*[c for p in pts for c in p], fill=col, width=2)
                for px, py in pts:
                    self.create_oval(px - 3, py - 3, px + 3, py + 3, fill=col, outline=col)
            if s.get("dash") and len(pts) > 1:
                self.create_line(*[c for p in pts for c in p], fill=col, dash=(4, 3), width=1)
            if s.get("name"):
                self.create_line(W - R - 120, ly, W - R - 100, ly, fill=col, width=3)
                self.create_text(W - R - 96, ly, text=s["name"], anchor="w", font=("Segoe UI", 8))
                ly += 14


# =============================================================================================== maths
def linfit(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b                               # y = a + b x


def rpm_series(counts, dt_ms, cpr, k=5):
    """Speed from counts sampled every dt_ms: central difference over 2k samples."""
    out = []
    for i in range(len(counts)):
        a, b = max(0, i - k), min(len(counts) - 1, i + k)
        out.append((counts[b] - counts[a]) / ((b - a) * dt_ms / 1000) * 60 / cpr if b > a else 0)
    return out


def mm_s(rpm):
    return rpm / 60 * math.pi * WHEEL_D_MM


# =============================================================================================== app
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GuardianBot N20 motor tester")
        self.geometry("1240x800")
        self.link = Link()
        self.ui = queue.Queue()
        self.busy = False
        self.pending_uno_profile = False
        self.stop_test = threading.Event()
        self.results = {}
        os.makedirs(RESULTS, exist_ok=True)
        self.load_all()
        self._build()
        self.after(50, self._tick)
        self.bind("<space>", lambda e: self.emergency_stop())
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------------------ layout
    def _build(self):
        top = ttk.Frame(self, padding=6)
        top.pack(fill="x")
        ttk.Label(top, text="Port").pack(side="left")
        self.port_var = tk.StringVar()
        self.port_box = ttk.Combobox(top, textvariable=self.port_var, width=12, values=self.ports())
        self.port_box.pack(side="left", padx=3)
        ttk.Button(top, text="↻", width=3, command=lambda: self.port_box.config(values=self.ports())).pack(side="left")
        self.conn_btn = ttk.Button(top, text="Connect", command=self.toggle_connect)
        self.conn_btn.pack(side="left", padx=6)
        ttk.Label(top, text="Motor").pack(side="left", padx=(12, 2))
        self.motor_var = tk.StringVar(value="M1")
        ttk.Combobox(top, textvariable=self.motor_var, width=8, values=["M1", "M2", "M3", "M4"]).pack(side="left")
        ttk.Label(top, text="Battery V").pack(side="left", padx=(12, 2))
        self.vbat_var = tk.StringVar(value="7.6")
        ttk.Entry(top, textvariable=self.vbat_var, width=6).pack(side="left")
        ttk.Label(top, text="Driver").pack(side="left", padx=(12, 2))
        self.drv_var = tk.StringVar(value=DRIVERS[1])
        cb = ttk.Combobox(top, textvariable=self.drv_var, values=DRIVERS, width=22, state="readonly")
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self.set_driver())
        ttk.Label(top, text="Channel").pack(side="left", padx=(12, 2))
        self.ch_var = tk.IntVar(value=0)
        ttk.Radiobutton(top, text="A", variable=self.ch_var, value=0, command=self.set_channel).pack(side="left")
        self.channel_b = ttk.Radiobutton(top, text="B", variable=self.ch_var, value=1, command=self.set_channel)
        self.channel_b.pack(side="left")
        ttk.Label(top, text="Max %").pack(side="left", padx=(12, 2))
        self.cap_var = tk.IntVar(value=80)
        ttk.Spinbox(top, from_=5, to=100, increment=5, textvariable=self.cap_var, width=5, command=self.set_cap).pack(side="left")
        row2 = ttk.Frame(self, padding=(6, 0))
        row2.pack(fill="x")
        self.status = tk.Label(row2, text="  not connected  ", bg="#999", fg="white", font=("Segoe UI", 11, "bold"),
                               width=22)
        self.status.pack(side="left", padx=(0, 6), fill="y")
        stop = tk.Button(row2, text="STOP  (Space)", bg="#c62828", fg="white", font=("Segoe UI", 12, "bold"),
                         command=self.emergency_stop)
        stop.pack(side="left", fill="x", expand=True)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self.tab_live, self.tab_tests, self.tab_cmp = ttk.Frame(nb), ttk.Frame(nb), ttk.Frame(nb)
        nb.add(self.tab_live, text="  Live  ")
        nb.add(self.tab_tests, text="  Tests  ")
        nb.add(self.tab_cmp, text="  Compare motors  ")
        self._build_live()
        self._build_tests()
        self._build_compare()

    def _build_live(self):
        f = self.tab_live
        left = ttk.Frame(f, padding=8)
        left.pack(side="left", fill="y")
        self.rpm_lbl = tk.Label(left, text="0", font=("Segoe UI", 44, "bold"), fg="#1f4e9c", width=6)
        self.rpm_lbl.pack()
        ttk.Label(left, text="RPM (output shaft)").pack()
        self.vals = {}
        for k in ("power %", "wheel speed mm/s", "encoder count", "counts / s", "encoder errors", "CPR used",
                  "motor current A", "battery current A", "input power W", "driver fault"):
            r = ttk.Frame(left)
            r.pack(fill="x", pady=1)
            ttk.Label(r, text=k, width=18).pack(side="left")
            self.vals[k] = ttk.Label(r, text="-", width=12, font=("Consolas", 11))
            self.vals[k].pack(side="left")
        ttk.Separator(left).pack(fill="x", pady=8)
        ttk.Label(left, text="Power (drag)").pack()
        self.pow_var = tk.IntVar(value=0)
        self.slider = tk.Scale(left, from_=100, to=-100, orient="vertical", length=170, variable=self.pow_var,
                               command=lambda v: self.manual_power(int(float(v))))
        self.slider.pack()
        b = ttk.Frame(left)
        b.pack(pady=4)
        ttk.Button(b, text="Forward 50 %", command=lambda: self.pow_var.set(50) or self.manual_power(50)).grid(row=0, column=0, padx=2, pady=2)
        ttk.Button(b, text="Reverse 50 %", command=lambda: self.pow_var.set(-50) or self.manual_power(-50)).grid(row=0, column=1, padx=2, pady=2)
        ttk.Button(b, text="Coast (stop)", command=self.emergency_stop).grid(row=1, column=0, padx=2, pady=2)
        ttk.Button(b, text="Brake", command=self.brake).grid(row=1, column=1, padx=2, pady=2)
        ttk.Button(b, text="Zero count", command=lambda: self.link.send("Z")).grid(row=2, column=0, columnspan=2, pady=2)
        charts = ttk.Frame(f)
        charts.pack(side="left", fill="both", expand=True)
        self.live_plot = Plot(charts, "Live speed (last 10 s)", "time (s)", "RPM")
        self.live_plot.pack(fill="both", expand=True, padx=6, pady=(6, 2))
        self.live_cur = Plot(charts, "Estimated current", "time (s)", "A", height=190)
        self.live_cur.pack(fill="x", padx=6, pady=(2, 6))

    def _build_tests(self):
        f = self.tab_tests
        left = ttk.Frame(f, padding=6)
        left.pack(side="left", fill="y")
        tests = [
            ("1  Encoder check (by hand)", self.t_encoder,
             "Motor off. Mark the wheel, press, turn it exactly 10 turns FORWARD by hand, press Done."),
            ("2  Speed sweep", self.t_sweep, "Wheel in the air. 5 % steps up to Max %, forward then reverse."),
            ("3  Step response", self.t_step, "Wheel in the air. Max power 0.3 s, then brake; again with coast."),
            ("4  Torque (winch)", self.t_torque, "String on the wheel lifts the weight below. Max 2 s, stops at stall."),
            ("5  Steadiness", self.t_steady, "Wheel in the air. 10 s at 50 %: speed wobble."),
        ]
        for name, fn, tip in tests:
            ttk.Button(left, text=name, width=28, command=lambda fn=fn: self.run_test(fn)).pack(anchor="w", pady=(6, 0))
            ttk.Label(left, text=tip, wraplength=250, foreground="#555").pack(anchor="w")
        self.done_btn = ttk.Button(left, text="Done (10 turns made)", state="disabled", command=self.encoder_done)
        self.done_btn.pack(anchor="w", pady=4)
        lf = ttk.LabelFrame(left, text="Torque test load", padding=4)
        lf.pack(fill="x", pady=6)
        self.mass_var, self.rad_var, self.tpow_var = tk.StringVar(value="200"), tk.StringVar(value="21.5"), tk.StringVar(value="80")
        for lab, var in (("mass (g, incl. cup)", self.mass_var), ("spool radius (mm)", self.rad_var), ("power %", self.tpow_var)):
            r = ttk.Frame(lf)
            r.pack(fill="x")
            ttk.Label(r, text=lab, width=18).pack(side="left")
            ttk.Entry(r, textvariable=var, width=8).pack(side="left")
        ttk.Button(lf, text="Clear torque points", command=self.clear_torque).pack(anchor="w", pady=2)
        cf = ttk.LabelFrame(left, text="Current by multimeter (only with the DRV8833)", padding=4)
        cf.pack(fill="x")
        self.i_noload, self.i_load = tk.StringVar(), tk.StringVar()
        for lab, var in (("no load (A)", self.i_noload), ("with the load (A)", self.i_load)):
            r = ttk.Frame(cf)
            r.pack(fill="x")
            ttk.Label(r, text=lab, width=18).pack(side="left")
            ttk.Entry(r, textvariable=var, width=8).pack(side="left")
        ttk.Button(cf, text="Save current readings", command=self.save_current).pack(anchor="w", pady=2)
        self.prog = ttk.Progressbar(left, length=250, mode="determinate")
        self.prog.pack(pady=6)
        ttk.Button(left, text="Abort test", command=self.stop_test.set).pack(anchor="w")
        right = ttk.Frame(f)
        right.pack(side="left", fill="both", expand=True)
        self.test_plot = Plot(right, "Run a test", "", "")
        self.test_plot.pack(fill="both", expand=True, padx=4, pady=4)
        self.test_plot2 = Plot(right, "Estimated current", "", "A", height=170)
        self.test_plot2.pack(fill="x", padx=4, pady=(0, 4))
        self.test_text = tk.Text(right, height=9, font=("Consolas", 10))
        self.test_text.pack(fill="x", padx=4, pady=4)

    def _build_compare(self):
        f = self.tab_cmp
        top = ttk.Frame(f, padding=4)
        top.pack(fill="x")
        ttk.Button(top, text="Refresh", command=self.refresh_compare).pack(side="left")
        ttk.Button(top, text="Export CSV", command=self.export_csv).pack(side="left", padx=4)
        ttk.Button(top, text="Export report PNG", command=self.export_png).pack(side="left")
        ttk.Button(top, text="Delete selected motor's results", command=self.delete_selected).pack(side="right")
        cols = ("motor", "cpr", "dead", "rpm_f", "rpm_r", "diff", "tau", "stop", "stall", "wobble", "i0", "istall", "kt", "vbat")
        heads = ("Motor", "Counts/turn", "Dead zone %", "RPM fwd @60%", "RPM rev @60%", "Fwd/rev diff %",
                 "Time const ms", "Brake stop ms", "Stall kg·cm", "Wobble %", "No-load A @60%", "Stall A",
                 "Kt mN·m/A", "Battery V")
        self.table = ttk.Treeview(f, columns=cols, show="headings", height=6)
        for c, h in zip(cols, heads):
            self.table.heading(c, text=h)
            self.table.column(c, width=86, anchor="center")
        self.table.pack(fill="x", padx=4)
        self.pair_lbl = tk.Label(f, text="", justify="left", anchor="w", font=("Segoe UI", 10), bg="#f4f8ff")
        self.pair_lbl.pack(fill="x", padx=4, pady=4)
        pl = ttk.Frame(f)
        pl.pack(fill="both", expand=True)
        self.cmp_sweep = Plot(pl, "Speed sweep (forward solid, reverse dashed)", "power %", "RPM")
        self.cmp_sweep.pack(side="left", fill="both", expand=True, padx=2)
        self.cmp_torque = Plot(pl, "Speed vs torque", "torque (kg·cm)", "RPM")
        self.cmp_torque.pack(side="left", fill="both", expand=True, padx=2)
        self.refresh_compare()

    # ------------------------------------------------------------------ connection / manual control
    @staticmethod
    def ports():
        try:
            from serial.tools import list_ports
            return [p.device for p in list_ports.comports()]
        except Exception:
            return []

    def toggle_connect(self):
        if self.link.port:
            self.link.close()
            self.conn_btn.config(text="Connect")
            return
        name = self.port_var.get().strip()
        if not name:
            messagebox.showinfo("Port", "Pick the tester COM port first (Device Manager > Ports).")
            return
        self.set_status("connecting...", "#f9a825")

        def go():
            try:
                self.link.open(name)
                self.ui.put(lambda: (self.conn_btn.config(text="Disconnect"), self.set_driver()))
            except Exception as e:
                msg = "Could not open %s:\n%s\n\nIs the Serial Monitor still open?" % (name, e)
                self.ui.put(lambda: (messagebox.showerror("Port", msg), self.set_status("not connected", "#999")))
        threading.Thread(target=go, daemon=True).start()

    def driver(self):
        return DRIVERS.index(self.drv_var.get())

    def set_driver(self):
        self.emergency_stop()
        uno = self.driver() == VNH5019
        self.channel_b.config(state="disabled" if uno else "normal")
        self.pending_uno_profile = uno
        if uno:
            self.ch_var.set(0)
            self.cap_var.set(10)
        else:
            self.link.send("D %d" % self.driver())
            self.set_cap()
            self.set_channel()

    def power_ready(self):
        frame = self.link.latest()
        if not self.link.port or not frame or time.time() - frame[0] > 0.5:
            return False
        if self.driver() == VNH5019 or frame[8] == VNH5019:
            return self.driver() == frame[8] == VNH5019 and bool(frame[9])
        return True

    def set_status(self, text, color):
        self.status.config(text="  %s  " % text, bg=color)

    def set_cap(self):
        self.link.send("M %d" % round(self.cap() * 2.55))

    def cap(self):
        try:
            return max(5, min(100, int(self.cap_var.get())))
        except (ValueError, tk.TclError):
            return 10 if self.driver() == VNH5019 else 80

    def set_channel(self):
        self.link.send("C %d" % self.ch_var.get())

    def manual_power(self, pct):
        if self.busy or not self.power_ready():
            return
        pct = max(-self.cap(), min(self.cap(), pct))
        self.link.send("P %d" % round(pct * 2.55))

    def emergency_stop(self):
        self.stop_test.set()
        self.pow_var.set(0)
        self.link.send("S")

    def brake(self):
        self.pow_var.set(0)
        if self.power_ready():
            self.link.send("B")

    def cpr(self):
        r = self.results.get(self.motor(), {})
        return r.get("encoder", {}).get("cpr") or DEFAULT_CPR

    def motor(self):
        return (self.motor_var.get().strip() or "M1").replace(" ", "_")

    def vbat(self):
        try:
            return float(self.vbat_var.get())
        except ValueError:
            return None

    # ------------------------------------------------------------------ periodic UI update
    def _tick(self):
        while not self.ui.empty():
            try:
                self.ui.get()()
            except Exception as e:
                print("ui:", e)
        h = self.link.latest()
        if self.link.port and h:
            age = time.time() - h[0]
            if age > 0.5:
                self.set_status("no tester data", "#c62828")
            else:
                if self.pending_uno_profile and h[8] == VNH5019:
                    self.link.send("D %d" % VNH5019)
                    self.set_cap()
                    self.set_channel()
                    self.pending_uno_profile = False
                cps = self.link.cps_now(0.1) or 0
                rpm = cps * 60 / self.cpr()
                self.rpm_lbl.config(text="%.0f" % rpm)
                self.vals["power %"].config(text="%+.0f" % (h[3] / 2.55))
                self.vals["wheel speed mm/s"].config(text="%.0f" % mm_s(rpm))
                self.vals["encoder count"].config(text=str(h[2]))
                self.vals["counts / s"].config(text="%.0f" % cps)
                self.vals["encoder errors"].config(text=str(h[4]))
                self.vals["CPR used"].config(text="%.0f" % self.cpr())
                cur = self.link.current_now(0.2)
                vb = self.vbat()
                if cur:
                    ib, im = cur
                    self.vals["motor current A"].config(text="%.3f" % im if im is not None else "(low power)")
                    self.vals["battery current A"].config(text="%.3f" % ib)
                    self.vals["input power W"].config(text="%.2f" % (ib * vb) if vb else "-")
                else:
                    for k in ("motor current A", "battery current A", "input power W"):
                        self.vals[k].config(text="- (DRV8833)" if h[8] == 0 else "-")
                self.vals["driver fault"].config(text="FAULT" if h[7] else "ok" if h[8] in FB_V_PER_A else "-",
                                                 foreground="#c62828" if h[7] else "black")
                if h[7]:
                    self.set_status("DRIVER FAULT", "#c62828")
                elif self.busy:
                    self.set_status("test running", "#1565c0")
                elif self.driver() != h[8] and VNH5019 in (self.driver(), h[8]):
                    self.set_status("check driver choice", "#c62828")
                elif h[8] == VNH5019 and not h[9]:
                    self.set_status("encoder only", "#1565c0")
                elif abs(h[3]) > 0 and abs(rpm) < 3:
                    self.set_status("STALLED?", "#c62828")
                elif abs(h[3]) > 0:
                    self.set_status("running", "#2e7d32")
                else:
                    self.set_status("connected", "#2e7d32")
                self.draw_live()
        elif not self.link.port:
            self.set_status("not connected", "#999")
        self.after(50, self._tick)

    def draw_live(self):
        hist = list(self.link.hist)
        now = time.time()
        hist = [x for x in hist if now - x[0] < 10]
        if len(hist) < 6:
            return
        xs, ys, ps = [], [], []
        cpr = self.cpr()
        for i in range(5, len(hist), 2):
            a, b = hist[i - 5], hist[i]
            du = (b[1] - a[1]) & 0xFFFFFFFF
            if du:
                xs.append(b[0] - now)
                ys.append((b[2] - a[2]) / (du / 1e6) * 60 / cpr)
                ps.append(b[3] / 2.55 * 3)
        self.live_plot.set([{"name": "RPM", "color": "#1f4e9c", "xs": xs, "ys": ys},
                            {"name": "power (scaled)", "color": "#bbb", "xs": xs, "ys": ps, "width": 1}],
                           xlim=(-10, 0))
        cx, cm, cb = [], [], []
        for i in range(4, len(hist), 2):
            seg = hist[i - 4:i + 1]
            current = estimate_current(seg)
            if current is None:
                continue
            battery, motor = current
            cx.append(seg[-1][0] - now)
            cb.append(battery)
            cm.append(motor if motor is not None else 0)
        self.live_cur.set([{"name": "motor A", "color": "#d62728", "xs": cx, "ys": cm},
                           {"name": "battery A", "color": "#ff7f0e", "xs": cx, "ys": cb, "width": 1}],
                          xlim=(-10, 0))

    # ------------------------------------------------------------------ tests (run in a thread)
    def snapshot(self):
        """All GUI values a test needs, read in the main thread (tkinter must not be touched from the test thread)."""
        return {"cap": self.cap(), "cpr": self.cpr(), "motor": self.motor(), "vbat": self.vbat(), "ch": self.ch_var.get(),
                "mass": self.mass_var.get(), "rad": self.rad_var.get(), "tpow": self.tpow_var.get(),
                "i_load": self.i_load.get(), "i_noload": self.i_noload.get()}

    def run_test(self, fn):
        if not self.link.port:
            messagebox.showinfo("Not connected", "Connect to the tester first.")
            return
        if self.busy:
            messagebox.showinfo("Busy", "A test is running (Abort first).")
            return
        if fn != self.t_encoder and not self.power_ready():
            messagebox.showinfo("Motor locked", "Check the driver selection and powered-test wiring.")
            return
        self.busy = True
        self.stop_test.clear()
        self.pow_var.set(0)
        self.p = self.snapshot()

        def go():
            try:
                fn()
            except Exception as e:
                msg = str(e)
                print("test:", msg)
                self.ui.put(lambda: messagebox.showerror("Test", msg))
            finally:
                self.link.send("S")
                self.busy = False
                self.ui.put(lambda: self.prog.config(value=0))
        threading.Thread(target=go, daemon=True).start()

    def say(self, text):
        self.ui.put(lambda: (self.test_text.delete("1.0", "end"), self.test_text.insert("end", text)))

    def plot(self, *a, **k):
        self.ui.put(lambda: self.test_plot.set(*a, **k))

    def plot2(self, *a, **k):
        self.ui.put(lambda: self.test_plot2.set(*a, **k))

    def progress(self, v):
        self.ui.put(lambda: self.prog.config(value=v))

    def store(self, key, data, p=None):
        p = p or self.p
        m = p["motor"]
        r = self.results.setdefault(m, {"motor": m})
        r[key] = data
        r["vbat"] = p["vbat"]
        r["channel"] = p["ch"]
        r["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(os.path.join(RESULTS, m + ".json"), "w") as f:
            json.dump(r, f, indent=1)
        self.ui.put(self.refresh_compare)

    def wait(self, s):
        end = time.time() + s
        while time.time() < end:
            if self.stop_test.is_set():
                raise RuntimeError("aborted")
            time.sleep(0.02)

    # ---- 1 encoder
    def t_encoder(self):
        self.link.send("S")
        self.link.send("Z")
        self.wait(0.15)
        self.enc_done = threading.Event()
        self.ui.put(lambda: self.done_btn.config(state="normal"))
        self.say("Encoder check: turn the wheel exactly 10 turns FORWARD (the direction the robot drives forward),\n"
                 "slowly and steadily, then press 'Done (10 turns made)'.")
        while not self.enc_done.wait(0.1):
            h = self.link.latest()
            if h:
                self.say("Encoder check: turn the wheel 10 turns FORWARD, then press Done.\n\ncount now: %d   errors: %d"
                         % (h[2], h[4]))
            if self.stop_test.is_set():
                self.ui.put(lambda: self.done_btn.config(state="disabled"))
                return
        self.ui.put(lambda: self.done_btn.config(state="disabled"))
        self.wait(0.1)
        h = self.link.latest()
        if not h or time.time() - h[0] > 0.5:
            raise RuntimeError("No fresh encoder data. Check the port and repeat the test.")
        cnt, err = h[2], h[4]
        if not cnt or err:
            self.say("Count: %d. Encoder errors: %d. Check encoder power, ground, A and B, then repeat." % (cnt, err))
            return
        cpr = abs(cnt) / 10
        ok = cnt > 0
        d = {"count_10": cnt, "cpr": cpr, "errors": err, "forward_positive": ok}
        self.store("encoder", d)
        self.say("10 turns: %d counts  ->  %.1f counts per turn (CPR)\nEncoder errors: %d\nDirection: %s"
                 % (cnt, cpr, err, "positive" if ok else "negative"))

    def encoder_done(self):
        if hasattr(self, "enc_done"):
            self.enc_done.set()

    # ---- 2 sweep
    def t_sweep(self):
        cap, cpr = self.p["cap"], self.p["cpr"]
        steps = list(range(5, cap + 1, 5))
        fwd, rev, cur_f, cur_r = [], [], [], []
        total = 2 * len(steps)
        for sign, out, cout in ((1, fwd, cur_f), (-1, rev, cur_r)):
            for k, pct in enumerate(steps):
                self.link.send("P %d" % (sign * round(pct * 2.55)))
                self.wait(0.6)
                t1 = time.time()
                self.wait(0.5)
                cps = self.link.cps_between(t1, time.time()) or 0
                out.append((pct, abs(cps) * 60 / cpr))
                c = self.link.current_between(t1, time.time())
                if c:
                    cout.append((pct, c[1] if c[1] is not None else 0, c[0]))
                    self.plot2([{"name": "motor A fwd", "color": "#1f77b4", "xs": [p for p, _, _ in cur_f], "ys": [m for _, m, _ in cur_f], "style": "linepoints"},
                                {"name": "motor A rev", "color": "#d62728", "xs": [p for p, _, _ in cur_r], "ys": [m for _, m, _ in cur_r], "style": "linepoints"}],
                               title="No-load current", xlabel="power %", ylabel="A", xlim=(0, self.p["cap"]))
                self.progress(100 * (len(fwd) + len(rev)) / total)
                self.plot([{"name": "forward", "color": "#1f77b4", "xs": [p for p, _ in fwd], "ys": [r for _, r in fwd], "style": "linepoints"},
                           {"name": "reverse", "color": "#d62728", "xs": [p for p, _ in rev], "ys": [r for _, r in rev], "style": "linepoints"}],
                          title="Speed sweep - %s" % self.p["motor"], xlabel="power %", ylabel="RPM", xlim=(0, cap))
            self.link.send("S")
            self.wait(1.0)
        res = analyse_sweep(fwd, rev, cap)
        res.update({"fwd": fwd, "rev": rev, "cap": cap, "cur_fwd": cur_f, "cur_rev": cur_r})
        i60 = next((m for p, m, _ in cur_f if p == 60), None)
        res["noload_a_60"] = i60
        self.store("sweep", res)
        self.say("dead zone: starts at %s %% forward, %s %% reverse  (PWM_MIN about %d)\n"
                 "speed at %d %%: forward %.0f RPM, reverse %.0f RPM  (difference %.1f %%; compared at 60 %%)\n"
                 "straight-line fit: %.2f RPM per %%  ->  KFF about %.3f PWM per mm/s (mega_body uses 0.33)\n%s"
                 % (res["dead_f"], res["dead_r"], res["pwm_min"], 60, res["rpm_f"], res["rpm_r"], res["diff_pct"],
                    res["slope"], res["kff"] or 0,
                    ("no-load motor current at 60 %%: %.3f A" % i60) if i60 is not None else "(no current reading)"))

    # ---- 3 step
    def t_step(self):
        cpr, cap_pwm = self.p["cpr"], round(self.p["cap"] * 2.55)
        curves = {}
        for k, brake in enumerate((1, 0)):
            while not self.link.rd.empty():
                self.link.rd.get()
            self.link.send("R %d %d %d 800" % (cap_pwm, RUN_MS, brake))
            blk = self.link.rd.get(timeout=6)
            rpm = rpm_series(blk["counts"], blk["dt_ms"], cpr)
            curves["brake" if brake else "coast"] = rpm
            self.progress(50 * (k + 1))
            self.wait(0.8)
        t = [2 * i for i in range(len(curves["brake"]))]
        res = analyse_step(t, curves["brake"], curves["coast"], RUN_MS)
        res["t_ms"], res["rpm_brake"], res["rpm_coast"] = t, curves["brake"], curves["coast"]
        self.store("step", res)
        self.plot([{"name": "then brake", "color": "#1f77b4", "xs": t, "ys": curves["brake"]},
                   {"name": "then coast", "color": "#ff7f0e", "xs": t, "ys": curves["coast"]}],
                  title="Step response - %s (power on 0-%d ms)" % (self.p["motor"], RUN_MS), xlabel="time (ms)", ylabel="RPM")
        ms = lambda v: "%.0f ms" % v if v is not None else "more than %d ms" % (800 - RUN_MS)
        self.say("speed reached: %.0f RPM\ntime constant (63 %%): %.0f ms    to 90 %%: %.0f ms\n"
                 "stop time after power off: brake %s, coast %s\n"
                 % (res["steady"], res["tau_ms"], res["t90_ms"], ms(res["stop_brake_ms"]), ms(res["stop_coast_ms"])))

    # ---- 4 torque
    def t_torque(self):
        try:
            mass, rad, pct = float(self.p["mass"]), float(self.p["rad"]), float(self.p["tpow"])
        except ValueError:
            raise RuntimeError("mass, radius and power must be numbers")
        pct = min(pct, self.p["cap"])
        cpr = self.p["cpr"]
        torque_nm = mass / 1000 * G * rad / 1000
        self.link.send("Z")
        self.wait(0.2)
        self.link.send("P %d" % round(pct * 2.55))
        t0 = time.time()
        speeds, stalled, currents = [], False, []
        while time.time() - t0 < 2.0:
            self.wait(0.1)
            cps = self.link.cps_now(0.2) or 0
            rpm = cps * 60 / cpr
            speeds.append((time.time() - t0, rpm))
            c = self.link.current_now(0.2)
            if c and c[1] is not None:
                currents.append((time.time() - t0, c[1]))
            self.progress(100 * (time.time() - t0) / 2.0)
            if time.time() - t0 > 0.6 and all(abs(r) < 3 for _, r in speeds[-4:]):
                stalled = True
                break
        self.link.send("S")
        run = [r for tt, r in speeds if tt > 0.5]
        rpm = sorted(run)[len(run) // 2] if run else 0
        crun = [c for tt, c in currents if tt > 0.5]
        i_meas = sorted(crun)[len(crun) // 2] if crun else None
        r = self.results.get(self.p["motor"], {})
        pts = r.get("torque", {}).get("points", [])
        pts.append({"mass_g": mass, "radius_mm": rad, "power_pct": pct, "torque_nm": torque_nm,
                    "torque_kgcm": torque_nm / G * 100, "rpm": 0 if stalled else rpm, "stalled": stalled,
                    "current_a": i_meas if i_meas is not None else self.p["i_load"],
                    "current_measured": i_meas is not None})
        res = analyse_torque(pts, r.get("sweep"), pct)
        res.update(analyse_kt(pts, r.get("sweep"), pct))
        res["points"] = pts
        self.store("torque", res)
        self.plot([{"name": "measured", "color": "#2ca02c", "xs": [p["torque_kgcm"] for p in pts],
                    "ys": [p["rpm"] for p in pts], "style": "points"},
                   {"name": "fit", "color": "#888", "xs": res.get("fit_x", []), "ys": res.get("fit_y", []), "dash": True}],
                  title="Speed vs torque - %s at %d %%" % (self.p["motor"], pct), xlabel="torque (kg·cm)", ylabel="RPM")
        cpts = [p for p in pts if isinstance(p.get("current_a"), (int, float))]
        self.plot2([{"name": "motor A", "color": "#d62728", "xs": [p["torque_kgcm"] for p in cpts],
                     "ys": [p["current_a"] for p in cpts], "style": "points"},
                    {"name": "Kt fit", "color": "#888", "xs": res.get("kt_fit_x", []), "ys": res.get("kt_fit_y", []), "dash": True}],
                   title="Estimated current vs torque", xlabel="torque (kg·cm)", ylabel="A")
        lines = ["load %.0f g on %.1f mm radius = %.3f kg·cm (%.1f mN·m)" % (mass, rad, torque_nm / G * 100, torque_nm * 1000),
                 "STALLED (motor could not lift it)" if stalled else "lifted at %.0f RPM" % rpm]
        if i_meas is not None:
            lines.append("motor current %.3f A%s" % (i_meas, " (stall current)" if stalled else ""))
        lines.append("")
        lines.append(("stall torque at %d %% from the speed line: %.2f kg·cm (%.0f mN·m)" % (pct, res["stall_kgcm"], res["stall_kgcm"] * G * 10))
                     if res.get("stall_kgcm") else "add more weights (and run the speed sweep) for the stall-torque estimate")
        if res.get("kt"):
            lines.append("torque constant Kt %.0f mN·m per A (from current vs torque); no-load current %.3f A"
                         % (res["kt"] * 1000, res["i0"]))
            if res.get("stall_kgcm_from_current"):
                lines.append("stall torque from the measured stall current: %.2f kg·cm" % res["stall_kgcm_from_current"])
        self.say("\n".join(lines))

    def clear_torque(self):
        r = self.results.get(self.motor())
        if r and "torque" in r:
            del r["torque"]
            with open(os.path.join(RESULTS, self.motor() + ".json"), "w") as f:
                json.dump(r, f, indent=1)
            self.refresh_compare()

    # ---- 5 steadiness
    def t_steady(self):
        cpr = self.p["cpr"]
        self.link.send("P %d" % round(50 * 2.55))
        self.wait(1.0)
        t0 = time.time()
        xs, ys = [], []
        while time.time() - t0 < 10:
            self.wait(0.1)
            cps = self.link.cps_now(0.1)
            if cps is not None:
                xs.append(time.time() - t0)
                ys.append(abs(cps) * 60 / cpr)
            self.progress(10 * (time.time() - t0))
            self.plot([{"name": "RPM", "color": "#9467bd", "xs": xs, "ys": ys}],
                      title="Steadiness at 50 %% - %s" % self.p["motor"], xlabel="time (s)", ylabel="RPM", xlim=(0, 10))
        self.link.send("S")
        m = sum(ys) / len(ys)
        sd = (sum((y - m) ** 2 for y in ys) / len(ys)) ** 0.5
        res = {"mean": m, "std": sd, "wobble_pct": 100 * sd / m if m else 0, "min": min(ys), "max": max(ys), "t": xs, "rpm": ys}
        c = self.link.current_between(t0, time.time())
        if c and c[1] is not None:
            res["current_a"] = c[1]
        self.store("steady", res)
        self.say("mean %.0f RPM, wobble %.1f %% (std), min %.0f, max %.0f\n%s%s"
                 % (m, res["wobble_pct"], res["min"], res["max"],
                    "ok" if res["wobble_pct"] < 5 else "high: gearbox wear, a bad spot, or encoder noise",
                    ("\nmotor current at 50 %%: %.3f A" % res["current_a"]) if "current_a" in res else ""))

    def save_current(self):
        p = self.snapshot()
        self.store("current", {"no_load_a": p["i_noload"], "load_a": p["i_load"]}, p)
        self.say("current readings saved for %s" % p["motor"])

    # ------------------------------------------------------------------ compare
    def load_all(self):
        self.results = {}
        if os.path.isdir(RESULTS):
            for fn in sorted(os.listdir(RESULTS)):
                if fn.endswith(".json"):
                    try:
                        with open(os.path.join(RESULTS, fn)) as f:
                            d = json.load(f)
                        self.results[d.get("motor", fn[:-5])] = d
                    except Exception:
                        pass

    def summary(self):
        rows = []
        for m, r in sorted(self.results.items()):
            sw, st, tq, sd, en = (r.get(k, {}) for k in ("sweep", "step", "torque", "steady", "encoder"))
            rows.append({"motor": m, "cpr": en.get("cpr"), "dead": sw.get("dead_f"), "rpm_f": sw.get("rpm_f"),
                         "rpm_r": sw.get("rpm_r"), "diff": sw.get("diff_pct"), "tau": st.get("tau_ms"),
                         "stop": st.get("stop_brake_ms"), "stall": tq.get("stall_kgcm"), "wobble": sd.get("wobble_pct"),
                         "i0": sw.get("noload_a_60"), "istall": tq.get("stall_current_a"),
                         "kt": (tq.get("kt") * 1000) if tq.get("kt") else None,
                         "vbat": r.get("vbat"), "pwm_min": sw.get("pwm_min"), "kff": sw.get("kff")})
        return rows

    def refresh_compare(self):
        if not hasattr(self, "table"):
            return
        self.table.delete(*self.table.get_children())
        rows = self.summary()
        fmt = lambda v, f="%.0f": "-" if v is None else (f % v if isinstance(v, (int, float)) else str(v))
        for r in rows:
            self.table.insert("", "end", iid=r["motor"], values=(
                r["motor"], fmt(r["cpr"]), fmt(r["dead"]), fmt(r["rpm_f"]), fmt(r["rpm_r"]), fmt(r["diff"], "%.1f"),
                fmt(r["tau"]), fmt(r["stop"]), fmt(r["stall"], "%.2f"), fmt(r["wobble"], "%.1f"), fmt(r["i0"], "%.3f"),
                fmt(r["istall"], "%.2f"), fmt(r["kt"], "%.0f"), fmt(r["vbat"], "%.1f")))
        series_s, series_t = [], []
        for k, (m, r) in enumerate(sorted(self.results.items())):
            col = COLORS[k % len(COLORS)]
            sw = r.get("sweep")
            if sw:
                series_s.append({"name": m, "color": col, "xs": [p for p, _ in sw["fwd"]], "ys": [v for _, v in sw["fwd"]]})
                series_s.append({"color": col, "xs": [p for p, _ in sw["rev"]], "ys": [v for _, v in sw["rev"]], "style": "none", "dash": True})
            tq = r.get("torque")
            if tq and tq.get("points"):
                series_t.append({"name": m, "color": col, "xs": [p["torque_kgcm"] for p in tq["points"]],
                                 "ys": [p["rpm"] for p in tq["points"]], "style": "points"})
                if tq.get("fit_x"):
                    series_t.append({"color": col, "xs": tq["fit_x"], "ys": tq["fit_y"], "style": "none", "dash": True})
        self.cmp_sweep.set(series_s)
        self.cmp_torque.set(series_t)
        self.pair_lbl.config(text=best_pair_text(self.results))

    def delete_selected(self):
        sel = self.table.selection()
        if sel and messagebox.askyesno("Delete", "Delete all saved results of %s?" % sel[0]):
            try:
                os.remove(os.path.join(RESULTS, sel[0] + ".json"))
            except OSError:
                pass
            self.results.pop(sel[0], None)
            self.refresh_compare()

    def export_csv(self):
        path = os.path.join(RESULTS, "n20_summary.csv")
        rows = self.summary()
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["motor"])
            w.writeheader()
            w.writerows(rows)
        messagebox.showinfo("Export", "Saved %s" % path)

    def export_png(self):
        path = os.path.join(RESULTS, "n20_report.png")
        try:
            export_report_png(self.results, path)
            messagebox.showinfo("Export", "Saved %s" % path)
        except ImportError:
            ps = os.path.join(RESULTS, "n20_report_sweep.ps")
            self.cmp_sweep.postscript(file=ps)
            messagebox.showinfo("Export", "matplotlib is not installed, so the charts were saved as PostScript:\n%s\n\n"
                                "For a PNG report: pip install matplotlib, then export again." % ps)

    def on_close(self):
        try:
            self.link.close()
        finally:
            self.destroy()


# =============================================================================================== analysis
def analyse_sweep(fwd, rev, cap):
    def dead(pts):
        for p, r in pts:
            if r > 5:
                return p
        return None

    at = lambda pts, pct: next((r for p, r in pts if p == pct), pts[-1][1] if pts else 0)
    rf = at(fwd, 60)                                    # compare all motors at the same power (60 %)
    rr = at(rev, 60)
    fit = linfit([p for p, r in fwd if r > 10], [r for p, r in fwd if r > 10])
    slope, p0 = (fit[1], -fit[0] / fit[1]) if fit and fit[1] else (0, 0)
    kff = 2.55 / (slope / 60 * math.pi * WHEEL_D_MM) if slope else None
    return {"dead_f": dead(fwd), "dead_r": dead(rev), "rpm_f": rf, "rpm_r": rr,
            "diff_pct": 100 * abs(rf - rr) / max(rf, rr, 1), "slope": slope, "p0": p0,
            "pwm_min": round(max(0, p0) * 2.55), "kff": kff}


def analyse_step(t, brake, coast, run_ms=300):
    on = [v for tt, v in zip(t, brake) if run_ms - 100 <= tt <= run_ms]
    steady = sum(on) / len(on) if on else 0

    def first(ts, vs, cond, after=0):
        for tt, v in zip(ts, vs):
            if tt >= after and cond(v):
                return tt
        return None

    tau = first(t, brake, lambda v: v >= 0.632 * steady) or 0
    t90 = first(t, brake, lambda v: v >= 0.9 * steady) or 0
    sb = first(t, brake, lambda v: abs(v) < 0.05 * steady, run_ms + 4)
    sc = first(t, coast, lambda v: abs(v) < 0.05 * steady, run_ms + 4)
    return {"steady": steady, "tau_ms": tau, "t90_ms": t90,
            "stop_brake_ms": (sb - run_ms) if sb else None, "stop_coast_ms": (sc - run_ms) if sc else None}


def analyse_torque(pts, sweep, pct):
    xs = [p["torque_kgcm"] for p in pts if not p["stalled"] and abs(p["power_pct"] - pct) < 1]
    ys = [p["rpm"] for p in pts if not p["stalled"] and abs(p["power_pct"] - pct) < 1]
    if sweep:                                           # no-load point from the sweep at the same power
        near = [r for p, r in sweep["fwd"] if abs(p - pct) < 2.6]
        if near:
            xs, ys = xs + [0.0], ys + [near[0]]
    out = {"power_pct": pct}
    fit = linfit(ys, xs) if len(xs) >= 2 else None      # torque = a + b * rpm -> stall torque = a (rpm 0)
    if fit and fit[1] < 0:
        out["stall_kgcm"] = fit[0]
        rpm0 = -fit[0] / fit[1]
        out["fit_x"] = [0, fit[0]]
        out["fit_y"] = [rpm0, 0]
    stalls = [p["torque_kgcm"] for p in pts if p["stalled"] and abs(p["power_pct"] - pct) < 1]
    if stalls:
        out["stalled_at_kgcm"] = min(stalls)
    return out


def analyse_kt(pts, sweep, pct):
    """Torque constant from estimated motor current: torque = Kt * (I - I0). Uses the weight points with a measured
    current (+ the no-load current from the sweep). Stall torque from the stall current, if a point stalled."""
    # only points where the weight was lifted: at a stall the weight is heavier than the motor torque
    use = [p for p in pts if p.get("current_measured") and not p.get("stalled") and abs(p["power_pct"] - pct) < 1]
    xs = [p["current_a"] for p in use]
    ys = [p["torque_nm"] for p in use]
    if sweep and sweep.get("cur_fwd"):
        near = [m for p, m, _ in sweep["cur_fwd"] if abs(p - pct) < 2.6]
        if near:
            xs, ys = xs + [near[0]], ys + [0.0]
    out = {}
    stalls = [p["current_a"] for p in pts if p.get("stalled") and p.get("current_measured")]
    if stalls:
        out["stall_current_a"] = max(stalls)
    fit = linfit(xs, ys) if len(xs) >= 2 else None
    if fit and fit[1] > 0:
        kt, i0 = fit[1], -fit[0] / fit[1]
        out["kt"], out["i0"] = kt, i0
        top = max(xs + stalls)
        out["kt_fit_x"] = [0, (top - i0) * kt / G * 100]
        out["kt_fit_y"] = [i0, top]
        if stalls:
            out["stall_kgcm_from_current"] = kt * (max(stalls) - i0) / G * 100
    return out


def best_pair_text(results):
    ms = [m for m, r in results.items() if r.get("sweep")]
    if len(ms) < 2:
        return "  Compare: run the speed sweep (test 2) on at least two motors to find the best-matched left/right pair."
    best = None
    for i in range(len(ms)):
        for j in range(i + 1, len(ms)):
            a, b = results[ms[i]]["sweep"], results[ms[j]]["sweep"]
            fa, fb = dict(a["fwd"]), dict(b["fwd"])
            common = [p for p in fa if p in fb]
            if not common:
                continue
            top = max(max(fa.values()), max(fb.values()), 1)
            d = (sum((fa[p] - fb[p]) ** 2 for p in common) / len(common)) ** 0.5 / top * 100
            ta, tb = results[ms[i]].get("step", {}).get("tau_ms"), results[ms[j]].get("step", {}).get("tau_ms")
            if ta and tb:
                d += abs(ta - tb) / max(ta, tb) * 20
            if best is None or d < best[0]:
                best = (d, ms[i], ms[j])
    if not best:
        return ""
    d, a, b = best
    sa, sb = results[a]["sweep"], results[b]["sweep"]
    ca = results[a].get("encoder", {}).get("cpr")
    cb = results[b].get("encoder", {}).get("cpr")
    cpr = ((ca or DEFAULT_CPR) + (cb or DEFAULT_CPR)) / 2
    kffs = [k for k in (sa.get("kff"), sb.get("kff")) if k]
    txt = ("  Best-matched pair for left / right: %s + %s  (speed curves differ by %.1f %%%s)\n"
           "  Suggested mega_body.ino values for this pair:  ENC_CPR = %.0f%s   PWM_MIN = %d   KFF = %s\n"
           "  (also put ENC_CPR in firmware/esp32s3_brain/config.h; spare motors: keep the others)"
           % (a, b, d, ", time constants included" if results[a].get("step") and results[b].get("step") else "",
              cpr, "" if ca and cb else " (default: run test 1 on both)", max(sa.get("pwm_min", 18), sb.get("pwm_min", 18)),
              ("%.3f" % (sum(kffs) / len(kffs))) if kffs else "-"))
    return txt


def export_report_png(results, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 2, figsize=(13, 9))
    for k, (m, r) in enumerate(sorted(results.items())):
        col = COLORS[k % len(COLORS)]
        if r.get("sweep"):
            sw = r["sweep"]
            ax[0, 0].plot([p for p, _ in sw["fwd"]], [v for _, v in sw["fwd"]], "-o", ms=3, color=col, label=m)
            ax[0, 0].plot([p for p, _ in sw["rev"]], [v for _, v in sw["rev"]], "--", color=col)
        if r.get("step"):
            st = r["step"]
            ax[0, 1].plot(st["t_ms"], st["rpm_brake"], color=col, label=m)
        if r.get("torque") and r["torque"].get("points"):
            tq = r["torque"]
            ax[1, 0].plot([p["torque_kgcm"] for p in tq["points"]], [p["rpm"] for p in tq["points"]], "o", color=col, label=m)
            if tq.get("fit_x"):
                ax[1, 0].plot(tq["fit_x"], tq["fit_y"], "--", color=col)
        if r.get("steady"):
            ax[1, 1].plot(r["steady"]["t"], r["steady"]["rpm"], color=col, label=m)
    for a, t, xl in ((ax[0, 0], "Speed sweep (fwd solid, rev dashed)", "power %"), (ax[0, 1], "Step response (then brake)", "time ms"),
                     (ax[1, 0], "Speed vs torque", "torque kg·cm"), (ax[1, 1], "Steadiness at 50 %", "time s")):
        a.set_title(t)
        a.set_xlabel(xl)
        a.set_ylabel("RPM")
        a.grid(alpha=0.3)
        a.legend(fontsize=8)
    fig.suptitle("GuardianBot N20 motors\n" + best_pair_text(results).replace("  ", " ").strip(), fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    App().mainloop()
