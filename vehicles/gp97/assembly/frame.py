"""Schematic W-car crossmembers, steering and connections to the floor.

The earlier packaged frame is useful for comparison but the rounded,
intersecting hub is not an installation source. See docs/grand-prix-assembly.md.
"""

import numpy as np
import shapely as sh

from cabin.riviera97.surfaces import circle, rounded

from ..datums import WB
from ..mesh import unit
from .craft import OCCUPANTS, X, Y, Z, face_at
from .fuel import SIZES, bundle, caliper_union, joint
from .pose import installed, origin, rotation
from .suspension import (
    ARM,
    BUSH,
    LOWER_LINK,
    LOWER_REAR,
    SHAFT,
    SILVER,
    TIE,
    TIE_SEAT,
    UPPER_REAR,
    bush,
    fastening,
    lug,
    pivot,
    xyz,
)


def apertures(part, center, size, holes, label, notch=None):
    """Return around real through openings, including their underside."""
    u, v, w = size
    f = face_at(center, X, Y)
    ring = rounded(0, 0, u, v, min(u * 0.15, v * 0.15, 28))
    if notch is not None:
        region = sh.Polygon(ring).difference(sh.Polygon(notch))
        ring = sh.get_coordinates(sh.orient_polygons(region).exterior)[:-1]
    bores = [circle(x, y, r, 48) for x, y, r in holes]
    if not all(sh.contains(sh.Polygon(ring), sh.Polygon(q)) for q in bores):
        raise ValueError("Aperture outside " + label)
    for h in (-0.5, 0.5):
        f.flat(label, ARM, ring, h * w, bores, reverse=h < 0)
    f.loft(label, ARM, [(-w / 2, ring), (w / 2, ring)])
    for q in bores:
        f.loft(label + " holes", ARM, [(-w / 2, q), (w / 2, q)], reverse=True)
    part.panel(f)


def front(part):
    apertures(
        part,
        [0, -539, -111],
        [1038, 122, 79],
        [
            (-361, 1, 7),
            (-166, 28, 18),
            (-122, -7, 23),
            (-71, -7, 6),
            (-12, -7, 18),
            (104, -7, 6),
            (211, -7, 22),
            (276, 25, 20),
            (344, 0, 6),
        ],
        "Forward crossmember",
    )
    for hand, _, _ in OCCUPANTS:
        # Side rail is kept clear of the oil sump and the transmission pan.
        x = hand * 423
        apertures(
            part,
            [x, -160, -115],
            [94, 719, 88],
            [
                (0, -304, 13),
                (0, -173, 12),
                (-hand * 31, -101, 9),
                (-hand * 31, -44, 8),
                (-hand * 31, 28, 8),
                (-hand * 31, 127, 8),
                (0, 213, 12),
                (0, 311, 14),
            ],
            "Side channel",
            notch=rounded(42 * hand, 11, 116, 290, 15),
        )
        # Leave the front bushing open. The rails pick it up above and below.
        for h in (-134, -52):
            apertures(part, [hand * 439, -228, h], [106, 106, 11], [(18 * hand, 0, 10)], "Arm seat")
        for sign in (-1, 1):
            intervals = [(-512, -304), (4, 36)] if sign == hand else [(-512, 192)]
            for first, last in intervals:
                part.block(ARM, [x + sign * 48, (first + last) / 2, -81], [15, last - first, 7], 3, 2, "Lip")
        part.loft(
            ARM,
            [
                (76, -x, -111, 43, 46),
                (137, -x, -109, 49, 46),
                (187, -hand * 415, -108, 56, 45),
                (225, -hand * 409, -111, 60, 42),
                (263, -hand * 420, -113, 68, 40),
                (298, -hand * 436, -111, 54, 36),
            ],
            Y,
            -X,
            5,
            68,
            label="Aft sweep",
        )
        part.block(ARM, [hand * 272, 195, -113], [314, 76, 78], 14, 7, "Aft beam")
        part.pipe(
            ARM,
            [[hand * 168, 195, -114], [hand * 110, 193, -105], [hand * 67, 188, -67], [0, 187, -53]],
            [35, 36, 29, 26],
            44,
            step=9,
            label="Central relief",
        )
        for y, x0 in ((-538, 471), (273, 436)):
            p = [hand * x0, y, -92]
            part.turn(
                BUSH,
                p,
                Z,
                [(-58, 43), (-43, 43), (-41, 33), (12, 37), (18, 44), (33, 42), (38, 33)],
                label="Body cushion",
            )
            part.turn(SHAFT, p, Z, [(-62, 38), (-59, 43), (-55, 44)], label="Retaining plate")
            part.turn(SILVER, p, Z, [(-72, 13), (-62, 13)], 6, label="Bolt head envelope")


def rear(part):
    apertures(
        part,
        [0, WB, 40],
        [866, 137, 76],
        [(-348, 0, 24), (-248, 7, 16), (-75, 4, 19), (75, 4, 19), (248, 7, 16), (348, 0, 24)],
        "Rear crossmember",
    )
    for hand, _, _ in OCCUPANTS:
        part.loft(
            ARM,
            [
                (1, hand * 400, WB, 52, 70),
                (29, hand * 426, WB, 67, 75),
                (44, hand * 449, WB, 57, 81),
                (58, hand * 471, WB, 41, 103),
            ],
            power=5,
            count=64,
            label="Outrigger",
        )
        for dy in (-65, 65):
            part.turn(
                BUSH, [hand * 474, WB + dy, 58], Z, [(0, 29), (6, 32), (11, 37), (17, 32)], label="Insulator"
            )
        for i, x in enumerate([131, 112]):
            y = WB + (73 if i else -73)
            for side in (-1, 1):
                f = face_at([hand * x, y + 29.5 * side, -32], X, Z)
                lug(
                    part,
                    f,
                    rounded(0, 25, 72, 104, 15, 10),
                    [circle(0, 0, 7.5, 56)],
                    -2.5,
                    2.5,
                    SHAFT,
                    "Pivot tab",
                )
            fastening(part, np.array([hand * x, y, -32]), Y, "22657664", 14, 80, 32, 32, 15, 28)


def outer_tie(part, zone, tie, hand):
    """Join the steering shank to the socket wall, leaving the pin and boot free.

    The inner link ends at a 127 mm projected station suggested by the
    Elgin ES3453 listing. Flats, locknut, neck and lean are estimates. No
    threaded engagement or working adjustment length is represented.
    """
    axis = hand * X
    mid = tie + 18.5 * Z
    count = 48
    phase = np.arange(count) * 2 * np.pi / count - np.radians(150)
    radial = np.cos(phase[:, None]) * Y + np.sin(phase[:, None]) * Z
    shoulder = mid - 127 * axis
    start = zone + 152 * axis
    center = shoulder - 18 * axis
    line = np.linspace(start, center, 10)
    inner = [p + 7 * radial for p in [*line, shoulder]]
    part.skin(SHAFT, inner, caps=False, label="Inner tie shank")
    part.fan(SHAFT, inner[0], hand > 0, "Inner tie shank", 185)

    # The independent nut is hollow, with a visual bore around the shank.
    nut = face_at(shoulder, Y, hand * Z)
    lug(part, nut, circle(0, 0, 13.5, 6), [circle(0, 0, 7.3, 48)], -12, 0, SILVER, "Locknut")

    # The rear ring doubles back to the shank diameter. Its outer edge
    # seats on the nut. The other end exactly follows the exposed port.
    flats = 11.7 / np.cos((phase + np.pi / 6) % (np.pi / 3) - np.pi / 6)
    shapes = [
        (127, 7.0),
        (127, 10.65),
        (125.5, 11.45),
        (121, 11.45),
        (118, flats),
        (115, flats),
        (110, flats),
        (107, flats),
        (104, 10.6),
        (97, 10.5),
        (88, 10.25),
        (79, 10.1),
        (70, 10.0),
        (61, 10.0),
        (52, 10.05),
        (45, 10.2),
        (38, 10.4),
        (33, 10.65),
    ]
    rings = [mid - x * axis + np.asarray(r).reshape(-1, 1) * radial for x, r in shapes]
    angles = np.radians(np.arange(-40, 41, 5))
    saddle = tie - 18 * np.cos(angles[:, None]) * axis + 18 * np.sin(angles[:, None]) * Y
    end = np.vstack(
        [
            saddle[:-1] + 11 * Z,
            saddle[-1] + np.linspace(11, 26, 8, endpoint=False)[:, None] * Z,
            saddle[:0:-1] + 26 * Z,
            saddle[0] + np.linspace(26, 11, 8, endpoint=False)[:, None] * Z,
        ]
    )
    last = rings[-1]
    rings.extend((1 - t) * last + t * end for t in (0.20, 0.40, 0.60, 0.78, 0.91, 1.0))
    part.skin(SHAFT, rings, caps=False, label="Tie rod")
    pivot(part, tie, -Z, hand, 18, 30, TIE_SEAT)


def rack(part):
    origin = np.array([0.0, 165.0, 6.0])
    part.turn(
        "gpAluminum",
        origin,
        X,
        [
            (-341, 22),
            (-335, 29),
            (-311, 29),
            (-299, 23),
            (-285, 23),
            (-281, 29),
            (214, 29),
            (229, 34),
            (271, 39),
            (303, 28),
            (332, 28),
        ],
        76,
        label="Steering rack",
    )
    for i in (0, 1):
        part.pipe(
            "gpTerne",
            [
                [-246 + 320 * i, 164 - 9 * i, 29],
                [-211 + 289 * i, 176 - 19 * i, 46 + 10 * i],
                *([[0, 165, 40]] if not i else []),
                [184, 175, 45 + 9 * i],
                [222, 165, 52 + 14 * i],
                [251, 157, 66 + 13 * i],
            ],
            4.0,
            16,
            step=8,
            label="Balance pipe",
        )
    shaft = unit([68, 140, 238])
    part.turn(
        "gpAluminum",
        [242, 165, 7],
        shaft,
        [(0, 41), (72, 37), (96, 23), (125, 21), (147, 12)],
        label="Pinion housing",
    )
    part.pipe(
        SHAFT,
        [np.array([242, 165, 7]) + shaft * 145, [298, 275, 199], [350, 383, 267], [360, 433, 284]],
        12,
        36,
        9,
        label="Intermediate shaft",
    )
    for hand, _, _ in OCCUPANTS:
        zone = origin + 330 * hand * X
        part.turn(ARM, zone, hand * X, [(-41, 30), (-34, 34), (-16, 33), (-13, 29)], label="Rack eye")
        part.block(ARM, zone + [0, 46, -50], [57, 52, 38], 9, 3, "Steering saddle")
        profile = [(-2, 25), (8, 25), (11, 24)]
        for k in range(12):
            d = 12 + 10 * k
            r = 25 - 0.62 * k
            profile += [(d, r), (d + 3, r + 6), (d + 5, r + 6), (d + 8, r)]
        profile += [(140, 14), (152, 13)]
        part.turn(BUSH, zone, hand * X, profile, 52, label="Outer gaiter")
        for s, r in ((3, 25), (146, 14)):
            part.turn(SILVER, zone, hand * X, [(s - 3, r + 1), (s + 3, r + 1)], 40, label="Band")
        tie = installed(xyz(TIE, hand), 0, hand)
        outer_tie(part, zone, tie, hand)


def rear_link(part, hand):
    """Solve the lower pivot height from the service part centre distance."""
    upper, lower = xyz(UPPER_REAR, hand), xyz(LOWER_REAR, hand)
    direction = unit(upper - lower)
    part.pipe(ARM, [lower + 10 * direction, upper - 10 * direction], 5.4, 40, label="Rear end link")
    for pivot_center, axis, seat in ((upper, hand * X, 41.5), (lower, -Y, 44)):
        part.turn(
            ARM,
            pivot_center,
            axis,
            [(-11, 10), (-10, 13), (-7, 14.9), (7, 14.9), (9, 13)],
            64,
            label="Rear link socket",
        )
        part.turn(
            BUSH,
            pivot_center,
            axis,
            [(8, 11), (10, 13), (12, 12), (15, 14), (20, 13), (23, 8), (seat - 14, 7)],
            56,
            label="Rear link boot",
        )
        part.turn(SILVER, pivot_center, axis, [(22, 5), (seat + 23, 5)], 48, label="M10 link stud study")
        part.turn(
            SILVER,
            pivot_center,
            axis,
            [(seat, 12.5), (seat + 2, 12.5), (seat + 3, 10)],
            48,
            label="10293337 flange",
        )
        part.turn(
            SHAFT,
            pivot_center,
            axis,
            [(seat + 3, 9.3), (seat + 18, 9.3), (seat + 21, 8.6)],
            6,
            label="Link nut envelope",
        )
    part.turn(
        ARM,
        lower,
        -Y,
        [(32, 5.65), (32, 14.7), (44, 14.7), (44, 5.65)],
        60,
        closed=True,
        label="Rear link eye",
    )


def front_link(part, hand):
    """Vertical link stack. Isolate the flattened bar end from the lower arm."""
    base = xyz(LOWER_LINK, hand)
    eye = base.copy()
    eye[2] = -22
    part.turn(
        ARM,
        eye,
        Z,
        [(-5, 6.7), (-5, 19), (-4, 20), (4, 20), (5, 19), (5, 6.7)],
        64,
        closed=True,
        label="Front link eye",
    )
    for at, h in ((eye, 6), (base, 17)):
        for sign in (-1, 1):
            axis = sign * Z
            part.turn(
                BUSH,
                at,
                axis,
                [(h, 5.7), (h, 13), (h + 3, 15), (h + 9, 15), (h + 12, 13), (h + 12, 5.7)],
                56,
                closed=True,
                label="Link bushing",
            )
            part.turn(
                SILVER,
                at,
                axis,
                [(h + 10, 15.6), (h + 12, 16.3), (h + 14, 14.2), (h + 14, 5.7), (h + 12, 5.7), (h + 12, 13)],
                48,
                closed=True,
                label="Link cup",
            )
    height = eye[2] - base[2]
    part.turn(
        SHAFT,
        base,
        Z,
        [(31, 5.7), (31, 8.8), (height - 20, 8.8), (height - 20, 5.7)],
        48,
        closed=True,
        label="Link spacer",
    )
    part.turn(SILVER, base, Z, [(-31, 5.1), (height + 36, 5.1)], 52, label="End link shaft study")
    part.turn(SHAFT, base, Z, [(-39, 9), (-31, 9)], 6, label="Link head envelope")
    part.turn(SILVER, eye, Z, [(20, 9), (31, 9)], 6, label="Link nut envelope")


def stabilizer(part, axle):
    if axle:
        side = [
            [125, 2896, 33],
            [222, 2908, 36],
            [296, 2918, 39],
            [418, 2918, 39],
            [485, 2934, 24],
            [527, 2927, 12],
            LOWER_REAR - 38 * Y - 11 * X,
        ]
        seat, r, w = 358, 8, 27
    else:
        side = [
            [106, 137, -54],
            [236, 133, -54],
            [284, 132, -44],
            [387, 132, -44],
            [459, 108, -37],
            [508, 73, -26],
            [530, 64, -22],
            [548, 60, -22],
        ]
        seat, r, w = 343, 14, 32
    points = [xyz(q, -1) for q in side[::-1]] + [xyz(q, 1) for q in side]
    radii = np.full(len(points), float(r))
    if not axle:
        radii[[0, -1]] = 5.8
    part.pipe(ARM, points, radii, 48, step=8, label="Stabilizer")
    for hand in (-1, 1):
        ref = [hand * seat, *side[2][1:]]
        d = r + 8
        part.turn(
            BUSH,
            ref,
            X,
            [(-w / 2, r + 0.5), (-w / 2, d), (w / 2, d), (w / 2, r + 0.5)],
            56,
            closed=True,
            label="D bushing",
        )
        # A pressed strap wraps over the insulator. The hole spacing and
        # orientation on the estimated cradle remain to be measured.
        length = 41 if axle else 52.5
        near = -Y if axle else -Z
        v = -Z if axle else Y
        c = np.linspace(-np.pi / 2, np.pi / 2, 41)

        def strap(radius):
            return np.vstack(
                [
                    [-length, d],
                    [-radius, d],
                    np.stack([np.sin(c), -np.cos(c)], axis=1) * radius,
                    [radius, d],
                    [length, d],
                ]
            )

        inner = strap(d + 0.35)
        outer = strap(d + 3.35)
        outer[[0, 1, -2, -1], 1] -= 3
        # End returns meet the cradle on the flat side.
        section = np.vstack([outer, inner[::-1]])
        f = face_at(ref, v, near)
        lug(part, f, section, [], -w / 2, w / 2, SHAFT, "Clamp")
        for offset in (-1, 1):
            q = np.array(ref) + v * offset * (length - 11)
            part.turn(SILVER, q, near, [(d - 10, 8), (d - 3, 8)], 6, label="Clamp screw head study")
        if axle:
            rear_link(part, hand)
        else:
            front_link(part, hand)


# Centers of the outboard faces of the four installed sideCover pad rims.
# Retain the source binary X planes exactly to avoid manufacturing a tiny
# gap or overlap by rounding. These are model datums, not GM measurements.
# fixture_check derives them again from the independent powertrain record.
PAD_CENTERS = [
    (336.76263427734375, -117.050625422, 74.599028210),
    (325.393798828125, -68.075897792, 63.534492115),
    (358.0660400390625, -180.578888514, -33.950921436),
    (327.0518798828125, -81.684235194, -34.325457474),
]


def transmission_bracket(part):
    """10274687 mounting study. Preserve the varying depths on the donor cover."""
    for x, y, z in PAD_CENTERS:
        base = np.array([x, y, z])
        part.turn(
            ARM,
            base,
            X,
            [(0, 6.45), (0, 11.25), (3, 14.5), (12, 14.5), (14, 13), (14, 6.45)],
            64,
            closed=True,
            label="Transmission bracket seat",
        )
        # 10412062 is a note-only entry in the hardware catalog. The master
        # has blind display pads, so omit the unseen thread inside the cover.
        part.turn(
            SILVER, base, X, [(0, 6), (14, 6), (14, 11), (16, 11)], 48, label="10412062 visible portion"
        )
        part.turn(SHAFT, base, X, [(16, 10.5), (23, 10.5)], 6, label="10412062 head envelope")
        inward = unit([0, -132 - y, 15 - z])
        neck = base + 10.5 * X + inward * 11
        part.pipe(
            ARM,
            [
                neck,
                neck + inward * 11 + 8 * X,
                [max(x + 20, 354), -130 + 0.35 * (y + 130), 16 + 0.35 * (z - 16)],
                [376, -129, 12],
            ],
            [6.5, 9, 12, 14],
            44,
            step=6,
            label="Support web",
        )
    part.loft(
        ARM,
        [(-23, 391, -128, 19, 33), (-15, 397, -128, 23, 31), (3, 384, -128, 17, 23), (17, 375, -128, 11, 16)],
        power=4,
        count=64,
        label="Saddle return",
    )


def anchors(part):
    # 10420009 supersession listing, 7.3 in length. Treat this as a
    # scale reference only. No measured centre spacing or W-car mount drawing.
    radius = 29.0
    pitch = 7.3 * 25.4 - 2 * radius
    for hand, _, _ in OCCUPANTS:
        x = 188 if hand > 0 else -257
        p = np.array([x, -682.0 if hand > 0 else -719.0, 356])
        direction = unit([0, 1, 0.148 if hand > 0 else 0.117])
        end = p + pitch * direction
        for engine_side, seat in enumerate((p, end)):
            sleeve = 56 if engine_side else 50
            inside = sleeve / 2 + 3.25
            outside = inside + (7 if engine_side else 5.25)
            bush(part, seat, X, sleeve, radius, 5.55, "Engine mount strut eye")
            fastening(
                part,
                seat,
                hand * X,
                "11516667" if engine_side else "11588749",
                10,
                100 if engine_side else 85,
                outside,
                outside,
                11.2,
                21.5,
                head=None if engine_side else 15 / np.sqrt(3),
            )
            for sign in (-1, 1):
                f = face_at(seat, Y, Z)
                limits = sorted([sign * inside, sign * outside])
                lug(
                    part,
                    f,
                    rounded(0, -13, 56, 73, 18, 10),
                    [circle(0, 0, 5.55, 56)],
                    *limits,
                    ARM,
                    "Mounting bracket",
                )
        span = []
        for station, w, h in [
            (19, 23, 21),
            (36, 19, 17),
            (pitch / 2, 15, 14),
            (pitch - 36, 18, 16),
            (pitch - 19, 24, 21),
        ]:
            x0, y0, z0 = p + station * direction
            span.append((y0, -x0, z0, w, h))
        part.loft(ARM, span, Y, -X, 4.5, count=52, label="10230877 mount strut")
        saddle = end - 42 * Z
        part.block(ARM, saddle, [78, 52, 13], 5, 2, "Engine saddle")
        path = (
            [saddle, [195, -514, 297], [184, -480, 289], [183, -442, 276]]
            if hand > 0
            else [saddle, [-257, -579, 310], [-251, -555, 292], [-248, -529, 271]]
        )
        part.pipe(SHAFT, path, [17, 15, 14, 13], 36, step=7, label="Engine bracket")
        # Foot on the left rail in front of the output shaft. A long
        # support on the right rail represents the engine cradle mount.
        block = np.array([-429, -396, -67.5] if hand < 0 else [419, -128, -67.5])
        part.turn(BUSH, block, Z, [(5, 32), (12, 36), (26, 34), (38, 31), (42, 28)], 80, label="Lower mount")
        for h in (1, 44):
            part.block(SHAFT, block + h * Z, [79, 89, 9], 12, 3, "Support")
    transmission_bracket(part)


def brake_socket(part, axle, hand):
    """Terminate at the authored caliper boss. The hose fitting and its
    clocking are visual estimates. No drilling or thread is inferred.
    """
    from ..review.rotor_specs import OFFSET, REPLACEMENTS

    front = not axle
    back = OFFSET - REPLACEMENTS["front" if front else "rear"]["height"]
    tip = back - (42 if front else 31)
    axis = rotation(axle, hand) @ (hand * X)
    target = origin(axle, hand) + [hand * tip, 119 if front else -123, 0]
    p = installed(target, axle, hand)
    part.turn(
        "gpSteel",
        p,
        axis,
        [(-18, 6), (-13, 7), (-12, 10), (-2, 10), (-0.1, 9)],
        40,
        label="Caliper fitting envelope",
    )
    return p - 18 * axis


def pipes(part):
    # Three separate terminals at a schematic 15714664 equalizer.
    # 10421015/16 rear cables and 10290387 front cable are not
    # assigned travel, lever angles or unsupported catalog lengths.
    part.block("gpRubber", [302, 2648, -148], [55, 22, 13], 5, 2, "Equalizer insulator")
    for sign in (-1, 1):
        part.block("gpSteel", [302, 2648, -148 + sign * 7.9], [56, 24, 2.8], 5, 0.9, "Equalizer")
    for x in (284, 302, 320):
        part.turn("gpZinc", [x, 2648, -148], Z, [(-11, 6), (10, 6), (11, 5)], 32, label="Cable seat")
    for i, r in enumerate(SIZES[3:]):
        side = 1 - i * 2

        # A single bay-side tube runs from the open end to the
        # modulator. Keep the front hose and its bulkhead union here.
        part.turn(
            "gpZinc",
            caliper_union(side),
            side * X,
            [(0, 7), (7, 7), (8, 6), (12, 6), (13, 9), (18, 9), (21, 6)],
            6,
            label="Front hose union",
        )
        bend = [
            bundle(3 + i)[0],
            [603 + 14 * i, 1991, -119],
            [553 + 12 * i, 2096, -100],
            # Keep the pair inside the rail while it rises over the rear tank.
            [487 + 10 * i, 2317, -75],
            [468 + 13 * i, 2488, -21],
            [473 - 13 * i, 2563 + 31 * i, -9 - 10 * i],
        ]
        if side < 0:
            bend += [
                [424, 2676, -15],
                [382, 2698, 24],
                [319, 2743, 92],
                [0, 2758, 126],
                [-335, 2748, 112],
                [-403, 2712, 71],
                [-421, 2659, 26],
                [-475, 2621, 7],
            ]
        bend += [[side * 504, 2583, 5], [side * 551, 2586, 42], [side * 560, 2597, 76]]
        joint(
            part,
            bend[::-1],
            bundle(3 + i),
            ("gpTerne", "Rear line at axle"),
            ("gpTerne", "Rear brake hardline"),
            24,
            r,
            r,
        )
        part.pipe(
            "gpHose",
            [
                bend[-1],
                [side * 607, 2627, 116],
                [side * 649, 2658, 103],
                [side * 675, 2680, 38],
                [side * 702, 2684, 5],
                brake_socket(part, 1, side),
            ],
            4.95,
            20,
            8,
            label="Rear brake hose",
        )
        part.pipe(
            "gpHose",
            [
                caliper_union(side) + side * 21 * X,
                [side * 563, 131, 238],
                [side * 652, 156, 175],
                [side * 679, 152, 65],
                [side * 701, 123, 9],
                brake_socket(part, 0, side),
            ],
            4.95,
            20,
            8,
            label="Front brake hose",
        )
        part.pipe(
            "gpHose",
            [
                [302 + side * 18, 2659, -148],
                *(
                    [[186, 2654, -156], [21, 2663, -127], [-200, 2662, -127], [-342, 2657, -96]]
                    if side < 0
                    else [[358, 2655, -134], [392, 2641, -89]]
                ),
                [side * 485, 2669, -37],
                [side * 611, 2682, 11],
                [side * 709, 2716, -42],
            ],
            4.2,
            18,
            step=12,
            label="Parking brake route",
        )
    part.pipe(
        "gpHose",
        [
            [237, 682, -148],
            [311, 1242, -142],
            [326, 1529, -148],
            [405, 1831, -161],
            [487, 1942, -126],
            [498, 2057, -116],
            [466, 2326, -85],
            [439, 2498, -91],
            [401, 2571, -125],
            [342, 2610, -147],
            [302, 2637, -148],
        ],
        4.2,
        18,
        step=12,
        label="Parking brake forward",
    )


def build(studio):
    front(
        studio.part(
            "subframe",
            "Front cradle reconstruction",
            "frames",
            "10339790 study from later W views. Hole sequence, mounts and form inferred.",
            (0, -83, -413),
            "susp",
            "gp02",
        )
    )
    rear(
        studio.part(
            "rearFrame",
            "Rear crossmember",
            "frames",
            "Schematic link supports. Cross section and bolt locations unverified.",
            (0, 0, -358),
            "rear",
            "gp02",
        )
    )
    anchors(
        studio.part(
            "brackets",
            "Mounts and torque struts",
            "frames",
            "Two GM 10230877 struts. Arm lengths and support positions are schematic.",
            (0, -212, 250),
            "mounts",
            "roadTest",
        )
    )
    rack(
        studio.part(
            "rack",
            "Steering gear and tie rods",
            "frontSusp",
            "ES3453 comparison. Forged neck, socket, rack position and pin seating estimated. No steering sweep.",
            (0, 201, -162),
            "susp",
            "gp02",
        )
    )
    for i, end in enumerate(["Front", "Rear"]):
        stabilizer(
            studio.part(
                "bar." + end.lower(),
                end + " stabilizer",
                end.lower() + "Susp",
                ("10284146" if not i else "10243923")
                + " reference. Estimated diameters, paths and end links. Verify suspension option.",
                (0, -190, -183),
                "bars",
                "gp02",
            ),
            i,
        )
    pipes(
        studio.part(
            "brakeHoses",
            "Brake lines and cables",
            "plumbing",
            "Partial paths from five-line rail photographs. Hydraulic circuit and cable attachments unresolved.",
            (155, 44, -293),
            "lines",
            "gp02",
        )
    )
