"""Small analytic and negative controls for the isolated LS1 assembly."""

import contextlib
import io
import json
import math
import sys
import unittest
from pathlib import Path

from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector

ENGINE = Path(__file__).resolve().parents[1] / "engines" / "ls1"
sys.path.insert(0, str(ENGINE))
from cad import EPS_MM
from casting import datums as d
from casting import pan
from casting.exchange import compare, inspect_contacts
from casting.floor import check_transfer_walls
from casting.kernel import X, Y, Z, box, cut, cylinder, step
from casting.layout import INSTANCES, MASTERS, location
from casting.measure import Bore, check_opening, dot, inspect, surface_index
from casting.mesh import decode_access
from casting.seats import clear, joints, polar
from casting.sections import SECTIONS


class Masters(unittest.TestCase):
    def test_scope(self):
        self.assertIsNone(d.REFERENCE["hostTransform"])
        self.assertEqual(len(INSTANCES), 26)
        self.assertEqual(len(MASTERS), 13)
        for row in INSTANCES:
            m = location(row.matrix).Transformation()
            for i in range(3):
                for j in range(4):
                    self.assertAlmostEqual(row.matrix[i][j], m.Value(i + 1, j + 1))
        self.assertEqual(sum(i.master == "liner" for i in INSTANCES), 8)
        for name in ("pressing", "rubber", "shell", "sleeve"):
            children = [r for r in INSTANCES if r.master == name]
            self.assertEqual(len(children), 2)
            self.assertAlmostEqual(children[0].matrix[0][3], -children[1].matrix[0][3])

    def test_family_dimensions(self):
        self.assertAlmostEqual(math.dist(d.DOWELS[0], d.DOWELS[1]), 15.38 * 25.4)
        self.assertAlmostEqual(d.REAR - d.FRONT, 519)
        self.assertAlmostEqual(d.BELL_DEPTH, 5.5 * 25.4)
        self.assertAlmostEqual(d.RAIL - d.FLOOR, 5.62 * 25.4)
        self.assertAlmostEqual(d.REAR - d.SUMP, 11.71 * 25.4)
        self.assertEqual(len(d.RAIL_HOLES + d.COVER_FRONT + d.COVER_REAR), 14)
        self.assertNotIn(d.RAIL_BLANK, d.RAIL_HOLES)
        for s in d.SIDES:
            p, q, r, _ = [d.pad_point(s, y, z) for y, z in d.MOUNT_HOLES]
            self.assertAlmostEqual(math.dist(p, r), 112)
            self.assertAlmostEqual(math.dist(p, q), 78)
            self.assertAlmostEqual(dot(d.pad_normal(s), d.bank(s)), 0)
            for i in range(4):
                y = d.station(s, i)
                self.assertAlmostEqual(math.dist((0, y, 0), d.deck_point(s, 0, y)), 234.696)
                self.assertAlmostEqual(y, d.CYLINDERS[2 * i + int(s < 0)]["deckCenter"][1])

    def test_pattern_sources(self):
        def evidence(name):
            return json.loads((ENGINE / "casting" / (name + ".json")).read_text(encoding="utf-8"))

        for key in ("mount", "sump", "block", "housing"):
            record = evidence(key)
            self.assertEqual(record["vehicle"]["transmission"], "MM6 T56")
            self.assertEqual(record["checks"][0]["outcome"], "unresolved")
            sources = {src["id"] for src in record["evidence"]}
            for row in record["dimensions"]:
                self.assertTrue(set(row["sources"]) <= sources)
                self.assertEqual(row["value"] is None, row["status"] == "unknown")
        data = {item["id"]: item for item in evidence("sump")["dimensions"]}
        self.assertEqual(pan.FILTER_THREAD, data["filter"]["value"])
        self.assertEqual(pan.PAN_THREAD, data["panThread"]["value"])
        self.assertNotEqual(pan.FILTER_THREAD, data["earlyThread"]["value"] * 25.4)
        block = {item["id"]: item for item in evidence("block")["dimensions"]}
        for ident, coordinate in {
            "oilX": d.TRANSFER[0][0],
            "oilNear": d.REAR - d.TRANSFER[1][1],
            "oilFar": d.REAR - d.TRANSFER[0][1],
            "frontRH": -d.COVER_FRONT[0][0],
            "frontLH": d.COVER_FRONT[1][0],
            "backX": d.COVER_REAR[1][0],
            "backY": d.REAR - d.COVER_REAR[0][1],
        }.items():
            self.assertEqual(data[ident]["status"], "estimated")
            self.assertAlmostEqual(data[ident]["value"], coordinate)
            if ident.startswith("oil"):
                self.assertEqual(block[ident], data[ident])
        self.assertEqual(d.TRANSFER[0][0], d.TRANSFER[1][0])
        self.assertAlmostEqual(math.dist(*d.TRANSFER), 32)
        self.assertLess(d.TRANSFER[0][1], d.TRANSFER[1][1])

    def test_plane_frames(self):
        self.assertEqual(len(set(p.key for p in SECTIONS)), 10)
        for plane in SECTIONS:
            for v in (plane.normal, plane.right, plane.up):
                self.assertAlmostEqual(math.hypot(*v), 1)
            self.assertAlmostEqual(dot(plane.right, plane.normal), 0)
            self.assertAlmostEqual(dot(plane.up, plane.normal), 0)
            self.assertAlmostEqual(dot(plane.up, plane.right), 0)
            a = plane.project(plane.at)
            b = plane.project(step(plane.at, plane.normal, 22))
            self.assertAlmostEqual(math.dist(a, b), 0)

    def test_joint_conventions(self):
        all_rows = list(joints())
        active = {i.key for i in INSTANCES}
        self.assertEqual(len(all_rows), 78)
        for r in all_rows:
            self.assertTrue({r.part_a, r.part_b} <= active)
            self.assertGreater(r.radius, r.clearance)
            self.assertGreater(min(r.depth_a, r.depth_b), 0)
            for i in (0, 3, 7):
                p = polar(r.center, r.axis, r.radius, i)
                self.assertAlmostEqual(math.dist(r.center, p), r.radius)
                self.assertAlmostEqual(dot(r.axis, p), dot(r.axis, r.center))


class Discrimination(unittest.TestCase):
    def test_enclosed_ray_and_open_space(self):
        block = box(-2, 2, -2, 2, -2, 2)
        shape = BRepClass3d_SolidClassifier(block)
        query = IntCurvesFace_ShapeIntersector()
        query.Load(block, EPS_MM)
        self.assertTrue(clear(query, shape, (3, 0, 0), Z, -1, 1))
        self.assertFalse(clear(query, shape, (0, 0, 0), Z, -1, 4))
        self.assertFalse(clear(query, shape, (0, 0, 0), Z, -1, 1))

    def test_port_wall_breakthrough(self):
        # A correctly sized bore at the flange can still break out farther in.
        (x, front), (_, rear) = d.TRANSFER
        rail = d.RAIL

        def sample(z0, z1, edge):
            return cut(
                box(x - 20, x + edge, front - 20, rear + 20, rail + z0, rail + z1),
                *(cylinder((x, y, rail + z0 - 1), Z, 7.5, z1 - z0 + 2) for y in (front, rear)),
            )

        upper = sample(0, 40, 18)
        lower = sample(-16, 0, 18)
        self.assertEqual(len(check_transfer_walls(upper, lower)), 4)
        with self.assertRaisesRegex(ValueError, "Broken block"):
            check_transfer_walls(sample(0, 22, 18), lower)
        with self.assertRaisesRegex(ValueError, "Broken pan"):
            check_transfer_walls(upper, sample(-16, 0, 9))

    def test_union_and_wrong_diameter(self):
        union = pan.union()
        self.assertEqual(inspect("union", union)["bores"], 3)
        cs = surface_index(union)[1]
        # Early model accidentally carried the 22 mm OD through the pan.
        with self.assertRaises(ValueError):
            check_opening(cs, Bore("Incorrect OD", (*pan.FILTER, pan.FILTER_FACE + 8), Z, 11))

    def test_cylinder_registration(self):
        barrel = cylinder((1, 2, 3), Y, 4, 7)
        cs = surface_index(barrel)[1]
        self.assertLess(check_opening(cs, Bore("True centre", (1, 4, 3), Y, 4)), EPS_MM)
        for point, axis in [((1.1, 4, 3), Y), ((1, 12, 3), Y), ((1, 4, 3), X)]:
            with self.assertRaises(ValueError):
                check_opening(cs, Bore("False centre", point, axis, 4))

    def test_enclosed_interference(self):
        a = box(0, 5, 0, 5, 0, 5)
        b = box(2, 3, 2, 3, 2, 3)
        c = box(5, 8, 0, 4, 0, 4)
        with contextlib.redirect_stdout(io.StringIO()):
            log = inspect_contacts({"a": a, "b": b, "c": c})
        self.assertEqual(log["candidatePairs"], 3)
        self.assertEqual(log["evaluated"], 2)
        self.assertAlmostEqual(log["commonVolumeMM3"]["a / b"], 1)
        self.assertAlmostEqual(log["commonVolumeMM3"]["a / c"], 0)

    def test_export_units_and_buffer_bounds(self):
        source = {"boundsMM": [0, 0, 0, 1, 1, 1], "volumeMM3": 1}
        compare("intact", source, source)
        with self.assertRaises(ValueError):
            compare("wrong units", source, {**source, "boundsMM": [0, 0, 0, 0.001, 0.001, 0.001]})
        doc = {
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 12}],
            "accessors": [{"type": "VEC3", "componentType": 5126, "bufferView": 0, "count": 1}],
        }
        self.assertEqual(len(decode_access(doc, bytes(12), 0)), 12)
        with self.assertRaises(ValueError):
            decode_access(doc, bytes(11), 0)


if __name__ == "__main__":
    unittest.main()
