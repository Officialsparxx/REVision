"""Optional checks for the editable exterior. No car build or viewer required."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from shapely import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.gp97 import shape  # noqa: E402


class SurfaceGrid(unittest.TestCase):
    def setUp(self):
        self.field = shape.Field(box(0, 0, 20, 20), pad=4, step=1)

    def test_signed_distance_and_nearest_edge(self):
        x = np.array([-8.25, 0, 3.5, 20.5, 28.5])
        y = np.full_like(x, 10)
        np.testing.assert_allclose(self.field(x, y), [-4, 0, 3.5, -0.5, -5])
        np.testing.assert_allclose(self.field(y, x), [-4, 0, 3.5, -0.5, -5])

    def test_reject_undefined_or_out_of_range_positions(self):
        valid = np.array([1.5, 2.0])
        with patch.object(shape, "map_coordinates") as sample:
            for value in [np.nan, np.inf, -np.inf, 2**35, -(2**35)]:
                bad = np.array([1.5, value])
                for row, column in [(valid, bad), (bad, valid)]:
                    with self.subTest(value=value), self.assertRaisesRegex(ValueError, "surface coordinates"):
                        self.field(row, column)
            sample.assert_not_called()


if __name__ == "__main__":
    unittest.main()
