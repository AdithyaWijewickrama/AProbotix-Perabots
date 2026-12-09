"""render3d.py - photo-like 3-D views of GuardianBot as built (pyvista + VTK, off-screen). Uses make_as_built.py numbers."""
import math
import os
import sys

import mapbox_earcut as earcut
import numpy as np
import pyvista as pv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_as_built as A  # noqa: E402

pv.OFF_SCREEN = True
HERE = os.path.dirname(os.path.abspath(__file__))


def plate(outer, holes, z0, t):
    rings = [outer[:-1] if np.allclose(outer[0], outer[-1]) else outer]
    rings += [h[:-1] if np.allclose(h[0], h[-1]) else h for h in holes]
    verts = np.vstack(rings).astype(np.float64)
    ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    tri = earcut.triangulate_float64(verts, ends).reshape(-1, 3)
    n = len(verts)
    P = np.vstack([np.c_[verts, np.full(n, z0)], np.c_[verts, np.full(n, z0 + t)]])
    faces = [[3, *f] for f in tri] + [[3, *(f[::-1] + n)] for f in tri]
    s = 0
    for r in rings:
        m = len(r)
        for i in range(m):
            a, b = s + i, s + (i + 1) % m
            faces.append([4, a, b, b + n, a + n])
        s += m
    return pv.PolyData(P, np.hstack(faces)).triangulate().clean()


def boxm(c, size, heading=0.0):
    b = pv.Box(bounds=(-size[0] / 2, size[0] / 2, -size[1] / 2, size[1] / 2, -size[2] / 2, size[2] / 2))
    b.rotate_z(heading, inplace=True)
    b.translate(c, inplace=True)
    return b


def build():
    D = A.decks()
    M = []  # (mesh, colour, opacity, label)
    for k in ("base", "mid", "top"):
        o, holes = D[k]
        M.append((plate(o, holes, A.DECK_Z[k], A.T), {"base": "#6fa8dc", "mid": "#9fc5e8", "top": "#cfe2f3"}[k], 0.55))
    for s in (1, -1):
        w = pv.Cylinder(center=(0, s * A.HALF_TRACK, A.AXLE_Z), direction=(0, 1, 0), radius=A.R_NOM, height=A.A_WHEEL_W, resolution=60)
        M.append((w, "#262626", 1.0))
        M.append((pv.Cylinder(center=(0, s * A.HALF_TRACK, A.AXLE_Z), direction=(0, 1, 0), radius=8, height=A.A_WHEEL_W + 0.4), "#d9d9d9", 1.0))
        # N20 gearmotor + encoder under the base, shaft along y
        M.append((boxm((0, s * 42.0, A.AXLE_Z), (10, 22, 12)), "#b0b0b0", 1.0))
        M.append((boxm((0, s * 22.0, A.AXLE_Z), (10, 20, 12)), "#e69138", 1.0))
    for rx, ry in ((27.0, 50.5), (-26.6, 49.6), (27.4, -47.3), (-26.7, -47.8)):
        M.append((pv.Cylinder(center=(rx, ry, (A.BASE_TOP + A.M_MID_TOP - A.T) / 2), direction=(0, 0, 1), radius=1.5,
                              height=A.M_MID_TOP - A.T - A.BASE_TOP), "#999999", 1.0))
    for rx, ry in ((37, 55.5), (31.4, -61), (-25.1, -61.6), (-30.5, 61.1)):
        M.append((pv.Cylinder(center=(rx, ry, (A.M_MID_TOP + A.M_TOP_TOP - A.T) / 2), direction=(0, 0, 1), radius=2.5,
                              height=A.M_TOP_TOP - A.T - A.M_MID_TOP), "#c9a227", 1.0))
    for n, (x, y, z, h) in A.TOF.items():
        hr = math.radians(h)
        M.append((boxm((x - 1.2 * math.cos(hr), y - 1.2 * math.sin(hr), z), (1.6, 25, 10), h), "#7b2cbf", 1.0))
        M.append((boxm((x - 0.2 * math.cos(hr), y - 0.2 * math.sin(hr), z), (0.8, 4.4, 2.4), h), "#111111", 1.0))
        M.append((pv.Cone(center=(x + 12 * math.cos(hr), y + 12 * math.sin(hr), z), direction=(-math.cos(hr), -math.sin(hr), 0),
                          height=24, radius=24 * math.tan(math.radians(12.5)), resolution=24), "#c39bd3", 0.25))
    for n, (x, y, z, h) in A.TOF.items():
        hr = math.radians(h)
        z0 = A.M_MID_TOP if n == "back" else A.BASE_TOP
        sx, sy = x - 3.6 * math.cos(hr), y - 3.6 * math.sin(hr)
        M.append((boxm((sx, sy, (z0 + z + 5) / 2), (3.0, 15.0, z + 5 - z0), h), "#e0d7f0", 0.8))
    pcb_x = A.US_X - A.A_US_CAN[1] - A.A_US_PCB[2] / 2
    M.append((boxm((pcb_x, 0, A.US_Z), (A.A_US_PCB[2], A.A_US_PCB[0], A.A_US_PCB[1])), "#1f5fbf", 1.0))
    for s in (1, -1):
        M.append((pv.Cylinder(center=(pcb_x + A.A_US_PCB[2] / 2 + A.A_US_CAN[1] / 2, s * 13, A.US_Z), direction=(1, 0, 0),
                              radius=8, height=A.A_US_CAN[1]), "#c0c0c0", 1.0))
    # tilt servo lying on its side in the top-deck cut-out, shaft along y; horn arm + camera board
    M.append((boxm((A.TILT_X, A.CAM_Y + 16, A.TILT_Z - 5.9), (12.2, 22.7, 22.8)), "#3d85c6", 1.0))
    M.append((pv.Cylinder(center=(A.TILT_X, A.CAM_Y + 3.5, A.TILT_Z), direction=(0, 1, 0), radius=3.2, height=4), "#ffffff", 1.0))
    p = A.PITCH
    u = np.array([math.cos(p), 0, -math.sin(p)])         # optical axis
    C = np.array([A.CAM_X, A.CAM_Y, A.CAM_Z])
    arm = pv.Line((A.TILT_X, A.CAM_Y, A.TILT_Z), tuple(C - u * 1.6)).tube(radius=1.2)
    M.append((arm, "#cc0000", 1.0))
    cam = pv.Box(bounds=(-0.8, 0.8, -17, 17, -17, 17))
    cam.rotate_y(math.degrees(p), inplace=True); cam.translate(C - u * 0.8, inplace=True)
    M.append((cam, "#38761d", 1.0))
    lens = pv.Cylinder(center=tuple(C + u * 3), direction=tuple(u), radius=4.5, height=6)
    M.append((lens, "#111111", 1.0))
    M.append((pv.Line(tuple(C), (A.GROUND_HIT, A.CAM_Y, 0)), "#38761d", 1.0))
    M.append((pv.Line((A.TILT_X, A.CAM_Y - 25, A.TILT_Z), (A.TILT_X, A.CAM_Y + 35, A.TILT_Z)), "#cc0000", 1.0))
    return M


def dims(pl):
    L = []   # (p0, p1, text)
    xd = -95
    for z, t in ((A.M_TOP_TOP, f"{A.M_TOP_TOP}"), (A.M_MID_TOP, f"{A.M_MID_TOP}"), (A.TILT_Z, f"{A.TILT_Z:.1f}")):
        L.append(((xd, 80, 0), (xd, 80, z), f"z {t}"))
    L.append(((-45, -A.M_WHEEL_EDGES / 2, 0.5), (-45, A.M_WHEEL_EDGES / 2, 0.5), f"wheel edges {A.M_WHEEL_EDGES}"))
    for s in (1, -1):
        L.append(((-45, s * A.M_WHEEL_EDGES / 2, 0.5), (0, s * A.M_WHEEL_EDGES / 2, 0.5), ""))
    L.append(((A.LF_X, A.SIDE_Y + 14, A.ZO), (A.LR_X, A.SIDE_Y + 14, A.ZO), f"{A.M_LEFT_PAIR}"))
    L.append(((A.LF_X, A.SIDE_Y, A.ZO + 12), (A.LF_X, -A.SIDE_Y, A.ZO + 12), f"{A.M_SIDE_ACROSS}"))
    L.append(((A.DIAG_X, A.DIAG_Y, A.ZO + 6), (A.DIAG_X, -A.DIAG_Y, A.ZO + 6), f"{A.M_FRONT_DIAG}"))
    L.append(((A.US_X + 2, 30, 0), (A.US_X + 2, 30, A.M_US_BOTTOM), f"sonar bottom {A.M_US_BOTTOM}"))
    L.append(((-A.BACK[0] * 0 + A.BACK[0], 20, 0), (A.BACK[0], 20, A.BACK_Z), f"back ToF {A.BACK_Z:.0f}"))
    L.append(((A.TILT_X, A.CAM_Y - 30, A.M_TOP_TOP), (A.TILT_X, A.CAM_Y - 30, A.TILT_Z), f"{A.M_TILT_ABOVE_TOP}"))
    for p0, p1, t in L:
        if not t:
            pl.add_mesh(pv.Line(p0, p1), color="#cc0000", line_width=1)
            continue
        pl.add_mesh(pv.Line(p0, p1), color="#cc0000", line_width=2)
        at = np.array(p1) if t.startswith("z ") else (np.array(p0) + np.array(p1)) / 2
        pl.add_point_labels([at], [t], font_size=13, text_color="#cc0000",
                            shape_color="white", shape_opacity=0.8, point_size=1, always_visible=True)
    labels = {"camera": (A.CAM_X + 8, A.CAM_Y, A.CAM_Z + 14), "tilt axis": (A.TILT_X, A.CAM_Y + 38, A.TILT_Z),
              "HC-SR04": (A.US_X + 10, -20, A.US_Z + 6)}
    for n, (x, y, z, h) in A.TOF.items():
        labels[f"tof_{n}"] = (x + 18 * math.cos(math.radians(h)), y + 18 * math.sin(math.radians(h)), z + 7)
    pl.add_point_labels(list(labels.values()), list(labels.keys()), font_size=12, text_color="#4b1d78",
                        shape_color="white", shape_opacity=0.6, point_size=1, always_visible=True)


def shot(M, path, cam, title, with_dims=True):
    pl = pv.Plotter(off_screen=True, window_size=(1600, 1200))
    pl.set_background("white")
    floor = pv.Plane(center=(10, 0, -0.5), direction=(0, 0, 1), i_size=260, j_size=240, i_resolution=26, j_resolution=24)
    pl.add_mesh(floor, color="#f3f3f3", show_edges=True, edge_color="#dddddd")
    for m, c, op in M:
        pl.add_mesh(m, color=c, opacity=op, smooth_shading=False, specular=0.2)
    if with_dims:
        dims(pl)
    pl.add_text(title, font_size=11, color="black")
    pl.add_axes(xlabel="x fwd", ylabel="y left", zlabel="z")
    pl.camera_position = cam
    pl.enable_anti_aliasing("ssaa")
    pl.screenshot(path)
    pl.close()


if __name__ == "__main__":
    M = build()
    shot(M, os.path.join(HERE, "as_built_3d.png"), [(330, -290, 230), (10, 0, 75), (0, 0, 1)],
         "GuardianBot as built - front right (mm). Decks: Latest Cut 2 (as cut).dxf; sizes: user-measured 9 Dec 2026")
    shot(M, os.path.join(HERE, "as_built_3d_rear.png"), [(-300, 300, 210), (0, 0, 75), (0, 0, 1)],
         "GuardianBot as built - rear left (mm)")
    print("ok")
