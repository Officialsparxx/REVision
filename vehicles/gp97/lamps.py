"""Headlamps and tail lamps: lens, gasket, rows and an estimated reflector behind.

Lens outlines, the split between the units, the amber section and the rows come from
the photos. Reflector depth, bulb covers and flute depth are visual estimates.
"""

import numpy as np
import shapely as sh

from .mesh import Mesh, cut, edge_frame, hem, refine, ribbon, rim, shaded, split, tube
from .outline import Region, ahead, behind, fair, flat, lattice, lift, poly, soft
from .shape import normals, traced


def by_side(mesh, d):
    """Both sides of a line without a gap."""
    for _ in range(2):
        value = d(mesh.p)
        mesh = refine(mesh, (np.abs(value[mesh.t]) < 6).any(1) & (np.ptp(value[mesh.t], axis=1) > 2.5))
    m, side = cut(mesh, d(mesh.p))
    return tuple(Mesh(m.p, m.n, m.t[side * k > 0]).compact() for k in (1, -1))


def housing(face, back):
    """Side walls from just behind the lens to the edge of the reflector."""
    local, p, n, out = edge_frame(face)
    return ribbon(local, [p - 2 * n, back[np.unique(rim(face))]], [-out, -out])


def frame(kit, name, rest, opening, lens, view, where, shift):
    """Cut the opening and place the black gasket around the lens."""
    piece, rest = split(rest, Region(opening, view, where), 4.0)
    inside = Region(lens, view, step=2.0)
    glass, gasket = split(piece, inside, 0)
    kit.add(name, "seal", gasket.moved(-shift))
    kit.add(name, "seal", hem(piece.moved(-shift), 14.0, 1.2))
    # The gasket steps down to the lens.
    kit.add(name, "seal", hem(gasket.moved(-shift), 5.0, 0.8, lambda p: np.abs(inside(p)) < 4))
    return glass, rest


# ---- front ----------------------------------------------------------------------------

DIVIDER = ((250, 300, 331), (877, 899, 892))


def unit_line(z):
    """Joint between the headlamp and the turn lamp, as unrolled length."""
    return 715 + 0.13 * (z - 285)


def amber_line(z):
    low = np.polyfit(*DIVIDER, 2)
    return np.polyval(low, z)


def head(kit, rest):
    opening = soft(poly(fair(flat(traced("lampOpening"), "nose"), blur=6)), 8)
    lens = soft(poly(fair(flat(traced("lampLens"), "nose"), blur=6)), 8)
    glass, rest = frame(kit, "headlamp", rest, opening, lens, "nose", ahead, 1.5)

    def joint(p):
        q = flat(p, "nose")
        return unit_line(q[:, 1]) - q[:, 0]

    main, turn = split(glass, joint, 7.0)
    kit.add("headlamp", "trim", split(split(glass, joint, -9.0)[0], joint, -9.0)[1].moved(-7.0))
    for part in (main, turn):
        kit.add("headlamp", "outerlens", part)
        # The clear lens has a deep skirt that shows as a pale rim.
        kit.add("headlamp", "alloy", hem(part.moved(-1.0), 17.0, 0.6))
    z = np.array([150.0, 400.0])
    left = np.c_[unit_line(z) - 4, z]
    right = np.c_[unit_line(z) + 4, z]
    main_shape = lens.intersection(sh.Polygon([[0, 150], *left, [0, 400]])).buffer(-0.6)
    turn_shape = lens.intersection(sh.Polygon([*right, [1300, 400], [1300, 150]])).buffer(-0.6)

    # Two bowls open straight ahead, with upright flutes across both.
    face = lattice(main_shape, "nose", (1.7, 3.6))
    x, y, z = face.p.T
    deep = y + 13
    for (u, h), reach in (((505, 268), 60), ((626, 276), 70)):
        c = lift([(u, h)], "nose")[0]
        r2 = (x - c[0]) ** 2 + (z - c[2]) ** 2
        deep = np.maximum(deep, c[1] + reach - r2 / 84)
        cover = np.array([[0, reach - 6, 0], [0, 27, 0], [0, 21, 0], [0, 19, 0]]) + c
        kit.add("headlamp", "chrome", tube(cover, [11, 11, 8, 0.4], 20))
    deep = deep + 1.1 * np.cos(2 * np.pi * x / 12)
    kit.add("headlamp", "chrome", shaded(Mesh(np.c_[x, deep, z], face.n, face.t)))
    kit.add("headlamp", "chrome", housing(face, np.c_[x, deep, z]))

    # Turn lamp: fluted bowl, a curved divider, then the amber end.
    face = lattice(turn_shape, "nose", (2.6, 1.6))
    q = flat(face.p, "nose")
    amber = q[:, 0] - amber_line(q[:, 1])
    c = lift([(792, 284)], "nose")[0]
    r = np.linalg.norm(face.p - c, axis=1)
    depth = np.where(amber > 0, 13.0, 13 + 20 * np.exp(-((r / 52) ** 2)))
    wave = np.where(amber > 0, q[:, 1], q[:, 1] + 0.55 * np.abs(q[:, 0] - 792))
    depth = depth + 1.0 * np.cos(2 * np.pi * wave / 9)
    kit.add("headlamp", "chrome", shaded(face.moved(-depth)))
    kit.add("headlamp", "chrome", housing(face, face.moved(-depth).p))
    amber_side = lambda p: flat(p, "nose")[:, 0] - amber_line(flat(p, "nose")[:, 1])  # noqa: E731
    kit.add("headlamp", "citrine", by_side(turn, amber_side)[0].moved(-5.0))
    z = np.linspace(200, 350, 60)
    line = np.c_[amber_line(z), z]
    line = line[sh.contains_xy(turn_shape.buffer(-1), line)]
    path = lift(line, "nose")
    kit.add("headlamp", "chrome", tube(path - normals(path) * 7, 2.6, 10))
    bulb = lift([(792, 284)], "nose")
    axis = normals(bulb)[0]
    kit.add("headlamp", "signal", tube(bulb[0] - axis * np.array([[30], [16], [10], [8]]), [8, 8, 5.5, 0.4], 16))
    return rest


# ---- rear -----------------------------------------------------------------------------

LENS = [(785, 627), (689, 638), (618, 634), (560, 623), (507, 607), (462, 591), (428, 573), (398, 553), (378, 533),
        (367, 512), (363, 495), (360, 470), (361, 452), (500, 452), (628, 453), (740, 452), (830, 450), (849, 462),
        (855, 495), (851, 530), (839, 565), (823, 600), (806, 618)]  # fmt: skip
ROW, BLOCK, AMBER, PITCH = 500.0, 460.0, 811.0, 12.5


def reverse_line(z):
    """Clear section of the upper row, inboard of this unrolled length."""
    return np.interp(z, [508, 556, 610], [549, 549, 575])


def tail(kit, rest):
    opening = soft(poly(fair(flat(traced("tailOpening"), "tail"), blur=8)), 10)
    lens = soft(poly(fair(LENS, blur=8)), 9)
    glass, rest = frame(kit, "taillamp", rest, opening, lens, "tail", behind, 1.0)
    kit.add("taillamp", "gloss", hem(glass.moved(-1.5), 16.0, 0.6))
    # The ribs run on under the gasket.
    face = lattice(lens.buffer(3.5), "tail", (7.0, PITCH / 8))

    def low(p):
        return ROW - flat(p, "tail")[:, 1]

    def clear(p):
        q = flat(p, "tail")
        return np.minimum(reverse_line(q[:, 1]) - q[:, 0], q[:, 1] - ROW)

    def inner(p):
        return BLOCK - flat(p, "tail")[:, 0]

    def outer(p):
        return flat(p, "tail")[:, 0] - AMBER

    row, upper = by_side(glass, low)
    white, red = by_side(upper, clear)
    kit.add("taillamp", "outerlens", white)
    kit.add("taillamp", "candy", red)
    amber, red = by_side(row, outer)
    kit.add("taillamp", "citrine", amber)
    kit.add("taillamp", "candy", red)

    def ribbed(mesh, base, height):
        rise = flat(mesh.p, "tail")[:, 1] - ROW
        return shaded(mesh.moved(-base - height * np.abs(np.cos(np.pi * rise / PITCH)) ** 3))

    row, upper = by_side(face, low)
    white, red = by_side(upper, clear)
    kit.add("taillamp", "chrome", ribbed(white, 9.0, 4.0))
    kit.add("taillamp", "lampred", ribbed(red, 7.0, 3.5))
    amber, row = by_side(row, outer)
    block, dark = by_side(row, inner)
    kit.add("taillamp", "signal", ribbed(amber, 9.0, 1.0))
    kit.add("taillamp", "lampred", ribbed(block, 9.0, 1.0))
    kit.add("taillamp", "lampdark", ribbed(dark, 12.0, 1.0))
    # Upper and lower rows are separated by a dark web.
    line = np.c_[np.linspace(366, 852, 90), np.full(90, ROW)]
    path = lift(line, "tail")
    kit.add("taillamp", "gloss", tube(path - normals(path) * 5.5, 2.0, 8))
    return rest
