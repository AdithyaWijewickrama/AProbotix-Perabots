"""
make_arena_dimensions.py - GuardianBot: dimensioned drawing of the full PeraBots 2026 Final Round arena.

  arena_dimensions.pdf   5 A3 pages: overview, Section 1, Section 2 (maze), Section 3 (board), coordinate table
  arena_dimensions.png   the overview page as a picture

Sources: rulebook 2.1 + Figure 1 (sizes) and simulation/protos/Arena.proto (positions; the brain and the Webots
model use the same numbers). Drawn the same way round as rulebook Figure 1: Section 1 on the left, START bottom-left.

Frame used in the firmware / Arena.proto (metres), shown on every page:
  x = 0 .. 2.44  along the 244 cm side, x = 0 at the END-side (top) wall, x = 2.44 at the START-side (bottom) wall
  y = 0 .. 3.66  along the 366 cm side, y = 0 at the Section 1 end wall (left)
  The brain's Section 1 map uses the same x / y.
Run: python make_arena_dimensions.py   (needs matplotlib)
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
W = 2.44                                   # arena width (x), m
RED, BLUE, GREEN, BLK, WALL, DIM = "#d01010", "#1030c8", "#10a030", "#111111", "#555555", "#b03000"
S2F = "#2a2a2a"                            # Section 2 floor (shown dark grey so the walls read)


def P(x, y):                               # firmware (x, y) m -> drawing (u, v) cm
    return y * 100.0, (W - x) * 100.0


def box(ax, cx, cy, sx, sy, color, z=2, **kw):
    u, v = P(cx, cy)
    ax.add_patch(Rectangle((u - sy * 50, v - sx * 50), sy * 100, sx * 100, color=color, lw=0, zorder=z, **kw))


def txt(ax, x, y, s, size=7, color="k", **kw):
    u, v = P(x, y)
    kw.setdefault("ha", "center"); kw.setdefault("va", "center")
    ax.text(u, v, s, fontsize=size, color=color, zorder=9, **kw)


def dim(ax, a, b, label, off=(0, 0), size=8, color=DIM, ext=True):
    """dimension arrow between firmware points a and b, shifted by off (cm in drawing units)"""
    (u0, v0), (u1, v1) = P(*a), P(*b)
    du, dv = off
    ax.annotate("", xy=(u1 + du, v1 + dv), xytext=(u0 + du, v0 + dv),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.7, shrinkA=0, shrinkB=0), zorder=8)
    if ext and (du or dv):
        for (u, v) in ((u0, v0), (u1, v1)):
            ax.plot([u, u + du * 1.08], [v, v + dv * 1.08], color=color, lw=0.35, zorder=8)
    vert = abs(u1 - u0) < abs(v1 - v0)
    mu, mv = (u0 + u1) / 2 + du, (v0 + v1) / 2 + dv
    ax.text(mu + (1.2 if vert else 0), mv + (0 if vert else 1.0), label, fontsize=size, color=color,
            rotation=90 if vert else 0, ha="left" if vert else "center", va="center" if vert else "bottom", zorder=9,
            bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))


# ------------------------------------------------------------------ arena contents (from Arena.proto)
T = 0.012                                  # wall thickness
OUTER = [(1.22, 0, 2.452, T), (1.22, 3.66, 2.452, T), (0, 1.83, T, 3.684), (2.44, 1.83, T, 3.684)]
DIVIDERS = [(0.0475, 1.22, 0.107, T), (1.3925, 1.22, 2.107, T),          # S1|S2, gap x 0.101..0.339
            (1.04, 2.44, 2.08, T), (2.39, 2.44, 0.10, T)]                # S2|S3, gap x 2.08..2.34
CHAMBER = [(0.095, 1.275, T, 0.098), (0.345, 1.275, T, 0.098)]
MAZE_OUT = [(1.34, 1.33, 2.002, T), (0.095, 1.83, T, 1.012), (2.335, 1.83, T, 1.012), (1.04, 2.33, 1.90, T)]
MAZE_IN = [(0.345, 1.58, T, .512), (0.595, 1.705, T, .262), (0.845, 2.205, T, .262), (1.095, 1.955, T, .262),
           (1.345, 1.455, T, .262), (1.595, 2.205, T, .262), (1.845, 1.955, T, .262), (2.095, 1.705, T, .262),
           (2.095, 1.46, T, .262), (2.095, 2.205, T, .262),
           (0.595, 2.08, .512, T), (1.47, 2.08, .262, T), (1.97, 2.08, .262, T), (1.095, 1.83, .512, T),
           (1.72, 1.83, .262, T), (0.47, 1.58, .262, T), (1.095, 1.58, .512, T), (1.845, 1.58, .512, T)]
TILES = [(0.72, 2.205, BLUE), (1.22, 1.455, BLUE), (1.97, 2.205, BLUE), (0.47, 1.455, GREEN), (1.97, 1.455, GREEN)]
REDS = [(2.315, 0.125, .25, .25, "START"), (0.22, 1.275, .25, .122, "chamber"),
        (2.21, 2.205, .25, .25, "maze exit"), (2.21, 2.385, .25, .11, ""), (0.131, 3.05, .25, .25, "END")]
LINES = [(2.21, 2.75, .02, .62), (1.96, 3.05, .52, .02), (2.006, 3.05, .02, .70), (0.375, 3.05, .27, .02)]
LINES += [(1.10, y, 1.22, .02) for y in (2.60, 2.90, 3.20, 3.50)]
LINES += [(x, 3.05, .02, .92) for x in (0.50, 0.90, 1.30, 1.70)]
PADS = [(2.006, 2.70, GREEN, "green\ncollect"), (2.006, 3.40, BLUE, "blue\ncollect")]
POS = {6: (1.50, 2.75), 1: (1.50, 3.05), 8: (1.50, 3.35), 7: (1.10, 2.75), 5: (1.10, 3.05), 3: (1.10, 3.35),
       2: (0.70, 2.75), 9: (0.70, 3.05), 4: (0.70, 3.35)}


def draw_arena(ax, numbers=True):
    box(ax, 1.22, 0.61, W, 1.22, "#ffffff", z=0)
    box(ax, 1.22, 1.83, W, 1.22, S2F, z=0)
    box(ax, 1.22, 3.05, W, 1.22, "#ffffff", z=0)
    for cx, cy, sx, sy, name in REDS:
        box(ax, cx, cy, sx, sy, RED, z=1)
        if name:
            txt(ax, cx, cy, name, 6, "white", weight="bold")
    for cx, cy, c in TILES:
        box(ax, cx, cy, .25, .25, c, z=1)
    for l in LINES:
        box(ax, *l, BLK, z=2)
    for cx, cy, c, _ in PADS:
        box(ax, cx, cy, .10, .10, c, z=3)
    for w in OUTER + DIVIDERS:
        box(ax, *w, BLK, z=4)
    for w in CHAMBER + MAZE_OUT + MAZE_IN:
        box(ax, *w, "#e8e8e8", z=4)
    if numbers:
        for n, (x, y) in POS.items():
            u, v = P(x, y)
            ax.add_patch(Circle((u, v), 3.2, fc="white", ec="#888", lw=0.5, zorder=6))
            ax.text(u, v, str(n), fontsize=6, ha="center", va="center", zorder=7)


def frame_axes(ax, x0, x1, y0, y1, step=0.25, pad=0):
    """limits in firmware metres; ticks show firmware x (right side) and y (bottom)"""
    u0, v1_ = P(x0, y0); u1, v0_ = P(x1, y1)
    ax.set_xlim(min(u0, u1) - pad, max(u0, u1) + pad); ax.set_ylim(min(v0_, v1_) - pad, max(v0_, v1_) + pad)
    ax.set_aspect("equal")
    import numpy as np
    ys = np.arange(round(y0 / step) * step, y1 + 1e-6, step)
    ax.set_xticks([y * 100 for y in ys]); ax.set_xticklabels([f"{y:.2f}" for y in ys], fontsize=5)
    xs = [x for x in np.arange(0, W + 1e-6, step) if min(x0, x1) - 1e-6 <= x <= max(x0, x1) + 1e-6]
    ax.set_yticks([(W - x) * 100 for x in xs]); ax.set_yticklabels([f"{x:.2f}" for x in xs], fontsize=5)
    ax.yaxis.tick_right(); ax.yaxis.set_label_position("right")
    ax.set_xlabel("y  (m, firmware frame)", fontsize=6); ax.set_ylabel("x  (m, firmware frame)", fontsize=6)
    ax.tick_params(length=2, width=0.4)
    for s in ax.spines.values():
        s.set_linewidth(0.4)


def page(pdf, title, sub, portrait=False):
    fig = plt.figure(figsize=(11.69, 16.54) if portrait else (16.54, 11.69))       # A3
    fig.text(0.03, 0.965, title, fontsize=15, weight="bold")
    import textwrap
    fig.text(0.03, 0.94 if not portrait else 0.955, "\n".join(textwrap.wrap(sub, 150 if not portrait else 120)),
             fontsize=8, color="#444", va="top")
    fig.text(0.97, 0.008, "GuardianBot / AProbotix - PeraBots 2026 Final Round. Sizes: rulebook 2.1 + Fig. 1; "
             "positions: simulation/protos/Arena.proto. Rulebook tolerance +-2 mm or +-1 %. "
             "Generated by docs/arena/make_arena_dimensions.py", fontsize=5, color="#777", ha="right")
    return fig


def rows_block(fig, rows, title="Key numbers (firmware frame, m)"):
    fig.text(0.08, 0.215, title, fontsize=11, weight="bold")
    half = (len(rows) + 1) // 2
    for i, r in enumerate(rows):
        col, k = (0, i) if i < half else (1, i - half)
        fig.text(0.08 + col * 0.45, 0.19 - k * 0.019, r, fontsize=8.5, family="monospace")


def overview(pdf, png):
    fig = page(pdf, "PeraBots 2026 Final Round arena - all dimensions (overview)",
               "Drawn like rulebook Figure 1 (Section 1 left, START bottom-left). Black = outer walls and section "
               "dividers (12 mm), light grey = maze / chamber walls (12 mm, 100 mm high), lines 20 mm.")
    ax = fig.add_axes([0.05, 0.08, 0.86, 0.82])
    draw_arena(ax)
    frame_axes(ax, 0, W, 0, 3.66, 0.25)
    ax.set_xlim(-25, 391); ax.set_ylim(-28, 272)
    dim(ax, (W, 0), (W, 3.66), "366 cm (arena length, 3 sections)", off=(0, -16))
    dim(ax, (W, 0), (0, 0), "244 cm (arena width)", off=(-14, 0))
    for k in range(3):
        dim(ax, (0, 1.22 * k), (0, 1.22 * (k + 1)), f"122 cm  Section {k + 1}", off=(0, 12))
    dim(ax, (W, 0), (W - 0.25, 0), "25", off=(-5, 0), size=6)
    dim(ax, (W, 0), (W, 0.25), "25", off=(0, -6), size=6)
    dim(ax, (0.101, 1.22), (0.339, 1.22), "S1 exit 23.8", off=(-7, 0), size=6)
    dim(ax, (2.086, 2.44), (2.334, 2.44), "S2 exit 24.8", off=(-25, 0), size=6)
    dim(ax, (0.006, 3.66), (0.256, 3.66), "END 25", off=(8, 0), size=6)
    dim(ax, (0.49, 2.44 + 0.15), (1.71, 2.44 + 0.15), "board 122", off=(-12, 0), size=6)
    dim(ax, (1.71, 2.59), (1.71, 3.51), "board 92", off=(0, -9), size=6)
    txt(ax, 1.22, 0.61, "SECTION 1 - obstacle field\n10 x 10 x 10 cm cubes\n(layout set on the day; "
        "Fig. 1 is an example)", 9, "#999")
    txt(ax, 0.06, 1.83, "SECTION 2 - maze 9 x 4, 25 cm pitch", 8, "white")
    txt(ax, 2.38, 3.05, "SECTION 3 - nine-point board", 8, "#666")
    txt(ax, 2.30, 0.40, "START\n25 x 25 cm\nrobot centre\nx 2.315 y 0.125", 6, RED)
    fig.savefig(png, dpi=110)
    pdf.savefig(fig); plt.close(fig)


def section1(pdf):
    fig = page(pdf, "Section 1 - obstacle field (y 0 .. 1.22 m)",
               "The brain's Section 1 map uses this same frame (x, y in metres). Robot starts on the red START tile "
               "facing +y (to the right on this page) and must leave through the gap at the top right.", True)
    ax = fig.add_axes([0.08, 0.25, 0.80, 0.68])
    draw_arena(ax, numbers=False)
    frame_axes(ax, 0, W, -0.10, 1.42, 0.1, pad=9)
    dim(ax, (W, 0), (0, 0), "244 cm", off=(-6, 0), size=10)
    dim(ax, (0, 0), (0, 1.22), "122 cm", off=(0, 5), size=10)
    dim(ax, (W - 0.006, 0.006), (W - 0.256, 0.006), "25 cm", off=(-3, 0), size=6)
    dim(ax, (W - 0.006, 0.006), (W - 0.006, 0.256), "25 cm", off=(0, -4), size=6)
    dim(ax, (0.006, 1.22), (0.101, 1.22), "9.5", off=(-5, 0), size=7)
    dim(ax, (0.101, 1.22), (0.339, 1.22), "exit gap 23.8 cm (x 0.101-0.339)", off=(-14, 0), size=7)
    dim(ax, (0.095, 1.226), (0.095, 1.324), "9.8", off=(0, 0), size=5)
    txt(ax, 1.2, 0.6, "Obstacles: 10 x 10 x 10 cm cubes,\nplaced by the organisers\n(rulebook Fig. 1 shows an "
        "example layout).\nPractice layout: docs/images/s1_practice_layout.png", 9, "#888")
    rows = ["START tile: x 2.19-2.44, y 0-0.25 (centre 2.315, 0.125)",
            "Robot start: centre on the tile, facing +y (into the field)",
            "Inner faces: left wall x = 0.006, right wall x = 2.434,",
            "   near wall y = 0.006, far wall y = 1.214",
            "Exit gap in the far wall: x 0.101 - 0.339 (23.8 cm)",
            "Brain goal: x 0.22, y 1.27 (centre of the gap, past the wall)",
            "Brain S1 grid: 2 cm cells, 122 x 68 (2.44 x 1.36 m)",
            "Brain S1 frame = this frame (config.h START_X = S1_W - 0.125)",
            "Chamber into Section 2: red tile 25 x 12.2 cm,",
            "   walls 12 mm at x 0.095 / 0.345, y 1.226-1.324",
            "Wall height 10 cm, thickness 12 mm"]
    rows_block(fig, rows)
    pdf.savefig(fig); plt.close(fig)


def section2(pdf):
    fig = page(pdf, "Section 2 - the labyrinth (y 1.22 .. 2.44 m)",
               "9 columns (along x) x 4 rows (along y), 25 cm pitch wall-centre to wall-centre, walls 12 mm thick "
               "and 100 mm high, clear cell 23.8 x 23.8 cm. Floor black. Tile layout = the official figure "
               "(as in Arena.proto); it may differ on the day.", True)
    ax = fig.add_axes([0.08, 0.25, 0.80, 0.68])
    draw_arena(ax, numbers=False)
    frame_axes(ax, 0, W, 1.15, 2.52, 0.125, pad=6)
    for c in range(9):
        x = 0.095 + 0.25 * c + 0.125
        txt(ax, x, 1.27 if c else 1.37, f"c{c + 1}", 6, "#bbb" if c else "white")
    for r in range(4):
        txt(ax, 2.40, 1.33 + 0.25 * r + 0.125, f"r{r + 1}", 6, "#666")
    dim(ax, (0.345, 2.10), (0.595, 2.10), "25 pitch", off=(0, 0), size=7, color="#ffb000")
    dim(ax, (1.101, 1.336), (1.339, 1.336), "23.8", off=(0, 0), size=7, color="#ffb000")
    dim(ax, (0.006, 1.40), (0.089, 1.40), "8.9", off=(0, 0), size=7, color="#ffb000")
    dim(ax, (2.341, 1.40), (2.434, 1.40), "9.3", off=(0, 0), size=7, color="#ffb000")
    dim(ax, (1.6, 1.226), (1.6, 1.324), "9.8", off=(0, 0), size=7, color="#ffb000")
    dim(ax, (1.6, 2.336), (1.6, 2.434), "9.8", off=(0, 0), size=7, color="#ffb000")
    dim(ax, (0.095, 1.18), (2.345, 1.18), "maze 225 cm (9 x 25) wall-centre", off=(0, 0), size=6, color=DIM)
    dim(ax, (-0.04, 1.33), (-0.04, 2.33), "maze 100 cm (4 x 25) wall-centre", off=(0, 0), size=7)
    rows = ["Maze wall centre lines: x = 0.095 + 0.25 k (k 0..9)",
            "                        y = 1.33 + 0.25 j (j 0..4)",
            "Cell (c, r) centre: x = 0.095 + 0.25 (c - 0.5),",
            "                    y = 1.33 + 0.25 (r - 0.5)",
            "Entrance: chamber gap x 0.101-0.339 in the S1 wall",
            "   -> c1, below r1 (the maze bottom wall has a gap there)",
            "Exit: c9 r4, gap x 2.095-2.345 in the maze top wall,",
            "   red exit tile + red corridor tile (25 x 11 cm)",
            "   to the S2|S3 gap x 2.08-2.34",
            "Clue tiles 25 x 25: blue c3r4, c5r1, c8r4; green c2r1, c8r1",
            "   (Arena.proto; check the real layout on the day)",
            "Walls: 12 mm thick, 100 mm high"]
    rows_block(fig, rows)
    pdf.savefig(fig); plt.close(fig)


def section3(pdf):
    fig = page(pdf, "Section 3 - the nine-point board (y 2.44 .. 3.66 m)",
               "All black lines 20 mm. Board 122 cm (along x) x 92 cm (along y) including its lines; positions 40 cm "
               "apart along x and 30 cm along y (cell centres). Numbers = position IDs used by the brain (Arena.proto).", True)
    ax = fig.add_axes([0.08, 0.25, 0.80, 0.68])
    draw_arena(ax)
    frame_axes(ax, 0, W, 2.40, 3.70, 0.1, pad=6)
    dim(ax, (0.49, 3.56), (1.71, 3.56), "122 cm (x 0.49-1.71)", off=(0, 0), size=7)
    dim(ax, (1.78, 2.59), (1.78, 3.51), "92 cm (y 2.59-3.51)", off=(0, 0), size=7)
    dim(ax, (0.50, 2.52), (0.90, 2.52), "40", off=(0, 0), size=6)
    dim(ax, (0.90, 2.52), (1.30, 2.52), "40", off=(0, 0), size=6)
    dim(ax, (1.30, 2.52), (1.70, 2.52), "40", off=(0, 0), size=6)
    dim(ax, (0.43, 2.60), (0.43, 2.90), "30", off=(0, 0), size=6)
    dim(ax, (0.43, 2.90), (0.43, 3.20), "30", off=(0, 0), size=6)
    dim(ax, (0.43, 3.20), (0.43, 3.50), "30", off=(0, 0), size=6)
    dim(ax, (0.006, 3.20), (0.256, 3.20), "END 25", off=(0, 0), size=6)
    dim(ax, (0.256, 2.90), (0.49, 2.90), "23.4", off=(0, 0), size=6)
    dim(ax, (2.10, 2.70), (2.10, 3.40), "70 (pads)", off=(0, 0), size=6)
    dim(ax, (1.70, 3.13), (2.22, 3.13), "52", off=(0, 0), size=6)
    dim(ax, (2.30, 2.44), (2.30, 3.06), "62", off=(0, 0), size=6)
    for cx, cy, c, name in PADS:
        txt(ax, cx + 0.09, cy, name + "\n10 x 10", 6, c)
    txt(ax, 2.33, 2.60, "from the maze exit\n(gap x 2.08-2.34)", 6, "#444")
    rows = ["Board lines along y (long): x 0.50 0.90 1.30 1.70",
            "Board lines along x (cross): y 2.60 2.90 3.20 3.50",
            "Positions (cell centres):",
            "   x 1.50 (entrance row): 6 @y2.75  1 @3.05  8 @3.35",
            "   x 1.10 (middle row):   7         5        3",
            "   x 0.70 (far row):      2         9        4",
            "Entry line: x 2.21 from y 2.44 to 3.06, then along",
            "   y 3.05 from x 2.22 to 1.70 (board edge)",
            "Collection line: x 2.006, y 2.70-3.40,",
            "   green pad @y 2.70, blue pad @y 3.40 (10 x 10 cm)",
            "Line to END: y 3.05, x 0.24-0.51",
            "END tile: x 0.006-0.256, y 2.925-3.175 (25 x 25)",
            "Pieces: blue cylinders 5 cm dia x 5 cm,",
            "   green cubes 5 x 5 x 5 cm"]
    rows_block(fig, rows)
    pdf.savefig(fig); plt.close(fig)


def table(pdf):
    fig = page(pdf, "Coordinate frames and rulebook numbers", "")
    rows = [("Rulebook 2.1", ""),
            ("Overall arena", "2.44 m x 3.66 m, three sections of 2.44 m x 1.22 m"),
            ("Black lines", "20 mm wide"),
            ("Section 1 obstacles", "10 x 10 x 10 cm cubes"),
            ("Section 2 maze", "9 x 4 cells, 25 cm pitch (wall centre to centre), walls 12 mm thick, 100 mm high, "
                               "clear cell ~23.8 x 23.8 cm"),
            ("Section 3 board", "3 x 3, positions 40 cm (one way) and 30 cm (the other) apart; "
                                "outer 122 x 92 cm including lines"),
            ("Game pieces", "blue cylinders 5 cm dia x 5 cm high; green cubes 5 x 5 x 5 cm"),
            ("START / END", "25 x 25 cm red squares (rulebook Fig. 1)"),
            ("Tolerance", "+-2 mm or +-1 % of a dimension"),
            ("", ""),
            ("Frames", ""),
            ("Firmware / Arena.proto", "x 0..2.44 along the 244 side (0 = END-side wall, top of these drawings), "
                                       "y 0..3.66 along the 366 side (0 = Section 1 end wall, left)"),
            ("Brain Section 1 map", "same x and y (grid 2 cm, 122 x 68 cells, origin x 0 y 0); START centre "
                                    "(2.315, 0.125) = config.h START_X = S1_W - 0.125"),
            ("Brain maze", "cells c1..c9 along x, r1..r4 along y, cell centre x = 0.095 + 0.25 (c - 0.5), "
                           "y = 1.33 + 0.25 (r - 0.5)"),
            ("Print files", "docs/arena/arena_board1..3_*.pdf: 1:1 boards, board frame mm with x along 2440 "
                            "and y along 1220 from the Section 1 end (make_arena_prints.py)"),
            ("", ""),
            ("Not fixed by the rulebook", "Section 1 cube layout, maze wall layout and tile colours/places may "
                                          "differ on the day; the drawings use rulebook Fig. 1 / Arena.proto")]
    y = 0.88
    for k, v in rows:
        if v == "" and k:
            fig.text(0.05, y, k, fontsize=12, weight="bold"); y -= 0.035; continue
        fig.text(0.05, y, k, fontsize=9, weight="bold")
        fig.text(0.25, y, v, fontsize=9)
        y -= 0.03
    pdf.savefig(fig); plt.close(fig)


if __name__ == "__main__":
    out = os.path.join(HERE, "arena_dimensions.pdf")
    with PdfPages(out) as pdf:
        overview(pdf, os.path.join(HERE, "arena_dimensions.png"))
        section1(pdf); section2(pdf); section3(pdf); table(pdf)
    print("written", out)
