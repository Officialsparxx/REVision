"""Neutral upper door trim and power switch variants. Profile from M4907 p19 and p20.

Build the shared sculpt once. Only the left control plate receives the DG7
control and the second window switch. No inferred latch rods or fasteners.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from cabin.riviera97.surfaces import rounded
from vehicles.gp97.assembly.craft import X, Y, Z, face_at

from . import shape
from .cabin import C, emit, piece, seating
from .panels import outline, paired
from .sides import LEAD, TRAIL
from .trim import relief, speaker


def belt(y):
    return shape.glass()[0](y)[..., 2]


def door_skin(part):
    """Close the cabin up to the window ledge. End returns stop inside the outer panel."""
    height = np.linspace(-47, 590, 121)[:, None]
    y = (LEAD(height) + 27) + np.linspace(0, 1, 224) * (TRAIL(height) - LEAD(height) - 58)
    z = -47 + (height + 47) / 637 * (belt(y) + 1.35 + 47)
    x = PchipInterpolator([-47, -8, 98, 230, 335, 457, 527, 620],
                          [816, 790, 789, 781, 773, 779, 792, 834])(z)
    q = np.stack((x, y, z), axis=-1)
    part.patch("sand", q, -X, label="Door inner molding")
    for edge, normal, name in [(q[:, 0], -Y, "Leading edge"), (q[:, -1], Y, "Trailing edge"),
                               (q[0], -Z, "Lower edge")]:
        lip = edge + [42, 0, 0]
        part.patch("sand", [edge, edge + [6, 0, 0] + 7 * normal, lip + 7 * normal], normal, label=name)
        part.patch("paint", [lip + 7 * normal, lip + 13 * normal + 8 * X, lip + 26 * normal + 15 * X],
                   normal, label="Painted door return")
    border = q[-1]
    edge = shape.glass()[0](border[:, 1])
    part.patch("trim", [border, border + [8, 0, 4.4], edge - [13, 0, 1.5]], Z, label="Window shelf")
    part.pipe("seal", edge - [10, 0, -2.4], 6.21, 17, label="Felt wiper")


def soft(part):
    """Use the W3 shoulder section through the seating reference station as a design constraint."""
    _, station, h = seating()
    heights = h + np.array([-42, 108, 171, 206, 250, 305, 353, 390, 423, 461, 530])
    toward = C["frontShoulder"] / 2
    left = PchipInterpolator(heights, [763, 767, 759, 743, 733, toward, 732, 741, 757, 784, 815])

    def facing(y, z):
        return left(z) + 0.00006 * (y - station)**2

    y = np.linspace(1205, 1993, 19)
    top = np.c_[y, belt(y) - 8]
    panel = sh.Polygon(np.vstack(([1331, 293], [2000, 298], [2009, 434], top[::-1], [1218, 513])))
    panel = panel.buffer(-13).buffer(13)
    relief(part, panel, "Neutral upholstered insert", "leather", facing, 53, 10, 5)
    # Ebony forward molding, sweeping up behind the switches.
    front = sh.Polygon([(722, 497), (753, 542), (1211, belt(1211) - 7), (1329, 296), (1121, 273),
                        (779, 211), (666, 198), (667, 336), (687, 454)])
    front = front.buffer(-18).buffer(18)

    def leading(y, z):
        return 749 + 49 * ((z - 343) / 233) ** 2 + 35 * np.exp(-((y - 689) / 172) ** 2)

    relief(part, front, "Forward ebony insert", "dash", leading, 44, 12, 5)
    part.pipe("trim", [[737, 744, 544], [761, 869, 546], [771, 1029, 547], [777, 1207, belt(1207) - 9]],
              4.6, 12, step=5, label="Front finish line")


def armrest(part):
    _, station, h = seating()
    inside = C["frontHip"] / 2
    dz = h + 65
    # A smaller through-section at the rail ends retains the rounded shoulder.
    stations = [
        (1035, 302, -33, 15, 12), (1047, 291, -37, 26, 26), (1086, 250, -28, 46, 35),
        (1135, 230, -16, 57, 49), (1240, 227, -7, 53, 52), (1368, dz + 9, -1, 54, 56),
        (station, dz, 0, 55, 59), (1697, dz + 3, -4, 55, 57),
        (1920, dz + 11, -9, 53, 52), (1990, dz + 17, -29, 40, 46),
        (2014, dz + 16, -56, 19, 32),
    ]
    section = [[y, -(inside + w - extra), z, w, height] for y, z, extra, w, height in stations]
    rows = part.loft("sand", section, Y, -X, power=4.65, count=128, per_span=9, label="Armrest")
    part.pipe("welt", rows[:, 115], 1.92, 13, label="Armrest edge")
    # Upholstered shelf immediately behind the armrest joins the top insert.
    part.loft("sand", [
        (1138, -763, 259, 17, 19), (1198, -753, 263, 33, 36), (1363, -740, 258, 37, 42),
        (1596, -742, 254, 41, 45), (1882, -748, 257, 37, 47), (1991, -763, 264, 21, 35),
    ], Y, -X, power=4.2, count=96, per_span=11, label="Upper bolster")


def pocket(part):
    """Carpeted pocket with a continuous raised lower return and a separate grille."""
    cavity = outline([
        (862, 152), (890, 199), (1073, 220), (1181, 139), (1268, 123), (1483, 126),
        (1749, 125), (1810, 113), (1811, 70), (1777, 59), (1581, 58), (1312, 53),
        (1232, 42), (1170, -9), (1100, -14), (898, 4), (867, 19),
    ], 5.0)

    def backing(y, z):
        return 767 + 0.000025 * (y - 1430)**2

    relief(part, cavity, "Carpeted pocket", "carpet", backing, 27, 3.6, 6)
    part.loft("sand", [
        (1120, -765, 4, 13, 18), (1181, -750, 6, 25, 29), (1244, -730, 15, 31, 43),
        (1376, -729, 16, 29, 44), (1513, -733, 15, 30, 46), (1750, -744, 16, 31, 50),
        (1814, -759, 37, 24, 72), (1851, -772, 59, 14, 79),
    ], Y, -X, power=4.4, count=96, label="Map pocket lip")
    part.loft("sand", [
        (1117, -763, 171, 16, 15), (1193, -743, 167, 29, 26), (1335, -732, 154, 32, 37),
        (1572, -731, 150, 31, 34), (1734, -741, 150, 28, 34), (1817, -763, 138, 30, 40),
        (1876, -773, 128, 16, 47),
    ], Y, -X, power=3.35, count=96, label="Upper pocket edge")
    shape = sh.Polygon([(667, 187), (836, 205), (846, 12), (731, 12), (677, 37)])
    shape = shape.buffer(-21).buffer(21)
    speaker(part, "Forward speaker", shape, 764)


def release(part):
    # The elongated pocket sits behind the narrower release lever and lock.
    face = face_at([731, 1147, 384], -Y, Z)
    rim = rounded(0, 0, 283, 146, [37, 61, 12, 29], 18)
    rim[:, 0] += 0.53 * rim[:, 1]
    face.loft("Release bezel", "trim", [(-34, rim * 1.08), (0, rim), (7, rim * 0.976),
                                        (8, rim * 0.914), (3, rim * 0.877)])
    face.flat("Release cavity", "instrument", rim * 0.877, 3)
    handle = np.array([[-66, -8, 8], [-66, -12, 20], [-46, -14, 32], [-13, -9, 36],
                       [6, 7, 33], [15, 23, 29], [28, 30, 27], [35, 30, 25]])
    part.pipe("dash", face.at(*handle.T), [10, 12, 14, 13, 12, 12, 8.5, 5], 32, step=2.5, label="Door release")
    face.cap("Release recess", "trim", -53, 19, 7.1, 3.1, 7.4, n=48)
    face.cap("Recess center", "instrument", -53, 19, 4.21, 7.2, 7.6, n=40)
    face.key("Lock strip", "gloss", -80, -47, 155, 32, 9, 3, 15, 4)
    face.key("Lock aperture", "instrument", -98, -48, 87, 21, 5, 14, 16.5)
    face.key("Indicator", "lampred", -131, -48, 10, 14, 2, 16, 18.4)
    face.key("Lock tab", "trim", -88, -48, 40, 17, 4, 16, 22.7, 2.6)
    for x in np.arange(-101, -74, 3.4):
        face.key("Lock rib", "dash", x, -48, 1.4, 11, 0.61, 22.55, 23.3, 0.38)
    part.panel(face)


def switches(driver):
    part = piece("Power switch plate")
    face = face_at([711, 1046, 381], -Y, Z).offset(0, 0, degrees=-27)
    face.key("Switch carrier", "dash", 0, 0, 85, 132, [27, 24, 9, 11], -41, 3.5, 5.5)
    face.key("Control inset", "trim", 0, 0, 69, 111, 16, 3.1, 6.5, 1.5)
    height = 7 if driver else 21
    face.key("Power lock", "gloss", 0, height, 45, 17, 6.1, 6, 13, 2)
    for x in (-13, 13):
        face.stroke("Lock graphic", "ivory", rounded(x, height, 4, 4, 0.51), 13.14, 0.56, True)
    if driver:
        face.cap("DG7 bezel", "instrument", 0, 34, 13, 6, 9)
        face.cap("Mirror adjustment", "darkLeather", 0, 34, 8.5, 9, 19, 2.1)
        for x in (-18, 18):
            f = face.offset(x, -26)
            window(f)
    else:
        window(face.offset(0, -17))
    part.panel(face)
    return emit(part, "driverKeys" if driver else "passengerKeys")


def window(face):
    face.key("Window rocker", "gloss", 0, 0, 24, 32, 6, 6, 12.1, 2.9)
    face.key("Rocker shoulder", "trim", 0, 8.3, 22, 14, 4, 11, 16.1, 2.2)
    face.stroke("Window glyph", "ivory", [(-4, 5), (4, 5), (4, 11.5), (0, 11.5), (-4, 9)], 16.27, 0.67, True)


def build():
    base = piece("10421404 / 10421403 Neutral door trim")
    door_skin(base)
    soft(base)
    armrest(base)
    pocket(base)
    release(base)
    return paired(emit(base, "doorCard"), left=switches(True), right=switches(False))
