"""Verify camera convention, known distances and separation of fit from checks."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles.common.cameras import Views  # noqa: E402
from vehicles.fbody.compare import case_span  # noqa: E402
from vehicles.fbody.design import HERE, read  # noqa: E402
from vehicles.fbody.survey import N_CAMERA, Survey, View  # noqa: E402


class Registration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(HERE / "photos.json")
        cls.model = Survey(cls.data)

    def test_roles(self):
        current = self.model
        self.assertEqual(len(current.rows), 11)
        self.assertEqual(len(current.checks), 4)
        self.assertEqual(sum(len(v.ids) for v in [*current.rows.values(), *current.checks.values()]), 584)
        self.assertEqual(set(self.data["checkSources"]), {"lot59087", "lot221283"})
        self.assertTrue(all(v.register.sum() >= 6 and not v.register.all() for v in current.checks.values()))
        self.assertFalse(current.free[current.counts == 0].any())
        bad = deepcopy(self.data)
        bad["fitSources"].append("lot59087")
        with self.assertRaises(ValueError):
            Survey(bad)

    def test_mirror_width_does_not_assume_symmetry(self):
        p = {
            "L.case.paint": np.array([[1005, 700, 654], [989, 720, 622]]),
            "R.case.paint": np.array([[-1017, 690, 636], [-994, 724, 623]]),
        }
        self.assertEqual(case_span(p.__getitem__), 2022)
        p["R.case.paint"][:, 0] *= -1
        with self.assertRaisesRegex(ValueError, "DG7"):
            case_span(p.__getitem__)

    def test_fixed_datums_and_sparsity(self):
        model = self.model
        state = model.start.copy()
        state[model.first:] = np.linspace(-1, 1, len(state) - model.first)
        cameras, xyz = model.unpack(state)
        self.assertEqual(cameras.shape, (len(model.rows), N_CAMERA))
        for name, expected in (("capF", [0, 0]), ("capR", [2566, 0])):
            np.testing.assert_equal(xyz[model.names.index(name), 1:], expected)
        self.assertEqual(xyz[model.names.index("roof"), 2], 995)
        self.assertTrue(np.isfinite(model.residual(state)).all())
        shape = model.pattern()
        self.assertEqual(shape.shape, (len(model.residual(state)), len(state)))
        # A held-out reading cannot change any row or Jacobian column of the fit.
        other = deepcopy(self.data)
        other["views"]["gallerySide"]["points"]["handle"][0] += 20
        test = Survey(other)
        np.testing.assert_equal(test.residual(state), model.residual(state))
        self.assertEqual((test.pattern() != shape).nnz, 0)

    def test_camera_only(self):
        data = deepcopy(self.data["views"]["galleryRear"])
        data["focal"] *= 0.7  # frame every synthetic point with generous margins
        model = self.model
        view = View(data, model.names, self.data["registration"])
        ideal = Views.placed(view.start, model.mean[view.point] * view.sign) + view.center
        self.assertTrue(((ideal >= 0) & (ideal < view.center * 2)).all())
        # Simulate a 5 px (3,4) error strictly among comparison marks.
        for name, xy, survey in zip(view.ids, ideal, view.register, strict=True):
            data["points"][name] = (xy if survey else xy + [3, 4]).tolist()
        check = View(data, model.names, self.data["registration"])
        camera = check.register_only(model.mean)
        np.testing.assert_allclose(camera, view.start, atol=1e-7, rtol=0)
        report = check.report(camera, model.mean, True)
        self.assertEqual(report["count"], len(view.ids) - int(view.register.sum()))
        self.assertEqual(report["median_px"], 5)
        self.assertEqual(report["p90_px"], 5)


if __name__ == "__main__":
    unittest.main()
