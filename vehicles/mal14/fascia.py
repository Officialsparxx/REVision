"""The 2014 split grille, chin, corner blanks and front lamp families."""

import numpy as np
import shapely as sh

from .form import F, front, rear, sill
from .geometry import angles, bell, bezier, ease, outline, oval, rounded, span
from .marks import emblem
from .openings import CHIN, GRILLE, HEAD, POD, UPPER, polygon

FORE = [0, -1, 0]
AFT = [0, 1, 0]


def field(m, face, layer, name, mat, shape, depth, pitch=3.5, *, pair=True):
    """Map the same boundary to the recess, backing and transparent cover."""
    if callable(depth):

        def fn(u, z):
            return face(u, z, depth(u, z))
    else:

        def fn(u, z):
            return face(u, z, depth)

    m.sheet(layer, name, mat, shape, fn, pitch, paired=pair, flip=face is rear)


def surround(m, face, layer, name, mat, shape, outer, inner, *, pair=True):
    u, z = outline(shape, 2.7).T
    heights = span(inner, outer, 3)[:, None]
    m.grid(layer, name, mat, face(u, z, heights), loop=True, paired=pair)


def border(m, face, layer, name, mat, shape, lift, size, *, pair=True, n=10):
    m.bead(layer, name, mat, face(*outline(shape, 2.7).T, lift), size, closed=True, paired=pair, n=n)


def lattice(m, name, shape, z0, z1):
    """Staggered stepped bars, with the connecting webs set further back."""
    boundary = shape.buffer(-1)
    ux = span(-524, 524, 1610)
    dx = 46.0
    dz = 16.8
    step = 2.75 * np.tanh(7.5 * np.cos(2 * np.pi * ux / dx))
    for j, z in enumerate(np.arange(z0, z1, dz)):
        # Adjacent bars have opposite phase. Each clipped edge follows
        # the opening rather than projecting through the plated surround.
        h = z + (-1) ** j * step
        path = sh.LineString(np.column_stack([ux, h])) & boundary
        for line in sh.get_parts(path):
            if line.length < 2:
                continue
            x, y = sh.get_coordinates(line).T
            for key, levels in (
                ("grille", [(-2.4, -39), (-2.45, -14), (-1.67, -10.7)]),
                ("grilleEdge", [(-1.67, -10.7), (-1.15, -10), (1.2, -10), (2, -11)]),
                ("grille", [(2, -11), (2.45, -15), (2.45, -39)]),
            ):
                p = np.stack([front(x, y + d, lift) for d, lift in levels])
                m.grid("grille", name, key, p, FORE, paired=False)
        for center in np.arange(-11, 12) * dx + (j % 2) * dx / 2:
            # Connect on the shorter part of the opening. These dividers
            # have a small face with radiused corners and long dark sides.
            u = rounded([(-2.45, -40), (-2.45, -15), (2.45, -15), (2.45, -40)], 1.45, n=3)
            cut = boundary & sh.LineString([(center, z + 2.6), (center, z + dz - 2.6)])
            for v in sh.get_parts(cut):
                if v.length < 2:
                    continue
                h = span(v.bounds[1], v.bounds[3], 3)
                m.grid(
                    "grille",
                    name + ".webs",
                    "grille",
                    front(center + u[:, 0], h[:, None], u[:, 1]),
                    loop=True,
                    paired=False,
                )


def inlet(m):
    for name, shape, rim, z0, z1 in (("upper", UPPER, 7, 653, 755), ("lower", GRILLE, 25.5, 344, 628)):
        inner = shape.buffer(-rim, join_style="mitre")
        surround(m, front, "grille", name + ".throat", "black", shape, 1, -44, pair=False)
        field(m, front, "grille", name + ".void", "under", shape, -44, pair=False, pitch=7)
        field(
            m,
            front,
            "grille",
            name + ".bezel",
            "bright" if name == "lower" else "black",
            shape - inner,
            1.9,
            pair=False,
        )
        border(
            m,
            front,
            "grille",
            name + ".rim",
            "polish" if name == "lower" else "black",
            shape,
            1.75,
            2.4,
            pair=False,
        )
        border(m, front, "grille", name + ".inside", "gunmetal", inner, 0.3, 2.3, pair=False)
        surround(m, front, "grille", name + ".return", "grille", inner, 1.5, -14, pair=False)
        lattice(m, name + ".cells", inner, z0, z1)
    # Chrome under the narrow upper opening, sweeping up at both corners.
    curve = bezier((0, 662), (144, 662, 319, 671, 433, 682), (479, 687, 499, 708, 521, 739), n=71)
    u, z = curve.T
    w = span(0, 1, 10)[:, None]
    m.grid(
        "grille",
        "bridge",
        "polish",
        front(
            u + w * 9 * ease((u - 420) / 80),
            z - (20.0 + 14 * ease((u - 334) / 103)) * w,
            4 + 2.5 * np.sin(np.pi * w),
        ),
        FORE,
    )
    emblem(m, "grille", "bowtie", lambda u, z, h: front(u, 638 + z, 13 + h), 272)
    surround(m, front, "nose", "chin.duct", "dark", CHIN, 0, -38, pair=False)
    field(m, front, "nose", "chin.shade", "under", CHIN, -38, 6, pair=False)
    border(m, front, "nose", "chin.surround", "black", CHIN, 0, 3.2, pair=False)
    # Lower slats only. No shutter mechanism or moving flap is inferred.
    for i, (z, w) in enumerate(((237, 432), (271, 457))):
        u = span(-w, w, 187)
        h = np.array([-4, -3, 0, 2.4, 3, 3.3])[:, None]
        d = np.array([-29, -7, -3, -3.4, -7, -29])[:, None]
        m.grid(
            "nose", f"chin.slat{i}", "grilleEdge", front(u, z + h + 6.2 * (u / w) ** 2, d), FORE, paired=False
        )
    for u in range(-350, 351, 70):
        m.grid(
            "nose",
            "chin.vanes",
            "grille",
            front(u + span(-2.6, 2.6, 3), span(206, 308, 19)[:, None], -18),
            FORE,
            paired=False,
        )
    u = span(0, 1240, 252)
    z = sill(F + u)
    depth = np.array([0, -3.5, -7, -34, -87])[:, None]
    drop = np.array([0, 7, 18, 21, 16])[:, None] * (0.64 + 0.85 * ease((u - 405) / 412))
    m.grid("nose", "chin.airDam", "seal", front(u, z - drop, depth), [0.4, -1, 0])


def optic(m, layer, name, center, radii, *, kind="reflector", tilt=0.115):
    """Deep optically uncalibrated bowl. No bulb mount or beam model."""
    u, z = center
    a, b = radii
    t = angles(112)

    def part(r, d):
        x = a * np.sin(t) * r
        return front(u + x, z + tilt * x + b * np.cos(t) * r, d)

    def circles(mat, label, levels):
        m.grid(layer, name + "." + label, mat, np.stack([part(r, d) for r, d in levels]), FORE, loop=True)

    circles("black", "shade", [(1.09, -40), (1.05, -16), (0.99, -9.5), (0.95, -9)])
    circles("polish", "ring", [(1, -10), (0.976, -6.6), (0.90, -6.3), (0.863, -8.8)])
    if kind == "projector":
        circles("graphite", "barrel", [(0.88, -9), (0.84, -10), (0.80, -12), (0.74, -11), (0.68, -9)])
        circles("silver", "edge", [(0.72, -10), (0.688, -7), (0.652, -6.7), (0.61, -9.9)])
        circles("projector", "eye", [(r, -3.1 - 7.1 * (r / 0.65) ** 2) for r in span(0.65, 0.038, 18)])
        m.cap(layer, name + ".eye", "projector", part(0.038, -3.125), FORE)
        circles("crystal", "lens", [(r, -1.4 - 7.5 * (r / 0.68) ** 2) for r in span(0.68, 0.055, 12)])
        m.cap(layer, name + ".lens", "crystal", part(0.055, -1.449), FORE)
    else:
        # Alternating fluted ribs around a bright, dark-backed reflector.
        circles("silver", "reflector", [(r, -33 + 24 * (r / 0.89) ** 1.55) for r in span(0.89, 0.17, 11)])
        for i in range(0, len(t), 4):
            ribs = np.stack(
                [part(r, -32.4 + 24 * (r / 0.89) ** 1.55)[i : i + 2] for r in span(0.225, 0.875, 7)]
            )
            m.grid(layer, name + ".ribs", "flute", ribs, FORE)
        circles("polish", "lamp", [(0.19, -33), (0.154, -24), (0.144, -19)])
        m.cap(layer, name + ".lamp", "white", part(0.144, -19), FORE)


def headlights(m):
    layer = "headlamp"
    surround(m, front, layer, "lamp.bucket", "black", HEAD, 1, -57)
    field(m, front, layer, "lamp.back", "black", HEAD, -57, 5)
    # Optical details are tucked behind the uninterrupted cover.
    field(
        m, front, layer, "lamp.cover", "crystal", HEAD, lambda u, z: 2.2 + 3.8 * bell((u - 792) / 285), 2.85
    )
    border(m, front, layer, "lamp.gasket", "gap", HEAD, 1.15, 3.55)
    border(m, front, layer, "lamp.edge", "bright", HEAD.buffer(-5), 0.42, 1.75)
    brow = bezier(
        (534, 692),
        (603, 783, 1124, 786, 1345, 839),
        (1330, 827, 1317, 815, 1291, 800),
        (998, 754, 669, 767, 534, 692),
        n=85,
    )
    field(m, front, layer, "lamp.brow", "polish", polygon(brow) & HEAD.buffer(-5), -5, 2.3)
    mark = polygon(
        bezier(
            (1037, 736),
            (1060, 780),
            (1215, 803, 1284, 814, 1318, 824),
            (1277, 783, 1211, 751, 1148, 729),
            (1037, 736),
        )
    )
    border(m, front, layer, "lamp.marker", "polish", mark, -9.8, 3.1)
    field(m, front, layer, "lamp.marker", "amber", mark, -10, 2.8)
    for i in range(9):
        u = 1071 + i * 23
        v = sh.LineString([(u - 5, 694), (u + 6, 831)]).intersection(mark.buffer(-2))
        if v.length > 4:
            p = sh.get_coordinates(sh.segmentize(v, 2.1))
            m.bead(layer, "lamp.flutes", "marker", front(*p.T, -8), 2.7, n=7)
    # The lower silver reflector edge is a narrow sweep, not a DRL.
    q = bezier((526, 615), (695, 635, 960, 668, 1103, 699), n=132)
    m.bead(layer, "lamp.lower", "silver", front(*q.T, -2.5), 4.7)
    optic(m, layer, "lamp.high", (623, 672), (84, 47))
    with m.choice("lamps", "reflector"):
        optic(m, layer, "ls.low", (857, 709), (139, 52))
        band = polygon(
            bezier(
                (518, 605),
                (686, 630, 931, 648, 1160, 706),
                (1114, 713),
                (895, 680, 696, 669, 516, 637),
                (518, 605),
            )
        ) & HEAD.buffer(-9)
        field(m, front, layer, "ls.fluted", "silver", band, -2.4, 2.2)
        for j in range(4):
            q = bezier((520, 611 + j * 6), (699, 638 + j * 6, 963, 661 + j * 5, 1114, 699 + j * 3), n=148)
            m.bead(layer, "ls.prism", "flute", front(*q.T, -1.6), 1.3, n=7)
        field(m, front, layer, "ls.housing", "flute", HEAD.buffer(-7), -39, 4)
        border(m, front, layer, "ls.strip", "silver", HEAD.buffer(-11), -6, 4.2)
    with m.choice("lamps", "projector"):
        optic(m, layer, "lt.projector", (844, 705), (86, 57), kind="projector")
        field(m, front, layer, "lt.housing", "dark", HEAD.buffer(-7), -39, 4)
        border(m, front, layer, "lt.strip", "black", HEAD.buffer(-11), -6, 4.5)


def corners(m):
    layer = "corners"
    surround(m, front, layer, "corner.opening", "black", POD, 1.6, -42)
    border(m, front, layer, "corner.outer", "gap", POD, 0.6, 2.2)
    with m.choice("inserts", "blank"):
        field(
            m,
            front,
            layer,
            "ls.blank",
            "dark",
            POD,
            lambda u, z: -9 + 6.3 * bell((z - 301) / 13) * ease((u - 603) / 74),
            3.0,
        )
        border(m, front, layer, "ls.channel", "seal", POD.buffer(-7), -4.2, 3.1)
        q = bezier((622, 297), (707, 298, 804, 299, 852, 305), (879, 308, 895, 326, 908, 352), n=45)
        m.bead(layer, "ls.louver", "graphite", front(*q.T, -2.4), 2.6)
    with m.choice("inserts", "roundFog"):
        field(m, front, layer, "lt.insert", "black", POD, -41, 3.5)
        border(m, front, layer, "lt.cradle", "grille", POD.buffer(-14), -9, 6.0)
        optic(m, layer, "lt.fog", (777, 321), (61, 47), tilt=0)
        field(m, front, layer, "lt.fogLens", "crystal", polygon(oval(777, 321, 60, 45)), -3.0, 2.6)
        # Silver accent returns on the lit fascia.
        q = bezier((946, 266), (856, 266, 732, 260, 602, 262), (609, 293, 625, 350, 660, 374), n=47)
        m.bead(layer, "lt.accent", "bright", front(*q.T, -1), 5.7)


def fascia(m):
    inlet(m)
    headlights(m)
    corners(m)
