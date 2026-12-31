"""Reference springs and visual suspension elements for the US four-door GTP.

All suspension positions are estimates relative to the known static tracks.
One orientation per side. No steering motion, ride, alignment or load model.
"""

from dataclasses import dataclass

import numpy as np
import shapely as sh

from cabin.riviera97.surfaces import circle, rounded
from tools.grand_prix_systems import ALIGNMENT

from ..datums import TRACK, WB
from ..review.rotor_specs import OFFSET
from ..review.rotor_specs import recipe as rotor
from .craft import OCCUPANTS, X, Y, Z, along, face_at
from .front_specs import hub_bolt_spec, mounts, placement, recipe
from .pose import installed, rotation

CARRIER = "gpBearing"
ARM = "gpEcoat"
SHAFT = "gpSteel"
BUSH = "gpRubber"
SILVER = "gpZinc"
# Replacement inside diameter, wire diameter, installed height, then
# estimated number of turns in this display. Not a spring rate simulation.
SPRING = ((145.1, 14.30, 228.60, 6.48), (5.43 * 25.4, 0.541 * 25.4, 9 * 25.4, 5.88))
REAR = dict(
    flange=150.5,
    boltCircle=115.0,
    offset=65.14,
    register=71.8,
    mount=100.60,
    wheelPilot=70.1,
    brakePilot=70.6,
)
# Only the static service preferences constrain these inferred points. Keep
# spindle-local datums separate from body mounts. The +X master is left.
FRONT_PIN = (719.0, 2.0, -91.0)
TIE = (699.0, 153.0, -6.0)
KNEE = (installed([634, 6, 48], 0, 1), installed([627, WB, 52], 1, 1))
BALL = installed(FRONT_PIN, 0, 1)
TOP_Z = 477.0
CASTER = np.radians(ALIGNMENT["frontCasterDeg"])
TOWER = ((520.0, BALL[1] + (TOP_Z - BALL[2]) * np.tan(CASTER), TOP_Z), (513.0, WB + 7, 539.0))
# FE3 four-door Z. The lower reference on this visual socket is a flat.
Z_FE3 = 46.3
BASE_DEPTH = 27
FRONT_BUSH = np.array([457, -228, -93.0])
REAR_BUSH = np.array([512, 193, BALL[2] - BASE_DEPTH + Z_FE3])


# Solving three constraints once keeps the front bar on the same stamping.
_PTS = np.array([FRONT_BUSH, REAR_BUSH, BALL])
ARM_PLANE = np.linalg.solve(np.c_[_PTS[:, :2], np.ones(3)], _PTS[:, 2])
LINK_XY = (562.0, 60.0)
LOWER_LINK = np.array([*LINK_XY, np.r_[LINK_XY, 1] @ ARM_PLANE])
REAR_PIN = np.array([702.0, WB, -81.0])
TRAIL = np.array([687.0, WB - 14, -132.0])
# M10 studs in different planes. K6662 service pitch as a geometric check.
ARB_TAB = np.array([604.0, WB + 50, 157.0])
LINK_PITCH = 7.086 * 25.4
UPPER_REAR = ARB_TAB - 38 * X
LOWER_REAR = UPPER_REAR + 91 * Y - np.sqrt(LINK_PITCH**2 - 91**2) * Z


def lug(part, face, outline, bores, start, end, color, name):
    """A through-bored pressing or casting, with both faces on its mounting axis."""
    for pos in (start, end):
        face.flat(name, color, outline, pos, bores, reverse=pos == start)
    face.loft(name, color, [(start, outline), (end, outline)])
    for hole in bores:
        face.loft(name + " bore", color, [(start, hole), (end, hole)], reverse=True)
    part.panel(face)


def fastening(part, at, axis, code, diameter, length, first, last, height, flange, *, head=None):
    """Visual envelopes only. No thread, grip, bearing surface or wrench clearance claim."""
    r = diameter / 2
    if length - first < last + height:
        raise ValueError(f"Short visual shank for {code}")
    part.turn(
        SILVER,
        at,
        axis,
        [(-first, r), (length - first - 0.65, r), (length - first, r - 0.65)],
        56,
        label=code + " nominal shank",
    )
    # Hex and flange proportions that lack catalog dimensions stay estimated.
    reach = head if head else diameter * 0.94
    part.turn(
        SHAFT,
        at,
        axis,
        [(-first - diameter * 0.65, reach * 0.87), (-first - diameter * 0.60, reach), (-first - 1.75, reach)],
        6,
        label=code + " head envelope",
    )
    part.turn(
        SHAFT,
        at,
        axis,
        [(-first - 1.75, flange / 2 - 1), (-first - 1.05, flange / 2), (-first, flange / 2)],
        56,
        label=code + " head flange study",
    )
    part.turn(
        SILVER,
        at,
        axis,
        [
            (last, r + 0.2),
            (last, flange / 2),
            (last + 1.25, flange / 2),
            (last + 2.2, flange / 2 - 0.8),
            (last + 2.2, r + 0.2),
        ],
        56,
        closed=True,
        label=code + " nut flange",
    )
    u, v, _ = along(axis)
    lug(
        part,
        face_at(at, u, v),
        circle(0, 0, diameter * 0.91, 6),
        [circle(0, 0, r + 0.2, 48)],
        last + 2.2,
        last + height,
        SILVER,
        code + " nut envelope",
    )


def lower_ears(part, hand, x):
    """Shared lateral bolt and a separate, transverse, trailing arm pin."""
    # u points outboard, v up. Both stations are on the spindle-local axes.
    face = face_at(xyz(REAR_PIN, hand), hand * X, Z)
    shoulder = x - REAR_PIN[0]
    section = np.array(
        [
            (-21, -6),
            (-17, -14),
            (-10, -19),
            (19, -19),
            (28, -14),
            (32, -6),
            (shoulder - 4, 26),
            (shoulder - 6, 36),
            (shoulder - 24, 37),
            (-10, 18),
            (-18, 12),
            (-21, 5),
        ],
        float,
    )
    lug(part, face, section, [circle(0, 0, 7.6, 72)], -42, 42, CARRIER, "Spindle rod boss")
    face = face_at(xyz(TRAIL, hand), Y * hand, Z)
    ear = np.array(
        [
            (-19, -3),
            (-16, -11),
            (-10, -16),
            (0, -18),
            (11, -15),
            (18, -8),
            (21, 35),
            (13, 48),
            (-17, 48),
            (-21, 37),
        ],
        float,
    )
    lug(part, face, ear, [circle(0, 0, 8.6, 72)], 25.35, 40.35, CARRIER, "Trailing arm lug")


def seat_on_axis(part, axle, hand):
    for _, p, _, _, _ in part.items:
        p[:] = installed(p, axle, hand)


def xyz(point, hand):
    return np.array(point, float) * [hand, 1, 1]


def bush(part, center, axis, length, radius, bore, label):
    for colour, a, b, end in (
        (ARM, radius - 3, radius, length * 0.47),
        (BUSH, bore + 3, radius - 3, length * 0.5),
        (SHAFT, bore, bore + 3, length * 0.5 + 3),
    ):
        part.turn(
            colour,
            center,
            axis,
            [(-end, a), (-end, b), (end, b), (end, a)],
            count=48,
            closed=True,
            label=label,
        )


@dataclass(frozen=True)
class StudTaper:
    """Replacement diameters on an inferred 1:6 taper, in millimetres.

    Put the small end at the existing far face of the knuckle ear. Use the
    same cone for the stud and its seat. Exclude the threaded extension,
    nut and cotter. Neither the seated depth nor the OE gauge is known.
    """

    large: float
    small: float
    exit: float

    @property
    def shoulder(self):
        return self.exit - (self.large - self.small) * 6

    def radius(self, depth):
        if not self.shoulder <= depth <= self.exit:
            raise ValueError("Outside the modeled taper")
        return (self.small + (self.exit - depth) / 6) / 2


# The Delphi taper field conflicts with its other dimensions. The inferred
# slope and competing references are described in the assembly notebook.
LOWER_SEAT = StudTaper(19.5, 15.0, 36.0)  # TC1834 comparison
TIE_SEAT = StudTaper(0.630 * 25.4, 0.483 * 25.4, 34.0)  # ES3453 comparison


def socket_body(part, center, axis, hand, radius, below, seat):
    """Open the side wall only where its carrier continues into the flange or rod.

    The two estimated forms share the 72-point socket circumference. The
    lower joint has one flat web. The steering neck meets a taller opening
    with eight intervals on each upright. Every edge has a matching facet.
    """
    lower = seat == LOWER_SEAT
    first, last = (-21.0, -14.0) if lower else (-26.0, -11.0)
    half_width, intervals = (12, 1) if lower else (8, 8)
    profile = [
        (-below, radius * 0.72),
        *((z, radius) for z in np.linspace(first, last, intervals + 1)),
        (-8, 0.78 * radius),
    ]
    part.turn(CARRIER, center, axis, profile, 72, caps=False, label="Socket")
    mat, points, faces, label, light = part.items[-1]
    midpoints = points[faces].mean(1) - center
    h = midpoints @ axis
    inside = (h > first) & (h < last)
    edge = -radius * np.cos(half_width * np.pi / 36)
    port = inside & (midpoints[:, 0] * hand < edge)
    if port.sum() != 2 * half_width * intervals:
        raise ValueError("Unexpected socket port")
    used, mapping = np.unique(faces[~port], return_inverse=True)
    part.items[-1] = (mat, points[used], mapping.reshape(-1, 4), label, light[used])
    part.fan(CARRIER, points[:72], True, "Socket base", 185)

    # Model only the outer envelope. A narrow shoulder meets the boot's
    # first ring without hiding two complete end disks inside each other.
    u, v, _ = along(axis)
    shoulder = face_at(center, u, v)
    shoulder.flat(
        "Socket shoulder",
        CARRIER,
        circle(0, 0, 0.78 * radius, 72),
        -8,
        [circle(0, 0, 0.74 * radius, 56)],
    )
    part.panel(shoulder)


def pivot(part, center, axis, hand, radius, below, seat):
    """Keep the socket on its host and point the stud down the modeled bore."""
    socket_body(part, center, axis, hand, radius, below, seat)
    start = len(part.items)
    lip = seat.large / 2 + 0.03 * radius
    part.turn(
        BUSH,
        center,
        axis,
        [
            (-8, 0.74 * radius),
            (-7, 0.91 * radius),
            (0, 0.85 * radius),
            (6, 0.71 * radius),
            (seat.shoulder, lip),
        ],
        56,
        caps=False,
        label="Joint seal",
    )
    u, v, _ = along(axis)
    top = face_at(center, u, v)
    top.flat(
        "Boot lip",
        BUSH,
        circle(0, 0, lip, 56),
        seat.shoulder,
        [circle(0, 0, seat.large / 2, 36)],
    )
    part.panel(top)
    part.turn(
        SILVER,
        center,
        axis,
        [(seat.shoulder, seat.large / 2), (seat.exit, seat.small / 2)],
        36,
        caps=False,
        label="Joint stem",
    )
    # The boot lip already closes the wide end around the same 36 edges.
    # A disk there would be an internal partition with three incident faces.
    tip = part.items[-1][1][-36:]
    part.fan(SILVER, tip, False, "Joint stem", 212)
    # Only the nose of the flexible boot and the pin tilt with the knuckle.
    spin = rotation(0, hand)
    for _, points, _, _, _ in part.items[start:]:
        delta = points - center
        moving = delta @ axis > 1e-8
        points[moving] = center + delta[moving] @ spin.T


def lower_ball_seat(boss, center):
    """Keep the existing ear and its indexed end faces while tapering the port."""
    layers = [
        (19, circle(1, 0, 19, 92)),
        (24, circle(9, 0, 25, 92)),
        (31, circle(27, 0, 39, 92)),
        (36, circle(25, 0, 37, 92)),
    ]
    ends = [layers[0], layers[-1]]
    boss.loft("Lower ear", CARRIER, layers)
    ports = [(z, circle(0, 0, LOWER_SEAT.radius(z), 72)) for z, _ in ends]
    boss.loft("Ball stud bore", CARRIER, ports, reverse=True)
    # Generate the exact original planar triangles, then move their hole
    # vertices onto the corresponding ends of the new cone. The outer edge
    # and every face ID stay intact, including narrow faces near the return.
    old_radius = 9.3
    for z, ring in ends:
        boss.flat("Lower ear", CARRIER, ring, z, [circle(0, 0, old_radius, 72)], reverse=z == 19)
        patch = boss.surfaces[-1]
        xy = patch.points[:, :2]
        offset = xy - center[:2]
        rim = abs(np.linalg.norm(offset, axis=1) - old_radius) < 1e-7
        if rim.sum() != 72:
            raise ValueError("Lower stud perimeter")
        xy[rim] = center[:2] + offset[rim] * (LOWER_SEAT.radius(z) / old_radius)
        a, b, c = patch.points[patch.faces].transpose(1, 0, 2)
        signed = np.cross(b - a, c - a)[:, 2]
        if np.any(signed * (-1 if z == 19 else 1) <= 0):
            raise ValueError("Fold in lower stud seat")


def strut(part, hand, axle):
    base, top = xyz(KNEE[axle], hand), xyz(TOWER[axle], hand)
    u, v, axis = along(top - base)
    d = np.linalg.norm(top - base)
    inner, wire, spring, turns = SPRING[axle]
    end = d - 49.0
    start = end - spring
    part.turn(
        ARM,
        base,
        axis,
        [(-3, 23), (-1, 25), (2, 27), (132, 27), (170, 27), (173, 29), (180, 29), (184, 23)],
        label="Strut barrel",
    )
    part.turn("gpChrome", base, axis, [(180, 11.4), (d + 19, 11.4)], 48, label="Rod")
    skirt = [(166, 31), (171, 32)]
    for a in np.linspace(176, end - 15, 15, endpoint=False):
        span = (end - 15 - 176) / 15
        skirt += [(a, 24), (a + 0.47 * span, 31), (a + 0.61 * span, 31)]
    part.turn(BUSH, base, axis, skirt, count=48, caps=False, label="Bellows")
    # The two reference ends differ. The rear upper taper is open.
    for k, (z, sign) in enumerate(((start, 1), (end, -1))):
        radius = inner / 2 + wire + (7 if k and axle else -3)
        section = [
            (z + sign * dz, r)
            for dz, r in [
                (-33, 29),
                (-28, 45),
                (-17, 49),
                (-9, 60),
                (-7, radius - 9),
                (-5, radius),
                (9, radius),
                (10, radius - 3),
                (-2, radius - 4),
                (-3, 58),
                (-14, 46),
                (-21, 27),
            ]
        ]
        part.turn(ARM, base, axis, section[::sign], count=92, closed=True, label="Spring seat")
        part.torus(BUSH, base + z * axis, axis, radius - 12, 5.1, label="Isolator")
    t = np.linspace(0.0, 1.0, int(turns * 104) + 1)
    phi = (2 * np.pi * turns) * t + 0.7
    # Smooth end pitch. Include wire radius at both catalog end planes.
    p = t - 0.055 * np.sin(2 * np.pi * t) / np.pi - 0.037 * np.sin(4 * np.pi * t) / np.pi
    if not axle:
        p += 0.024 * np.sin(np.pi * t)
    z = start + wire / 2 + (spring - wire) * p
    r = (inner + wire) / 2 - 15.6 * np.exp(-((t / 0.112) ** 2))
    r -= (4 if axle else 15.6) * np.exp(-(((1 - t) / 0.112) ** 2))
    coil = base + z[:, None] * axis + r[:, None] * (np.cos(phi)[:, None] * u + np.sin(phi)[:, None] * v)
    part.pipe("gpWelt", coil, wire / 2, count=24, label="60199" if axle else "CC670")
    part.turn(
        BUSH, top, axis, [(-47, 49), (-36, 65), (-24, 69), (-13, 69), (1, 46), (8, 39)], label="Upper mount"
    )
    part.turn(
        ARM, top, axis, [(-15, 61), (-10, 80), (-3, 79), (0.8, 53), (10, 33), (11, 21)], label="Upper cap"
    )
    part.turn(SILVER, top, axis, [(11, 18), (14, 18), (15, 13)], label="Thrust washer")
    part.turn(CARRIER, top, axis, [(14, 13), (23, 13)], 6, label="Rod nut envelope")
    # Use the same installed face and bores as the knuckle. The two
    # mounting cheeks are schematic and do not establish bolt grade or fit.
    clamp(part, hand, axle, False)
    if axle:
        tab = face_at(xyz(ARB_TAB, hand), Y, Z)
        shape = rounded(-16, 0, 65, 36, 10, 10)
        lug(part, tab, shape, [circle(0, 0, 5.55, 56)], -3.5, 3.5, ARM, "Stabilizer tab")


def clamp(part, hand, axle, ear):
    """Keep the clamp cheeks, ear, shafts and holes coaxial at static pose."""
    base = xyz(KNEE[axle], hand)
    spin = rotation(axle, hand)
    face = face_at(base, spin @ (X * hand), spin @ Z)
    # In the wheel frame the lower screw clears the joint envelope.
    centers = [(52, 25), (39, 77)]
    holes = [circle(u, v, 7.6, 56) for u, v in centers]
    if ear:
        # The root joins the top of the register without filling its pilot.
        # Keep the casting below the strut bolt heads and inside the caliper.
        reach = (
            TRACK[axle] / 2
            + (
                placement(recipe())["knucklePlane"]
                if not axle
                else OFFSET - rotor("rear")["estimates"]["web"] - REAR["offset"]
            )
            - (634 if not axle else 627)
        )
        if axle:
            root = [(reach - 31, 25), (reach - 18, 7), (reach - 5, 7)]
        else:
            # The upper housing screw lies 10 mm above this local datum.
            # Keep the transverse web above the screw through the entire
            # mount and higher again at the flange and 13 mm hex.
            root = [
                (reach - 43, 25),
                (reach - 32, 25),
                (reach - 28, 22),
                (reach - 24, 18.5),
                (reach - 5, 18.5),
            ]
        profile = [
            (30, 19),
            (37, 12),
            (49, 7),
            (72, 7),
            (97, 20),
            *root,
            (reach - 5, 28),
            (reach - 21, 38),
            (103, 41),
            (71, 57),
            (59, 83),
            (49, 91),
            (35, 93),
            (23, 88),
            (17, 75),
        ]
        spans = [(-19.75, 19.75)]
        label, material = "Strut ear", CARRIER
    else:
        profile = [
            (-12, 15),
            (2, 8),
            (49, 6),
            (64, 11),
            (73, 18),
            (59, 83),
            (50, 94),
            (39, 97),
            (-28, 96),
            (-35, 84),
        ]
        spans = [(-28, -20), (20, 28)]
        label, material = "Strut cheek", ARM
        for u, v in centers:
            at = face.at(u, v, 0)
            fastening(part, at, face.normal, "10247637", 14, 82, 28, 28, 15, 28)
    profile = np.array(profile, float)
    for a, b in spans:
        face.flat(label, material, profile, a, holes, reverse=True)
        face.flat(label, material, profile, b, holes)
        face.loft(label, material, [(a, profile), (b, profile)])
        for h in holes:
            face.loft("Clamp bore", material, [(a, h), (b, h)], reverse=True)
    part.panel(face)


def tower(part, axle, hand):
    span = xyz(TOWER[axle], hand) - xyz(KNEE[axle], hand)
    center = xyz(TOWER[axle], hand)
    u, v, axis = along(span)
    end = center + axis * 4
    # Keep an open center at the upper bearing. Dome blends into the tub.
    part.turn(
        "paint" if not axle else "gpFloor",
        end,
        axis,
        [
            (-144, 125),
            (-114, 122),
            (-43, 118),
            (-25, 113),
            (-13, 108),
            (-4, 103),
            (-2, 91),
            (0, 83),
            (0, 55),
            (-3, 55),
            (-3, 79),
            (-6, 89),
            (-8, 101),
            (-26, 110),
            (-47, 115),
            (-123, 118),
            (-144, 122),
        ],
        count=120,
        closed=True,
        label="Tower dome",
    )
    for angle in np.arange(3) * 2 * np.pi / 3 + 0.41:
        q = end + 73 * (u * np.cos(angle) + v * np.sin(angle))
        part.turn(SILVER, q, axis, [(-2, 11), (3, 11), (4, 9)], 44, label="Tower washer")
        part.turn(SILVER, q, axis, [(4, 9), (11, 9)], 6, label="Tower nut envelope")
        part.turn(SHAFT, q, axis, [(11, 5), (17, 5)], 32, label="Stud envelope")


def front_pad(part, q, normal, ref):
    # Keep the old 28 mm neck. The estimated local pad provides a bearing
    # plane beyond the smooth length of the independently modeled bolt.
    grip = hub_bolt_spec(ref)["seat"]
    face = q - grip * normal
    part.turn(
        CARRIER,
        face,
        normal,
        [(0, 6.55), (0, 12.4), (0.4, 12.8), (grip - 28, 13.2), (grip - 28, 6.55)],
        44,
        closed=True,
        label="Hub bolt pad",
    )


def speed_sensor(part, at, hand, ref):
    """2-way visual reference. Leave the disposable retainer out of the running pose."""
    normal = X * hand
    root = at - ref["estimates"]["pilotTail"] * normal
    # Seat the sensing face against the housing. Exit opposite the lone ear
    # as in the 513121 inboard view. The installed clip position is unknown.
    part.turn(
        "gpBlue",
        root,
        -normal,
        [(0, 34.0), (0, 44.0), (0.8, 44.0), (1.7, 43.4), (1.7, 35.0), (1.2, 34.0)],
        144,
        closed=True,
        label="Wheel sensor ring",
    )
    start = root - 39 * Z
    part.turn(
        "gpRubber",
        start,
        -normal,
        [(1.7, 4.2), (2.4, 5.4), (5, 5.4), (6, 4.5), (7, 4.2)],
        48,
        label="Pickup grommet",
    )
    plug = xyz((719, -62, 15), hand)
    lead = [
        start - 7 * normal,
        start - 11 * normal - 3 * Y,
        xyz((745, -17, -40), hand),
        xyz((739, -38, -37), hand),
        xyz((726, -59, -25), hand),
        plug - 25 * Z,
        plug - 19 * Z,
    ]
    part.pipe("gpIvory", lead, 3.15, 28, 2.3, label="Wheel sensor sleeve")
    # Two halves and the retainer are visual envelopes. Do not infer a pinout.
    part.block("gpVinyl", plug - 9.5 * Z, [17.5, 14.5, 19], 5, 1.2, "Pickup plug")
    part.block("gpRubber", plug + 9 * Z, [20, 17, 18], 5.5, 1.5, "Pickup socket")
    part.block("gpWelt", plug + 2.5 * Z, [21, 18, 3], 5, 0.75, "Connector shoulder")
    part.block("gpSteel", plug - 10 * Y, [6, 4.2, 19], 1.4, 0.5, "Plug latch")
    part.block("gpBrass", plug - 12.3 * Y + 5 * Z, [4.1, 1.5, 4.5], 0.6, 0.26, "Latch tab")
    for k in range(4):
        part.torus("gpRubber", plug + (19.2 + 2 * k) * Z, Z, 4.05, 0.85, 42, 12, label="Lead strain relief")
    part.pipe(
        "gpWelt",
        [
            plug + 18 * Z,
            plug + 27 * Z,
            xyz((685, -65, 61), hand),
            xyz((650, -67, 87), hand),
            xyz((592, -70, 120), hand),
            xyz((515, -44, 178), hand),
            xyz((503, -42, 271), hand),
        ],
        3.4,
        28,
        3,
        label="Speed sensor lead",
    )


def knuckle(part, hand, axle):
    ref = recipe()
    normal = hand * X
    if not axle:
        plane, pilot = placement(ref)["knucklePlane"], ref["catalog"]["hubPilot"]
        bores = mounts(ref)
    else:
        plane = OFFSET - rotor("rear")["estimates"]["web"] - REAR["offset"]
        pilot = REAR["register"]
        bores = [
            (np.sin(a) * REAR["mount"] / 2, np.cos(a) * REAR["mount"] / 2)
            for a in (0.68, np.pi - 0.68, np.pi + 0.68, 2 * np.pi - 0.68)
        ]
    at = xyz((TRACK[axle] / 2 + plane, WB * axle, 0), hand)
    # Aligned bores through the neck of the visual casting. Diameter allowance
    # and the angles on each bolt circle are unresolved.
    f = face_at(at, Y * hand, Z)
    holes = [circle(0, 0, pilot / 2 + 0.4, 104)]
    holes.extend(circle(y * hand, z, 6.55, 44) for y, z in bores)
    outside = circle(0, 0, 72 if not axle else 66, 112)
    for side in (-28, 0):
        f.flat("Knuckle", CARRIER, outside, side, holes, reverse=side < 0)
    f.loft("Hub register", CARRIER, [(-28, outside), (0, outside)])
    for ring in holes:
        f.loft("Knuckle bores", CARRIER, [(-28, ring), (0, ring)], reverse=True)
    part.panel(f)
    for y, z in bores:
        q = at + [0.0, y, z]
        if not axle:
            front_pad(part, q, normal, ref)
            continue
        part.turn(SILVER, q, normal, [(-38, 10), (-30, 10)], 6, label="Bolt head envelope")
        part.turn(SHAFT, q, normal, [(-30, 11), (-28, 11)], 40, label="Washer")
    if axle:
        lower_ears(part, hand, abs(at[0]))
    else:
        # The steering arm turns inboard of the caliper while the two
        # bosses use the same pin axes as the lower arm and tie rod.
        pin = xyz(FRONT_PIN, hand)
        boss = face_at(pin, hand * X, hand * Y)
        lower_ball_seat(boss, pin)
        part.panel(boss)
        part.pipe(
            CARRIER,
            [
                at - normal * 28 + 61 * Y,
                xyz((738, 73, -11), hand),
                xyz((715, 102, -25), hand),
                xyz((698, 141, -33), hand),
            ],
            [13, 13, 12, 9],
            52,
            5,
            label="Steering arm",
        )
        part.turn(
            CARRIER,
            xyz(TIE, hand),
            Z,
            [
                (-34, TIE_SEAT.radius(34)),
                (-34, 14),
                (-31, 16),
                (-19, 16),
                (-17, 14),
                (-17, TIE_SEAT.radius(17)),
            ],
            72,
            closed=True,
            label="Tie stud bore",
        )
        speed_sensor(part, at, hand, ref)
    seat_on_axis(part, axle, hand)
    clamp(part, hand, axle, True)


def rear_bearing(part, hand):
    # Limit the visual register to the brake interface. A rear wheel pilot
    # extension and unmeasured cap pocket are unresolved on the actual car.
    at = xyz([TRACK[1] / 2 + OFFSET - rotor("rear")["estimates"]["web"], WB, 0], hand)
    u = hand * X
    rim = face_at(at, Y * hand, Z)
    d = REAR["flange"] / 2
    centers = [
        (REAR["boltCircle"] / 2 * np.sin(a), REAR["boltCircle"] / 2 * np.cos(a))
        for a in np.arange(5) * 2 * np.pi / 5
    ]
    land = circle(0, 0, d, 128)
    holes = [circle(y * hand, z, 6.4, 48) for y, z in centers]
    for h in (-11.0, 0.0):
        rim.flat("Rear flange", "gpMachined", land, h, holes, reverse=h < 0)
    rim.loft("Rear flange edge", "gpMachined", [(-11, land), (0, land)])
    for opening in holes:
        rim.loft("Wheel openings", CARRIER, [(-11, opening), (0, opening)], reverse=True)
    part.panel(rim)
    r = REAR["brakePilot"] / 2
    part.turn(
        "gpMachined", at, u, [(0.0, r), (5.5, r), (6.4, r - 0.6)], count=158, label="Rear brake register"
    )
    x, y = REAR["offset"], REAR["register"] / 2
    part.turn(
        CARRIER,
        at,
        u,
        [
            (-x - 49, 24),
            (-x - 42, 34),
            (-x - 39, y),
            (-x, y),
            (-x + 0.4, 45),
            (-x + 16, 45),
            (-x + 19, 40),
            (-26, 39),
            (-25, 36),
            (-11, 36),
        ],
        96,
        label="Rear housing",
    )
    for a in (0.68, np.pi - 0.68, np.pi + 0.68, 2 * np.pi - 0.68):
        q = at - x * u + REAR["mount"] / 2 * (np.cos(a) * Z + np.sin(a) * Y)
        part.turn(
            CARRIER,
            q,
            u,
            [(0, 6.1), (0, 13), (14, 13), (15, 12), (15, 6.1)],
            48,
            closed=True,
            label="Rear mounting ear",
        )
    part.block("gpWelt", at - (x + 54) * u, [27, 34, 23], 4, 3, "Speed sensor plug")
    seat_on_axis(part, 1, hand)


# Lower joint placement in plan relative to the ball center. Three positions
# come from the service plate layout. Pitch and all pressing gauges are
# construction estimates, not a service template. Use millimetres here.
LUGS = ((-36.0, -25.0), (-57.0, 0.0), (-36.0, 25.0))
LUG_BORE = 6.35
WEB = (-21.0, -14.0)
SKIN = 3.5
LAND = (WEB[0] - SKIN, WEB[1] + SKIN)
ARM_EXIT = 612.0
FORK_Y = 132.0


def rivet_holes():
    return [circle(x, y, LUG_BORE, 72) for x, y in LUGS]


def ball_flange(part):
    """Three lobes and a cylindrical nose matching the open socket sectors."""

    def arc(x, y, a, b):
        theta = np.radians(np.linspace(a, b, 25))
        return np.c_[x + 11.5 * np.cos(theta), y + 11.5 * np.sin(theta)]

    theta = np.radians(np.arange(-60, 61, 5))
    contact = 22 * np.c_[-np.cos(theta), np.sin(theta)]
    rim = np.vstack(
        [
            contact[-1],
            [-17.0, 19.8],
            [-21.2, 21.5],
            arc(*LUGS[2], 0, 120),
            [-49.0, 26.3],
            [-53.0, 18.0],
            arc(*LUGS[1], 120, 240),
            [-53.0, -18.0],
            [-49.0, -26.3],
            arc(*LUGS[0], 240, 360),
            [-21.2, -21.5],
            [-17.0, -19.8],
            contact[0],
        ]
    )
    outline = np.vstack((rim, contact[1:-1]))
    f = face_at(BALL, X, Y)
    holes = rivet_holes()
    for z in WEB:
        f.flat("Ball flange", CARRIER, outline, z, holes, reverse=z == WEB[0])
    for hole in holes:
        f.loft("Flange opening", CARRIER, [(z, hole) for z in WEB], reverse=True)
    part.panel(f)
    # No duplicate cylindrical surface where the plate meets the socket.
    part.patch(CARRIER, [f.at(*rim.T, z) for z in WEB], label="Ball flange edge")


def arm_landing(part):
    """Two lips of the pressing enclose the tongue on the existing joint."""
    edge = rounded(-47.5, 0, 47, 80, 3.2, 18)
    for start, end in ((LAND[0], WEB[0]), (WEB[1], LAND[1])):
        f = face_at(BALL, X, Y)
        for z in (start, end):
            f.flat("Arm leaf", ARM, edge, z, rivet_holes(), reverse=z == start)
        f.loft("Arm leaf edge", ARM, [(start, edge), (end, edge)])
        for port in rivet_holes():
            f.loft("Leaf opening", ARM, [(start, port), (end, port)], reverse=True)
        part.panel(f)
    for dx, dy in LUGS:
        a, b = LAND
        # Smooth placeholders for the peened ends. The service bolts in
        # the reference photographs are a different fastening method.
        part.turn(
            SHAFT,
            BALL + [dx, dy, 0],
            Z,
            [
                (a - 2.5, 5.5),
                (a - 2.1, 7.3),
                (a - 1.5, 8.55),
                (a - 0.8, 9.1),
                (a, 9.2),
                (a, 6),
                (b, 6),
                (b, 9.2),
                (b + 0.8, 9.1),
                (b + 1.5, 8.55),
                (b + 2.1, 7.3),
                (b + 2.5, 5.5),
            ],
            72,
            label="Rivet envelope",
        )


def arm_bridge(part):
    """Blend the tilted inner pressing into the level ball-joint landing."""
    y = np.array([-1, 1, 1, -1], float)
    z = np.array([0, 0, 1, 1])
    root = np.c_[np.full(4, ARM_EXIT), BALL[1] + 42 * y, np.ones(4)]
    low = root @ ARM_PLANE
    root[:, 2] = low + np.array([-14, 15])[z]
    end = BALL + np.c_[np.full(4, -71.0), 36.8 * y, np.array(LAND)[z]]
    rings = []
    for a in np.linspace(0, 1, 17):
        s = a * a * (3 - 2 * a)
        points = (1 - s) * root + s * end
        points[:, 0] = (1 - a) * ARM_EXIT + a * end[:, 0]
        rings.append(points)
    part.skin(ARM, rings, label="Arm draw")


def sleeve_branches(part):
    """Saddle the rear outer sleeve on both sides of its open bolt path."""
    x, y, z = REAR_BUSH
    angle = np.radians(np.linspace(-37.5, 37.5, 11))
    plane = y - 73 * 0.47
    for sign in (-1, 1):

        def band(r):
            return (
                REAR_BUSH + np.c_[sign * r * np.cos(angle), np.full(len(angle), plane - y), r * np.sin(angle)]
            )

        def base(offset):
            anchor = np.array([x + sign * offset, FORK_Y, 1.0])
            anchor[2] = ARM_PLANE @ anchor
            return anchor + np.linspace(-14, 15, len(angle))[:, None] * Z

        outside, inside = band(31), band(28.4)
        tail = np.vstack((outside, inside[::-1]))
        neck = np.vstack((base(30), base(14)[::-1]))
        rows = []
        for a in np.linspace(0, 1, 12):
            s = a * a * (3 - 2 * a)
            ring = (1 - s) * neck + s * tail
            ring[:, 1] = FORK_Y + a * (155 - FORK_Y)
            rows.append(ring)
        rows.append(tail)
        part.skin(ARM, rows, caps=False, label="Aft arm saddle")
        # The end is concave. Cap across the two arcs, never with a fan.
        part.patch(ARM, [outside, inside], direction=Y, label="Sleeve contact")
        part.patch(ARM, [base(30), base(14)], direction=-Y, label="Saddle root")


def arm_pressing(part):
    """Construct one left master. Draw the two lands before mirroring it."""
    x, y = ARM_EXIT, BALL[1]
    rear = REAR_BUSH[0]
    outline = np.array(
        [
            [457, -243],
            [507, -241],
            [539, -203],
            [543, -98],
            [554, -63],
            [576, -44],
            [595, y - 42],
            [x + 10, y - 42],
            [x + 10, y + 42],
            [606, y + 42],
            [596, 53],
            [581, 74],
            [568, 89],
            [554, 105],
            [rear + 30, 124],
            [rear + 30, FORK_Y + 10],
            [rear + 14, FORK_Y + 10],
            [rear + 14, 112],
            [rear - 14, 112],
            [rear - 14, FORK_Y + 10],
            [rear - 30, FORK_Y + 10],
            [rear - 30, 117],
            [478, 97],
            [487, 41],
            [488, -23],
            [474, -99],
            [446, -169],
        ]
    )
    panel = sh.Polygon(outline).buffer(-4, quad_segs=18).buffer(4, quad_segs=18)
    panel = panel.intersection(sh.box(400, -300, x, FORK_Y))
    # Follow the shell's actual 48-sided wall, keeping the rubber and the
    # sleeve clear of the pressing even where the end contour is clipped.
    outer = sh.Polygon(circle(*FRONT_BUSH[:2], 43, 48))
    region = sh.orient_polygons(panel.difference(outer))
    if region.geom_type != "Polygon" or len(region.interiors):
        raise ValueError("Unexpected front pivot outline")
    p = np.asarray(region.exterior.coords)[:-1]
    holes = [
        circle(a, b, r, 48)
        for a, b, r in [
            (488, -164, 15),
            (517, -92, 11),
            (520, 16, 19),
            (*LINK_XY, 7.4),
            (594, 31, 14),
            (592, -18, 7),
        ]
    ]
    f = face_at([0, 0, 0], X, Y)
    for h in (-14.0, 15.0):
        f.flat("Arm skin", ARM, p, h, holes, reverse=h < 0)
    f.loft("Seam", ARM, [(-14.0, p), (15.0, p)])
    for hole in holes:
        f.loft("Drawn hole", ARM, [(-14.0, hole), (15.0, hole)], reverse=True)
    for patch in f.surfaces:
        q = patch.points
        q[:, 2] += q[:, 0] * ARM_PLANE[0] + q[:, 1] * ARM_PLANE[1] + ARM_PLANE[2]
    part.panel(f)
    sleeve_branches(part)
    arm_bridge(part)
    arm_landing(part)
    ball_flange(part)


def front_arm(part, hand):
    start = len(part.items)
    arm_pressing(part)
    if hand < 0:
        # Mirror the finished pressing, including the height of both faces.
        # Reflecting the face's local x before extrusion also flips its depth.
        for i in range(start, len(part.items)):
            mat, points, faces, label, light = part.items[i]
            points[:, 0] *= -1
            part.items[i] = (mat, points, faces[:, ::-1], label, light)
    bush(part, xyz(FRONT_BUSH, hand), Z, 63, 43, 9, "Front pivot")
    bush(part, xyz(REAR_BUSH, hand), Y, 73, 31, 8, "Aft pivot")
    pivot(part, xyz(BALL, hand), Z, hand, 22, BASE_DEPTH, LOWER_SEAT)


def back_links(part, hand):
    # Depict adjustable aft and fixed forward lateral arms separately.
    common = installed(xyz(REAR_PIN, hand), 1, hand)
    spin = rotation(1, hand)
    for forward in (True, False):
        s = 1 if forward else -1
        root = xyz([131 if forward else 112, WB - s * 73, -32], hand)
        end = common - s * 71 * (spin @ Y)
        line = end - root
        bush(part, root, Y, 47.5, 24, 7.5, "Inboard lateral pivot")
        bush(part, end, spin @ Y, 51, 24, 7.5, "Outboard lateral pivot")
        part.turn(
            SHAFT,
            common,
            -s * (spin @ Y),
            [(99.65, 7.5), (99.65, 15), (102.5, 15), (102.5, 7.5)],
            52,
            closed=True,
            label="Rod washer study",
        )
        part.pipe(
            ARM,
            [root + line * 0.03, end - line * 0.03],
            12.7 if forward else 12.2,
            48,
            label="Fixed lateral" if forward else "Adjustable lateral",
        )
        if not forward:
            part.turn(SHAFT, root + line * 0.42, line, [(-68, 14), (68, 14)], 48, label="Adjuster")
            for z in (-77, 69):
                part.turn(
                    "gpZinc",
                    root + line * 0.42,
                    line,
                    [(z, 16), (z + 11, 16)],
                    6,
                    label="Toe adjustment flats",
                )
    # MW07-012, view 30 runs from the forward link through the casting.
    fastening(part, common, spin @ Y, "11516464", 14, 223, 102.5, 102.5, 15, 28)
    a = xyz((578, 2154, -132), hand)
    b = installed(xyz(TRAIL, hand), 1, hand)
    bush(part, a, X, 61, 34, 6.55, "Trailing arm pivot")
    bush(part, b, spin @ (hand * X), 44, 23, 8.6, "Trailing arm pivot")
    fastening(part, a, -hand * X, "22656154", 12, 92, 38, 38, 14, 24)
    fastening(part, b, spin @ (hand * X), "11517986", 16, 90, 28, 40.4, 18.2, 30)
    part.turn(
        SHAFT,
        b,
        spin @ (hand * X),
        [(-28, 8.6), (-28, 16), (-25.1, 16), (-25.1, 8.6)],
        64,
        closed=True,
        label="10268814 washer study",
    )
    part.loft(
        ARM,
        [
            (2176, -hand * 580, -132, 25, 21),
            (2190, -hand * 583, -135, 23, 25),
            (2246, -hand * 600, -134, 18, 23),
            (2610, -hand * 634, -132, 17, 22),
            (2670, -hand * 650, -132, 17, 22),
            (2742, -hand * 673, -132, 18, 20),
            (b[1] - 15, -b[0], b[2], 20, 17),
        ],
        Y,
        -X,
        power=4,
        count=52,
        label="Trailing arm",
    )
    for s in (-1, 1):
        face = face_at(a, Y, Z)
        outline = rounded(-11, 2, 104, 59, 10, 9)
        lug(
            part, face, outline, [circle(0, 0, 6.55, 64)], s * 35.9 - 2.1, s * 35.9 + 2.1, ARM, "Body bracket"
        )


def build(studio):
    for hand, tag, seat in OCCUPANTS:
        for i, name in enumerate(("Front", "Rear")):
            suffix = name.lower() + "." + tag
            end = seat + " " + name.lower() + " "
            group = ("frontSusp", "rearSusp")[i]
            upper = studio.part(
                "tower." + suffix,
                end + "strut tower",
                "structure",
                "Inferred tower locations and formed shoulders. Top mounting clocking unknown.",
                (hand * 230, 0, 321),
                "susp",
                "rear",
                "gp02",
            )
            tower(upper, i, hand)
            note = (
                "CC670 front replacement. 14.3 mm wire, 145.1 mm ID."
                if not i
                else "60199 sedan replacement. 0.541 in wire, 5.43 in ID."
            )
            spring = studio.part(
                "strut." + suffix,
                end + "strut and spring",
                group,
                note + " Catalog installation height. Coil count, pitch and inclination estimated.",
                (hand * 302, 0, 297),
                "springs",
                "susp" if not i else "rear",
            )
            strut(spring, hand, i)
            hub = studio.part(
                "knuckle." + suffix,
                end + "steering knuckle" if not i else end + "knuckle",
                group,
                (
                    "11570580 smooth hub bolts. 13 mm head inferred from a 1998 service view. "
                    "Flange, grip and pad estimated. Tapered seats use replacement references."
                    if not i
                    else "Register follows the hub study. Bore clearance and all attachment points inferred."
                ),
                (hand * 221, 0, 43),
                "susp" if not i else "rear",
                "hubs",
            )
            knuckle(hub, hand, i)
        front_arm(
            studio.part(
                "control." + tag,
                seat + " lower control arm",
                "frontSusp",
                "TC1834 taper comparison. Two-part arm, pivots and three rivet envelopes estimated.",
                (hand * 274, 0, -257),
                "susp",
                "gp02",
            ),
            hand,
        )
        rear_bearing(
            studio.part(
                "bearing." + tag,
                seat + " rear hub reference",
                "rearSusp",
                "512150 reference through the disc register. Rear stud seats and wheel pilot omitted.",
                (hand * 367, 0, 0),
                "hubs",
            ),
            hand,
        )
        back_links(
            studio.part(
                "links." + tag,
                seat + " rear links",
                "rearSusp",
                "Two transverse links, one trailing arm. Pivot lengths and toe adjustment estimated.",
                (hand * 208, 74, -313),
                "rear",
                "lateral",
                "gp02",
            ),
            hand,
        )
