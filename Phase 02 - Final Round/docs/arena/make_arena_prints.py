"""
make_arena_prints.py - GuardianBot test arena: 1:1 print files for the banner shop (matte flex, no lamination).
  arena_board1_section1.pdf  2440 x 1220 mm  white floor, red START
  arena_board2_section2.pdf  2440 x 1220 mm  black floor, red entrance / exit / corridor tiles
  arena_board3_section3.pdf  2440 x 1220 mm  white floor, 20 mm lines, collection pads, red END
  arena_tiles.pdf            1250 x 750 mm   5 blue + 5 green + 5 red 250 mm tiles (cut out)
Board frame (mm): x along the 2440 side, y along the 1220 side from the section-1 end. Sizes from the PeraBots 2026
Final Round rulebook 2.1, positions from simulation/protos/Arena.proto.  Run: python make_arena_prints.py
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
IN = 25.4
RED, BLUE, GREEN, BLACK, WHITE = "#d01010", "#0a2fb8", "#0a8a2a", "#000000", "#ffffff"


def sheet(name, w, h, floor, items, note):
    fig = plt.figure(figsize=(w / IN, h / IN))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), w, h, color=floor, lw=0))
    for x0, x1, y0, y1, c in items:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=c, lw=0))
    mark = "#808080"
    for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):      # 10 mm corner ticks (inside the 20 mm wrap)
        ax.plot([cx, cx + (10 if cx == 0 else -10)], [cy, cy], color=mark, lw=0.5)
        ax.plot([cx, cx], [cy, cy + (10 if cy == 0 else -10)], color=mark, lw=0.5)
    ax.plot([200, 1200], [4, 4], color=mark, lw=0.5)
    ax.text(1210, 2, "1000 mm check bar - " + note, fontsize=6, color=mark, va="bottom")
    fig.savefig(os.path.join(HERE, name), format="pdf")
    plt.close(fig)


def L(x0, x1, y0, y1):
    return (x0, x1, y0, y1, BLACK)


if __name__ == "__main__":
    sheet("arena_board1_section1.pdf", 2440, 1220, WHITE, [(2190, 2440, 0, 250, RED)],
          "board 1 (section 1): corner 0,0 = bottom-left of this page")
    sheet("arena_board2_section2.pdf", 2440, 1220, BLACK,
          [(101, 339, 0, 104, RED), (2101, 2339, 866, 1104, RED), (2101, 2339, 1116, 1208, RED)],
          "board 2 (section 2): maze grid x = 95 + 250k, y = 110 + 250j")
    b3 = [L(2200, 2220, 0, 620), L(1700, 2220, 600, 620), L(1996, 2016, 260, 960),
          (1956, 2056, 210, 310, GREEN), (1956, 2056, 910, 1010, BLUE), L(240, 510, 600, 620), (6, 256, 485, 735, RED)]
    for y in (160, 460, 760, 1060):
        b3.append(L(490, 1710, y - 10, y + 10))
    for x in (500, 900, 1300, 1700):
        b3.append(L(x - 10, x + 10, 150, 1070))
    sheet("arena_board3_section3.pdf", 2440, 1220, WHITE, b3, "board 3 (section 3): all lines 20 mm")
    t = []
    for i in range(5):
        for j, c in enumerate((BLUE, GREEN, RED)):
            t.append((i * 250 + 2, i * 250 + 248, j * 250 + 2, j * 250 + 248, c))
    sheet("arena_tiles.pdf", 1250, 750, WHITE, t, "15 tiles, cut on the white gaps to 250 x 250 mm (corridor tiles: trim red)")
    print("written")
