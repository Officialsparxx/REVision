"""Check the BR55034 recipe. Pass its output folder to check the STEP report and mesh."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.fbody import rotor  # noqa: E402

folder = None


class FrontDisc(unittest.TestCase):
    def test_replacement_only(self):
        spec = rotor.recipe()
        self.assertIsNone(spec["hostTransform"])
        self.assertEqual(spec["units"], "mm")
        self.assertEqual(spec["service"], {"diameter": 303, "thickness": 32.3})
        ref = spec["replacement"]
        self.assertEqual(ref["kit"], "BR55034")
        self.assertEqual((ref["height"], ref["bore"], ref["hole"]), (52.2, 70.64, 16.2))
        self.assertEqual((ref["count"], ref["circle"], ref["circleStatus"]), (5, 118, "estimated"))
        self.assertEqual(spec["estimates"]["neck"], 95)
        self.assertAlmostEqual(spec["stockComparison"]["difference_mm"], 0.296)

    def test_export(self):
        if folder is None:
            self.skipTest("Supply a local BR55034 directory to check the export")
        import numpy as np

        from vehicles.gp97.review.running_gear import cad_reference

        # This reader turns CAD +Z outboard to +X, without moving the origin.
        spec = rotor.recipe()
        mesh, report = cad_reference(folder, "front", rotor.STEP, spec, rotor.design_id())
        self.assertEqual(len(mesh.t), report["triangles"])
        self.assertTrue(np.isfinite(mesh.n).all())
        x, y, z = mesh.p.T
        radius = np.hypot(y, z)
        np.testing.assert_allclose(
            [x.min(), x.max(), radius.min(), radius.max()], [-52.2, 0, 35.32, 151.5], atol=1e-4, rtol=0
        )
        for stage in ("native", "imported"):
            holes = report[stage]["holes"]
            self.assertEqual(len(holes), 5)
            for u, v, diameter in holes:
                self.assertAlmostEqual(math.hypot(u, v), 59, places=4)
                self.assertAlmostEqual(diameter, 16.2, places=4)
                # Each exported bore must reach both faces of the web.
                axial = x[np.abs(np.hypot(y - u, z - v) - 8.1) < 1e-4]
                np.testing.assert_allclose([axial.min(), axial.max()], [-7, 0], atol=1e-4, rtol=0)
        with self.assertRaises(ValueError):
            cad_reference(folder, "front", rotor.STEP, spec, "stale")
        print("BR55034 relative mesh volume change", report["relativeMeshVolumeChange"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        folder = Path(sys.argv.pop(1))
    unittest.main()
