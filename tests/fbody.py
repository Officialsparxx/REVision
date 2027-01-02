"""Stock first. Append one section name to test one independent build and readback.

With SECTION --save NEW_ROOT retain this single checked section under NEW_ROOT/SECTION.
"""

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.fbody import design, study  # noqa: E402

selected = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in study.DEPENDENCIES else None
save = None


def patches(parts, target):
    """Collect the vertices of a named original patch, without merging adjacent materials."""
    result = []
    for mesh in parts.values():
        start = 0
        for label, count, _ in mesh.labels:
            if label == target:
                result.append(mesh.p[start:start + count])
            start += count
    if not result:
        raise AssertionError("Missing " + target)
    return result


class Application(unittest.TestCase):
    def test_host(self):
        car = design.assembly()
        refs = car["engine"]["references"]
        self.assertEqual(refs["engines/ls1/casting/housing.json"], "12453263")
        self.assertEqual(refs["engines/ls1/casting/sump.json"], "12628771")
        self.assertTrue((design.ROOT / car["engine"]["master"]).is_file())
        self.assertEqual(car["frontDisc"]["part"], "BR55034")
        self.assertEqual(car["rearDisc"]["part"], "BR55050")
        for key in ("engine", "frontDisc", "rearDisc"):
            self.assertIsNone(car[key]["hostTransform"])
            self.assertTrue((design.ROOT / car[key]["master"]).is_file())
        for change in (dict(year=2001), dict(trim="Z28 convertible"), dict(transmission="M30"),
                       dict(market="CA"), dict(model="Firebird"), dict(trim="Z28 SS coupe")):
            with self.subTest(change=change), patch.dict(design.RECORD["vehicle"], change):
                with self.assertRaises(ValueError):
                    design.assembly()

    def test_scale(self):
        d = design.D
        tracks = design.wheel_centers()
        for side in "LR":
            self.assertEqual(tracks["rear" + side][1] - tracks["front" + side][1], 2566)
        for axle, span in (("front", 1542), ("rear", 1540)):
            self.assertEqual(tracks[axle + "L"][0] - tracks[axle + "R"][0], span)
        # Compare to the brochure in its printed units. Metric and inch tables are rounded.
        for key, inches in zip(("length", "width", "height", "frontTrack", "rearTrack"),
                               (193.5, 74.1, 51.2, 60.7, 60.6), strict=True):
            self.assertEqual(round(d[key] / 25.4, 1), inches, key)
        # Preserve the published conflict rather than scaling the geometry away from the metric kit.
        self.assertAlmostEqual(101.1 * 25.4 - d["wheelbase"], 1.94)
        self.assertNotEqual(round(d["wheelbase"] / 25.4, 1), 101.1)
        self.assertEqual(d["length"] - d["wheelbase"], 2348)
        self.assertAlmostEqual(d["rim"] * 12.7 + d["section"] * 0.5, d["radius"])

    def test_drawing(self):
        svg = ElementTree.parse(design.HERE / "camaro.svg")
        nodes = {node.attrib["id"]: node for node in svg.iter() if "id" in node.attrib}
        for key, pos in (("frontWheel", 0), ("rearWheel", 2566)):
            node = nodes[key]
            self.assertEqual(node.attrib["{http://www.w3.org/1999/xlink}href"], "#n96")
            self.assertEqual(int(node.get("x", 0)), pos)
        sketch = design.curves()
        for key in ("wide", "narrow"):
            self.assertEqual(sketch[key][0][0], sketch[key][-1][-1])
        for i, j in ((0, 0), (-1, -1)):
            self.assertEqual(sketch["rail"][i][j], sketch["belt"][i][j])
        self.assertEqual(sketch["crown"][1][-1][1] + design.D["hubHeight"], 1300)

    def test_service_references(self):
        body = design.read(design.HERE / "body.json")
        parts = design.read(design.HERE / "exterior.json")
        self.assertEqual(body["vehicle"], design.RECORD["vehicle"])
        by_name = {row["item"]: row for row in parts["rows"]}
        self.assertEqual(len(by_name), len(parts["rows"]))
        numbers = set()
        for row in by_name.values():
            self.assertIn(row["source"], parts["diagrams"])
            self.assertTrue(row["note"].strip())
            if "number" in row:
                self.assertFalse({"L", "R"} & row.keys())
                numbers.add(row["number"])
            else:
                self.assertNotEqual(row["L"], row["R"])
                numbers.update((row["L"], row["R"]))
        for n, rule in parts["reuse"].items():
            self.assertIn(n, numbers)
            self.assertIn("Camaro", rule["models"])
            self.assertLessEqual(rule["years"][0], 2002)
            self.assertGreaterEqual(rule["years"][1], 2002)
            self.assertTrue(rule["condition"] and rule["source"].startswith("https://"))
        for item, expected in (("top", ["10313015", "10313014"]), ("mirror", ["10279358", "10279357"]),
                               ("arm", ["22154388", "22154389"]), ("tail", ["5977791", "5977792"])):
            self.assertEqual([by_name[item][side] for side in "LR"], expected)
        self.assertEqual(by_name["outlets"]["number"], "10414653")
        self.assertEqual(by_name["hatch"]["number"], "10277011")
        self.assertEqual(by_name["lowerDeflector"]["number"], "10229657")
        for side, number in zip("LR", ("10297291", "10297290"), strict=True):
            self.assertEqual(by_name["outerDeflectors"][side], number)

    def test_separate_export_market(self):
        body = design.read(design.HERE / "body.json")
        ch = {item["id"][5:]: item["value"] for item in body["dimensions"] if item["id"].startswith("swiss")}
        self.assertEqual(ch["FrontOH"] + ch["WB"] + ch["RearOH"], ch["Length"])
        for key, local in (("WB", "wheelbase"), ("RearOH", "rearOverhang"),
                           ("FrontTrack", "frontTrack"), ("RearTrack", "rearTrack")):
            self.assertEqual(ch[key], design.D[local])
        for key, local, difference in (("Length", "length", -6), ("FrontOH", "frontOverhang", -6),
                                       ("Height", "height", 22), ("Width", "width", 2)):
            self.assertEqual(ch[key] - design.D[local], difference)

    def test_dependency_boundaries(self):
        self.assertEqual(study.SCOPE.keys(), study.DEPENDENCIES.keys())
        for name in study.DEPENDENCIES:
            meta = study.metadata(name)
            hashes = meta["sourceSha256"]
            self.assertEqual("placements" in meta, name == "wheel")
            self.assertIn("vehicles/fbody/" + name + ".py", hashes)
            self.assertIn("vehicles/common/mesh.py", hashes)
            self.assertIn("engines/ls1/casting/layout.py", hashes)
            self.assertEqual("vehicles/fbody/canopy.py" in hashes, name != "wheel")
            self.assertEqual("vehicles/fbody/optics.py" in hashes, name in ("front", "rear"))
            self.assertEqual("vehicles/fbody/chassis.json" in hashes,
                             name in ("sides", "doors", "wheelhouses", "underbody", "interior", "luggage"))
            self.assertEqual("vehicles/fbody/planar.py" in hashes, name in ("stack", "dashboard", "underbody"))
            self.assertEqual("vehicles/fbody/cabin.json" in hashes, "cabin" in study.DEPENDENCIES[name])
            self.assertEqual("vehicles/fbody/receiver.py" in hashes, name in ("stack", "dashboard"))
            self.assertEqual("vehicles/fbody/tire.py" in hashes, name == "wheel")
            self.assertTrue(all(len(value) == 64 for value in hashes.values()))
            self.assertEqual(meta["assessment"]["confidence"], "Low")
        with self.assertRaises(ValueError):
            study.metadata("../common/mesh")

    def test_cabin_record(self):
        record = design.read(design.HERE / "cabin.json")
        self.assertEqual(record["vehicle"], design.RECORD["vehicle"])
        sources = {r["id"]: r for r in record["evidence"]}
        self.assertEqual(len(sources), len(record["evidence"]))
        d = {r["id"]: r for r in record["dimensions"]}
        self.assertEqual(len(d), len(record["dimensions"]))
        self.assertEqual(d["radioW"]["sources"], ["bezel"])
        self.assertEqual(sources["bezel"]["type"], "field")
        self.assertTrue(all(d[key]["value"] is None for key in ("mount", "pedalLand", "belt", "box", "column")))
        self.assertTrue(all(set(r["sources"]) <= set(sources) for r in d.values()))

    def test_plane_and_band(self):
        import numpy as np

        from vehicles.fbody.sections import in_band, traces

        p = np.array([[2, 0, 1], [0, -1, 2], [2, 1, 6], [2, -2, 8], [0, 1, 1], [2, 0, 2], [0, 0, 0]], float)
        faces = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 4], [0, 5, 4], [0, 5, 6]])
        q = traces(p, faces, 1, 0)
        self.assertEqual(q.shape, (7, 2, 3))
        self.assertTrue((q[:, :, 1] == 0).all())
        np.testing.assert_allclose(q[4:6], [[p[0], p[0]], [p[0], p[0]]])
        mid = in_band(q[3:4], 2, 1.75, 3.25)
        np.testing.assert_allclose(mid[mid[:, 2].argsort()], [[1.75, 0, 1.75], [1.25, 0, 3.25]])
        self.assertEqual(len(in_band(q, 2, 6, 9)), 0)
        self.assertEqual(len(traces(p, faces, 1, 16)), 0)


class Section(unittest.TestCase):
    @unittest.skipUnless(selected, "Choose one section")
    def test_native_and_glb(self):
        import numpy as np

        from vehicles.fbody.export import write

        parts, meta = study.section(selected)
        self.assertEqual(meta, study.metadata(selected))
        if "cabin" in study.DEPENDENCIES[selected]:
            from vehicles.fbody.cabin import TrimMesh, triangles

            for name, part in parts.items():
                self.assertIsInstance(part, TrimMesh)
                self.assertTrue(part.labels)
                self.assertIn(".quads." if part.faces.shape[1] == 4 else ".triangles.", name)
                np.testing.assert_array_equal(part.t, triangles(part.faces))
                self.assertEqual(sum(v for _, v, _ in part.labels), len(part.p))
                self.assertEqual(sum(f for _, _, f in part.labels), len(part.faces))
        if selected == "wheel":
            from vehicles.fbody import tire
            from vehicles.fbody.export import _instances
            from vehicles.fbody.wheel import pocket_centers, windows
            from vehicles.fbody.wheel_trim import CAP, POCKET, cap_outline, cover, valve_frame
            from vehicles.gp97.review.running_gear import valve as gp_valve

            np.testing.assert_allclose(np.linalg.norm(pocket_centers(), axis=1), [60.325] * 5)
            self.assertEqual(len(list(windows())), 10)
            contour = cap_outline(pocket_centers())
            self.assertTrue(contour.is_valid and contour.geom_type == "Polygon")
            self.assertEqual(len(contour.interiors), 0)
            self.assertAlmostEqual(2 * CAP, 114.3)
            edges = np.asarray(contour.exterior.coords)
            for center in pocket_centers():
                nearest = np.linalg.norm(edges - center, axis=1).min()
                self.assertAlmostEqual(nearest, POCKET + 1.8, delta=0.003)
            cap = cover().p
            self.assertAlmostEqual(np.ptp(cap[:, 0]), 32.5)
            self.assertAlmostEqual(np.ptp(cap[cap[:, 0] > 23, 2]), 19)
            self.assertEqual(len(parts["covers.silver"].p), 5 * len(cap))
            self.assertAlmostEqual(parts["hubCap.alloy"].p[:, 0].max(), 91)
            original = gp_valve()
            stem = parts["valve.274288.seal"]
            center, frame = valve_frame()
            np.testing.assert_allclose(frame @ frame.T, np.eye(3), rtol=0, atol=1e-14)
            self.assertAlmostEqual(np.linalg.det(frame), 1)
            self.assertAlmostEqual(np.linalg.norm(center[1:]), 195)
            # Return to the source pose with no welding, retessellation or scaling.
            slope = np.arctan(0.79)
            c, s = np.cos(slope), np.sin(slope)
            back = frame.T @ [[c, 0, s], [0, 1, 0], [-s, 0, c]]
            np.testing.assert_array_equal(stem.t, original.t)
            np.testing.assert_allclose((stem.p - center) @ back + [76.55, 0, -197], original.p,
                                       rtol=0, atol=1e-12)
            np.testing.assert_allclose(stem.n @ back, original.n, rtol=0, atol=1e-14)
            self.assertAlmostEqual(np.ptp((stem.p - center) @ frame[0]), 1.25 * 25.4 + 1.85 + 1.4)
            lengths = tire.periods()
            self.assertEqual(len(lengths), 60)
            self.assertEqual(len(np.unique(lengths)), 3)
            self.assertAlmostEqual(lengths.sum(), 2 * np.pi * 325.7)
            base = parts["casing.tire"]
            self.assertAlmostEqual(np.ptp(base.p[:, 0]), 245)
            floor = base.p[base.p[:, 0] == 0, 1:]
            self.assertGreater(len(floor), 0)
            np.testing.assert_allclose(np.linalg.norm(floor, axis=1), 325.7 - 10 / 32 * 25.4)
            bands = [parts[f"tread.{name}.tire"] for name in tire.ZONES]
            walls = np.array([[mesh.p[:, 0].min(), mesh.p[:, 0].max()] for mesh in bands])
            self.assertEqual(len(walls) - 1, design.D["grooves"])
            centers = (walls[1:, 0] + walls[:-1, 1]) / 2
            np.testing.assert_allclose(centers, [-51, -16, 15, 50], atol=0.04)
            self.assertTrue(np.all(walls[1:, 0] - walls[:-1, 1] > 5.5))
            center = bands[2]
            yz = center.p[:, 1:]
            radius = np.linalg.norm(yz, axis=1)
            self.assertAlmostEqual(radius.max(), 325.7)
            self.assertGreater((yz * center.n[:, 1:]).sum(1)[radius > 325].mean(), 0)
            self.assertGreater(parts["sidewallLegend.tire"].p[:, 0].min(), 110)
            self.assertEqual(len(meta["placements"]), 4)
            nodes, roots = _instances([dict(name="shoulder", mesh=0)], meta)
            for root in roots:
                q = nodes[root]["rotation"]
                out = 1 - 2 * (q[1]**2 + q[2]**2)
                self.assertGreater(out * nodes[root]["translation"][0] * walls[-1, 0], 0)
        elif selected == "canopy":
            from vehicles.fbody.canopy import sections

            top, side = sections()
            np.testing.assert_array_equal(top[:, -1], side[:, 0])
            self.assertAlmostEqual(top[:, :, 2].max() - meta["roadZ_mm"], 1300)
            for key, left in parts.items():
                if not key.startswith("L."):
                    continue
                right = parts["R." + key[2:]]
                np.testing.assert_array_equal(left.p * [-1, 1, 1], right.p)
                np.testing.assert_array_equal(left.t[:, ::-1], right.t)
            for key, a, b, cols in (("windshield", 6, 148, 133), ("hatch", 484, 632, 136)):
                pane = parts["L." + key + ".solar"]
                self.assertEqual(len(pane.t), 2 * (b - a) * cols)
                np.testing.assert_array_equal(pane.p, top[a:b + 1, :cols + 1].reshape(-1, 3))
            self.assertLessEqual(parts["L.drip.seal"].p[:, 1].max(), top[320, -1, 1] + 6.01)
        elif selected == "equipment":
            from vehicles.fbody.equipment import FACE, OUT, UP, contact

            for name in "LR":
                p, n = contact(name)
                self.assertAlmostEqual(np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), 609.6)
                self.assertTrue(np.all(n[:, 2] > 0))
                self.assertTrue(np.all(p[:, 0] > 0) if name == "L" else np.all(p[:, 0] < 0))
                np.testing.assert_allclose(parts[name + ".blade.seal"].p[1::14], p, atol=1e-8)
                glass = parts[name + ".glass.mirror"]
                self.assertTrue(np.all(glass.n[:, 1] > 0))
                p = glass.p if name == "L" else glass.p * [-1, 1, 1]
                uvw = p @ np.stack([OUT, UP, FACE], axis=1)
                width, height, relief = np.ptp(uvw, axis=0)
                self.assertAlmostEqual(height, 92.075)
                if name == "L":
                    self.assertAlmostEqual(width, 152.4)
                    self.assertAlmostEqual(relief, 0)
                else:
                    self.assertAlmostEqual(width, 168.275)
                    self.assertGreater(relief, 3)
                    self.assertAlmostEqual(uvw[-1, 2], uvw[:, 2].max())
            self.assertIn("R.legend.instrument", parts)
            self.assertNotIn("L.legend.instrument", parts)
            np.testing.assert_array_equal(parts["L.case.paint"].p * [-1, 1, 1], parts["R.case.paint"].p)
        elif selected == "sides":
            from vehicles.fbody import shape, sides

            self.assertIn("L.fuel.paint", parts)
            self.assertNotIn("R.fuel.paint", parts)
            for axle, station in (("front", 0), ("rear", design.D["wheelbase"])):
                p = parts["L." + axle + "Roll.paint"].p
                self.assertLess(abs(p[p[:, 2].argmax(), 1] - station), 20)
                self.assertGreater(p[:, 2].max(), design.D["radius"])
                self.assertTrue(sides.opening(axle).is_valid)
            # The beltline is the upper edge of the painted master.
            edge = shape.glass()[-1]
            np.testing.assert_allclose(shape.skin(edge[:, 1], edge[:, 2]), edge, atol=1e-8)
        elif selected == "wheelhouses":
            from vehicles.common.mesh import Mesh
            from vehicles.fbody.arches import section
            from vehicles.fbody.wheelhouses import tire_screen

            for axle, outer, inner in (("front", "frontLiner.liner", "frontApron.trim"),
                                       ("rear", "rearHem.trim", "rearTub.liner")):
                lip = section(axle).lip
                for side, sign in zip("LR", [1, -1], strict=True):
                    outside = parts[side + "." + outer]
                    inside = parts[side + "." + inner]
                    np.testing.assert_array_equal(outside.p[:len(lip)], lip * [sign, 1, 1])
                    np.testing.assert_array_equal(inside.p[:len(lip)], outside.p[-len(lip):])
                    for item in (outside, inside):
                        self.assertGreater(tire_screen(item, axle + side), 0)
                left = parts["L." + outer].p
                right = parts["R." + outer].p * [-1, 1, 1]
                self.assertEqual(np.array_equal(left, right), axle == "rear")
            # A triangle can cross the cylinder even with all its vertices outside.
            corner = "frontL"
            hub = design.wheel_centers()[corner]
            points = np.array([[0, 420, 0], [0, -420, 0], [0, 0, 420]]) + hub
            triangle = Mesh(points, np.zeros_like(points), np.arange(3)[None])
            self.assertLessEqual(tire_screen(triangle, corner), 0)
        elif selected == "underbody":
            from vehicles.fbody.floor import PAN, cargo_samples, carpet
            from vehicles.fbody.planar import homography, mapped
            from vehicles.fbody.underbody import CORNERS, PLUGS, SWAGES, features, registration

            matrix, anchors = registration()
            np.testing.assert_allclose(mapped(matrix, CORNERS), anchors, rtol=0, atol=1e-8)
            reverse = homography(anchors, CORNERS)
            for path in (*SWAGES, PLUGS):
                drawing = mapped(matrix, path)
                np.testing.assert_allclose(mapped(reverse, drawing), path, rtol=0, atol=1e-8)
                if path is not PLUGS:
                    self.assertGreater(features(*drawing.T, matrix).min(), 6.9)
            (floor,) = patches(parts, "Footwells and tunnel")
            self.assertTrue((floor[:, 2] < carpet(*floor[:, :2].T)[:, 2]).all())
            self.assertEqual(len(patches(parts, "Circular cover lip")), 2)
            self.assertEqual(len(patches(parts, "Downturned edge")), 2)
            (lower,) = patches(parts, "Lower load floor")
            upper = cargo_samples()
            lower = lower.reshape(upper.shape)
            self.assertTrue((lower[..., 2] < upper[..., 2]).all())
            self.assertTrue((np.diff(lower[..., 1], axis=0) > 0).all())
            for key in ("bracePitch", "sheetThickness", "attachment"):
                self.assertIsNone(PAN[key])
        elif selected == "lids":
            from vehicles.fbody import shape

            _, cowl, hatch, _ = shape.glass()
            for name, source in (("hood", cowl), ("deck", hatch)):
                p = parts["L." + name + ".paint"].p
                self.assertTrue(np.all(parts["L." + name + ".paint"].n[:, 2] > 0))
                self.assertLess(np.linalg.norm(p - source[0], axis=1).min(), 1e-7)
        elif selected == "front":
            self.assertEqual(len([x for x in parts if x.endswith(".headCover.outerlens")]), 2)
            self.assertIn("grilleDucts.trim", parts)
            self.assertEqual(len([x for x in parts if x.startswith("stripe.")]), 3)
            self.assertAlmostEqual(parts["L.fascia.paint"].p[:, 1].min(), -design.D["frontOverhang"], delta=0.1)
        elif selected == "rear":
            for key in ("R.aerial.gloss", "R.script.gloss", "R.bowtie.lampred"):
                self.assertIn(key, parts)
                self.assertNotIn("L." + key[2:], parts)
            for name in "LR":
                self.assertIn(name + ".outlet.steel", parts)
                white = parts[name + ".reverse.outerlens"].p[:, 2]
                amber = parts[name + ".direction.citrine"].p[:, 2]
                self.assertGreater(white.min(), amber.max())
            self.assertAlmostEqual(parts["L.skin.paint"].p[:, 1].max(), 3758, delta=0.1)
        elif selected == "seating":
            from vehicles.fbody.cabin import C, lining, references, seating

            refs = references()
            self.assertEqual(refs["frontHubGrid"], 1572)
            self.assertEqual(refs["metricSeat"], 1478)
            self.assertAlmostEqual(refs["inchSeat"] - refs["metricSeat"], 99.6)
            self.assertEqual((refs["gridRise"], refs["curbRise"], refs["loadedRise"]), (128, 135, 132))
            self.assertIsNone(refs["hostTransform"])
            for rear, value in [(False, 944), (True, 894)]:
                x, y, z = seating(rear)
                a = np.radians(8)
                ceiling = lining(x, y + np.sin(a) * (value - 102))
                self.assertAlmostEqual((ceiling - z) / np.cos(a) + C["headExtra"], value)
            self.assertIn("L.power.quads.trim", parts)
            self.assertEqual(len(patches(parts, "Rear lumbar roll")), 2)
            cloth = {k: v for k, v in parts.items() if ".quads." in k}
            self.assertEqual(len(patches(cloth, "Rear center welt")), 2)
            (tunnel,) = patches(cloth, "Raised rear tunnel")
            self.assertLess(tunnel[(tunnel[:, 1] >= 1755) & (tunnel[:, 1] <= 1840), 2].max(), 88)
            self.assertFalse(any(k.startswith("R.power.") for k in parts))
            for key, left in parts.items():
                if key.startswith("L.") and not key.startswith("L.power."):
                    right = parts["R." + key[2:]]
                    np.testing.assert_array_equal(left.p * [-1, 1, 1], right.p)
                    np.testing.assert_array_equal(left.faces[:, 0], right.faces[:, 0])
                    np.testing.assert_array_equal(left.faces[:, :0:-1], right.faces[:, 1:])
        elif selected == "controls":
            from vehicles.fbody.cabin import C, steering

            center, x, y, normal, major, grip = steering()
            (p,) = patches(parts, "Leather grip")
            local = (p - center) @ np.stack((x, y, normal)).T
            r = np.linalg.norm(local[:, :2], axis=1)
            self.assertAlmostEqual(2 * r.max(), 375)
            self.assertAlmostEqual(r.max() * 2 - C["wheelIn"] * 25.4, 0.35)
            np.testing.assert_allclose(np.hypot(r - major, local[:, 2]), grip, rtol=0, atol=1e-9)
            self.assertEqual(len(patches(parts, "Pointer")), 12)
            for label in ("SEEK", "VOLUME", "RPM", "MPH", "km/h", "150"):
                self.assertTrue(patches(parts, "Legends · " + label))
        elif selected == "stack":
            from vehicles.fbody import receiver

            uv = np.array([receiver.xy(*point) for point in receiver.CORNERS])
            np.testing.assert_allclose(uv, receiver.FRAME, rtol=0, atol=1e-9)
            np.testing.assert_allclose(np.ptp(uv, axis=0), [193.675, 83.34375])
            controls = np.vstack(patches(parts, "CD slot"))
            self.assertGreater(np.ptp(controls[:, 0]), 120)
            self.assertEqual(len(patches(parts, "Horizontal vane")), 12 * 3)
            for legend in ("PREV", "RDM", "NEXT", "REV", "FWD", "MONSOON", "CHEVROLET CAMARO"):
                self.assertTrue(patches(parts, "Legends · " + legend))
        elif selected == "dashboard":
            from vehicles.fbody.dashboard import upper
            from vehicles.fbody.shape import glass

            cowl = glass()[1]
            cowl = cowl[cowl[:, 0] <= 733]
            np.testing.assert_allclose(upper(cowl[:, 0], 0), cowl + [0, 6, -17], atol=1e-8)
            self.assertEqual(len(patches(parts, "Outer outlet lip")), 2 * 3)
            self.assertTrue(patches(parts, "Latch pull"))
            self.assertTrue(patches(parts, "Lamp selector"))
        elif selected == "console":
            from vehicles.fbody.cabin import C

            (p,) = patches(parts, "Stitched gaiter")
            center = p[p[:, 2] == p[:, 2].min()].mean(0)
            np.testing.assert_allclose(center[:2], [C["bootX"], C["bootY"]])
            self.assertTrue(patches(parts, "Legends · ABS"))
            self.assertLess(np.vstack(patches(parts, "Release button"))[:, 0].max(), 0)
            self.assertTrue(patches(parts, "12562942 black knob"))
            floors = patches(parts, "Rear cup floor")
            self.assertEqual(len(floors), 2)
            np.testing.assert_allclose([p.mean(axis=0) for p in floors], [[-41, 1797, 88], [41, 1797, 88]])
            self.assertGreater(np.vstack(floors)[:, 1].min(),
                               np.vstack(patches(parts, "Console bin"))[:, 1].max())
        elif selected in ("doors", "interior"):
            from vehicles.fbody.sections import trim_room

            if selected == "doors":
                self.assertTrue(any(k.startswith("L.driverKeys.") for k in parts))
                self.assertTrue(any(k.startswith("R.passengerKeys.") for k in parts))
                self.assertFalse(any(k.startswith(("L.passengerKeys.", "R.driverKeys.")) for k in parts))
                self.assertEqual(len(patches(parts, "Window rocker")), 3 * 3)
                self.assertEqual(len(patches(parts, "Mirror adjustment")), 2)
            else:
                from vehicles.fbody.floor import PAN, carpet, passenger_rise

                np.testing.assert_allclose(passenger_rise([-235, 235], 803), [PAN["hump"], 0])
                self.assertEqual(len(patches(parts, "Front mat")), 2)
                for p in patches(parts, "Front mat"):
                    np.testing.assert_allclose(p[:, 2] - carpet(*p[:, :2].T)[:, 2], 7.75, rtol=0, atol=1e-9)
            check = trim_room(parts, rear=selected == "interior")
            for key, result in check.items():
                self.assertLess(abs(result["drawingDifference_mm"]), 0.75, key)
            print(check)
        elif selected == "overhead":
            from vehicles.fbody.cabin import crown
            from vehicles.fbody.overhead import mirror_frame

            frame, shoe = mirror_frame(crown())
            (case,) = patches(parts, "10345906 shell")
            u, v = (case - frame.origin) @ frame.right, (case - frame.origin) @ frame.up
            np.testing.assert_allclose([np.ptp(u), np.ptp(v)], [248.30, 66.20], rtol=0, atol=1e-8)
            self.assertEqual(len(patches(parts, "Lamp lens")), 4)
            self.assertEqual(len(patches(parts, "Padded visor")), 6)
            self.assertLess(shoe.normal[2], 0)
            self.assertGreater(frame.normal[1], 0)
        elif selected == "airflow":
            import shapely as sh

            from vehicles.fbody.airflow import vent_slots

            blade = parts["airDam.10229657.trim"].p
            self.assertAlmostEqual(np.ptp(blade[:, 0]), 1280)
            self.assertAlmostEqual(blade[:, 2].min() - meta["roadZ_mm"], 128)
            slots = vent_slots()
            self.assertEqual(len(slots), 5)
            pan = parts["L.slottedPan.trim"]
            np.testing.assert_array_equal(pan.p * [-1, 1, 1], parts["R.slottedPan.trim"].p)
            # Check the open area of each slot against the actual face triangles.
            triangles_xy = sh.polygons(pan.p[pan.t, :2])
            tree = sh.STRtree(triangles_xy)
            for slot in slots:
                for idx in tree.query(slot):
                    self.assertLess(slot.intersection(triangles_xy[idx]).area, 0.001)
        elif selected == "luggage":
            from vehicles.fbody.cabin import seating
            from vehicles.fbody.luggage import layout

            start, h, rear = layout()
            self.assertAlmostEqual(rear - start, 908)
            self.assertAlmostEqual(h + 211, seating(True)[2] + 454)
            (floor,) = patches(parts, "Upper cargo shelf")
            (well,) = patches(parts, "Deep storage well")
            shade = np.vstack(patches(parts, "Carpeted shade"))
            self.assertAlmostEqual(well[:, 1].max(), rear)
            self.assertAlmostEqual(well[:, 2].min(), h - 326)
            self.assertGreater(shade[:, 2].min(), h)
            self.assertAlmostEqual(floor[:, 2].max(), h + 10)
            self.assertEqual(len(patches(parts, "Lower well wall")), 2)
            self.assertTrue(any(k.startswith("wellCover.") for k in parts))
            self.assertTrue(any(k.startswith("L.cargoSide.") for k in parts))
            self.assertTrue(any(k.startswith("R.cargoSide.") for k in parts))
        with TemporaryDirectory() as folder:
            out = (save if save else Path(folder)) / selected
            count = write(out, parts, meta)
            self.assertEqual(count["meshes"], len(parts))
            with np.load(out / "study.npz", allow_pickle=False) as native:
                self.assertEqual(json.loads(native["metadata"].item()), meta)
            with self.assertRaises(FileExistsError):
                write(out, parts, meta)
            print(selected, count)


if __name__ == "__main__":
    if selected:
        sys.argv.pop(1)
        if len(sys.argv) >= 3 and sys.argv[1] == "--save":
            save = Path(sys.argv[2])
            del sys.argv[1:3]
    unittest.main()
