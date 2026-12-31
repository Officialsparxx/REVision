"""Shared exterior code on simple shapes with known answers. Needs no car data and takes a few seconds."""

import gzip
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import numpy as np  # noqa: E402
import shapely as sh  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.common import check, kit, pack  # noqa: E402
from vehicles.common import mesh as M  # noqa: E402
from vehicles.common.cameras import Views, aimed  # noqa: E402
from vehicles.common.surface import Sheet, Surface, fair, gathered, poly, sampled  # noqa: E402
from vehicles.regal import garage  # noqa: E402

RADIUS, NOSE, TAIL = 300.0, 600.0, 2200.0
SIZE = np.array([1600.0, 1000.0])


def bar(x, y, z):
    """Distance to a rounded bar along Y, 1600 mm long and 600 mm thick, in place of a car."""
    return np.sqrt(x**2 + (y - np.clip(y, NOSE + RADIUS, TAIL - RADIUS)) ** 2 + z**2) - RADIUS


BOX = (NOSE, TAIL, 2 * RADIUS, -340.0, 340.0)
BODY = Surface(bar, BOX)


def flat(slope=0.0, step=5.0, size=100.0):
    """Square sheet that rises along X."""
    u = np.arange(-size, size + 1, step)
    x, y = np.meshgrid(u, u, indexing="ij")
    return M.grid(np.stack([x, y, slope * x], axis=-1))


def area(m):
    a, b, c = m.p[m.t.T]
    return np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2


def photo(eye=(8600.0, 1500.0, 700.0), focal=2700.0):
    """Camera that looks at the middle of the car."""
    return aimed(np.array(eye), (0, 1400, 0), focal)


def views(**held_out):
    side = dict(kind="drawing", front_hub=[120.0, 80.0], mm_per_point=9.5, aft=-1)
    book = dict(kind="photo", size=SIZE.tolist(), fold=820.0)
    return Views(dict(views=dict(side=side, plain=dict(kind="outline", size=SIZE.tolist()), book=book), outlines=[], held_out=held_out))


class Meshes(unittest.TestCase):
    def sound(self, m):
        """Finite points, unit normals, and triangles that face the same way as their normals."""
        self.assertGreater(len(m.t), 0)
        self.assertTrue(np.isfinite(m.p).all())
        self.assertLess(np.abs(np.linalg.norm(m.n, axis=1) - 1).max(), 1e-6)
        a, b, c = m.p[m.t.T]
        face = np.cross(b - a, c - a)
        large = np.linalg.norm(face, axis=1) > 0.01
        self.assertGreater(((face * m.n[m.t].sum(1)).sum(1) > 0)[large].mean(), 0.995)

    def test_cut_keeps_the_area(self):
        disc, rest = M.split(flat(), lambda p: 60 - np.hypot(p[:, 0], p[:, 1]), 0)
        self.assertAlmostEqual(area(disc) + area(rest), 200.0**2, places=3)
        self.assertAlmostEqual(area(disc) / (np.pi * 60**2), 1, delta=0.003)

    def test_gap_is_parallel(self):
        disc, rest = M.split(flat(), lambda p: 60 - np.hypot(p[:, 0], p[:, 1]), 4.0)
        for m, radius in ((disc, 58.0), (rest, 62.0)):
            edge = np.hypot(*m.p[np.unique(M.rim(m))][:, :2].T)
            np.testing.assert_allclose(edge[edge < 90], radius, atol=0.15)

    def test_gap_runs_along_a_slope(self):
        """An outline drawn from above keeps its gap on a sheet that rises by 60 degrees."""
        a, b = M.split(flat(np.sqrt(3)), lambda p: p[:, 0] + 0.7, 4.0)
        near, far = a.p[a.p[:, 0].argmin()], b.p[b.p[:, 0].argmax()]
        self.assertAlmostEqual(np.hypot(near[0] - far[0], near[2] - far[2]), 4.0, delta=0.05)

    def test_skin_lies_on_the_surface(self):
        m = BODY.skin(25.0)
        self.sound(m)
        self.assertLess(np.abs(BODY(m.p)).max(), 0.01)
        half = np.pi * RADIUS * (TAIL - NOSE - 2 * RADIUS) + 2 * np.pi * RADIUS**2
        self.assertAlmostEqual(area(m) / half, 1, delta=0.001)
        self.assertEqual(len(M.rim(m)), 0, "the only open edge lies on the centre plane")

    def test_panel_edges(self):
        """Rolled edges, dark channel, raised strip and bars on a curved panel."""
        region = BODY.region(sh.box(-60, 1200, 160, 1500).buffer(-20).buffer(20), "top", lambda p: p[:, 2])
        panel, _ = M.split(BODY.skin(18.0, (1100, 1600)), region, 5.0)
        raised = M.relief(panel, region, lambda d: 3 * np.clip((d - 10) / 5, 0, 1), (9.9, 10, 15, 15.1))
        self.assertAlmostEqual(BODY(raised.p).max(), 3.0, delta=0.02)
        fold = M.hem(panel, depth=12.0, radius=1.6)
        self.assertAlmostEqual(BODY(fold.p).min(), -13.6, delta=0.1)
        for m in (panel, raised, fold, M.channel(panel), M.tube([[0, 0, 0], [0, 50, 5], [0, 90, 30]], 6.0)):
            self.sound(m)
        parts = kit.Kit(BODY, lambda p: np.full(len(p), 1e3))
        parts.panel("lid", panel)
        self.assertEqual({(name, mat) for name, mat, _, _ in parts.rows}, {("lid", "paint"), ("lid", "liner")})

    def test_tire_size(self):
        m = kit.tire(225.0, 338.2, 203.2, 82.55, 217.5)
        self.assertAlmostEqual(np.ptp(m.p[:, 2]), 2 * 338.2, places=6)
        self.assertAlmostEqual(np.ptp(m.p[:, 0]), 225.0, delta=0.5)

    def test_tread_only_cuts_inward(self):
        plain = kit.tire(225.0, 338.2, 203.2, 82.55, 217.5, 936)
        cut = kit.tread(plain, 338.2)
        deep = np.hypot(*plain.p[:, 1:].T) - np.hypot(*cut.p[:, 1:].T)
        self.sound(cut)
        np.testing.assert_array_equal(cut.p[:, 0], plain.p[:, 0])
        self.assertGreater(deep.min(), -1e-9)
        self.assertAlmostEqual(deep.max(), 5.0, delta=0.1)
        self.assertAlmostEqual(np.hypot(*cut.p[:, 1:].T).max(), 338.2, places=6)


class Readings(unittest.TestCase):
    def test_undefined_positions(self):
        """SciPy alone reads foreign memory here, which ends Python at random."""
        table = np.arange(30.0).reshape(5, 6)
        at = np.array([[1.0, np.nan, np.inf, 1e300, -1e30], [2.0, 1.0, 0.0, 1e300, 3.0]])
        np.testing.assert_allclose(sampled(table, at, 1), [8.0, np.nan, np.nan, 29.0, 3.0])
        with self.assertRaisesRegex(ValueError, "1 of 4 outline points"):
            poly([[0, 0], [1, 0], [1, np.nan], [0, 1]])

    def test_sheet_ignores_one_bad_reading(self):
        u, v = np.random.default_rng(3).uniform((0, 0), (1000, 600), (200, 2)).T
        height = lambda u, v: 100 + 0.1 * u - 0.05 * v  # noqa: E731
        z = height(u, v)
        z[17] += 80
        s = Sheet((0, 0), (1000, 600), (100, 100), np.c_[u, v, z, np.full(200, 3.0)], (3, 3))
        value, along, across = s(np.array([200.0, 500, 900]), np.array([100.0, 300, 500]), slopes=True)
        np.testing.assert_allclose(value, height(np.array([200, 500, 900]), np.array([100, 300, 500])), atol=1.0)
        np.testing.assert_allclose(along, 0.1, atol=0.01)
        np.testing.assert_allclose(across, -0.05, atol=0.01)

    def test_smooth_line_keeps_corners(self):
        square = np.array([[0, 0], [40, 0], [80, 0], [80, 80], [0, 80]], dtype=float)
        line = fair(square, blur=4)
        for corner in square[[0, 2, 3, 4]]:
            self.assertLess(np.linalg.norm(line - corner, axis=1).min(), 1e-6)
        self.assertAlmostEqual(poly(line).area, 6400, delta=1)

    def test_edge_read_in_several_photos(self):
        """Three arcs, 2 mm apart and of different length, give one line with steps below 0.3 mm."""
        centre = np.array([10.0, 20.0])
        arc = lambda r, a, b: centre + r * np.c_[np.sin(t := np.radians(np.linspace(a, b, 40))), np.cos(t)]  # noqa: E731
        paths = [arc(298, -60, 30), arc(300, -30, 80)[::-1], arc(302, -70, 70)]
        line = gathered(paths, centre)
        far = np.hypot(*(line - centre).T)
        self.assertTrue((far > 298 - 0.1).all() and (far < 302 + 0.1).all())
        self.assertLess(np.abs(np.diff(far)).max(), 0.3)
        self.assertAlmostEqual(far[len(far) // 2], 300, delta=0.7)
        np.testing.assert_allclose(gathered([p[::-1] for p in paths], centre), line, atol=1e-9)

    def test_rays_undo_projections(self):
        v, p = views(), np.random.default_rng(1).uniform((-900, -900, -300), (900, 3700, 1100), (60, 3))
        for name, shift in (("plain", (0, 0)), ("book", (0.4, -0.2))):
            camera = photo()
            camera[7:11] = 0.3, -0.1, *shift
            uv = v.photo(camera, p, name)
            eye, d = v.ray(camera, uv, name)
            # Pixels in the lost strip at the fold belong to two places.
            clear = np.abs(uv[:, 0] - 820) > 10
            miss = np.linalg.norm(np.cross(p - eye, d), axis=1)
            self.assertLess(miss[clear].max(), 1e-6)
        side = np.array([np.log(1900.0), 18.0, 1.2, 0.3, 1.5, -0.8])
        np.testing.assert_allclose(v.from_side(side, v.side(side, p), p[:, 0]), p[:, 1:], atol=1e-6)

    def test_held_out_camera(self):
        """Points on the far side of the car fix the distance of a side photo."""
        camera, rng = photo()[:9], np.random.default_rng(2)
        near = np.c_[rng.uniform(780, 920, 16), rng.uniform(-800, 3600, 16), rng.uniform(-100, 700, 16)]
        far = np.array([[-900.0, 760, 690], [-700, 2300, 900], [-930, 800, 640]])
        pixels = lambda p: Views.placed(camera, p) + SIZE / 2  # noqa: E731
        points = [[1, f"p{i}", *uv, 1.0] for i, uv in enumerate(pixels(near))]
        q = dict(size=SIZE.tolist(), eye=[6000, 1400, 900], points=points, far=np.c_[far, pixels(far), np.ones((3, 2))].tolist())
        found, rows, _, miss = views().settled(q, dict(points={f"p{i}": dict(at=p.tolist()) for i, p in enumerate(near)}))
        self.assertEqual(len(rows), 16)
        self.assertLess(np.abs(miss).max(), 0.2)
        np.testing.assert_allclose(found[4:7], camera[4:7], atol=0.05)

    def test_outline_of_a_raised_body(self):
        """A photo of the same bar 10 mm higher up. The check reports that height and no change of shape."""
        camera, up = photo(), 10.0
        eye = camera[4:7] * 1000 - [0, 0, up]
        reach = np.hypot(eye[0], eye[2])
        # Where rays from the camera touch the straight part of the raised bar, on its upper side.
        x, z = (RADIUS / reach) ** 2 * eye[[0, 2]] + RADIUS * np.sqrt(reach**2 - RADIUS**2) / reach**2 * np.array([-eye[2], eye[0]])
        y = np.linspace(1050, 1750, 30)
        q = views().photo(camera, np.c_[np.full(30, x), y, np.full(30, z + up)], "plain")
        v = views(plain=dict(outline=dict(hood=q[:14].tolist(), roof=q[14:].tolist())))
        body = Surface(bar, BOX, v, dict(cameras=dict(plain=camera.tolist())))
        ((name, count, lift, rest),) = check.upper_outlines(body)
        self.assertEqual((name, count, list(rest)), ("plain", 30, ["hood", "roof"]))
        self.assertAlmostEqual(lift, up, delta=0.3)
        self.assertLess(max(map(abs, rest.values())), 0.1)


class Packs(unittest.TestCase):
    SIZES = dict(length=(1600.0,), width=(600.0,), height=(600.0,), wheelbase=(800.0,))

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temporary.name)

        def build(step, window):
            yield "body", "paint", BODY.skin(step, window), kit.BOTH
            for end, y in (("front", 1000.0), ("rear", 1800.0)):
                for part, mat, m in (("tire", "tire", kit.tire(225.0, 338.2, 203.2, 82.55, 217.5)), ("wheel", "alloy", kit.revolve([(50, 200), (60, 120), (60, 1)]))):
                    yield f"wheels.{end}.{part}", mat, M.Mesh(m.p + [700, y, 0], m.n, m.t), kit.BOTH

        cls.car = pack.Car("bar", "bar-exterior", "Rounded bar", cls.folder, BODY, build, {}, (500.0, 1400.0, 2300.0), ("wheels",), 300.0, (0.0, -1400.0, 0.0), step=25.0)
        for k in (0, 1):
            pack.save(cls.car, cls.folder, k)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_sections_meet(self):
        result = check.built(self.car, self.folder, self.SIZES, 2 * 338.2)
        self.assertEqual(result["faults"], [])
        for name, value, known in result["sizes"]:
            self.assertAlmostEqual(value, known, delta=0.3, msg=name)
        ((_, gap, _, count),) = result["joins"]
        self.assertGreater(count, 40)
        self.assertLess(gap, 1e-6)

    def test_study_closes_the_section_ends(self):
        """The viewer shades from shared points, so nothing may stay open between sections or halves."""
        rows, _ = garage.joined(self.folder, 2)
        p, n, t, _, section = rows["body", "paint"]
        self.assertGreater(len(M.rim(M.Mesh(p, n, t))), 0)
        keep, faces = garage.welded(p, n, t, section)
        closed = M.Mesh(p[keep], n[keep], faces)
        self.assertEqual(len(M.rim(closed)), 0)
        self.assertAlmostEqual(area(closed) / area(M.Mesh(p, n, t)), 1, delta=1e-6)
        self.assertEqual(len(np.unique(garage.pieces(closed.p, closed.t))), 1)

    def test_pack_holds_the_same_points(self):
        meta = pack.write(self.car, self.folder)
        self.assertEqual(json.loads((self.folder / "bar-exterior.json").read_text(encoding="utf-8")), meta)
        self.assertEqual(meta["status"], pack.STATUS)
        raw, at = gzip.decompress((self.folder / "bar-exterior.gz").read_bytes()), 0
        rows, _, _ = pack.load(self.car, self.folder)

        def take(kind, count):
            nonlocal at
            out = np.frombuffer(raw, kind, count, at)
            at += out.nbytes
            # Differences wrap around in the stored number format, as they do in the viewer.
            return np.cumsum(out.reshape(-1, 3), axis=0, dtype=kind)

        for (part, mat), entry in zip(sorted(rows), meta["entries"]):
            self.assertEqual((entry["group"], entry["mat"]), (f"bar|body|{part}", mat))
            m, n = rows[part, mat][0], entry["n"]
            grid, tilt, t = take(np.int16, 3 * n), take(np.int16, 3 * n), take(np.uint32, 3 * entry["t"])
            at += n + -n % 4
            p = np.c_[grid[:, 0], -grid[:, 2].astype(float), grid[:, 1]] / 10 - self.car.pivot
            # Every point lies within half a step of the 0.1 mm grid in each direction.
            self.assertEqual(len(m.p), n)
            self.assertLess(cKDTree(m.p).query(p)[0].max(), 0.05 * np.sqrt(3) + 1e-6)
            self.assertAlmostEqual(area(M.Mesh(p, p, t.astype(np.int64))) / area(m), 1, delta=1e-3)
            self.assertLess(np.abs(np.linalg.norm(tilt / 2047, axis=1) - 1).max(), 1e-3)
        self.assertEqual(at, meta["bytes"])

    def test_faults_are_reported(self):
        """A normal of length zero and sections from different sources must not pass."""
        with tempfile.TemporaryDirectory() as other:
            for k in (0, 1):
                with np.load(self.folder / f"section{k}.npz") as f:
                    data = dict(f)
                if k:
                    data["body|paint|n"][5] = 0
                np.savez(Path(other) / f"section{k}.npz", **data)
            faults = check.built(self.car, other, self.SIZES, 2 * 338.2)["faults"]
            self.assertEqual(faults, ["body paint: 1 normals are not unit length"])
            data["source"] = np.array("another source")
            np.savez(Path(other) / "section1.npz", **data)
            with self.assertRaisesRegex(ValueError, "different sources"):
                pack.load(self.car, other)


if __name__ == "__main__":
    unittest.main()
