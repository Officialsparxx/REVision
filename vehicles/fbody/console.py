"""Manual F-car console in one estimated pose, with separate leather and rubber parts.

The shift boot is draped to the visible knob, never used to place the gearbox.
Pedal faces follow the M4907 and Neutral reference, including the difference
between the asymmetric clutch and the ABS brake pad.
"""

import numpy as np
import shapely as sh

from cabin.riviera97.surfaces import circle, rounded
from vehicles.gp97.assembly.craft import X, Y, Z, face_at, oval

from .cabin import C, emit, piece, seating

CENTER = 1160
DECK = 146


def boot():
    """Taper from a rounded rectangular retaining ring to a circular collar.

    The intermediate rings carry broad folds and stitched seams. Vertical
    progress stays monotone so the folds cannot turn back inside the gaiter.
    """
    part = piece("10306417 manual boot and black BBS knob")
    anchor = np.array([C["bootX"], C["bootY"], DECK])
    t = np.linspace(0, 1, 79)[:, None]
    a = np.arange(176)[None, :] * 2 * np.pi / 176
    c, s = np.cos(a), np.sin(a)
    power = 2 + 5 * (1 - t) ** 1.8
    f = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
    pleats = np.sin(7 * a + 3.7 * t) + 0.54 * np.sin(11 * a + 8 * t - 0.41)
    ridges = np.sin(15.4 * t + 1.9 * np.sin(3 * a)) * (0.54 + 0.46 * np.cos(4 * a))
    wave = np.sin(np.pi * t) * (4 * pleats + 4.4 * ridges)
    u = (12 + (57 - 12) * (1 - t) ** 1.48 + wave) * f * c
    v = (12 + (68 - 12) * (1 - t) ** 1.39 + wave) * f * s
    k = 65 * t + np.sin(np.pi * t) * (4 + 2 * np.sin(5 * a))
    rings = np.stack([u + 2 * t, v + 6 * t, k], axis=-1) + anchor
    part.patch("darkLeather", rings, ring=True, label="Stitched gaiter")
    part.bead("trim", rings[0], 3.36, 18, "Gaiter retaining edge")
    for j in (22, 66, 110, 154):
        edge = rings[:, j]
        part.pipe("trim", edge, 0.91, 12, label="Boot seam")
        for start in range(3, 72, 5):
            raised = edge[start:start + 3] + 0.83 * np.array([c[0, j], s[0, j], 0])
            part.pipe("dash", raised, 0.32, 8, label="Seam thread")
    neck = rings[-1].mean(axis=0)
    part.turn("trim", neck, Z, [(-3.1, 13.2), (0.3, 14.2), (3.4, 13.5), (5, 10.2)], label="Cuff")
    part.turn("seal", neck, Z, [(3, 9), (11, 9), (16, 10.1)], label="Visible lever")
    # Lot 150495 has a black tapered knob without the white replacement ball of M4907.
    part.loft("darkLeather", [
        [neck[2] + h, neck[0], neck[1] + dy, w, d] for h, dy, w, d in [
            (13, 0, 12.7, 13), (15, 0, 15.2, 15.3), (23, 0, 16, 17), (43, 1, 17.7, 19),
            (57, 3, 21.3, 23), (69, 3, 22.5, 23.9), (78, 2, 20.8, 21),
            (84, 1, 14.8, 15.2), (87, 1, 8.4, 8.9), (87.6, 1, 2.3, 2.4),
        ]
    ], power=2.53, count=96, per_span=6, label="12562942 black knob")
    part.torus("trim", neck + [0, 0, 16], Z, 15.2, 0.96, label="Knob edge")
    return emit(part, "shifter")


def cup(f, x, y, r, depth):
    seat = f.offset(x, y)
    profile = [
        (-depth, r - 7), (6 - depth, r - 3.5), (-9, r - 1.5), (-3, r - 1.1),
        (0.3, r), (1.63, r + 1.5), (1.63, r + 3.9), (0, r + 5.1),
    ]
    seat.revolve("Cup liner", "darkLeather", 0, 0, profile[::-1], 104)
    seat.flat("Well", "instrument", circle(0, 0, r - 7, 104), -depth)
    for a in [32, 148, -90]:
        finger = seat.offset(0, 0, degrees=a)
        finger.key("Cup grip", "trim", r - 4.4, 0, 9.7, 17, 4, -31, -3, 2.5)
    for offset in (13, 20, 27):
        seat.stroke("Raised liner", "trim", circle(0, 0, offset, 56), 0.44 - depth, 1.45, loop=True)


def top():
    part = piece("Floor console")
    f = face_at([0, CENTER, DECK], -X, -Y)
    cup_at = (-16, CENTER - 1351)
    cubby = rounded(-43, CENTER - 970, 85, 61, 6, 11)
    opening = oval(176, 7) * [57, 68] + [-C["bootX"], CENTER - C["bootY"]]
    slot = rounded(72, CENTER - 1180, 36, 316, 17, 14)
    holes = [cubby, opening, slot, circle(*cup_at, 42, 104)]
    edge = rounded(0, 0, 205, 528, [32, 28, 20, 28], 21)
    f.loft("Console sweep", "dash", [
        (-205, edge * [1.052, 0.976]), (-131, edge * [1.022, 0.993]),
        (-45, edge * [1.073, 1.012]), (-17, edge * [1.06, 1.01]),
        (-6, edge * [1.037, 1.007]), (-1.5, edge * [1.021, 1.004]), (0, edge),
    ])
    f.flat("Console upper plate", "trim", edge, 0, holes)
    f.loft("Brake lever slot", "instrument", [(-45, slot), (0, slot)], reverse=True)
    f.flat("Brake boot shadow", "liner", slot, -45)
    f.loft("Front tray walls", "instrument", [(-37, cubby), (-3, cubby), (0, cubby)], reverse=True)
    f.flat("Front tray floor", "liner", cubby, -37)
    part.bead("dash", f.at(*cubby.T), 1.9, 13, "Cubby lip")
    power = f.offset(26, CENTER - 965)
    power.cap("Accessory socket ring", "chrome", 0, 0, 13.8, 0, 3.8)
    power.cap("Socket lip", "instrument", 0, 0, 12.2, 3.4, 6.2)
    power.cap("Lighter grip", "trim", 0, 0, 10.4, 4.8, 14.6, 2)
    power.stroke("Lighter", "ivory", [(-4, -1.1), (4, -1.1)], 14.92, 1.54)
    for x in (1, 3.25):
        power.stroke("Lighter wisps", "ivory", [(x, 0.5), (x - 1, 1.8), (x + 0.2, 3.75)], 14.97, 0.82)
    ash = f.offset(-26, CENTER - 1233)
    ash.key("MM6 ashtray reveal", "instrument", 0, 0, 107, 68, 11, -5, 1, 2.6)
    ash.key("Ashtray lid", "dash", 0, 0, 102, 63, 9, 0.4, 4.2, 1.4)
    ash.key("Lift edge", "trim", 0, -27, 35, 6.85, 2.5, 3.7, 8, 1.8)
    cup(f, *cup_at, 42, 77)
    part.panel(f)
    return emit(part, "console")


def handbrake():
    part = piece("Passenger-side parking brake")
    center = np.array([-72, 1316, DECK - 18])
    angle = np.radians(23)
    axis = -Y * np.cos(angle) + Z * np.sin(angle)
    part.turn("trim", center, axis, [(0, 15), (19, 14.8), (63, 10), (98, 10.5)], label="Lever")
    part.turn("darkLeather", center, axis, [
        (76, 11.7), (83, 13.9), (115, 15.6), (185, 16.4), (217, 15.8), (231, 13.8), (235, 10.1),
    ], count=96, label="Cover")
    part.turn("gloss", center, axis, [(232, 7.8), (242, 7.5), (244, 6.2)], label="Release button")
    up = np.cross(axis, X)
    u = np.array([83, 115, 185, 217, 231])
    v = np.array([13.85, 15.65, 16.4, 15.8, 13.79])
    p = center + u[:, None] * axis + v[:, None] * up
    part.pipe("trim", p, 0.86, 11, step=2, label="Upper seam")
    for s in np.arange(85, 227, 5.5):
        pos = np.array([s, s + 3.8])
        row = center + pos[:, None] * axis + np.interp(pos, u, v)[:, None] * up
        part.pipe("dash", row + 0.73 * up, 0.38, 8, label="Cover stitching")
    return emit(part, "handbrake")


def armrest():
    part = piece("Ebony console door")
    part.loft("dash", [
        (1411, 0, 44, 91, 79), (1424, 0, 44, 100, 98), (1490, 0, 35, 102, 111),
        (1580, 0, 41, 98, 114), (1678, 0, 48, 94, 111), (1714, 0, 51, 93, 102),
        (1733, 0, 50, 92, 98), (1751, 0, 48, 89, 89),
    ], Y, -X, power=4.85, count=112, label="Console bin")
    part.loft("darkLeather", [
        (1426, 0, 146, 78, 7), (1432, 0, 151, 92, 12), (1450, 0, 156, 100, 19),
        (1505, 0, 161, 102, 24), (1615, 0, 171, 100, 26), (1706, 0, 168, 92, 24),
        (1734, 0, 164, 86, 17), (1746, 0, 159, 70, 8),
    ], Y, -X, power=3.5, count=128, per_span=8, label="10421355 armrest")
    latch = face_at([100, 1493, 148], Y, Z)
    latch.key("Side release surround", "instrument", 0, 0, 54, 31, [12, 12, 4, 4], -14, 1, 2)
    latch.key("Release", "trim", 0, -1, 48, 26, [10, 10, 4, 4], 0, 5, 1.95)
    for y in np.linspace(-16, 16, 14):
        latch.key("Release texture", "dash", y, -2.5, 1.2, 14, 0.53, 4.85, 5.57, 0.21)
    part.panel(latch)
    return emit(part, "armrest")


def rear_well():
    """M4907 views 17–18. Two seats for drinks beneath one oblong rim."""
    part = piece("Rear end of floor console")
    f = face_at([0, 1797, DECK], X, Y)
    edge = rounded(0, 0, 183, 99, [46, 46, 19, 19], 32)
    aperture = rounded(0, 0, 167, 83, 40, 32)
    f.loft("Rear console roll", "dash", [
        (-166, edge * [1.045, 1.32]), (-99, edge * [1.083, 1.265]),
        (-51, edge * [1.061, 1.15]), (-18, edge * [1.035, 1.074]),
        (-6, edge * [1.016, 1.035]), (-1.6, edge * [1.01, 1.018]), (0, edge),
    ])
    f.flat("Double cup surround", "dash", edge, 0, holes=[aperture])
    part.bead("trim", f.at(*aperture.T), 1.65, 16, "Rear lip")
    tray = rounded(0, 0, 161, 77, 37, 32)
    f.loft("Shared recess", "instrument", [
        (-39, tray), (-36, aperture * [0.986, 0.95]), (-3, aperture * [0.997, 0.993]),
        (0, aperture),
    ], reverse=True)
    seats = [circle(x, 0, 35.25, 104) for x in (-41, 41)]
    f.flat("Double cup shelf", "instrument", tray, -39, holes=seats)
    for x, lip in zip((-41, 41), seats, strict=True):
        foot = circle(x, 0, 32, 104)
        f.loft("Rear liner", "trim", [
            (-58, foot), (-55, circle(x, 0, 34, 104)), (-39, lip),
        ], reverse=True)
        f.flat("Rear cup floor", "instrument", foot, -58)
        f.stroke("Rear liner rib", "trim", circle(x, 0, 27, 72), -57.4, 1.4, loop=True)
    part.panel(f)
    return emit(part, "rearCup")


def pedal_face(part, name, center, tilt, width, height, radii, taper, skew):
    angle = np.radians(tilt)
    f = face_at(center, -X, Z * np.cos(angle) - Y * np.sin(angle))

    def mold(inset):
        p = rounded(0, 0, width - inset * 2, height - inset * 2, np.maximum(np.array(radii) - inset, 1), 12)
        p[:, 0] *= 1 + taper * p[:, 1] / height
        p[:, 0] += skew * p[:, 1] / height
        return p

    f.loft(name, "seal", [(d, mold(s)) for d, s in [(-14, 3), (-12, 0.5), (-4, 0), (-1, 0.8), (0, 2.1)]])
    f.flat(name, "seal", mold(2.1), 0)
    f.stroke(name + " rim", "trim", mold(4), 0.22, 2, loop=True)
    inside = sh.Polygon(mold(5.9))
    for row in range(-9, 10):
        y = row * 9.38
        for i in range(-4, 5):
            x = 10.9 * (i + 0.5 * (row % 2))
            if name == "Brake" and abs(y) <= 11 and abs(x) < 24:
                continue
            shape = circle(x, y, 5.41, 6)
            if not inside.contains(sh.Polygon(shape)):
                continue
            tip = circle(x, y, 4.72, 6)
            f.loft(name + " rubber tread", "trim", [(0, shape), (1.55, tip)])
            f.flat(name + " rubber tread", "trim", tip, 1.55)
    if name == "Brake":
        f.print("ABS", 0, 0, 0.61, 10, 0.82, "trim", weight=0.18)
    part.panel(f)
    # End these visible stubs behind the fascia. There is no linkage or pivot geometry.
    root = f.at(0, 11, -12)
    part.pipe("trim", [root, root + [0, -25, 27], root + [0, -55, 110],
                       root + [6, -80, 176]], 7.85, 16, step=4, label=name + " stem")


def pedals():
    part = piece("MM6 pedals")
    x, y, z = seating()
    y -= C["heel99"]
    z -= C["heelDrop99"]
    pedal_face(part, "Clutch", [x + 113, y + 26, z + 134], 24, 69, 74, 6, 0.17, 6)
    pedal_face(part, "Brake", [x - 34, y + 24, z + 131], 24, 73, 74, 6, 0.19, 0)
    pedal_face(part, "Accelerator", [x - 158, y - 21, z + 88], 28, 51, 151,
               [4, 6, 7, 24], -0.48, 4)
    return emit(part, "pedals")


def build():
    return {**top(), **boot(), **handbrake(), **armrest(), **rear_well(), **pedals()}
