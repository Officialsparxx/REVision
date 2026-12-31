"""Recover body landmarks from four brochure photographs and the side drawing.

evidence.json stores readings, not artwork. Each photograph is a pinhole view with
an unknown camera. The side drawing behaves as a distant pinhole view. The two end
drawings do not fit any single camera, so they are not used here.

Scale comes from the documented wheelbase, length, height and width, plus one
304.8 mm licence plate. Left and right readings share one symmetric landmark.

Run `python -m vehicles.gp97.cameras` to rewrite landmarks.json.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.optimize._numdiff import approx_derivative, group_columns
from scipy.sparse import csr_matrix, lil_matrix
from scipy.spatial.transform import Rotation

from .datums import HEIGHT, HUB_HEIGHT

HERE = Path(__file__).parent
EVIDENCE = json.loads((HERE / "evidence.json").read_text(encoding="utf-8"))
PHOTOS = [name for name, view in EVIDENCE["views"].items() if view["kind"] == "photo"]
VIEWS = ["side", *PHOTOS]
HALF = {name: np.array(EVIDENCE["views"][name]["size"]) / 2 for name in PHOTOS}
# Drawing position of the front hub and its nominal scale in mm per PDF point.
ORIGIN, SCALE = np.array([1236.194, 457.444]), 20.3
SIDE, HUB, CAMERAS, POINTS = 0, 6, 7, 7 + 9 * len(PHOTOS)


def side_view(camera, p):
    """Vehicle millimetres to PDF points. The camera looks along -X."""
    log_f, distance, y0, z0, du, dv = camera
    x, y, z = np.moveaxis(np.asarray(p, dtype=float), -1, 0)
    k = np.exp(log_f) / (distance * 1000 - x)
    u = ORIGIN[0] + y0 * 1000 / SCALE + du + k * (y - y0 * 1000)
    v = ORIGIN[1] + z0 * 1000 / SCALE + dv + k * (z - z0 * 1000)
    return np.stack([u, v], axis=-1)


def from_side(camera, uv, x):
    """Inverse of side_view for a known distance x from the centre plane."""
    log_f, distance, y0, z0, du, dv = camera
    u, v = np.moveaxis(np.asarray(uv, dtype=float), -1, 0)
    k = (distance * 1000 - np.asarray(x)) / np.exp(log_f)
    y = y0 * 1000 + (u - ORIGIN[0] - y0 * 1000 / SCALE - du) * k
    z = z0 * 1000 + (v - ORIGIN[1] - z0 * 1000 / SCALE - dv) * k
    return np.stack([y, z], axis=-1)


def photo_view(camera, p, name):
    """Vehicle millimetres to pixels. The crop leaves the optical centre unknown."""
    turn = Rotation.from_euler("zxy", camera[1:4]).as_matrix()
    q = (np.asarray(p, dtype=float) - camera[4:7] * 1000) @ turn.T
    return np.exp(camera[0]) * q[..., :2] / q[..., 2:] + 100 * camera[7:9] + HALF[name]


def photo_ray(camera, pixels, name):
    """Camera position and unit directions through pixels. Inverse of photo_view."""
    camera, pixels = np.asarray(camera, dtype=float), np.asarray(pixels, dtype=float)
    turn = Rotation.from_euler("zxy", camera[1:4]).as_matrix()
    d = np.c_[(pixels - 100 * camera[7:9] - HALF[name]) / np.exp(camera[0]), np.ones(len(pixels))] @ turn
    return camera[4:7] * 1000, d / np.linalg.norm(d, axis=1, keepdims=True)


def line_error(p, line):
    """Signed normal distance to a traced edge. The end segments extend."""
    a, e = line[:-1], np.diff(line, axis=0)
    w = ((p - a) * e).sum(1) / (e**2).sum(1)
    low, high = np.zeros(len(e)), np.ones(len(e))
    low[0], high[-1] = -1e9, 1e9
    k = np.hypot(*(a + e * np.clip(w, low, high)[:, None] - p).T).argmin()
    return (p - a[k]) @ [-e[k, 1], e[k, 0]] / np.hypot(*e[k])


class Problem:
    """Residuals and their sparsity for one set of readings."""

    def __init__(self, skip=()):
        rows = [q for q in EVIDENCE["points"] if (q[0], q[2]) not in skip]
        start = EVIDENCE["start"]
        self.names = list(start["points"])
        self.view = np.array([VIEWS.index(q[0]) for q in rows])
        self.point = np.array([self.names.index(q[2]) for q in rows])
        self.side = np.array([q[1] for q in rows], dtype=float)
        self.uv = np.array([q[3:5] for q in rows], dtype=float)
        sigma = np.array([EVIDENCE["views"][name]["sigma"] for name in VIEWS])
        self.weight = np.array([q[5:7] for q in rows], dtype=float) / sigma[self.view, None]
        self.rows = rows
        self.lines = [
            (VIEWS.index(q["view"]), q["sign"], i, np.array(q["pixels"], dtype=float))
            for q in EVIDENCE["lines"]
            for i, name in enumerate(self.names)
            if name.rstrip("0123456789") == q["name"] and name != q["name"]
        ]
        self.fixed = [
            (self.names.index(name), "xyz".index(axis), *value)
            for name, axes in EVIDENCE["fixed"].items()
            for axis, value in axes.items()
        ]
        self.guess = np.array([start["points"][name] for name in self.names], dtype=float)
        self.top, self.low = self.names.index("roofTop"), self.names.index("ground")
        cameras = np.concatenate([start["cameras"][name] for name in PHOTOS])
        self.start = np.concatenate([start["side"], [HUB_HEIGHT / 1000], cameras, self.guess.ravel() / 100])
        self.pattern = self._pattern()
        self.groups = group_columns(self.pattern)

    def camera(self, k, view):
        if view == 0:
            return k[SIDE:HUB]
        return k[CAMERAS + 9 * (view - 1) : CAMERAS + 9 * view]

    def project(self, k):
        points = k[POINTS:].reshape(-1, 3) * 100
        p = points[self.point] * np.c_[self.side, np.ones((len(self.side), 2))]
        out = np.zeros_like(self.uv)
        for view, name in enumerate(VIEWS):
            m = self.view == view
            c = self.camera(k, view)
            out[m] = side_view(c, p[m]) if view == 0 else photo_view(c, p[m], name)
        return out, points

    def line_errors(self, k, points):
        return np.array(
            [line_error(photo_view(self.camera(k, v), points[i] * [s, 1, 1], VIEWS[v]), line) for v, s, i, line in self.lines]
        )

    def residual(self, k):
        out, points = self.project(k)
        hub = k[HUB] * 1000
        photos = k[CAMERAS:POINTS].reshape(-1, 9)
        return np.concatenate(
            [
                ((out - self.uv) * self.weight).ravel(),
                self.line_errors(k, points) / 2.5,
                # Weak starting ranges keep a single-view landmark from drifting.
                ((points - self.guess) / 600).ravel(),
                [(points[i, a] - value) / sd for i, a, value, sd in self.fixed],
                [(points[self.top, 2] - HEIGHT + hub) / 3, (points[self.low, 2] + hub) / 2, (hub - 331) / 8],
                (k[1:6] - [19, 1.4, 0.4, 0, 0]) / [8, 0.8, 0.5, 3, 3],
                (photos[:, 6:9] - [0.6, 0, 0]).ravel() / np.tile([0.4, 2, 2], len(photos)),
            ]
        )

    def _pattern(self):
        cells = []
        for view, i in zip(self.view, self.point):
            cells += 2 * [[*self._columns(view), *range(POINTS + 3 * i, POINTS + 3 * i + 3)]]
        for view, _, i, _ in self.lines:
            cells.append([*self._columns(view), *range(POINTS + 3 * i, POINTS + 3 * i + 3)])
        cells += [[POINTS + a] for a in range(self.guess.size)]
        cells += [[POINTS + 3 * i + a] for i, a, _, _ in self.fixed]
        cells += [[HUB, POINTS + 3 * self.top + 2], [HUB, POINTS + 3 * self.low + 2], [HUB]]
        cells += [[a] for a in range(1, 6)]
        cells += [[CAMERAS + 9 * j + a] for j in range(len(PHOTOS)) for a in (6, 7, 8)]
        m = lil_matrix((len(cells), len(self.start)), dtype=int)
        for r, columns in enumerate(cells):
            m[r, columns] = 1
        return csr_matrix(m)

    def _columns(self, view):
        return range(SIDE, HUB) if view == 0 else range(CAMERAS + 9 * (view - 1), CAMERAS + 9 * view)

    def jacobian(self, k):
        return approx_derivative(self.residual, k, method="2-point", sparsity=(self.pattern, self.groups)).toarray()

    def solve(self, start=None):
        return least_squares(
            self.residual,
            self.start if start is None else start,
            jac=self.jacobian,
            x_scale="jac",
            loss="soft_l1",
            f_scale=1.5,
            max_nfev=250,
        )


def summary(problem, result):
    """Landmarks with one standard deviation, and the misfit in each view."""
    k = result.x
    out, points = problem.project(k)
    sd = 100 * np.sqrt(np.diag(np.linalg.pinv(result.jac.T @ result.jac)))[POINTS:].reshape(-1, 3)
    error = (out - problem.uv) * (problem.weight > 0)
    lines = problem.line_errors(k, points)
    seen = [{VIEWS[v] for v in problem.view[problem.point == i]} for i in range(len(points))]
    for v, _, i, _ in problem.lines:
        seen[i].add(VIEWS[v])
    record = {
        "note": "Solved by cameras.py from evidence.json. Vehicle millimetres. sd is one standard deviation of the fit, not a tolerance.",
        "hub_height": round(k[HUB] * 1000, 1),
        "rms": {
            name: round(float(np.sqrt((error[problem.view == v] ** 2).sum(1).mean())), 2) for v, name in enumerate(VIEWS)
        },
        "line_rms": round(float(np.sqrt((lines**2).mean())), 2),
        "side_camera": [round(float(a), 5) for a in k[SIDE:HUB]],
        "cameras": {name: [round(float(a), 5) for a in problem.camera(k, v)] for v, name in enumerate(VIEWS) if v},
        "points": {
            name: {"at": points[i].round(1).tolist(), "sd": sd[i].round(1).tolist(), "views": sorted(seen[i])}
            for i, name in enumerate(problem.names)
        },
    }
    return record, error, lines


def main():
    problem = Problem()
    result = problem.solve()
    # A perturbed start shows whether the answer depends on the first guess.
    nudge = np.random.default_rng(5).normal(0, 0.5, problem.guess.size)
    other = problem.solve(problem.start + np.r_[np.zeros(POINTS), nudge])
    shift = 100 * np.abs(result.x - other.x)[POINTS:].max()
    print(f"cost {result.cost:.1f}, perturbed start {other.cost:.1f}, largest landmark difference {shift:.2f} mm")
    record, error, lines = summary(problem, result)
    print("rms", record["rms"], "lines", record["line_rms"], "hub height", record["hub_height"])
    limits = np.where(problem.view == 0, 0.35, 5.0)
    for row, e, limit in zip(problem.rows, error, limits):
        if np.hypot(*e) > limit:
            print(f"  large {row[0]} {row[1]:+d} {row[2]} {e[0]:.2f} {e[1]:.2f}")
    for (v, s, i, _), e in zip(problem.lines, lines):
        if abs(e) > 4:
            print(f"  large line {VIEWS[v]} {s:+d} {problem.names[i]} {e:.1f}")
    for name, p in record["points"].items():
        print("%-16s %6.0f %6.0f %6.0f  sd %3.0f %3.0f %3.0f  %s" % (name, *p["at"], *p["sd"], " ".join(p["views"])))
    text = json.dumps(record, separators=(",", ":")).replace('},"', '},\n"').replace(',"cameras"', ',\n"cameras"')
    target = HERE / "landmarks.json"
    target.with_suffix(".tmp").write_text(text + "\n", encoding="utf-8")
    target.with_suffix(".tmp").replace(target)


if __name__ == "__main__":
    main()
