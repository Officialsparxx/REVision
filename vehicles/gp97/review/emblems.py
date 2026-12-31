"""Estimated ornament relief fitted to the exterior. No artwork, fonts or texture files."""

import numpy as np
import shapely as sh
from shapely import affinity

from ..mesh import Mesh, join, oriented, unit
from ..outline import lift
from ..shape import landmark, normals

DOOR_CENTER = (720.0, 146.0)

# Simple, editable line skeletons in a 10 x 8 cell. Keep the reading direction
# when moving to the passenger side. No claim about the actual typeface.
GLYPHS = {
    "/": [[(1, -0.8), (9, 8.8)]],
    "1": [[(2, 6), (5, 8), (5, 0)], [(1.5, 0), (8.5, 0)]],
    "2": [[(0, 6), (2, 8), (8, 8), (10, 6.7), (10, 5.3), (0, 1), (0, 0), (10, 0)]],
    "5": [[(10, 8), (0, 8), (0, 4), (7.5, 4), (10, 3), (10, 1), (7.5, 0), (0, 0)]],
    "6": [[(9, 8), (3, 8), (0, 6), (0, 1.6), (2, 0), (8, 0), (10, 1.5), (10, 3), (8, 4.3), (0, 4.3)]],
    "A": [[(0, 0), (4, 8), (6, 8), (10, 0)], [(2, 3), (8, 3)]],
    "B": [
        [(0, 0), (0, 8), (8, 8), (9.8, 7), (9.8, 5.1), (8, 4), (0, 4)],
        [(8, 4), (10, 3), (10, 1), (8, 0), (0, 0)],
    ],
    "C": [[(10, 6.7), (8, 8), (2, 8), (0, 6), (0, 2), (2, 0), (8, 0), (10, 1.3)]],
    "D": [[(0, 0), (0, 8), (7, 8), (10, 6), (10, 2), (7, 0), (0, 0)]],
    "E": [[(10, 8), (0, 8), (0, 0), (10, 0)], [(0, 4), (8, 4)]],
    "G": [[(9.5, 7), (8, 8), (2, 8), (0, 6), (0, 2), (2, 0), (10, 0), (10, 3.7), (6, 3.7)]],
    "H": [[(0, 8), (0, 0)], [(0, 4), (10, 4)], [(10, 8), (10, 0)]],
    "I": [[(2, 0), (2, 8)]],
    "J": [[(0, 1.8), (2, 0), (7, 0), (9, 2), (9, 8)], [(5, 8), (10, 8)]],
    "L": [[(0, 8), (0, 0), (10, 0)]],
    "M": [[(0, 0), (0, 8), (5, 3), (10, 8), (10, 0)]],
    "N": [[(0, 0), (0, 8), (1, 8), (9, 0), (10, 0), (10, 8)]],
    "O": [
        [
            (0, 5),
            (1, 7),
            (3, 8),
            (7, 8),
            (9, 7),
            (10, 5),
            (10, 3),
            (9, 1),
            (7, 0),
            (3, 0),
            (1, 1),
            (0, 3),
            (0, 5),
        ]
    ],
    "P": [[(0, 0), (0, 8), (8, 8), (10, 7), (10, 5), (8, 4), (0, 4)]],
    "R": [[(0, 0), (0, 8), (8, 8), (10, 7), (10, 5), (8, 4), (0, 4)], [(5, 4), (10, 0)]],
    "S": [[(10, 8), (2, 8), (0, 7), (0, 5), (2, 4), (8, 4), (10, 3), (10, 1), (8, 0), (0, 0)]],
    "T": [[(0, 8), (10, 8)], [(5, 8), (5, 0)]],
    "U": [[(0, 8), (0, 2), (2, 0), (8, 0), (10, 2), (10, 8)]],
    "X": [[(0, 0), (10, 8)], [(0, 8), (10, 0)]],
    "Y": [[(0, 8), (5, 4), (10, 8)], [(5, 4), (5, 0)]],
}
GLYPHS["0"] = GLYPHS["O"]


def word(text, width, height, stroke=0.68, lean=0.27):
    lines, x = [], 0
    for char in text:
        if char != " ":
            for line in GLYPHS[char]:
                lines.append(sh.LineString([(x + a + lean * b, b) for a, b in line]))
        x += 6 if char in " I" else 14
    shape = sh.union_all([line.buffer(stroke, quad_segs=3, cap_style="square") for line in lines])
    x0, y0, x1, y1 = shape.bounds
    return affinity.translate(
        affinity.scale(shape, width / (x1 - x0), height / (y1 - y0), origin="center"),
        -(x0 + x1) / 2,
        -(y0 + y1) / 2,
    )


def plaque(shape, view, low, high):
    """Triangulate a planar outline with counters and conform the relief to the local surface."""
    parts = sh.get_parts(sh.constrained_delaunay_triangles(sh.segmentize(shape, 3)))
    coords = sh.get_coordinates(parts).reshape(-1, 4, 2)[:, :3]
    uv, indices = np.unique(coords.reshape(-1, 2), return_inverse=True, axis=0)
    faces = indices.reshape(-1, 3)
    if callable(view):
        p, n = view(uv)
    else:
        p = lift(uv, view)
        n = normals(p)
    # Top and bottom use the underlying panel normals. Rim walls have hard edges.
    top, base = p + high * n, p + low * n
    skin = oriented(Mesh(top, n, faces))
    edges = np.concatenate([skin.t[:, [0, 1]], skin.t[:, [1, 2]], skin.t[:, [2, 0]]])
    ones = np.unique(np.sort(edges, axis=1), return_index=True, return_counts=True, axis=0)
    a, b = edges[ones[1][ones[2] == 1]].T
    rim = np.stack([top[a], base[a], base[b], top[b]], axis=1)
    side = unit(np.cross(top[b] - top[a], n[a] + n[b]))
    corners = 4 * np.arange(len(a))[:, None, None] + np.array([[0, 1, 2], [0, 2, 3]])
    walls = Mesh(rim.reshape(-1, 3), np.repeat(side, 4, axis=0), corners.reshape(-1, 3))
    return join([skin, Mesh(base, -n, skin.t[:, ::-1]), oriented(walls)])


def emblems():
    # The 1998 front scan gives a span of about 26 px at 0.61 px/mm.
    z0, z1 = (landmark(k)[2] for k in ("emblemTip", "emblemTop"))
    crest = sh.Polygon([(0, z0), (21, z1 + 2), (0, z1 - 1.5), (-21, z1 + 2)])
    star = sh.Polygon(
        [(0, 5.6), (1.1, 1.1), (7.4, 0), (1.1, -1.1), (0, -5.6), (-1.1, -1.1), (-7.4, 0), (-1.1, 1.1)]
    )
    yield "noseEmblem", "gloss", plaque(crest.buffer(0.9), "front", -0.1, 1.45)
    yield (
        "noseEmblem",
        "chrome",
        join(
            [
                plaque(crest, "front", 1.35, 2.5),
                plaque(affinity.translate(star, 0, z1 - 10), "front", 3.3, 3.85),
            ]
        ),
    )
    yield "noseEmblem", "enamel", plaque(crest.buffer(-2.1), "front", 2.4, 3.4)

    # See registration.py. Use local seam and molding fractions in the 1997
    # and 1998 sedan photos, instead of relying on one absolute projection.
    gtp = affinity.translate(word("GTP", 176, 22, 1.16, 0.34), 3, 7)
    strip = affinity.skew(sh.box(-90, -17, 87, -6), xs=22)
    small = affinity.translate(word("SUPERCHARGED", 166, 7, 0.69), -1, -11.6)
    for sign, suffix in ((1, "L"), (-1, "R")):

        def on_door(outline, a, b, sign=sign):
            readable = affinity.scale(outline, sign, 1, origin=(0, 0))
            tilted = affinity.rotate(readable, 1.6, origin=(0, 0))
            mesh = plaque(affinity.translate(tilted, *DOOR_CENTER), "side", a, b)
            return mesh if sign == 1 else mesh.mirrored()

        name = "doorEmblem." + suffix
        yield name, "chrome", on_door(gtp.buffer(1.25).union(strip).buffer(0.35), -0.2, 2.6)
        yield name, "graphite", join([on_door(gtp, 2.55, 3.1), on_door(small, 2.55, 3.1)])

    # Low relief substitutes for the photographed contrast. Recess depth is unknown.
    for key, text, view, material, width, height, z, depth in (
        ("frontScript", "PONTIAC", "front", "paint", 198, 19, 106, 0.34),
        ("valanceScript", "PONTIAC", "rear", "graphite", 454, 34, 23, 0.8),
        ("deckScript", "GRAND PRIX", "rear", "paint", 355, 19, 486, 1.9),
    ):
        letters = word(text, width, height)
        if view == "rear":
            letters = affinity.scale(letters, -1, 1, origin=(0, 0))
        yield key, material, plaque(affinity.translate(letters, 0, z), view, -0.2, depth)
