"""Static US instrumentation and four-spoke UK3 study in the driver frame.

The handbook establishes the groupings and the legends. All contours, spacing,
fonts, pinning and parked indications are graphic approximations, not readings.
"""

import numpy as np

from cabin.riviera97.dial_numbers import dial_number
from cabin.riviera97.surfaces import rounded
from cabin.riviera97.typeface import numeric

from .craft import X, Y, Z, face_at
from .occupant import COLUMN, HORN, RIM_DIAMETER, STEER, TILT

BONE, BLACK = "gpIvory", "gpDeep"
SIGNAL, GHOST = "gpSignal", "gpDormant"
DASH_U = -X
AXIS = Y * np.cos(TILT) + Z * np.sin(TILT)
COLUMN_AXIS = Y * np.cos(np.radians(COLUMN)) + Z * np.sin(np.radians(COLUMN))
DIAL_Z = 569.0


def polar(r, degrees):
    a = np.radians(degrees)
    return r * np.stack([np.cos(a), np.sin(a)], axis=-1)


def radial(f, color, a, r0, r1, depth, width, name="Graduation"):
    f.stroke(name, color, np.array([polar(r0, a), polar(r1, a)]), depth, width)


def pointer(f, a, length):
    needle = f.offset(0, 0, 0, a)
    needle.key("Tail", "gpVinyl", -5.4, 0, 17, 7, 3, 3, 5)
    needle.flat("Pointer", SIGNAL, [(-9, -1.67), (length, -0.34), (length, 0.34), (-9, 1.67)], 5.2)
    needle.stroke("Light pipe", "gpAmber", [(2, 0.3), (length - 1, 0)], 5.28, 0.46)
    f.cap("Spindle", BLACK, 0, 0, 6.2, 2.5, 8.5, 1.3)
    f.cap("Spindle cap", "gpVinyl", 0, 0, 4.95, 8.49, 9.7, 0.5)


def large(f, speed=False):
    label = "Speed" if speed else "Tach"
    limit = 115 if speed else 7

    def angle(v):
        return 225 - v * 270 / limit

    f.cap(label + " rim", "gpWelt", 0, 0, 63.5, -0.6, 0.4, 0.2, 144)
    f.cap(label + " dial", BLACK, 0, 0, 61.9, 0.4, 0.85, 0.15, 144)
    steps = limit // 2 + 1 if speed else limit * 5 + 1
    for i in range(steps):
        v = i * (2 if speed else 0.2)
        major = i % 5 == 0
        hot = not speed and v >= 6
        radial(
            f,
            SIGNAL if hot else BONE,
            angle(v),
            53.8 if major else 57.6,
            60,
            1,
            (1.9 if hot else 1.18) if major else 0.64,
            label + " tick",
        )
        if major and i:
            u, y = polar(46, angle(v))
            dial_number(f, int(round(v)), u, y, 1.18, 6.7 if speed else 8.7, 0.69, BONE, label)
    if speed:
        for kmh in range(10, 181, 10):
            a = angle(kmh / 1.609344)
            radial(f, "gpSilverInk", a, 34, 37.3, 1.04, 0.62, "Metric tick")
            if not kmh % 20:
                x, y = polar(28.7, a)
                dial_number(f, kmh, x, y, 1.08, 3.65, 0.65, "gpSilverInk", "Metric scale")
        f.print("MPH", 0, 17.3, 1.42, 4.2, 0.79, BONE)
        f.print("km/h", 0, 10.6, 1.42, 2.9, 0.59, "gpSilverInk")
        f.key("Odometer shadow", "gpWelt", 0, -28, 47, 11, 1.6, 0.85, 1.34, 0.25)
        for i in range(6):
            f.key("Unspecified mileage", BLACK, (i - 2.5) * 7.35, -28, 6.75, 8, 0.32, 1.32, 1.57, 0.1)
        f.print("SERVICE ENGINE SOON", 58, 50, 1.28, 2.38, 0.56, GHOST)
        f.cap("Trip pin", "gpRubber", 27, -45, 2.4, 1.2, 29.5)
    else:
        f.print("RPM X 1000", 0, 17, 1.4, 3.4, 0.61, BONE)
        f.print("LOW COOLANT", -56, 50, 1.22, 2.65, 0.56, GHOST)
        f.print("ABS", -11, -43, 1.22, 3.5, 0.62, GHOST)
        f.print("BRAKE", 8, -43, 1.22, 3.5, 0.64, GHOST)
        arc = polar(60.7, np.linspace(angle(6), angle(7), 39))
        f.stroke("Upper speed band", SIGNAL, arc, 1.17, 1.52)
    pointer(f, angle(0), 55)


def small(f, fuel):
    title = "Fuel" if fuel else "Temperature"
    f.cap(title, BLACK, 0, 0, 35, -0.45, 0.7, 0.3, 96)
    for i in range(9):
        a = 156 - 16.5 * i
        radial(
            f,
            SIGNAL if (i == 0 if fuel else i == 8) else BONE,
            a,
            26 if i % 4 == 0 else 29.6,
            32.8,
            0.97,
            1.6 if i % 4 == 0 else 0.7,
        )
    for i, word in enumerate(("E", "1/2", "F") if fuel else ("100", "210", "260")):
        x, y = polar(20.7, 156 - i * 66)
        f.print(word, x, y, 1.16, 4.5 if fuel else 3.9, 0.59, BONE)
    f.print("LOW FUEL" if fuel else "TEMP", 0, 45 if fuel else -13, 1.2, 3.65, 0.64, GHOST if fuel else BONE)
    if fuel:
        f.print("UNLEADED FUEL ONLY", 0, -41, 1.2, 2.65, 0.52, BONE)
        f.stroke("Fuel pump", BONE, [(-4, -17), (-4, -6), (3, -6), (3, -17)], 1.22, 0.87)
        f.stroke("Fuel base", BONE, [(-5, -17), (4, -17)], 1.22, 0.87)
        f.stroke("Pump hose", BONE, [(3, -11), (5, -11), (5, -15), (7, -15), (7, -9), (5, -7)], 1.22, 0.7)
        f.stroke("Pump window", BONE, [(-2, -9), (1, -9)], 1.22, 1.4)
    else:
        f.print("LOW OIL LEVEL", 0, 45, 1.2, 2.75, 0.58, GHOST)
    pointer(f, 157, 27)


def cluster(piece):
    f = face_at([STEER[0], 757, DIAL_Z], DASH_U, Z - 0.20 * Y)
    f.key("Instrument carrier", "gpRubber", 0, 0, 476, 163, (54, 54, 36, 36), -31, -13, 6)
    f.key("Gauge reveal", "gpWelt", 0, 0, 455, 151, 43, -14, -3, 4)
    f.key("Cluster face", BLACK, 0, 0, 443, 143, 40, -3.5, 0, 2)
    for sign in (-1, 1):
        large(f.offset(78 * sign, 0), sign > 0)
        small(f.offset(sign * 178, 4), sign < 0)
        arrow = np.array([[7, 0], [0.3, 5], [0.3, 2], [-7, 2], [-7, -2], [0.3, -2], [0.3, -5]])
        f.flat("Direction indicator", "gpDormant", arrow * [sign, sign] + [sign * 24, 52], 1)
    f.stroke(
        "Beam indicator", GHOST, [(-1, 48), (3, 48), (5, 50), (5, 54), (3, 56), (-1, 56), (-1, 48)], 1, 0.75
    )
    for y in (49, 52, 55):
        f.stroke("High beam", GHOST, [(-6, y), (-2, y)], 1, 0.75)
    f.print("AIR BAG", 0, 28, 0.9, 3.0, 0.69, GHOST)
    f.stroke("Battery shell", GHOST, [(32, 56), (44, 56), (44, 64), (32, 64)], 1.05, 0.7, loop=True)
    for x in (35, 41):
        f.stroke("Battery post", GHOST, [(x - 1, 65), (x + 1, 65)], 1.06, 1.35)
        f.stroke("Battery polarity", GHOST, [(x - 1.6, 60), (x + 1.6, 60)], 1.06, 0.65)
    f.stroke("Battery plus", GHOST, [(41, 58.5), (41, 61.5)], 1.06, 0.65)
    f.key("Range slot", "gpWelt", 0, -53, 55, 16, 2, 0, 0.6, 0.2)
    for i, grade in enumerate("PRND321"):
        x = (i - 3) * 7.1
        f.print(grade, x, -51, 0.9, 4.52, 0.71, BONE)
        f.key("Range index", SIGNAL if not i else GHOST, x, -57, 5.2, 1.64, 0.5, 0.68, 0.96, 0.1)
    f.print("APPLY BRAKE TO SHIFT FROM PARK", 164, -49, 0.76, 2.35, 0.49, BONE)
    planes = []
    for w, h, r, d in [(453, 149, 42, -4), (460, 156, 46, 14), (469, 160, 50, 27)]:
        planes.append((d, rounded(0, 0, w, h, r, 22)))
    f.loft("Inner brow", "gpVinyl", planes, reverse=True)
    f.loft(
        "Outer brow",
        "gpVinyl",
        [(d, rounded(0, 0, w, h, 50, 22)) for d, w, h in [(-30, 478, 166), (17, 487, 173), (27, 482, 170)]],
    )
    f.flat("Cluster lip", "gpVinyl", rounded(0, 0, 482, 170, 50, 22), 27, [planes[-1][1]])
    f.flat("Clear instrument window", "gpLens", rounded(0, 0, 458, 154, 44, 22), 12.8)
    piece.panel(f)


def thumb(f, sign):
    center = f.offset(121 * sign, 4, 0, sign * 3.5)
    center.key("Switch pod", "gpWelt", 0, 0, 62, 55, 15, -18, 10, 5)
    center.key("Rocker", "gpRubber", 0, 8, 54, 26, 9, 9, 14, 3)
    center.print("SEEK" if sign < 0 else "VOLUME", 0, 8, 14.12, 3.38, 0.65, BONE)
    for dy in [1, -1]:
        p = np.array([[0, 2], [-3.7, -1], [3.7, -1]])
        center.flat("Arrow", BONE, dy * p + [0, 8 + 7 * dy], 14.18)
    labels = ("PRESET", "AM FM") if sign < 0 else ("PLAY", "MUTE")
    for x, label in zip((-13.2, 13.2), labels, strict=True):
        center.key("Lower button", "gpRubber", x, -14, 25.6, 14, 5, 9, 13, 2)
        center.print(label, x, -14, 13.12, 2.9, 0.61, BONE)


def steering(piece):
    f = face_at(STEER, DASH_U, np.cross(AXIS, DASH_U))
    # Allow the wheel tilt at the shroud joint. The rim centre is
    # higher than the hub face and is not the column centreline.
    joint = HORN - 84 * AXIS
    piece.turn(
        "gpVinyl",
        joint,
        COLUMN_AXIS,
        [
            (-160, 33),
            (-155, 39),
            (-148, 44),
            (-130, 49),
            (-98, 54),
            (-70, 57),
            (-28, 61),
            (-9, 61),
            (-4, 54),
            (2, 50),
        ],
        116,
        label="Column shroud",
    )
    piece.turn("gpVinyl", joint, AXIS, [(-4, 50), (4, 55), (21, 61), (37, 63)], 116, label="Tilt head")
    piece.torus("gpRubber", joint, AXIS, 51, 3.8, label="Shroud seal")
    a, b = np.meshgrid(
        np.linspace(0, 2 * np.pi, 344, endpoint=False), np.linspace(0, 2 * np.pi, 44, endpoint=False)
    )
    bolster = np.maximum(0, np.cos(2 * a)) ** 6
    rr = RIM_DIAMETER / 2 + (np.cos(b) - 1) * (16.6 + 3.8 * bolster)
    d = (18.1 + 2 * bolster) * np.sin(b)
    rim = f.at(rr * np.cos(a), rr * np.sin(a), d)
    piece.patch("gpLeather", rim, ring=True, loop=True, label="Steering rim")
    for path in (rim[20], rim[23]):
        piece.bead("gpWelt", path, 1.12, 9, "Inner rim seam")
    for i in (32, 140, 198, 318):
        path = rim[:, i]
        piece.bead("gpWelt", path, 0.98, 9, "Grip divider")

    for hand in (-1, 1):
        for lower in (False, True):
            spoke = (
                f.offset(0, 0, 0, -60 if hand == 1 else -120)
                if lower
                else f.offset(0, 0, 0, 0 if hand == 1 else 180)
            )
            # Sections normal to each spoke's local radial axis.
            dims = (
                [
                    (41, -32, 27, 18),
                    (79, -22, 26, 16),
                    (140, -11, 18, 12),
                    (162, -6, 20, 12),
                    (178, -3, 21, 13),
                ]
                if lower
                else [
                    (51, -25, 53, 22),
                    (85, -20, 42, 25),
                    (119, -13, 33, 21),
                    (148, -9, 29, 18),
                    (174, -5, 29, 16),
                ]
            )
            rings = []
            for radius, along, width, height in dims:
                y0, z0 = rounded(0, 0, 2 * width, 2 * height, height * 0.88, 12).T
                rings.append(spoke.at(radius, y0, z0 + along))
            piece.skin("gpLeather", rings, label="Lower spoke" if lower else "Thumb spoke")
        thumb(f, hand)
    # Place the central trim face against the measured hub centre.
    module = f.offset(0, (HORN - STEER) @ f.up + 9, (HORN - STEER) @ AXIS - 18.1)
    for name, mat, w, h, r, d, edge in (
        ("Module shell", "gpWelt", 193, 157, 48, 6, 16),
        ("Horn pad", "gpLeather", 185, 149, 44, 17, 14),
        ("Pontiac recess", "gpVinyl", 79, 19, 6, 18.1, 1),
    ):
        module.key(name, mat, 0, -9, w, h, r, -58 if d == 6 else d - 14, d, edge)
    module.stroke("Top seam", "gpWelt", [(0, 0.8), (0, 49)], 17.1, 0.85)
    module.stroke("Bottom seam", "gpWelt", [(0, -19), (0, -67)], 17.1, 0.85)
    module.print("PONTIAC", 0, -9, 18.4, 6.3, 1.05, "gpSilverInk", 0.155)
    module.print("AIR BAG", 0, -57, 17.2, 3.8, 0.7, "gpWelt")
    piece.panel(f)
    stalk = f.at([-26, -94, -155, -185, -225], [14, 25, 41, 42, 42], [-125, -113, -99, -95, -93])
    piece.pipe("gpRubber", stalk, [12, 10, 8, 10, 10], step=5, label="Multifunction stalk")
    knob = face_at(stalk[-1], f.right, f.up)
    piece.turn(
        "gpVinyl",
        stalk[-1],
        X,
        [(-53, 10), (-50, 14), (-20, 15), (-15, 14), (-13, 16), (8, 16), (13, 12), (14, 8)],
        label="Wiper and cruise handle",
    )
    for i in range(5):
        piece.torus("gpRubber", stalk[-1] + X * (-11 + 4 * i), X, 16, 0.88, 44, 8, "Knurl")
    knob.print("CRUISE", 33, 0, 15.23, 2.8, 0.61, BONE)
    piece.panel(knob)
    # The cylinder moves with the steering column, per the service index.
    lock = face_at(f.at(70, 16, -118), -Y - 0.66 * X, Z)
    piece.turn(
        "gpVinyl", lock.origin, lock.normal, [(-50, 29), (-8, 31), (-2, 29), (1, 24)], label="Lock housing"
    )
    lock.cap("Cylinder", "gpZinc", 0, 0, 18.7, 0.7, 5.1)
    lock.cap("Key guide", "gpRubber", 0, 0, 16.8, 4.9, 10, 2)
    lock.cap("Key face", "gpMachined", 0, 0, 11, 9.9, 10.3)
    lock.key("Keyway", BLACK, 0, 0, 3.4, 16, 1.1, 10.3, 10.8, 0.2)
    for side in (-1, 1):
        lock.key("Grip ear", "gpRubber", side * 17.5, 0, 9, 23, 4.3, 8, 19, 3.2)
    piece.panel(lock)
    piece.pipe(
        "gpVinyl",
        f.at([-43, -111, -141], [-40, -64, -65], [-133, -132, -126]),
        [8, 8, 12],
        step=5,
        label="Tilt release",
    )


def information(piece, frame):
    f = frame
    f.key("Trip computer surround", "gpWelt", 0, 0, 332, 69, 28, -65, 1, 7)
    f.key("Smoked display", BLACK, 0, 0, 317, 56, 23, -0.8, 2, 1)
    for j, label in enumerate(("ENG/MET", "RESET", "MODE")):
        y = 15 * (1 - j)
        f.key("Trip button", "gpRubber", -127, y, 38, 13, 5, 1.8, 6.6, 2.2)
        f.print(label, -127, y, 6.8, 3.36, 0.61, BONE)
    gauge = f.offset(-68, -5)
    for i in range(21):
        a = 165 - 7.5 * i
        radial(gauge, GHOST, a, 22, 26, 2.33, 2.03, "Boost segment")
    gauge.print("BOOST", 0, 14, 2.34, 3.44, 0.65, SIGNAL)
    numeric(gauge, "0.0", -8, 1.7, 2.35, 10, finish=SIGNAL, ghost=False)
    gauge.print("MI", 11, 1, 2.33, 3.5, 0.61, SIGNAL)
    gauge.print("PERFORMANCE SHIFT", 0, -12, 2.32, 3.58, 0.58, GHOST)
    for i, name in enumerate(("FUEL USED", "OIL LIFE", "AVG ECON", "RANGE")):
        f.print(name, -19 + 36 * (i % 2), 9 - 15 * (i // 2), 2.33, 3.30, 0.6, GHOST)
    for i, name in enumerate(("CHECK TIRE PRESS", "LOW TRAC")):
        f.print(name, 62, 8 - i * 14, 2.34, 3.55, 0.56, GHOST)
    for i, name in enumerate(("DRIVER", "INFORMATION", "CENTER")):
        f.print(name, 119, 8 - 8 * i, 2.33, 3.49, 0.67, "gpSilverInk")
    f.flat("Readout glass", "gpLens", rounded(23, 0, 253, 49, 18, 10), 2.53)
    piece.panel(f)


def build(studio):
    cluster(
        studio.part(
            "gauges",
            "US four-gauge cluster",
            "cockpit",
            "Handbook scales. Estimated fascia and type. Parked needles and blank odometer.",
            (0, 360, 170),
            "handbook",
            "roadTest",
        )
    )
    steering(
        studio.part(
            "steering",
            "UK3 steering wheel and column",
            "cockpit",
            "1997 Canadian sedan rim and hub points. Tilt and US trim transfer uncertain. Later SE column.",
            (150, 540, 160),
            "handbook",
            "roadTest",
            "pmg97",
            "se2001",
            "service",
        )
    )
