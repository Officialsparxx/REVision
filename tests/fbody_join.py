"""Tiny synthetic streams exercise assembly guards without generating any vehicle surfaces."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.common.mesh import Mesh  # noqa: E402
from vehicles.fbody import export, join, study  # noqa: E402


class Assembly(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.review = self.folder / "review"
        for i, name in enumerate(study.DEPENDENCIES):
            # The 0.1 mm offsets make accidental stream substitutions visible.
            p = np.array([[0, 0, 0], [0, 100, 0], [0, 0, 40]], float) + i * 0.1
            m = Mesh(p, np.tile([1.0, 0, 0], (3, 1)), np.array([[0, 1, 2]]))
            key = "test.paint"
            if "cabin" in study.DEPENDENCIES[name]:
                from vehicles.fbody.cabin import trim_mesh

                key = "test.triangles.paint"
                m = trim_mesh(p, m.t, [("fixture", 3, 1)])
            export.write(self.folder / name, {key: m}, study.metadata(name))

    def test_assembly_and_tampering(self):
        stats = join.build(self.folder, self.review)
        self.assertEqual(stats["sceneTriangles"], len(study.DEPENDENCIES) + 3)
        self.assertEqual(stats["definitions"], len(study.DEPENDENCIES))
        original = self.review / join.FILENAME
        doc, raw = export.read_container(original)
        self.assertEqual(len(doc["materials"]), 1)
        with self.assertRaises(FileExistsError):
            join.build(self.folder, self.review)
        for edit in ("coordinate", "triangle", "wheel", "warning", "view", "root", "native"):
            with self.subTest(edit=edit):
                doc, raw = export.read_container(original)
                raw = bytearray(raw)
                if edit == "coordinate":
                    raw[0] ^= 4
                elif edit == "triangle":
                    raw[-4] ^= 1
                elif edit == "wheel":
                    wheel = next(n for n in doc["nodes"] if n["name"] == "wheel.rearL")
                    wheel["translation"][2] += 0.002
                elif edit == "warning":
                    doc["asset"]["extras"]["assessment"]["confidence"] = "Verified"
                elif edit == "view":
                    doc["accessors"][0]["bufferView"] = 1
                elif edit == "root":
                    doc["scenes"][0]["nodes"].pop()
                elif edit == "native":
                    doc["asset"]["extras"]["sections"][0]["nativeSha256"] = "0" * 64
                changed = self.folder / (edit + ".glb")
                export.write_container(changed, doc, raw)
                with self.assertRaises(ValueError):
                    join.verify(changed, self.folder)
        join.verify(original, self.folder)

    def test_stale_input(self):
        record = study.metadata("wheel")
        record["sourceSha256"]["vehicles/fbody/wheel.py"] = "0" * 64
        with patch.object(join, "metadata", return_value=record):
            with self.assertRaisesRegex(ValueError, "native metadata"):
                join.checked(self.folder, "wheel")
        self.assertFalse(self.review.exists())

    def test_incomplete(self):
        with self.assertRaises(FileNotFoundError):
            join.build(self.folder / "missing", self.review)
        self.assertFalse(self.review.exists())

    def test_collapsed_surface(self):
        p = np.zeros((3, 3), float)
        bad = Mesh(p, np.tile([1.0, 0, 0], (3, 1)), np.array([[0, 1, 2]]))
        with self.assertRaisesRegex(ValueError, "collapsed"):
            export.write(self.review, {"bad.paint": bad}, study.metadata("wheel"))
        self.assertFalse(self.review.exists())


if __name__ == "__main__":
    unittest.main()
