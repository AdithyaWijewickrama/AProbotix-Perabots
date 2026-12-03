"""v4.6: tight nesting of every part on one sheet (raster bottom-left fill, true shapes, parts may sit inside
other parts' cut-outs). Packs towards the LEFT edge so the unused acrylic is one strip on the right.

nest(items, W, H) -> list of (item, rot_deg, dx, dy) where the item's geometry is rotated by rot about (0, 0) and
then moved by (dx, dy). Every placement is re-checked exactly with shapely (gap kept between all cut lines).
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import fftconvolve
from shapely.geometry import Polygon, MultiPolygon
from shapely import affinity

RES = 0.5                                   # mm per pixel


def _polys(g):
    return list(g.geoms) if isinstance(g, MultiPolygon) else [g]


def _raster(g, x0, y0, w, h):
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    for p in _polys(g):
        d.polygon([((x - x0) / RES, (y - y0) / RES) for x, y in p.exterior.coords], fill=1)
        for r in p.interiors:
            d.polygon([((x - x0) / RES, (y - y0) / RES) for x, y in r.coords], fill=0)
    return np.array(img, dtype=np.float32)


def nest(items, W, H, margin=5.0, gap=3.0, rots=(0, 90, 180, 270), log=None):
    """items: list of (name, solid) - solid = shapely (Multi)Polygon of the part incl. its cut-outs."""
    nx, ny = int(W / RES), int(H / RES)
    occ = np.zeros((ny, nx), dtype=np.float32)
    m = int(margin / RES)
    occ[:m, :] = occ[-m:, :] = 1
    occ[:, :m] = occ[:, -m:] = 1
    placed_geoms = []
    out = []
    order = sorted(range(len(items)), key=lambda i: -items[i][1].envelope.area)
    for i in order:
        name, solid = items[i]
        best = None
        for rot in rots:
            g = affinity.rotate(solid, rot, origin=(0, 0))
            gb = g.buffer(gap / 2 + RES, 16)              # keep half the gap around this part (+ 1 px of safety)
            bx0, by0, bx1, by1 = gb.bounds
            w, h = int(np.ceil((bx1 - bx0) / RES)) + 1, int(np.ceil((by1 - by0) / RES)) + 1
            if w >= nx or h >= ny:
                continue
            mask = _raster(gb, bx0, by0, w, h)
            hit = fftconvolve(occ, mask[::-1, ::-1], mode="valid")
            free = np.argwhere(hit < 0.5)                  # (row, col) of the mask's lower-left pixel
            if free.size == 0:
                continue
            # pack to the left: smallest right edge, then lowest
            score = (free[:, 1] + w) * 1000.0 + free[:, 0] + h
            k = int(np.argmin(score))
            r, c = free[k]
            s = score[k]
            if best is None or s < best[0]:
                best = (s, rot, r, c, mask, bx0, by0, g)
        if best is None:
            raise RuntimeError("nest: no room for %s" % name)
        s, rot, r, c, mask, bx0, by0, g = best
        dx, dy = c * RES - bx0, r * RES - by0
        occ[r:r + mask.shape[0], c:c + mask.shape[1]] += mask
        gg = affinity.translate(g, dx, dy)
        for name2, g2 in placed_geoms:                     # exact check: every cut line at least `gap` apart
            dd = gg.distance(g2)
            if dd < gap - 0.05:
                raise RuntimeError("nest: %s ends %.2f mm from %s" % (name, dd, name2))
        placed_geoms.append((name, gg))
        out.append((i, rot, dx, dy))
        if log:
            log("nest: %-12s rot %3d at (%.1f, %.1f)" % (name, rot, dx, dy))
    used = max(gg.bounds[2] for _, gg in placed_geoms)
    return sorted(out), used
