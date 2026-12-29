"""16 x 6.5 in five-spoke wheel, P225/60R16 tire and disc references.

Size, bolt circle, rotor diameter and thickness are documented. The spoke
section, offset, tread and caliper are visual estimates. X points outboard and
the origin is the wheel centre plane on the axle.
"""

import numpy as np
import shapely as sh

from .datums import DOCUMENTED, GROUND, TIRE_RADIUS, TIRE_WIDTH, TRACK, WB
from .mesh import Mesh, grid, join

RIM = DOCUMENTED["rim_diameter"][0] / 2
BEAD = DOCUMENTED["rim_width"][0] / 2
PCR = DOCUMENTED["bolt_circle"][0] / 2


def revolve(profile, n=120, flip=False):
    profile = np.array(profile, dtype=float)
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    rows = np.stack(
        [np.repeat(profile[:, :1], n, 1), profile[:, 1:] * np.cos(a), profile[:, 1:] * np.sin(a)], axis=-1
    )
    return grid(rows, flip=flip, closed=True)


def rounded(profile, step=3.0):
    """Resample a profile so revolved normals change only near its corners."""
    p = np.array(profile, dtype=float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.unique(np.r_[np.linspace(0, d[-1], int(d[-1] / step) + 2), d])
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def tire():
    w, r = TIRE_WIDTH / 2, TIRE_RADIUS
    a = [(-BEAD - 2, RIM - 2), (-BEAD - 6, RIM + 10), (-w + 6, RIM + 36), (-w, RIM + 62), (-w + 3, RIM + 92),
         (-w + 14, r - 18), (-w + 23, r - 7), (-w + 36, r - 2)]
    tread = []
    for x in np.linspace(-62, 62, 5):
        tread += [(x - 13, r - 0.4), (x - 5, r), (x + 5, r), (x + 13, r - 0.4)]
        if x < 60:
            tread += [(x + 13.4, r - 7), (x + 17.6, r - 7)]
    side = [(-x, q) for x, q in a[::-1]]
    m = revolve(np.vstack([rounded(a), tread, rounded(side)]), 132)
    return m


def spoke_depth(q):
    """Face is dished at the hub and rises into the rim lip."""
    return np.interp(q, [0, 40, 78, 120, 165, 200], [40, 41, 47, 56, 62, 66])


def triangulate(region, step=5.0):
    a, b, c, d = region.bounds
    u, v = np.meshgrid(np.arange(a, c, step), np.arange(b, d, step))
    pts = sh.points(u.ravel(), v.ravel())
    pts = pts[sh.contains(region.buffer(-step * 0.45), pts)]
    edge = sh.segmentize(region, step)
    from scipy.spatial import Delaunay

    xy = np.unique(np.round(np.vstack([sh.get_coordinates(edge), sh.get_coordinates(pts)]), 6), axis=0)
    t = Delaunay(xy).simplices
    t = t[sh.contains(region.buffer(0.02), sh.points(xy[t].mean(1)))]
    u, v = xy[t[:, 1]] - xy[t[:, 0]], xy[t[:, 2]] - xy[t[:, 0]]
    cross = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    t = np.where(cross[:, None] < 0, t[:, ::-1], t)
    return xy, t[np.abs(cross) > 1e-6]


def spokes():
    windows = []
    for k in range(5):
        a = np.pi / 2 + (k + 0.5) * 2 * np.pi / 5
        t = np.linspace(-1, 1, 25)
        outer = 184 * np.exp(1j * (a + t * 0.44))
        inner = 88 * np.exp(1j * (a - t * 0.24))
        z = np.r_[outer, inner]
        windows.append(sh.Polygon(np.c_[z.real, z.imag]).buffer(-13).buffer(13))
    face = sh.Point(0, 0).buffer(197, 48).difference(sh.union_all(windows))
    lugs = [sh.Point(PCR * np.cos(a), PCR * np.sin(a)).buffer(12) for a in np.pi / 2 + np.arange(5) * 2 * np.pi / 5]
    face = face.difference(sh.union_all(lugs)).difference(sh.Point(0, 0).buffer(33))
    xy, t = triangulate(face)
    q = np.hypot(*xy.T)
    # Round the spoke edges toward the windows.
    edge = sh.distance(sh.union_all(windows).boundary, sh.points(xy))
    x = spoke_depth(q) - 9 * np.exp(-((edge / 8.0) ** 1.5))
    p = np.c_[x, xy]
    n = np.zeros_like(p)
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    for k in range(3):
        np.add.at(n, t[:, k], f)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    parts = [Mesh(p, n, t)]
    for hole, depth in [(w, 34) for w in windows] + [(c, 22) for c in lugs]:
        ring = sh.get_coordinates(sh.segmentize(hole.exterior, 5))[:-1]
        top = spoke_depth(np.hypot(*ring.T)) - (9 if depth == 34 else 0)
        rows = np.stack([np.c_[top - d, ring] for d in (0, depth * 0.5, depth)])
        parts.append(grid(rows, closed=True, flip=True))
    return join(parts)


def rim():
    outer = [(BEAD - 2, RIM + 9), (BEAD + 3, RIM + 9), (BEAD + 4, RIM + 5), (BEAD, RIM - 3), (BEAD - 10, RIM - 7),
             (BEAD - 18, 195), (52, 192), (22, 180), (-30, 172), (-60, 190), (-BEAD, RIM), (-BEAD - 4, RIM + 9)]
    return revolve(rounded(outer), flip=True)


def cap():
    return revolve([(43, 33), (46, 33), (48, 31), (49, 27), (49.5, 14), (49.6, 0.1)], 48, flip=True)


def lugnuts():
    out = []
    for a in np.pi / 2 + np.arange(5) * 2 * np.pi / 5:
        nut = revolve([(16, 9.5), (39, 9.5), (41, 8), (42, 0.1)], 6, flip=True)
        nut.p[:, 1:] += PCR * np.array([np.cos(a), np.sin(a)])
        out.append(nut)
    return join(out)


def rotor(rear):
    r = DOCUMENTED["rotor"][0] / 2
    t = DOCUMENTED["rear_rotor_thickness" if rear else "front_rotor_thickness"][0]
    x = 6.0
    return revolve(rounded([(x - t, 84), (x - t, r - 1), (x - t + 1, r), (x - 1, r), (x, r - 1), (x, 84), (17, 78), (19, 74), (19, 34)]), 96, flip=True)


def caliper(rear):
    a = np.linspace(-0.42, 0.42, 21) + (np.pi if rear else 0.0)
    inner, outer = 88, 158
    w0, w1 = (-34, 27) if not rear else (-24, 24)
    section = sh.box(w0, inner, w1, outer).buffer(-9).buffer(9)
    ring = sh.get_coordinates(section.exterior)[:-1]
    rows = np.stack([np.c_[ring[:, 0], ring[:, 1] * np.cos(q), ring[:, 1] * np.sin(q)] for q in a])
    ends = [np.repeat(rows[i].mean(0)[None], len(ring), 0) * 0.5 + rows[i] * 0.5 for i in (0, -1)]
    mid = [np.repeat(rows[i].mean(0)[None], len(ring), 0) for i in (0, -1)]
    return grid(np.concatenate([[mid[0], ends[0]], rows, [ends[1], mid[1]]]), closed=True)


def orient(m):
    """Keep geometric winding in agreement with the stored normals."""
    face = np.cross(m.p[m.t[:, 1]] - m.p[m.t[:, 0]], m.p[m.t[:, 2]] - m.p[m.t[:, 0]])
    wrong = (face * m.n[m.t].sum(1)).sum(1) < 0
    t = m.t.copy()
    t[wrong] = t[wrong][:, ::-1]
    return Mesh(m.p, m.n, t)


def build():
    """Left-side wheels at the documented tracks and wheelbase."""
    for index, track in enumerate(TRACK):
        name = ("front", "rear")[index]
        centre = np.array([track / 2, index * WB, 0.0])
        for part, mat, m in [
            ("tire", "tire", tire()),
            ("wheel", "alloy", join([rim(), spokes(), cap()])),
            ("wheel", "chrome", lugnuts()),
            ("brakes", "cast", rotor(index)),
            ("brakes", "steel", caliper(index)),
        ]:
            m = Mesh(m.p + centre, m.n, m.t)
            if part == "tire":
                # Static contact patch. The unloaded radius is documented by the size code.
                m.p[:, 2] = np.maximum(m.p[:, 2], GROUND)
            yield f"{name}.{part}", mat, orient(m)
