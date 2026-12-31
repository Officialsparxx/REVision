"""Fascia details drawn on the same wrap as the sheet. No optics or mounts."""

import numpy as np

from .body import DECK_EDGE, F, R, belt, bumper_edge, side
from .datums import TAIL
from .surface import bell, mix, oval, smooth, span, turns, xyz
from .trim import pad

FRONT, REAR = [0, -1, 0], [0, 1, 0]


def front(u, z, h=0):
    return side(F + abs(u), z, h, recessed=False) * xyz(np.sign(u), 1, 1)


def back(u, z, h=0):
    return side(R - abs(u), z, h, recessed=False) * xyz(np.sign(u), 1, 1)


def surround(car, name, finish, fn, edge, centre, levels, direction, paired=True):
    rings = np.array([fn(*(centre + (edge - centre) * k).T, h) for k, h in levels])
    car.patch(name, finish, rings, direction, paired=paired, loop=True)


def badge(car, name, fn, x, z, r, h, out, paired=False):
    def sample(u, v, d):
        return fn(x + r * u, z + r * v, h + d)

    angle = turns(64)
    edge = "bright" if paired else "darkMetal"
    for size, d, mat in ((0.99, 0.5, edge), (0.92, 1.3, "gap"), (0.86, 2, edge)):
        car.bead(
            name,
            mat,
            sample(size * np.cos(angle), size * np.sin(angle), d),
            r * 0.046,
            paired=paired,
            closed=True,
        )
    car.face(name, "seal", sample(0.94 * np.cos(angle), 0.94 * np.sin(angle), 0), out, paired=paired)
    for shift, mat in zip((-0.42, 0, 0.42), ("red", "bright", "blue")):
        a = np.array([-0.19, -0.19, 0.19, 0.19, 0.12, 0, -0.12])
        b = np.array([-0.11, 0.52, 0.52, -0.11, -0.28, -0.43, -0.28])
        p = sample(a + shift, b + 0.55 * shift, 3)
        car.face(name, mat, p, out, paired=paired)
        border = "bright" if paired else "gold"
        car.bead(name, border, p, 0.031 * r, paired=paired, closed=True, count=8)
        diagonal = sample(np.array([-0.177, 0.174]) + shift, np.array([0.315, -0.033]) + 0.55 * shift, 3.6)
        car.bead(name, border, diagonal, 0.059 * r, paired=paired, count=8)


def grille(car):
    centre = [0.0, 659.0]
    contour = oval(*centre, 389, 84, 2.85, 224)
    contour[:, 0] *= 1 + 0.00096 * (contour[:, 1] - 659)
    contour[:, 1] -= 7 * (contour[:, 0] / 389) ** 2
    surround(
        car,
        "grille",
        "pearl",
        front,
        contour,
        centre,
        [(1.078, -18), (1.076, 1), (1.055, 3), (1, 3), (0.96, -2), (0.92, -21)],
        FRONT,
        False,
    )
    surround(
        car,
        "grille",
        "darkMetal",
        front,
        contour,
        centre,
        [(0.98, 2), (0.956, 5), (0.93, 5), (0.895, 0), (0.87, -19)],
        FRONT,
        False,
    )
    pad(
        car,
        "grille",
        "gap",
        front,
        contour,
        centre,
        [(0.92, -17), (0.85, -18), (0.7, -18), (0.35, -19)],
        FRONT,
        False,
    )
    for i in range(10):
        v = 14.1 * (i - 4.5)
        length = 345 * (1 - abs(v / 74) ** 2.85) ** (1 / 2.85) * (1 + 0.001 * v)
        u = span(-length, length, 120)
        z = 659 + v - 7 * (u / 389) ** 2
        p = np.array(
            [
                front(u, z + dz, h)
                for dz, h in [(-4, -16), (-3.5, -2), (-1.7, 0), (0.6, 0.5), (2.8, -1.2), (3.1, -15)]
            ]
        )
        car.patch("grille", "darkMetal", p, FRONT, paired=False)
        car.bead("grille", "gunmetal", front(u, z + 0.4, 0.7), 1.0, paired=False)
    car.bead("grille", "darkMetal", front(0, span(590, 729, 52), 1.8), 5.2, paired=False)
    badge(car, "crest", front, 0.0, 657.0, 49.0, 10.0, FRONT)
    lower_inlet(car)


def lower_inlet(car):
    # One recessed valance. The center opening reaches the two short
    # vertical dividers immediately inside the clear driving lamps.
    def inlet(u, z, h=0):
        edge = smooth((abs(u) - 425) / 395)
        return front(u, 305 + z * (1 + 0.15 * edge) + 3 * edge, h)

    contour = oval(0, 0, 805, 45, 6.7, 308)
    pad(
        car,
        "intake",
        "gap",
        inlet,
        contour,
        [0, 0],
        [(1.005, 2), (0.975, -6), (0.927, -15), (0.88, -17), (0.6, -20), (0.32, -22)],
        FRONT,
        False,
    )
    surround(
        car,
        "intake",
        "graphite",
        inlet,
        contour,
        [0, 0],
        [(1.041, -12), (1.027, 1), (1.007, 5), (0.989, 4), (0.967, -5), (0.946, -11)],
        FRONT,
        False,
    )
    for u in (198, 393):
        car.bead("intake", "seal", inlet(u, span(-37, 37, 20), -11), 5)
    for z in (-27, -7, 20):
        car.bead("intake", "seal", inlet(span(-449, 449, 124), z, -18), 3.4, paired=False)
    # A divider stands proud of the dark, recessed backing.
    pad(
        car,
        "intake",
        "graphite",
        inlet,
        oval(487, 0, 21, 40, 8, 88),
        [487, 0],
        [(1.08, -15), (1, 0), (0.85, 1), (0.5, 0.8)],
        FRONT,
    )
    centre = [648.0, 0]
    fog = oval(*centre, 138, 30, 5, 148)
    u, z = fog.T
    edge = smooth((u - 620) / 168)
    fog[:, 1] = z * (1 - 0.45 * edge) + edge * 10
    pad(
        car,
        "fog",
        "seal",
        inlet,
        fog,
        centre,
        [(1.035, -11), (1.018, -2), (1, 2), (0.8, -10), (0.45, -11)],
        FRONT,
    )
    surround(
        car, "fog", "bright", inlet, fog, centre, [(0.967, 1), (0.95, 3), (0.886, 3.8), (0.85, -2)], FRONT
    )
    surround(
        car,
        "fog",
        "silvered",
        inlet,
        fog,
        centre,
        [(0.86, 2), (0.787, -0.2), (0.65, -4.1), (0.34, -7), (0.07, -8)],
        FRONT,
    )
    car.bead("fog", "darkMetal", inlet(span(573, 718, 60), 6, -0.5), 1.5)
    pad(car, "fog", "lens", inlet, fog, centre, [(0.93, 4.4), (0.85, 6), (0.65, 7.8), (0.4, 8.1)], FRONT)
    car.bead("fog", "polished", inlet(span(553, 699, 74), 19, 2.6), 1.1)


def headlamps(car):
    # The lamps rise toward the fender and continue rearward around its
    # corner. u follows the horizontal wrap and v is a local elevation.
    centre = [804.0, 0]
    contour = oval(*centre, 373, 65, 3.24, 324)

    def lens(u, v, h=0):
        rise = smooth((u - 433) / 660)
        taper = 0.848 + 0.265 * smooth((u - 432) / 292) - 0.15 * smooth((u - 916) / 266)
        z = 675 + 46 * rise + taper * v
        lift = 3 + 3.1 * np.sin(np.pi * (u - 432) / 745) - 0.00075 * v**2
        return front(u, z, h + lift)

    # A dark reveal and a rolled lower edge surround the entire lens.
    pad(
        car,
        "headlamp",
        "gap",
        lens,
        contour,
        centre,
        [(1.025, -13), (1.015, 1), (1.002, 5), (0.97, 4), (0.93, -17), (0.73, -27), (0.4, -27)],
        FRONT,
    )
    surround(
        car,
        "headlamp",
        "darkMetal",
        lens,
        contour,
        centre,
        [(1, 4.2), (0.981, 6), (0.96, 6), (0.947, 0)],
        FRONT,
    )
    surround(
        car,
        "headlamp",
        "polished",
        lens,
        contour,
        centre,
        [(0.956, 1), (0.941, 6), (0.918, 6), (0.896, -4)],
        FRONT,
    )
    u = span(471, 1113, 164)
    lower = np.maximum(0.001, 1 - abs((u - 804) / 373) ** 3.24) ** (1 / 3.24)
    car.bead("headlamp", "seal", lens(u, -65.4 * lower, 2.4), 3.6)
    car.bead("headlamp", "darkMetal", lens(u, -67.2 * lower, -0.5), 2.1)

    # Parabolic-looking bowls with distinct shoulders, lamp shields and
    # stepped facets. These curves describe the appearance only.
    for code, mid, rx, ry in (("indicator", 505, 42, 40), ("inner", 588, 49, 52), ("outer", 735, 93, 54)):
        name = "headlamp." + code
        edge = oval(mid, 0, rx, ry, 3.4 if code == "indicator" else 5.6, 168)
        r = span(0.122, 1, 44)[:, None]
        q, v = (r[..., None] * (edge - [mid, 0])).transpose(2, 0, 1)
        # Shallow bands along the dish change the reflected horizon.
        facet = 1.1 * np.cos(np.pi * q / rx * 2.5) + 0.61 * np.cos(np.pi * v / ry * 2)
        depth = -18.3 + 24.6 * r * r + facet
        car.patch(name, "silvered", lens(mid + q, v, depth), FRONT, loop=True)
        car.bead(name, "reflector", lens(*edge.T, 5.8 if code == "indicator" else 7), 1.85, closed=True)
        for k in (-0.76, -0.59, 0.62, 0.79):
            x = span(-0.84 * rx, 0.84 * rx, 56)
            h = -9 + 14 * k * k + 8 * (x / rx) ** 4
            car.bead(name, "bright", lens(mid + x, ry * k, h), 0.99)
        for k in (-0.79, 0.8):
            z = span(-0.83 * ry, 0.83 * ry, 46)
            car.bead(name, "reflector", lens(mid + rx * k, z, 1 + 4 * (z / ry) ** 4), 1.3)
        a = turns(72)

        def ring(radius, h, mid=mid):
            return lens(mid + radius * np.cos(a), radius * np.sin(a), h)

        opening = np.array([ring(rad, h) for rad, h in [(18, -12), (15, -10), (13, -11), (12, -17)]])
        car.patch(name, "gunmetal", opening, FRONT, loop=True)
        car.face(name, "gap", ring(13, -12), FRONT)
        car.bead(name, "darkMetal", ring(13, -9), 2.6, closed=True)
        if code == "indicator":
            bulb = np.array(
                [ring(rad, h) for rad, h in [(8, -10), (14, -5), (15, 2), (13, 7), (8, 10), (3, 11)]]
            )
            car.patch(name, "amber", bulb, FRONT, loop=True)
            car.face(name, "amber", bulb[-1], FRONT)
            car.bead(name, "amberDark", ring(11, 8), 1.5, closed=True)
        elif code == "inner":
            car.bead(name, "shadowMetal", ring(7.5, -1), 2.5, closed=True)
            car.face(name, "darkMetal", ring(6, 2), FRONT)
            car.face(name, "polished", ring(3, 3), FRONT)
        else:
            cap = np.array([ring(rad, h) for rad, h in [(9, -9), (13, 3), (12.5, 6), (9, 7.8)]])
            car.patch(name, "polished", cap, FRONT, loop=True)
            car.face(name, "reflector", cap[-1], FRONT)
            for z in (-6, 0, 6):
                car.bead(name, "darkMetal", lens(span(mid - 8, mid + 8, 16), z, 8.8), 1.05)
        car.bead(name, "silvered", lens(span(mid - rx * 0.9, mid - 15, 34), 0, -3), 2)
    # Prismatic clear turn-signal end, vertical flutes and an amber corner
    # reflector. The texture is relief on the original geometry.
    for start, end, finish, period in [
        (454, 487, "bright", 8.5),
        (825, 1014, "reflector", 7.4),
        (1014, 1154, "amber", 5.9),
    ]:
        u = span(start, end, int((end - start) * 1.9))[:, None]
        dz = 56 * np.maximum(0.0001, 1 - abs((u - 804) / 351) ** 3.24) ** (1 / 3.24)
        v = span(-0.989, 0.989, 56) * dz
        pattern = np.cos((u - start) * 2 * np.pi / period)
        if finish == "bright":
            relief = 0.77 * pattern + 0.85 * np.sin(0.54 * v)
        elif finish == "amber":
            relief = 0.42 * pattern * np.cos(1.2 * v) + 1.55 * bell(v / 27)
        else:
            relief = 1.07 * pattern + 2.4 * bell(v / 38)
        car.patch("headlamp.corner", finish, lens(u, v, 4.4 + relief), [0.54, -1, 0])
        car.bead("headlamp.corner", "gunmetal", lens(u[0], v[0], 6.8), 1.7)
        car.bead("headlamp.corner", "bright", lens(u[:, 0], dz[:, 0], 6), 1.9)
        car.bead("headlamp.corner", "bright", lens(u[:, 0], -dz[:, 0], 6), 1.9)
    for u in (488, 505, 519, 533):
        for v in np.arange(-34, 38, 9):
            car.bead("headlamp.indicator", "amber", lens(span(u - 4, u + 4, 5), v, 6.75), 1.18)
    contour_levels = [
        (1, 0),
        (0.988, 5.8),
        (0.965, 10),
        (0.926, 12.6),
        (0.85, 13.9),
        (0.72, 15.0),
        (0.53, 16.5),
        (0.34, 17.6),
        (0.2, 18),
        (0.08, 18.2),
    ]
    pad(car, "headlamp.cover", "lens", lens, contour, centre, contour_levels, FRONT)
    s = span(972, bumper_edge(589) - F, 122)
    car.bead("fasciaJoint", "gap", front(s, 572 + 17 * smooth((s - 972) / 203), 0), 2.15)
    car.bead("fasciaJoint", "gap", front(972.0, span(572, 656, 35), 0), 2.15)


def tail(car):
    # One continuous ruby strip wraps the deck and quarter. Its two panel
    # breaks continue the seams on the top surface. All heights and relief
    # here are inferred from the 1997 rear elevation and both side views.
    def lamp(u, z, h=0):
        crown = 9 * (u / 960) ** 2
        return back(u, z - crown, h + 6 * bell((z - 826) / 91))

    def field(inset, steps):
        # Cosine spacing rounds the outboard nose without a zero-area last row.
        a = np.sin(span(0, 1.568, 266))[:, None]
        u = (958 - inset) * a
        width = (113 - inset) * (1 - a**6) ** 0.39
        # The sides of the blank plate opening descend in a short sweep.
        lower = mix(914 + inset, 831 - width, smooth((u - 175 - inset) / 40))
        return u, mix(lower, 831 + width, span(0, 1, steps))

    for name, h, inset in [("gap", 1, 0), ("ruby", 3, 3), ("red", 7, 6)]:
        u, z = field(inset, 132 if name == "red" else 56)
        if name == "red":
            # A shallow, evenly ribbed optical appearance under the smooth cover.
            h += 0.09 * np.cos(2 * np.pi * z / 11.6) * smooth((927 - u) / 42)
        car.patch("tailLamp", name, lamp(u, z, h), [0.3, 1, 0])
    u, z = field(5, 76)
    car.patch("tailLamp", "rubyLens", lamp(u, z, 11), [0.3, 1, 0])
    # Turn the exposed perimeter back into the quarter and deck. Only the
    # visible edges of the housing are interpreted here, without mounting tabs.
    for inset, finish, low, high in [(0, "gap", -17, 1), (5, "ruby", 0, 10.8)]:
        u, z = field(inset, 32)
        h = span(low, high, 4)[:, None]
        for index, outward in [(0, [0, 0, -1]), (-1, [0, 0, 1])]:
            car.patch("tailLamp", finish, lamp(u[:, 0], z[:, index], h), outward)
        car.patch("tailLamp", finish, lamp(u[-1], z[-1], h), [0, -1, 0])
    for z in (790, 807, 824, 841, 858):
        pad(
            car,
            "reverse",
            "ruby",
            lamp,
            oval(268, z, 48, 6, 5, 52),
            [268, z],
            [(1, 11.3), (0.96, 12.7)],
            REAR,
        )
        pad(
            car,
            "reverse",
            "diffuser",
            lamp,
            oval(268, z, 46, 4.6, 5, 56),
            [268, z],
            [(1, 12.9), (0.93, 14.6), (0.58, 15.1)],
            REAR,
        )
    z = span(719, 941, 68)
    station = 520 + 0.36 * (z - 718)
    joint = lamp(station, z, 11.8)
    t = span(0, 1, 24)[1:]
    join = back(
        mix(station[-1], DECK_EDGE, t),
        mix(joint[-1, 2], belt(R - DECK_EDGE), t),
        12.7 * (1 - smooth(t / 0.42)),
    )
    car.bead("trunkJoint", "gap", np.vstack([joint, join]), 2.75)
    u = span(809, R - bumper_edge(695, rear=True), 130)
    car.bead("tailJoint", "gap", back(u, 702 - 7 * smooth((u - 809) / 290)), 2.25)
    car.bead("tailJoint", "gap", back(809, span(702, 732, 15)), 2.25)

    # Blank pocket and liner, deliberately no registration or bolt pattern.
    def plate(x, z, h):
        return xyz(x, TAIL - 177 + h + 0.045 * (810 - z), z)

    pad(
        car,
        "recess",
        "seal",
        plate,
        oval(0, 797, 180, 103, 10, 148),
        [0, 797],
        [(1, -8), (0.99, 1), (0.96, 3), (0.94, -3)],
        REAR,
        False,
    )
    key = oval(0, 972, 15, 15, n=48)
    pad(
        car,
        "trunkLock",
        "bright",
        back,
        key,
        [0, 972],
        [(1.14, -2), (1.09, 3), (1, 5), (0.8, 6)],
        REAR,
        False,
    )
    car.bead("trunkLock", "gap", back(0, span(965, 979, 8), 7), 2, paired=False)
    letters = [
        [
            (0, 0),
            (0, 1),
            (0.72, 1),
            (1, 0.8),
            (0.81, 0.52),
            (0, 0.52),
            (0.81, 0.52),
            (1, 0.21),
            (0.75, 0),
            (0, 0),
        ],
        [(0, 1), (0, 0.19), (0.18, 0), (0.79, 0), (1, 0.19), (1, 1)],
        [(0, 0), (1, 0), (0.5, 0), (0.5, 1), (0, 1), (1, 1)],
        [(1, 0.8), (0.83, 1), (0.24, 1), (0, 0.75), (0, 0.22), (0.23, 0), (0.78, 0), (1, 0.18)],
        [(0, 1), (0, 0), (0, 0.43), (1, 1), (0.35, 0.63), (1, 0)],
    ]
    for i, nodes in enumerate(letters):
        x, z = np.array(nodes, float).T
        strokes = back((2 - i) * 82 - 28 * (x - 0.5), 637 + 18 * z, 1)
        for a, b in zip(strokes, strokes[1:]):
            car.bead("trunkLetters", "wine", np.array([a, b]), 2.6, paired=False)
    for n, path in enumerate(
        [
            [
                (1, 0.9),
                (0.85, 1),
                (0.21, 1),
                (0, 0.74),
                (0, 0.2),
                (0.18, 0),
                (0.92, 0),
                (1, 0.45),
                (0.56, 0.45),
            ],
            [(1, 0.97), (0.2, 1), (0, 0.79), (0.1, 0.57), (0.91, 0.46), (1, 0.23), (0.81, 0), (0, 0.04)],
        ]
    ):
        x, z = np.array(path).T
        car.bead("GS", "gap", lamp(-449 - 42 * n - 33 * x + 6 * (1 - z), 829 + 27 * z, 14), 3, paired=False)
    angle = turns(76)
    for x in (-511, -592):
        for mat, profile in (
            ("bright", [(30, -382), (32, -90), (32, -56), (31, -54), (28, -55), (27, -59)]),
            ("gap", [(27, -59), (26, -377)]),
        ):
            radius, delta = np.array(profile, float).T[:, :, None]
            tube = xyz(x + radius * np.cos(angle), TAIL + delta, 249 + radius * np.sin(angle))
            car.patch("tips", mat, tube, loop=True, paired=False, flip=mat == "gap")
            if mat == "gap":
                car.face("tips", mat, tube[-1], REAR, paired=False)


def fascia(car):
    grille(car)
    headlamps(car)
    tail(car)
