"""
perfroute.py - wire router + drawings for single-dot (pad-per-hole) perfboards.

Used by perf_deck_v45.py (the 9 x 15 cm mid deck under the Mega) and s3_carrier.py (the ESP32-S3 carrier).

How the wires are laid out
    * Every wire is an insulated wire (or a bare tinned wire for very short runs) on the SOLDER side.
    * Wires run in the gaps BETWEEN the pad rows/columns (a half-pitch grid), so a wire never covers an empty pad
      and never touches another net's pad. Only its two ends go into pads.
    * Wires of different nets never share a gap if it can be avoided; they may cross (they are insulated).
    * Pins that sit next to each other (one pitch apart) on the same net get a SOLDER BRIDGE instead of a wire.

Board description (a plain object with these attributes):
    P          pitch (2.54)
    OX, OY     page position (mm) of grid point (u=0, v=0); page = TOP view, x right, y up (= robot front)
    U, V       (u_min, u_max), (v_min, v_max): the hole grid
    parts      [(ref, kind, [(u, v, net), ...], note)]   kind: hdr / res / cer / to92 / sock / pin
    fixed      [(u, v, net, label)]   pins soldered to the board that are not "parts" (Mega header pins ...)
    allowed(px, py) -> bool           page point (TOP view) is on the board and not in a hole / cut-out
    hole_name(u, v) -> str
    steps      [(title, [net, ...])]  soldering order; every net must be in exactly one step
"""
import heapq
import math

COL = {"GND": "#222222", "+5V": "#d62728", "+5V5": "#ff7f0e", "VBAT": "#9467bd", "VMOT": "#8c564b",
       "+3V3": "#e377c2", "SDA": "#c9a400", "SCL": "#2ca02c"}
POWER = ("GND", "+5V", "+5V5", "VBAT", "VMOT", "+3V3")


def net_colour(n):
    return COL.get(n, "#1f77b4")


def wire_colour_name(n):
    return {"GND": "black", "+5V": "red", "+5V5": "orange", "VBAT": "purple", "VMOT": "brown", "+3V3": "pink",
            "SDA": "yellow", "SCL": "green"}.get(n, "blue / any")


# ------------------------------------------------------------------ nets and wires
def collect(board):
    """net -> [(u, v, label)]"""
    nets = {}
    for ref, kind, pins, note in board.parts:
        for i, (u, v, n) in enumerate(pins):
            nets.setdefault(n, []).append((u, v, "%s.%d" % (ref, i + 1)))
    for u, v, n, lab in board.fixed:
        nets.setdefault(n, []).append((u, v, lab))
    return nets


def mst(pts):
    """Prim, Manhattan distance, on (u, v) points -> [(i, j)]"""
    if len(pts) < 2:
        return []
    inn, edges = {0}, []
    while len(inn) < len(pts):
        best = None
        for i in inn:
            for j in range(len(pts)):
                if j not in inn:
                    d = abs(pts[i][0] - pts[j][0]) + abs(pts[i][1] - pts[j][1])
                    if best is None or d < best[0]:
                        best = (d, i, j)
        inn.add(best[2])
        edges.append((best[1], best[2]))
    return edges


def _isint(x):
    return abs(x - round(x)) < 1e-6


class Router:
    def __init__(self, board):
        self.b = board
        self.P = board.P
        self.a0, self.a1 = 2 * board.U[0] - 1, 2 * board.U[1] + 1
        self.b0, self.b1 = 2 * board.V[0] - 1, 2 * board.V[1] + 1
        self.ok = {}
        for a in range(self.a0, self.a1 + 1):
            for c in range(self.b0, self.b1 + 1):
                self.ok[(a, c)] = board.allowed(*self.node_mm(a, c))
        self.edge_use = {}          # frozenset(node, node) -> net
        self.node_use = {}          # node -> set(nets)
        self.pad_nodes = set()      # every pin node (all nets) - wires never pass over them
        for u, v in getattr(board, "mech", ()):
            self.pad_nodes.add((2 * int(round(u)), 2 * int(round(v))))
        for n, pts in collect(board).items():
            for u, v, _ in pts:
                if _isint(u) and _isint(v):
                    self.pad_nodes.add((2 * int(round(u)), 2 * int(round(v))))

    def node_mm(self, a, c):
        return self.b.OX + a * self.P / 2, self.b.OY + c * self.P / 2

    def term(self, u, v):
        """grid node of a pin; off-grid pins (slot) -> nearest free gap node + a straight stub"""
        if _isint(u) and _isint(v):
            return (2 * int(round(u)), 2 * int(round(v))), None
        px, py = self.b.OX + u * self.P, self.b.OY + v * self.P
        best = None
        for (a, c), good in self.ok.items():
            if good and a % 2 and c % 2:
                x, y = self.node_mm(a, c)
                d = math.hypot(x - px, y - py)
                if best is None or d < best[0]:
                    best = (d, (a, c))
        return best[1], (px, py)

    def route(self, s, t, net):
        """A* with bend cost from node s to node t. Returns the node list."""
        dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))

        def h(n):
            return abs(n[0] - t[0]) + abs(n[1] - t[1])

        start = (s, None)
        g = {start: 0.0}
        prev = {}
        pq = [(h(s), 0.0, s, None)]
        while pq:
            f, gc, n, d = heapq.heappop(pq)
            if n == t:
                path = [n]
                key = (n, d)
                while key in prev:
                    key = prev[key]
                    path.append(key[0])
                return path[::-1]
            if gc > g.get((n, d), 1e18):
                continue
            for dd in dirs:
                m = (n[0] + dd[0], n[1] + dd[1])
                if not self.ok.get(m):
                    continue
                along_a = dd[0] != 0
                # a run along a needs an odd c (a gap between pad columns), along c an odd a; pads only as end stubs
                gap = (n[1] % 2 == 1) if along_a else (n[0] % 2 == 1)
                if not gap and n != s and m != t:
                    continue
                if m in self.pad_nodes and m != t:
                    continue
                if n in self.pad_nodes and n != s:
                    continue
                cost = 1.0
                if d is not None and d != dd:
                    cost += 3.0
                e = frozenset((n, m))
                other = self.edge_use.get(e)
                if other is not None:
                    cost += 0.6 if other == net else 30.0
                if any(x != net for x in self.node_use.get(m, ())):
                    cost += 2.0
                ng = gc + cost
                key = (m, dd)
                if ng < g.get(key, 1e18):
                    g[key] = ng
                    prev[key] = (n, d)
                    heapq.heappush(pq, (ng + h(m), ng, m, dd))
        return None

    def mark(self, path, net):
        for x, y in zip(path, path[1:]):
            self.edge_use[frozenset((x, y))] = net
        for n in path:
            self.node_use.setdefault(n, set()).add(net)


def build_wires(board):
    """-> list of dicts: no, step, net, a, b (labels), ha, hb (hole names), kind wire/bridge, pts (page mm), len_mm"""
    nets = collect(board)
    step_of = {}
    for i, (title, ns) in enumerate(board.steps):
        for n in ns:
            if n in step_of:
                raise SystemExit("net %s in two steps" % n)
            step_of[n] = i
    missing = [n for n, p in nets.items() if len(p) > 1 and n not in step_of]
    if missing:
        raise SystemExit("nets without a step: %s" % missing)
    R = Router(board)
    jobs = []
    for n, p in nets.items():
        if len(p) < 2:
            continue
        for i, j in mst([(u, v) for u, v, _ in p]):
            jobs.append((step_of[n], n, p[i], p[j]))

    def manh(j):
        return abs(j[2][0] - j[3][0]) + abs(j[2][1] - j[3][1])
    # bridges first (they block their gap), then per step: power nets first, short wires first
    jobs.sort(key=lambda j: (manh(j) > 1.01, j[0], j[1] not in POWER, manh(j)))
    out = []
    for st, n, A, B in jobs:
        (ua, va, la), (ub, vb, lb) = A, B
        na, stub_a = R.term(ua, va)
        nb, stub_b = R.term(ub, vb)
        bridge = _isint(ua) and _isint(va) and _isint(ub) and _isint(vb) and abs(ua - ub) + abs(va - vb) < 1.01
        if bridge:
            path = [na, ((na[0] + nb[0]) // 2, (na[1] + nb[1]) // 2), nb]
        else:
            path = R.route(na, nb, n)
            if path is None:
                raise SystemExit("no route for %s %s -> %s" % (n, la, lb))
        R.mark(path, n)
        pts = [R.node_mm(*x) for x in path]
        if stub_a:
            pts.insert(0, stub_a)
        if stub_b:
            pts.append(stub_b)
        pts = simplify(pts)
        L = sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(pts, pts[1:]))
        out.append(dict(step=st, net=n, a=la, b=lb, ha=board.hole_name(ua, va), hb=board.hole_name(ub, vb),
                        kind="bridge" if bridge else "wire", pts=pts, len_mm=L))
    out.sort(key=lambda w: (w["step"], w["kind"] != "bridge", w["net"] not in POWER, w["net"], w["len_mm"]))
    nw = nb = 0
    for w in out:
        if w["kind"] == "bridge":
            nb += 1
            w["no"] = "B%d" % nb
        else:
            nw += 1
            w["no"] = nw
    return out


def simplify(pts):
    """drop points in the middle of straight runs"""
    o = [pts[0]]
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = o[-1], pts[i], pts[i + 1]
        if abs((x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)) > 1e-6:
            o.append(pts[i])
    o.append(pts[-1])
    return o


# ------------------------------------------------------------------ drawing
def draw_board(ax, board, side, wires=(), hi_step=None, labels=True, numbers=True, pin_labels=True):
    """side: 'top' or 'bottom' (mirrored left-right, as seen when soldering).
    wires: all wires; those in hi_step are drawn bold with numbers, earlier steps grey, later ones hidden.
    hi_step None = draw every wire in colour (overview)."""
    import matplotlib.patches as mp
    s = -1 if side == "bottom" else 1
    P = board.P

    def pg(x, y):
        return (x * s, y)

    def upg(u, v):
        return pg(board.OX + u * P, board.OY + v * P)

    board.draw_outline(ax, pg)
    # empty pads
    used = set()
    for ref, kind, pins, note in board.parts:
        for u, v, n in pins:
            used.add((round(u, 3), round(v, 3)))
    for u, v, n, lab in board.fixed:
        used.add((round(u, 3), round(v, 3)))
    for u, v in getattr(board, "mech", ()):
        used.add((round(u, 3), round(v, 3)))
    for u in range(board.U[0], board.U[1] + 1):
        for v in range(board.V[0], board.V[1] + 1):
            px, py = board.OX + u * P, board.OY + v * P
            if board.allowed(px, py) and (u, v) not in used:
                ax.add_patch(mp.Circle(pg(px, py), 0.42, fc="#e4e4e4", ec="#c8c8c8", lw=0.2))
    # wires under the pins
    if side == "bottom":
        for w in wires:
            if hi_step is not None and w["step"] > hi_step:
                continue
            cur = hi_step is None or w["step"] == hi_step
            xs, ys = zip(*[pg(x, y) for x, y in w["pts"]])
            if w["kind"] == "bridge":
                ax.plot(xs, ys, color=net_colour(w["net"]) if cur else "#bbbbbb", lw=3.2 if cur else 2.0,
                        solid_capstyle="round", zorder=3)
            else:
                ax.plot(xs, ys, color=net_colour(w["net"]) if cur else "#b3b3b3",
                        lw=(1.15 if w["net"] in COL else 0.9) if cur else 0.5, solid_joinstyle="round",
                        solid_capstyle="round", zorder=3 if cur else 2)
    # fixed pins (Mega / S3 header pins)
    board.draw_fixed(ax, pg, upg, labels and pin_labels)
    # parts
    for ref, kind, pins, note in board.parts:
        ps = [upg(u, v) for u, v, _ in pins]
        if kind in ("hdr", "pin", "sock"):
            for (px, py), (u, v, n) in zip(ps, pins):
                fc = "#fff3c4" if kind == "sock" else "#f7f7f7"
                ax.add_patch(mp.Rectangle((px - 1.2, py - 1.2), 2.4, 2.4, fc=fc, ec="k", lw=0.4, zorder=4))
                ax.add_patch(mp.Circle((px, py), 0.5, fc=net_colour(n), ec="none", zorder=5))
            if labels:
                xs, ys = [p[0] for p in ps], [p[1] for p in ps]
                if max(ys) - min(ys) > 1:
                    ax.text(max(xs) + 1.7 if s > 0 else min(xs) - 1.7, (max(ys) + min(ys)) / 2, ref, fontsize=4.4,
                            va="center", ha="left" if s > 0 else "right", rotation=90, zorder=6, weight="bold")
                else:
                    ax.text((max(xs) + min(xs)) / 2, max(ys) + 1.55, ref, fontsize=4.4, ha="center", zorder=6,
                            weight="bold")
                # pin-1 mark
                ax.add_patch(mp.Rectangle((ps[0][0] - 1.2, ps[0][1] - 1.2), 2.4, 2.4, fill=False, ec="#d00",
                                          lw=0.6, zorder=6))
        else:
            (ax_, ay_), (bx_, by_) = ps[0], ps[-1]
            fc = {"res": "#e8d3a8", "cer": "#f0c060", "to92": "#333333"}[kind]
            mx_, my_ = (ax_ + bx_) / 2, (ay_ + by_) / 2
            horiz = abs(bx_ - ax_) >= abs(by_ - ay_)
            Lspan = max(abs(bx_ - ax_), abs(by_ - ay_))
            w = Lspan * (0.6 if kind == "res" else 1.0) + (1.0 if kind != "res" else 0.4)
            ww, hh = (w, 1.8) if horiz else (1.8, w)
            ax.plot([ax_, bx_], [ay_, by_], color="#777", lw=0.5, zorder=4,
                    ls="-" if side == "top" else (0, (2, 1)))
            ax.add_patch(mp.FancyBboxPatch((mx_ - ww / 2, my_ - hh / 2), ww, hh, boxstyle="round,pad=0.2", fc=fc,
                                           ec="k", lw=0.4, zorder=4, alpha=1 if side == "top" else 0.35))
            for (px, py), (u, v, n) in zip(ps, pins):
                ax.add_patch(mp.Circle((px, py), 0.5, fc=net_colour(n), ec="k", lw=0.2, zorder=5))
            if kind == "to92" and horiz:
                # the flat face is on the BACK side (page down = robot rear in both views)
                yf = my_ - hh / 2 - 0.35
                ax.plot([mx_ - ww / 2, mx_ + ww / 2], [yf, yf], color="#d00000", lw=1.6, zorder=6,
                        solid_capstyle="butt")
                if labels:
                    ax.text(mx_, yf - 0.5, "flat", fontsize=3.0, ha="center", va="top",
                            color="#d00000", zorder=6)
            if labels:
                ax.text(mx_, my_, "%s %s" % (ref, note.split(":")[0]) if kind != "to92" else ref, fontsize=3.2,
                        ha="center", va="center", rotation=0 if horiz else 90, zorder=6,
                        color="w" if (kind == "to92" and side == "top") else "k")
    # wire numbers on top of everything
    if side == "bottom" and numbers:
        for w in wires:
            if w["kind"] != "wire":
                continue
            if hi_step is not None and w["step"] != hi_step:
                continue
            x, y = label_point(w["pts"])
            ax.text(*pg(x, y), str(w["no"]), fontsize=4.6, ha="center", va="center", zorder=8, color="k",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=net_colour(w["net"]), lw=0.7))


def label_point(pts):
    """middle of the longest segment"""
    best = None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if best is None or L > best[0]:
            best = (L, ((x0 + x1) / 2, (y0 + y1) / 2))
    return best[1]


def legend(ax, x, y, nets_used, fs=8, dx=26):
    items = [(n, t) for n, t in (("GND", "GND"), ("+5V", "+5V logic"), ("+5V5", "+5V5 servos"), ("VBAT", "battery"),
                                 ("VMOT", "motor 7.4 V"), ("+3V3", "+3V3 (S3)"), ("SDA", "SDA"), ("SCL", "SCL"))
             if n in nets_used] + [("x", "signal")]
    for i, (n, t) in enumerate(items):
        ax.plot([x + i * dx, x + i * dx + 5], [y, y], color=net_colour(n), lw=2)
        ax.text(x + i * dx + 6, y - 0.8, t, fontsize=fs, va="center")
    i = len(items)
    ax.add_patch(__import__("matplotlib.patches", fromlist=["Rectangle"]).Rectangle(
        (x + i * dx - 1.2, y - 1.2), 2.4, 2.4, fill=False, ec="#d00", lw=1))
    ax.text(x + i * dx + 2.5, y - 0.8, "pin 1", fontsize=fs, va="center")


def write_list(path, board, wires, title, intro):
    L = ["# " + title, ""] + intro + [""]
    total_len = 0.0
    for st, (stitle, ns) in enumerate(board.steps):
        ws = [w for w in wires if w["step"] == st]
        if not ws:
            continue
        nb = sum(1 for w in ws if w["kind"] == "bridge")
        L += ["## Step %d – %s (%d wires%s)" % (st + 1, stitle, len(ws) - nb, (", %d solder bridge" % nb + ("s" if nb > 1 else "")) if nb else ""),
              "", "| ✓ | No. | Net | From | To | Cut (mm) | Wire |", "|---|---|---|---|---|---|---|"]
        for w in ws:
            if w["kind"] == "bridge":
                L.append("| ☐ | %s | %s | %s **%s** | %s **%s** | – | solder bridge (blob of solder or a bit of a cut-off lead) |"
                         % (w["no"], w["net"], w["a"], w["ha"], w["b"], w["hb"]))
            else:
                cut = int(5 * math.ceil((w["len_mm"] + 12) / 5))
                total_len += cut
                L.append("| ☐ | %d | %s | %s **%s** | %s **%s** | %d | %s |"
                         % (w["no"], w["net"], w["a"], w["ha"], w["b"], w["hb"], cut, wire_colour_name(w["net"])))
        L.append("")
    nw = sum(1 for w in wires if w["kind"] == "wire")
    nb = sum(1 for w in wires if w["kind"] == "bridge")
    L += ["Total: **%d wires** (about %.1f m of wire, cut lengths include 6 mm stripped at each end) and **%d solder bridges**."
          % (nw, total_len / 1000.0, nb), ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
