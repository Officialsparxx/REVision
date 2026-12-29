"""Reject missing, mixed, stale or undeclared engine/body inputs before delivery."""
import gzip
import json
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_app import SERIES_PAIR, generate, package_geometry
from native_geometry import native_summary, row_bytes


class EnginePackages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.blob = gzip.compress(bytes(52), mtime=0)
        self.stock = self.record("all|body|shell", packId=SERIES_PAIR, requires=["series"])
        self.install("stock", self.stock)
        self.install("mod", self.record("common|body|W7"))
        self.install("chassis", self.record("w02|body|cradle"))
        self.series = self.record(
            "s2.both|engine|block",
            packId=SERIES_PAIR,
            schema=1,
            referenceFrame="riviera-1997-xyz-mm",
            components={"block": dict(engine="both", use="engine")},
            stockSha256=sha256(self.blob).hexdigest(),
            stockTableSha256=sha256((self.root / "stock.json").read_bytes()).hexdigest(),
            geometrySha256=sha256(self.blob).hexdigest(),
        )
        self.install("series", self.series)

    @staticmethod
    def record(group, **kwargs):
        return dict(
            entries=[dict(group=group, n=3, t=1, mat="cast")], palette={"cast": []},
            faces=1, bytes=52, **kwargs,
        )

    def install(self, key, meta, payload=None):
        (self.root / (key + ".json")).write_bytes(json.dumps(meta).encode())
        (self.root / (key + ".gz")).write_bytes(self.blob if payload is None else payload)

    def test_native_surfaces(self):
        row = dict(group="all|body|shell", mat="cast", n=4, t=2, corners=4, encoding="native-f32-v1")
        self.assertEqual(row_bytes(row), 68)
        self.assertEqual(row_bytes({**row, "encoding": "native-f64-v1"}), 116)
        self.assertEqual(row_bytes({**row, "corners": 3}), 76)
        for bad in [{"t": 1}, {"n": -4}, {"n": 2.5}, {"corners": 5}, {"shading": "new"}, {"encoding": "unknown"}]:
            with self.subTest(override=bad), self.assertRaises(ValueError):
                row_bytes({**row, **bad})
        summary = dict(schema=1, rows=1, vertices=4, polygons=1)
        self.assertEqual(native_summary([row]), summary)
        meta = dict(self.stock, entries=[row], bytes=68, faces=2, vertices=4, nativeSurfaces=summary)
        blob = gzip.compress(bytes(68), mtime=0)
        self.install("stock", meta, blob)
        series = dict(self.series, stockSha256=sha256(blob).hexdigest(),
                      stockTableSha256=sha256((self.root / "stock.json").read_bytes()).hexdigest())
        self.install("series", series)
        self.assertEqual(package_geometry(self.root)[0]["stock"], meta)
        for bad in [None, {**summary, "polygons": 3}]:
            self.install("stock", {**meta, "nativeSurfaces": bad}, blob)
            with self.assertRaisesRegex(ValueError, "native surface counts"):
                package_geometry(self.root)

    def test_explicit_only(self):
        (self.root / "personal.json").write_bytes(b"broken")
        tables, assets = package_geometry(self.root)
        self.assertEqual(set(tables), {"stock", "chassis", "mod", "series"})
        self.assertEqual(set(tables), set(assets))
        with self.assertRaises(ValueError):
            package_geometry(self.root, community=True)
        self.install("stock", self.record("all|body|engine"))
        (self.root / "series.json").write_bytes(b"broken")
        self.assertEqual(set(package_geometry(self.root)[0]), {"stock", "chassis", "mod"})

    def test_optional_comparison(self):
        part = dict(engine="study", use="engine", layer="engine", scope="concept", refs=["demo"])
        study = self.record(
            "s2.study|engine|inlet", schema=1, packId="3800-combinations-r1",
            referenceFrame=self.series["referenceFrame"], basePack=SERIES_PAIR,
            seriesSha256=sha256(self.blob).hexdigest(),
            seriesTableSha256=sha256((self.root / "series.json").read_bytes()).hexdigest(),
            geometrySha256=sha256(self.blob).hexdigest(), components={"inlet": part},
            sources={"demo": {"url": "https://example.org/"}},
        )
        study["entries"][0]["mat"] = "concept"
        study["palette"] = {"concept": []}
        self.install("study", study)
        self.assertNotIn("study", package_geometry(self.root)[0])
        for options in [{}, {"bench": self.root, "community_models": self.root}]:
            with self.assertRaisesRegex(ValueError, "private build"):
                generate(self.root, options.get("bench"), self.root,
                         community_models=options.get("community_models"), engine_study=self.root)

        def selected():
            return package_geometry(self.root, engine_study=self.root)

        self.assertIn("study", selected()[0])
        for override in [
            {"schema": 2}, {"basePack": "other"}, {"packId": "other"},
            {"seriesSha256": "0"}, {"seriesTableSha256": "0"}, {"geometrySha256": "0"},
            {"components": {"block": part}}, {"components": {"other": part}},
            {"components": {"inlet": {**part, "scope": "stock"}}},
            {"components": {"inlet": {**part, "use": "host"}}},
            {"sources": {"other": {}}}, {"palette": {"concept": [], "cast": []}},
            {"requires": ["extra"]},
        ]:
            with self.subTest(override=override), self.assertRaises(ValueError):
                self.install("study", {**study, **override})
                selected()
        with self.assertRaises(ValueError):
            self.install("study", study, gzip.compress(bytes([1] * 52), mtime=0))
            selected()
        self.install("study", study)
        self.install("series", {**self.series, "extra": "same blob, revised table"})
        with self.assertRaisesRegex(ValueError, "Mismatched 3800"):
            selected()
        self.install("stock", self.record("all|body|engine"))
        with self.assertRaisesRegex(ValueError, "matched Series II"):
            selected()

    def test_incompatible_dependencies(self):
        for key, value in [
            ("packId", "other"), ("requires", ["personal"]), ("schema", 5),
            ("stockSha256", "0"), ("stockTableSha256", "0"), ("geometrySha256", "0"),
            ("referenceFrame", "different"), ("components", {}),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.install("series", {**self.series, key: value})
                package_geometry(self.root)
        self.install("series", self.series)
        for meta in [{"requires": []}, {"requires": ["series", "other"]}, {"extra": True}]:
            with self.subTest(override=meta), self.assertRaises(ValueError):
                self.install("stock", {**self.stock, **meta})
                package_geometry(self.root)

    def test_altered_and_missing_data(self):
        for key in ["series", "stock"]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.install(key, getattr(self, key), gzip.compress(bytes([1] * 52), mtime=0))
                package_geometry(self.root)
            self.install(key, getattr(self, key))
        (self.root / "series.gz").unlink()
        with self.assertRaises(FileNotFoundError):
            package_geometry(self.root)


if __name__ == "__main__":
    unittest.main()
