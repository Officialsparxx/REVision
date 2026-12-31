"""16 x 6.5 in nine-spoke wheel, P225/60R16 tire and disc references.

Size, bolt circle, rotor diameter and thickness are documented. The window outlines are
the average of the drawn ones, which are all alike. Section depth, offset and caliper are
visual estimates. X points outboard and the origin is the wheel centre plane on the axle.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from ..common.kit import caliper, revolve, rotor, rounded, tire, tread, triangulate
from ..common.mesh import Mesh, grid, join, oriented
from . import badges
from .datums import DOCUMENTED, GROUND, TIRE_RADIUS, TIRE_WIDTH, TRACK, WB

RIM = DOCUMENTED["rim_diameter"][0] / 2
BEAD = DOCUMENTED["rim_width"][0] / 2
# Drawn radius of the visible rim. Everything on the face is given as a share of it.
LIP = 217.5
SPOKES = 9
# Distance of a window's edge from the point at 0.72 of the rim radius, every 12 degrees
# from the rim side to the hub side: on the face and at the inner end of its walls.
FACE_EDGE = [0.2277, 0.2312, 0.2430, 0.2654, 0.2736, 0.2534, 0.2245, 0.2026, 0.1896, 0.1842, 0.1857, 0.1938, 0.2085, 0.2273, 0.2391, 0.2435]
DEEP_EDGE = [0.1494, 0.1522, 0.1610, 0.1772, 0.1916, 0.1925, 0.1793, 0.1665, 0.1581, 0.1549, 0.1569, 0.1644, 0.1771, 0.1934, 0.2047, 0.2060]
CAP = 0.4344 * LIP
BADGE = 0.176 * LIP
# Estimated distance of the outer face from the wheel centre plane, by radius.
FACE = ([0, 40, 70, 94, 100, 150, 190, 207], [66, 65.5, 64, 61, 60, 60, 65, 70])


def edge(shares, step=6):
    """Closed window outline as (angle, distance) from its middle, evenly spaced in angle."""
    way = np.radians(np.arange(0, 360, step))
    known = np.radians(np.arange(0, 181, 12))
    return way, PchipInterpolator(known, shares)(np.minimum(way, 2 * np.pi - way)) * LIP


def turned(points, k):
    """One spoke points up, so the windows sit between the spokes."""
    a = -(k + 0.5) * 2 * np.pi / SPOKES
    return points @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


def face():
    """Spokes with a rounded edge around every window, and a flat cap over the hub."""
    crown = PchipInterpolator(*FACE)
    way, wide = edge(FACE_EDGE)
    _, deep = edge(DEEP_EDGE)
    ray = np.c_[np.sin(way), np.cos(way)]
    middle = np.array([0, 0.72 * LIP])
    high, low = middle + ray * wide[:, None], middle + ray * deep[:, None]
    rows = [(high + (low - high) * np.sin(a), 34 * (1 - np.cos(a))) for a in np.linspace(0, np.pi / 2, 11)]
    rows += [(low, 46), (low, 64)]
    parts = []
    for k in range(SPOKES):
        wall = grid(np.stack([np.c_[crown(np.hypot(*q.T)) - d, turned(q, k)] for q, d in rows]), closed=True)
        parts.append(oriented(wall if wall.n[: len(way), 0].mean() > 0 else Mesh(wall.p, -wall.n, wall.t)))
    region = sh.Point(0, 0).buffer(207, 90).difference(sh.Point(0, 0).buffer(CAP + 1.2, 60))
    region = region.difference(sh.union_all([sh.Polygon(turned(high, k)) for k in range(SPOKES)]))
    xy, t = triangulate(region, 4.5)
    q = np.hypot(*xy.T)
    n = np.c_[np.ones(len(q)), -crown(q, 1)[:, None] * xy / q[:, None]]
    parts.append(oriented(Mesh(np.c_[crown(q), xy], n / np.linalg.norm(n, axis=1, keepdims=True), t)))
    return join(parts)


def rim():
    """Outer lip."""
    outer = [(69, 206.5), (BEAD - 4, 209), (BEAD + 2, LIP - 4), (BEAD + 5, LIP - 0.5), (BEAD + 8, LIP - 1.5), (BEAD + 8.5, LIP - 4), (BEAD + 6, LIP - 6), (BEAD, LIP - 8), (60, 205)]
    return revolve(rounded(outer), 144, flip=True)


def barrel():
    """Inner barrel and drop centre behind the spokes, bare and dark with brake dust."""
    inner = [(60, 205), (44, 198), (30, 188), (-34, 176), (-62, 190), (-BEAD, RIM), (-BEAD - 6, LIP)]
    return revolve(rounded(inner), 144, flip=True)


def cap():
    """Hub cap that covers the wheel nuts."""
    out = [(48, CAP + 0.6), (59.5, CAP + 0.4), (61, CAP - 1.5), (63.5, 72), (65.5, BADGE + 5), (65.6, BADGE + 1), (64.4, BADGE), (64.4, BADGE - 1),
           (65.4, BADGE - 2.5), (66.6, 20), (67, 0.1)]  # fmt: skip
    return revolve(rounded(out, 3.0), 90, flip=True)


def build():
    """Left-side wheels at the documented tracks and wheelbase."""
    radius = DOCUMENTED["rotor"][0] / 2
    for index, track in enumerate(TRACK):
        name = ("front", "rear")[index]
        thick = DOCUMENTED[f"{name}_rotor_thickness"][0]
        centre = np.array([track / 2, index * WB, 0.0])
        for part, mat, m in [
            ("tire", "tire", tread(tire(TIRE_WIDTH, TIRE_RADIUS, RIM, BEAD, LIP, 936), TIRE_RADIUS)),
            ("wheel", "alloy", join([rim(), face(), cap()])),
            ("wheel", "chrome", join(list(badges.wheel_badge()))),
            ("wheel", "steel", barrel()),
            ("brakes", "cast", rotor(radius, thick)),
            ("brakes", "steel", caliper(index)),
        ]:
            m = Mesh(m.p + centre, m.n, m.t)
            if part == "tire":
                # Static contact patch. The unloaded radius is documented by the size code.
                m.p[:, 2] = np.maximum(m.p[:, 2], GROUND)
            yield f"{name}.{part}", mat, oriented(m)
