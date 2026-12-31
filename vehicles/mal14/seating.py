"""US sedan seats at one illustrated position, in the body coordinate frame.

No rail, latch, belt anchor, airbag or H-point location is identified.
Control points describe appearance. The split back and center armrest
are shown closed. Do not use these sketches for occupant simulation.
"""

import numpy as np

from .cabin_tools import Panel, beads, cushion, loft, section
from .geometry import bell, ease, graph, mix, span, xyz

FRONT_X = 387
REAR_X = 430
UP = [0, 0, 1]
FORE = [0, -1, 0]
AFT = [0, 1, 0]


def base_pad(q, t):
    w = 246 + 15 * np.sin(t * np.pi) - 11 * t
    y = mix(903 + 54 * q**6, 1424 - 29 * q**4, t)
    flank = bell((abs(q) - 0.818) / 0.169)
    z = 516 - 47 * t - 18 * bell((t - 0.68) / 0.31) + 44 * flank * (0.76 + 0.24 * np.sin(t * np.pi))
    z -= 28 * q**14 + 21 * (1 - t) ** 8 + 9 * t**10
    z -= 3.1 * bell((abs(q) - 0.59) / 0.03) + 2.3 * bell((t - 0.324) / 0.013) * ease((0.635 - abs(q)) / 0.068)
    return xyz(FRONT_X + q * w, y, z)


def back_pad(q, t):
    w = 244 + 7 * bell((t - 0.28) / 0.16) - 18 * t - 25 * t**9
    h = 470 + 555 * t - 13 * q**4 - 29 * t**7 * q**8
    y = 1325 + 211 * t - 20 * bell((t - 0.247) / 0.15) + 7 * bell((t - 0.62) / 0.2)
    y = y - 59 * bell((abs(q) - 0.81) / 0.227) * (0.65 + 0.35 * bell((t - 0.35) / 0.31))
    y += 43 * q**14 + 27 * t**12 + 2.95 * bell((abs(q) - 0.559) / 0.024) + 1.85 * bell((t - 0.676) / 0.014)
    return xyz(FRONT_X + w * q, y, h)


def cover(m, is_back):
    fn = back_pad if is_back else base_pad
    part = "seat.back" if is_back else "seat.cushion"
    layer = "frontSeats"
    edge = 0.559 if is_back else 0.59
    split = 0.676 if is_back else 0.324
    tv = np.unique(np.r_[span(0, 1, 86), split])
    quads = [span(-1, -edge, 34), span(-edge, edge, 77), span(edge, 1, 34)]
    for k, q in enumerate(quads):
        m.grid(
            layer,
            part + (".insert" if k == 1 else ".bolster"),
            "cloth" if k == 1 else "bolster",
            fn(q, tv[:, None]),
            FORE if is_back else UP,
        )
    # Follow each seam with piping and short top stitches. No texture maps.
    normal = np.array((0, -0.72, 0.24) if is_back else (0, 0, 0.72))
    for sign in (-1, 1):
        for pos, mat, r in ((edge, "sideTrim", 1.2), (0.953, "bolster", 1.65)):
            m.bead(layer, part + ".welt", mat, fn(sign * pos, tv) + normal, r)
        for pos in (edge + 0.027, 0.925):
            beads(
                m, layer, part + ".thread", "thread", fn(sign * pos, tv) + normal, 0.42, paired=True, steps=78
            )
    transverse = fn(quads[1], split)
    m.bead(layer, part + ".stitch", "sideTrim", transverse + normal, 1.07)
    beads(
        m,
        layer,
        part + ".thread",
        "thread",
        fn(quads[1], split + 0.008) + normal,
        0.41,
        paired=True,
        steps=45,
    )
    # Roll the exterior of the upholstered front face to a matching rear
    # surface. Shared boundary vertices come from the same section curves.
    q = np.unique(np.concatenate(quads))
    net = fn(q, tv[:, None])

    def rim(p):
        return np.vstack((p[0, :-1], p[:-1, -1], p[-1, :0:-1], p[:0:-1, 0]))

    face = rim(net)
    if is_back:

        def rear(s, t):
            return xyz(
                FRONT_X + s * (224 - 21 * t - 21 * t**8),
                1478 + 162 * t - 16 * s**8 - 23 * bell((t - 0.37) / 0.26) - 9 * t**8,
                489 + 526 * t - 38 * t**7 * s**6,
            )

        closing = rear(q, tv[:, None])
        out = (face - [FRONT_X, 1460, 731]) / [248, 1, 270]
        out[:, 1] = 0
        out *= 14
    else:

        def rear(s, t):
            return xyz(FRONT_X + s * (232 - 8 * t), mix(919 + 49 * s**6, 1408 - 22 * s**6, t), 388 + 2 * s**6)

        closing = rear(q, tv[:, None])
        out = (face - [FRONT_X, 1163, 0]) / [245, 253, 1]
        out[:, 2] = 0
        out *= 19
    rings = np.stack([mix(face, rim(closing), u) + np.sin(np.pi * u) ** 0.72 * out for u in span(0, 1, 12)])
    m.grid(layer, part + ".side", "bolster", rings, loop=True, flip=is_back)
    m.grid(
        layer,
        part + ".under",
        "sideTrim" if not is_back else "bolster",
        closing,
        AFT if is_back else [0, 0, -1],
    )
    if is_back:
        # Soft pocket on the rear face with a bound upper edge.
        u = span(-0.809, 0.809, 50)
        v = span(0.055, 0.525, 34)[:, None]
        pocket = rear(u, v) + xyz(0, 1 + 17 * ease((0.809 - abs(u)) / 0.13) * ease((v - 0.055) / 0.13), 0)
        m.grid(layer, part + ".pocket", "bolster", pocket, AFT)
        m.bead(layer, part + ".pocket", "sideTrim", pocket[-1], 2.6)
        beads(m, layer, part + ".thread", "thread", pocket[-1] - [0, -0.7, 4], 0.5, paired=True, steps=67)


def headrest(m, rear=False):
    name = "bench.head" if rear else "seat.head"
    x, s, z = (REAR_X, 2479, 1022) if rear else (FRONT_X, 1580, 1015)
    height = 177 if rear else 223
    gap = 13 if rear else 53
    width = 137 if rear else 143
    for side in (-1, 1):
        for part, mat, r, lo, hi in (
            (".stem", "polish", 6.9, -28, gap + 13),
            (".collar", "sideTrim", 14, -9, 13),
        ):
            cushion(
                m,
                "headrests",
                name + part,
                mat,
                [(x + side * 72, s + lo * 0.08, z + lo, r, r), (x + side * 72, s + hi * 0.08, z + hi, r, r)],
                power=2,
                paired=True,
                count=28,
            )
    t = span(0, 1, 40)
    c, b = section(92, 3.3)

    def profile(h, c, b):
        k = 1 - 0.081 * h - 0.35 * (1 - h) ** 16 - 0.38 * h**12
        return xyz(
            x + width * c * k, s - 36 + 29 * h + b * (79 + 7 * h) * k, z + gap + h * height - 8 * h * c**4
        )

    rings = profile(t[:, None], c, b)
    loft(m, "headrests", name, "bolster", rings, UP, paired=True, flip=True)
    for side in (-1, 1):
        p = profile(t, 0.818 * side, -((1 - 0.818**3.3) ** (1 / 3.3)))
        m.bead("headrests", name + ".welts", "sideTrim", p, 1.31)
        beads(
            m, "headrests", name + ".thread", "thread", p - [3 * side, 0.89, 0], 0.39, paired=True, steps=33
        )
    if not rear:
        button = Panel(m, "headrests", lambda u, v, d: xyz(x + width + d, s + u, z + gap + v), paired=True)
        button.circle(name + ".button", "sideTrim", -33, 84, [(15, -15), (15, 0), (11, 1), (9, -2)], n=40)


def seat_plinth(m):
    # Dark foot and upholstered shroud. No brackets or rails implied.
    cushion(
        m,
        "frontSeats",
        "seat.base",
        "soft",
        [(FRONT_X, 1180, 285, 208, 210), (FRONT_X, 1180, 398, 220, 219)],
        paired=True,
        power=5,
    )
    cushion(
        m,
        "frontSeats",
        "seat.panel",
        "sideTrim",
        [
            (FRONT_X, 1176, 328, 238, 196),
            (FRONT_X, 1170, 348, 249, 233),
            (FRONT_X, 1162, 408, 250, 236),
            (FRONT_X, 1162, 422, 241, 231),
        ],
        paired=True,
        power=6,
    )
    for side, slot in ((1, "driverSeat"), (-1, "passengerSeat")):

        def control(u, v, d, sign=side):
            return xyz(sign * (FRONT_X + 248 + d), 1194 + u, 373 + v)

        plate = Panel(m, "frontSeats", control, flip=side == -1)
        with m.choice(slot, "vertical"):
            plate.pad(slot + ".lever", "sideTrim", 69, 16, 154, 28, 17, r=9, height=26, bevel=4)
            plate.pad(slot + ".height", "control", -61, -1, 19, 37, 4, r=4, height=9)
            plate.pad(slot + ".height", "softEdge", -61, -1, 15, 31, 8, r=4, height=5)
        with m.choice(slot, "power"):
            plate.pad(slot + ".power", "soft", -10, 4, 176, 57, 0, r=11, height=8)
            plate.pad(slot + ".power", "softEdge", -46, 6, 69, 18, 11, r=8, height=12, bevel=2.8)
            plate.pad(slot + ".power", "softEdge", 11, 6, 19, 36, 12, r=8, height=13, bevel=3)
            plate.circle(slot + ".lumbar", "control", 50, 4, [(20, -3), (19, 9), (16, 11), (12, 9)], n=40)


def bench(m):
    layer = "backSeat"

    def seat(x, t):
        body = abs(x)
        y = mix(1806 + 74 * (body / 671) ** 6, 2337 - 78 * (body / 671) ** 5, t)
        z = 535 - 61 * t + 31 * bell((body - 603) / 61) + 24 * bell(x / 152) - 21 * (1 - t) ** 12
        z -= 12 * bell((body - 403) / 138) * bell((t - 0.6) / 0.29) + 18 * (body / 671) ** 16
        return xyz(x, y, z)

    def back(x, t):
        y = 2210 + 253 * t - 26 * bell((t - 0.24) / 0.19) - 48 * bell((abs(x) - 593) / 76) + 13 * t**12
        z = 475 + 568 * t - 16 * t**8 * (x / 671) ** 10
        return xyz(x * (1 - 0.034 * t), y, z)

    u = span(0, 1, 86)[:, None]
    for i, (fn, name, aim) in enumerate(((seat, "bench.pad", UP), (back, "bench.upright", FORE))):
        stops = [-671, -571, -235, 235, 571, 671]
        samples = []
        for j, (a, b) in enumerate(zip(stops, stops[1:])):
            x = span(a, b, 1 + int((b - a) / 5))
            samples.append(x)
            m.grid(
                layer,
                name + (".insert" if j in (1, 3) else ".trim"),
                "cloth" if j in (1, 3) else "bolster",
                fn(x, u),
                aim,
                paired=False,
            )
            if j in (1, 3):
                m.bead(layer, name + ".piping", "sideTrim", fn(x, 0.646 if i else 0.306), 1.25, paired=False)
        for x in stops[1:-1]:
            m.bead(layer, name + ".piping", "sideTrim", fn(x, u.ravel()), 1.55, paired=False)
            beads(
                m,
                layer,
                name + ".thread",
                "thread",
                fn(x + 4.5, u.ravel()) + 0.82 * np.asarray(aim),
                0.46,
                steps=85,
            )
        x = np.unique(np.concatenate(samples))
        grid = fn(x, u)
        rim = np.vstack((grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]))
        inset = rim.copy()
        inset[:, 0] *= 0.956
        if i:
            inset[:, 1] += 97
            inset[:, 2] -= 12
        else:
            inset[:, 1] += 28
            inset[:, 2] = 311
        t = span(0, 1, 18)[:, None, None]
        bulge = np.sin(t * np.pi) * 13
        wrap = mix(rim, inset, t) + bulge * xyz(
            rim[:, 0] / 671, 0 if i else (rim[:, 1] - 2070) / 265, (rim[:, 2] - 760) / 283 if i else 0
        )
        m.grid(layer, name + ".return", "bolster", wrap, loop=True, flip=bool(i), paired=False)
        m.cap(layer, name + ".shadow", "soft", inset, [0, 1, 0] if i else [0, 0, -1], paired=False)
    m.bead(layer, "bench.split", "gap", back(147, u.ravel()), 2.33, paired=False)
    m.bead(layer, "bench.center", "sideTrim", back(-147, u.ravel()), 1.49, paired=False)
    with m.choice("upholstery", "leather"):
        for side in (-1, 1):
            x = side * span(235, 571, 80)
            m.bead(layer, "bench.leather.lower", "piping", back(x, 0.424), 1.84, paired=False)
            beads(m, layer, "bench.leather.seam", "thread", back(x, 0.434) - [0, 0.61, 0], 0.46, steps=64)
            # Upper insert corners turn into a shorter seam on the LTZ.
            t = span(0, 1, 38)
            for j in (-1, 1):
                line = back(side * (403 + j * (168 - 44 * t**2)), 0.679 + 0.235 * (1 - (1 - t) ** 2))
                m.bead(layer, "bench.leather.edge", "piping", line, 1.79, paired=False)
    # Central belt and parked tongue lie on the passenger-side bolster.
    # These have no load-bearing data and imply no anchorage coordinates.
    web = back(span(-245, -201, 9), u)
    web[:, :, 1] -= 12 + 2.4 * bell((u - 0.5) / 0.18)
    m.grid("belts", "middle.web", "belt", web, FORE, paired=False)
    for edge in (web[:, 0], web[:, -1]):
        m.bead("belts", "middle.selvedge", "softEdge", edge, 0.67, n=6, paired=False)
    for x in (-223, 595, -595):
        cx, cy, cz = back(x, 0.238)
        point = Panel(m, "belts", lambda i, j, d, x=cx, y=cy, z=cz: xyz(x + i, y + 0.35 * j - 20 - d, z + j))
        point.pad("rear.guide", "soft", 0, 0, 56, 18, 4, r=5, height=12)
        point.pad("rear.tongue", "bright", 0, -19, 19, 24, 1, r=3, height=4)
        point.pad("rear.eye", "gap", 0, -20, 12, 11, 2, r=2, height=1.8)
    a = span(-128, 128, 56)
    v = span(0.118, 0.76, 48)[:, None]
    arm = back(a, v)
    arm[:, :, 1] -= 9 + 4 * bell(a / 128)
    arm[:, :, 2] -= 15 * ease((abs(a) - 104) / 24) * ease((v - 0.63) / 0.13)
    m.grid(layer, "armrest.folded", "bolster", arm, FORE, paired=False)
    outline = np.vstack((arm[0, :-1], arm[:-1, -1], arm[-1, :0:-1], arm[:0:-1, 0]))
    m.bead(layer, "armrest.piping", "sideTrim", outline, 2.4, paired=False, closed=True)
    m.grid(
        layer,
        "armrest.return",
        "sideTrim",
        np.stack([outline, outline + [0, 17, 0]]),
        paired=False,
        loop=True,
        flip=True,
    )
    headrest(m, True)


def buckles(m):
    # Illustrative receivers and parked webbing, with no concealed anchor.
    for name, x, y, z, n in (
        ("front", 152, 1283, 514, 1),
        ("back", 197, 2155, 524, 1),
        ("middle", 245, 2144, 529, 0),
    ):
        pad = Panel(
            m, "belts", lambda a, b, d, x=x, y=y, z=z: xyz(x - a, y - b + 0.18 * d, z + d), paired=bool(n)
        )
        pad.pad(name + ".receiver", "soft", 0, 0, 40, 61, 24, r=7, height=78, bevel=3)
        pad.pad(name + ".release", "buckle", -1, -11, 31, 26, 28, r=5, height=5, bevel=1.6)
        pad.pad(name + ".slot", "gap", 0, 11, 27, 6, 24.3, r=2, height=1)
    for name, points in (
        (
            "front",
            [(0, 641, 1443, 414), (0.41, 689, 1496, 701), (0.75, 718, 1533, 944), (1, 683, 1582, 1209)],
        ),
        ("rear", [(0, 607, 2138, 496), (0.32, 604, 2167, 687), (0.75, 595, 2291, 923), (1, 582, 2464, 1061)]),
    ):
        f = [graph(*[(row[0], row[k]) for row in points]) for k in range(1, 4)]
        t = span(0, 1, 89)[:, None]
        u = span(-1, 1, 9)
        x, y, z = [fun(t) for fun in f]
        web = xyz(
            x + u * (3 if name == "front" else 23),
            y + u * (23 if name == "front" else 2) - 1.5 * u**2,
            z - 4 * u,
        )
        m.grid("belts", name + ".belt", "belt", web, [-1, -1, 0])
        for edge in (web[:, 0], web[:, -1]):
            m.bead("belts", name + ".selvedge", "softEdge", edge, 0.63, n=6)


def seating(m):
    seat_plinth(m)
    cover(m, False)
    cover(m, True)
    headrest(m)
    bench(m)
    buckles(m)
