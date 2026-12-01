"""
make_claw_parts.py - GuardianBot v4.3 claw + lift: laser-cut files (3 mm acrylic, NO 3-D printing).

Writes
  ../acrylic/claw_parts_3mm.dxf          every claw/lift part, the right quantity, labelled (layer CUT + INFO)
  ../acrylic/claw_3d/<part>.stl/.step    one copy of each part as a solid (to look at / check)
  ../acrylic/claw_3d/claw_v43_assembly_down_open.step, _up_closed.step   everything in place (FreeCAD, Fusion, 3dviewer.net)
Outlines come from claw_acrylic.py, dimensions from claw_geometry.py.

Cut list (3 mm acrylic, same sheet as the decks):
  claw_arm_left x2, claw_arm_right x2   gear + arm plates; glue each pair = one 6 mm jaw arm
  claw_fin_left, claw_fin_right         vertical fins; glue into the slot of their arm; rubber pad on the inner face
  claw_carrier_upper, claw_carrier_lower  the two carrier plates (11 mm apart on 4 standoffs)
  claw_ledge x2                         L-plates standing in the upper plate's slots: the lift pin pushes under them
  lift_holder                           holds the lift SG90 by its tabs; tabs into the base deck slots
  lift_bridge                           ties the rod tops; sits on the holder
  lift_stop_ring x2                     glued round each rod on the base = the down stop
Bought: 2 x 3 mm steel rod 53.5 mm (silver steel / DVD-drive guide rods), 5 x M3 x 10 hex standoff + 4 M3 washers,
  M3 screws (6 and 8 mm), 3 x M2 x 10 screws + nuts (2 lift servo tabs, 1 grip servo tab), 2 M2 self-tappers (left
  arm to horn), M2 x 10 screw + nut + 3.5 mm of 3 mm OD tube (lift pin), rubber strip 1.5 mm (2 x 29 x 30 mm),
  acrylic cement (or thin superglue).
Run:  python make_claw_parts.py      (needs: pip install cadquery ezdxf shapely)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import claw_geometry as G   # noqa: E402
import claw_acrylic as A    # noqa: E402

OUT = os.environ.get("CLAW_OUT", os.path.join(HERE, "..", "acrylic"))


# ---------------------------------------------------------------- DXF (laser)
def write_dxf(path):
    import ezdxf
    from shapely import affinity
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=1)
    doc.layers.add("INFO", color=3)
    msp = doc.modelspace()
    items = []
    for p in A.parts():
        for c in range(p.qty):
            items.append((("%s x%d" % (p.name, p.qty) if p.qty > 1 else p.name) if c == 0 else "", A.placed(p, c)[1]))
    # simple shelf packing, 4 mm gaps, rows up to 200 mm wide
    x = y = row_h = 0.0
    W, GAP = 200.0, 6.0
    for name, shp in items:
        x0, y0, x1, y1 = shp.bounds
        w, h = x1 - x0, y1 - y0
        if x + w > W:
            x, y, row_h = 0.0, y + row_h + GAP + 6, 0.0
        s = affinity.translate(shp, x - x0, y - y0)
        for ring in [s.exterior] + list(s.interiors):
            msp.add_lwpolyline(list(ring.coords), close=True, dxfattribs={"layer": "CUT"})
        if name:
            msp.add_text(name.replace("claw_", "").replace("lift_", "lift "), height=1.8, dxfattribs={"layer": "INFO", "insert": (x, y - 3.0)})
        x += w + GAP
        row_h = max(row_h, h)
    total_h = y + row_h
    msp.add_text("GuardianBot v4.3 claw + lift - 3 mm acrylic - %s" % A.KERF_NOTE, height=2.5,
                 dxfattribs={"layer": "INFO", "insert": (0, total_h + 6)})
    doc.saveas(path)
    return W, total_h


# ---------------------------------------------------------------- solids
def solid(p, copy=0):
    """CadQuery solid of one part copy, in its place in the robot."""
    import cadquery as cq
    off, shp = A.placed(p, copy)

    def wire(ring):
        pts = list(ring.coords)[:-1]
        return cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in pts], close=True)

    face = cq.Face.makeFromWires(wire(shp.exterior), [wire(r) for r in shp.interiors])
    s = cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, cq.Vector(0, 0, G.T)))
    if p.plane == "xy":
        return s.translate((0, 0, off))
    if p.plane == "xz":      # (u, v, w) -> (u, off + T - w, v)
        return s.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, off + G.T, 0))
    # yz: (u, v, w) -> (off + w, u, v)
    return s.rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 90).translate((off, 0, 0))


def bought_parts(h, a):
    """Simple bodies for the bought parts at lift h (servos, rods, standoffs, horn, pin, pads, piece)."""
    import cadquery as cq
    box = lambda x0, x1, y0, y1, z0, z1: cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
    cyl = lambda x, y, r, z0, z1: cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((x, y, z0))
    out = []
    cx, cy, cz = G.GRIP_CASE_X, G.GRIP_CASE_Y, G.GRIP_CASE_Z
    out.append(("grip_SG90", box(cx[0], cx[1], cy[0], cy[1], cz[0] + h, cz[1] + h), "#1f77b4"))
    lx, ly, lz = G.LIFT_CASE_X, G.LIFT_CASE_Y, G.LIFT_CASE_Z
    out.append(("lift_SG90", box(lx[0], lx[1], ly[0], ly[1], lz[0], lz[1]), "#1f77b4"))
    for i, (x, y) in enumerate(G.RODS):
        out.append(("rod_%d" % i, cyl(x, y, G.ROD_D / 2, G.ROD_Z[0], G.ROD_Z[1]), "#777777"))
    for i, (x, y) in enumerate(G.STANDOFFS):
        out.append(("standoff_%d" % i, cq.Workplane("XY").polygon(6, G.STANDOFF_HEX / 0.866).extrude(G.STANDOFF_L)
                    .translate((x, y, G.LOWER_PLATE_Z[1] + h)), "#c8a040"))
    rx, ry = G.PIVOTS["right"]
    out.append(("pivot_standoff", cq.Workplane("XY").polygon(6, G.STANDOFF_HEX / 0.866).extrude(G.PIVOT_STANDOFF)
                .translate((rx, ry, G.PLATE_Z0 + G.PLATE_T + h)), "#c8a040"))
    for side in ("left", "right"):
        s = 1 if side == "left" else -1
        y0, y1 = (G.FIN_IN, G.FIN_IN + G.PAD_T) if s > 0 else (-G.FIN_IN - G.PAD_T, -G.FIN_IN)
        pad = box(G.PAD_X[0], G.PAD_X[1], y0, y1, G.FIN_Z[0] + 2 + h, G.FIN_Z[1] - 2 + h)
        pv = G.PIVOTS[side]
        out.append(("pad_" + side, pad.rotate((pv[0], pv[1], 0), (pv[0], pv[1], 1), -s * a), "#222222"))
    th = G.theta_for_lift(h)
    px, pz = G.pin_xz(th)
    sx, sz = G.LIFT_SHAFT
    L = math.hypot(px - sx, pz - sz)
    horn = cq.Workplane("XZ").center(sx, sz).rect(L * 2, 5).extrude(-2).translate((0, G.LIFT_HORN_Y[0], 0)) \
        .rotate((sx, 0, sz), (sx, 1, sz), -math.degrees(math.atan2(pz - sz, px - sx)) + 180)
    out.append(("lift_horn", horn, "#eeeeee"))
    out.append(("lift_pin", cq.Workplane("XZ").circle(G.LIFT_PIN_D / 2).extrude(-(G.LIFT_PIN_Y[1] - G.LIFT_PIN_Y[0]))
                .translate((px, G.LIFT_PIN_Y[0], pz)), "#d62728"))
    out.append(("piece_50mm", box(G.PIECE_X[0], G.PIECE_X[1], -25, 25, h, 50 + h), "#2ca02c"))
    return out


def cq_box(x0, x1, y0, y1, z0, z1):
    import cadquery as cq
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


COLOUR = {"claw_arm": "#f2c200", "claw_fin": "#f2c200", "claw_carrier": "#ff7f0e", "claw_ledge": "#ff7f0e",
          "lift_": "#9467bd"}


def posed_parts(h=0.0, a=G.JAW_OPEN_DEG):
    """[(name, solid, colour)]: every acrylic part copy + the bought parts, at lift h and jaw angle a (+ = open)."""
    out = []
    for p in A.parts():
        for c in range(p.qty):
            s = solid(p, c)
            if p.group != "fixed":
                s = s.translate((0, 0, h))
            if p.group.startswith("jaw"):
                side = p.group[4:]
                sg = 1 if side == "left" else -1
                pv = G.PIVOTS[side]
                s = s.rotate((pv[0], pv[1], 0), (pv[0], pv[1], 1), -sg * a)
            col = next(v for k, v in COLOUR.items() if p.name.startswith(k))
            out.append(("%s_%d" % (p.name, c + 1), s, col))
    return out + bought_parts(h, a)


def export_assembly(h, a, path):
    import cadquery as cq
    asm = cq.Assembly(name=os.path.basename(path)[:-5])
    for n, shp, c in posed_parts(h, a):
        asm.add(shp, name=n, color=cq.Color(*[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    asm.save(path)


if __name__ == "__main__":
    import cadquery as cq
    os.makedirs(OUT, exist_ok=True)
    w, hgt = write_dxf(os.path.join(OUT, "claw_parts_3mm.dxf"))
    print("claw_parts_3mm.dxf: %d parts on %.0f x %.0f mm" % (sum(p.qty for p in A.parts()), w, hgt))
    d3 = os.path.join(OUT, "claw_3d")
    os.makedirs(d3, exist_ok=True)
    for p in A.parts():
        s = solid(p, 0)
        cq.exporters.export(s, os.path.join(d3, p.name + ".stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(s, os.path.join(d3, p.name + ".step"))
    export_assembly(0.0, G.JAW_OPEN_DEG, os.path.join(d3, "claw_v43_assembly_down_open.step"))
    export_assembly(G.LIFT, 0.0, os.path.join(d3, "claw_v43_assembly_up_closed.step"))
    print("written to", os.path.normpath(OUT))
