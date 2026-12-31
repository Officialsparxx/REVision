"""1997 metal tank study. First-design neck chosen explicitly.

The two supplier dimensions in plan and the overall height constrain
the envelope only. The seat pan, access cover and strap paths drive
the unmeasured reliefs. Never integrate the shell as an internal volume.
"""

import numpy as np

from .align import easing, span
from .craft import X, Y, Z, oval
from .pan import height

INCH = 25.4
HALF_X, HALF_Y = np.array([33.25, 27.75]) * INCH / 2
H = 11.75 * INCH
SEAM_Y = 2332.0
BASIN = -171.0
CROWN = BASIN + H
SENDER = [0, 2576, 99.0]
STRAPS = (-212, 203)
CORRIDOR = (349.0, 363.0, 377.0, 390.0, 401.0)
SIZES = (3 / 8 * INCH / 2, 5 / 16 * INCH / 2, 4.5, 2.38, 2.38)


def level(x, y, top):
    x, y = np.broadcast_arrays(x, y)
    # Upper pressing is much shallower toward the rear footwell.
    if top:
        shoulder = easing(y, 2392, 2552)
        pad = 1 - easing(abs(x), 137, 229)
        level = -36 + (CROWN + 36 - (CROWN - 99) * pad) * shoulder
        level += 4 * span(abs(x), 41, 53, 94, 107) * span(y, 2050, 2107, 2304, 2350)
        return level
    well = BASIN + easing(-x, 214, 375) * 55 * span(y, 2080, 2188, 2494, 2644)
    for pos in STRAPS:
        well = well + 7 * (1 - easing(abs(x - pos), 21, 29))
    for pos in (-121.0, 0.0, 111.0, 308.0):
        well = well + 9 * (1 - easing(abs(x - pos), 12, 26)) * span(y, 2045, 2135, 2542, 2621)
    return well


def shell(part):
    a, b = oval(256, 6.2).T
    x, y = HALF_X * a, HALF_Y * b
    z = -71 + 40 * easing(y + SEAM_Y, 2384, 2578)
    # Form two halves from a common, continuous perimeter. Caps are
    # concentric quad rings down to a small central triangle fan.
    for high in (False, True):
        sign = 1 if high else -1
        rows = []
        for inset, rise in [(0, 0), (0, 1.2), (7, 1.5), (13, 2), (17, 5), (19, 9)]:
            rows.append(np.stack([x - inset * a, SEAM_Y + y - inset * b, z + sign * rise], axis=-1))
        for r in np.linspace(0.95, 0.008, 97):
            xx, yy = x * r, SEAM_Y + y * r
            upper = level(xx, yy, high)
            edge = easing(r, 0.825 if high else 0.787, 0.976)
            height_grid = upper + ((z + sign * 9) - upper) * edge
            rows.append(np.stack([xx, yy, height_grid], axis=-1))
        label = "Upper pressing" if high else "Lower pressing"
        part.patch("gpTerne", rows, ring=True, flip=not high, label=label)
        part.fan("gpTerne", rows[-1], not high, label, 205)
    q = np.stack([x, SEAM_Y + y, z], axis=-1)
    part.bead("gpSteel", q, 1.1, count=10, label="Rolled lap")


def top(part):
    part.turn("gpZinc", SENDER, Z, [(-2, 76), (4, 74), (9, 63), (15, 60), (16, 46)], label="Sender recess")
    part.torus("gpRubber", np.array(SENDER) + 16 * Z, Z, 43.5, 1.75, label="90.5 OD flange seal")
    part.turn("gpIvory", SENDER, Z, [(13, 41), (17, 46), (21, 45), (23, 39)], label="Module top")
    part.turn(
        "gpSteel",
        SENDER,
        Z,
        [(10, 64), (17, 64), (20, 47), (18, 46), (13, 55), (10, 55)],
        closed=True,
        label="Lock ring",
    )
    for angle in np.arange(6) * np.pi / 3 + 0.2:
        u = X * np.cos(angle) + Y * np.sin(angle)
        part.block(
            "gpZinc",
            SENDER + 58 * u + 19.5 * Z,
            (23, 12, 8),
            2.1,
            1.5,
            "Retaining ear",
            axes=(np.cross(Z, u), Z),
        )
    part.block("gpDeep", [0, 2549, 130], [35, 17, 25], 2, 1, "Four way plug")
    for dx in (-9, -3, 3, 9):
        part.pipe(
            "gpWelt",
            [[dx, 2547, 138], [dx, 2531, 137], [dx + 10, 2506, 114], [dx + 72, 2477, 72]],
            1.9,
            12,
            step=7,
            label="Harness end",
        )


def mounting(part):
    for x in STRAPS:
        # Seat each band against the same lower field. Blend around the
        # turned ends. No fastener stack-up or clamp preload is inferred.
        # Invert the concentric superellipse in shell() at both edges
        # of each strap. At the seam, blend from the last sampled ring
        # to the outboard bend, clear of the folded flange.
        q = [
            [x, y, z]
            for y, z in [
                (1933, -25),
                (1945, -25),
                (1955, -29),
                (1961, -40),
                (1965, -62),
                (1970, -77),
                (1978, -83),
                (1987, -86),
                (1995, -88),
            ]
        ]
        xx = x + np.linspace(-18, 18, 13)
        for y in np.linspace(2000, 2665, 191):
            r = (abs(xx / HALF_X) ** 6.2 + abs((y - SEAM_Y) / HALF_Y) ** 6.2) ** (1 / 6.2)
            seam = -71 + 40 * easing(SEAM_Y + (y - SEAM_Y) / r, 2384, 2578)
            base = level(xx, y, False)
            bottom = base + (seam - 9 - base) * easing(r, 0.787, 0.976)
            q.append([x, y, float(np.min(bottom)) - 6.5])
        q += [
            [x, y, z]
            for y, z in [
                (2674, -47),
                (2685, -45),
                (2694, -39),
                (2700, -26),
                (2702, -10),
                (2703, 117),
                (2707, 138),
                (2715, 148),
                (2725, 151),
                (2752, 151),
            ]
        ]
        q = np.array(q)
        cross = np.linspace(-1, 1, 21)
        shape = q[:, None] + cross[None, :, None] * 18 * X
        shape[..., 2] += 2.9 * np.exp(-(((abs(cross) - 0.71) / 0.13) ** 2))
        part.patch("gpEcoat", shape, -Z, label="10293849 formed strap")
        for edge in (0, -1):
            part.pipe("gpSteel", shape[:, edge], 1.05, 12, label="Strap return")
        for p in (q[0], q[-1]):
            part.turn(
                "gpZinc", p, Z, [(-6, 9), (-3, 11), (0, 11), (1, 6)], 44, label="Approximate attachment"
            )
            part.turn("gpSteel", p, Z, [(-11, 8), (-6, 8)], 6, label="Head envelope")


def joint(part, before, after, first, last, count, r_in, r_out):
    """Carry one ring frame across a coupling or change of material.

    Preserve the independent forward run and its terminal direction.
    Interpolate the upstream run to meet that tangent. The joint is
    one section shared by two surface patches, with no internal cap.
    """
    from scipy.interpolate import CubicSpline, PchipInterpolator

    from .craft import arc, path_frame

    before, after = np.array(before, float), np.array(after, float)
    if not np.array_equal(before[-1], after[0]):
        raise ValueError("Discontinuous centreline")
    a, b = arc(before), arc(after)
    right = CubicSpline(b, after, axis=0, bc_type="natural")
    left = CubicSpline(a, before, axis=0, bc_type=("natural", (1, right(0, 1))))

    def segment(d, curve, radii):
        intervals = [
            np.linspace(i, j, int((j - i) / 6) + 3, endpoint=False)
            for i, j in zip(d[:-1], d[1:], strict=True)
        ]
        t = np.concatenate([*intervals, d[-1:]])
        r = PchipInterpolator(d, np.broadcast_to(radii, len(d)))(t)
        return np.column_stack([curve(t), curve(t, 1), r])

    q = segment(a, left, r_in)
    data = np.vstack([q[:-1], segment(b, right, r_out)])
    split = len(q) - 1
    u, v = path_frame(data[:, :3], data[:, 3:6])
    x, y = oval(count).T
    rings = data[:, None, :3] + data[:, None, 6:7] * (x[:, None] * u[:, None] + y[:, None] * v[:, None])
    part.patch(first[0], rings[: split + 1], ring=True, label=first[1])
    part.patch(last[0], rings[split:], ring=True, label=last[1])


def filler(part):
    # Left-rear fuel door is in the signed original vehicle datum.
    center = np.array([844.0, 3162.0, 521.0])
    part.turn(
        "gpRubber",
        center,
        X,
        [(-63, 54), (-48, 56), (-17, 64), (0, 66)],
        88,
        caps=False,
        label="Filler pocket",
    )
    part.turn("gpDeep", center, X, [(-50, 31), (-32, 33), (-25, 29)], label="Filler cap")
    part.block("gpWelt", center - 19 * X, [16, 52, 19], 5, 2, "Hand grip")
    # OE 10293612. The Dorman reference is a 1.12 in OD steel
    # replacement with one metal vent. The 1 in tank designation is
    # a different reference and does not define tube wall thickness.
    hose = [
        [374, 2623, 21],
        [420, 2634, 22],
        [484, 2640, 26],
        [533, 2654, 38],
        [557, 2686, 58],
        [565, 2750, 78],
        [568, 2818, 86],
    ]
    path = [
        hose[-1],
        [604, 2922, 90],
        [633, 3041, 93],
        [648, 3136, 126],
        [677, 3199, 219],
        [718, 3203, 361],
        [770, 3176, 485],
        [798, 3162, 521],
    ]
    od = 1.12 * INCH
    joint(
        part,
        hose,
        path,
        ("gpRubber", "Filler hose"),
        ("gpSteel", "Steel neck"),
        64,
        [12.7, 17.5, 18.5, 18.5, 18.5, 18.5, od / 2],
        [od / 2] * 6 + [19, 23],
    )
    for i in (1, len(hose) - 2):
        axis = np.subtract(hose[i + 1], hose[i - 1])
        part.turn("gpZinc", hose[i], axis, [(-7, 19.5), (6, 19.5)], 48, label="Clamp")
    vent = [
        [357, 2646, 5],
        [415, 2662, 9],
        [494, 2668, 11],
        [543, 2699, 21],
        [546, 2741, 42],
        [545, 2791, 52],
        [549, 2818, 60],
    ]
    joint(
        part,
        vent,
        [
            vent[-1],
            # Pass inside the moving link in this static pose. Continue
            # outboard only below the link and aft of the strut.
            [547, 2861, 72],
            [549, 2919, 86],
            [565, 2966, 89],
            [604, 3038, 101],
            [618, 3137, 129],
            [650, 3201, 225],
            [685, 3214, 374],
            [728, 3201, 477],
            [754, 3189, 521],
            [785, 3186, 539],
        ],
        ("gpRubber", "Vent hose"),
        ("gpSteel", "Metal vent"),
        36,
        6.5,
        6.5,
    )


RETAINERS = (803, 1013, 1254, 1484)
PIPE_Z = -151
FILTER = np.array([552.0, 1939.4, -127.0])


def bundle(n):
    x = CORRIDOR[n]
    start = [FILTER - 69.4 * Y] if n == 0 else [[573 + 14 * n, 1909, -127]]
    return start + [
        [552 + 22 * n, 1846 - 13 * n, -143 - 4 * n],
        [521 + 22 * n, 1806 - 17 * n, -156 - 2 * n],
        [x + 71, 1750 - 16 * n, -162],
        [x + 12, 1675 - 16 * n, -156],
        [x, 1549, PIPE_Z],
        *[[x, y, PIPE_Z] for y in reversed(RETAINERS)],
        [x, 758, PIPE_Z],
        [x - 26, 711, -155],
        [x - 85, 653, -155],
        [x - 91, 555, -137],
    ]


def continuous(n):
    """Exact terminal direction of the fore-aft pipe in craft.Piece.pipe."""
    from scipy.interpolate import CubicSpline

    from ..mesh import unit
    from .craft import arc

    p = np.asarray(bundle(n))
    d = arc(p)
    along = unit(CubicSpline(d, p, axis=0, bc_type="natural")(d[-1], 1))
    return [p[-1], p[-1] + 26 * along]


def caliper_union(side):
    return np.array([side * 481.0, 112.0, 194.0])


def retainer(part, y):
    from cabin.riviera97.surfaces import circle, rounded

    from .craft import face_at

    f = face_at([375, y, PIPE_Z], X, Z)
    edge = rounded(0, 0, 66.3, 21, 4, 8)
    holes = [circle(x - 375, 0, r + 1.0, 40) for x, r in zip(CORRIDOR, SIZES, strict=True)]
    for z in (-10, 10):
        f.flat("Pipe retainer", "gpRubber", edge, z, holes, reverse=z < 0)
    f.loft("Pipe retainer", "gpRubber", [(-10, edge), (10, edge)])
    for hole in holes:
        f.loft("Retainer bore", "gpRubber", [(-10, hole), (10, hole)], reverse=True)
    part.panel(f)
    seat = height(375, y, False)[0]
    part.turn(
        "gpWelt",
        (375, y, PIPE_Z),
        Z,
        [(10.5, 10), (14, 10), (15, 5), (seat - PIPE_Z - 1.5, 5)],
        36,
        label="Retainer mount",
    )


def lines(part):
    for i, tint in enumerate(("gpFeed", "gpBlue", "gpRubber")):
        path = [
            [-18 + 18 * i, 2565 + 14 * i, 123],
            [-18 + 18 * i, 2565 + 14 * i, 135],
            [6 + 18 * i, 2565 + 14 * i, 144],
            [104, 2565 + 14 * i, 145],
            [213, 2562 + 14 * i, 146],
            [319, 2552 + 14 * i, 146],
            [373 + 9 * i, 2524 + 9 * i, 114 + 6 * i],
            [410 + 12 * i, 2493 + 6 * i, 74 + 5 * i],
            [430 + 13 * i, 2440, 5],
            [443 + 15 * i, 2345, -56 - 4 * i],
            [455 + 17 * i, 2257, -70 - 5 * i],
            [471 + 17 * i, 2190, -75 - 4 * i],
        ]
        if i == 0:
            path += [[496, 2098, -89], [541, 2069, -118], [552, 2043, -125], FILTER + 69.4 * Y]
        else:
            path += [
                [501 + 15 * i, 2094 - 4 * i, -75 + 10 * i],
                [547 + 14 * i, 2023 + 3 * i, -90 + 10 * i],
                bundle(i)[0],
            ]
        if i == 0:
            part.pipe("gpRubber", path, SIZES[i], 24, 9, label="Rear flex section")
            part.pipe("gpTerne", bundle(i), SIZES[i], 24, 12, caps=False, label="Left rail pipe")
        else:
            joint(
                part,
                path,
                bundle(i),
                ("gpRubber", "Rear flex section"),
                ("gpTerne", "Left rail pipe"),
                32,
                SIZES[i],
                SIZES[i],
            )
        part.turn(
            tint,
            path[3],
            X,
            [(-16, 6), (-13, 9), (-6, 9), (-4, 7), (14, 7)],
            28,
            label="Feed, return or vapor",
        )

    # Replacement length and OD. Nipples and tube bend locations are estimates.
    part.turn(
        "gpTerne",
        FILTER,
        -Y,
        [
            (-69.4, 4.76),
            (-51, 4.76),
            (-50, 9),
            (-47, 21),
            (-41, 27.5),
            (41, 27.5),
            (42, 28.5),
            (45, 28.5),
            (49, 20),
            (53, 10),
            (69.4, 9),
        ],
        80,
        label="GF578 family envelope",
    )
    part.turn("gpEcoat", FILTER, Y, [(-11, 29), (11, 29)], label="Filter band")
    for y in RETAINERS:
        retainer(part, y)


def build(studio):
    tank = studio.part(
        "tank",
        "Steel tank and sender",
        "fuel",
        "18 US gal replacement envelope. Pressings, seam, module position and volume unverified.",
        (0, -36, -472),
        "fuel",
        "tank",
        "se2001",
    )
    shell(tank)
    top(tank)
    mounting(
        studio.part(
            "bands",
            "Two tank straps",
            "fuel",
            "GM 10293849. Band section, bolt positions and installed length estimated.",
            (0, 0, -627),
            "fuel",
        )
    )
    filler(
        studio.part(
            "fillerNeck",
            "Filler and vent",
            "fuel",
            "Study uses first-design 25169135 with 1 in neck. Second-design 25312064 uses 1½ in. VIN unknown.",
            (359, 166, -180),
            "fuel",
            "se2001",
        )
    )
    lines(
        studio.part(
            "lines",
            "Feed, return and vapor",
            "fuel",
            "3/8 in and 5/16 in tube references. Left-side routing and connection shapes schematic.",
            (309, 0, -353),
            "fuel",
            "lines",
            "se2001",
            "gp02",
        )
    )
