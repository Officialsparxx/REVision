"""Shaped upper pad, projection window, knee bolster, and glove compartment.

Cross-car sections form a single instrument-panel top that rolls into the
center fascia. Hand-placed dimensions are within the visual study only.
"""

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from cabin.riviera97.surfaces import rounded

from .align import easing, span
from .craft import X, Y, Z, face_at
from .instruments import BLACK, BONE
from .occupant import STEER
from .stack import button, register


def carrier(piece):
    # x, front Y, aft Y, nose Z, crown Z, lower Z, lip Z.
    controls = np.array(
        [
            [-768, 544, 661, 492, 510, 373, 464],
            [-725, 475, 716, 502, 526, 345, 482],
            [-656, 402, 748, 513, 543, 333, 491],
            [-557, 354, 771, 521, 557, 335, 488],
            [-326, 328, 796, 526, 566, 330, 492],
            [-208, 320, 800, 531, 568, 329, 490],
            [-149, 318, 772, 532, 581, 328, 530],
            [-80, 315, 757, 533, 585, 321, 553],
            [85, 318, 725, 534, 588, 318, 553],
            [173, 322, 711, 532, 600, 317, 578],
            [280, 341, 708, 526, 604, 313, 579],
            [436, 352, 706, 523, 601, 308, 575],
            [562, 382, 691, 517, 590, 310, 567],
            [604, 404, 689, 514, 577, 320, 536],
            [655, 430, 698, 510, 551, 329, 467],
            [733, 485, 705, 503, 524, 346, 450],
            [768, 545, 666, 489, 506, 379, 456],
        ]
    )
    xs = np.unique(np.r_[np.linspace(-768, 768, 213), controls[:, 0]])
    front, back, z, top, lower, lip = PchipInterpolator(controls[:, 0], controls[:, 1:], axis=0)(xs).T
    # Parameterize each curved run over fixed landmarks to keep continuity.
    run = back - front
    section = np.stack(
        [
            [front, z - 19],
            [front + run * 0.04, z - 1],
            [front + run * 0.25, z + (top - z) * 0.38],
            [front + run * 0.55, top - 8],
            [back - run * 0.24, top],
            [back - run * 0.06, top - 6],
            [back + 5, lip],
            [back, (lip + lower) * 0.5],
            [back - run * 0.045, lower],
            [back - run * 0.37, lower - 11],
            [front + run * 0.14, lower + 9],
            [front - 2, lower + 40],
            [front, z - 19],
        ],
        axis=0,
    )
    t = np.linspace(0, 12, 108, endpoint=False)
    surf = CubicSpline(np.arange(13), section, bc_type="periodic")(t)
    ys, zs = surf.transpose(1, 2, 0)
    # Tuck the end caps behind the closed door trim. Recess the shelf
    # smoothly ahead of the cluster's back, preserving the demist edge.
    x_end = np.sign(xs) * (np.abs(xs) - 0.38 * np.maximum(0, np.abs(xs) - 673))
    u = np.clip((255 - abs(xs - STEER[0])) / 102, 0, 1)
    ys -= (u * u * (3 - 2 * u))[:, None] * np.clip((ys - 536) / 155, 0, 1) * 28
    # Model the pad behind the photographed receiver, three center vents,
    # passenger panel and two end outlets. Compress the run monotonically
    # instead of piling vertices up against the rear of a switch or module.
    targets = np.array(
        [
            [-748, 676],
            [-717, 697],
            [-621, 697],
            [-591, 714],
            [-255, 726],
            [-215, 692],
            [-196, 668],
            [-143, 648],
            [-40, 627],
            [66, 607],
            [144, 597],
            [181, 647],
            [233, 677],
            [480, 677],
            [576, 668],
            [621, 672],
            [699, 685],
            [736, 689],
        ]
    )
    limit = PchipInterpolator(*targets.T)(x_end)
    excess = np.maximum(0, ys.max(axis=1) - limit)
    ys -= excess[:, None] * np.maximum(0, (ys - front[:, None]) / (ys.max(axis=1) - front)[:, None])
    floor = 323 + 40 * span(x_end, -697, -612, -177, -131) + 29 * span(x_end, 115, 156, 644, 689)
    zs += np.maximum(0, floor - zs.min(axis=1))[:, None] * (1 - easing(zs, 318, 486))

    # Shallow landing under the HUD. Its housing stays removable as a
    # complete part and the reflector is no longer masked by the dash.
    x = np.broadcast_to(x_end[:, None], ys.shape)
    hu = span(x - STEER[0], -152, -122, 122, 152) * span(ys, 446, 478, 633, 665)
    datum = 584 + 0.114 * (ys - 553)
    zs += (datum - zs) * hu * easing(zs, 444, 553) * 0.97
    q = np.stack([x, ys, zs], axis=2)
    piece.skin("gpDash", q, label="Instrument pad")
    # A lower return behind the separate glove door and bolster. Follow
    # the pad sweep rather than running the trim across the pedal opening.
    side = np.linspace(-672, 672, 141)
    breadth = abs(side) / 672
    a = np.c_[side, 478 + 44 * breadth**4, 303 + 7 * breadth**3]
    b = a + np.array([0, -7, 13])
    c = a + np.array([0, -18, 68])
    d = c + np.array([0, -40, 11])
    piece.patch("gpVinyl", [a, b, c, d], Y, label="Lower dash return")
    # Open below the brow so that neither a cap nor the hood spans the gauges.
    brow = np.array(
        [
            [110, 680, 553, 32, 8],
            [119, 691, 603, 54, 11],
            [132, 698, 640, 64, 11],
            [158, 701, 664, 75, 12],
            [194, 701, 671, 79, 14],
            [367, 698, 680, 85, 16],
            [555, 699, 674, 80, 16],
            [595, 698, 667, 77, 12],
            [627, 692, 637, 71, 11],
            [642, 686, 586, 57, 10],
            [651, 676, 524, 41, 9],
        ]
    )
    piece.loft("gpDash", brow, X, Y, power=3.8, count=104, label="Instrument hood")
    for hand in (-1, 1):
        f = face_at((hand * 223, 403, 548), X, Y + 0.127 * Z)
        f.key("Demist register", "gpRubber", 0, 0, 374, 31, 15, -17, 1.3, 1.9)
        for y in (-7, 0, 7):
            for x in np.linspace(-156, 156, 7):
                f.key("Windshield outlet", BLACK, x, y, 48, 4.95, 2.28, 1.18, 1.53, 0.14)
        piece.panel(f)


def projection(piece):
    f = face_at((STEER[0], 553, 609), X, Y + 0.114 * Z)
    f.key("HUD pod", "gpVinyl", 0, 0, 233, 143, 34, -22, 11, 9)
    f.key("HUD return", BLACK, 0, -4, 206, 113, 22, 10, 11.5, 0.6)
    f.key("Reflector", "gpOptic", 0, -1, 178, 87, 12, 11.4, 12.65, 0.52)
    f.flat("Projection lens", "gpLens", rounded(0, -1, 181, 89, 14, 13), 13)
    piece.panel(f)
    h = face_at((182, 789, 360), -X + 0.026 * Y, Z - 0.15 * (Y + 0.026 * X))
    h.key("Switch carrier", "gpRubber", 0, 0, 77, 66, 9, -19, 5, 4)
    h.key("Adjustment dial", BLACK, -16, 5, 21, 32, 4, 5, 7)
    for v in np.arange(-6, 18, 3):
        h.key("Knurl", "gpVinyl", -16, v, 16, 1.55, 0.76, 7, 10, 0.6)
    h.print("DIM", -16, 26, 5.1, 3.7, 0.66, BONE)
    h.key("Raise and lower", "gpVinyl", 15, 5, 22, 32, 6, 5, 13, 3)
    for sign in (-1, 1):
        h.flat(
            "Adjustment",
            BONE,
            np.array([[0, 2.8], [-4.1, -2.2], [4.1, -2.2]]) * sign + [15, 5 + 8 * sign],
            13.12,
        )
    h.print("HEAD-UP DISPLAY", 0, -21, 5.16, 4.28, 0.65, BONE)
    piece.panel(h)


def underside(piece):
    for hand in (-1, 1):
        x0 = 408 * hand
        piece.loft(
            "gpVinyl",
            [
                # Toe recess under the bolster. The pedals and their
                # arms pass forward of the trim all the way to the bulkhead.
                (119, x0, 672 if hand > 0 else 578, 218, 26 if hand > 0 else 69),
                (147, hand * 429, 675 if hand > 0 else 592, 242, 41 if hand > 0 else 93),
                (204, hand * 443, 673 if hand > 0 else 627, 269, 65 if hand > 0 else 112),
                (295, hand * 447, 646, 271, 100),
                (317, hand * 447, 620, 265, 86),
            ],
            power=4.4,
            count=132,
            label="Lower panel",
        )
        # The side cheeks turn toward the recessed stack. Inboard
        # boundaries follow its yaw. The stamped brackets are unknown.
        left = hand > 0
        piece.loft(
            "gpVinyl",
            [
                (152, 157 if left else -191, 647, 39 if left else 39, 33),
                (186, 148 if left else -192, 668, 45 if left else 38, 45),
                (267, 146 if left else -193, 663, 43 if left else 33, 47),
                (308, 146 if left else -195, 655, 43 if left else 23, 69),
                (343, 149 if left else -207, 677, 41 if left else 22, 40),
            ],
            power=4.8,
            count=76,
            label="Lower fascia cheek",
        )
        vent = face_at((hand * 666, 740 if hand > 0 else 751, 442), -X - 0.095 * hand * Y, Z)
        register(vent, 84, 113, 10)
        piece.panel(vent)
    driver = face_at((393, 743, 233), -X, Z + 0.115 * Y)
    driver.key("Knee bolster", "gpVinyl", 0, 0, 475, 201, (33, 49, 44, 42), -115, 18, 16)
    driver.key("Column slot", BLACK, 2, 76, 134, 53, 18, 17, 20, 1.2)
    driver.key("Hood release", "gpWelt", -186, -71, 66, 36, 14, 17, 20, 0.82)
    driver.key("Hood handle", "gpRubber", -186, -68, 55, 19, 7, 20, 38, 3)
    driver.print("HOOD", -186, -68, 38.1, 4.1, 0.72, "gpSilverInk")
    piece.panel(driver)
    right = face_at((-416, 807, 258), -X + 0.058 * Y, Z - 0.03 * (Y + 0.058 * X))
    right.key("Glove box edge", "gpDeep", 0, 0, 468, 187, 30, -65, 1, 9)
    right.key("Glove box door", "gpVinyl", 0, 0, 457, 178, 29, -8, 22, 12)
    right.key("Latch recess", "gpWelt", 0, 43, 114, 41, 17, 21, 24, 1.2)
    right.key("Lifting finger", "gpRubber", 12, 47, 79, 25, 10, 23, 32, 2)
    right.cap("Lock barrel", "gpZinc", -37, 44, 9.7, 24, 29, 0.5)
    right.key("Lock slot", BLACK, -37, 44, 12, 1.8, 0.84, 29, 29.4, 0.18)
    piece.panel(right)
    airbag = face_at((-409, 789, 448), -X, Z - 0.20 * Y)
    airbag.key("Passenger module", "gpWelt", 0, 0, 400, 142, 42, -39, 16, 11)
    airbag.key("Cover", "gpDash", 0, 0, 393, 135, 38, 4, 21, 7)
    airbag.print("SRS", 154, -32, 21.3, 7, 0.79, "gpWelt")
    piece.panel(airbag)
    lamps = face_at((668, 748, 253))
    lamps.key("Lighting switch pack", "gpVinyl", 0, 0, 97, 101, 17, -61, 2, 5)
    lamps.cap("Headlamp dial", BLACK, 0, 9, 21, 2, 18, 3)
    lamps.offset(0, 9, 0, 38).key("Headlamp marker", BONE, 0, 12, 2, 9, 0.8, 18, 18.4)
    lamps.print("OFF", -24, 29, 2.5, 3.18, 0.6, BONE)
    for x, y in [(0, 38), (24, 29)]:
        lamps.stroke(
            "Lamp",
            BONE,
            [(x, y - 3), (x + 3, y - 3), (x + 4, y), (x + 3, y + 3), (x, y + 3), (x, y - 3)],
            2.4,
            0.63,
        )
        for h in (-2, 0, 2):
            lamps.stroke("Ray", BONE, [(x - 5, y + h), (x - 1, y + h)], 2.4, 0.63)
    lamps.key("Dimmer", BLACK, 0, -31, 68, 12, 5, 2, 6, 2)
    for x in range(-27, 28, 3):
        lamps.key("Dimmer ridge", "gpVinyl", x, -31, 1.66, 9, 0.73, 6, 8)
    lamps.key("Dimmer mark", BONE, 10, -31, 1.67, 8, 0.65, 8, 8.4)
    lamps.flat("Intensity", BONE, [(-27, -21), (26, -21), (26, -17)], 2.28)
    piece.panel(lamps)
    fog = face_at((676, 747, 531), -X, Z - 0.19 * Y)
    fog.key("Fog switch socket", BLACK, 0, 0, 60, 26, 12, -22, 2, 3)
    button(fog, 0, 0, 49, 19, "", 3, 2)
    fog.cap("Fog indicator", "gpDormant", 14, 0, 2.18, 6.23, 6.6)
    fog.stroke("Fog lens", BONE, [(0, -5), (6, -3), (7, 0), (6, 3), (0, 5), (0, -5)], 6.41, 0.85)
    for h in (-3, 0, 3):
        fog.stroke("Fog ray", BONE, [(-11, h - 2), (-2, h)], 6.41, 0.7)
    fog.stroke("Fog", BONE, [(-7, -6), (-5, -2), (-8, 1), (-6, 5)], 6.44, 0.8)
    piece.panel(fog)


def build(studio):
    dash = studio.part(
        "dash",
        "Upper pad and demist vents",
        "cockpit",
        "Sculpted to the photographed fascia. SE hard points are only a scale check.",
        (0, -90, 450),
        "roadTest",
        "handbook",
        "se2001",
    )
    carrier(dash)
    lower = studio.part(
        "knee",
        "Glove box and lower dash",
        "cockpit",
        "Closed doors, end outlets and driver controls. No airbag internals or safety model.",
        (0, 110, -310),
        "roadTest",
        "handbook",
    )
    underside(lower)
    projection(
        studio.part(
            "hud",
            "Head-up display and controls",
            "cockpit",
            "Housing and adjustment switch only. No projected image or optical alignment claim.",
            (120, -45, 480),
            "roadTest",
            "handbook",
        )
    )
