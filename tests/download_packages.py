"""Offline tests for the selective download catalog and ZIP boundary."""
import gzip
import json
import sys
import tempfile
import unittest
import zipfile
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_app import (SERIES_PAIR, check_private, edition_fleet, generate, model_pin, public_downloads,
                       read_geometry, reviewed_stock)
from model_downloads import release_downloads, stock_download
from model_catalog import GUIDE, check_guide, listing, updated


class Downloads(unittest.TestCase):
    def test_user_catalog(self):
        check_guide()
        fleet = edition_fleet(False)
        catalog = public_downloads(fleet)
        source = GUIDE.read_text(encoding="utf8")
        self.assertEqual(updated(source), source)
        for item in catalog.values():
            self.assertEqual(source.count(item["url"]), 1)
            self.assertEqual(source.count(item["sha256"]), 1)
            self.assertIn(f"{item['bytes']:,} bytes", source)
        self.assertIn("no published model packages", listing(fleet, {}))
        with self.assertRaisesRegex(ValueError, "one generated"):
            updated(source + source)
        item = dict(label="Example | [unsafe](link) <tag>", bytes=1024, sha256="b" * 64,
                    url="https://github.com/example/car-models/releases/download/v1.0/model.zip")
        text = listing(fleet, {SERIES_PAIR: item})
        self.assertEqual(text.count(item["url"]), 1)
        self.assertIn("Base L36", text)
        self.assertIn("Supercharged L67", text)
        self.assertNotIn("[unsafe]", text)
        self.assertNotIn("<tag>", text)
        self.assertNotIn("1995", text)
        self.assertNotIn("Grand Prix", text)

    def test_public_boundaries(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pin = model_pin()
            broken = root / pin["filename"]
            broken.write_bytes(b"short")
            with self.assertRaisesRegex(ValueError, "Unexpected stock file"):
                reviewed_stock(broken)
            for option in ("archive", "engine_study", "stock_zip", "desktop", "community_models"):
                with self.subTest(option=option), self.assertRaisesRegex(ValueError, "offline stock"):
                    generate(root, None, root, offline_stock=(broken, root), **{option: root})
            with self.assertRaisesRegex(ValueError, "offline stock"):
                generate(root, root, root, offline_stock=(broken, root))
            with self.assertRaisesRegex(ValueError, "Core only"):
                generate(root, root, root, desktop=pin)

    def test_catalog(self):
        item = dict(label="Test vehicle", bytes=1024, sha256="a" * 64,
                    url="https://github.com/example/car-models/releases/download/v1.0/model.zip")
        for private, community in [(False, False), (False, True), (True, False)]:
            fleet = edition_fleet(private, community)
            public_downloads(fleet)
            targets = [(c["year"], c["model"], v["trim"], body) for c in fleet["cars"]
                       for v in c["variants"] for body, key in v.get("modelDownloads", {}).items()
                       if key == SERIES_PAIR]
            self.assertCountEqual(targets, [(1997, "Riviera", trim, "Coupe") for trim in ("Base", "Supercharged")])
            self.assertEqual(release_downloads({SERIES_PAIR: item}, fleet)[SERIES_PAIR], item)
        for url in [
            "javascript:void(0)", "https://github.com.example.org/u/r/releases/download/v1/model.zip",
            "https://github.com/u/r/releases/latest/download/model.zip",
            "https://github.com/u/r/releases/download/../model.zip",
            "https://github.com/u/r/releases/download/v1/model.zip?token=test",
            "https://github.com/u/r/releases/download/v1/model.exe",
        ]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                release_downloads({SERIES_PAIR: dict(item, url=url)}, fleet)
        for change in [dict(bytes=0), dict(bytes=2**31), dict(bytes=True), dict(sha256="0"),
                       dict(label=" "), dict(filename="local.zip")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                release_downloads({SERIES_PAIR: {**item, **change}}, fleet)
        with self.assertRaises(ValueError):
            release_downloads({"unassigned": item}, fleet)
        with self.assertRaises(ValueError):
            release_downloads({}, {"cars": [{"variants": [{"body": "A", "modelDownloads": {"B": "wrong"}}]}]})
        for options in [{}, {"community_models": Path("unused")}]:
            with self.assertRaisesRegex(ValueError, "private build"):
                generate(None, None, None, stock_zip=Path("unused"), **options)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.path = self.folder / "test.zip"

    def fixture(self):
        def add(key, group, value, **fields):
            blob = gzip.compress(bytes([value]) * 68, mtime=0)
            row = dict(group=group, mat="m", n=4, t=2, corners=4, encoding="native-f32-v1")
            table = dict(entries=[row], palette={"m": []}, faces=2, bytes=68,
                         nativeSurfaces=dict(schema=1, rows=1, vertices=4, polygons=1), **fields)
            (self.folder / (key + ".json")).write_text(json.dumps(table), encoding="utf8")
            (self.folder / (key + ".gz")).write_bytes(blob)
            return sha256(blob).hexdigest()

        add("chassis", "other|body|study", 1)
        add("mod", "other|body|private", 2)
        stock_hash = add("stock", "all|body|shell", 3, packId=SERIES_PAIR, requires=["series"])
        add("series", "s2.both|engine|block", 4, schema=1, packId=SERIES_PAIR,
            referenceFrame="riviera-1997-xyz-mm", components={"block": dict(engine="both", use="engine")},
            stockTableSha256=sha256((self.folder / "stock.json").read_bytes()).hexdigest(),
            stockSha256=stock_hash, geometrySha256=sha256(gzip.compress(bytes([4]) * 68, mtime=0)).hexdigest())
        self.models, self.assets, self.tables = read_geometry(self.folder)
        self.files = {f"geometry/{name}": (self.folder / name).read_bytes()
                      for name in ("stock.json", "stock.gz", "series.json", "series.gz")}
        self.files["integrity.json"] = json.dumps({"sha256": {k: sha256(v).hexdigest()
                                                            for k, v in self.files.items()}}).encode()
        self.files["README.txt"] = b"Synthetic stock package"

    def attach(self, files, compress=False):
        with zipfile.ZipFile(self.path, "w") as archive:
            for name, raw in files.items():
                stored = name.endswith(".gz") and not compress
                archive.writestr(name, raw, zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED)
        return stock_download(self.path, self.models, self.tables, self.assets, check_private)

    def test_stock_round_trip(self):
        self.fixture()
        original = self.assets.copy()
        item = self.attach(self.files)
        parts = ("zip-stock", "stock", "zip-series", "series", "zip-end")
        self.assertEqual(self.assets.keys() - original.keys(), {"zip-stock", "zip-series", "zip-end"})
        self.assertEqual(original, {k: self.assets[k] for k in original})
        saved = b"".join(self.assets[k] for k in parts)
        self.assertEqual(saved, self.path.read_bytes())
        self.assertEqual(item["bytes"], len(saved))
        self.assertEqual(item["sha256"], sha256(saved).hexdigest())
        self.assertNotIn("url", item)

    def test_mixed_or_private_files(self):
        self.fixture()
        original = self.assets.copy()
        for key, value in [
            ("geometry/mod.gz", b"secret"), ("../stock.gz", b"wrong"), ("README.txt", b"file://private"),
            ("geometry/stock.gz", self.assets["mod"]), ("geometry/series.json", b"{}"),
            ("integrity.json", b"{}"),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.attach({**self.files, key: value})
        with self.assertRaises(ValueError):
            self.attach(self.files, compress=True)
        self.models["series"].pop("nativeSurfaces")
        with self.assertRaisesRegex(ValueError, "native"):
            self.attach(self.files)
        self.assertEqual(original, self.assets)


if __name__ == "__main__":
    unittest.main()
