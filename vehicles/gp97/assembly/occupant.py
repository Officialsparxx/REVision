"""Cabin references from Canadian frontal test 97-161, printed pp. 8–13.

This is a 1997 3.1 sedan. The donor nose, seat options, steering tilt and
test loads may differ. Read docs/grand-prix-assembly.md before using them.
"""

from dataclasses import dataclass

import numpy as np

from ..datums import FRONT, GROUND


def from_test(x, y, z):
    """From nose, right and ground in test mm to REVision vehicle mm."""
    return np.array([-y, x - FRONT, z + GROUND], float)


# Outer rim points, separate from the hub and separate from W9.
RIM_POINTS = np.array(
    [
        from_test(*point)
        for point in ((2016, -379, 1050), (2152, -379, 694), (2084, -570, 873), (2086, -189, 873))
    ]
)
STEER = RIM_POINTS.mean(axis=0)
TILT = np.arctan2(136, 356)
RIM_DIAMETER = 381.0
HORN = from_test(2098, -379, 847)
COLUMN = 26.0  # Later SE reference, not the normal of the 1997 rim.


@dataclass(frozen=True)
class Seat:
    cushion: float
    back: float
    back_angle: float
    pan_angle: float
    hip: np.ndarray  # Outboard H-point of the manikin
    bolt: np.ndarray  # Outboard front seat bolt in test coordinates converted above
    heel: np.ndarray
    ball: np.ndarray

    @property
    def offset(self):
        # Place the study halfway through 240 mm of travel. The H-point
        # is not a foam landmark. Allow a provisional back-to-hip distance.
        return self.hip[1] - 120 + 55 - 1347

    @property
    def mounts(self):
        # Only the outboard reference is reported. The other locations
        # reflect the study's inferred pair of parallel sliders.
        return (self.bolt[1], self.bolt[1] + 384.0)


SEATS = {
    1: Seat(
        374,
        364,
        23.2,
        16.9,
        from_test(2542, -442, 489),
        from_test(2142, -622, 298),
        from_test(1811, -501, 239),
        from_test(1599, -542, 268),
    ),
    -1: Seat(
        -360,
        -359,
        22.5,
        15.4,
        from_test(2510, 450, 490),
        from_test(2148, 618, 306),
        from_test(1810, 461, 240),
        from_test(1600, 510, 270),
    ),
}
