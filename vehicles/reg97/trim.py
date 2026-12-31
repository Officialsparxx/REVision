"""Estimated mirrors, pull recesses, fuel flap and wraparound protection."""

import numpy as np

from .body import PULLS, F, R, side, swage
from .glass import cabin, daylight
from .surface import mix, oval, smooth, span, turns, xyz

OUT = [1, 0, 0]


def pad(car, name, material, fn, contour, centre, shape, out, paired=True):
    """Nested profiles: (fraction of contour, outward stand-off in mm)."""
    rings = np.array([fn(*(centre + (contour - centre) * scale).T, h) for scale, h in shape])
    car.patch(name, material, rings, out, loop=True, paired=paired)
    car.face(name, material, rings[-1], out, paired=paired)


def handles(car):
    for (s, z), stem in zip(PULLS, ("front", "rear")):
        centre = np.array([s, z])
        contour = oval(s, z, 109, 44, 2.42)
        pad(
            car,
            stem + "Cup",
            "gap",
            side,
            contour,
            centre,
            [(1.02, 0), (1, 5), (0.9, 6), (0.6, 4), (0.2, 5)],
            OUT,
        )
        pad(
            car, stem + "Cup", "wine", side, contour, centre, [(0.95, 6), (0.89, 9), (0.7, 8), (0.35, 7)], OUT
        )

        # The lifting paddle follows the unbroken crown, independent of the cup.
        def pull(y, h, d):
            return side(y, h, d + 13 * smooth((112 - abs(y - s)) / 26))

        pad(
            car,
            stem + "Pull",
            "pearl",
            pull,
            oval(s, z + 14, 95, 19, 2.8),
            [s, z + 14],
            [(1, 1), (0.99, 8), (0.93, 15), (0.8, 17), (0.37, 18)],
            OUT,
        )
        car.bead(stem + "Pull", "bright", pull(span(s - 78, s + 78, 62), z + 7, 16.8), 1.05)
        if stem == "front":
            for size, finish, h in ((10, "bright", 13), (7, "darkMetal", 15)):
                pad(
                    car,
                    "key",
                    finish,
                    side,
                    oval(s + 71, z - 12, size, size, n=40),
                    [s + 71, z - 12],
                    [(1, h), (0.78, h + 2)],
                    OUT,
                )
            car.bead("key", "gap", side(s + 71, span(z - 17, z - 7, 8), 18), 1.3)
    # Left-hand filler only, with a rounded rectangular lid and thumb scoop.
    sy, sz = 3130, 858
    loop = oval(sy, sz, 82, 82, 4.5, 156)
    pad(
        car,
        "fuel",
        "gap",
        side,
        loop,
        [sy, sz],
        [(1.025, 2), (1, 4), (0.8, 3), (0.6, 3), (0.3, 3)],
        OUT,
        False,
    )
    pad(
        car,
        "fuel",
        "pearl",
        side,
        loop,
        [sy, sz],
        [(0.976, 4), (0.96, 5.5), (0.8, 6), (0.6, 6), (0.3, 6)],
        OUT,
        False,
    )
    car.bead(
        "fuel",
        "wine",
        side(sy + 80 - 13 * np.sin(span(0, np.pi, 26)), span(sz - 12, sz + 12, 26), 6),
        2,
        paired=False,
    )


def moldings(car):
    for label, a, b in (
        ("front", F + 335, -458),
        ("frontDoor", 499, 1566),
        ("rearDoor", 1572, 2380),
        ("rear", 3224, R - 238),
    ):
        s = span(a, b, int((b - a) / 4))
        width = 115 if label in ("front", "rear") else 77
        taper = np.sqrt(np.maximum(0.001, 1 - (1 - smooth(np.minimum(s - a, b - s) / width)) ** 2))
        if label in ("frontDoor", "rearDoor"):
            taper = np.where(abs(s - 1568) < 90, 1, taper)
        v = span(0, np.pi, 24)[:, None]

        def point(s, v, taper):
            radius = 29 if label in ("front", "rear") else 23
            projection = 16.25 if label in ("frontDoor", "rearDoor") else 17
            return side(
                s, swage(s) - radius * taper * np.cos(v), taper * (1 + projection * np.sin(v) ** 0.68)
            )

        car.patch(label + "Strip", "pearl", point(s, v, taper), [1, -0.4 if a < 0 else 0.4, 0])
        active = taper > 0.33
        car.bead(label + "Strip", "wine", point(s[active], 0.20, taper[active]), 1.5)
    # Small, swept stand-alone badge, estimated script strokes.
    badges = [
        [(0, 0), (17, 25), (42, 26), (24, 15), (8, 14), (33, 2), (50, 10), (36, 9), (38, 2), (61, 9)],
        [
            (54, 2),
            (61, 10),
            (72, 9),
            (54, -11),
            (77, 2),
            (90, 11),
            (81, 4),
            (88, 2),
            (104, 14),
            (98, 3),
            (110, 6),
        ],
    ]
    for nodes in badges:
        for sign in (1, -1):
            sy, sz = np.array(nodes).T
            path = side(564 + sign * (sy - 55), 613 + sz, 3) * [sign, 1, 1]
            for a, b in zip(path, path[1:]):
                car.bead("fenderScript", "bright", np.array([a, b]), 2, paired=False)


def mirrors(car):
    # The small triangular sail meets the front window seal. A tapered,
    # swept base fills the inboard corner below the wide painted housing.
    y = span(582, 786, 86)
    z = daylight(y) - 6
    car.patch("mirrorFoot", "seal", cabin(y, mix(956, z, span(0, 1, 36)[:, None]), 8), OUT)
    car.bead("mirrorFoot", "darkMetal", cabin(y, z, 8.5), 2.7)
    car.bead("mirrorFoot", "seal", cabin(y[-1], span(960, z[-1], 44), 8.7), 3.2)
    t = span(0, 1, 62)[:, None]
    angle = turns(92)

    def neck(t):
        flare = (1 - t) ** 3 + 0.65 * t**2
        return xyz(
            742 + 153 * t,
            705 + 46 * t + (47 + 34 * flare) * np.cos(angle) + 20 * np.sin(angle),
            992 + 11 * t + 15 * t**2 + (26 + 19 * flare) * np.sin(angle),
        )

    car.patch("mirrorFoot", "pearl", neck(t), loop=True, flip=True)
    car.bead("mirrorFoot", "seal", neck(0.355), 3.6, closed=True)
    u, v = oval(0, 0, 1, 1, 2.55, 156).T
    x = 129 * u - 6 * v
    z = 68 * v * (1 - 0.23 * np.maximum(-u, 0) ** 2) - 13 * u**2 - 9 * u**4
    z -= 9 * u + 18 * np.maximum(-u, 0) ** 3

    def ring(scale, depth):
        return xyz(928 + scale * x, 822 - 0.365 * x * scale + depth, 1031 + z * scale)

    theta = span(0.018, np.pi / 2, 58)
    shell = np.array([ring(np.sin(a), -132 * np.cos(a)) for a in theta])
    car.patch("mirrorCap", "pearl", shell, [0, -1, 0], loop=True)
    car.face("mirrorCap", "pearl", shell[0], [0, -1, 0])
    rim = np.array(
        [ring(f, d) for f, d in [(1, 0), (1, 3), (0.99, 7), (0.964, 10), (0.89, 10), (0.865, 7), (0.85, -4)]]
    )
    car.patch("mirrorBezel", "seal", rim, [0, 1, 0], loop=True)
    car.face("mirrorBezel", "gap", rim[-1], [0, 1, 0])
    car.face("mirrorGlass", "mirror", ring(0.821, 1), [0, 1, 0])


def trim(car):
    handles(car)
    mirrors(car)
    moldings(car)
