"""1:1 A3 print of every part in a laser-cut DXF (mm). Parts are packed whole onto A3 landscape pages."""
import sys, math
import ezdxf
from ezdxf import path as P
from shapely.geometry import Polygon, LineString, Point
from shapely import affinity
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

PW, PH, MARG, HEAD, FOOT, GAP = 420.0, 297.0, 12.0, 14.0, 22.0, 5.0

def load(fn, scale=1.0, cut_layers=None, engrave_layers=("ENGRAVE",), text_layers=("NOTES",)):
    d = ezdxf.readfile(fn)
    closed, opens, texts = [], [], []
    for e in d.modelspace():
        lay = e.dxf.layer
        if e.dxftype() in ("TEXT", "MTEXT"):
            if lay in text_layers:
                ins = e.dxf.insert
                texts.append(((ins.x * scale, ins.y * scale), e.dxf.text if e.dxftype() == "TEXT" else e.text))
            continue
        try:
            p = P.make_path(e)
        except Exception:
            continue
        kind = "engrave" if lay in engrave_layers else ("cut" if (cut_layers is None or lay in cut_layers) else None)
        if kind is None:
            continue
        for sp in p.sub_paths():
            pts = [(v.x * scale, v.y * scale) for v in sp.flattening(0.01)]
            if len(pts) < 2:
                continue
            if kind == "cut" and math.dist(pts[0], pts[-1]) < 0.05 and len(pts) > 3:
                closed.append(Polygon(pts).buffer(0))
            else:
                opens.append((kind, LineString(pts)))
    closed = [g for g in closed if g.area < 150000]          # drop a sheet border
    closed.sort(key=lambda g: -g.area)
    parts = []
    for g in closed:
        for p in parts:
            if p["outer"].contains(g.representative_point()):
                p["inner"].append(g); break
        else:
            parts.append({"outer": g, "inner": [], "lines": [], "label": None})
    for kind, l in opens:
        for p in parts:
            if p["outer"].buffer(0.5).contains(l):
                p["lines"].append((kind, l)); break
    for (x, y), t in texts:
        best = min(parts, key=lambda p: p["outer"].distance(Point(x, y)))
        if best["outer"].distance(Point(x, y)) < 8 and not best["label"]:
            best["label"] = t
    return parts

def transform(p, rot, dx, dy):
    f = lambda g: affinity.translate(affinity.rotate(g, rot, origin=(0, 0)), dx, dy)
    return {"outer": f(p["outer"]), "inner": [f(g) for g in p["inner"]], "lines": [(k, f(l)) for k, l in p["lines"]], "label": p["label"]}

def pack(parts):
    aw, ah = PW - 2 * MARG, PH - 2 * MARG - HEAD - FOOT
    items = []
    for p in parts:
        b = p["outer"].bounds
        w, h = b[2] - b[0], b[3] - b[1]
        rot = 0
        if w > aw or h > ah:
            rot, w, h = 90, h, w
        if w > aw or h > ah:
            raise SystemExit("part too big for A3: %.0f x %.0f" % (w, h))
        if h > w and h <= aw and w <= ah and h > 60:   # lay long parts flat
            rot, w, h = (rot + 90) % 180, h, w
        items.append((h, w, rot, p))
    items.sort(key=lambda t: (-t[0], -t[1]))
    pages, cur, x, y, row = [], [], 0.0, 0.0, 0.0
    for h, w, rot, p in items:
        if x + w > aw:
            x, y, row = 0.0, y + row + GAP, 0.0
        if y + h > ah:
            pages.append(cur); cur, x, y, row = [], 0.0, 0.0, 0.0
        q = transform(p, rot, 0, 0)
        b = q["outer"].bounds
        ox, oy = MARG + x - b[0], PH - MARG - HEAD - y - h - b[1]
        cur.append(transform(p, rot, ox, oy))
        x += w + GAP; row = max(row, h)
    if cur: pages.append(cur)
    return pages

def draw(pages, out, title, note):
    with PdfPages(out) as pdf:
        for k, pg in enumerate(pages):
            fig = plt.figure(figsize=(PW / 25.4, PH / 25.4))
            ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, PW); ax.set_ylim(0, PH); ax.axis("off")
            for p in pg:
                for g in [p["outer"]] + p["inner"]:
                    gs = list(g.geoms) if hasattr(g, "geoms") else [g]
                    for gg in gs:
                        ax.plot(*gg.exterior.xy, color="red", lw=0.35)
                        for r in gg.interiors: ax.plot(*r.xy, color="red", lw=0.35)
                for kind, l in p["lines"]:
                    ax.plot(*l.xy, color="blue" if kind == "engrave" else "red", lw=0.3)
                if p["label"]:
                    c = p["outer"].representative_point()
                    ax.text(c.x, c.y, p["label"], fontsize=5, color="0.35", ha="center", va="center")
            ax.text(MARG, PH - MARG - 4, "%s   -   page %d of %d" % (title, k + 1, len(pages)), fontsize=11, weight="bold", va="top")
            ax.text(MARG, PH - MARG - 9.5, note, fontsize=6.5, va="top")
            # check marks: 100 mm bar and a 50 mm square
            x0, y0 = MARG, MARG + 6
            ax.plot([x0, x0 + 100], [y0, y0], "k-", lw=0.6)
            for i in range(0, 101, 10):
                ax.plot([x0 + i, x0 + i], [y0, y0 + (3 if i % 50 == 0 else 1.5)], "k-", lw=0.4)
            ax.text(x0, y0 - 4, "0", fontsize=6); ax.text(x0 + 100, y0 - 4, "100 mm", fontsize=6, ha="center")
            sx = x0 + 115
            ax.add_patch(plt.Rectangle((sx, y0 - 2), 50, 50 * 0 + 12, fill=False, lw=0))
            ax.plot([sx, sx + 50, sx + 50, sx, sx], [y0 - 3, y0 - 3, y0 + 12, y0 + 12, y0 - 3], "k-", lw=0.5)
            ax.text(sx + 25, y0 + 4.5, "50.0 x 15.0 mm box", fontsize=6, ha="center", va="center")
            ax.text(sx + 60, y0 + 6, "PRINT AT 100 % / ACTUAL SIZE (no 'fit to page'), on A3 landscape.  Check the ruler measures 100 mm and the box 50 x 15 mm.\n"
                    "Red = cut line, blue = engrave line, grey = part name.", fontsize=6.5, va="center")
            pdf.savefig(fig); plt.close(fig)

if __name__ == "__main__":
    which = sys.argv[1]
    if which == "ours":
        parts = load(sys.argv[2])
        pages = pack(parts)
        draw(pages, sys.argv[3], "GuardianBot v4.5 acrylic (generated, v4.5d) - 1:1",
             "From hardware/acrylic_v4.5/GuardianBot_v4.5_acrylic_600x400.dxf: every part on the cut sheet, incl. the claw. %d parts." % len(parts))
    else:
        parts = load(sys.argv[2], cut_layers=None, engrave_layers=(), text_layers=())
        for i, p in enumerate(parts): p["label"] = "P%d" % (i + 1)
        pages = pack(parts)
        draw(pages, sys.argv[3], "Hand-drawn acrylic (Latest Cut.dxf) - 1:1",
             "From hardware/hand drawn acrylic/Latest Cut.dxf (mm; same drawing as cutt.dxf). %d parts, numbered largest first. Not the v4.5 design." % len(parts))
    print(which, len(parts), "parts on", len(pages), "pages")
