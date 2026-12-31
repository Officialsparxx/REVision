"""Nine aperture alloy face C and a nominal P225/60R16 visual section.

No studs, wheel seats, offset or functional brake geometry. The two axles
reference the same design. The display cap hides the unresolved joint.
"""

import numpy as np

from .datums import CAP, HUB, OPENINGS, RADIUS, RIM, SECTION, TF, TR, WB
from .fascia import badge
from .surface import bell, curve, mix, oval, smooth, span, turns, xyz

BEAD = RIM / 2
TIRE = curve(
    (0, RADIUS),
    (40, RADIUS - 0.55),
    (64, RADIUS - 2.8),
    (78, RADIUS - 6.2),
    (91, RADIUS - 15),
    (100, RADIUS - 29),
    (108, RADIUS - 44),
    (SECTION / 2, RADIUS - 65),
)


def tire(car, axle, at):
    name = axle + "Tire"
    a = turns(576)[:, None]
    # Continuous outer crown with four channels and staggered shoulder cuts.
    x = np.unique(np.r_[span(-99, 99, 122), *[span(c - 6, c + 6, 12) for c in (-62, -19, 19, 62)]])
    r = TIRE(abs(x)) - sum(5.6 * bell(((x - c) / 3.6) ** 3) for c in (-62, -19, 19, 62))
    phase = a * 72 + abs(x) * 0.125 + np.where(x < 0, 1.9, 0.0)
    r = r - 3.6 * bell(np.sin(phase / 2) * 4) * smooth((abs(x) - 29) / 20) * smooth((99 - abs(x)) / 11)

    # The contact patch is a display estimate. Retain the free crown at top.
    def casing(x, r):
        p = at(x, r, a)
        p[..., 2] = np.maximum(0, p[..., 2])
        return p

    car.patch(name, "tread", casing(x, r), wrap=True)
    contour = [
        (99, float(TIRE(99))),
        (102, 306),
        (107, 296),
        (111, 283),
        (SECTION / 2, 269),
        (112, 256),
        (109, 242),
        (104, 229),
        (98, 218),
        (96, 214),
        (93, 211),
        (91, BEAD + 1),
        (82, BEAD - 5),
    ]
    for sign in (1, -1):
        x, r = np.array(contour).T
        car.patch(name, "rubber", casing(sign * x, r), wrap=True, flip=sign < 0)
    for x, r, size in ((109.8, 290, 1.6), (111.5, 285, 0.95), (109, 242, 1.4), (102, 223, 2.1), (99, 218, 1)):
        car.bead(name, "sidewall", at(x, r, turns(288)), size, closed=True, count=8)


def alloy(car, axle, at):
    name = axle + "Alloy"

    def lathe(material, profile, flip=False):
        x, r = np.array(profile, float).T
        car.patch(name, material, at(x, r, turns(288)[:, None]), wrap=True, flip=flip)

    lathe("gunmetal", [(-91, 210), (-92, 197), (-83, 187), (48, 187), (65, 190), (78, 195)], flip=True)
    lathe(
        "bright",
        [(79, 194), (87, 196), (90, 199), (94, 205), (94, 209), (92, 212), (89, 213), (84, 212), (81, 207)],
        flip=True,
    )
    lathe("alloy", [(86, 196), (91, 194), (93, 192), (93, 189), (91, 187)])
    lathe("gunmetal", [(89, 96), (87, 94), (85, 93), (85, 89)])
    lathe("alloy", [(96, 25), (96, 48), (95, 70), (93.8, 84), (92, 89), (90, 91), (87, 91)], flip=True)
    car.face(name, "darkMetal", at(95, 26, turns(92)), [1, 0, 0])

    def centre(y, z, h):
        return at(CAP - 3 + h, np.hypot(y, z), np.arctan2(z, y))

    badge(car, name, centre, 0, 0, 21, 0, [1, 0, 0], True)
    # Matched sector boundaries at the spoke centre lines. Round over each
    # tapered hole into a dark, open barrel. No flat decals or fake holes.
    unit = oval(0, 0, 1, 1, power=2.7, n=96)
    u, v = unit.T
    hole = np.stack([u * (0.716 + 0.144 * v), 0.775 * v + 0.035], axis=-1)
    outside = unit / np.max(abs(unit), axis=1, keepdims=True)
    for j in range(OPENINGS):

        def sector(st, depth, j=j):
            u, v = st[..., 0], st[..., 1]
            angle = (2 * j + u) * np.pi / OPENINGS + np.pi / 2
            rad = 142.5 + 46.5 * v
            return at(92 - 2.8 * v * v + 3.3 * bell((abs(u) - 1) / 0.33) + depth, rad, angle)

        bridge = np.array(
            [
                sector(mix(outside, hole, f), d)
                for f, d in (
                    (0.0, 0),
                    (0.27, 0.25),
                    (0.53, 0.4),
                    (0.71, 0),
                    (0.82, -1),
                    (0.90, -2.6),
                    (0.96, -5),
                    (1, -9),
                )
            ]
        )
        car.patch(name, "alloy", bridge, [1, 0, 0], loop=True)
        lip = np.array(
            [
                sector(hole * k, d)
                for k, d in ((1, -9), (0.998, -12), (0.991, -19), (0.985, -26), (0.967, -36))
            ]
        )
        car.patch(name, "shadowMetal", lip, loop=True)
        car.bead(name, "polished", sector(mix(outside, hole, 0.85), -1.3), 0.8, closed=True, count=6)
    for r, x, mat in (
        (91, 91, "polished"),
        (95, 90, "gunmetal"),
        (190, 92, "polished"),
        (202, 93, "polished"),
    ):
        car.bead(name, mat, at(x, r, turns(288)), 1.35, closed=True)
    # Only a backing for the apertures. Brake dimensions and hardware are out of scope.
    car.face(axle + "Backing", "shadow", at(-40, 191, turns(144)), [1, 0, 0])


def wheels(car):
    for axle, y, track in (("front", 0.0, TF), ("rear", WB, TR)):

        def at(x, r, a, y=y, track=track):
            return xyz(track / 2 + x, y + r * np.cos(a), HUB + r * np.sin(a))

        tire(car, axle, at)
        alloy(car, axle, at)
