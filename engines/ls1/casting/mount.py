"""One 22179268-style isolator, used twice. Local +X points out of the block.

The flat attachment feet are the origin plane. Dimensions of the pressing,
elastomer, sleeve, steps and offsets are estimated from the GM and A5314 views.
No bolts, vehicle brackets, load, preload or rubber travel are inferred.
"""

from .datums import MOUNT_HOLES
from .kernel import X, Y, cut, cylinder, fillet_at, fuse, loft, prism, rect

AXIS = (34, 6)  # X, Z in the local section
SLEEVE_R, EYE_R = 11.6, 6.55
THICKNESS = 2.4
FLANGE = [(y, 56) for y in (-29, 0, 29)] + [(-22, -67), (0, -71), (22, -67)]


def feet():
    """Stepped rear pressing with four pads, drawn returns and a stiffened back."""
    half = [
        (42, 51),
        (60, 51),
        (68, 44),
        (68, 34),
        (60, 27),
        (43, 27),
        (43, -26),
        (59, -26),
        (68, -33),
        (68, -44),
        (60, -50),
        (37, -53),
    ]
    outline = half + [(-y, z) for y, z in reversed(half)]
    base = prism(X, 0, THICKNESS, outline, 6)
    # A shallow draw in the centre leaves the mounting ears flat.
    land = prism(X, 2, 8, rect(-42, 42, -47, 45), 5)
    land = fillet_at(land, X, 8, 2)
    step = prism(
        Y,
        -39,
        39,
        [
            (1, -42),
            (2, 46),
            (7, 50),
            (11, 52),
            (11, 46),
            (8, 42),
            (8, -43),
            (16, -50),
            (18, -53),
            (13, -53),
            (6, -49),
        ],
        1.6,
    )
    lower = prism(
        X,
        15,
        17.4,
        [(-39, -50), (39, -50), (39, -63), (28, -75), (12, -81), (-12, -81), (-28, -75), (-39, -63)],
        4,
    )
    upper = prism(X, 9, 11.4, rect(-40, 40, 45, 72), 3)
    back = fuse(base, land, step, lower, upper)
    draws = [
        prism(X, -1, 4, rect(-37, 37, -41, -21), 4),
        prism(X, -1, 4, rect(-34, 34, 18, 39), 3),
        prism(X, -1, 4, rect(-8, 8, -34, 32), 3),
    ]
    for y in (-21, 21):
        draws.append(prism(X, -1, 3, rect(y - 7, y + 7, -14, -9), 2))
    drills = [cylinder((-1, y, z), X, 6.4, 9) for y, z in MOUNT_HOLES]
    drills += [cylinder((-1, y, z), X, 4.8, 24) for y, z in FLANGE]
    return cut(back, *draws, *drills)


def shell_section(h):
    """Paired folds, continuous gauge along the end lands."""
    a, b = 43 + 0.55 * (h - 55), h - 5
    return [
        (11.4, 54, 0),
        (11.4, 48, 1),
        (16, 43, 3),
        (a, 43, 7),
        (b, 34, 6),
        (h, 19, 7),
        (h, -21, 7),
        (b, -35, 6),
        (a, -45, 6),
        (22, -45, 3),
        (17.4, -49, 2),
        (17.4, -54, 0),
        (19.8, -54, 0),
        (19.8, -51, 1.5),
        (23, -47.4, 3),
        (a + 1, -47.4, 7),
        (b + 2, -36, 6),
        (h + 2.4, -22, 7),
        (h + 2.4, 20, 7),
        (b + 2, 35, 6),
        (a + 1, 45.4, 6),
        (17, 45.4, 3),
        (13.8, 49, 2),
        (13.8, 54, 0),
    ]


def cover():
    # The upper pressing has two crowns with a valley at its centre.
    levels = [(-40, 53), (-33, 64), (-20, 68), (-8, 64), (0, 56), (8, 64), (20, 68), (33, 64), (40, 53)]
    pressed = loft(Y, [(y, shell_section(h)) for y, h in levels], ruled=False)
    top = prism(X, 11.4, 13.8, rect(-40, 40, 51, 72), 3)
    lower = prism(
        X,
        17.4,
        19.8,
        [(-39, -51), (39, -51), (39, -63), (28, -75), (12, -81), (-12, -81), (-28, -75), (-39, -63)],
        4,
    )
    lips = [cylinder((11.4 if z > 0 else 17.4, y, z), X, 6.4, 3.8) for y, z in FLANGE]
    holes = [cylinder((10, y, z), X, 4.8, 14) for y, z in FLANGE]
    return cut(fuse(pressed, top, lower, *lips), *holes)


def sleeve_cylinder(r, half):
    return cylinder((AXIS[0], -half, AXIS[1]), Y, r, half * 2)


def bushing():
    """Unloaded elastomer. End stops and the through-eye remain visible."""
    block = prism(Y, -39, 39, [(8, 24), (42, 27), (52, 21), (54, 12), (54, -14), (43, -19), (8, -16)], 5)
    block = fillet_at(fillet_at(block, Y, 39, 3), Y, -39, 3)
    ears = []
    slots = []
    for s in (-1, 1):
        end = [
            (s * 32, -20),
            (s * 41, -20),
            (s * 54, -13),
            (s * 56, 0),
            (s * 55, 16),
            (s * 49, 21),
            (s * 34, 24),
        ]
        ears.append(prism(X, 21, 45, end, 3))
        for z in (-21, 33):
            ears.append(prism(Y, s * 27, s * 56, rect(30, 39, z - 3, z + 3), 1.5))
            ears.append(prism(Y, s * 50, s * 56, rect(23, 46, z - 3, z + 3), 1.7))
            # Join each stop with its central rubber spine.
            ears.append(prism(Y, s * 26, s * 54, rect(32, 37, min(z, 6), max(z, 6)), 1.2))
        slots.append(prism(Y, s * 35, s * 58, rect(15, 23, -10, 20), 3))
    rubber = fuse(block, sleeve_cylinder(15, 55), *ears)
    return cut(rubber, sleeve_cylinder(SLEEVE_R, 65), *slots)


def sleeve():
    return cut(sleeve_cylinder(SLEEVE_R, 60), sleeve_cylinder(EYE_R, 61))
