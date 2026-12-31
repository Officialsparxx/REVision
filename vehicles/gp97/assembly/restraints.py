"""Unoccupied seat-belt appearance. No restraint design, routing or use claim."""

import numpy as np
from scipy.interpolate import CubicSpline

from ..mesh import unit
from .craft import OCCUPANTS, X, Y, Z, arc, face_at
from .instruments import BLACK, SIGNAL


def web(piece, path, axis, label):
    """Wide webbing with selvages. Keep the ribbon perpendicular to the path."""
    path = np.array(path)
    s = arc(path)
    q = CubicSpline(s, path, bc_type="natural")(np.linspace(0, s[-1], int(s[-1] / 7) + 7))
    tangent = unit(np.gradient(q, axis=0))
    w = unit(axis - (tangent @ axis)[:, None] * tangent)
    n = np.cross(tangent, w)
    off = np.array(
        [
            (-23, 0.4),
            (-22.5, 0.7),
            (-20.5, 0.7),
            (-20, 0.4),
            (-14, 0.7),
            (0, 1.3),
            (14, 0.7),
            (20, 0.4),
            (20.5, 0.7),
            (22.5, 0.7),
            (23, 0.4),
        ]
    )
    ribbon = q[:, None] + w[:, None] * off[:, 0, None] + n[:, None] * off[:, 1, None]
    piece.patch("gpWebbing", ribbon, label=label)
    piece.patch("gpWebbing", ribbon - n[:, None] * 0.72, flip=True, label=label)
    for i in (0, -1):
        piece.pipe("gpWelt", ribbon[:, i], 0.84, 8, label="Selvage")


def buckle(piece, point, rear=False):
    f = face_at(point, -X, -Y - 0.29 * Z)
    f.key("Buckle body", "gpWelt", 0, 0, 36, 65, 9, -17 if rear else -64, 4, 4.8)
    f.key("Release", SIGNAL, 0, 12, 30, 28, 7, 3.7, 8, 2.3)
    f.key("Tongue slot", BLACK, 0, -12, 28, 8, 2, 3.8, 5, 0.6)
    f.key("Guide", "gpSteel", 0, -12, 23, 2, 0.7, 5, 5.3, 0.14)
    piece.panel(f)
    if not rear:
        piece.pipe(
            "gpRubber",
            [f.at(0, 0, -52), f.at(0, -24, -142), f.at(0, -28, -203)],
            [16, 11, 13],
            20,
            6,
            label="Receptacle stalk",
        )


def travel(piece, side):
    p = face_at((621 * side, 1620, 811), -side * Y, Z - side * 0.41 * X)
    p.key("Height adjuster", "gpVisor", 0, 0, 72, 182, 25, -9, 12, 8)
    p.key("Guide slot", "gpWelt", 0, 2, 43, 148, 15, 12, 14, 0.7)
    p.key("Slide", "gpVisor", 0, 3, 65, 71, 17, 14, 35, 6)
    p.key("Release", "gpRubber", 0, 19, 38, 14, 6, 34, 39, 2)
    p.key("Belt passage", BLACK, 0, -15, 52, 8, 4, 34.8, 37.1, 0.8)
    piece.panel(p)


def latch(piece, at, right):
    f = face_at(at, right)
    f.key("Sliding plate", "gpWelt", 0, 0, 60, 39, 12, -5, 5, 2)
    f.key("Tongue", "gpZinc", 0, -34, 26, 36, 7, -2, 1, 1)
    f.key("Opening", BLACK, 0, -39, 12, 13, 2, 0.95, 1.3, 0.1)
    piece.panel(f)


def build(studio):
    front = studio.part(
        "beltsFront",
        "Front belts and height adjusters",
        "seats",
        "Unoccupied positions and approximate anchors. No restraint simulation.",
        (0, 260, 240),
        "handbook",
        "roadTest",
    )
    rear = studio.part(
        "beltsRear",
        "Rear shoulder belts and center lap belt",
        "seats",
        "The center position has a lap belt. Estimated stored positions and hardware.",
        (0, 390, 290),
        "handbook",
    )
    for side, _, _ in OCCUPANTS:
        travel(front, side)
        web(
            front,
            [
                (side * x, y, z)
                for x, y, z in [
                    (594, 1620, 784),
                    (645, 1604, 698),
                    (679, 1581, 514),
                    (680, 1543, 303),
                    (680, 1510, 138),
                    (676, 1501, -51),
                ]
            ],
            Y,
            "Front shoulder belt",
        )
        buckle(front, (side * 120, 1369, 166))
        latch(front, (side * 670, 1548, 330), -side * Y)
        web(
            rear,
            [
                (side * x, y, z)
                for x, y, z in [
                    (572, 2622, 636),
                    (570, 2581, 658),
                    (573, 2526, 630),
                    (579, 2468, 521),
                    (580, 2406, 375),
                    (589, 2353, 244),
                    (607, 2333, 174),
                    (619, 2341, 143),
                    (621, 2354, 98),
                ]
            ],
            X,
            "Outboard shoulder belt",
        )
        buckle(rear, [side * 190, 2254, 211], True)
        latch(rear, [580 * side, 2386, 366], -X)
    web(
        rear,
        [
            (-118, 2263, 184),
            (-87, 2234, 179),
            (-47, 2210, 181),
            (27, 2204, 180),
            (78, 2215, 175),
            (96, 2247, 184),
        ],
        Y + 0.09 * Z,
        "Center lap belt",
    )
    buckle(rear, [103, 2251, 194], True)
