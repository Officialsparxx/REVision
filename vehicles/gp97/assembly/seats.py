"""1997 GTP four-door. Estimated graphite trim from the period test car.

The bucket and bench share a stitch construction, not a frame or H-point.
All numbers below are author controls in mm, not replacement seat dimensions.
"""

import numpy as np
from scipy.interpolate import PchipInterpolator

from cabin.riviera97.surfaces import rounded

from ..datums import WB
from .align import easing
from .craft import OCCUPANTS, X, Y, Z, arc, face_at
from .occupant import SEATS

LEATHER = "gpLeather"


def seam(piece, path, label, radius=1.15, double=True, *, closed=False):
    """Piping and a stitch line following the actual edge, including its roll."""
    path = np.array(path)
    if closed:
        piece.bead("gpWelt", path, radius, label=label)
        path = np.vstack([path, path[0]])
    else:
        piece.pipe("gpWelt", path, radius, 10, label=label)
    if not double:
        return
    distances = arc(path)
    if distances[-1] < 5:
        return
    at = PchipInterpolator(distances, path)
    # One quad band per short run of thread, sharing the local curve tangent.
    span = np.arange(1, distances[-1] - 3.0, 5.2)
    a, b = at(span), at(span + 3.0)
    t = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
    u = np.cross(t, np.where((abs(t[:, 0]) < 0.85)[:, None], X, Y))
    u = u / np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(t, u)
    theta = np.arange(6) * (np.pi / 3)
    ring = (radius + 0.10) * (u[:, None] * np.cos(theta)[:, None] + v[:, None] * np.sin(theta)[:, None])
    mesh = np.stack([a[:, None] + ring, b[:, None] + ring], axis=1)
    rows = np.arange(mesh.size // 3).reshape(-1, 2, 6)
    i, j = rows[:, 0], rows[:, 1]
    piece.put(
        "gpThread",
        mesh,
        np.stack([i, np.roll(i, -1, 1), np.roll(j, -1, 1), j], axis=2).reshape(-1, 4),
        label + " • stitch",
    )


def quilt(piece, at, count, cross, label):
    """The sewing lines are in the geometry so the pattern survives section cuts."""
    width = np.linspace(-1, 1, 24 * count + 1)
    for stop, end in ((0, cross), (cross, 1)):
        length = np.r_[0, 0.006, 0.014, 0.028, np.linspace(0.05, 0.95, 32), 0.972, 0.986, 0.994, 1]
        u, v = np.meshgrid(width, length)
        z = np.sin((u + 1) * count * np.pi / 2) ** 2
        ripple = (3.1 * z**0.45 + 1.4 * z) * (0.8 + 0.2 * np.sin(np.pi * v))
        edge = 1 - np.exp(-np.minimum(v, 1 - v) * 55)
        # The seam pinch is separated from the crown to keep the outline taut.
        depth = edge * (ripple + 4.7) - 1.4 * abs(u) ** 8
        q = at(u, stop + v * (end - stop), depth)
        piece.patch("gpInsert", q, label=label, light=181 + 39 * edge + 11 * z)
        for i in (0, -1):
            seam(piece, q[:, i], label + " edge")
        for i in range(1, count):
            piece.pipe("gpStitch", q[:, i * 24], 0.77, 8, label=label + " tuck")
        if stop == 0:
            seam(piece, q[0], label + " toe")
        seam(piece, q[-1], label + " border")


def bucket_pad(piece, x):
    """Raised, rolled front edge and pronounced outboard thigh bolsters."""
    stations = [
        (887, -x, 73, 154, 16),
        (895, -x, 76, 207, 41),
        (916, -x, 79, 240, 64),
        (967, -x, 75, 254, 74),
        (1056, -x, 67, 257, 71),
        (1200, -x, 54, 256, 66),
        (1350, -x, 43, 246, 61),
        (1446, -x, 46, 217, 57),
        (1474, -x, 50, 165, 31),
    ]
    params = PchipInterpolator([r[0] for r in stations], [r[2:] for r in stations])

    def swell(q, p, a, b):
        roll = 34 * np.exp(-(((abs(a) - 0.775) / 0.17) ** 2))
        q[..., 2] += roll * np.maximum(b, 0) ** 1.62 * np.sin(np.linspace(0, np.pi, len(q)))[:, None] ** 0.61
        return q

    skirt = piece.loft(LEATHER, stations, Y, -X, 4.2, 176, 10, label="Cushion roll", warp=swell)
    for p in (skirt[:, 7], skirt[:, 81]):
        seam(piece, p, "Side boxing")

    def pad(u, v, depth):
        y = 916 + 463 * v
        center, radius, thick = np.moveaxis(params(y), -1, 0)
        a = (0.617 - 0.063 * v + 0.013 * np.sin(np.pi * v)) * u
        b = (1 - abs(a) ** 4.2) ** (1 / 4.2)
        roll = 34 * np.exp(-(((abs(a) - 0.775) / 0.17) ** 2)) * b**1.62
        phase = np.interp(y, [r[0] for r in stations], np.linspace(0, np.pi, len(stations)))
        height = center + thick * b + roll * np.sin(phase) ** 0.61
        return np.stack((x + a * radius, y, height + depth + 2), axis=-1)

    quilt(piece, pad, 7, 0.45, "Thigh insert")


def bucket_back(piece, x):
    profile = [
        (109, x, 1421, 182, 34),
        (138, x, 1429, 215, 72),
        (191, x, 1443, 243, 96),
        (254, x, 1461, 249, 98),
        (368, x, 1508, 246, 86),
        (493, x, 1565, 236, 75),
        (590, x, 1612, 223, 67),
        (643, x, 1635, 209, 56),
        (666, x, 1644, 183, 43),
        (675, x, 1649, 147, 27),
    ]
    z_at = [r[0] for r in profile]
    spine = PchipInterpolator(z_at, [r[2:] for r in profile])
    shoulder = PchipInterpolator(z_at, [0, 11, 45, 54, 50, 43, 23, 6, 1, 0])

    def curve(z, a, b):
        return shoulder(z) * np.exp(-(((abs(a) - 0.746) / 0.205) ** 2)) * np.maximum(-b, 0) ** 1.9

    def lumbar(q, p, a, b):
        q[..., 1] -= curve(p[:, 0, None], a, b)
        return q

    sides = piece.loft(
        LEATHER, profile, power=3.9, count=192, per_span=9, label="Backrest and wings", warp=lumbar
    )
    for i in (9, 87, -13, 109):
        seam(piece, sides[:, i], "Backrest piping", double=i < 0 or i > 96)

    def panel(u, v, depth):
        z = 135 + v * 506
        y, width, thick = np.moveaxis(spine(z), -1, 0)
        a = (0.56 + 0.05 * v - 0.03 * np.sin(np.pi * v)) * u
        b = -((1 - abs(a) ** 3.9) ** (1 / 3.9))
        return np.stack([x + a * width, y + b * thick - curve(z, a, b) - depth - 2, z], axis=-1)

    quilt(piece, panel, 7, 0.53, "Lumbar insert")
    piece.loft(
        "gpVinyl",
        [
            (159, x, 1500, 134, 7),
            (223, x, 1532, 189, 14),
            (409, x, 1615, 197, 11),
            (503, x, 1656, 186, 10),
            (518, x, 1659, 162, 5),
        ],
        power=3.8,
        label="Map pocket",
    )
    seam(
        piece,
        [(x + q, 1664 - 9 * (q / 178) ** 4, 511 + 5 * (q / 178) ** 2) for q in np.linspace(-178, 178, 68)],
        "Map pocket welt",
    )


def open_rest(piece, x):
    """Bent annular cushion. Preserve the through-opening and the pair of posts."""
    frame = face_at([x, 1668, 790], X, Z + 0.19 * Y)
    surround = []
    for d, w, h, r, lift in (
        (0, 323, 179, 58, 0),
        (21, 319, 176, 57, 0),
        (37, 302, 166, 54, 0),
        (47, 278, 142, 47, 1),
        (49, 255, 120, 41, 2),
        (46, 225, 101, 37, 3),
        (36, 208, 84, 32, 4),
        (22, 197, 74, 29, 5),
        (0, 192, 71, 27, 5),
        (-25, 199, 77, 29, 5),
        (-39, 213, 92, 34, 4),
        (-43, 242, 119, 42, 2),
        (-41, 277, 144, 50, 1),
        (-33, 303, 166, 53, 0),
        (-19, 318, 175, 57, 0),
    ):
        u, v = rounded(0, lift, w, h, r, 24).T
        surround.append(frame.at(u, v, d + 13 * (u / 166) ** 2))
    piece.patch(LEATHER, surround, ring=True, loop=True, label="Open head restraint")
    for i in (0, 8):
        seam(piece, surround[i], "Headrest joint", 0.97, closed=True)
    for side in (-1, 1):
        base = [x + side * 77, 1646, 664]
        piece.turn("gpZinc", base, Z + 0.13 * Y, [(0, 6.3), (52, 6.3)], 36, label="Guide post")
        piece.turn("gpRubber", base, Z, [(0, 13), (11, 16), (16, 15), (18, 11)], 48, label="Guide collar")


def track(piece, ref, hand):
    x = ref.cushion
    center = np.mean(ref.mounts)
    pad_z = ref.bolt[2] - 12.0
    for side in (1, -1):
        outer = side == hand
        ax = x + side * 173
        bx = ref.bolt[0] if outer else ax + side * 26
        piece.block("gpSteel", (ax, center, pad_z + 5), (32, 511, 21), 5, 1.8, "Fixed track")
        piece.block("gpDeep", (ax, center, pad_z + 23), (24, 425, 18), 5, 1.5, "Seat runner")
        for k, y in enumerate(ref.mounts):
            piece.block(
                "gpSteel",
                ((ax + bx) / 2, y, (pad_z - 83) / 2),
                (abs(ax - bx) + 32, 54, pad_z + 83),
                6,
                2,
                "Pedestal",
            )
            # Smooth visual fastener keeps the unconfirmed head and drive
            # shape out of the hardware library. Top centre is the landmark.
            piece.turn(
                "gpZinc",
                (bx, y, pad_z),
                Z,
                [(-1, 12), (2, 12), (2, 9), (11, 9), (12, 8)],
                48,
                label="Outer bolt reference" if outer and not k else "Inferred attachment",
            )
            sign = 1 - 2 * k
            piece.pipe(
                "gpSteel",
                [(ax, y, pad_z + 25), (ax, y + sign * 38, 12), (ax, y + sign * 67, 32)],
                [9, 11, 9],
                step=8,
                label="Lift arm",
            )
        out = 220 if outer else 176
        piece.turn(
            "gpVinyl",
            (x + side * out, 1422 + ref.offset, 103),
            side * X,
            [(0, 55), (19, 57), (31, 54), (33, 36), (35, 32)],
            label="Recliner surround",
        )
    piece.block("gpDeep", (x, 1218 + ref.offset, 13), (406, 406, 36), 13, 3, "Seat base")
    out = x + hand * 245
    f = face_at((out, 1203, 24), hand * Y)
    f.key("Valance", "gpVinyl", 0, 0, 438, 84, (23, 34, 34, 24), -39, 12, 11)
    if hand > 0:
        f.key("Six-way recess", "gpDeep", -65, 0, 177, 68, 26, 11, 14, 2)
        f.key("Seat travel and tilt", "gpRubber", -98, -7, 76, 19, 8, 13, 28, 5)
        f.offset(-34, 6, 13, 22).key("Seat rocker", "gpRubber", 0, 0, 17, 46, 7, 0, 14, 4)
        f.cap("Lumbar", "gpVinyl", 0, 0, 14, 13, 27, 3)
        f.key("Lumbar rib", "gpDeep", 0, 0, 6, 22, 2, 27, 30)
    else:
        piece.pipe(
            "gpSteel",
            [(x + 20, 1047, 5), (x + 20, 912, -14), (x - 3, 871, -23), (x - 50, 870, -22)],
            5.7,
            step=6,
            label="Manual slide release",
        )
        piece.block("gpRubber", (x - 51, 871, -22), (108, 33, 22), 9, 6, "Release grip")
    f.offset(128 * hand, 26, 12, 11 * hand).key("Recliner lever", "gpRubber", 0, 0, 127, 26, 12, 0, 19, 5)
    piece.panel(f)


def bench(piece):
    """Continuous rear bench with a separate stowed center panel."""
    bottom = [
        (1862, 0, 105, 518, 24),
        (1875, 0, 108, 595, 49),
        (1909, 0, 105, 658, 75),
        (2002, 0, 96, 685, 83),
        (2192, 0, 94, 683, 72),
        (2340, 0, 98, 664, 53),
        (2385, 0, 101, 652, 48),
        (2425, 0, 110, 614, 35),
        (2450, 0, 112, 548, 18),
    ]
    back = [
        (107, 0, 2390, 580, 58),
        (177, 0, 2409, 626, 73),
        (285, 0, 2462, 642, 87),
        (494, 0, 2542, 633, 79),
        (574, 0, 2574, 612, 62),
        (615, 0, 2593, 579, 50),
        (632, 0, 2594, 530, 34),
        (638, 0, 2595, 452, 18),
    ]
    for rows, direction, right, label in ((bottom, Y, -X, "Base"), (back, Z, X, "Backrest")):
        sides = piece.loft(LEATHER, rows, direction, right, 6, 224, 8, label=label)
        for i in (5, 107) if direction is Y else (118, 218):
            seam(piece, sides[:, i], label + " piping", double=False)

    def half(section, x, coord):
        p = np.array(section)
        center, width, radius = np.moveaxis(PchipInterpolator(p[:, 0], p[:, 2:])(coord), -1, 0)
        return center, radius * (1 - abs(x / width) ** 6) ** (1 / 6)

    for hand in (1, -1):

        def pad(u, v, depth, side=hand):
            x = side * 362 + u * (202 - 17 * v)
            y = 1921 + 413 * v
            z, r = half(bottom, x, y)
            return np.stack([x, y, z + r + depth + 2 + 10 * u**4], axis=-1)

        def panel(u, v, depth, side=hand):
            z = 162 + v * 425
            x = side * (360 - 12 * v) + u * (191 - 11 * v)
            y, r = half(back, x, z)
            return np.stack([x, y - r - depth - 2 - 14 * u**4, z], axis=-1)

        quilt(piece, pad, 7, 0.46, "Rear cushion")
        quilt(piece, panel, 7, 0.57, "Rear squab")
        piece.loft(
            LEATHER,
            [
                (491, hand * 361, 2522, 111, 36),
                (575, hand * 361, 2551, 171, 64),
                (640, hand * 361, 2573, 151, 63),
                (672, hand * 361, 2583, 119, 38),
                (678, hand * 361, 2582, 85, 22),
            ],
            power=3.6,
            label="Shoulder bolster",
        )
    f = face_at((0, 2406, 346), X, Z + 0.38 * Y)
    f.key("Pass-through surround", "gpWelt", 0, 0, 306, 415, 39, -28, 9, 9)
    f.key("Stowed armrest", LEATHER, 0, 0, 292, 401, 32, 8, 27, 13)
    f.key("Pull", "gpWebbing", 0, 168, 65, 17, 8, 25, 34, 4)
    piece.panel(f)


def build(studio):
    for hand, suffix, name in OCCUPANTS:
        item = studio.part(
            "bucket" + suffix,
            name + " leather bucket",
            "seats",
            "1997 Canadian sedan centres and outer bolt. Mid travel assumed. GTP foam and track inferred.",
            (hand * 480, 0, 440),
            "roadTest",
            "handbook",
            "cabinDims",
            "pmg97",
        )
        ref = SEATS[hand]
        bucket_pad(item, ref.cushion)
        # The pan angle was measured with a manikin. Use only part of
        # its pitch in the unloaded upholstery. Do not fit a loaded H-point.
        rise = 0.59 * np.tan(np.radians(ref.pan_angle))
        for _, points, _, _, _ in item.items:
            points[:, 0] = ref.cushion + 0.891 * (points[:, 0] - ref.cushion)
            points[:, 2] += 23 + np.clip(1340 - points[:, 1], -80, 380) * rise
            points[:, 1] += ref.offset
        start = len(item.items)
        bucket_back(item, ref.back)
        open_rest(item, ref.back)
        tilt = np.tan(np.radians(ref.back_angle)) - (1635 - 1443) / (643 - 191)
        for _, points, _, _, _ in item.items[start:]:
            points[:, 0] = ref.back + 0.893 * (points[:, 0] - ref.back)
            points[:, 1] += ref.offset + tilt * (points[:, 2] - 191)
        track(item, ref, hand)
    rear = studio.part(
        "rearSeat",
        "Rear bench and stowed armrest",
        "seats",
        "Graphite trim study. Rear contours and the optional pass-through are provisional.",
        (0, 420, 430),
        "rearTrim",
        "handbook",
        "cabinDims",
    )
    bench(rear)
    # The cushion turns around the wheelhouse. Apply the very same relief
    # to the welting and the quilt, with a positive lateral scale everywhere.
    for _, p, _, _, _ in rear.items:
        x, y, z = p.T
        radius = np.hypot(y - WB, z)
        inside = 1 - easing(radius, 465, 525)
        x -= np.sign(x) * 0.77 * np.maximum(abs(x) - 470, 0) * inside
