"""1386-212-005 family clutch housing. Front face at REAR, axis +Y.

The foundry mark in the three registered views ends in 905. Do not interpret
a listing cross-reference as a checked interchange with a particular gearbox.
"""

from bisect import bisect_right
from math import atan2, cos, exp, hypot, pi, sin

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.gp import gp_Pnt
from OCP.TColgp import TColgp_HArray1OfPnt
from OCP.TColStd import TColStd_HArray1OfReal

from .datums import BELL_DEPTH, DOWEL_D, DOWELS, EAR, GEAR_BOLTS, GEAR_PINS, PAN_EARS, REAR, REAR_BOLTS
from .kernel import Y, box, cone, cut, cylinder, fillet_at, fuse, prism, require

END = REAR + BELL_DEPTH

# Section knots sampled around the aft rim in the photographed rear view, mm.
# A closed interpolant, with offset stations along Y, gives a continuous casting
# wall. Plane and axial cuts below independently define the machined interfaces.
CROWN = [
    (8, 146),
    (55, 140),
    (82, 134),
    (102, 111),
    (126, 79),
    (147, 48),
    (154, 25),
    (151, 2),
    (148, -25),
    (144, -64),
    (140, -105),
    (135, -131),
    (114, -149),
    (82, -157),
    (52, -170),
    (11, -175),
    (-28, -172),
    (-69, -165),
    (-97, -143),
    (-122, -116),
    (-144, -84),
    (-154, -56),
    (-156, -28),
    (-154, 8),
    (-151, 44),
    (-126, 80),
    (-102, 110),
    (-82, 127),
    (-58, 144),
    (-24, 146),
]

# Flanges are different profiles. Positive X is at the reader's left from aft.
ENGINE_LIP = [
    (0, 244),
    (50, 214),
    (78, 195),
    (100, 190),
    (113, 184),
    (124, 164),
    (171, 130),
    (198, 121),
    (210, 110),
    (211, 66),
    (208, 5),
    (208, -32),
    (184, -86),
    (147, -139),
    (113, -179),
    (43, -192),
    (-25, -196),
    (-85, -185),
    (-116, -182),
    (-124, -164),
    (-158, -116),
    (-176, -105),
    (-195, -101),
    (-215, -89),
    (-227, -77),
    (-234, -60),
    (-232, -43),
    (-225, -28),
    (-214, -16),
    (-208, -4),
    (-210, 100),
    (-205, 122),
    (-181, 123),
    (-156, 136),
    (-101, 170),
    (-38, 214),
]
GEAR_LIP = [
    (12, 147),
    (82, 136),
    (132, 69),
    (154, 36),
    (159, 17),
    (151, 1),
    (148, -45),
    (139, -132),
    (122, -150),
    (104, -156),
    (68, -165),
    (48, -179),
    (3, -178),
    (-73, -169),
    (-90, -152),
    (-148, -84),
    (-155, -60),
    (-158, -31),
    (-153, 52),
    (-89, 118),
    (-60, 147),
]
GEAR_OPENING = [
    (11, 136),
    (77, 127),
    (89, 111),
    (88, 94),
    (104, 86),
    (133, 51),
    (137, 39),
    (130, 32),
    (129, 7),
    (137, 0),
    (138, -28),
    (127, -123),
    (111, -129),
    (85, -144),
    (36, -148),
    (23, -164),
    (-12, -167),
    (-52, -159),
    (-63, -145),
    (-93, -140),
    (-138, -81),
    (-130, -63),
    (-130, -49),
    (-145, -27),
    (-146, 7),
    (-130, 24),
    (-126, 38),
    (-127, 63),
    (-98, 100),
    (-76, 104),
    (-70, 118),
    (-53, 136),
]


# Angular correspondence is fixed through all four circumferential stations.
# Shallow, rounded crests blend into the casting at each photographed rib.
# Angles in radians use the crank axis and run from the crown toward LH.
def shoulder(theta):
    def rise(a, half, height):
        return height * exp(-(((theta - a) / half) ** 2))

    t = abs(theta)
    return (
        rise(0, 0.147, 29)
        + rise(0.53, 0.105, 8)
        + 12 * exp(-(((t - 1.08) / 0.085) ** 2))
        + 8 * exp(-(((t - 1.28) / 0.117) ** 2))
        + 5 * exp(-(((t - 2.58) / 0.114) ** 2))
    )


def casting_wall(inside):
    """Continuous flank with a starter pocket, arched roof and blended stays."""
    wall = BRepOffsetAPI_ThruSections(True, False, 1e-6)
    wall.CheckCompatibility(False)
    wall.SetMaxDegree(3)
    # At the back, the shell follows the machined rim. Interpolate at
    # common angles so the ridges retain their clocking through the taper.
    edge = sorted((atan2(x, z), hypot(x, z)) for x, z in CROWN)
    edge.insert(0, (edge[-1][0] - 2 * pi, edge[-1][1]))
    edge.append((edge[1][0] + 2 * pi, edge[1][1]))
    # End on the flange planes. Cutting across an already finished periodic
    # skin at these planes approximates the whole rim as an intersection.
    stations = [
        (0, 0, 1, 0) if inside else (12, 0.014, 0.96, 0.91),
        (39, 0.073, 0.78, 0.65),
        (89, 0.50, 0.27, 0.18),
        (BELL_DEPTH - 12, 1, 0, 0),
    ]
    count = 72
    parameters = TColStd_HArray1OfReal(1, count + 1)
    for i in range(count + 1):
        parameters.SetValue(i + 1, -pi + 2 * pi * i / count)
    for t, mix, starter, crest in stations:
        pts = TColgp_HArray1OfPnt(1, count)
        for i in range(1, count + 1):
            theta = parameters.Value(i)
            index = bisect_right(edge, (theta, float("inf")))
            a, u = edge[index - 1]
            b, v = edge[index]
            aft = u + (v - u) * (theta - a) / (b - a)
            r = 192 * (1 - mix) + aft * mix + 36.5 * starter * exp(-(((theta + 1.87) / 0.212) ** 2))
            if inside:
                r -= 8
            else:
                r += crest * shoulder(theta)
            pts.SetValue(i, gp_Pnt(r * sin(theta), REAR + t, r * cos(theta)))
        spline = GeomAPI_Interpolate(pts, parameters, True, 1e-6)
        spline.Perform()
        require(spline.IsDone(), "Bell section interpolation failed")
        # Retain the periodic interpolant, with trimmed boundaries every
        # 30 degrees. Shorter parameter intervals localize the curves used
        # for the drilled and relieved bolt lugs on STEP transfer.
        wire = BRepBuilderAPI_MakeWire()
        for first in range(1, count + 1, 6):
            arc = spline.Curve().Copy()
            arc.Segment(parameters.Value(first), parameters.Value(first + 6))
            wire.Add(BRepBuilderAPI_MakeEdge(arc).Edge())
        require(wire.IsDone(), "Open housing section")
        wall.AddWire(wire.Wire())
    wall.Build()
    require(wall.IsDone(), "Bell wall construction failed")
    return wall.Shape()


def housing():
    ears = REAR_BOLTS + PAN_EARS
    front = prism(Y, REAR, REAR + 12, ENGINE_LIP, 10)
    # The casting reaches beyond the local lands. Bore the throat after adding
    # the web so that the pocket has a continuous internal surface.
    # Two small rectangular lugs between the side fasteners.
    # They are visible in photos 3–5. Their section is a visual estimate.
    pads = [fillet_at(box(a, a + 9, REAR + 8, REAR + 29, 77, 87), Y, REAR + 29, 1) for a in (-208, 199)]
    front = fuse(
        front,
        *pads,
        *(cylinder((x, REAR, z), Y, 13, EAR) for x, z in ears),
        *(cylinder((x, REAR, z), Y, 14, EAR + 4) for x, z in DOWELS),
    )
    barrel = fuse(front, casting_wall(False))
    barrel = cut(barrel, casting_wall(True))
    lip = prism(Y, END - 12, END, GEAR_LIP, 11)
    lip = cut(lip, prism(Y, END - 14, END + 2, GEAR_OPENING, 12))
    # Thick pads visible on the inside face serve the tapped holes and dowels.
    lip = fuse(lip, *(cone((x, END - 23, z), Y, 9, 12, 23) for x, z in GEAR_BOLTS + GEAR_PINS))
    body = fuse(barrel, lip)
    # Two openings for hydraulic lines at the gearbox edge and paired flats.
    body = cut(
        body,
        prism(Y, END - 15, END + 2, [(109, 62), (136, 44), (174, 69), (140, 94)], 2),
        prism(Y, END - 15, END + 2, [(127, -29), (171, -27), (174, 1), (125, -1)], 2),
        box(135, 172, END - 1.1, END + 2, -1.5, 15),
        box(-175, -132, END - 1.1, END + 2, 18, 36),
    )
    # Cylindrical studies only, no helical threads or installed hardware.
    cuts = []
    for x, z in ears:
        cuts += [
            cylinder((x, REAR - 1, z), Y, 5.65, EAR + 3),
            cylinder((x, REAR + EAR, z), Y, 12, BELL_DEPTH),
        ]
    for x, z in DOWELS:
        cuts.append(cylinder((x, REAR - 1, z), Y, DOWEL_D / 2, 14))
    for x, z in GEAR_BOLTS + GEAR_PINS:
        rad = 5 if (x, z) in GEAR_PINS else 4.3
        cuts += [cylinder((x, END - 28, z), Y, rad, 30), cone((x, END - 1.35, z), Y, rad, rad + 1.55, 1.55)]
    return cut(body, *cuts)
