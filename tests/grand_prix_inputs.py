"""Grand Prix opt-in and package boundaries. Supply a local geometry folder to check its table too."""

import gzip
import io
import json
import sys
import unittest
import zipfile
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import grand_prix_systems as systems  # noqa: E402
from build_app import edition_fleet, generate, public_downloads  # noqa: E402
from grand_prix import (  # noqa: E402
    PACK_ID,
    local_download,
    matches_stream,
    select_variant,
    table_digest,
    verify_table,
)

inputs = None


class Study(unittest.TestCase):
    def test_local_only(self):
        root = Path("unused")
        for key in ["community_models", "offline_stock", "desktop"]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "local study"):
                generate(root, None, root, grand_prix=root, **{key: root})
        with self.assertRaisesRegex(ValueError, "local study"):
            generate(root, None, root, grand_prix=root, offline_stock=(root, root), cut_review=(root, root))
        with self.assertRaisesRegex(ValueError, "standalone"):
            generate(root, None, root, grand_prix_cradle=root)
        with self.assertRaisesRegex(ValueError, "standalone"):
            generate(root, root, root, grand_prix=root, grand_prix_cradle=root)

    def test_applicability(self):
        for private, community in [(False, False), (True, False), (False, True)]:
            fleet = edition_fleet(private, community)
            self.assertNotIn(PACK_ID, public_downloads(fleet))
            self.assertNotIn(systems.PACK_ID, public_downloads(fleet))
            car = next(
                c
                for c in fleet["cars"]
                if c["year"] == 1997 and c["model"] == "Grand Prix" and c["origin"] == "US"
            )
            v = select_variant(fleet)
            self.assertIn(v, car["variants"])
            self.assertNotIn("exteriorStudy", v)
            original = deepcopy(v)
            for item, key, value in [
                (car, "origin", "CA"),
                (car, "year", 1998),
                (car, "record", {"local": True}),
                (v, "trim", "GT"),
                (v, "engine", "L36"),
                (v, "transmission", "4T60-E"),
                (v["exterior"]["bodies"], "Sedan", "gp97c"),
                (v["exterior"]["wheel"], "pcd", 114.3),
                (v["exterior"]["wheel"]["brakes"]["rear"], "diameter", 300),
                (car["dimensionSets"][0]["values"], "width", 182),
            ]:
                with self.subTest(key=key, private=private, community=community):
                    saved = item.copy()
                    item[key] = value
                    with self.assertRaises(ValueError):
                        select_variant(fleet)
                    item.clear()
                    item.update(saved)
            self.assertEqual(v, original)
            car["variants"].append(deepcopy(v))
            with self.assertRaises(ValueError):
                select_variant(fleet)

    def test_zip_boundary(self):
        raw = b"x" * 2_100_000
        blob = gzip.compress(raw, mtime=0)
        self.assertTrue(matches_stream(blob, len(raw)))
        self.assertFalse(matches_stream(blob, len(raw) + 1))
        self.assertFalse(matches_stream(blob, len(raw) - 1))
        with self.assertRaises((gzip.BadGzipFile, EOFError)):
            matches_stream(blob[:-1], len(raw))
        outputs = []
        for _ in range(2):
            values = {"gp97": blob, "gp97Normals": gzip.compress(b"other", mtime=0), "unrelated": b"omit"}
            package = local_download({"revision": "example"}, b"{}", values)
            archive = b"".join(
                values[key] for key in ["zip-gp97", "gp97", "zip-gp97Normals", "gp97Normals", "zip-gp97End"]
            )
            self.assertEqual(len(archive), package["bytes"])
            self.assertEqual(sha256(archive).hexdigest(), package["sha256"])
            self.assertNotIn("url", package)
            with zipfile.ZipFile(io.BytesIO(archive)) as z:
                self.assertEqual(
                    z.namelist(),
                    [
                        "geometry/gp97.json",
                        "geometry/gp97.gz",
                        "geometry/gp97Normals.gz",
                        "integrity.json",
                        "README.txt",
                    ],
                )
                self.assertEqual(z.read("geometry/gp97.gz"), blob)
                self.assertEqual(z.read("geometry/gp97Normals.gz"), values["gp97Normals"])
            outputs.append(archive)
        self.assertEqual(*outputs)

    def test_assembly_identity(self):
        parts = {key: dict(name=key, layer=layer, note="Test metadata", offset=[0, 0, 0], sources=["test"])
                 for key, layer in systems.PARTS.items()}
        index = dict(schema=1, parent=systems.PARENT, layers=systems.LAYERS, parts=parts,
                     alignment=systems.ALIGNMENT,
                     authoredRows=systems.AUTHORED_ROWS, series=dict(
                         sha256=systems.SERIES, tableSha256=systems.SERIES_TABLE,
                         translationMM=[0, 1458, -325]))
        systems.layer_catalog(index)
        self.assertNotIn("power.converter", parts)
        self.assertEqual(parts["power.frontLoomL67"]["layer"], "wireGuide")
        self.assertEqual(len(parts), 235)
        for bad in (dict(parts={**parts, "power.converter": parts["power.bell"]}),
                    dict(authoredRows=250), dict(parent="0"*64),
                    dict(alignment={**systems.ALIGNMENT, "totalToeDeg": [0.2, 0.2]}),
                    dict(series={**index["series"], "translationMM": [0, 0, 0]})):
            with self.assertRaises(ValueError):
                systems.layer_catalog({**index, **bad})
        parts["power.frontLoomL67"]["layer"] = "electrical"
        with self.assertRaises(ValueError):
            systems.layer_catalog(index)

    def test_table(self):
        if inputs is None:
            self.skipTest("Optional local pack was not supplied")
        table = json.loads((inputs / "gp97.json").read_bytes())
        verify_table(table)
        if table["packId"] == systems.PACK_ID:
            for key, value in [("parent", "0"*64), ("authoredRows", 250), ("parts", {}), ("series", {})]:
                changed = deepcopy(table)
                changed["assembly"][key] = value
                changed["tableSha256"] = table_digest(changed)
                with self.assertRaises(ValueError):
                    verify_table(changed)
            changed = deepcopy(table)
            changed["entries"][-1]["section"] = "studio"
            changed["tableSha256"] = table_digest(changed)
            with self.assertRaises(ValueError):
                verify_table(changed)
        changed = deepcopy(table)
        changed["entries"][0]["section"] = "detail"
        with self.assertRaisesRegex(ValueError, "Modified"):
            verify_table(changed)
        for name in ("wheels.front.tire.R", "wheels.rear.covers.L"):
            changed = deepcopy(table)
            changed["partBounds"][name][3] += 2
            changed["tableSha256"] = table_digest(changed)
            with self.assertRaisesRegex(ValueError, "dimensions"):
                verify_table(changed)
        changed = deepcopy(table)
        next(r for r in changed["entries"] if ".covers." in r["group"])["mat"] = "gloss"
        changed["tableSha256"] = table_digest(changed)
        with self.assertRaisesRegex(ValueError, "covers"):
            verify_table(changed)
        # Re-hashing a changed table does not make the variant or frame correct.
        for key, value in [
            ("source", "not-a-digest"),
            ("inspection", {}),
            ("normalBytes", 0),
            ("referenceFrame", "world"),
            ("runningGear", {}),
            ("entries", table["entries"][:-1]),
            ("partBounds", {}),
            ("partBounds", {**table["partBounds"], "hood": [0, 0, 0, 0, 0, 0]}),
            ("partBounds", {**table["partBounds"], "mirror.L": table["partBounds"]["mirror.R"]}),
            ("application", {**table["application"], "body": "Coupe"}),
            ("extra", "unrecognized"),
        ]:
            with self.subTest(key=key):
                broken = {**table, key: value}
                broken["tableSha256"] = table_digest(broken)
                with self.assertRaises(ValueError):
                    verify_table(broken)


if __name__ == "__main__":
    if len(sys.argv) == 2 and not sys.argv[1].startswith("-"):
        inputs = Path(sys.argv.pop())
    unittest.main()
