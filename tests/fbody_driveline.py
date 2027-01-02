"""Check shaft alternatives independently of any optional CAD output."""

import argparse
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.fbody import component, driveline  # noqa: E402

group = folder = destination = None


class Study(unittest.TestCase):
    def test_separate_candidates(self):
        result = driveline.compare()
        self.assertEqual(result["shaft"], "12564004")
        for key in ("installedPitch_mm", "slipYoke", "pinionYoke"):
            self.assertIsNone(result[key])
        short, long = result["comparisons"]
        self.assertAlmostEqual(short["span_mm"], 1038.225)
        self.assertAlmostEqual(long["span_mm"], 1054.1)
        self.assertAlmostEqual(short["exampleToRearJoint_mm"], 1209.925)
        self.assertAlmostEqual(long["exampleToRearJoint_mm"], 1209.7)
        self.assertAlmostEqual(result["lengthDifference_mm"], 0.225)
        self.assertAlmostEqual(short["exampleWeldSeparation_mm"], 922.705)
        self.assertAlmostEqual(long["exampleWeldSeparation_mm"], 938.58)
        self.assertAlmostEqual(long["otherReadingLessSpan_mm"], 6.35)
        self.assertLess(result["diameterFromOtherCircumference_mm"], 65)
        self.assertAlmostEqual(result["earlierReportedDiameter_mm"], 76.2)

    def test_retention_open(self):
        r = driveline.compare()
        self.assertEqual(r["retention"], "unresolved")
        self.assertAlmostEqual(r["cupODLessFraction_mm"], 0.005)
        self.assertAlmostEqual(r["innerLessEarlier_mm"], 0.71)
        self.assertAlmostEqual(r["innerLessSeries_mm"], 0.6225)
        self.assertAlmostEqual(r["innerLessCatalogInches_mm"], 0.6352)
        self.assertAlmostEqual(r["grooveToCapEnd_mm"], 14.36)
        self.assertIsNone(driveline.dimensions()["bearing"])

    def test_instance_bases(self):
        import numpy as np

        joint = driveline.metadata("joint")
        self.assertEqual(joint["application"]["service"], "23104840")
        self.assertEqual(joint["application"]["reference"], "12479126")
        self.assertIsNone(joint["hostTransform"])
        self.assertEqual(joint["application"]["positions"], {"front": None, "rear": None})
        self.assertEqual(Counter(v["part"] for v in joint["layout"]), dict(spider=1, cup=4, collar=4))
        bases = [component.basis(v)[2] for v in joint["layout"] if v["part"] == "cup"]
        np.testing.assert_array_equal(bases, [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0]])
        clip = driveline.metadata("clip")
        self.assertEqual(clip["application"]["quantity"], 8)
        self.assertEqual([v["part"] for v in clip["layout"]], ["ring"])
        for invalid in (dict(basis=driveline.I, down=False), dict(basis=np.diag([1, -1, 1])),
                        dict(basis=np.diag([1, 2, 1])), dict(basis=[[1, 0]])):
            with self.assertRaises(ValueError):
                component.basis(invalid)


class CAD(unittest.TestCase):
    def test_reference(self):
        if folder is None:
            self.skipTest("Supply the saved component folder")
        import numpy as np

        from vehicles.fbody.export import write

        parts, meta = component.assemble(folder, driveline.metadata(group))
        if group == "joint":
            self.assertEqual(len(parts), 9)
            for dim, label in enumerate("XY"):
                plus = parts["cap" + label + "Plus.steel"]
                minus = parts["cap" + label + "Minus.steel"]
                np.testing.assert_array_equal(plus.t, minus.t)
                self.assertAlmostEqual(plus.p[:, dim].max() - minus.p[:, dim].min(), 94.43)
                radial = np.linalg.norm(np.delete(plus.p, dim, axis=1), axis=1)
                self.assertAlmostEqual(radial.max() * 2, 28.58)
                shoulder = plus.p[np.isclose(radial, 14.29, rtol=0, atol=1e-6), dim]
                self.assertAlmostEqual(shoulder[shoulder > 32].min() * 2, 65.71)
                self.assertAlmostEqual(shoulder[shoulder < 32].max(), 32.855 - 1.68)
                seal = parts["seal" + label + "Plus.brass"]
                self.assertAlmostEqual(seal.p[:, dim].max(), plus.p[:, dim].min())
                self.assertAlmostEqual(seal.p[:, dim].min(), parts["cross.cast"].p[:, dim].max())
        else:
            self.assertEqual(group, "clip")
            ring = parts["looseClip.instrument"].p
            self.assertAlmostEqual(np.ptp(ring[:, 2]), 1.45)
            self.assertAlmostEqual(2 * np.linalg.norm(ring[:, :2], axis=1).max(), 31.8)
            self.assertLess(ring[:, 0].max(), 10)
        self.assertIsNone(meta["hostTransform"])
        if destination is not None:
            print(write(destination, parts, meta))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=driveline.GROUPS, nargs="?")
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--save", type=Path)
    args, rest = parser.parse_known_args()
    group, folder, destination = args.group, args.folder, args.save
    if (group or destination) and folder is None:
        parser.error("Supply the saved CAD folder")
    unittest.main(argv=[sys.argv[0], *rest])
