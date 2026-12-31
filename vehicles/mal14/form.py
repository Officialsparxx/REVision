"""MY14 body sections and shared datums for the visible components.

s goes from the nose centre around the vehicle's left side to the tail
centre. It is Y between the bumper returns. These are estimated, editable
styling controls, *not* measured panel stations. z is height from the road.
"""

import numpy as np

from .applications import BACK, COWL, HUB, NOSE, TAIL, WB, WIDTH
from .geometry import band, bell, ease, graph, mix, xyz

F, R = -1630.0, 4500.0
A_POST, C_POST = 493.0, 3150.0
FRONT_CORNER, REAR_CORNER = -884.0, 3716.0
ARCH_R, ARCH_H = 386.0, 392.0
LIP = 8.6
# Horizontal construction curves. The fender crown, rising belt and deck
# kick are read against the 1LT side image. The glazing follows this edge.
edge = graph(
    (F, 751),
    (-1340, 756),
    (-1160, 761),
    (-1050, 772),
    (-947, 791),
    (-824, 807),
    (-625, 821),
    (-470, 839),
    (-265, 859),
    (-20, 898),
    (196, 929),
    (350, 935),
    (A_POST, 918),
    (880, 947),
    (1250, 974),
    (1620, 999),
    (2110, 1034),
    (2390, 1055),
    (2660, 1076),
    (2890, 1089),
    (C_POST, 1094),
    (3350, 1089),
    (3570, 1084),
    (REAR_CORNER, 1092),
    (3900, 1106),
    (4190, 1119),
    (R, 1123),
)
sill = graph(
    (F, 166),
    (-1250, 163),
    (-800, 165),
    (-565, 158),
    (-390, 162),
    (395, 193),
    (1210, 201),
    (2350, 217),
    (3070, 256),
    (3230, 263),
    (3460, 294),
    (3680, 343),
    (3900, 348),
    (R, 330),
)
# Parametric plan projection, before fascia recesses and chine offsets.
x_plan = graph(
    (F, 0),
    (-1210, 420),
    (-1090, 538),
    (-964, 653),
    (-845, 752),
    (-756, 812),
    (-670, 857),
    (-598, 884),
    (-534, 899),
    (-455, 909),
    (-402, 914),
    (-240, 918.5),
    (-60, WIDTH / 2 - LIP),
    (174, 918.4),
    (436, 914.5),
    (1260, 907),
    (1800, 908),
    (2300, 915.6),
    (2715, WIDTH / 2 - LIP),
    (2990, 917),
    (3180, 911),
    (3290, 905),
    (3380, 899),
    (3460, 891),
    (3550, 870),
    (3660, 813),
    (3750, 738),
    (3850, 647),
    (3960, 540),
    (4120, 380),
    (R, 0),
)
y_plan = graph(
    (F, NOSE),
    (-1480, NOSE + 4),
    (-1210, NOSE + 34),
    (-1090, NOSE + 58),
    (-964, NOSE + 96),
    (-845, NOSE + 154),
    (-756, NOSE + 212),
    (-670, NOSE + 285),
    (-598, NOSE + 369),
    (-534, -540),
    (-455, -455),
    (-402, -402),
    (0, 0),
    (1580, 1580),
    (3180, 3180),
    (3290, 3290),
    (3380, 3380),
    (3460, 3463),
    (3550, 3557),
    (3660, 3652),
    (3750, 3723),
    (3850, 3792),
    (3960, 3836),
    (4120, 3865),
    (4370, TAIL - 1),
    (R, TAIL),
)
# Setback at each end from the bumper centre datum. The fascia parts use
# this very same relief map, including the lip and license depression.
nose_depth = graph(
    (125, 116),
    (160, 68),
    (196, 43),
    (215, 24),
    (232, 21),
    (253, 36),
    (298, 16),
    (335, 5.4),
    (360, 2.6),
    (421, 0),
    (454, 0),
    (505, 6),
    (584, 18),
    (617, 23),
    (660, 32),
    (711, 59),
    (735, 75),
    (751, 89),
    (780, 124),
    (847, 163),
    (910, 185),
)
tail_depth = graph(
    (230, 146),
    (330, 66),
    (360, 45),
    (390, 30),
    (431, 23),
    (490, 16),
    (530, 12),
    (585, 6),
    (656, 0),
    (668, 0),
    (702, 5),
    (739, 22),
    (774, 59),
    (820, 93),
    (865, 103),
    (938, 111),
    (1010, 133),
    (1050, 142),
    (1080, 135),
    (1106, 113),
    (1123, 117),
    (1170, 156),
)
# The character line runs through the handles, then disappears into a
# stronger rising hip. A second return rolls under the lower door.
line = graph(
    (-1200, 568),
    (-680, 612),
    (-255, 686),
    (155, 727),
    (635, 766),
    (1450, 815),
    (2280, 875),
    (2710, 915),
    (3060, 945),
    (3450, 961),
    (R, 965),
    smooth=True,
)
lower_line = graph((-600, 243), (441, 287), (1290, 323), (2180, 372), (3070, 421), (R, 521))
# Parametric door edges, queried also by the handles, molding and sills.
front_cut = graph(
    (229, 537), (294, 518), (431, 493), (575, 471), (732, 455), (840, 465), (918, A_POST), (1100, 518)
)
center_cut = graph((213, 1578), (325, 1567), (588, 1566), (793, 1571), (1001, 1599), (1400, 1668))
rear_cut = graph(
    (268, 2126),
    (297, 2190),
    (350, 2234),
    (613, 2405),
    (879, 2586),
    (1006, 2665),
    (1053, 2679),
    (1075, 2663),
    (1140, 2616),
)


def arch_distance(s, z):
    d = np.minimum(abs(s), abs(s - WB))
    # Circular rather than a polygonal car-side mask. Tangent extensions
    # below the hubs give both wheel openings their vertical return.
    return np.hypot(d, np.maximum(z - HUB, 0) * ARCH_R / ARCH_H)


def recess(u, v, a, b, p=4, fade=0.22):
    r = (abs(u / a) ** p + abs(v / b) ** p) ** (1 / p)
    return ease((1 - r) / fade)


def flank(s):
    return ease((s + 960) / 640) * ease((3990 - s) / 774)


def base(s, z, lift=0):
    """Form the outer panel. Positive lift is toward the exterior."""
    s, z = np.broadcast_arrays(s, z)
    a, b = s - F, R - s
    proj = flank(s)
    front = 1 - ease((s + 973) / 545)
    back = ease((s - 3230) / 625)
    d = np.maximum(0, edge(s) - z)
    arc = arch_distance(s, z)
    # High waist roll. Control the transition out of the fender and into
    # the side glass independently from the wheel-arch flare.
    waist = 1 - ease(d / 192)
    inset = 44 * waist + 39 * bell(d / 52) + 10 * bell(d / 17)
    inset *= 0.55 + 0.45 * band(s, 150, 3340, 345)
    inset *= 1 - 0.38 * bell((s - 2870) / 402)
    cut = z - line(s)
    ridge = 3.1 * bell(cut / 11.5) - 3.6 * bell((cut + 62) / 66)
    ridge += 2.7 * np.tanh(cut / 10)
    hip = 8.1 * bell((z - 1010) / 59) * bell((s - 2870) / 541)
    ridge *= band(s, -615, 2990, 407)
    base_line = lower_line(s)
    bottom = 26 * bell((z - 442) / 224) + 17 * bell((z - 245) / 105) + 33 * bell((z - 168) / 41)
    crease = (
        7.4 * ease((base_line - z) / 36)
        - 5 * bell((z - base_line - 9) / 16)
        - 6 * bell((z - 250 - (s - 420) * 0.015) / 10)
    ) * band(s, 344, 2420, 235)
    # The stamped cups are not door hardware. Both halves share their
    # section, but each belongs to its own door skin.
    bowl = 0.0
    for v, h in PULLS:
        bowl += 21 * recess(s - v, z - h, 99, 53, 2, 0.55)
    sharp = (LIP + 3.4) * (0.61 * bell((arc - 405) / 29) + 0.39 * bell((arc - 397) / 12))
    roll = 10 * ease((arc - 421) / 25) * bell((arc - 456) / 105)
    # A flatter landing around the cups keeps the pull crowns inboard of
    # the arch peaks. The upper return continues to the same glass base.
    settle = 8 * bell(cut / 96) * band(s, 686, 2785, 433)
    x = x_plan(s) + proj * (-inset + ridge + hip - bottom + crease - bowl + sharp - roll - settle)
    # Tuck the chin under and the bumper corners in at both ends.
    x -= (
        (1 - proj)
        * np.minimum(x_plan(s) / 790, 1)
        * (17 * bell((z - 326) / 150) + 14 * bell((z - 713) / 167) + 16 * bell((z - 1051) / 125))
    )
    x -= proj * 16 * bell((z - sill(s)) / 25)
    y = y_plan(s) + front * nose_depth(z) - back * tail_depth(z)
    # A real indentation for the blank rear plate pocket, the bumper
    # kick below each rear reflector and the front grille bridge.
    y -= 65 * recess(b, z - 536, 416 - 0.24 * (z - 536), 128, 6, 0.26)
    y -= 20 * bell((z - 513) / 32) * band(b, 424, 1055, 210)
    y += 16 * bell((a - 513 - 0.24 * (z - 453)) / 37) * band(z, 251, 696, 126)
    # The local horizontal normal is circumferential near the returns.
    f = np.clip((s - F - 517) / 691, 0, 1)
    r = np.clip((R - s - 538) / 700, 0, 1)
    angle = np.minimum(f, r) * np.pi / 2
    return xyz(x + np.sin(angle) * lift, y + (2 * (s > 2000) - 1) * np.cos(angle) * lift, z)


PULLS = ((1399.0, 812.0), (2351.0, 880.0))


def front(u, z, lift=0):
    return base(F + abs(u), z, lift) * xyz(np.where(u < 0, -1.0, 1.0), 1.0, 1.0)


def rear(u, z, lift=0):
    return base(R - abs(u), z, lift) * xyz(np.where(u < 0, -1.0, 1.0), 1.0, 1.0)


def shoulder(s):
    return base(s, edge(s))


# The curves at the two greenhouse boundaries are also used by the lids.
# They keep the shadow line and glass base separate from the ends of the hood.
def lower_glass(aft, q):
    k = abs(q)
    side = shoulder(C_POST if aft else A_POST)
    y = mix(BACK if aft else COWL, side[1], k**2.18)
    z = mix(1146 if aft else 1001, side[2], 0.72 * k * k + 0.28 * k**6)
    return xyz(q * side[0], y, z)


hood_z = graph(
    (0, 751),
    (0.045, 787),
    (0.123, 825),
    (0.208, 862),
    (0.411, 916),
    (0.681, 968),
    (0.9, 996),
    (1, 1001),
    smooth=True,
)
deck_z = graph((0, 1123), (0.058, 1145), (0.122, 1151), (0.31, 1146), (0.58, 1143), (1, 1146), smooth=True)


def lid(aft, q, t):
    """A continuous transverse patch over either pair of fenders."""
    k = abs(q)
    corner, end, centre = (REAR_CORNER, C_POST, R) if aft else (FRONT_CORNER, A_POST, F)
    crown = (deck_z if aft else hood_z)(t)
    cut = shoulder(mix(centre, corner, k))
    rail = shoulder(mix(corner, end, t))
    root = lower_glass(aft, k)
    # Coons boundary correction holds all four surrounding curves exactly.
    x = k * rail[..., 0] + (cut[..., 0] - k * shoulder(corner)[0]) * (1 - t)
    y = mix(cut[..., 1], root[..., 1], t)
    y += k**2 * (rail[..., 1] - mix(shoulder(corner)[1], shoulder(end)[1], t))
    blend = 0.72 * k**2 + 0.28 * k**6
    side = mix(crown, rail[..., 2], blend)
    z = side + (1 - t) ** 3 * (cut[..., 2] - mix(edge(centre), edge(corner), blend))
    if not aft:
        # Paired peaks converge toward the upper grille. The outer valley
        # runs directly into the hood seam. No decorative stripe geometry.
        seam = mix(0.782, 0.925, t)
        ridge = mix(0.557, 0.702, t)
        z += (
            15.8 * bell((k - ridge) / 0.046)
            - 5 * bell((k - ridge + 0.059) / 0.038)
            + 5.8 * bell((k - ridge - 0.071) / 0.103)
        ) * band(t, 0.201, 1, 0.28)
        z += (
            (
                -6.4 * bell((k - seam + 0.015) / 0.063)
                + 9.1 * bell((k - seam - 0.074) / 0.13)
                + 4.2 * bell((k - 0.964) / 0.082)
            )
            * band(t, 0.06, 1, 0.31)
            * ease((1 - k) / 0.11)
        )
    else:
        z += (
            (6.2 * bell((k - 0.81) / 0.081) - 3 * bell((k - 0.7) / 0.06))
            * np.sin(np.pi * t)
            * ease((1 - k) / 0.06)
        )
    return xyz(np.where(q < 0, -x, x), y, z)
