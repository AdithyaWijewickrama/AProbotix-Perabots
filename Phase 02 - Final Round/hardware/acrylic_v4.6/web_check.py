"""
web_check.py - v4.5b: the 3 mm rule for laser-cut 3 mm acrylic.
  webs(solid)        every pair of edges (outline / hole / slot) closer than 3 mm  -> [(x, y, gap)]
  thin_spots(solid)  every neck the outline itself has under 3 mm (opening test)   -> [(x, y, width, area)]
Used by make_full_acrylic.py (checks.txt).
"""
from shapely.geometry import MultiPolygon
def thin_spots(solid, wmin=3.0, min_area=0.3):
    r = wmin / 2 - 0.01
    op = solid.buffer(-r, 32).buffer(r, 32)
    d = solid.difference(op)
    gs = d.geoms if hasattr(d, "geoms") else [d]
    out = []
    for g in gs:
        if g.area < min_area or 2 * g.area / g.length < 0.3: continue   # skip arc-faceting slivers
        # local wall thickness: 2 x the largest distance from the solid's edge, over points of this thin piece
        import numpy as np
        from shapely.geometry import Point as _P
        bx0, by0, bx1, by1 = g.bounds
        edge = solid.boundary
        best = 0.0
        for xx in np.linspace(bx0, bx1, 25):
            for yy in np.linspace(by0, by1, 25):
                q = _P(xx, yy)
                if g.contains(q):
                    best = max(best, edge.distance(q))
        lo = best
        if lo < 0.6 and g.area < 1.2:
            continue                       # a plain square corner (rounded off by the test), not a wall
        c = g.representative_point()
        out.append((round(c.x,1), round(c.y,1), round(2*lo,2), round(g.area,1)))
    return out
def webs(solid, wmin=2.95):
    """Exact webs: every pair of edges (outline / holes) closer than wmin -> (x, y, gap)."""
    from shapely.ops import nearest_points
    out = []
    for poly in (solid.geoms if hasattr(solid, "geoms") else [solid]):
        rings = [poly.exterior] + list(poly.interiors)
        for i in range(len(rings)):
            for j in range(i + 1, len(rings)):
                d = rings[i].distance(rings[j])
                if d < wmin:
                    a, b = nearest_points(rings[i], rings[j])
                    out.append((round((a.x + b.x) / 2, 1), round((a.y + b.y) / 2, 1), round(d, 2)))
    return out
