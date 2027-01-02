"""Hand-built applique shapes for the standard Z28. Dimensions and relief estimated.

See the front, side and rear photographs, the year-specific emblem records and
the replacement set in exterior.json. Lettering is expressed in local outlines,
not a texture or a reflected copy on the passenger side.
"""

import numpy as np
import shapely as sh
from shapely import affinity

from vehicles.common.mesh import join

from .emblem import bowtie
from .panels import brightwork, rect


def z28():
    """Three forward-raked letters, laid out in a flat local frame."""
    z = sh.Polygon([
        (0, 0), (55, 0), (55, 7), (26, 7), (55, 23),
        (55, 30), (0, 30), (0, 23), (29, 23), (0, 7),
    ])
    two = sh.Polygon([
        (56, 0), (110, 0), (110, 7), (76, 7), (76, 12), (102, 12),
        (106, 13), (110, 16), (111, 21), (110, 26), (107, 29),
        (103, 30), (56, 30), (56, 23), (91, 23), (91, 18),
        (66, 18), (61, 17), (57, 14), (56, 10),
    ])
    eight = sh.union(rect(139, 22.5, 54, 15, 7.4), rect(139, 7.5, 54, 15, 7.4))
    for level in (9, 21):
        eight = eight.difference(rect(139, level, 17, 5, 0.9))
    return [affinity.skew(glyph, xs=23, origin=(0, 0)) for glyph in (z, two, eight)]


def lettering(s, z, sign, scale=1.0, rear=False):
    # S increases from front to rear down the left side. Preserve reading order
    # before the passenger's panel is reflected across the vehicle centerline.
    def place(poly, u, v):
        item = affinity.translate(poly, xoff=u, yoff=v)
        item = affinity.scale(item, xfact=scale * sign, yfact=scale, origin=(0, 0))
        return affinity.translate(item, xoff=s, yoff=z)

    row = []
    for path in z28():
        shape = place(path, -89 + (44 if rear else 0), -15)
        row.append(brightwork(shape, "mark", "gloss", raise_by=2.6, step=1.1)["mark.gloss"])
    parts = {"script.gloss": join(row)}
    if rear:
        parts.update(brightwork(place(bowtie(), -88, 0), "bowtie", "lampred", raise_by=2.6, step=1.0))
    return parts


def front():
    """Full nose crest returned once. Its base sits on the mirror plane."""
    from .shape import FRONT

    def patch(name, mat, path, base, relief):
        points = np.asarray(path) + [FRONT, 0]
        return brightwork(sh.Polygon(points), name, mat, base, relief, step=0.95)

    parts = patch("shield", "chrome", [
        (-19, 315), (19, 315), (19, 252), (16, 249), (0, 244), (-16, 249), (-19, 252),
    ], 0.1, 3.2)
    parts.update(patch("crest", "gloss", [
        (-17, 313), (17, 313), (17, 253), (0, 247), (-17, 253),
    ], 3.3, 0.8))
    for i, mat in enumerate(("lampred", "white", "blue")):
        left = i * 10 - 15
        parts.update(patch("stripe", mat, [
            (left, 268), (left + 10, 268), (left + 10, 312), (left, 312),
        ], 4.1, 0.55))
    icon = affinity.scale(bowtie(), xfact=0.27, yfact=0.27, origin=(0, 0))
    parts.update(brightwork(affinity.translate(icon, xoff=FRONT, yoff=258), "inset", "lampred", 4.1, 0.6, 0.5))
    return parts


def camaro(s, z, scale=1.0, spacing=9.0):
    """Six closed letter outlines to cut into the grille or rear finish panel."""
    outer = rect(0, 0, 48, 28, 8)
    inner = rect(0, 0, 36, 16, 3.5)
    o = outer.difference(inner)
    c = o.difference(sh.box(14, -6, 28, 6))
    arch = outer.union(sh.box(-24, -14, 24, 0))
    a = arch.difference(rect(0, 4, 36, 9, 3)).difference(sh.box(-18, -20, 18, -6))
    m = arch.difference(sh.box(-18, -20, -3, 8)).difference(sh.box(3, -20, 18, 8))
    r = rect(0, 4.5, 48, 19, 7).difference(rect(0, 4.5, 36, 8, 3))
    r = r.union(sh.box(-24, -14, -18, 8))
    r = r.union(sh.Polygon([(-6, -4), (14, -14), (25, -14), (5, -3)]))
    result = []
    for i, letter in enumerate((c, a, m, a, r, o)):
        center = (i - 2.5) * (48 + spacing)
        scaled = affinity.scale(letter, xfact=scale, yfact=scale, origin=(0, 0))
        result.append(affinity.translate(scaled, xoff=s + center * scale, yoff=z))
    return sh.union_all(result)
