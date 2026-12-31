"""Body-space cross checks. Each value comes from original triangles in mm.

Never substitute nearest vertices for a section. At a crease or on a split
batch the same crossing may be reported more than once.
"""

from functools import lru_cache

import numpy as np

from ..datums import FRONT, GROUND
from ..review.source_check import require
from ..shape import LANDMARKS
from .source import collect


def edge_cut(mesh, axis, at):
    """Segment endpoints on the given plane, including coincident edges."""
    xyz = mesh.p[mesh.t]
    signed = xyz[:, :, axis] - at
    hits = xyz[(signed.min(1) <= 0) & (signed.max(1) >= 0)]
    a, b = hits.reshape(-1, 3), hits[:, [1, 2, 0]].reshape(-1, 3)
    da, db = a[:, axis] - at, b[:, axis] - at
    keep = da * db < 0
    u = da[keep] / (da[keep] - db[keep])
    return np.vstack((a[da == 0], a[keep] + u[:, None] * (b[keep] - a[keep])))


def ray(mesh, axis, q):
    """All line intersections in the requested coordinate direction."""
    j, k = (axis + 1) % 3, (axis + 2) % 3
    tri = mesh.p[mesh.t]
    within = np.ones(len(tri), bool)
    for i in (j, k):
        within &= (tri[:, :, i].min(1) <= q[i]) & (tri[:, :, i].max(1) >= q[i])
    a, b, c = tri[within].transpose(1, 0, 2)
    u, v, h = b - a, c - a, np.asarray(q) - a
    det = u[:, j] * v[:, k] - u[:, k] * v[:, j]
    good = abs(det) > 1e-11
    basis = np.where(good, det, 1)
    m = (h[:, j] * v[:, k] - h[:, k] * v[:, j]) / basis
    n = (u[:, j] * h[:, k] - u[:, k] * h[:, j]) / basis
    hit = good & (m >= -1e-9) & (n >= -1e-9) & (m + n <= 1 + 1e-9)
    return (a[:, axis] + m * u[:, axis] + n * v[:, axis])[hit]


def checks(rows):
    @lru_cache(None)
    def surface(part, materials=()):
        return collect(rows, part, materials)

    result = {}
    for name in ("windshield", "backlight"):
        all_parts = surface(name)
        glazing = surface(name, ("gloss", "solar"))
        stations = []
        for i in range(5):
            key = f"{name}Edge{i}"
            x, y, z = LANDMARKS["points"][key]["at"]
            line = edge_cut(all_parts, 1, y)
            edge = line[np.argmax(line[:, 0])]
            stations.append(dict(mark=key, point=edge.tolist(), delta=(edge - [x, y, z]).tolist()))
        widths = []
        for x in range(0, 801, 25):
            line = edge_cut(glazing, 0, x)
            if len(line):
                widths.append([x, *line[line[:, 1].argmin(), 1:], *line[line[:, 1].argmax(), 1:]])
        result[name] = dict(pillars=stations, sectionsYZ=widths)

    # Sample the exposed painted bridge using the outer edge of the
    # seal, rather than the transparent pane or the ceramic border.
    back = surface("backlight")
    lid = surface("decklid", ("paint",))
    spans = []
    for x in range(0, 621, 10):
        a = edge_cut(back, 0, x)
        b = edge_cut(lid, 0, x)
        if len(a) and len(b):
            end, start = a[:, 1].max(), b[:, 1].min()
            spans.append([x, end, start, start - end])
    require(len(spans) == 63 and min(s[-1] for s in spans) > 0, "Rear glass and deck cross")
    result["rearLedge"] = spans

    # TC 97-161, pp. 10, 12 and 14. Glabella to the side pane is a
    # near-reference. The forehead and header targets are not located.
    # Keep the two observations separate even on a mirrored model.
    side = surface("glass.front.L", ("solar",))
    glass = surface("windshield", ("gloss", "solar"))
    readings = []
    for x, aft, high, hs, hw in ((386, 2258, 1099, 352, 545), (360, 2260, 1103, 342, 512)):
        y, z = aft - FRONT, high + GROUND
        pane = ray(side, 0, [0, y, z])
        require(len(pane), "Side-glass station")
        offsets = []
        for dz in (0, 20, 40, 60):
            screen = ray(glass, 1, [x, 0, z + dz])
            require(len(screen), "Front-glass station")
            offsets.append([dz, y - screen.max()])
        readings.append(
            dict(
                ref=[x, y, z],
                sideDatum=hs,
                lateral=pane.min() - x,
                frontDatum=hw,
                horizontalAtHeightOffset=offsets,
            )
        )
    result["transportCanada"] = readings
    return result
