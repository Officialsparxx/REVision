"""Editable deep-skirt 12559378 study. All dimensions in millimetres.

This is a reconstruction of the visible casting, with open interfaces. The
inside of the water and oil circuits is deliberately not a fluid domain.
"""

from math import atan2, cos, pi, sin

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.GC import GC_MakeArcOfCircle
from OCP.gp import gp_Pnt, gp_Vec

from .datums import (
    BORE,
    CAM,
    CAM_SIZES,
    CAP_HALF,
    CAP_HOLES,
    CROSS_SEAT,
    CROSS_Z,
    CYLINDERS,
    DECK,
    DECK_BOLT,
    DOWEL_D,
    DOWELS,
    FRONT,
    INCH,
    LIFTER,
    LIFTER_PAIR,
    LINER_DEPTH,
    LINER_RADIUS,
    MAIN_BORE,
    MAINS,
    MOUNT_ANGLE,
    MOUNT_HOLES,
    MOUNT_N,
    MOUNT_U,
    MOUNT_Y,
    PITCH,
    R2,
    RAIL,
    RAIL_BLANK,
    RAIL_HOLES,
    REAR,
    REAR_BOLTS,
    SIDES,
    TRANSFER,
    bank,
    deck_point,
    pad_normal,
    pad_point,
    station,
)
from .kernel import (
    X,
    Y,
    Z,
    box,
    cone,
    cut,
    cylinder,
    fillet_at,
    fuse,
    prism,
    rect,
    rotate,
    step,
    translate,
)


def liner():
    """Separate cast-in sleeves preserve the nominal bore; no interference fit."""
    p, d = (0, 0, 0), Z
    a = step(p, d, -LINER_DEPTH)
    barrel = cylinder(a, d, LINER_RADIUS, LINER_DEPTH)
    return cut(
        barrel,
        cylinder(step(a, d, -1), d, BORE / 2, LINER_DEPTH + 2),
        cone(step(p, d, -0.6), d, BORE / 2, BORE / 2 + 0.9, 0.9),
    )


def deck_prism(side, y, start, end, outline, radius=0):
    """A pocket in bank coordinates, outlined by (u, distance from station)."""
    pts = [(side * u, y + v, *r) for u, v, *r in outline]
    return rotate(prism(Z, start, end, pts, radius), Y, side * pi / 4)


def deck_tool(side, u, y, depth, radius, allowance=2):
    return cylinder(deck_point(side, u, y, DECK - depth), bank(side), radius, depth + allowance)


def liner_seats(shape):
    drills = []
    for row in CYLINDERS:
        d, p = row["normal"], row["deckCenter"]
        drills.append(cylinder(step(p, d, -LINER_DEPTH), d, LINER_RADIUS, LINER_DEPTH + 2))
        drills.append(cylinder(step(p, d, -179), d, BORE / 2, 181 - LINER_DEPTH))
    return cut(shape, *drills)


def cross_bolts(y, half, r):
    return [cylinder((s * (half - 25), y, CROSS_Z), (s, 0, 0), r, 74) for s in SIDES]


def main_drills(y, z0, z1, r):
    return [cylinder((x, y, z0), Z, r, z1 - z0) for x in CAP_HOLES]


def cap_outline(end):
    cheek = 81
    foot = CAP_HALF
    overhang = foot - 3 if end else 89
    edge = [
        (cheek, 0, 0),
        (cheek + 2, -30, 4),
        (foot, -34, 4),
        (foot, -59, 2),
        (overhang, -60, 1),
        (78, -62, 2),
        (76, -63, 0),
    ]
    return edge + [(-x, z, r) for x, z, r in reversed(edge)]


def main_cap(style):
    """One local master per distinct section. The thrust web is wider."""
    y = 0
    half = 13.3 if style == "thrust" else 11.5
    cap = prism(Y, y - half, y + half, cap_outline(style == "end"))
    tools = main_drills(y, -70, 2, 5.6)
    for x in CAP_HOLES:
        tools.append(cone((x, y, -63.1), Z, 6.4, 5.6, 0.9))
    tools += cross_bolts(y, CAP_HALF, 3.4)
    tools.append(cylinder((0, y - 20, 0), Y, MAIN_BORE / 2, 40))
    # Bearing lock relief off the split line.
    tools.append(box(32, 36.5, y + half - 8.5, y + half - 4, -3.5, 1))
    return cut(cap, *tools)


def mirror(half):
    return half + [(-x, z, *r) for x, z, *r in reversed(half)]


def skirt():
    """Deck lands meet the valley rail at the same height on both banks."""
    upper, lower = deck_point(1, -116, 0), deck_point(1, 71, 0)
    half = [
        (135, RAIL, 0),
        (135, -59, 1.6),
        (119, -56, 4),
        (118, -14, 6),
        (128, -8, 4),
        (127, 41, 6),
        (199, 113, 8),
        (lower[0], lower[2], 2),
        (upper[0], upper[2], 1.2),
    ]
    return prism(Y, FRONT, REAR - 22, mirror(half))


def bottom_openings():
    # The five transverse webs separate these four crankcase bays.
    head = mirror([(112, RAIL - 5), (112, -12, 10), (108, 34, 12), (76, 71, 20), (40, 84, 14)])
    bays = []
    for i, (a, b) in enumerate(zip(MAINS, MAINS[1:])):
        left = a + (16 if i == 2 else 14)
        right = b - (16 if i == 1 else 14)
        bay = prism(Y, left, right, head, 6)
        if i == 3:
            # Keep the gallery land beside the fourth crank bay. A uniform
            # 112 mm opening would break into the near side of the ports
            # now located on the rail line. Depth and blend are estimates.
            x = TRANSFER[0][0]
            island = prism(
                Z, RAIL - 9, RAIL + 40, rect(x - 14, x + 16, TRANSFER[0][1] - 15, TRANSFER[1][1] + 15), 12
            )
            bay = cut(bay, fillet_at(island, Z, RAIL + 40, 4))
        bays.append(bay)
    return bays


def crankcase(shape):
    # Line boring follows the cap split, not any envelope or mesh boundary.
    shape = cut(shape, box(-CAP_HALF, CAP_HALF, FRONT - 2, REAR + 1, RAIL - 4, 0))
    shape = cut(shape, *bottom_openings())
    drills = [cylinder((0, FRONT - 2, 0), Y, MAIN_BORE / 2, REAR - FRONT + 4)]
    for y in MAINS:
        drills += main_drills(y, -1, 48, 4.3)
        drills += cross_bolts(y, CAP_HALF, 4.4)
        # Recesses are bored through the outer skirt after the rail lands.
        drills += [cylinder((s * CROSS_SEAT, y, CROSS_Z), (s, 0, 0), 9.5, 45) for s in SIDES]
    return cut(shape, *drills)


def cam_tunnel(shape):
    tools = []
    for i, (y, d) in enumerate(zip(MAINS, CAM_SIZES, strict=True)):
        start = FRONT - 1 if i == 0 else y - 23
        end = REAR + 1 if i == 4 else y + 23
        tools.append(cylinder((0, start, CAM), Y, d / 2, end - start))
    for a, b in zip(MAINS, MAINS[1:]):
        tools.append(cylinder((0, a + 12, CAM), Y, 34, b - a - 24))
    return cut(shape, *tools)


def valley(shape):
    """Hollow V with transverse walls and twin raised Gen III sensor bosses."""
    inside = mirror([(71, 256), (70, 230, 7), (28, 186, 9), (24, 166, 4)])
    shape = cut(shape, prism(Y, FRONT + 18, REAR - 48, inside, 7))
    # Each pair projects diagonally down toward the central cam gallery.
    ribs = []
    for y in MAINS[1:4]:
        ribs += [
            prism(
                Y,
                y - 12,
                y + 12,
                [(s * x, z) for x, z in [(15, 159), (15, 189), (71, 228), (71, 209), (46, 161)]],
                4,
            )
            for s in SIDES
        ]
    fittings, holes = [], []
    for y in (MAINS[1], MAINS[3]):
        fittings += [cone((0, y, 160), Z, 22, 15, 20), cylinder((0, y, 178), Z, 12, 20)]
        holes += [cylinder((0, y, 175), Z, 4.2, 25), cone((0, y, 196), Z, 4.2, 6.2, 2.1)]
    for i in range(5):
        y = MAINS[i]
        for s in SIDES:
            fittings.append(cylinder((s * 71, y, 224), Z, 13, deck_point(1, -116, 0)[2] - 224))
            holes.append(cylinder((s * 71, y, 228), Z, 3.1, 26))
    return cut(fuse(shape, *ribs, *fittings), *holes)


SLOT_R, SLOT_HALF = 58.5, 2.65
START_ANGLE = 25 * pi / 180


def window_tool(s, y, across, arcs):
    """Trimmed analytic arcs on the deck. Only the opening and throat are inferred."""
    wire = BRepBuilderAPI_MakeWire()
    for arc in arcs:
        pts = [gp_Pnt(*deck_point(s, across * u, y + v, DECK - 31)) for u, v in arc]
        wire.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*pts).Value()).Edge())
    face = BRepBuilderAPI_MakeFace(wire.Wire(), True).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(*bank(s)).Multiplied(33)).Shape()


def end_window(s, y, across, along):
    """Single crescent at each end of a row of bores."""
    a, b = START_ANGLE, 70 * pi / 180
    r, h = SLOT_R, SLOT_HALF

    def p(theta, radius, tangent=0):
        return (
            radius * cos(theta) - tangent * sin(theta),
            along * (radius * sin(theta) + tangent * cos(theta)),
        )

    inner, outer = r - h, r + h
    return window_tool(
        s,
        y,
        across,
        (
            (p(a, inner), p((a + b) / 2, inner), p(b, inner)),
            (p(b, inner), p(b, r, h), p(b, outer)),
            (p(b, outer), p((a + b) / 2, outer), p(a, outer)),
            (p(a, outer), p(a, r, -h), p(a, inner)),
        ),
    )


def paired_window(s, y, across):
    """Two crescents sharing a tangent waist alongside a head fastener."""
    half, theta = PITCH / 2, START_ANGLE

    def reflect(point):
        return point[0], PITCH - point[1]

    def path(radius, waist):
        # A circular blend centred on the bisector touches both bore arcs.
        fillet = (half**2 + waist**2 - radius**2) / (2 * (radius - waist))
        angle = atan2(half, waist + fillet)
        p, q, t = [(radius * cos(a), radius * sin(a)) for a in (theta, (theta + angle) / 2, angle)]
        return [(p, q, t), (t, (waist, half), reflect(t)), (reflect(t), reflect(q), reflect(p))]

    inner, outer = path(SLOT_R - SLOT_HALF, 26), path(SLOT_R + SLOT_HALF, 39)
    a, b = inner[0][0], outer[0][0]
    c = (SLOT_R * cos(theta) + SLOT_HALF * sin(theta), SLOT_R * sin(theta) - SLOT_HALF * cos(theta))
    arcs = [*inner, (reflect(a), reflect(c), reflect(b)), *(arc[::-1] for arc in outer[::-1]), (b, c, a)]
    return window_tool(s, y, across, arcs)


def tray_recess(s, y):
    """One opening spans two adjacent cylinders with a short internal bridge."""
    center = y + PITCH / 2
    opening = deck_prism(s, center, 160, DECK + 2, rect(-109, -62, -PITCH / 2 - 44, PITCH / 2 + 44), 8)
    # The two screw pads do not sit at the same height. Leave a full-height
    # land on the valley rail, then a separate lower boss for the guide tray.
    post = cylinder(deck_point(s, -106, center, 153), bank(s), 8.4, 90)
    seat = cylinder(deck_point(s, -85, center, 150), bank(s), 9, 58)
    lip = deck_prism(s, center, 152, 202, rect(-103, -63, -4, 4), 2)
    foot = deck_prism(s, center, 151, 186, rect(-110, -62, -7, 7), 3)
    return cut(opening, post, seat, lip, foot)


def machine_decks(shape):
    windows, galleries, drills, lifters = [], [], [], []
    for s in SIDES:
        for i in (0, 2):
            galleries.append(tray_recess(s, station(s, i)))
        # Small end drains are offset from the M11 head fastener columns.
        for i, dy in ((0, -1), (3, 1)):
            v = station(s, i) + dy * 61
            galleries.append(
                deck_prism(s, v, 185, DECK + 2, [(-86, -10), (-63, -11), (-61, 9), (-81, 10)], 4.5)
            )
        for i in range(4):
            y = station(s, i)
            for a in SIDES:
                if i == 0:
                    windows.append(end_window(s, y, a, -1))
                if i == 3:
                    windows.append(end_window(s, y, a, 1))
                else:
                    windows.append(paired_window(s, y, a))
            for offset in LIFTER_PAIR[s]:
                v = y - PITCH / 2 + offset * INCH
                u = -CAM / R2
                lifters.append(cylinder(deck_point(s, u, v, CAM / R2), bank(s), LIFTER / 2, 82))
                lifters.append(cone(deck_point(s, u, v, 158), bank(s), LIFTER / 2, LIFTER / 2 + 2.6, 2.6))
        for i in range(5):
            v = station(s, i) - PITCH / 2
            for a in SIDES:
                u = a * DECK_BOLT
                # Nominal M11 and M8 designations do not specify tap depths.
                drills.append(deck_tool(s, u, v, 89 if 0 < i < 4 else 57, 5.0))
                drills.append(
                    deck_tool(
                        s, u, v, 14 if a == 1 and i in (0, 4) else 2, 7.85 if a == 1 and i in (0, 4) else 5.8
                    )
                )
            drills.append(deck_tool(s, -106, v, 20, 3.4))
            drills.append(deck_tool(s, -106, v, 1.4, 4.35))
            if i in (1, 3):
                drills.append(deck_tool(s, -85, v, 68, 3.2))
    shape = cut(shape, *galleries)
    shape = cut(shape, *lifters)
    shape = cut(shape, *windows)
    return cut(shape, *drills)


def front_wall(shape):
    """Front view. The two banks do not share a reflected rib layout."""
    cheeks, pockets, pads, holes = [], [], [], []
    for side in SIDES:

        def panel(outline, depth, radius=4):
            return prism(Y, FRONT, FRONT + depth, [(side * a, b) for a, b in outline], radius)

        cheek = [(88, 35), (139, 28), (216, 77), (222, 108), (192, 133), (126, 186), (94, 151)]
        cheeks.append(panel(cheek, 18))
        # Bosses and bridge between the tall front lands and the exhaust side.
        x, z = (220, 82) if side == 1 else (220, 89)
        cheeks.append(cylinder((side * x, FRONT, z), Y, 10, 22))
        if side == 1:
            holes.append(cylinder((side * x, FRONT - 1, z), Y, 4.3, 24))
            # The small offset ear grows out of the pan-rail return. It
            # projects beyond the recessed cross-bolt wall behind the face.
            cheeks.append(
                panel([(107, -60), (134, -62), (149, -43), (148, -32), (129, -17), (109, -14)], 18, 5)
            )
            cheeks.append(cylinder((142, FRONT, -38), Y, 11, 22))
            holes.append(cylinder((142, FRONT - 1, -38), Y, 4.3, 24))
            bowl = [
                (101, 70),
                (119, 80),
                (138, 69),
                (143, 48),
                (211, 99),
                (165, 160),
                (134, 137),
                (109, 136),
                (101, 126),
            ]
        else:
            bowl = [
                (102, 59),
                (121, 48),
                (127, 30),
                (214, 97),
                (194, 103),
                (189, 135),
                (163, 161),
                (134, 139),
                (104, 130),
            ]
        pockets.append(prism(Y, FRONT - 1, FRONT + 16, [(side * a, b) for a, b in bowl], 7))
        # Circular and rectangular coolant interfaces are different features.
        holes.append(cylinder((side * 98, FRONT - 1, 204), Y, 15, 23))
        port = prism(Y, FRONT - 1, FRONT + 21, rect(-16, 16, -10, 10), 4)
        holes.append(translate(rotate(port, Y, -side * pi / 4), (side * 123, 0, 165)))
        for u, v in [
            (49, 243),
            (96, 232),
            (139, 185),
            (100, 149),
            (82, 171),
            (101, 59),
            (87 if side == 1 else 81, 29 if side == 1 else 21),
            (93, -11),
            (121, -38),
            (27, 40),
        ]:
            holes.append(cylinder((side * u, FRONT - 1, v), Y, 3.5, 21))

    for a, b in [(126, 56), (156, 61)]:
        pads.append(
            prism(
                Y, FRONT + 4, FRONT + 19, [(-a, b), (-a - 5, b + 2), (-a - 47, b + 48), (-a - 43, b + 52)], 1
            )
        )
    for x, z, r in [(154, 91, 14), (139, 120, 11), (119, 89, 12), (118, 118, 9)]:
        pads.append(cylinder((x, FRONT + 8, z), Y, r, 11))

    # Recess for chain and oil pump. The retention plate has its own pad.
    recess = mirror([(65, 35), (86, 52), (90, 132), (67, 177), (68, 221), (45, 223), (29, 240)])
    pockets.append(prism(Y, FRONT - 2, FRONT + 17, recess, 8))
    boss = mirror([(14, 84), (43, 99), (61, 115), (63, 136), (47, 150), (11, 159), (7, 174)])

    pads.append(prism(Y, FRONT + 7, FRONT + 20, boss, 9))
    pads.append(cylinder((0, FRONT + 7, CAM), Y, 40, 15))
    for x, z in [(0, 84), (49, 132), (-49, 132), (0, 171)]:
        pads.append(cylinder((x, FRONT + 7, z), Y, 10, 13))
        holes.append(cylinder((x, FRONT + 6, z), Y, 3.4, 20))
    for x, z, r in [(-49, 159, 7), (51, 159, 7), (-12, 61, 11), (116, -7, 8), (126, 63, 6)]:
        holes.append(cylinder((x, FRONT - 1, z), Y, r, 36))
    # Reconstruct the visible mouth only. Do not carry the unmeasured oil
    # gallery into the front bearing split behind it.
    holes.append(cylinder((73, FRONT - 1, 7.5), Y, 7, 22))
    # See-through top drain in the timing recess.
    holes.append(prism(Y, FRONT + 11, FRONT + 33, mirror([(30, 184), (34, 202), (19, 217)]), 9))
    casting = cut(fuse(shape, *cheeks), *pockets)
    return cut(fuse(casting, *pads), *holes)


def rear_wall(shape):
    """Rear webs based on the LS1 rear cover view, with a recessed centre."""
    outline = mirror(
        [(116, -8), (204, -7), (211, 8), (210, 67), (205, 114), (142, 157), (87, 194), (14, 237)]
    )

    bell = prism(Y, REAR - 31, REAR, outline, 8)
    center = mirror([(131, -22), (130, 21), (85, 72), (57, 123), (89, 173), (68, 191), (16, 216)])
    bell = cut(bell, prism(Y, REAR - 34, REAR + 2, center, 10))
    ribs, holes, basins = [], [], []
    for s in SIDES:
        for poly in [
            [(84, 132), (135, 151), (192, 111), (124, 53), (73, 99)],
            [(143, 48), (186, 88), (193, 18), (157, 19)],
            [(28, 209), (78, 187), (67, 224), (33, 233)],
        ]:
            basins.append(prism(Y, REAR - 17, REAR + 1, [(s * x, z) for x, z in poly], 6))
        ribs.append(
            prism(
                Y,
                REAR - 20,
                REAR - 3,
                [(s * x, z) for x, z in [(119, 42), (126, 37), (187, 103), (178, 113)]],
                3,
            )
        )
        ribs.append(
            prism(
                Y,
                REAR - 23,
                REAR - 5,
                [(s * x, z) for x, z in [(102, 33), (111, 29), (204, 57), (200, 66)]],
                2,
            )
        )
        for x, z, r in [
            (114, -30, 3.5),
            (109, 32, 3.5),
            (77, 67, 3.5),
            (44, 114, 3.5),
            (64, 159, 3.5),
            (26, 179, 3.5),
        ]:
            holes.append(cylinder((s * x, REAR - 45, z), Y, r, 26))
            ribs.append(cylinder((s * x, REAR - 30, z), Y, 10, 9))
    bell = cut(bell, *basins)

    # Upper oil-transfer recess above the cam on the later Gen III rear wall.
    for x, z in REAR_BOLTS + DOWELS:
        r = 16 if (x, z) in DOWELS else 13
        ribs.append(cylinder((x, REAR - 27, z), Y, r, 27))
        bore = DOWEL_D / 2 if (x, z) in DOWELS else 4.3
        holes.append(cylinder((x, REAR - 24, z), Y, bore, 26))
        holes.append(cone((x, REAR - 1, z), Y, bore, bore + 2, 2))
    holes.append(
        prism(
            Y,
            REAR - 40,
            REAR - 20,
            mirror([(39, 145), (55, 149), (56, 161), (44, 168), (18, 169), (11, 159)]),
            4,
        )
    )
    casting = fuse(shape, bell, *ribs)
    return cut(casting, *holes)


def casting_ribs(s):
    """As-cast skirt reinforcement. The two rows of mounting pads follow the bank."""
    ribs, holes = [], []

    def web(u0, u1, outline, r):
        return rotate(prism(X, s * u0, s * u1, outline, r), Y, s * MOUNT_ANGLE)

    normal = pad_normal(s)
    for y in MAINS:
        # Deep bosses either side of the web with a radiused scallop.
        bulge = prism(
            X,
            s * 112,
            s * 130,
            [
                (y - 35, -60),
                (y - 30, -34),
                (y - 12, -24),
                (min(y + 21, REAR - 19), -26),
                (min(y + 37, REAR - 14), -60),
            ],
            11,
        )
        ribs.append(fillet_at(bulge, X, s * 130, 5))
        ribs.append(cylinder((s * 116, y, CROSS_Z), (s, 0, 0), 13.5, 17))
    # The long ledge runs above the cross bolts and below the inclined pedestals.
    ribs.append(prism(X, s * 115, s * 134, rect(FRONT + 16, REAR - 53, -12, -5), 3))
    # Convex walls below each deck, with flash-line ribs from the shoulder.
    for i in range(4):
        y = station(s, i)
        # Carry the root past the RH drain instead of ending tangent to
        # its 18 mm boss at n=121. Keep the shoulder fixed at n=224.
        ribs.append(cylinder(deck_point(s, 0, y, 119), bank(s), 66, 105))
        ribs.append(web(56, 69, rect(y - 49, y - 44, 127, 227), 1.5))
    for dz in (-39, 39):
        n = MOUNT_N + dz
        ribs.append(
            web(
                54,
                MOUNT_U - 2,
                [
                    (MOUNT_Y - 85, n),
                    (MOUNT_Y - 55, n - 8),
                    (MOUNT_Y + 64, n - 6),
                    (MOUNT_Y + 135, n),
                    (MOUNT_Y + 64, n + 6),
                    (MOUNT_Y - 54, n + 8),
                ],
                3,
            )
        )

    for dy in (-56, 56):
        y = MOUNT_Y + dy
        ribs.append(web(55, MOUNT_U - 4, [(y - 3, 91), (y - 3, 219), (y + 4, 221), (y + 4, 100)], 2))
    for dy, dz in MOUNT_HOLES:
        ribs.append(cone(pad_point(s, dy, dz, -36), normal, 18, 12, 36))
        ribs.append(cylinder(pad_point(s, dy, dz, -5), normal, 13, 5))
        holes.append(cylinder(pad_point(s, dy, dz, -27), normal, 4.3, 30))
        holes.append(cone(pad_point(s, dy, dz, -1.4), normal, 4.3, 6.2, 1.9))
    for y, n, r in [(-45, 176, 10), (-3, 173, 11), (MAINS[3], 186, 12)]:
        ribs.append(cylinder(deck_point(s, 54, y, n), normal, r, 37))
        holes.append(cylinder(deck_point(s, 68, y, n), normal, 4.3, 25))
    if s < 0:
        # RH crank sensor boss and coolant drain. The starter itself is absent.
        ribs.append(web(54, 80, rect(REAR - 56, REAR - 25, 99, 133), 8))
        ribs.append(cylinder(deck_point(s, 54, REAR - 93, 139), normal, 18, 17))
        holes.append(cylinder(deck_point(s, 59, REAR - 93, 139), normal, 12, 19))
        holes.append(cylinder(deck_point(s, 59, REAR - 38, 117), normal, 9.5, 25))
    else:
        ribs.append(cylinder(deck_point(s, 55, 18, 165), normal, 18, 26))
        holes.append(cylinder(deck_point(s, 61, 18, 165), normal, 10, 23))
    return ribs, holes


def rail_lands(shape):
    # Left rear carries the filter transfer. The two ports are not fasteners.
    land = prism(
        Z,
        RAIL,
        RAIL + 22,
        [
            (105, REAR - 128),
            (129, REAR - 128),
            (129, REAR - 113),
            (138, REAR - 103),
            (143, REAR - 91),
            (143, REAR - 51),
            (142, REAR - 28),
            (143, REAR - 9),
            (122, REAR - 8),
            (113, REAR - 20),
            (106, REAR - 22),
        ],
        7,
    )
    bosses = [cylinder((x, y, RAIL), Z, 10.5, 19) for x, y in RAIL_HOLES + (RAIL_BLANK,)]
    # A thickened return encloses the mouths above the outer shelf.
    # The footprint follows the two rail ports and the narrower return
    # visible on the early block. Its height, radii and stops are estimates.
    x = TRANSFER[0][0]
    return_pad = prism(
        Z, RAIL + 16, RAIL + 40,
        rect(x - 13, x + 15, TRANSFER[0][1] - 14, TRANSFER[1][1] + 14), 12
    )
    shape = fuse(shape, land, fillet_at(return_pad, Z, RAIL + 40, 4), *bosses)
    holes = [cylinder((x, y, RAIL - 1), Z, 3.4, 22) for x, y in RAIL_HOLES]
    holes += [cone((x, y, RAIL - 0.1), Z, 4.6, 3.4, 1.2) for x, y in RAIL_HOLES]
    holes += [cylinder((x, y, RAIL - 1), Z, 7.5, 33) for x, y in TRANSFER]
    return cut(shape, *holes)


def casting(progress=lambda stage, model: None):
    """Keep the casting as one connected solid. Split out service parts below."""
    shape = skirt()
    for s in SIDES:
        ribs, holes = casting_ribs(s)
        shape = cut(fuse(shape, *ribs), *holes)
        progress(f"side {s}", shape)
    # Drill after the front ear joins the skirt. The web otherwise fills the
    # first left pan-rail hole about 5 mm above the seat.
    for feature in (
        front_wall,
        rear_wall,
        rail_lands,
        crankcase,
        valley,
        cam_tunnel,
        liner_seats,
        machine_decks,
    ):
        shape = feature(shape)
        progress(feature.__name__, shape)
    return shape
