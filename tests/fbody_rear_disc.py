"""Check the BR55050 recipe. Pass an output folder to inspect STEP and mesh records."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.fbody import rear_disc  # noqa: E402

folder = None


class RearDisc(unittest.TestCase):
    def test_replacement_only(self):
        spec = rear_disc.recipe()
        self.assertIsNone(spec["hostTransform"])
        self.assertEqual(spec["units"], "mm")
        self.assertEqual(spec["service"], {"diameter": 305, "thickness": 26})
        ref = spec["replacement"]
        self.assertEqual(ref["kit"], "BR55050")
        self.assertEqual((ref["height"], ref["bore"], ref["hole"]), (61.2, 70.8, 16.1))
        self.assertEqual((ref["count"], ref["circle"], ref["circleStatus"]), (5, 118, "documented"))
        self.assertEqual(spec["estimates"]["drum"], 190)
        self.assertAlmostEqual(spec["stockComparison"]["difference_mm"], 0.092)

    def test_export(self):
        if folder is None:
            self.skipTest("Supply a BR55050 folder to inspect its mesh")
        import numpy as np

        from vehicles.gp97.review.running_gear import cad_reference

        spec = rear_disc.recipe()
        mesh, record = cad_reference(folder, "rear", rear_disc.STEP, spec, rear_disc.design_id())
        x, y, z = mesh.p.T
        r = np.hypot(y, z)
        np.testing.assert_allclose([x.min(), x.max(), r.min(), r.max()], [-61.2, 0, 35.4, 152.5],
                                   rtol=0, atol=1e-4)
        drum = x[abs(r - 95) < 1e-4]
        np.testing.assert_allclose([drum.min(), drum.max()], [-58.2, -23], rtol=0, atol=1e-4)
        for stage in ("native", "imported"):
            report = record[stage]
            self.assertTrue(report["provisionalDrum"])
            np.testing.assert_allclose(report["drumSpan_mm"], [-58.2, -23], rtol=0, atol=1e-4)
            self.assertEqual(len(report["holes"]), 5)
            for u, v, d in report["holes"]:
                self.assertAlmostEqual(math.hypot(u, v), 59, places=4)
                self.assertAlmostEqual(d, 16.1, places=4)
                axial = x[np.abs(np.hypot(y - u, z - v) - 8.05) < 1e-4]
                np.testing.assert_allclose([axial.min(), axial.max()], [-8, 0], rtol=0, atol=1e-4)
        with self.assertRaises(ValueError):
            cad_reference(folder, "rear", rear_disc.STEP, spec, "stale")
        print("BR55050 relative mesh volume change", record["relativeMeshVolumeChange"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        folder = Path(sys.argv.pop(1))
    unittest.main()
