"""Floor console, automatic shifter, pedals and carpet package."""

import numpy as np

from cabin.riviera97.surfaces import circle

from .craft import X, Y, Z, face_at
from .instruments import BLACK, BONE, SIGNAL
from .seats import seam


def shift(piece):
    f = face_at((2, 1093, 188), -X, -Y)
    f.key("Trim lip", "gpVinyl", 0, 0, 201, 154, 32, -10, 3, 5)
    f.key("Gate lip", "gpWelt", 6, 0, 71, 144, 24, 2, 5, 1.6)
    f.key("Slotted gate", BLACK, 6, 0, 46, 138, 16, 4.9, 5.8, 0.36)
    f.key("Track", "gpRubber", 6, -6, 34, 119, 13, 5.6, 6.2, 0.23)
    for i, label in enumerate("PRND321"):
        y = 54 - 18 * i
        f.key("Gate", BLACK, -72, y, 24, 18, 3.5, 2.5, 4.5)
        f.print(label, -72, y, 4.69, 8.5, 0.77, SIGNAL if not i else BONE)
        f.key("Indicator", SIGNAL if not i else "gpRubber", -88, y, 5, 6, 1, 3, 4, 0.4)
    piece.panel(f)
    sleeve = [
        (190, -4, 1096, 16, 44),
        (206, -4, 1087, 18, 43),
        (228, -5, 1072, 17, 33),
        (260, -6, 1050, 13, 17),
        (275, -6, 1046, 13, 15),
    ]
    piece.loft("gpRubber", sleeve, power=3.1, count=88, label="Lever sleeve")
    piece.pipe(
        "gpWelt", [(-6, 1047, 265), (-6, 1039, 301), (-6, 1035, 326)], 12.2, 44, step=3, label="Shift lever"
    )
    grip = piece.loft(
        "gpLeather",
        [
            (274, -6, 1044, 14, 17),
            (292, -6, 1040, 19, 23),
            (319, -6, 1034, 27, 35),
            (342, -6, 1023, 33, 44),
            (361, -6, 1021, 33, 45),
            (375, -6, 1020, 28, 36),
            (383, -6, 1023, 15, 21),
        ],
        power=2.58,
        label="Console grip",
    )
    for i in (2, 38):
        seam(piece, grip[:, i], "Grip hand stitch", 0.81)
    piece.block("gpRubber", (-6, 977, 339), (41, 20, 37), 13, 6, "Release", axes=(X, Z))
    piece.turn("gpVinyl", (24, 1031, 345), X, [(0, 13), (6, 13.2), (9, 10)], 44, label="Performance surround")
    piece.turn("gpRubber", (32, 1031, 345), X, [(0, 8.1), (3, 8.4), (5, 7)], 44, label="Performance shift")


def case(piece):
    piece.loft(
        "gpVinyl",
        [
            (673, 0, 67, 124, 65),
            (758, 0, 74, 128, 74),
            (886, 0, 70, 121, 78),
            (907, 0, 74, 120, 82),
            (928, 0, 87, 119, 95),
            (986, 0, 85, 115, 94),
            (1012, 0, 84, 115, 92),
            (1191, 0, 83, 111, 92),
            (1308, 0, 95, 97, 103),
            (1452, 0, 124, 97, 132),
            (1573, 0, 126, 113, 134),
            (1595, 0, 141, 103, 112),
        ],
        Y,
        -X,
        5.2,
        112,
        8,
        label="Console sides",
    )
    top = face_at((0, 945, 190), -X, -Y - 0.08 * Z)
    top.key("Open tray", BLACK, 0, 11, 172, 83, 17, -19, 6, 3)
    for i in range(8):
        top.key("Tray rib", "gpRubber", 0, -19 + i * 8.3, 144, 2.4, 1.1, 5.7, 7, 0.45)
    top = top.offset(0, 8)
    top.key("Switch trim", "gpWelt", -64, -51, 49, 42, 8, -9, 7, 3)
    top.key("Seat heat rocker", "gpRubber", -64, -51, 28, 37, 5, 6.5, 11, 1.8)
    for v, word in [(-41, "HI"), (-61, "LO")]:
        top.print(word, -64, v, 11.26, 4, 0.65, BONE)
    top.stroke("Seat", BONE, [(-71, -46), (-69, -54), (-58, -54)], 11.27, 0.95)
    for x in (-66, -62, -58):
        top.stroke("Heat", BONE, [(x, -52), (x + 1, -50), (x, -47)], 11.31, 0.75)
    piece.panel(top)
    # The cupholder is shown raised as in photograph 105. No inferred hinge travel.
    lid = face_at((0, 1232, 188), -X, -Y - 0.15 * Z)
    lid.key("Cupholder rim", "gpWelt", 0, 0, 208, 107, 18, -51, 12, 5)
    lid.key("Tray", BLACK, 0, 0, 203, 104, 16, 11, 14, 1)
    lid.key("Twin carrier", "gpVinyl", 0, 34, 190, 24, 9, 14, 78, 4)
    for x in (-46.5, 46.5):
        lid.cap("Well", "gpRubber", x, -5, 39, 14, 16, 0.75, 96)
        ring = circle(0, 0, 1, 96)
        lid.loft(
            "Cup rim",
            "gpVinyl",
            [
                (d, ring * r + [x, -5])
                for d, r in [
                    (54, 43),
                    (55, 45),
                    (72, 45),
                    (74, 43),
                    (74, 39),
                    (72, 38),
                    (55, 38),
                    (54, 39),
                    (54, 43),
                ]
            ],
        )
        for angle in (0, 120, 240):
            lid.offset(x, -5, 0, angle).key("Spring tab", "gpRubber", 0, 36, 22, 6, 3, 45, 69, 1.3)
    piece.panel(lid)
    piece.loft(
        "gpLeather",
        [
            (1283, 0, 249, 78, 9),
            (1289, 0, 250, 96, 24),
            (1321, 0, 252, 109, 33),
            (1422, 0, 255, 113, 38),
            (1539, 0, 261, 113, 38),
            (1590, 0, 262, 104, 32),
            (1599, 0, 262, 88, 23),
        ],
        Y,
        -X,
        4.0,
        104,
        label="Armrest",
    )
    piece.block("gpRubber", (0, 1286, 232), (62, 27, 18), 7, 3, "Bin latch")
    f = face_at((0, 1596, 143))
    f.key("Rear ashtray", "gpRubber", 0, 0, 156, 80, 16, -16, 3, 5)
    f.key("Ashtray flap", "gpVinyl", 0, 0, 147, 71, 12, 3, 10, 2)
    f.key("Rear pull", "gpWelt", 0, 16, 91, 10, 4, 9, 16, 1)
    piece.panel(f)


def pedals(piece):
    for name, x, y, z, w, h, tilt, rows in [
        ("Park", 623, 583, 111, 66, 63, 18, 8),
        ("Brake", 408, 657, 58, 115, 69, 30, 10),
        ("Throttle", 263, 583, 5, 53, 124, 21, 14),
        ("Rest", 632, 542, 4, 87, 152, 42, 15),
    ]:
        r = np.radians(tilt)
        f = face_at((x, y, z), -X, np.cos(r) * Z - np.sin(r) * Y)
        f.key(name, "gpSteel" if name != "Rest" else "gpVinyl", 0, 0, w, h, 10, -31, 2, 4)
        f.key("Pad", "gpRubber", 0, 0, w + 3, h + 3, 8, 0, 11, 3)
        for v in np.linspace(-(h - 11) * 0.5, (h - 11) * 0.5, rows):
            if name == "Park" and abs(v) < 16:
                continue
            f.key("Grip rib", "gpWelt", 0, v, w - 7, 3.4, 1.58, 10.8, 13, 1.1)
        if name == "Park":
            for i, word in enumerate(("PUSH", "TO", "RELEASE")):
                f.print(word, 0, (1 - i) * 9, 11.3, 6.1, 0.68, "gpSilverInk")
        if name != "Rest":
            piece.pipe(
                "gpSteel",
                [(x, y - 11, z), (x + 8, y - 74, z + 113), (x + 16, y - 142, 263)],
                [12, 9.5, 11],
                step=11,
                label=name + " pedal arm",
            )
        piece.panel(f)


def build(studio):
    case(
        studio.part(
            "console",
            "Console and armrest",
            "cockpit",
            "Raised cupholders, heat switch and closed bin. Dimensions estimated from two cabin angles.",
            (0, 280, 340),
            "roadTest",
            "handbook",
        )
    )
    shift(
        studio.part(
            "shifter",
            "PRND321 and Performance Shift",
            "cockpit",
            "Floor selector shown in Park. Switch, sleeve and slot shapes are estimates.",
            (0, 110, 540),
            "handbook",
            "roadTest",
            "transaxle",
        )
    )
    pedals(
        studio.part(
            "pedals",
            "Pedals and driver footrest",
            "cockpit",
            "Foot parking brake shown released. Lever travel and pivots are unknown.",
            (420, -150, -120),
            "handbook",
            "se2001",
        )
    )
