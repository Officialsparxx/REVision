"""F-body rear wet sump reconstruction of GM service pan 12628771.

Profile depths measured from the upper rail. Local wall thicknesses and
contours are visual estimates, including the filter pocket and baffle.
"""

from math import cos, pi, sin, sqrt

from cad import axis
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol, BRepPrimAPI_MakeSphere
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Elips, gp_Pnt

from .datums import (
    COVER_FRONT,
    COVER_REAR,
    FLOOR,
    HEEL,
    INCH,
    PAN_EARS,
    PAN_FRONT,
    RAIL,
    RAIL_BLANK,
    RAIL_HOLES,
    REAR,
    SHALLOW,
    SHOULDER,
    SIDES,
    STEP,
    SUMP,
    TRANSFER,
)
from .kernel import X, Y, Z, box, cone, cut, cylinder, fillet_at, fuse, loft, prism, rect

TRANSITION = PAN_FRONT + 4.30 * INCH
FILTER = (122, REAR - 68)
FILTER_FACE = RAIL - 40
PAN_THREAD = 20
FILTER_THREAD = 22
# Photo estimates. The across-flats dimension is not a tool specification.
HEX_FLATS, HEX_HEIGHT = 24, 6
PROJECTION, ENGAGEMENT = 24, 13
LEVEL = (REAR - 148, RAIL - 71)
DRAIN = (REAR - 162, FLOOR + 16)
BAFFLE_Z = RAIL - 29


def front_relief(wall):
    """Oval on the first incline, rolled into both the inner and outer faces.

    Use an ellipsoid of revolution tangent to the incline, with an estimated
    4.2 mm rise normal to that plane. The raised inner surface follows the
    exact same profile 5 mm higher. Both poles lie below the shell.
    """
    major, minor, rise = 38, 18, 4.2
    gradient = (SHALLOW - SHOULDER) / 34
    run = 16
    height = (minor - rise) / sqrt(1 + gradient**2)
    x, y, z = 10, TRANSITION - 34 + run - gradient * height, SHALLOW - gradient * run - height + wall
    center = gp_Pnt(x, y, z)
    curve = gp_Elips(gp_Ax2(center, gp_Dir(*Z), gp_Dir(*X)), major, minor)
    arc = BRepBuilderAPI_MakeEdge(curve, 0, pi).Edge()
    chord = BRepBuilderAPI_MakeEdge(gp_Pnt(x - major, y, z), gp_Pnt(x + major, y, z)).Edge()
    wire = BRepBuilderAPI_MakeWire(arc, chord).Wire()
    face = BRepBuilderAPI_MakeFace(wire, True).Face()
    return BRepPrimAPI_MakeRevol(face, gp_Ax1(center, gp_Dir(*X))).Shape()


def underside(inner):
    """Stepped sump. Two profiles leave a continuous cast wall at the ramp."""
    wall = 5 if inner else 0
    start = PAN_FRONT + 7 + wall
    end = REAR - 8 - 2 * wall
    profile = [
        (start, RAIL + (9 if inner else -2), 4),
        (start, SHALLOW + wall, 9),
        (TRANSITION - 34, SHALLOW + wall, 24),
        (TRANSITION, SHOULDER + wall, 16),
        (SUMP + wall, STEP + wall, 8),
        (SUMP + 6 + wall, FLOOR + 12 + wall, 9),
        (SUMP + 28 + wall, FLOOR + wall, 10),
        (REAR - 154, FLOOR + wall, 24),
        (REAR - 122, FLOOR + 1 + wall, 10),
        (end, HEEL + wall, 9),
        (end, RAIL + (9 if inner else -2), 5),
    ]
    w = 108 - wall
    shell = prism(X, -w, w, profile)
    r = 2.4 if inner else 3.5
    shell = fillet_at(fillet_at(shell, X, w, r), X, -w, r)
    # Concave front scallop and the vertical recess for a screw-on filter.
    scallop = BRepPrimAPI_MakeSphere(gp_Pnt(118, TRANSITION + 15, RAIL - 65), 44 + wall).Shape()
    pocket = cylinder((*FILTER, FLOOR - 2), Z, 49 + wall, FILTER_FACE - FLOOR + 2 + wall)
    return cut(shell, scallop, pocket, front_relief(wall))


def perimeter():
    """Scalloped rail. Include the projecting front flange in the envelope."""
    p = PAN_FRONT
    outline = [
        (-89, p - 11),
        (-49, p - 11),
        (-41, p - 6),
        (86, p - 6),
        (96, p - 1),
        (119, p),
        (125, p + 16),
        (123, p + 65),
        (123, p + 121),
        (119, p + 172),
        (119, p + 211),
        (129, p + 220),
        (129, REAR - 153),
        (124, REAR - 139),
        # The registered gasket already reaches x~135 at 100 mm from
        # the rear. Carry the shoulder forward of the first port.
        (125, REAR - 113),
        (138, REAR - 102),
        (143, REAR - 91),
        (145, REAR - 76),
        (146, REAR - 43),
        (139, REAR - 36),
        (141, REAR - 13),
        (138, REAR),
        (-126, REAR),
        (-126, REAR - 27),
        (-121, REAR - 39),
        (-121, REAR - 117),
        (-130, REAR - 124),
        (-130, REAR - 208),
        (-120, REAR - 234),
        (-120, p + 162),
        (-125, p + 148),
        (-125, p + 28),
        (-115, p + 4),
    ]
    rim = prism(Z, RAIL - 7.5, RAIL, outline, 8)
    lands = []
    for x, y in RAIL_HOLES + COVER_FRONT + (RAIL_BLANK,):
        lands.append(cylinder((x, y, RAIL - 9), Z, 10.25, 9))
    for s in SIDES:
        lands.append(cylinder((s * 112, p + 61, RAIL - 19), Z, 8.5, 14))
    return fuse(rim, *lands)


def rear_face():
    """Webbing and cored pockets surround the two transmission lands."""
    plate = prism(
        Y,
        REAR - 16,
        REAR,
        [(-129, RAIL, 0), (-128, HEEL + 8), (-116, HEEL), (114, HEEL), (130, HEEL + 6), (130, RAIL, 0)],
        6,
    )
    cuts = [
        prism(Y, REAR - 8, REAR + 1, [(x, z) for x, z in rect(-82, 82, RAIL - 87, RAIL - 14)], 7),
        prism(
            Y,
            REAR - 9,
            REAR + 1,
            [(-74, RAIL - 123), (-71, RAIL - 103), (40, RAIL - 103), (60, RAIL - 122)],
            5,
        ),
    ]
    for s in SIDES:
        cuts.append(
            prism(
                Y,
                REAR - 11,
                REAR + 1,
                [
                    (s * x, z)
                    for x, z in [(103, RAIL - 13), (122, RAIL - 13), (122, RAIL - 91), (102, RAIL - 74)]
                ],
                4,
            )
        )
    plate = cut(plate, *cuts)
    lands = [cylinder((x, REAR - 32, z), Y, 15, 32) for x, z in PAN_EARS]
    return fuse(plate, *lands)


def side_details():
    ribs, drills = [], []
    for s in SIDES:
        # Buttresses at the sump break. Three stations carry the sloping wall.
        for y in (SUMP + 48, SUMP + 95, REAR - 109):
            rib = prism(
                Y,
                y - 2.8,
                y + 2.8,
                [
                    (s * x, z)
                    for x, z in [(99, RAIL - 4), (130, RAIL - 5), (108, FLOOR + 9), (101, FLOOR + 9)]
                ],
                2,
            )
            ribs.append(rib)
        # Small triangular stays between the sloping shelf and the flange.
        ribs.append(
            prism(
                X, s * 105, s * 111, [(SUMP - 54, RAIL - 7), (SUMP + 30, RAIL - 7), (SUMP + 30, RAIL - 66)], 3
            )
        )
        drills.append(cylinder((s * 112, PAN_FRONT + 61, RAIL - 20), Z, 3, 14))
    # Short cylindrical gallery feeding the level sender on the RH wall.
    y, z = LEVEL
    ribs += [
        cylinder((-140, y, z), X, 15, 39),
        prism(
            X,
            -124,
            -101,
            [(y - 33, RAIL - 7), (y + 33, RAIL - 7), (y + 29, FLOOR + 10), (y - 28, FLOOR + 8)],
            6,
        ),
    ]
    drills += [cylinder((-142, y, z), X, 10, 46)]
    # M12 drain, represented by a smooth nominal opening. No assumed bolt head.
    y, z = DRAIN
    ribs += [
        cylinder((94, y, z), X, 15.5, 33),
        cylinder((125, y, z), X, 13.5, 4),
        prism(X, 100, 121, [(y - 13, RAIL - 5), (y + 13, RAIL - 5), (y + 11, z), (y - 12, z)], 3),
    ]
    drills.append(cylinder((90, y, z), X, 6, 41))
    return ribs, drills


def filter_pad():
    x, y = FILTER
    support = cylinder((x, y, FILTER_FACE), Z, 40, 33)
    plate = prism(
        Z,
        FILTER_FACE + 6,
        RAIL - 8,
        [(87, y - 43), (122, y - 54), (165, y - 20), (165, y + 24), (133, y + 51), (90, y + 43)],
        10,
    )
    bosses = [cylinder((140, y + v, RAIL - 21), X, 9, 28) for v in (-27, 27)]
    adapter = cylinder((151, y, RAIL - 20), X, 13, 29)
    piece = fuse(support, plate, *bosses, adapter)
    # Recess and small end of the standpipe, smooth nominal diameter.
    drills = [
        cylinder((x, y, FILTER_FACE - 1), Z, PAN_THREAD / 2, 24),
        cylinder((x - 14, y + 15, FILTER_FACE + 3), Z, 6, 21),
        cylinder((158, y, RAIL - 20), X, 7, 24),
    ]
    drills += [cylinder((149, y + v, RAIL - 21), X, 3.5, 21) for v in (-27, 27)]
    return piece, drills


# Fastening tabs follow the narrow strip between the pickup and each wall.
# The central support is at the rear of the pickup recess.
BAFFLE_SUPPORT = ((87, SUMP + 24), (-87, SUMP + 24), (-87, REAR - 38), (87, REAR - 128), (10, SUMP + 146))
PRESSING = 1.5


def pedestals():
    """Raised seats under the removable baffle, including the middle boss."""
    pads, holes = [], []
    for x, y in BAFFLE_SUPPORT:
        foot = FLOOR + (2 if x == 10 else 27)
        height = BAFFLE_Z - PRESSING - foot
        pads.append(cone((x, y, foot), Z, 12, 8, height))
        if x != 10:
            s = 1 if x > 0 else -1
            pads.append(prism(X, s * 87, s * 105, rect(y - 5, y + 5, foot + 6, BAFFLE_Z - PRESSING - 1), 3))
        holes.append(cylinder((x, y, BAFFLE_Z - 15), Z, 2.5, 16))
    return pads, holes


def ramp():
    """Forked cast stays, offset on the two sides of the step."""
    stays, holes = [], []
    for s in SIDES:
        for x in (61, 84):
            a = s * x
            stays.append(
                prism(
                    X,
                    a - 2,
                    a + 2,
                    [
                        (SUMP - 36, STEP + 2),
                        (SUMP - 35, STEP + 9),
                        (SUMP + 3, RAIL - 18),
                        (SUMP + 13, RAIL - 18),
                        (SUMP + 13, STEP - 10),
                        (SUMP, STEP - 14),
                    ],
                    4,
                )
            )
            stays.append(cylinder((a, SUMP + 6, STEP - 12), Z, 6, RAIL - 17 - STEP + 12))
        stays.append(
            prism(
                Y,
                SUMP + 6,
                SUMP + 9,
                [
                    (s * x, z)
                    for x, z in [
                        (57, STEP - 14),
                        (57, RAIL - 20),
                        (87, RAIL - 20),
                        (106, RAIL - 44),
                        (106, STEP - 14),
                    ]
                ],
                3,
            )
        )
    return stays, holes


def baffle():
    """Rolled sump screen. The pickup recess has its own stepped opening."""
    y = SUMP
    z = BAFFLE_Z
    plate = prism(
        Z,
        z - PRESSING,
        z,
        [
            (-99, y + 14),
            (98, y + 14),
            (98, REAR - 24),
            (-99, REAR - 24),
            (-99, LEVEL[0] + 44),
            (-93, LEVEL[0] + 35),
            (-93, LEVEL[0] - 39),
            (-99, LEVEL[0] - 52),
        ],
        7,
    )
    # Form a shallow drawn recess with a flared wall.
    lower = rect(-51, 64, y + 27, y + 114)
    upper = rect(-58, 71, y + 20, y + 121)
    bowl = loft(Z, [(z - 8, lower), (z, upper)], 11)
    hollow = loft(Z, [(z - 8 + PRESSING, rect(-50, 63, y + 28, y + 113)), (z + 1, upper)], 11)
    plate = cut(fuse(plate, bowl), hollow)
    pickup = prism(
        Z,
        z - 9,
        z + 1,
        [
            (-34, y + 57),
            (-27, y + 42),
            (9, y + 37),
            (37, y + 39),
            (47, y + 52),
            (47, y + 88),
            (36, y + 96),
            (7, y + 96),
            (-13, y + 84),
            (-34, y + 89),
            (-44, y + 77),
            (-44, y + 61),
        ],
        11,
    )
    # Estimated stamped edge reliefs clear the two long cover columns.
    reliefs = [cylinder((x, y, z - 4), Z, 11.0, 8) for x, y in COVER_REAR]
    plate = cut(plate, pickup, cylinder((*FILTER, z - 11), Z, 58, 19), *reliefs)
    # Raised semicircular cover on the sender side, with a closed rounded end.
    a, b = LEVEL[0], z - 3

    def hood(r):
        # Both parameter poles stay below the trim plane. The sphere,
        # centre, gauge and outside surface are unchanged.
        return fuse(cylinder((-93, a, b), X, r, 57), BRepPrimAPI_MakeSphere(axis((-36, a, b), Y), r).Shape())

    arch = cut(hood(18), box(-100, 0, a - 24, a + 24, b - 20, z - PRESSING))
    plate = cut(fuse(plate, arch), hood(18 - PRESSING))
    # The small draw around the middle fastening is raised above the plate.
    x0, y0 = BAFFLE_SUPPORT[-1]
    boss = cone((x0, y0, z - 0.5), Z, 12, 7, 4.5)
    plate = fuse(plate, boss)
    holes = [cylinder((x, y, z - 3), Z, 3.6, 10) for x, y in BAFFLE_SUPPORT]
    return cut(plate, *holes)


def union():
    """Separate service adapter. The hex is visible in the underside view."""
    x, y = FILTER
    z = FILTER_FACE
    radius = HEX_FLATS / sqrt(3)
    corners = [(x + radius * cos(i * pi / 3), y + radius * sin(i * pi / 3)) for i in range(6)]
    body = prism(Z, z - HEX_HEIGHT, z, corners, 0.45)
    small, large = PAN_THREAD / 2, FILTER_THREAD / 2
    stem = cylinder((x, y, z), Z, small, ENGAGEMENT - 1)
    inner = cone((x, y, z + ENGAGEMENT - 1), Z, small, small - 1, 1)
    shank = cylinder((x, y, z - PROJECTION + 1), Z, large, PROJECTION - HEX_HEIGHT - 1)
    nose = cone((x, y, z - PROJECTION), Z, large - 1, large, 1)
    bore = cylinder((x, y, z - PROJECTION - 1), Z, 7, ENGAGEMENT + PROJECTION + 2)
    return cut(fuse(body, stem, inner, shank, nose), bore)


def pan(progress=lambda stage, model: None):
    ribs, holes = side_details()
    bracket, bores = filter_pad()
    holes += bores
    raw = fuse(underside(False), perimeter(), rear_face(), *ribs, bracket)
    progress("outer", raw)
    inner = underside(True)
    body = cut(raw, inner)
    # Carry the bosses down the rear wall after coring the sump. Cutting
    # through an already hollowed wall would leave the bores open on one side.
    columns = [cylinder((x, y, HEEL + 2), Z, 9, RAIL - HEEL - 2) for x, y in COVER_REAR]
    body = fuse(body, *columns)
    body = cut(body, cylinder((*FILTER, FILTER_FACE - 1), Z, 29, 14))
    body = fuse(body, cylinder((*FILTER, FILTER_FACE), Z, 17, 22))
    progress("open", body)
    stays, drills = ramp()
    seats, taps = pedestals()
    holes += drills + taps
    body = fuse(body, *stays, *seats)
    progress("webs", body)
    holes += [cylinder((x, y, RAIL - 22), Z, 4.5, 24) for x, y in RAIL_HOLES + COVER_FRONT]
    holes += [cylinder((x, y, HEEL - 3), Z, 3.4, RAIL - HEEL + 5) for x, y in COVER_REAR]
    holes += [cylinder((x, REAR - 28, z), Y, 4.3, 31) for x, z in PAN_EARS]
    for x, y in TRANSFER:
        holes.append(cylinder((x, y, RAIL - 14), Z, 7.5, 15))
        holes.append(cone((x, y, RAIL - 2), Z, 7.5, 10, 2.5))
    return cut(body, *holes)
