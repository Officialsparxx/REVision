"""GTP NC5 exhaust. Route to the original terminals without duplicating bright tips."""

import numpy as np

from ..mesh import unit
from ..trim import TIP
from .craft import OCCUPANTS, X, Y, Z

INCH = 25.4
WALKER = np.array([9.0, 14.0, 7.0]) * INCH


def flange(master):
    points = master.feature("aftOutlet", "Exhaust • rear flange • gasket")
    # Normal of the flattest covariance plane, oriented toward the tunnel.
    axis = np.linalg.eigh(np.cov(points.T))[1][:, 0]
    if axis @ (Y - Z) < 0:
        axis *= -1
    centre = (points.max(axis=0) + points.min(axis=0)) / 2
    # The shared outlet already includes both sides of the bolted flange.
    # Locate its downstream face instead of adding material at the gasket.
    ends = master.feature("aftOutlet", "Exhaust • rear flange")
    return centre + np.max((ends - centre) @ axis) * axis, axis


def can(part, x, y, z, size, metal, label, collar=4):
    w, d, h = np.array(size) / 2
    section = [
        (y + u, -x, z, w - k, h - k)
        for u, k in [
            (-d, 12),
            (-d + 1, 6),
            (-d + 4, 2),
            (-d + 9, 1),
            (-d + 15, 0),
            (d - 15, 0),
            (d - 9, 1),
            (d - 4, 2),
            (d - 1, 6),
            (d, 12),
        ]
    ]
    rings = part.loft(metal, section, Y, -X, 2.36, 112, 4, label=label)
    for row in (rings[8], rings[-9]):
        part.bead("gpTerne", row, collar, 16, label="Seam")
    part.pipe("gpSteel", [[x - w, y - d + 13, z], [x - w, y + d - 13, z]], 2.3, 16, label="Fold")


def shield(part, pos, length, width, height):
    """Flanged panel rolled around the hot side of the tunnel."""
    u = np.linspace(-1, 1, 65)
    v = np.linspace(-0.5, 0.5, 121)
    a, b = np.meshgrid(u, v)
    x = width * a / 2
    y = b * length
    ripple = 1.4 * np.cos(y * np.pi / 16)
    z = -height * a**2 + 5 * np.clip((abs(a) - 0.87) / 0.13, 0, 1) + ripple
    q = np.stack([x, y, z], axis=-1) + pos
    part.patch("gpTerne", q, -Z, label="Tunnel shield")
    for i in (0, -1):
        part.pipe("gpSteel", q[:, i], 1.8, 10, label="Folded edge")
        for r in (11, 60, 109):
            part.turn("gpZinc", q[r, i], -Z, [(-1, 7), (2, 7), (3, 5)], 28, label="Rivet")


def front(part, master):
    origin, axis = flange(master)
    part.turn("gpHot", origin, axis, [(0, 33), (5, 33), (9, 31), (20, 31)], 76, label="Pipe flange neck")
    line = [
        origin + axis * 16,
        origin + axis * 40,
        [-15, 236, -13],
        [1, 359, -81],
        [0, 455, -104],
        [0, 557, -106],
        [0, 677, -106],
    ]
    part.pipe("gpHot", line, 30, 60, step=8, label="Downpipe")
    axis = unit(np.subtract(line[5], line[4]))
    for i in range(10):
        part.torus(
            "gpOxide", np.array(line[4]) + axis * i * 8, axis, 31.5, 3.1, 64, 12, label="Flex convolutions"
        )
    part.turn("gpSteel", line[4], axis, [(-14, 32), (-8, 35), (-1, 35)], label="Coupling")
    part.turn("gpSteel", line[4], axis, [(74, 35), (81, 35), (86, 32)], label="Coupling")
    can(part, 0, 765, -106, [139, 251, 111], "gpOxide", "Converter case", 2.4)
    part.pipe(
        "gpHot",
        [[0, 882, -106], [0, 911, -107], [-5, 964, -139], [-4, 1003, -139], [0, 1059, -108], [0, 1087, -106]],
        [32, 29, 27, 27, 28, 29],
        64,
        step=5,
        label="Post-converter dip",
    )
    sensor = np.array([-5.0, 985.0, -119.0])
    direction = unit([0.39, 0.1, 1.0])
    part.turn("gpOxide", sensor, direction, [(0, 14), (13, 15)], 40, label="Oxygen sensor boss")
    part.turn("gpZinc", sensor, direction, [(12, 13), (24, 13)], 6, label="Sensor flats")
    part.turn(
        "gpSteel",
        sensor,
        direction,
        [(23, 10), (31, 10), (35, 8), (59, 7), (63, 6), (68, 5)],
        44,
        label="Oxygen sensor",
    )
    part.pipe(
        "gpRubber",
        [
            sensor + direction * 65,
            [26, 1007, -46],
            [41, 1030, -55],
            [52, 1137, -68],
            [68, 1231, -85],
            [67, 1298, -88],
        ],
        3.1,
        18,
        step=8,
        label="Lead to termination",
    )
    part.turn(
        "gpHot",
        (0, 1081, -106),
        Y,
        [(-6, 29), (-5, 42), (0, 42), (2, 30), (4, 42), (10, 42), (11, 29)],
        label="Pipe joint",
    )


def pipe_sections(points):
    """Sweep in a gravity-aligned frame with parallel inlet and outlet."""
    from scipy.interpolate import CubicSpline

    from .craft import arc

    path = np.array(points, float)
    d = arc(path)
    spline = CubicSpline(d, path, axis=0, bc_type=((1, Y), (1, Y)))
    intervals = [
        np.linspace(a, b, 3 + int((b - a) / 5), endpoint=False) for a, b in zip(d[:-1], d[1:], strict=True)
    ]
    s = np.concatenate([*intervals, d[-1:]])
    centre = spline(s)
    axis = unit(spline(s, 1))
    # Enforce the exact authored boundary data. Evaluating the last
    # cubic can leave a few floating point ULPs at the welded seat.
    centre[[0, -1]] = path[[0, -1]]
    axis[[0, -1]] = Y
    across = unit(np.cross(axis, Z))
    up = np.cross(across, axis)
    return s, centre, across, up


HALF_STATIONS = 64
WEB = 16
CROTCH = np.array([-157.0, 2905.0, -99.0])


def fork(part, path):
    """One two-lobed mouth. Both outputs share the same saddle edge."""
    n = HALF_STATIONS
    _, p, u, v = pipe_sections(path)
    a = np.arange(2 * n) * np.pi / n
    tube = p[:, None] + 28.6 * (np.sin(a)[:, None] * u[:, None] + np.cos(a)[:, None] * v[:, None])
    part.patch("gpTerne", tube, ring=True, label="Rear pipe")
    # Keep the cardinal vertices identical down the split.
    w = np.sin(a)
    w[[0, n]] = 0.0
    z = (11 + 14 * (1 - np.exp(-((w / 0.29) ** 2)))) * np.cos(a)
    end = CROTCH + 41 * w[:, None] * X + z[:, None] * Z
    t = np.linspace(0, 1, 19)[:, None, None]
    f = t * t * (3 - 2 * t)
    mouth = (1 - f) * tube[-1] + f * end
    mouth[:, :, 1] = (1 - t[:, :, 0]) * path[-1][1] + t[:, :, 0] * CROTCH[1]
    mouth[0] = tube[-1]
    mouth[-1] = end
    part.patch("gpTerne", mouth, ring=True, label="Twin outlet throat")
    return end


def branch_tube(part, hand, end, path):
    n = HALF_STATIONS
    # Traverse the same web in opposite directions. The two halves
    # have no internal cap and terminate in 2-inch OD tubes.
    half = end[(np.arange(n + 1) + (0 if hand == 1 else n)) % (2 * n)]
    web = np.linspace(end[n], end[0], WEB + 1)[1:-1]
    section = np.vstack([half, web if hand == 1 else web[::-1]])
    count = len(section)
    s, p, u, v = pipe_sections(path)
    from .craft import oval

    # Rotate the station numbers, leaving the sleeve points untouched.
    first = (count // 2 if hand == 1 else 0) - n // 2
    a, b = np.roll(oval(count), -first, axis=0).T
    x, z = -25.4 * a, 25.4 * b
    local = section - p[0]
    f = np.clip(s[:, None] / 55, 0.0, 1.0)
    f = f * f * (3 - 2 * f)
    wide = (1 - f) * local[:, 0] + f * x
    high = (1 - f) * local[:, 2] + f * z
    q = p[:, None] + wide[..., None] * u[:, None] + high[..., None] * v[:, None]
    q[0] = section
    part.patch("gpTerne", q, ring=True, label="Y branch")


def mid(part):
    part.pipe("gpTerne", [[0, 1092, -106], [0, 1165, -106]], 29, 56, label="Resonator inlet")
    part.turn(
        "gpTerne",
        [0, 1325, -106],
        Y,
        [(-175, 31), (-169, 45), (-161, 54), (-151, 56), (151, 56), (161, 54), (173, 42), (179, 30)],
        112,
        label="Resonator",
    )
    for pos in (-151, 151):
        part.torus("gpSteel", [0, 1325 + pos, -106], Y, 56, 2.8, 92, 12, label="Seam")
    # Offset to passenger side in the same corridor as the stamped floor.
    path = [
        [0, 1498, -106],
        [0, 1531, -106],
        [-46, 1641, -122],
        [-219, 1800, -135],
        [-388, 1950, -116],
        [-484, 2099, -118],
        [-489, 2270, -124],
        [-484, 2446, -122],
        [-476, 2584, -133],
        [-449, 2664, -135],
        [-337, 2722, -133],
        [-193, 2783, -135],
        [-159, 2830, -118],
        [-157, 2880, -99],
    ]
    end = fork(part, path)
    for i in (2, 5, 7, 9):
        axis = np.subtract(path[i + 1], path[i - 1])
        part.torus("gpHot", path[i], axis, 29.5, 1.7, label="Weld bead")
    for hand in [-1, 1]:
        if hand == 1:
            branch = [
                CROTCH + 21 * X,
                [-122, 2936, -96],
                [-89, 2951, -84],
                [-43, 2952, -69],
                [159, 2955, -55],
                [374, 2977, -60],
                [486, 3024, -60],
                [552, 3090, -56],
                [582, 3132, -51],
                [582, 3142, -51],
            ]
        else:
            branch = [
                CROTCH - 21 * X,
                [-193, 2939, -87],
                [-234, 2953, -70],
                [-302, 2960, -55],
                [-437, 2996, -56],
                [-519, 3056, -55],
                [-573, 3110, -51],
                [-582, 3132, -51],
                [-582, 3142, -51],
            ]
        branch_tube(part, hand, end, branch)
        part.turn(
            "gpTerne",
            branch[-1],
            Y,
            [(0, 25.4), (6, 25.4), (11, 27), (13, 27)],
            80,
            caps=False,
            label="Inlet sleeve",
        )
        part.turn(
            "gpSteel",
            (582 * hand, 3153, -51),
            Y,
            [(-16, 26.2), (-14, 28), (-6, 29), (2, 29), (2, 27.2), (-8, 25.7), (-16, 25.7)],
            80,
            closed=True,
            label="Saddle clamp",
        )
        part.block("gpSteel", [582 * hand, 3156, -83], [75, 16, 9], 3, 2, "Clamp bridge")


def rear(part, hand):
    x = TIP[0] + 1.625 * INCH
    y, z = 3372.0, -51.0
    can(part, x * hand, y, z, WALKER, "gpTerne", "Rear muffler")
    part.pipe("gpSteel", [[582 * hand, 3155, z], [582 * hand, 3195, z]], 27, 80, caps=False, label="Inlet")
    # Match the exact 64 stations, 60 × 24 radii and 0.8 exponent of the
    # original bright outlet. Neither the tip nor its liner is duplicated.
    theta = np.arange(64) * (2 * np.pi / 64)
    c, s = np.cos(theta), np.sin(theta)
    stations = [
        (3548, z, 28.575, 28.575, 1.0),
        (3556, -45, 30, 28, 1.0),
        (3568, -33, 39, 26, 0.93),
        (3577, -27, 53, 24, 0.85),
        (TIP[1] - 210, TIP[2], 60, 24, 0.80),
    ]

    def nozzle(rows, finish, name, inward=False):
        rings = []
        for pos, zc, rx, rz, n in rows:
            rings.append(
                np.c_[
                    hand * TIP[0] - rx * np.sign(c) * np.abs(c) ** n,
                    np.full_like(c, pos),
                    zc + rz * np.sign(s) * np.abs(s) ** n,
                ]
            )
        part.skin(finish, rings, caps=False, label=name, reverse=inward)

    nozzle(stations, "gpTerne", "Outlet ahead of trim")
    # The exterior-only end caps now live in the optional backing part.
    # Bring the dark bore all the way to the face of the replacement can.
    inner = [(s0, zc, rx - 2.8, rz - 2.5, n) for s0, zc, rx, rz, n in stations]
    inner.append((TIP[1] - 190, TIP[2], 58, 21, 0.80))
    nozzle(inner, "gpEcoat", "Return to outlet bore", True)
    for pos in (3218.0, 3500.0):
        part.pipe(
            "gpSteel",
            [
                [hand * (x + 89), pos, z],
                [hand * (x + 122), pos, z],
                [hand * (x + 143), pos, 0],
                [hand * (x + 143), pos + 37, 9],
            ],
            6.0,
            24,
            step=5,
            label="Hanger",
        )
        part.block("gpRubber", [hand * (x + 143), pos + 21, 41], [45, 26, 87], 16, 5, "Isolator")
        for h in (9, 71):
            part.turn(
                "gpSteel", [hand * (x + 143), pos + 21, h], Y, [(-19, 6), (19, 6)], 28, label="Hanger pin"
            )


def build(studio, master):
    front(
        studio.part(
            "downpipe",
            "Front pipe and catalytic converter",
            "pipes",
            "24508101 reference. Inferred post-converter dip and sensor. No catalyst internals.",
            (0, -117, -367),
            "exhaust",
            "series",
            "bend",
        ),
        master,
    )
    mid(
        studio.part(
            "rearPipe",
            "Resonator and Y pipe",
            "pipes",
            "12455058 with NC5. Offsets, shields, branch points and diameters are provisional.",
            (-198, 0, -424),
            "exhaust",
            "ap",
            "gp02",
        )
    )
    shields = studio.part(
        "pipeShield",
        "Tunnel heat shields",
        "pipes",
        "Form and thermal clearances unverified. No heat simulation.",
        (76, 0, -268),
        "exhaust",
    )
    shield(shields, [0, 762, -44], 332, 193, 62)
    shield(shields, [0, 1325, -43], 408, 186, 53)
    for hand, tag, name in OCCUPANTS:
        rear(
            studio.part(
                "silencer." + tag,
                name + " side muffler",
                "pipes",
                ("12529521" if hand > 0 else "12529520")
                + " NC5. 14 × 9 × 7 in replacement body. Offset piping and hangers estimated.",
                (hand * 257, 176, -231),
                "exhaust",
                "walker",
            ),
            hand,
        )
