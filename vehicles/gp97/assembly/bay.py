"""1997 W-car bay. Independent panels, reservoirs and service parts.

The component locations are estimates from the handbook and period sedan
photographs. Filter and battery envelopes use product dimensions. None of
the hose splines or panel lips specify physical fit or service clearance.
"""

import numpy as np

from cabin.riviera97.surfaces import rounded

from ..mesh import unit
from .cooling import ALLOY, FILL, HOSE, PLASTIC, RING, hose, outlet, revolved_ends
from .craft import OCCUPANTS, X, Y, Z, along, face_at

BATTERY = 25.4 * np.array([7 + 5 / 16, 10 + 15 / 16, 7 + 1 / 4])
FILTER = np.array([43.5, 238.8, 182.9])
TRAY = np.array([546.0, -418.0, 273.0])
CELL = np.array([-547.0, -414.0, 181.0])
RELAY = np.array([-551.0, -211.0, 470.0])
REMOTE = RELAY + [91, -21, 27]
PLATE = "gpEcoat"
DARK = "gpNylon"
RESIN = "gpPlastic"


def pedestal(part, p, axis, r=8.8):
    part.turn("gpZinc", p, axis, [(-3, r * 1.5), (-1, r * 1.6), (1, r * 1.5)], 40, label="Washer envelope")
    part.turn("gpSteel", p, axis, [(1, r), (7, r), (8, r * 0.89)], 6, label="Hex envelope")


def support(part):
    # Open-sided upper tie bar, stepped side rails, diagonal corner braces.
    # The two struts from frame.py are mounted to this upper bar.
    x = np.linspace(-703, 703, 177)
    # Turn the aft lip up over the radiator end tanks and locate the
    # saddle pads directly below the existing torque strut brackets.
    y = -705 + 13 * (x / 705) ** 2
    z = 318 + 19 * (x / 705) ** 2
    for pos in (188, -257):
        z -= (z - 304.5) * (1 - np.clip((abs(x - pos) - 47) / 57, 0, 1))
    q = np.stack((x, y, z), axis=-1)
    profile = [
        [0, -42, -14],
        [0, -31, -14],
        [0, -25, -11],
        [0, -21, -1],
        [0, -15, 0],
        [0, 21, 0],
        [0, 27, -4],
        [0, 31, -12],
        [0, 39, -13],
    ]
    part.patch("paint", [q + d for d in profile], Z, label="Upper tie bar")
    part.block(PLATE, (0, -688, -151), (1092, 58, 33), 6, 2.6, "Lower tie bar")
    part.block(PLATE, (0, -768, 58), (58, 24, 429), 8, 3, "Latch stay")
    part.block("gpSteel", (0, -768, 289), (97, 32, 61), 8, 3, "Hood latch carrier")
    part.pipe(
        PLATE,
        [[-24, -776, 282], [-13, -776, 312], [3, -776, 318], [12, -776, 315], [16, -776, 303]],
        5,
        20,
        3,
        label="Latch",
    )
    for s, _, _ in OCCUPANTS:
        part.block("paint", [s * 470, -697, 88], [42, 50, 462], 9, 3, "End stay")
        for u in (61, 355, 457, 614):
            pedestal(part, [s * u, -705 + 13 * (u / 705) ** 2, 318 + 19 * (u / 705) ** 2], Z)
        rail = np.array(
            [
                (683, -688, 334),
                (738, -578, 382),
                (783, -388, 429),
                (789, -234, 470),
                (786, -21, 499),
                (777, 184, 520),
                (763, 256, 519),
            ]
        )
        rail[:, 0] *= s
        contour = [
            [-81, 0, -47],
            [-74, 0, -21],
            [-61, 0, -13],
            [-29, 0, -11],
            [-20, 0, -2],
            [-14, 0, 0],
            [34, 0, 0],
            [38, 0, -6],
            [42, 0, -23],
        ]
        part.patch(
            "paint", [rail + np.array(delta) * [s, 1, 1] for delta in contour], Z, label="Upper apron rail"
        )
        shell = [
            [-681, -677 * s, 106, 38, 209],
            [-602, -754 * s, 181, 36, 146],
            [-484, -780 * s, 292, 34, 66],
            [-423, -785 * s, 345, 36, 40],
            [-359, -785 * s, 376, 36, 30],
            [-278, -788 * s, 413, 36, 25],
            [-185, -784 * s, 449, 36, 34],
            [-76, -782 * s, 472, 36, 26],
            [18, -783 * s, 484, 34, 24],
            [139, -783 * s, 466, 32, 38],
            [252, -769 * s, 458, 32, 52],
        ]
        part.loft("paint", shell, Y, -X, 3.8, 56, label="Upper apron return")
        a = np.array([449 * s, -685.0, 364.0])
        b = np.array([745 * s, -192.0, 510.0])
        for end in (a, b):
            part.block(PLATE, end - 10 * Z, [69, 67, 14], 10, 3, "Corner brace foot")
            pedestal(part, end - 3 * Z, Z, 9.05)
        vector = unit(b - a)
        on_axis = a + np.array([0, 0, 8])
        length = np.linalg.norm(b - a)
        part.turn(
            PLATE,
            on_axis,
            vector,
            [(14, 7), (32, 13), (53, 14.5), (length - 44, 14.5), (length - 19, 8)],
            48,
            label="Upper corner brace",
        )


def intake(part):
    x, y, z = TRAY
    # The early side cover is separate from the later front-fed arrangement.
    # Stiffening ribs on the outer box, locating lip and pair of wire clips.
    rings = [
        (x + dx, y + (12 if dx == -55 else 0), z + rise, width, high)
        for dx, rise, width, high in [
            (-55, 18, 71, 58),
            (-46, 6, 104, 89),
            (-36, 0, 123, 95),
            (-25, 0, 131, 104),
            (-22, 0, 132, 105),
            (32, 0, 132, 105),
            (72, -6, 127, 104),
            (98, -11, 117, 98),
            (108, -16, 106, 92),
        ]
    ]
    lip = part.loft(PLASTIC, rings, X, Y, 8, 120, per_span=3, caps=False, label="Air cleaner case")[0]
    from .craft import oval

    u, v = oval(120).T
    throat = clean_end() + 50 * (u[:, None] * Y + v[:, None] * Z)
    part.patch(PLASTIC, [lip, throat], -X, ring=True, label="Air cleaner inlet seat")
    part.block(PLASTIC, TRAY + [109, 0, -15], [4, 208, 180], 13, 1.1, "Outer end")
    for dx in [-29, -22, 31]:
        q = TRAY + [dx, 0, 0]
        f = face_at(q, Y, Z)
        outer = rounded(0, 0, 274, 219, 13)
        inner = rounded(0, 0, 241, 185, 11)
        f.flat("Raised lip", DARK, outer, 2.0, [inner])
        f.flat("Raised lip", DARK, outer, -2.0, [inner], reverse=True)
        f.loft("Seam", DARK, [(-2.0, outer), (2.0, outer)])
        part.panel(f)
    for dy in np.linspace(-91, 91, 8):
        part.pipe(
            DARK,
            [
                TRAY + dv
                for dv in [
                    (-38, dy, 89),
                    (-27, dy, 101),
                    (-12, dy, 106),
                    (42, dy, 105),
                    (81, dy, 93),
                    (94, dy, 78),
                ]
            ],
            2.7,
            16,
            4,
            label="Box stiffener",
        )
    for dy in [-86, 86]:
        p = TRAY + [-25, dy, 107]
        part.block(DARK, p, [38, 27, 7], 3, 1.4, "Clip boss")
        part.pipe(
            "gpTerne",
            [
                p + v
                for v in [
                    (22, -11, 0),
                    (3, -11, 8),
                    (-12, -10, 10),
                    (-17, -7, 11),
                    (-17, 7, 11),
                    (-12, 10, 10),
                    (3, 11, 8),
                    (22, 11, 0),
                ]
            ],
            1.65,
            16,
            2,
            label="25166724 wire clip",
        )
    part.block(PLASTIC, TRAY + [27, 0, -123], [176, 256, 48], 9, 3, "Lower compartment")
    part.block(ALLOY, TRAY + [27, 0, -128], [158, 234, 36], 8, 3, "PCM envelope")
    for i, shade in enumerate(("gpBlue", "gpRedLens")):
        part.block(shade, TRAY + [-56, i * 101 - 50, -126], [24, 87, 27], 3, 1, "Connector envelope")
    part.pipe(
        PLASTIC,
        [TRAY + [87, -55, -29], [648, -545, 248], [655, -591, 268]],
        [42, 42, 43],
        56,
        9,
        label="Inlet",
    )


def element(part):
    h, w, d = FILTER
    f = face_at(TRAY, Y, Z)
    outer, inner = rounded(0, 0, w, d, 9), rounded(0, 0, w - 20, d - 20, 4)
    f.flat("Filter gasket", "gpAmber", outer, -h / 2, [inner], reverse=True)
    f.flat("Filter gasket", "gpAmber", outer, -h / 2 + 10, [inner])
    f.loft("Gasket", "gpAmber", [(-h / 2, outer), (-h / 2 + 10, outer)])
    part.panel(f)
    ys = np.linspace(-w / 2 + 10, w / 2 - 10, 95)
    q = TRAY + np.stack([(np.arange(len(ys)) % 2 - 0.5) * (h - 0.5), ys, np.zeros_like(ys)], axis=-1)
    for sign in [-1, 1]:
        part.block("gpPaper", TRAY + [0, 0, sign * (d / 2 - 10)], (h, w - 20, 2), 0.72, 0.28, "Edge strip")
    part.patch("gpPaper", [q - Z * (d / 2 - 10), q + Z * (d / 2 - 10)], label="A1208C paper pleats")
    for z in np.linspace(-d / 2 + 23, d / 2 - 23, 9):
        part.pipe(
            "gpTerne",
            [TRAY + [-h / 2, v * (w / 2 - 9), z] for v in (-1, 1)],
            0.48,
            10,
            label="Retaining screen",
        )


def clean_end():
    return TRAY + [-55, 12, 18]


def duct(part, master):
    from scipy.interpolate import CubicHermiteSpline

    from .craft import oval, path_frame

    # The retaining ring is recessed. Seat against the metering body
    # end, following the true oblique inlet axis of the donor.
    ((source, axis, _),) = revolved_ends(master, "throttleL67", "Throttle • 24503380 study • metering body")
    end = clean_end()
    a = source + 17 * axis
    b = end - 17 * X
    curve = CubicHermiteSpline([0, 1], [a, b], [270 * axis, 330 * X])
    # Resolve the bellows in one continuous wall. The 13 ribs and wall
    # section are visual estimates. Keep straight clamping lands at both ends.
    t = np.linspace(0, 1, 13 * 18 + 1)
    path = np.vstack([source, curve(t), end])
    tangent = np.vstack([axis, curve(t, 1), X])
    u, v = path_frame(path, tangent)
    # Register the circular cuff to the exact angular stations on the box.
    angle = np.linspace(0, np.arctan2(v[-1] @ Y, u[-1] @ Y), len(u))[:, None]
    u, v = u * np.cos(angle) + v * np.sin(angle), v * np.cos(angle) - u * np.sin(angle)
    x, y = oval(120).T
    normal = x[:, None] * u[:, None] + y[:, None] * v[:, None]
    rise = (1 - np.cos(t * np.pi * 26)) / 2
    r = np.r_[46, 46 + 4 * t * t * (3 - 2 * t) + 4.1 * rise, 50]
    outside = path[:, None] + r[:, None, None] * normal
    bore = path[:, None] + (r - 5)[:, None, None] * normal
    part.patch(HOSE, outside, ring=True, label="L67 clean duct")
    part.patch(HOSE, bore, ring=True, flip=True, label="Inside of clean duct", light=130)
    for p, q in ((bore[0], outside[0]), (outside[-1], bore[-1])):
        part.patch(HOSE, [p, q], ring=True, label="Duct edge")
    for e, s, radius in ((source, axis, 46.2), (end, -X, 50.2)):
        part.turn(
            RING,
            e,
            s,
            [(3, radius), (3, radius + 1.3), (14, radius + 1.3), (14, radius)],
            96,
            closed=True,
            label="Clamp",
        )
        lateral, vertical, _ = along(s)
        q = e + 9 * s + vertical * (radius + 3.8)
        part.block(RING, q, [11, 27, 8], 3, 1.4, "Clamp barrel", axes=(s, lateral))
        part.turn("gpZinc", q, lateral, [(-18, 4), (14, 4)], 6, label="Clamp screw")
    sensor = curve(0.895)
    part.turn("gpDeep", sensor, Z, [(43, 13), (52, 14), (56, 9)], 40, label="Air sensor")
    part.block(PLASTIC, sensor + 67 * Z, [20, 17, 25], 4, 1.5, "IAT connector")
    part.pipe(
        HOSE,
        [
            sensor + 80 * Z,
            sensor + [1, 13, 96],
            [387, -362, 420],
            [344, -346, 454],
            [318, -340, 462],
            master.port("throttleForkL67") + [9, -3, 13],
        ],
        4,
        20,
        6,
        label="IAT branch",
    )
    u, v, _ = along(Z)
    q = end + [-24, -54, 29]
    part.block(PLASTIC, q + [6, 6, -16], [34, 32, 8], 3, 1.4, "Wing nut seat")
    part.turn(RING, q, Z, [(-22, 3), (6, 3)], 24, label="Duct nut stem")
    for sign in [-1, 1]:
        part.pipe(
            DARK,
            [q, q + sign * 10 * u + 6 * Z, q + sign * 17 * u + v + 10 * Z],
            [5, 5, 4],
            20,
            label="Wing grip",
        )


def battery(part):
    # Passenger front. Side-terminal configuration. Keep the charge and
    # ground cables separate from the posts and dashboard wiring.
    p = CELL
    w, d, h = BATTERY
    part.block(PLATE, p + [0, 0, -h / 2 - 7], [w + 28, d + 21, 12], 6, 2.2, "Battery tray")
    part.block(PLASTIC, p - 5 * Z, [w - 4, d - 6, h - 10], 7, 3, "Group 78 case")
    part.block("gpDeep", p + Z * (h / 2 - 10), [w, d, 20], 7, 3, "Group 78 lid")
    for s in (-1, 1):
        row = p + [0, 61 * s, h / 2 + 0.6]
        part.block(DARK, row, [119, 100, 4], 6, 1, "Service panel")
        for i in (-1, 0, 1):
            part.turn(PLASTIC, row + i * 30 * Y, Z, [(1, 12), (3, 12), (4, 11)], 40, label="Cell mark")
        q = p + [w / 2, 98 * s, h / 2 - 41]
        shade = "gpSignal" if s > 0 else PLASTIC
        part.turn(shade, q, X, [(-6, 19), (8, 18), (10, 15), (15, 12)], label="Terminal boot")
        pedestal(part, q + 16 * X, X, 6)
        route = (
            [
                [-439, -316, 319],
                [-435, -295, 379],
                [-443, -270, 463],
                REMOTE + [27, -3, -6],
                REMOTE + [23, 0, 0],
            ]
            if s > 0
            else [[-452, -535, 292], [-511, -559, 316], [-604, -561, 325], [-652, -569, 333]]
        )
        part.pipe(shade, [q + 8 * X, q + 24 * X + [0, 0, 16], *route], 6.6, 28, 6, label="Lead")
    # A separate lug approaches the side of the remote terminal.
    part.turn(
        "gpBrass", REMOTE, X, [(12.94, 4.2), (14, 5.7), (22, 6), (23, 5.8)], 48, label="Battery lead lug"
    )
    part.block(PLATE, p + [0, 140, -84], [82, 26, 23], 5, 2, "Hold-down")
    pedestal(part, p + [0, 139, -71], Z)


def relays(part, master):
    p = RELAY
    part.block(PLASTIC, p, [169, 149, 91], 10, 4, "Underhood electrical center")
    part.block(DARK, p + 42 * Z, [178, 155, 16], 11, 2, "Lid")
    for a in (-1, 1):
        part.block("gpDeep", p + a * 72 * Y + [0, 0, 29], [44, 17, 31], 4, 2, "Latch")
    f = face_at(p + 50.5 * Z, -X, -Y)
    f.print("FUSE", 9, 10, 0.1, 11, 1.6, PLASTIC)
    f.print("RELAY", 9, -8, 0.1, 11, 1.6, PLASTIC)
    part.panel(f)
    pos = REMOTE
    part.turn("gpBrass", pos, Z, [(-9, 13), (15, 12), (27, 8)], 48, label="Remote terminal")
    part.block("gpSignal", pos + [2, 0, 28], [41, 40, 31], 8, 3.5, "Auxiliary cap")
    part.block("gpSignal", pos + [3, -19, 32], [17, 19, 8], 3, 1, "Pull tab")
    for size in [[5, 21, 2], [21, 5, 2]]:
        part.block("gpRedLens", pos + [1, 0, 44], size, 0.91, 0.36, "Polarity mark")
    post, axis = outlet(master, "altPost", "CS144 • B nut • hex")
    # The alternator post faces inboard. Bring the charge lead around
    # the back of the housing instead of through its upper mounting ear.
    hose(
        part,
        [
            pos + 13 * Y,
            [-436, -170, 486],
            [-409, -126, 465],
            [-363, -42, 473],
            [-277, -19, 502],
            [-217, -19, 471],
            [-165, -43, 452],
            [-164, -70, 465],
            post + 13 * axis,
            post + 3 * axis,
        ],
        5.7,
        "Charge route",
        bands=False,
    )
    lug, axis = outlet(master, "starterB", "PG260 • 10465309 • B stud")
    hose(
        part,
        [
            pos - 14 * Z,
            [-464, -251, 398],
            [-420, -282, 298],
            [-422, -327, 154],
            [-421, -317, 25],
            [-407, -312, -53],
            [-352, -324, -60],
            [-319, -379, -45],
            [-266, -434, -27],
            [-224, -472, -1],
            [-131, -474, 12],
            [-104, -445, 47],
            lug + 15 * axis,
            lug,
        ],
        6.4,
        "Starter route",
        bands=False,
    )
    for i in range(3):
        part.pipe(
            HOSE,
            [
                p + [55 - 32 * i, 55, -24],
                # Turn inboard before descending past the return of the
                # passenger-side wheel liner. Keep both terminal stations.
                [-481 - 25 * i, -151, 420 - 2 * i],
                [-482 - 20 * i, -135, 369 - 13 * i],
                [-450 - 18 * i, -97, 346 - 23 * i],
                [-401 - 11 * i, -23, 374 - 31 * i],
                [-361, 103, 417 - 28 * i],
                [-339, 187, 427 - 20 * i],
            ],
            8.6 - i,
            24,
            8,
            label="Loom branch",
        )


def filler(part, q, shade, icon):
    part.turn(RESIN, q, Z, [(-43, 22), (-3, 21), (1, 25), (5, 25), (7, 23)], label="Neck")
    part.turn(shade, q, Z, [(3, 27), (5, 30), (14, 30), (17, 28)], label="Cap")
    part.block(shade, q + [0, -29, 11], [23, 16, 7], 3, 1, "Cap tab")
    for i in range(34):
        t = i * 2 * np.pi / 34
        part.turn(
            shade, q + [30 * np.cos(t), 30 * np.sin(t), 0], Z, [(6, 0.87), (14, 0.87)], 10, label="Cap grip"
        )
    f = face_at(q + 17.38 * Z, -X, -Y)
    if icon:
        f.stroke(
            "Windshield",
            "gpIvory",
            [(-16, 2), (-9, 5), (0, 6), (9, 5), (16, 2), (11, -10), (0, -8), (-11, -10), (-16, 2)],
            0,
            1.3,
        )
        for s in (-1, 1):
            f.stroke(
                "Spray", "gpIvory", [(0, -7), (s * 2, 4), (s * 4, 10), (s * 9, 13), (s * 15, 11)], 0, 1.4
            )
    else:
        f.print("COOLANT", 0, 3, 0, 5.6, 0.84, "gpIvory")
        f.print("ONLY", 0, -5, 0, 5.6, 0.84, "gpIvory")
    part.panel(f)


def washer(part):
    p = np.array([-528.0, -608.0, 315.0])
    part.loft(
        "gpWhite",
        [
            (-47, -564, -622, 48, 30),
            (-23, -566, -619, 68, 38),
            (53, -562, -631, 74, 43),
            (206, -559, -625, 86, 38),
            (262, -550, -609, 71, 28),
            (280, -528, -608, 28, 24),
        ],
        power=4.5,
        label="Washer bottle",
    )
    filler(part, p, "gpBlue", True)
    part.turn(PLASTIC, (-475, -615, 2), Z, [(-23, 9), (-13, 15), (41, 15), (43, 12)], label="Pump")
    part.pipe(
        HOSE,
        [
            [-475, -615, -3],
            [-470, -624, 98],
            [-501, -638, 261],
            [-601, -623, 302],
            [-671, -480, 344],
            [-660, -353, 395],
            [-648, -169, 452],
            [-654, -72, 497],
            [-693, 136, 518],
            [-691, 247, 537],
            [-690, 292, 548],
        ],
        3.4,
        16,
        11,
        label="Washer hose",
    )


def recovery(part):
    part.loft(
        RESIN,
        [
            (66, 532, -612, 65, 30),
            (78, 524, -615, 82, 34),
            (168, 528, -619, 87, 39),
            (253, 525, -616, 73, 37),
            (284, 546, -615, 67, 32),
            (307, 555, -605, 26, 25),
        ],
        power=4,
        label="Recovery bottle",
    )
    filler(part, np.array([555.0, -605.0, 343.0]), PLASTIC, False)
    part.pipe(
        HOSE,
        [
            [554, -629, 311],
            [521, -646, 309],
            [445, -645, 295],
            [308, -643, 295],
            [26, -643, 295],
            [-301, -643, 295],
            FILL + [24, -10, 3],
        ],
        4.6,
        16,
        10,
        label="Recovery line",
    )
    for z in [151, 209]:
        part.block("gpWhite", [529, -578, z], [61, 3, 2], 0.92, 0.42, "Level mark")


def brakes(part, master):
    p = np.array([279.0, 201.0, 350.0])
    # Two replacement listings give the same diaphragm. Do not infer a
    # pushrod length, pedal geometry or bore from the family relationship.
    r = 12.102 * 25.4 / 2
    part.turn(
        PLATE,
        p,
        -Y,
        [
            (0, 97),
            (3, 123),
            (11, 144),
            (21, r + 3),
            (34, r + 4),
            (36, r + 7),
            (41, r + 7),
            (45, r + 4),
            (78, r + 3),
            (82, r + 7),
            (87, r + 7),
            (97, r + 1),
            (103, 135),
            (107, 119),
            (112, 73),
            (124, 51),
            (125, 46),
        ],
        132,
        label="Vacuum servo",
    )
    for d in (37, 84):
        part.torus(PLASTIC, p - Y * d, Y, r + 6, 2.5, 132, label="Booster seam")
    part.turn(PLATE, p, Y, [(0, 74), (8, 73), (11, 53)], 96, label="Dash support")
    ((fitting, axis, _),) = revolved_ends(master, "boostSource", "SC • booster fitting")
    port = p + [-79, -109, 75]
    part.turn(HOSE, port, -Y, [(-7, 18), (6, 17), (8, 14)], label="Grommet")
    part.turn(PLASTIC, port, -Y, [(4, 10), (11, 14), (22, 12), (30, 7)], label="Check valve")
    # The shared vacuum take-off is very close to the M90 surface.
    # Show a small rising coupling before the flexible run under the cover.
    rise = fitting + axis * 13 + 10 * Z
    # Sweep parallel cross sections normal to the outlet plane.
    # Establish the actual opening before offsetting the flexible tube.
    u, v, _ = along(axis)
    theta = np.arange(64) * np.pi / 32
    ring = np.cos(theta)[:, None] * u + np.sin(theta)[:, None] * v
    t = np.linspace(0, 1, 22)[:, None]
    flare = t * t * (3 - 2 * t)
    at = fitting + t * 13 * axis + flare * 10 * Z
    part.patch(PLASTIC, at[:, None] + (4.7 + 3.1 * flare)[:, None] * ring, ring=True, label="Vacuum coupling")
    hose(
        part,
        [
            rise,
            rise + 7 * axis,
            [82, -180, 502],
            [104, -153, 501],
            [133, -116, 496],
            [158, -76, 484],
            [172, -14, 456],
            [178, 33, 433],
            port - 30 * Y,
        ],
        7.8,
        "Brake vacuum",
    )
    base = p - 121 * Y
    part.turn(
        ALLOY,
        base,
        -Y,
        [(-2, 40), (8, 42), (21, 30), (30, 24), (115, 25), (148, 22), (161, 21)],
        label="Cylinder envelope",
    )
    part.block(ALLOY, base - 6 * Y, [121, 17, 56], 15, 4, "Cylinder flange")
    for s in (-1, 1):
        pedestal(part, base + [s * 50, -17, 0], -Y)
    for d in (51, 115):
        q = base - Y * d
        part.turn(ALLOY, q, Z, [(11, 19), (37, 18)], 48, label="Reservoir seat")
        part.turn(HOSE, q, Z, [(36, 19), (47, 17)], 48, label="Grommet")
    a, b, z = base - Y * 83
    part.loft(
        RESIN,
        [
            (z + 40, a, b, 28, 56),
            (z + 54, a, b, 41, 75),
            (z + 81, a, b, 43, 77),
            (z + 89, a, b, 43, 78),
            (z + 97, a, b, 41, 75),
            (z + 109, a, b - 15, 31, 46),
        ],
        power=4,
        label="19209212 reservoir",
    )
    part.block("gpWhite", [a, b, z + 84], [90, 159, 5], 2, 0.95, "Reservoir joint")
    cap = np.array([a, b - 18, z + 111])
    part.turn(PLASTIC, cap, Z, [(-7, 23), (2, 30), (15, 30), (18, 27)], label="18029896 cap")
    f = face_at(cap + 18.26 * Z, -X, -Y)
    f.print("DOT 3", 0, 0, 0, 8, 1, "gpIvory")
    part.panel(f)
    part.block(DARK, [a + 41, b + 12, z + 57], [24, 18, 16], 3, 1, "Level switch")
    part.block(ALLOY, [a + 56, b, z - 24], [81, 153, 69], 7, 3, "ABS modulator")
    for d in (-46, 0, 46):
        q = np.array([a + 61, b + d, z - 17])
        part.turn(PLATE, q, -Z, [(26, 21), (81, 21), (88, 15)], 48, label="ABS motor envelope")
        part.turn(PLASTIC, q, Z, [(24, 15), (43, 14), (48, 11)], 48, label="Solenoid")
    part.block(PLASTIC, [a + 62, b, z - 118], [68, 151, 31], 9, 3, "Motor cover")
    from .fuel import SIZES, caliper_union, continuous

    for i, s in enumerate((1, -1)):
        hose(
            part,
            [
                *continuous(3 + i),
                [311 + 14 * i, 449, -87],
                [350 + 12 * i, 344, 54 + 17 * i],
                [358 + 14 * i, 276, 156],
                [389 + 10 * i, 169, 169],
                [419 + 11 * i, 104, 194],
                [431 + 10 * i, 52, 259],
                [421, 16 + i * 26, 302],
                [a + 96.5, b + i * 26, z - 24],
            ],
            SIZES[3 + i],
            "Brake circuit envelope",
            "gpTerne",
            False,
        )
        bend = [
            [a + 96.5, b - 46 + i * 18, z - 27],
            [417, -44 + i * 19, 281],
            [449 - 36 * i, 42, 221 - i * 12],
        ]
        if s < 0:
            bend += [
                [380, 144, 148],
                [302, 203, 160],
                [218, 218, 148],
                [105, 220, 134],
                [39, 251, 147],
                [-252, 246, 173],
                [-432, 161, 194],
            ]
        hose(part, [*bend, [s * 459, 112, 194], caliper_union(s)], 2.38, "Front pipe route", "gpTerne", False)


def steering(part, master):
    pinion = unit([68, 140, 238])
    normal = unit(-X + pinion * pinion[0])
    for i, (key, label) in enumerate(
        [("psPressure", "Steering pump • pressure port"), ("psTank", "Steering • return neck")]
    ):
        start, axis = outlet(master, key, label)
        point = np.array([242, 165, 7]) + pinion * (66 + 36 * i)
        union = point + normal * (38.5 if not i else 25.5)
        end = union + 17 * normal
        q = [-176, 222 + i * 19, 87 + 24 * i]
        if i:
            route = [start, start + 17 * axis, [-288, 94, 212], [-309, 144, 169], [-261, 210, 123]]
        else:
            # Clear the even cylinder head with the rigid start of the
            # pressure tube. The larger flexible section starts below it.
            joint = np.array([-235.0, -5.0, 145.0])
            hose(
                part,
                [start, start + 7 * axis, [-231, -44, 190], [-232, -37, 165], joint],
                4.75,
                "Steering tube",
                ALLOY,
                False,
            )
            route = [joint, [-247, 29, 142], [-288, 95, 125], [-271, 172, 92]]
        hose(part, [*route, q], 7.6, "Power steering line")
        hose(
            part,
            [
                q,
                [-95, 230 + i * 17, 80 + 24 * i],
                [0, 252 + i * 18, 77 + 24 * i],
                [108, 237 + i * 17, 84 + 24 * i],
                end + 39 * normal,
                end,
            ],
            5.6,
            "Rack line",
            "gpTerne",
            False,
        )
        part.turn(
            "gpZinc", union, normal, [(0, 9), (7, 9), (8, 11), (16, 11), (17, 8)], 6, label="Steering union"
        )


def fuel(part, master):
    from .fuel import SIZES, continuous

    for i, (pin, shade) in enumerate(
        [("supplyL67Rail", "gpFeed"), ("returnL67Rail", "gpBlue"), ("psCanL67", PLASTIC)]
    ):
        dest, axis = outlet(master, pin, "L67 • rail • ferrule" if i < 2 else "L67 • EVAP purge switch inlet")
        branch = np.array([79.0 + i * 16, 157.0, 289.0 + 17 * i])
        hose(
            part,
            [
                *continuous(i),
                [258 + i * 14, 459, -98],
                [190 + i * 14, 317, 27],
                [148 + i * 15, 235, 135],
                [97 + i * 14, 185, 216],
                branch,
            ],
            SIZES[i],
            "Pipe at bulkhead",
            "gpTerne",
            False,
        )
        part.turn(shade, branch, Z, [(-13, 7), (-4, 9), (5, 9), (19, 7)], 32, label="Coupling")
        route = [
            branch,
            [81 + 14 * i, 121, 365 + 14 * i],
            [71 + 18 * i, 83, 403 + 11 * i],
            [45 + i * 20, 29, 425 + 10 * i],
        ]
        if i == 2:
            route.extend([[78, -21, 450], [72, -44, 465]])
        hose(part, [*route, dest + 16 * axis, dest], 6.8 - i * 0.65, "Supply, return and EVAP")


def controls(part, master):
    # Tower-side placement follows an adjacent-year routing reference.
    p = np.array([493.0, -160.0, 438.0])
    part.block(PLATE, p, [109, 87, 72], 10, 3, "Cruise unit")
    part.turn(PLASTIC, p, -X, [(33, 41), (63, 39), (66, 35)], label="Cable spool")
    part.block(DARK, p + [14, -47, 8], [54, 27, 22], 4, 2, "Control plug")
    part.block(PLATE, p + [0, 52, -14], [73, 26, 39], 4, 2, "Cruise support")
    # Keep the two separate cam tracks. Tangent points are inferred
    # from the donor envelopes, not measured Bowden cable lengths.
    cams = revolved_ends(master, "throttleL67", "Throttle • cable cam")
    for i, (end, axis, r) in enumerate(cams):
        start = end - axis * 2 + (r + 1.85) * Z
        short = [start, start + [13, -3, 2], start + [35, -8, 5]]
        if not i:
            route = [[314, -195, 466], [374, -174, 458], p - 90 * X + 23 * Z, p - 63 * X + 23 * Z]
        else:
            route = [
                [280, -173, 468],
                [321, -98, 486],
                [348, 10, 499],
                [365, 98, 501],
                [369, 172, 514],
                [365, 210, 509],
            ]
        part.pipe(
            PLASTIC,
            [*short, *route],
            [1.75, 1.75, 2.2] + [4.25] * len(route),
            24,
            5,
            label="Throttle Bowden cable",
        )


def conditioning(part, master):
    # GM 1132766, 10406565, 19169411. The accumulator hose clip is
    # listed at the LEFT tower. Position below the air cleaner inferred.
    # Use the 89 x 203 mm 0233214 body. Bands are separate features.
    p = np.array([542.0, -409.0, -7.0])
    part.turn(
        ALLOY,
        p,
        Z,
        [(-101.5, 17), (-95, 35), (-85, 43), (-72, 44.5), (73, 44.5), (85, 41), (94, 30), (101.5, 22)],
        96,
        label="Accumulator envelope",
    )
    for h in [-18, 56]:
        part.turn(
            PLATE,
            p + h * Z,
            Z,
            [(-8, 44.5), (-8, 46.5), (8, 46.5), (8, 44.5)],
            72,
            closed=True,
            label="Can strap",
        )
    # Both pipes leave the head to the inboard side and clear the
    # controller compartment. Elevations and elbow radii are estimates.
    left = p + [-22, -17, 89]
    right = p + [-22, 17, 89]
    for a in (left, right):
        part.turn(ALLOY, a, -X, [(-9, 11), (3, 11), (4, 13), (19, 13), (20, 11)], 6, label="Suction fitting")
    taps = revolved_ends(master, "ac", "V5 air conditioning • fittings")
    # Use the larger manifold opening for return. Connection assignments
    # and the left condenser header elevations are still provisional.
    (dis, da, _), (suc, sa, _) = sorted(taps, key=lambda tap: tap[2])
    hose(
        part,
        [
            suc,
            suc + 17 * sa,
            [-107, -537, 55],
            [-58, -553, 26],
            [111, -564, 24],
            [267, -553, 53],
            [332, -506, 74],
            [412, -439, 87],
            left - 47 * X,
            left - 20 * X,
        ],
        11.1,
        "Suction return",
    )
    hose(
        part,
        [
            dis,
            dis + 17 * da,
            [-105, -485, 58],
            [-39, -495, 29],
            [102, -497, 26],
            [226, -508, 11],
            [321, -519, 12],
            [411, -547, 26],
            [481, -583, 20],
            [514, -642, 39],
            [517, -706, 57],
            [494, -754, 96],
            [441, -758, 165],
            [414, -735, 194],
            [379.5, -735, 194],
        ],
        8.8,
        "Discharge route",
        bands=False,
    )
    hose(
        part,
        [
            right - 20 * X,
            right - 41 * X,
            [429, -321, 95],
            [420, -184, 118],
            [427, -71, 147],
            [431, 58, 136],
            [454, 130, 139],
            [426, 188, 158],
            [381, 219, 207],
            [321, 224, 220],
            [249, 236, 205],
            [153, 257, 187],
            [78, 243, 194],
            [8, 219, 218],
            [-31, 208, 273],
            [-57, 188, 350],
            [-126, 183, 379],
            [-194, 189, 355],
            [-210, 212, 311],
        ],
        9.4,
        "Evaporator outlet",
        ALLOY,
    )
    hose(
        part,
        [
            [379.5, -735, -20],
            [417, -735, -20],
            [498, -749, -32],
            [524, -691, -28],
            [493, -602, -23],
            [426, -529, 8],
            [393, -403, 57],
            [403, -274, 80],
            [415, -122, 106],
            [420, 62, 121],
            [387, 170, 117],
            [355, 215, 153],
            [295, 225, 199],
            [237, 250, 183],
            [144, 273, 181],
            [61, 260, 184],
            [5, 239, 236],
            [-14, 208, 337],
            [-69, 182, 398],
            [-176, 171, 386],
            [-232, 191, 326],
            [-243, 215, 292],
        ],
        5.2,
        "Liquid line",
        ALLOY,
        False,
    )


def build(studio, master):
    support(
        studio.part(
            "support",
            "Tie bar, aprons and corner braces",
            "structure",
            "Form, headlamp openings, upper bar and fastener envelopes estimated from photographs.",
            (0, -476, 324),
            "roadTest",
            "mounts",
            "manualBay",
        )
    )
    intake(
        studio.part(
            "cleaner",
            "L67 air cleaner and PCM",
            "air",
            "25165724 with two 25166724 clips. Housing and lower controller cavity inferred.",
            (393, -227, 261),
            "cleaner",
            "manualBay",
            "pcm",
        )
    )
    element(
        studio.part(
            "filterInsert",
            "A1208C air filter",
            "air",
            "Replacement panel dimensions and gasket. Pleat count and installed pose estimated.",
            (198, -272, 316),
            "manualBay",
            "filter",
        )
    )
    duct(
        studio.part(
            "inlet",
            "Inlet duct and air temperature sensor",
            "air",
            "25165727 meets the shared throttle body. Bellows and sensor seating inferred.",
            (166, -92, 362),
            "cleaner",
            "series",
            "roadTest",
        ),
        master,
    )
    battery(
        studio.part(
            "battery",
            "Side-terminal battery",
            "bayPower",
            "Group 78 reference size. Terminal positions, clamp and cable paths illustrative.",
            (-347, -244, 384),
            "battery",
            "manualBay",
        )
    )
    relays(
        studio.part(
            "relayCenter",
            "Electrical center and remote post",
            "bayPower",
            "Upper fuse cover and remote terminal. Partial conductor paths, no circuits.",
            (-428, 14, 339),
            "roadTest",
            "manualBay",
            "series",
        ),
        master,
    )
    washer(
        studio.part(
            "washer",
            "Washer reservoir",
            "service",
            "Passenger-side filler. Hidden bottle, pump and hose shapes estimated.",
            (-299, -361, 246),
            "manualBay",
            "roadTest",
        )
    )
    recovery(
        studio.part(
            "recovery",
            "Coolant recovery bottle",
            "service",
            "Driver side ahead of air cleaner. Cast volume and clearance to brace unknown.",
            (218, -371, 206),
            "manualBay",
            "recovery",
        )
    )
    brakes(
        studio.part(
            "brakeUnit",
            "Brake booster, cylinder and ABS unit",
            "service",
            "Dual diaphragm reference. Two pushrod lengths, no selection. Three-motor envelope.",
            (177, 118, 467),
            "booster",
            "hydraulics",
            "abs",
            "manualBay",
        ),
        master,
    )
    steering(
        studio.part(
            "hydraulic",
            "Steering pressure and return",
            "plumbing",
            "Shared pump ports. Tube ends, flex lengths and valve order schematic.",
            (-48, 204, -188),
            "series",
            "ps",
        ),
        master,
    )
    fuel(
        studio.part(
            "feed",
            "Bulkhead fuel and vapor routes",
            "plumbing",
            "Left rail to the shared rail and purge valve. Paths and unions schematic.",
            (232, 215, 261),
            "lines",
            "series",
            "se2001",
        ),
        master,
    )
    conditioning(
        studio.part(
            "aircon",
            "Accumulator and A/C routes",
            "plumbing",
            "1132766 reference. Compressor seats from donor. Pipe placement, flow assignment and clips estimated.",
            (328, -122, 298),
            "ac",
            "roadTest",
        ),
        master,
    )
    controls(
        studio.part(
            "cruise",
            "Cruise module and throttle cables",
            "service",
            "Throttle cam points taken from the shared L67. Cable routing and travel unmeasured.",
            (337, 214, 325),
            "roadTest",
            "manualBay",
            "series",
        ),
        master,
    )
