"""Perimeter sections of the 2002 Z28. Estimated outer skin in vehicle mm.

S follows the left half of the car from nose to tail. Along the doors S is Y.
At the two ends S wraps around the corner, so the lamps can wrap with it.
No inner sheet, aperture thickness, tolerance or mounting point is implied.
"""

from functools import lru_cache

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from vehicles.common.mesh import unit

from .canopy import sections
from .design import D

FRONT, FENDER, QUARTER, REAR = -1800, -620, 3180, 4430
NOSE = -D["frontOverhang"]
TAIL = D["wheelbase"] + D["rearOverhang"]
HALF = D["width"] / 2


def flank(y, lip, hip, crease, step, shoulder, edge):
    """Side profiles stay at a single station until the skin turns around a corner."""
    return (y, (lip[0], y, lip[1]), (hip, y), (crease[0], y, crease[1]),
            (step, y), (shoulder, y), (edge[0], y, edge[1]))


# Each row contains S, lower lip XYZ, bumper/rocker XY, crease XYZ, return XY,
# shoulder XY and outer edge XYZ. Crease follows the molding below the door.
# The two extra shoulder stations are interpolated in height, not separate sheets.
# Coordinates are freeform estimates from the views identified in photos.json.
GUIDES = [
    (FRONT, (0, -1106, -98), (0, -1141), (0, NOSE, 167), (0, -1154), (0, -1084), (0, -970, 394)),
    (-1520, (273, -1094, -98), (279, -1128), (280, -1141, 168), (280, -1139),
     (275, -1072), (250, -957, 385)),
    (-1320, (462, -1062, -95), (472, -1099), (475, -1112, 169), (475, -1110),
     (463, -1055), (436, -932, 375)),
    (-1140, (621, -1014, -94), (639, -1048), (643, -1064, 170), (643, -1061),
     (630, -1000), (581, -892, 390)),
    (-985, (738, -946, -92), (764, -980), (769, -994, 172), (768, -992),
     (756, -928), (692, -837, 414)),
    (-860, (813, -850, -88), (842, -882), (850, -891, 176), (849, -889),
     (832, -848), (756, -763, 434)),
    (-737, (854, -738, -85), (887, -750), (895, -752, 180), (894, -751),
     (872, -739), (790, -704, 449)),
    flank(FENDER, (872, -84), 907, (915, 186), 914, 889, (802, 460)),
    flank(-420, (885, -89), 913, (923, 195), 921, 905, (804, 488)),
    flank(-160, (894, -91), 921, (932, 201), 930, 916, (809, 523)),
    flank(80, (896, -95), 922, (934, 207), 932, 919, (815, 546)),
    flank(370, (886, -101), 921, (932, 213), 930, 915, (823, 554)),
    flank(635, (872, -104), 918, (930, 220), 928, 909, (836, 552)),
    flank(1040, (860, -103), 912, (927, 230), 925, 907, (849, 551)),
    flank(1540, (861, -102), 912, (927, 244), 925, 909, (860, 577)),
    flank(1980, (869, -100), 918, (931, 255), 929, 916, (866, 603)),
    flank(2210, (878, -98), 922, (935, 262), 933, 923, (868, 616)),
    flank(2460, (887, -96), 928, (939, 270), 938, 930, (862, 629)),
    flank(2566, (890, -94), 930, (HALF, 272), 939, 931, (859, 633)),
    flank(2660, (891, -92), 931, (939, 274), 938, 930, (856, 637)),
    flank(2940, (887, -85), 927, (934, 280), 933, 927, (850, 652)),
    flank(3080, (882, -80), 925, (930, 283), 927, 921, (839, 657)),
    flank(QUARTER, (877, -74), 921, (925, 284), 919, 911, (829, 655)),
    (3320, (858, 3311, -67), (904, 3324), (908, 3323, 287), (890, 3311),
     (886, 3311), (797, 3304, 646)),
    (3460, (818, 3437, -54), (860, 3460), (862, 3458, 288), (834, 3417),
     (831, 3413), (752, 3404, 623)),
    (3600, (739, 3540, -47), (766, 3580), (765, 3573, 284), (737, 3497),
     (733, 3494), (675, 3471, 590)),
    (3770, (600, 3623, -44), (619, 3670), (617, 3658, 278), (594, 3552),
     (598, 3555), (567, 3516, 562)),
    (3990, (395, 3675, -50), (418, 3725), (412, 3710, 271), (398, 3582),
     (397, 3596), (382, 3555, 542)),
    (4210, (201, 3702, -61), (211, 3749), (207, 3731, 267), (202, 3594),
     (201, 3610), (194, 3571, 536)),
    (REAR, (0, 3712, -65), (0, TAIL), (0, 3739, 265), (0, 3599), (0, 3614), (0, 3577, 533)),
]


def _loft(columns, start=1, end=-1):
    """Meet the opposite body half with a horizontal transverse tangent."""
    a, b = np.zeros_like(columns[0], dtype=float), np.zeros_like(columns[0], dtype=float)
    a[..., 0], b[..., 0] = start, end
    return CubicSpline([row[0] for row in GUIDES], columns, bc_type=((1, a), (1, b)))


@lru_cache(maxsize=1)
def glass():
    """Use the actual glass boundary for the upper door edge, cowl and hatch surround."""
    top, side = sections()
    edge = side[:, -1, :]
    return PchipInterpolator(edge[:, 1], edge), top[0].copy(), top[-1].copy(), edge.copy()


@lru_cache(maxsize=1)
def _guides():
    _, low, hip, fold, inset, shoulder, top = zip(*GUIDES, strict=True)
    return _loft(np.stack((low, fold, top), axis=1)), _loft(np.stack((hip, inset, shoulder), axis=1))


def boundaries(s):
    """Lower edge, crease at molding height, upper edge. Supports vectorized S."""
    s = np.asarray(s, float)
    low, fold, high = np.moveaxis(_guides()[0](s), -2, 0)
    belt, _, _, end = glass()
    use = (s >= end[0, 1]) & (s <= end[-1, 1])
    high = np.where(use[..., None], belt(np.clip(s, end[0, 1], end[-1, 1])), high)
    # A station in the straight portion is a plane normal to Y, including near the turns.
    straight = (s >= FENDER) & (s <= QUARTER)
    for p in (low, fold, high):
        p[..., 1] = np.where(straight, s, p[..., 1])
    return low, fold, high


def heights(s):
    return tuple(p[..., 2] for p in boundaries(s))


def _section(s):
    """Vertical interpolation stations with a rolled edge under each rocker."""
    low, fold, high = boundaries(s)
    hip, inset, shoulder = np.moveaxis(_guides()[1](s), -2, 0)
    straight = (s >= FENDER) & (s <= QUARTER)
    for p in (hip, inset, shoulder):
        p[..., 1] = np.where(straight, s, p[..., 1])
    a, b, c = low[:, :2], fold[:, :2], high[:, :2]
    z0, z1, z2 = low[:, 2], fold[:, 2], high[:, 2]
    # Leave the rear projection on the painted lip above the registration
    # recess. A peak inside the material removed by WELL would shorten the car.
    hip_at = 0.53 + 0.17 * np.clip((s - 3560) / 710, 0, 1)
    z = np.column_stack([
        z0, z0 + 9, z0 + (z1 - z0) * hip_at, z1 - 26, z1 - 8, z1, z1 + 13,
        z1 + (z2 - z1) * 0.51, z2 - 28, z2 - 6, z2,
    ])
    p = np.stack([
        a, a * 0.54 + hip * 0.46, hip, hip * 0.06 + b * 0.94, b, b, inset,
        shoulder, 0.69 * shoulder + 0.31 * c, 0.34 * shoulder + 0.66 * c, c,
    ], axis=1)
    return z, p


def _slope(left, right, first, second):
    """Weighted harmonic slope of adjacent segments. Zero at a turning point."""
    together = (left * right) > 0
    u = 2 * second + first
    v = 2 * first + second
    return np.divide((u + v) * left * right, u * right + v * left, out=np.zeros_like(left), where=together)


def skin(s, z):
    """Monotone cubic through the vertical controls of each sampled station."""
    s, z = np.broadcast_arrays(s, z)
    # A centered trim piece can straddle S=FRONT or S=REAR. Evaluate its
    # far half on the real surface, never an extrapolation of the end spline.
    mirror = (s < FRONT) | (s > REAR)
    s = np.where(s < FRONT, 2 * FRONT - s, np.where(s > REAR, 2 * REAR - s, s))
    flat = z.ravel()
    knots, p = _section(s.ravel())
    i = np.arange(len(flat))
    j = ((flat[:, None] >= knots).sum(1) - 1).clip(0, knots.shape[1] - 2)
    if (np.diff(knots, axis=1) <= 0).any():
        raise ValueError("Vertical styling controls are crossed")
    h = np.diff(knots, axis=1)[..., None]
    slopes = np.diff(p, axis=1) / h
    mid = _slope(slopes[:, :-1], slopes[:, 1:], h[:, :-1], h[:, 1:])
    deriv = np.concatenate([slopes[:, :1], mid, slopes[:, -1:]], axis=1)
    span = h[i, j]
    u = (flat - knots[i, j])[:, None] / span
    w = u * u * (3 - 2 * u)
    xy = (p[i, j] * (1 - w) + p[i, j + 1] * w
          + u * (1 - u) * span * ((1 - u) * deriv[i, j] - u * deriv[i, j + 1]))
    xy[mirror.ravel(), 0] *= -1
    return np.column_stack([xy, flat]).reshape(s.shape + (3,))


def normal(s, z):
    """Outward normals use the same smooth surface on either side of a split."""
    a = skin(np.asarray(s) + 0.2, z) - skin(np.asarray(s) - 0.2, z)
    b = skin(s, np.asarray(z) + 0.2) - skin(s, np.asarray(z) - 0.2)
    return unit(np.cross(a, b))


def wrap(s, z, offset=0.0):
    """Follow an estimated painted surface for exterior trim, in mm."""
    return skin(s, z) + np.asarray(offset)[..., None] * normal(s, z)
