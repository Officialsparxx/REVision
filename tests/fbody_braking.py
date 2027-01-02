"""Audit the J65 dimensions. Optionally check and save one isolated caliper study."""

import argparse
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vehicles.fbody.braking import AXLES, difference, dimensions  # noqa: E402

axle = destination = None


class Nominals(unittest.TestCase):
    def test_inapplicable(self):
        with self.assertRaises(ValueError):
            dimensions("left")

    def test_working_width(self):
        for side, width, area, lining, delta in (
            ("front", 49.1, 1539.43695, 14.6, 0.005),
            ("rear", 32.4, 1093.606, 16.5, 0.0862),
        ):
            with self.subTest(side=side):
                data = difference(side)
                self.assertIsNone(data["hostTransform"])
                band = data["workingBand"]
                self.assertAlmostEqual(band["radialWidth_mm"], width)
                self.assertAlmostEqual(band["sweptPerAxle_cm2"], area, places=4)
                self.assertEqual(round(area), band["areaTable2002_cm2"])
                self.assertAlmostEqual(band["liningThicknessWithBacking_mm"], lining)
                self.assertAlmostEqual(band["hawkLess1999Thickness_mm"], delta)
        self.assertAlmostEqual(difference("rear")["workingBand"]["imperialLessMetric_cm2"], -3.6796)

    def test_mismatched_circles_and_offset(self):
        for side, step, room, status, low, high in (
            ("front", 2.2, 0.775, "estimated", 2.8, 35.1),
            ("rear", 2, 0.725, "documented", -6.2, 19.8),
        ):
            with self.subTest(side=side):
                data = difference(side)
                article = data["candidate"]
                self.assertAlmostEqual(article["outerRadiusLessWorking_mm"], step)
                self.assertAlmostEqual(article["circleCenterOffset_mm"], 1.325)
                self.assertAlmostEqual(article["nominalRemainingRadius_mm"], room)
                self.assertEqual(article["holeCircleStatus"], status)
                self.assertAlmostEqual(data["axialGuide"]["inboardRingFace_mm"], low)
                self.assertAlmostEqual(data["axialGuide"]["outboardRingFace_mm"], high)


class Comparison(unittest.TestCase):
    def test_geometry(self):
        if axle is None:
            self.skipTest("Select one axle to check its geometry")
        import numpy as np

        from vehicles.fbody.caliper import build, review
        from vehicles.fbody.export import write

        info = review(axle)
        self.assertIsNone(info["hostTransform"])
        self.assertIsNone(info["comparison"]["hostTransform"])
        self.assertLess(info["padCheck"]["withSlot_cm2"], info["padCheck"]["gross_cm2"])
        parts = build(axle)
        d = dimensions(axle)
        for key in ("FreeGap", "Clock", "MountPitch"):
            self.assertIsNone(d[key])
        for side, sign in (("inboard", -1), ("outboard", 1)):
            band = parts["band." + side + ".steel"]
            self.assertGreater((sign * band.n[:, 0]).min(), 0.999999)
            radius = np.linalg.norm(band.p[:, 1:], axis=1)
            self.assertAlmostEqual(radius.min() * 2, d["Inner"])
            self.assertAlmostEqual(radius.max() * 2, d["Working"])
            plane = sign * d["Disc"] / 2
            np.testing.assert_allclose(band.p[:, 0], plane)
            p = parts[side + ".lining.trim"].p
            self.assertAlmostEqual(np.min(sign * (p[:, 0] - plane)), 0)
            self.assertAlmostEqual(np.ptp(p[:, 0]), d["Depth"])
            self.assertAlmostEqual(np.ptp(p[:, 1]), d["Length"], delta=0.01)
            r = np.linalg.norm(p[:, 1:], axis=1)
            self.assertLessEqual(r.max(), d["Working"] / 2 + 0.001)
            self.assertGreaterEqual(r.min(), d["Inner"] / 2 - 0.002)
            plate = parts[side + ".shoe.steel"].p
            self.assertAlmostEqual((plate[:, 0] * sign).min(), d["Disc"] / 2 + d["Depth"])
            h = "InnerHeight" if axle == "rear" and sign < 0 else "Height"
            np.testing.assert_allclose(np.ptp(plate, axis=0), [d["Backing"], d["Span"], d[h]])
        pistons = [m for key, m in parts.items() if key.startswith("piston")]
        self.assertEqual(len(pistons), d["Count"])
        for piston in pistons:
            np.testing.assert_allclose(np.ptp(piston.p[:, 1:], axis=0), [44.96, 44.96])
        self.assertEqual(review(axle), info)
        with TemporaryDirectory() as temp:
            out = destination if destination is not None else Path(temp) / "comparison"
            print(axle, info["padCheck"], write(out, parts, info))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("axle", nargs="?", choices=AXLES)
    parser.add_argument("--save", type=Path)
    args, rest = parser.parse_known_args()
    axle, destination = args.axle, args.save
    if destination is not None and axle is None:
        parser.error("Select an axle to save")
    unittest.main(argv=[sys.argv[0], *rest])
