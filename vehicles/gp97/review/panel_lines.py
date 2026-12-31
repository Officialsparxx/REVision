"""Panel boundaries for the left-hand inspection diagram.

All diagram coordinates are in the original axle frame. Read the exposed
edges of the saved panels, then simplify for the navigation chart only.
Never feed these back into the surface or the measurement tools.
"""

import numpy as np
import shapely as sh

from ..datums import TRACK
from ..mesh import Mesh, rim
from ..outline import fair, poly, soft
from ..shape import curve
from .rotor_specs import OFFSET

TARGETS = {
    "doorFront.L": {"paint"},
    "doorRear.L": {"paint"},
    "rocker.L": {"paint"},
    "fender.L": {"paint"},
    "fuelDoor": {"paint"},
    "mirror.L": {"paint"},
    "headlamp.L": {"outerlens"},
    "taillamp.L": {"candy", "carmine"},
    "spoiler": {"paint"},
    "wheels.front.wheel.L": {"alloy", "gloss"},
}


def boundaries(rows):
    """Cancel the interior edges on faces oriented toward vehicle left."""
    edges = []
    for p, t in rows:
        a, b, c = p[t].transpose(1, 0, 2)
        faces = t[np.cross(b - a, c - a)[:, 0] > 0]
        edges.append(p[rim(Mesh(p, None, faces)), 1:])
    lines = sh.multilinestrings(sh.linestrings(np.concatenate(edges).round(5)))
    regions = sh.get_parts(sh.polygonize(sh.get_parts(sh.node(lines))))
    # Omit internal fittings, merge the partition joins and keep the outer rings.
    shape = sh.union_all(regions[sh.area(regions) > 10]).buffer(0.25).buffer(-0.25)
    return sorted(sh.get_parts(shape), key=lambda ring: -ring.area)


def windows(p, t):
    """Take the actual five window perimeters at the rear of the spoke returns."""
    edges = p[rim(Mesh(p, None, t))]
    radius = np.linalg.norm(edges[:, :, 1:], axis=2)
    wall = (np.abs(edges[:, :, 0] - TRACK[0] / 2 - OFFSET) < 1e-6) & (radius > 85)
    seg = edges[wall.all(1), :, 1:]
    openings = sh.get_parts(sh.polygonize(sh.linestrings(seg.round(6))))
    if len(openings) != 5 or np.ptp(sh.area(openings)) > 0.1:
        raise ValueError("Unexpected spoke pattern")
    return openings


def diagram(rows):
    result = {}

    def collect(name, items, tolerance=1.4):
        def line(item):
            outline = item.exterior if isinstance(item, sh.Polygon) else item
            return sh.get_coordinates(outline.simplify(tolerance)).round(1).tolist()

        result[name] = [line(item) for item in items]

    for key, finishes in TARGETS.items():
        selected = [(p, t) for m, p, t in rows[key] if m in finishes]
        if key == "wheels.front.wheel.L":
            (alloy,) = ((p, t) for m, p, t in rows[key] if m == "alloy")
            (caps,) = ((p, t) for m, p, t in rows[key] if m == "gloss")
            collect("openings", windows(*alloy), 0.75)
            nuts = boundaries([caps])
            if len(nuts) != 5:
                raise ValueError("Unexpected cover count")
            collect("lugs", nuts, 0.75)
        elif key == "spoiler":
            collect(key, [sh.convex_hull(sh.multipoints(selected[0][0][:, 1:]))])
        else:
            panels = boundaries(selected)
            count = 2 if key == "headlamp.L" else 1
            if len(panels) < count or panels[count - 1].area < 1000:
                raise ValueError("Unexpected diagram contour for " + key)
            collect(key, panels[:count])
    # Uncut construction curves describe fine trim too narrow for the
    # envelope chart. Keep them distinct from the measured sections.
    drawn = curve("side", "molding_front")
    base = soft(poly(fair(drawn[np.argmin(drawn[:12, 0]) :])).buffer(1), 8)
    collect("moulding", [base.intersection(sh.box(lo, 0, hi, 900)) for lo, hi in [(0, 1550), (1640, 4000)]])
    collect("handles", [soft(poly(fair(curve("side", "handle_" + end))), 24) for end in ("front", "rear")])
    collect("cladding", [sh.LineString(curve("side", "cladding"))])
    return result
