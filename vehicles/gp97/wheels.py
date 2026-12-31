"""16 x 6.5 in five-spoke wheel, P225/60R16 tire and disc references.

Size, bolt circle, rotor diameter and thickness are documented. The window
outlines follow the brochure's catalog photo. Section depth, offset, tread and
caliper are visual estimates. X points outboard and
the origin is the wheel centre plane on the axle.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator
from scipy.spatial import Delaunay

from .datums import DOCUMENTED, GROUND, TIRE_RADIUS, TIRE_WIDTH, TRACK, WB
from .mesh import Mesh, grid, join, oriented
from .outline import fair

RIM = DOCUMENTED["rim_diameter"][0] / 2
BEAD = DOCUMENTED["rim_width"][0] / 2
PCR = DOCUMENTED["bolt_circle"][0] / 2


def revolve(profile, n=108, flip=False):
    profile = np.array(profile, dtype=float)
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    rows = np.stack(
        [np.repeat(profile[:, :1], n, 1), profile[:, 1:] * np.cos(a), profile[:, 1:] * np.sin(a)], axis=-1
    )
    return grid(rows, flip=flip, closed=True)


def rounded(profile, step=5.0):
    """Resample a profile so revolved normals change only near its corners."""
    p = np.array(profile, dtype=float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.unique(np.r_[np.linspace(0, d[-1], int(d[-1] / step) + 2), d])
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def tire():
    w, r = TIRE_WIDTH / 2, TIRE_RADIUS
    a = [(-BEAD + 14, LIP - 2), (-BEAD + 1, LIP - 3), (-BEAD - 7, LIP + 4), (-w + 5, RIM + 38), (-w, RIM + 62), (-w + 3, RIM + 92),
         (-w + 14, r - 18), (-w + 23, r - 7), (-w + 36, r - 2)]
    tread = []
    for x in np.linspace(-62, 62, 5):
        tread += [(x - 13, r - 0.4), (x - 5, r), (x + 5, r), (x + 13, r - 0.4)]
        if x < 60:
            tread += [(x + 13.4, r - 7), (x + 17.6, r - 7)]
    side = [(-x, q) for x, q in a[::-1]]
    m = revolve(np.vstack([rounded(a, 7.0), tread, rounded(side, 7.0)]), 108)
    return m


def triangulate(region, step=5.0):
    """Even triangles inside a flat outline that may have holes."""
    a, b, c, d = region.bounds
    u, v = np.meshgrid(np.arange(a, c, step), np.arange(b, d, step * 0.866))
    u = u + (np.arange(len(u)) % 2)[:, None] * step / 2
    pts = sh.points(u.ravel(), v.ravel())
    pts = pts[sh.contains(region.buffer(-step * 0.45), pts)]
    edge = sh.get_coordinates(sh.segmentize(region, step))
    xy = np.unique(np.round(np.vstack([edge, sh.get_coordinates(pts)]), 6), axis=0)
    t = Delaunay(xy).simplices
    t = t[sh.contains(region.buffer(0.02), sh.points(xy[t].mean(1)))]
    u, v = xy[t[:, 1]] - xy[t[:, 0]], xy[t[:, 2]] - xy[t[:, 0]]
    area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    return xy, np.where(area[:, None] < 0, t[:, ::-1], t)[np.abs(area) > 1e-6]


# One window of the five-spoke wheel, read from the brochure's catalog photo (gp98Guide,
# PDF page 12, wheel D). Shares of the visible rim radius, from the hub outward.
LIP = 218.0
# Estimated distance of the outer face from the wheel centre plane, by radius.
FACE = ([0, 31, 62, 100, 150, 190, 215], [60, 61, 62, 64, 70, 78, 83])
NOSE_EDGE = np.array([[0, 0.483], [0.055, 0.488], [0.111, 0.500], [0.185, 0.542], [0.271, 0.623], [0.345, 0.709], [0.419, 0.783], [0.455, 0.826]])
NOSE_HOLE = np.array([[0, 0.505], [0.06, 0.511], [0.135, 0.549], [0.222, 0.611], [0.296, 0.697], [0.327, 0.738]])


def window(edge, outer, corner):
    """Closed outline: rounded nose toward the hub and an arc along the rim."""
    x, r = edge.T
    end = np.arctan2(x[-1], r[-1])
    arc = np.linspace(end, -end, 25)
    side = np.c_[x, r] * LIP
    nose = fair(np.vstack([side[:0:-1] * [-1, 1], side]), False, 60, 3, 1.5)
    p = np.vstack([nose, np.c_[np.sin(arc), np.cos(arc)] * outer * LIP])
    return sh.Polygon(p).buffer(0).buffer(-corner).buffer(corner)


def turned(points, k):
    """Windows sit between the spokes. One spoke points up."""
    a = -(k + 0.5) * 2 * np.pi / 5
    return points @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


def face():
    """Crowned spokes and hub. Every window edge rolls down in a quarter ellipse."""
    crown = PchipInterpolator(*FACE)
    hole = window(NOSE_HOLE, 0.822, 5)
    middle = np.array(hole.centroid.coords[0])
    low = sh.get_coordinates(sh.segmentize(hole.exterior, 3.0))[:-1]
    # Both outlines are sampled in the same directions from the middle, so the wall is not twisted.
    edge = sh.get_coordinates(sh.segmentize(window(NOSE_EDGE, 0.950, 7).exterior, 1.0))[:-1] - middle
    turn = np.arctan2(*edge.T)
    order = np.argsort(turn)
    way = np.arctan2(*(low - middle).T)
    reach = np.interp(way, turn[order], np.hypot(*edge[order].T), period=2 * np.pi)
    high = middle + np.c_[np.sin(way), np.cos(way)] * reach[:, None]
    rows = [(high + (low - high) * np.sin(a), 40 * (1 - np.cos(a))) for a in np.linspace(0, np.pi / 2, 11)]
    rows += [(low, 52), (low, 70)]
    parts = []
    for k in range(5):
        wall = grid(np.stack([np.c_[crown(np.hypot(*q.T)) - d, turned(q, k)] for q, d in rows]), closed=True)
        parts.append(oriented(wall if wall.n[: len(low), 0].mean() > 0 else Mesh(wall.p, -wall.n, wall.t)))
    lugs = [sh.Point(PCR * np.sin(a), PCR * np.cos(a)).buffer(20.5, 24) for a in np.arange(5) * 2 * np.pi / 5]
    region = sh.Point(0, 0).buffer(LIP * 0.985, 90).difference(sh.Point(0, 0).buffer(31.5, 32))
    region = region.difference(sh.union_all([sh.Polygon(turned(high, k)) for k in range(5)] + lugs))
    xy, t = triangulate(region, 4.0)
    q = np.hypot(*xy.T)
    n = np.c_[np.ones(len(q)), -crown(q, 1)[:, None] * xy / q[:, None]]
    parts.append(oriented(Mesh(np.c_[crown(q), xy], n / np.linalg.norm(n, axis=1, keepdims=True), t)))
    return join(parts)


def rim():
    """Lip, inner barrel and drop centre. Only the lip and barrel can be seen."""
    outer = [(BEAD, LIP - 4), (BEAD + 3, LIP), (BEAD + 7, LIP - 1), (BEAD + 8.5, LIP - 4), (BEAD + 7, LIP - 7), (BEAD, LIP - 9),
             (44, LIP * 0.93), (30, LIP * 0.86), (-34, 176), (-62, 190), (-BEAD, RIM), (-BEAD - 6, LIP)]  # fmt: skip
    return revolve(rounded(outer), 144, flip=True)


def cap():
    """Plain centre cap. The maker's lettering is not reproduced."""
    return revolve(rounded([(52, 31.5), (60, 31.3), (62.5, 29.5), (62.5, 27.5), (61.6, 27), (62.4, 26), (63.4, 14), (63.6, 0.1)], 2.0), 60, flip=True)


def lugs():
    """Black caps over the wheel nuts, in line with the spokes."""
    out = []
    for a in np.arange(5) * 2 * np.pi / 5:
        nut = revolve(rounded([(38, 20.4), (59.5, 20.3), (62, 18.5), (62, 14.5), (59, 13), (59, 11.5), (64, 10.5), (65.5, 8.5), (66, 0.1)], 2.0), 30, flip=True)
        nut.p[:, 1:] += PCR * np.array([np.sin(a), np.cos(a)])
        out.append(nut)
    return join(out)


def rotor(rear):
    r = DOCUMENTED["rotor"][0] / 2
    t = DOCUMENTED["rear_rotor_thickness" if rear else "front_rotor_thickness"][0]
    x = 6.0
    return revolve(rounded([(x - t, 84), (x - t, r - 1), (x - t + 1, r), (x - 1, r), (x, r - 1), (x, 84), (42, 78), (44, 74), (44, 34)], 12.0), 90, flip=True)


def caliper(rear):
    a = np.linspace(-0.42, 0.42, 21) + (np.pi if rear else 0.0)
    inner, outer = 88, 158
    w0, w1 = (-34, 27) if not rear else (-24, 24)
    section = sh.box(w0, inner, w1, outer).buffer(-9).buffer(9)
    ring = sh.get_coordinates(section.exterior)[:-1]
    rows = np.stack([np.c_[ring[:, 0], ring[:, 1] * np.cos(q), ring[:, 1] * np.sin(q)] for q in a])
    ends = [np.repeat(rows[i].mean(0)[None], len(ring), 0) * 0.5 + rows[i] * 0.5 for i in (0, -1)]
    mid = [np.repeat(rows[i].mean(0)[None], len(ring), 0) * 0.97 + rows[i] * 0.03 for i in (0, -1)]
    return grid(np.concatenate([[mid[0], ends[0]], rows, [ends[1], mid[1]]]), closed=True)


def build():
    """Left-side wheels at the documented tracks and wheelbase."""
    for index, track in enumerate(TRACK):
        name = ("front", "rear")[index]
        centre = np.array([track / 2, index * WB, 0.0])
        for part, mat, m in [
            ("tire", "tire", tire()),
            ("wheel", "alloy", join([rim(), face(), cap()])),
            ("wheel", "gloss", lugs()),
            ("brakes", "cast", rotor(index)),
            ("brakes", "steel", caliper(index)),
        ]:
            m = Mesh(m.p + centre, m.n, m.t)
            if part == "tire":
                # Static contact patch. The unloaded radius is documented by the size code.
                m.p[:, 2] = np.maximum(m.p[:, 2], GROUND)
            yield f"{name}.{part}", mat, oriented(m)
