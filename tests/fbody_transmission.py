"""Check the 2002 Hurst family separately from the body, casting master and pilot."""

import argparse
import math
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.fbody import component, pilot, transmission  # noqa: E402

target = destination = None


class References(unittest.TestCase):
    def test_two_definitions(self):
        d = transmission.dimensions()
        r = transmission.comparisons()
        self.assertTrue(r["withinPrintedRounding"])
        for key, expected in (("shifter", 0.16), ("mount", 1.14), ("casting", 0.36)):
            self.assertAlmostEqual(r["stationDifferencesInchLessMetric_mm"][key], expected)
        self.assertEqual(r["bell"]["housing"], "12453263")
        self.assertEqual(len(r["bell"]["lugs_xz_mm"]), 8)
        self.assertEqual(len(r["bell"]["pins_xz_mm"]), 2)
        self.assertAlmostEqual(r["tip_mm"][1], -24.384)
        self.assertAlmostEqual(r["alternativeTipUsingOldB_mm"], -24.084)
        self.assertTrue(r["positionAGuide"])
        self.assertAlmostEqual(r["mountYZ_mm"][1], -86.36)
        self.assertAlmostEqual(r["shaftSumLessTipToCasting_mm"], 38.714)
        self.assertAlmostEqual(r["sealReferenceLessYoke_mm"], -0.889)
        self.assertAlmostEqual(d["tipLength"], 28.956)
        self.assertAlmostEqual(d["pilotTip"], 14.986)
        for field in ("shaftOverlap_mm", "crankEngagement_mm", "driveShaftPose", "hostTransform"):
            self.assertIsNone(r[field])
        self.assertIsNone(r["bell"]["clock_deg"])

    def test_preserve_facing(self):
        ref = transmission.earlier_facing()
        self.assertEqual(round(ref["area_cm2"], 1), ref["published_cm2"])
        self.assertEqual(ref["nominal_mm"]["outside"], 280)
        self.assertEqual(ref["nominal_mm"]["inside"], 180)
        self.assertEqual(ref["nominal_mm"]["thickness"], 3.3)
        self.assertIsNone(ref["nominal_mm"]["axialPosition"])
        self.assertIsNone(ref["actual2002Facing_mm"])
        self.assertIsNone(transmission.dimensions()["disc02"])

    def test_service_differences(self):
        result = transmission.comparisons()
        self.assertAlmostEqual(result["pilotRejectedWidthDifference_mm"], 9.74)
        self.assertAlmostEqual(result["pilotCatalogLessGM_mm"]["OD"], 0.1584)
        self.assertAlmostEqual(result["pilotCatalogLessGM_mm"]["Width"], 0.088)
        d = pilot.reference()
        self.assertAlmostEqual(2 * d["half"], 18.2)
        self.assertAlmostEqual(2 * (d["pitch"] - d["radius"]), 15)
        self.assertAlmostEqual(2 * d["outside"], 27.68)
        self.assertAlmostEqual(2 * d["opening"], 16.1)
        self.assertAlmostEqual(transmission.dimensions()["outputSealBore"], 2.372 * 25.4)
        self.assertGreater(d["nominalSpacing_mm"], 2 * d["radius"])
        self.assertEqual([round(c) for c in d["arcEstimates"].values()], [17, 17])
        rows = [p for p in pilot.metadata()["layout"] if p["part"] == "needle"]
        self.assertEqual(len(rows), 17)
        for a, b in zip(rows, rows[1:] + rows[:1], strict=True):
            self.assertAlmostEqual(math.dist(a["xyz_mm"], b["xyz_mm"]), d["nominalSpacing_mm"])


def save(parts, meta):
    from vehicles.fbody.export import write

    with TemporaryDirectory() as temp:
        out = destination if destination else Path(temp) / "review"
        print(meta["group"], write(out, parts, meta))


class Independent(unittest.TestCase):
    def test_gearbox(self):
        if target != "gearbox":
            self.skipTest("Request the separate gearbox")
        import numpy as np

        from vehicles.fbody import gearbox

        parts, meta = gearbox.build()
        self.assertEqual(meta["reference"], "12561561")
        for key in ("hostTransform", "crankPose"):
            self.assertIsNone(meta[key])
        self.assertEqual(len(meta["plate"]["planes"]["bolts"]["xz_mm"]), 11)
        for name, data in meta["plate"]["views"].items():
            errors = np.linalg.norm(data["pinErrors_px"], axis=1)
            self.assertEqual(len(errors), 2)
            self.assertTrue(np.all(np.isfinite(errors)))
            print(name, "reserved pin residuals px", errors)
        for k, p in meta["plate"]["planes"].items():
            if "secondLessFirst_mm" in p:
                delta = np.linalg.norm(p["secondLessFirst_mm"], axis=1)
                print(k, "two-view discrepancies mm in assumed plane", delta.round(1))
            else:
                print(k, "estimated radii", p)
        self.assertTrue(all(getattr(m, "faces", None) is not None for m in parts.values()))

        def patch(key, label):
            hits = []
            for name, m in parts.items():
                if not name.startswith(key + "."):
                    continue
                j = 0
                for text, count, _ in m.labels:
                    if text == label:
                        hits.append(m.p[j:j + count])
                    j += count
            return np.vstack(hits)

        self.assertAlmostEqual(patch("dxainput", "Pilot and countersink")[:, 1].min(), -24.384)
        for key, label, n in (("dxainput", "26 spline appearance", 26),
                              ("dxaoutput", "27 spline reference", 27)):
            points = patch(key, label)
            flat = points[points[:, 1] == np.unique(points[:, 1])[5]]
            self.assertEqual(len(flat), n * 18)
            radii = np.linalg.norm(flat[:, [0, 2]], axis=1)
            raised = radii > (radii.max() + radii.min()) * 0.5
            self.assertEqual(np.count_nonzero(raised & ~np.roll(raised, 1)), n)
        collar = patch("dxatail", "Conical rear housing and output rim")
        self.assertAlmostEqual(collar[:, 1].max(), 809.9)
        foot = patch("dxatail", "Crossmember pad guide")
        self.assertAlmostEqual(foot[:, 2].min(), -86.36)
        self.assertAlmostEqual((foot[:, 1].min() + foot[:, 1].max()) / 2, 674.5)
        screws = patch("dxahurst", "Base seat guide")
        base = gearbox.base_pattern()
        for xy in base[:, :2]:
            near = screws[np.linalg.norm(screws[:, :2] - xy, axis=1) < 9]
            np.testing.assert_allclose(near[:, :2].mean(0), xy, atol=1e-9)
        np.testing.assert_allclose(np.ptp(base, axis=0), [54.61, 122.936, 0])
        save(parts, meta)

    def test_pilot(self):
        if target is None or target == "gearbox":
            self.skipTest("Supply the separate pilot CAD folder")
        import numpy as np

        folder = Path(target)
        meta = pilot.metadata()
        parts, report = component.assemble(folder, meta)
        self.assertIsNone(report["hostTransform"])
        self.assertIsNone(report["installedClearance_mm"])
        self.assertEqual(len(parts), 21)
        shell = parts["outerSleeve.alloy"].p
        self.assertAlmostEqual(np.ptp(shell[:, 2]), 18.2)
        self.assertAlmostEqual(np.linalg.norm(shell[:, :2], axis=1).max(), 13.84)
        source = transmission.read(folder / "components.json")["masters"]["cage"]
        for kind in ("native", "nativeReadback", "reopened"):
            self.assertEqual(source[kind]["sampled"], 102)
        a = parts["roller01.silver"]
        for i in range(1, 18):
            b = parts[f"roller{i:02}.silver"]
            np.testing.assert_array_equal(a.t, b.t)
            np.testing.assert_allclose(a.p - a.p[0], b.p - b.p[0], atol=1e-12)
            self.assertGreaterEqual(np.linalg.norm(b.p[:, :2], axis=1).min(), 7.5 - 1e-7)
        save(parts, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group_or_pilot_folder", nargs="?")
    parser.add_argument("--save", type=Path)
    args, rest = parser.parse_known_args()
    target, destination = args.group_or_pilot_folder, args.save
    if destination and not target:
        parser.error("Supply gearbox or a pilot CAD directory")
    unittest.main(argv=[sys.argv[0], *rest])
