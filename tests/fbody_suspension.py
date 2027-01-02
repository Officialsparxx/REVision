"""Check the loose reference layouts. Optionally inspect one saved CAD group."""

import argparse
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vehicles.fbody import component, suspension  # noqa: E402

group = folder = destination = None


class ServiceReferences(unittest.TestCase):
    def test_application(self):
        for kind, count in (("link", 4), ("jounce", 2)):
            data = suspension.metadata(kind)
            self.assertIsNone(data["hostTransform"])
            poses = data["application"]["positions"]
            self.assertEqual(len(poses), count)
            self.assertEqual(set(poses.values()), {None})
        self.assertEqual(suspension.references("link")["part"], "10221779")
        self.assertEqual(suspension.references("jounce")["part"], "10164173")
        self.assertAlmostEqual(suspension.references("jounce")["independentHeightLessProduct_mm"], 0.675)
        self.assertAlmostEqual(suspension.references("jounce")["replacementPitchLessSketch_mm"], 1.664)
        self.assertAlmostEqual(suspension.references("link")["replacementBoltLessGM_mm"], 10.6)

    def test_service(self):
        gauges = suspension.gauges()
        self.assertEqual(gauges["frontZ"]["vertical_mm"], 37)
        self.assertEqual(gauges["rearD"]["vertical_mm"], 125)
        self.assertEqual(gauges["serviceDeviation_mm"], 13)
        self.assertEqual(gauges["inspection"], "unresolved")
        d = suspension.dimensions()
        self.assertEqual((d["frontBar"], d["rearBar"]), (30, 19))
        self.assertIsNone(d["tubeReference"])
        self.assertIsNone(d["wall"])
        self.assertIsNone(d["headFlats"])
        self.assertIsNone(d["bushLoad"])

    def test_link_stack(self):
        d = suspension.dimensions()
        uses = suspension.layout("link")
        self.assertEqual(Counter(p["part"] for p in uses), dict(shank=1, sleeve=1, cup=4, insulator=4))
        self.assertEqual([p["down"] for p in uses if p["part"] == "cup"], [True, False, True, False])
        cups = [p["xyz_mm"][2] for p in uses if p["part"] == "cup"]
        cushions = [p["xyz_mm"][2] for p in uses if p["part"] == "insulator"]
        self.assertEqual(cups, cushions)
        self.assertAlmostEqual(cups[0] + d["cupGauge"], 0)
        self.assertAlmostEqual(cups[1] - cups[2], 63.5)
        for i in (0, 2):
            self.assertAlmostEqual(cups[i] - cups[i + 1] - 2 * d["bushDepth"], d["studyGap"])
        self.assertGreater(cups[-1] - d["cupGauge"], -180)
        self.assertEqual(suspension.references("link")["nominalThread"], [8, 1.25])

    def test_insert_axes(self):
        positions = [p["xyz_mm"] for p in suspension.layout("jounce") if p["part"] == "insert"]
        self.assertEqual(positions, [[0, -52, 0], [0, 52, 0]])


class CADReference(unittest.TestCase):
    def test_tessellation(self):
        if folder is None:
            self.skipTest("Supply a checked component directory")
        import numpy as np

        from vehicles.fbody.export import write

        parts, meta = component.assemble(folder, suspension.metadata(group))
        self.assertIsNone(meta["hostTransform"])
        if group == "jounce":
            np.testing.assert_allclose(np.ptp(parts["bumper.foam"].p, axis=0), [44, 140.5, 66], atol=0.01)
            for label, y in (("front", -52), ("rear", 52)):
                x, yy, z = parts[label + "Eye.steel"].p.T
                rad = np.hypot(x, yy - y)
                np.testing.assert_allclose([rad.min(), rad.max(), z.min(), z.max()], [4.75, 10.5, -6, 0],
                                           atol=0.0001, rtol=0)
                self.assertTrue(np.any(abs(np.hypot(*((parts["bumper.foam"].p[:, :2] - [0, y]).T))
                                           - 10.5) < 0.0001))
        elif group == "link":
            x, y, z = parts["boltEnvelope.steel"].p.T
            np.testing.assert_allclose(np.hypot(x, y), 4, atol=0.0001, rtol=0)
            self.assertAlmostEqual(z.min(), -180)
            self.assertAlmostEqual(z.max(), 0)
            sleeve = parts["spacer.silver"].p[:, 2]
            self.assertAlmostEqual(sleeve.max(), parts["upperCup.steel"].p[:, 2].min())
            self.assertAlmostEqual(sleeve.min(), parts["lowerCup.steel"].p[:, 2].max())
            self.assertAlmostEqual(np.ptp(sleeve), 60.6)
        else:
            self.fail("Unknown CAD study")
        self.assertTrue(all(abs(err) <= 0.0002 for err in meta["relativeMeshVolumeChange"].values()))
        if destination is not None:
            print(write(destination, parts, meta))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=suspension.GROUPS, nargs="?")
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--save", type=Path)
    args, rest = parser.parse_known_args()
    group, folder, destination = args.group, args.folder, args.save
    if (group or destination) and folder is None:
        parser.error("Supply the saved CAD folder")
    unittest.main(argv=[sys.argv[0], *rest])
