"""Supercharged W cooling package, independent of the shared engine model.

Use the replacement radiator core envelope and the existing engine ports.
Tank sides, hose ends, heat exchanger rows and fan shapes are estimates.
"""

import numpy as np

from cabin.riviera97.surfaces import circle, rounded

from ..mesh import unit
from .craft import OCCUPANTS, X, Y, Z, face_at

RADIATOR = np.array([30.5, 1.0, 15 + 5 / 16]) * 25.4
CONDENSER = np.array([723.0, 19.0, 362.0])
AT = np.array([0.0, -688.0, 87.0])
PLASTIC = "gpPoly"
HOSE = "gpHose"
ALLOY = "gpAluminum"
RING = "gpMachined"


def revolved_ends(master, part, label):
    """Read the final face of each named, lathed source feature.

    The donor stores a whole axial profile at each angular station.
    The steering union uses six angular stations for its hexagon.
    A design port can be *inside* that profile. Use the source face
    topology to recover the actual axis and the furthest station.
    """
    from .power import TRANSLATION

    found = []
    for _, _, _, item, xyz, face, _ in master.pieces({part}):
        if item["name"] != label:
            continue
        count = int(face[0, 1])
        if (
            count < 3
            or len(xyz) % count
            or (len(xyz) // count not in {6} and len(xyz) // count < 12)
            or list(face[0]) != [0, count, count + 1, 1]
        ):
            raise ValueError(f"Unexpected donor surface at {label}")
        rings = xyz[:, (0, 2, 1)].reshape(-1, count, 3) * [1, -1, 1] + TRANSLATION
        centres = rings.mean(0)
        distance = centres - centres[0]
        axis = unit(distance[np.linalg.norm(distance, axis=1).argmax()])
        along = distance @ axis
        if np.max(np.abs(distance - along[:, None] * axis)) > 0.002:
            raise ValueError(f"Not coaxial at {label}")
        r = np.linalg.norm(rings - centres, axis=-1)
        edges = np.linalg.norm(rings - np.roll(rings, 1, axis=0), axis=-1)
        if max(np.max(np.ptp(r, axis=0)), np.max(np.ptp(edges, axis=0))) > 0.002:
            raise ValueError(f"Irregular profile at {label}")
        # Upstream float32 conversions can leave a nominal end ring
        # slightly non-planar. Use its outer supporting plane so an
        # adjoining sleeve does not cut through the individual facets.
        face_centre = centres[along.argmax()]
        runout = np.max((rings - face_centre) @ axis)
        found.append((face_centre + axis * runout, axis, float(np.max(r))))
    if not found:
        raise ValueError(f"Missing donor connection at {label}")
    return found


def outlet(master, key, label):
    """Match the nearest physical end to the published donor port."""
    point = master.port(key)
    choices = revolved_ends(master, master.model["ports"][key]["part"], label)
    end, axis, _ = min(choices, key=lambda q: np.linalg.norm(q[0] - point))
    if np.linalg.norm(point - end) > 45:
        raise ValueError(f"{key} has no adjacent outlet")
    return end, axis


# The core dimensions, left high inlet and right low outlet follow
# 1890 replacement references. Individual elevations and the cooler
# union pitch are estimates. Keep all ends in the end tank datum.
TANK_X = RADIATOR[0] / 2 + 25
WATER = ((1, 148), (-1, -136))
ATF = (-146, 79)
HOSE_END = AT + 53 * Y
FILL = np.array([-385.0, -618.0, 302.0])


def hose(piece, points, radius, label, material=HOSE, bands=True):
    """Sweep a tube including its endpoint normals and each authored knot.

    Keep the first and last sections orthogonal to the necks. A natural
    spline would tip a clamped end into the adjacent face.
    """
    from scipy.interpolate import CubicSpline

    from .craft import arc, oval, path_frame

    p = np.array(points, dtype=float)
    d = arc(p)
    axes = unit(np.array([p[1] - p[0], p[-1] - p[-2]]))
    curve = CubicSpline(d, p, axis=0, bc_type=((1, axes[0]), (1, axes[1])))
    samples = [
        np.linspace(i, j, int((j - i) / 5) + 3, endpoint=False) for i, j in zip(d[:-1], d[1:], strict=True)
    ]
    t = np.concatenate([*samples, d[-1:]])
    center, tangent = curve(t), curve(t, 1)
    u, v = path_frame(center, tangent)
    x, y = oval(40).T
    rows = center[:, None] + radius * (x[:, None] * u[:, None] + y[:, None] * v[:, None])
    # A nominal visual wall leaves the passage open on isolation.
    bore = center[:, None] + (rows - center[:, None]) * (1 - min(0.20, 3.0 / radius))
    piece.patch(material, rows, ring=True, label=label)
    piece.patch(material, bore, ring=True, flip=True, label=label, light=161)
    for a, b in ((bore[0], rows[0]), (rows[-1], bore[-1])):
        piece.patch(material, [a, b], ring=True, label=label)
    if bands:
        for a, axis in ((p[0], axes[0]), (p[-1], -axes[-1])):
            w = min(radius * 0.34, 6)
            q = a + axis * min(11.0, 1.1 * radius)
            piece.turn(
                "gpZinc", q, axis, [(-w, radius + 0.7), (w, radius + 0.7)], 48, caps=False, label="Band"
            )
            piece.torus("gpSteel", q + w * axis, axis, radius + 1.1, 0.78, 48, 12, label="Band edge")


def core(piece, position, size, count, tint):
    """Alternating louver plates and individual tubes at the author pitch."""
    width, depth, high = size
    pitch = high / count
    for i in range(count):
        z = (i + 0.5) * pitch - high / 2
        piece.block(tint, position + z * Z, [width, depth, 2.4], 0.9, 0.41, "Flat tube")
    xs = np.linspace(-width / 2, width / 2, 405)
    shift = (np.arange(len(xs)) % 2 - 0.5) * (pitch - 2.1)
    for i in range(count - 1):
        edge = position + np.stack((xs, np.zeros_like(xs), shift + (i + 1) * pitch - high / 2), axis=-1)
        piece.patch(
            tint, [edge - (depth / 2 - 1) * Y, edge + (depth / 2 - 1) * Y], label="Corrugated fins", light=153
        )
    for sign in (-1, 1):
        piece.block(
            tint, position + Z * sign * (high / 2 - 1.5), [width, depth, 3], 1.2, 0.5, "Upper and lower rail"
        )


def radiator(piece):
    core(piece, AT, RADIATOR, 45, "gpSteel")
    for side in (-1, 1):
        x = side * RADIATOR[0] / 2
        p = AT + X * x
        piece.block(ALLOY, p + 5 * side * X, [10, 48, 405], 4.6, 2.4, "Header plate")
        axis = AT + X * (x + 25 * side)
        w, y, z = axis
        piece.loft(
            PLASTIC,
            [
                (z + h, w, y, a, b)
                for h, a, b in [
                    (-201, 9, 14),
                    (-197, 15, 24),
                    (-182, 20, 27),
                    (-120, 23, 30),
                    (113, 23, 30),
                    (172, 20, 26),
                    (195, 15, 23),
                    (203, 12, 17),
                ]
            ],
            power=3.6,
            count=56,
            per_span=4,
            label="End tank",
        )
        for d in np.linspace(-178, 178, 32):
            piece.block("gpTerne", p + 8 * side * X + d * Z, [13, 51, 5], 1.6, 0.69, "Retaining tab")
        for d in np.linspace(-132, 132, 14):
            piece.block(PLASTIC, axis + d * Z, [48, 62, 3.4], 1.4, 0.8, "Header stiffener")
        for d in (-208, 205):
            piece.turn(
                "gpRubber",
                axis + d * Z,
                Z,
                [(-11, 17), (-9, 19), (8, 19), (14, 16)],
                label="Radiator isolator",
            )
        if side > 0:
            for h in ATF:
                piece.turn(
                    "gpBrass", axis + Z * h, Y, [(28, 13), (36, 13), (38, 9)], 6, label="Oil cooler union"
                )
        _, dz = WATER[0 if side > 0 else 1]
        piece.turn(
            PLASTIC,
            axis + dz * Z,
            Y,
            [(18, 19), (30, 17), (32, 16.65), (47, 16.65), (49, 17.5), (52, 17.5), (53, 16.65)],
            64,
            caps=False,
            label="Inlet" if side > 0 else "Outlet",
        )

    neck = FILL
    piece.pipe(
        PLASTIC,
        [[-411, -681, 257], [-408, -656, 270], [-390, -624, 284], neck],
        18,
        48,
        5,
        caps=False,
        label="Fill elbow",
    )
    piece.turn(PLASTIC, neck, Z, [(-11, 21), (4, 25), (22, 21), (31, 25)], label="Fill neck")
    piece.turn(RING, neck, Z, [(29, 27), (32, 28), (42, 28), (45, 25)], label="Radiator cap")
    piece.block(RING, neck + 39 * Z, [76, 21, 11], 4, 2, "Cap wings")
    piece.turn("gpDeep", neck, Z, [(45, 21), (46, 21)], label="Cap decal")
    f = face_at(neck + Z * 46.15, -X, -Y)
    f.print("CAUTION", 0, 2, 0, 4.1, 0.76, "gpAmber")
    f.stroke("Warning", "gpAmber", [(-11, -3), (11, -3)], 0, 1)
    piece.panel(f)


def blades(piece, hand):
    center = np.array([hand * 192.0, -642.0, 93.0])
    f = face_at(center - 21 * Y)
    outer = rounded(0, 0, 382, 385, 31)
    inner = circle(0, 0, 174, 152)
    f.flat("Fan surround", PLASTIC, outer, 2, [inner])
    f.flat("Fan surround", PLASTIC, outer, -2, [inner], reverse=True)
    f.loft("Rear lip", PLASTIC, [(-2, outer), (2, outer)])
    piece.panel(f)
    piece.turn(
        PLASTIC,
        center,
        Y,
        [(-23, 174), (-21, 180), (-12, 177), (14, 176), (20, 173), (18, 171), (-11, 172), (-19, 174)],
        144,
        closed=True,
        label="Shroud",
    )
    piece.turn(
        "gpNylon", center, Y, [(-16, 41), (-14, 52), (-9, 57), (11, 57), (12, 54)], label="Impeller hub"
    )
    piece.turn("gpSteel", center, Y, [(12, 38), (18, 43), (29, 43), (33, 38), (37, 21)], label="Motor")
    for i in range(5):
        t = (2 * i + 0.28) * np.pi / 5
        uv = np.cos(t) * X + np.sin(t) * Z
        piece.pipe(
            PLASTIC,
            [center + uv * 43 + 19 * Y, center + uv * 88 + 27 * Y, center + uv * 177 + 18 * Y],
            [7, 6, 8],
            20,
            9,
            label="Motor support",
        )
    # Estimated handed sweep and blade count. Opposed fans have individual brackets.
    wing, radius = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(53, 166, 34))
    w = (radius - 53) / 113
    for i in range(7):
        theta = 2 * np.pi * i / 7 + hand * (0.27 * w**1.5 + wing * (0.355 - 0.167 * w))
        y = 11.9 * wing - 3.4 * (1 - wing**2)
        q = np.stack([radius * np.cos(theta), y, radius * np.sin(theta)], axis=-1) + center
        piece.patch("gpNylon", q, Y, label="Blade face")
        piece.patch(PLASTIC, q - Y * 1.8, -Y, label="Blade back")
        for edge in (q[0], q[-1], q[:, 0], q[:, -1]):
            piece.patch(PLASTIC, [edge, edge - Y * 1.8], label="Blade edge")
    piece.pipe(
        HOSE,
        [
            center + 34 * Y,
            center + [hand * 48, 35, 58],
            center + [hand * 113, 35, 113],
            center + [hand * 163, 37, 143],
        ],
        5,
        20,
        7,
        label="Motor lead",
    )


def condenser(piece):
    at = AT - Y * 47 + Z * 3
    core(piece, at, CONDENSER, 40, "gpEcoat")
    for hand in (-1, 1):
        p = at + hand * X * (CONDENSER[0] / 2 + 7)
        piece.turn(ALLOY, p, Z, [(-188, 9), (-186, 11), (187, 11), (188, 8)], label="Condenser tank")
        for z in (-142, 142):
            piece.block(ALLOY, p + z * Z + hand * 12 * X, [35, 21, 24], 4, 2, "Clip")


def hoses(part, master):
    # Match the actual, oblique ends of the necks to the two tanks.
    for (key, label, path, r, name), (hand, dz) in zip(
        [
            (
                "hotLineBlock",
                "12594580 • water outlet • hose neck",
                [[279, -431, 350], [330, -514, 319], [378, -556, 293], [411, -590, 251]],
                19.8,
                "Upper hose",
            ),
            (
                "coldLineBlock",
                "Water pump • return neck",
                [
                    [-294, -507, 191],
                    [-298, -549, 176],
                    [-321, -580, 154],
                    [-369, -596, 105],
                    [-414, -585, 39],
                    [-423, -583, -3],
                    [-416, -593, -33],
                ],
                21.6,
                "Lower hose",
            ),
        ],
        WATER,
        strict=True,
    ):
        end = HOSE_END + hand * TANK_X * X + dz * Z
        start, axis = outlet(master, key, label)
        hose(part, [start, start + 24 * axis, *path, end + 17 * Y, end], r, name)

    for key, label, h, path in [
        (
            "heatInAdapter",
            "24504477 • adapter • stub",
            268,
            [
                [-308, 86, 332],
                [-247, 131, 343],
                [-177, 163, 334],
                [-142, 189, 309],
                [-99, 205, 276],
                [-85, 216, 268],
                [-83, 229, 268],
            ],
        ),
        (
            "heatOutAdapter",
            "24503269 • adapter • stub",
            222,
            [
                [-317, 70, 267],
                [-291, 109, 245],
                [-263, 158, 214],
                [-192, 202, 216],
                [-138, 218, 219],
                [-99, 228, 222],
                [-83, 250, 222],
            ],
        ),
    ]:
        start, axis = outlet(master, key, label)
        hose(part, [start, start + 28 * axis, *path, [-83, 266, h], [-83, 326, h]], 12.6, "Heater")

    for i, (key, rise, path) in enumerate(
        [
            (
                "feedATCase",
                ATF[0],
                [[277, -338, -137], [326, -383, -103], [349, -435, -63], [365, -485, -45]],
            ),
            ("returnATCase", ATF[1], [[259, -401, -82], [311, -426, -55], [356, -459, -16], [384, -494, 31]]),
        ]
    ):
        start, axis = outlet(master, key, "ATF • compression sockets")
        # Show the tube beyond a separate compression sleeve. Do not
        # change the master socket's 18-sided seat to smooth its bore.
        part.turn(
            "gpBrass",
            start,
            axis,
            [(0, 7.1), (2, 7.1), (3, 6.6), (7, 5.6), (7, 4.7625), (0, 4.7625)],
            count=54,
            closed=True,
            label="Cooler ferrule envelope",
        )
        hose(
            part,
            [start + 7 * axis, start + 15 * axis, *path],
            4.7625,
            "Transmission cooler tube",
            "gpTerne",
            False,
        )
        end = AT + TANK_X * X + 38 * Y + rise * Z
        hose(
            part,
            [path[-1], [397 + 10 * i, -556, 87 + rise * 0.74], end + 50 * Y, end],
            8.4,
            "Transmission cooler flex",
        )


def build(studio, master):
    radiator(
        studio.part(
            "radiator",
            "Supercharged radiator",
            "cooling",
            "CR1890 replacement core 30½ × 15 5/16 × 1 in. Estimated headers, rows and cap.",
            (0, -318, 122),
            "cooler",
            "handbook",
        )
    )
    condenser(
        studio.part(
            "condenser",
            "A/C condenser",
            "cooling",
            "Location ahead of radiator. Height, width, thickness and brackets estimated.",
            (0, -441, 80),
            "ac",
        )
    )
    for hand, side, name in OCCUPANTS:
        blades(
            studio.part(
                "fan." + side,
                name + " cooling fan",
                "cooling",
                ("22137623" if hand > 0 else "22137624")
                + " bracket reference. Motor, blade count, sweep and attachment estimated.",
                (hand * 183, -193, 320),
                "fans",
            ),
            hand,
        )
    hoses(
        studio.part(
            "coolant",
            "Radiator, heater and cooler lines",
            "plumbing",
            "Routes use the shared L67 and MN7 start ports. Tube bends and clearances schematic.",
            (78, -172, 264),
            "series",
            "cooler",
            "roadTest",
        ),
        master,
    )
