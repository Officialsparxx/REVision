"""F4 passenger compartment profiles shared by visible trim and the lower skin.

Coordinates follow the body drawing. The earlier H30 and H31 set provisional
heel levels. No wall gauge, attachment stack, body jig or rail pose implied.
"""

from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator

from vehicles.common.surface import smooth

from .cabin import C, seating
from .design import HERE, read

PAN = {d["id"]: d["value"] for d in read(HERE / "chassis.json")["dimensions"]}
# Short sides turn around the front wheel return and rear tub. Widths are
# estimated using those panels and the earlier trimmed cabin width guides.
half_width = PchipInterpolator(
    [256, 370, 416, 493, 630, 1880, 2000, 2090, 2140, 2260],
    [514, 525, 545, 714, 766, 766, 724, 643, 550, 546],
)


@lru_cache(maxsize=1)
def floor_profile():
    _, _, a = seating()
    _, _, b = seating(True)
    f, r = a - C["heelDrop99"], b - C["rearDrop99"]
    return PchipInterpolator(
        [256, 327, 400, 498, 568, 846, 1001, 1240, 1480, 1585, 1690, 1830, 2034, 2180, 2260],
        [259, 135, f + 67, f + 7, f, f, f + 5, f + 9, f + 1, r + 1, r, r + 6, r + 17, r + 99, r + 248],
    )


def passenger_rise(x, y):
    """Right side only. Leave a flatter strip along the outboard edge of the mat."""
    x, y = np.broadcast_arrays(x, y)
    run = smooth((y - 405) / 213) * smooth((1284 - y) / 236)
    edge = 441 + 34 * np.cos((y - 879) / 167)
    across = smooth((-x - 108) / 80) * smooth((edge + x) / 192)
    return PAN["hump"] * across * run


def carpet(x, y):
    """Top envelope. The driver's pedal references stay on the lower floor."""
    x, y = np.broadcast_arrays(x, y)
    h = floor_profile()(y)
    hump = 139 / (1 + np.exp((abs(x) - 122) / 15))
    edge = 114 * np.clip((abs(x) - 631) / 147, 0, 1)**2.37
    kick = 223 * np.maximum(0, (632 - y) / 397)**1.5 * np.maximum(0, (abs(x) - 431) / 325)**2.1
    return np.stack([x, y, h + hump + edge + kick + passenger_rise(x, y)], axis=-1)


def layout():
    _, y, z = seating(True)
    # Preliminary rear-back tangent 245 mm aft at shelf level. See the backrest
    # and upholstery check before interpreting any model-to-reference difference.
    start = y + 245
    level = z + C["rearBackRise"] - C["cargoHeight"]
    return start, level, start + C["cargoRear"]


def cargo_samples():
    start, h, rear = layout()
    # The step in the carpet is one continuous cross-car section. Preserve
    # the short radii at its two bends in the authoring grid.
    row = np.array([
        (start - 33, h, 550), (start + 119, h, 550), (start + 340, h, 546),
        (rear - 451, h, 543), (rear - 438, h - 4, 542),
        (rear - 430, h - 17, 540), (rear - 422, h - 42, 535),
        (rear - 413, h - 174, 534), (rear - 400, h - 279, 530),
        (rear - 389, h - 305, 529), (rear - 370, h - 320, 528),
        (rear - 302, h - 326, 528), (rear - 83, h - 326, 526), (rear - 56, h - 317, 526),
        (rear - 41, h - 302, 527), (rear - 36, h - 253, 529), (rear - 20, h - 138, 535),
        (rear - 11, h - 49, 538), (rear, h, 540),
    ])
    s = np.linspace(0, len(row) - 1, 145)
    y, z, width = PchipInterpolator(np.arange(len(row)), row)(s).T[..., None]
    a = np.linspace(-1, 1, 161)
    x = width * a
    rise = z + (10 + 12 * np.clip((h - z - 55) / 200, 0, 1)) * a**14
    q = np.stack((x, np.broadcast_to(y, x.shape), rise), axis=-1)
    return q
