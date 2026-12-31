"""Place body landmarks in 3D from a side drawing and several photographs.

Every car keeps its own readings in evidence.json. They hold positions only, no artwork.
Each photograph is a pinhole view with an unknown camera. The side drawing behaves like a
view from far away, so it gets a distance as well. Left and right readings share one
symmetric landmark.

Vehicle frame in millimetres: origin midway between the front hubs, +X vehicle left,
+Y aft, +Z up.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.optimize._numdiff import approx_derivative, group_columns
from scipy.sparse import csr_matrix, lil_matrix
from scipy.spatial.transform import Rotation

SIDE, HUB, CAMERAS = 0, 6, 7
# Per photo: log focal length, three angles, position in m, optical centre and fold offset.
WIDE = 11


class Traces:
    """Signed normal distances from points to one traced edge each, all at once."""

    def __init__(self, lines):
        size = max(len(line) for line in lines) - 1
        self.start, self.step = np.zeros((2, len(lines), size, 2))
        self.length = np.ones((len(lines), size))
        self.low, self.high = np.zeros((2, len(lines), size))
        self.used = np.zeros((len(lines), size), dtype=bool)
        for i, line in enumerate(lines):
            line = np.asarray(line, dtype=float)
            n, e = len(line) - 1, np.diff(line, axis=0)
            self.start[i, :n], self.step[i, :n] = line[:-1], e
            self.length[i, :n] = np.maximum(np.hypot(*e.T), 1e-9)
            self.high[i, :n], self.used[i, :n] = 1, True
            # The end segments extend, so a station just past the trace is still pulled in line.
            self.low[i, 0], self.high[i, n - 1] = -1e9, 1e9

    def __call__(self, p):
        q = p[:, None] - self.start
        w = np.clip((q * self.step).sum(-1) / self.length**2, self.low, self.high)
        gap = np.where(self.used, np.hypot(*np.moveaxis(q - self.step * w[..., None], -1, 0)), np.inf)
        i, k = np.arange(len(p)), gap.argmin(1)
        q, e = q[i, k], self.step[i, k]
        return (q[:, 1] * e[:, 0] - q[:, 0] * e[:, 1]) / self.length[i, k]


def aimed(eye, target, focal, roll=0.0):
    """First guess of a photo camera from its position in mm and the point it looks at."""
    ahead = np.asarray(target, dtype=float) - eye
    ahead /= np.linalg.norm(ahead)
    right = np.cross(ahead, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    down = np.cross(ahead, right)
    c, s = np.cos(roll), np.sin(roll)
    turn = np.array([c * right + s * down, c * down - s * right, ahead])
    angles = Rotation.from_matrix(turn).as_euler("zxy")
    return np.r_[np.log(focal), angles, np.asarray(eye, dtype=float) / 1000, 0, 0, 0, 0]


class Views:
    """The projections of one car's evidence file."""

    def __init__(self, evidence):
        self.evidence = evidence
        views = evidence["views"]
        self.photos = [name for name, view in views.items() if view["kind"] == "photo"]
        self.names = ["side", *self.photos]
        # An "outline" view gives only the outline of the car. It has no part in the joint
        # solution, and settled() fits its camera to the finished landmarks.
        every = [name for name, view in views.items() if view["kind"] != "drawing"]
        self.half = {name: np.array(views[name]["size"]) / 2 for name in every}
        self.fold = {name: views[name].get("fold", np.inf) for name in every}
        self.drawing = views["side"]
        self.origin = np.array(self.drawing["front_hub"], dtype=float)
        self.scale = float(self.drawing["mm_per_point"])
        # +1 where the drawing shows the nose on the left, -1 where it is mirrored.
        self.aft = float(self.drawing["aft"])

    def side(self, camera, p):
        """Vehicle millimetres to drawing points. The camera looks along -X."""
        log_f, distance, y0, z0, du, dv = camera
        x, y, z = np.moveaxis(np.asarray(p, dtype=float), -1, 0)
        k = np.exp(log_f) / (distance * 1000 - x)
        u = self.origin[0] + self.aft * (y0 * 1000 / self.scale + du + k * (y - y0 * 1000))
        v = self.origin[1] + z0 * 1000 / self.scale + dv + k * (z - z0 * 1000)
        return np.stack([u, v], axis=-1)

    def from_side(self, camera, uv, x):
        """Inverse of side for a known distance x from the centre plane."""
        log_f, distance, y0, z0, du, dv = camera
        u, v = np.moveaxis(np.asarray(uv, dtype=float), -1, 0)
        k = (distance * 1000 - np.asarray(x)) / np.exp(log_f)
        y = y0 * 1000 + (self.aft * (u - self.origin[0]) - y0 * 1000 / self.scale - du) * k
        z = z0 * 1000 + (v - self.origin[1] - z0 * 1000 / self.scale - dv) * k
        return np.stack([y, z], axis=-1)

    @staticmethod
    def placed(camera, p):
        """Vehicle millimetres to pixels, counted from the middle of the picture."""
        turn = Rotation.from_euler("zxy", camera[1:4]).as_matrix()
        q = (np.asarray(p, dtype=float) - camera[4:7] * 1000) @ turn.T
        return np.exp(camera[0]) * q[..., :2] / q[..., 2:] + 100 * camera[7:9]

    def photo(self, camera, p, name):
        """Vehicle millimetres to pixels. A crop leaves the optical centre unknown."""
        uv = self.placed(camera, p) + self.half[name]
        if np.isfinite(self.fold[name]):
            # A strip is lost where the page folds, so pixels beyond it sit too close.
            uv = uv - np.where(uv[..., :1] > self.fold[name], 10 * camera[9:11], 0)
        return uv

    def ray(self, camera, pixels, name):
        """Camera position and unit directions through pixels. Inverse of photo."""
        camera, pixels = np.asarray(camera, dtype=float), np.asarray(pixels, dtype=float)
        if np.isfinite(self.fold[name]):
            pixels = pixels + np.where(pixels[:, :1] > self.fold[name], 10 * camera[9:11], 0)
        turn = Rotation.from_euler("zxy", camera[1:4]).as_matrix()
        d = np.c_[(pixels - 100 * camera[7:9] - self.half[name]) / np.exp(camera[0]), np.ones(len(pixels))] @ turn
        return camera[4:7] * 1000, d / np.linalg.norm(d, axis=1, keepdims=True)

    def project(self, camera, p, name):
        return self.side(camera, p) if name == "side" else self.photo(camera, p, name)

    def settled(self, q, landmarks):
        """Camera of a held-out photo, fitted to finished landmarks that stay where they are.

        Returns the camera, the landmarks it shows and how far each lands from its reading in
        pixels. Points on the far side of the car, seen through the windows, steady the
        distance, which readings from one side alone leave open by a third.
        """
        half = np.array(q["size"]) / 2
        rows = [r for r in q["points"] if r[1] in landmarks["points"]]
        near = np.array([landmarks["points"][r[1]]["at"] for r in rows]) * [[r[0], 1, 1] for r in rows]
        far = np.array(q.get("far", []), dtype=float).reshape(-1, 7)
        p = np.vstack([near, far[:, :3]])
        uv = np.vstack([np.array([r[2:4] for r in rows], dtype=float), far[:, 3:5]])
        sure = np.vstack([np.array([[r[4], r[4]] for r in rows], dtype=float), far[:, 5:]])

        def miss(c):
            return np.r_[((self.placed(c, p) + half - uv) * sure / 3).ravel(), c[7:9] / 0.15]

        best = None
        for reach in (0.6, 0.9, 1.3):
            eye = np.array(q["eye"], dtype=float) * reach
            start = aimed(eye, (0, 1400, 200), 340 * np.linalg.norm(eye) / 1000)[:9]
            fit = least_squares(miss, start, loss="soft_l1", x_scale="jac", max_nfev=300)
            best = fit if best is None or fit.cost < best.cost else best
        return best.x, rows, near, (self.placed(best.x, p) + half - uv)[: len(rows)]


class Problem:
    """Residuals and their sparsity for one set of readings."""

    def __init__(self, evidence, height, hub, skip=()):
        self.views, self.height, self.hub = Views(evidence), height, hub
        order = self.views.names
        start = evidence["start"]
        rows = [q for q in evidence["points"] if (q[0], q[2]) not in skip and q[0] not in skip]
        self.names = list(start["points"])
        self.view = np.array([order.index(q[0]) for q in rows])
        self.point = np.array([self.names.index(q[2]) for q in rows])
        self.side = np.array([q[1] for q in rows], dtype=float)
        self.uv = np.array([q[3:5] for q in rows], dtype=float)
        self.sigma = np.array([evidence["views"][name]["sigma"] for name in order])
        self.weight = np.array([q[5:7] for q in rows], dtype=float) / self.sigma[self.view, None]
        self.rows = rows
        self.lines = [
            (order.index(q["view"]), q["sign"], i, np.array(q["pixels"], dtype=float), q.get("weight", 1.0))
            for q in evidence["lines"]
            if (q["view"], q["name"]) not in skip and q["view"] not in skip
            for i, name in enumerate(self.names)
            if name.rstrip("0123456789") == q["name"] and name != q["name"]
            and int(name[len(q["name"]):]) in q.get("only", range(100))
        ]  # fmt: skip
        self.traces = []
        for v in range(len(order)):
            rows = np.array([i for i, q in enumerate(self.lines) if q[0] == v], dtype=int)
            if len(rows):
                chosen = [self.lines[i] for i in rows]
                sides = np.array([[q[1], 1, 1] for q in chosen], dtype=float)
                self.traces.append((v, rows, sides, np.array([q[2] for q in chosen]), Traces([q[3] for q in chosen])))
        self.fixed = [
            (self.names.index(name), "xyz".index(axis), *value)
            for name, axes in evidence["fixed"].items()
            for axis, value in axes.items()
        ]
        self.guess = np.array([start["points"][name] for name in self.names], dtype=float)
        self.top, self.low = self.names.index("roofTop"), self.names.index("ground")
        photos = self.views.photos
        self.first = CAMERAS + WIDE * len(photos)
        cameras = np.concatenate([np.r_[start["cameras"][name], np.zeros(WIDE - len(start["cameras"][name]))] for name in photos])
        self.start = np.concatenate([start["side"], [hub / 1000], cameras, self.guess.ravel() / 100])
        # The focal length and the optical centre are only weakly known before the fit. A view
        # that shows the whole frame may state centre_sd, in units of 100 pixels.
        self.prior = np.array([[0.6, 0, 0, 0, 0]] * len(photos))
        folded = [np.isfinite(self.views.fold[name]) for name in photos]
        centre = [evidence["views"][name].get("centre_sd", 2) for name in photos]
        self.prior_sd = np.array([[0.4, c, c, 0.6 if f else 1e-3, 0.3 if f else 1e-3] for f, c in zip(folded, centre)])
        # A view may name a known focal length in pixels and its relative accuracy, for example
        # when another photo from the same lens has more depth to solve it from.
        lens = [evidence["views"][name].get("focal", (1.0, 1e6)) for name in photos]
        self.lens = np.array([[np.log(f), sd] for f, sd in lens])
        self.pattern = self._pattern()
        self.groups = group_columns(self.pattern)

    def camera(self, k, view):
        if view == 0:
            return k[SIDE:HUB]
        return k[CAMERAS + WIDE * (view - 1) : CAMERAS + WIDE * view]

    def project(self, k):
        points = k[self.first :].reshape(-1, 3) * 100
        p = points[self.point] * np.c_[self.side, np.ones((len(self.side), 2))]
        out = np.zeros_like(self.uv)
        for view, name in enumerate(self.views.names):
            m = self.view == view
            if m.any():
                out[m] = self.views.project(self.camera(k, view), p[m], name)
        return out, points

    def line_errors(self, k, points):
        out = np.zeros(len(self.lines))
        for v, rows, sides, at, traces in self.traces:
            out[rows] = traces(self.views.project(self.camera(k, v), points[at] * sides, self.views.names[v]))
        return out

    def residual(self, k):
        out, points = self.project(k)
        hub = k[HUB] * 1000
        photos = k[CAMERAS : self.first].reshape(-1, WIDE)
        side = self.views.drawing
        weight = np.array([w / self.sigma[v] for v, _, _, _, w in self.lines])
        return np.concatenate(
            [
                ((out - self.uv) * self.weight).ravel(),
                self.line_errors(k, points) * weight,
                # Weak starting ranges keep a single-view landmark from drifting.
                ((points - self.guess) / 600).ravel(),
                [(points[i, a] - value) / sd for i, a, value, sd in self.fixed],
                [(points[self.top, 2] - self.height + hub) / 3, (points[self.low, 2] + hub) / 2, (hub - self.hub) / 8],
                (k[1:6] - side["camera"]) / side["camera_sd"],
                ((photos[:, 6:] - self.prior) / self.prior_sd).ravel(),
                (photos[:, 0] - self.lens[:, 0]) / self.lens[:, 1],
            ]
        )

    def _pattern(self):
        cells = []
        for view, i in zip(self.view, self.point):
            cells += 2 * [[*self._columns(view), *self._place(i)]]
        for view, _, i, _, _ in self.lines:
            cells.append([*self._columns(view), *self._place(i)])
        cells += [[self.first + a] for a in range(self.guess.size)]
        cells += [[self.first + 3 * i + a] for i, a, _, _ in self.fixed]
        cells += [[HUB, self.first + 3 * self.top + 2], [HUB, self.first + 3 * self.low + 2], [HUB]]
        cells += [[a] for a in range(1, 6)]
        cells += [[CAMERAS + WIDE * j + a] for j in range(len(self.views.photos)) for a in range(6, WIDE)]
        cells += [[CAMERAS + WIDE * j] for j in range(len(self.views.photos))]
        m = lil_matrix((len(cells), len(self.start)), dtype=int)
        for r, columns in enumerate(cells):
            m[r, columns] = 1
        return csr_matrix(m)

    def _place(self, i):
        return range(self.first + 3 * i, self.first + 3 * i + 3)

    def _columns(self, view):
        return range(SIDE, HUB) if view == 0 else range(CAMERAS + WIDE * (view - 1), CAMERAS + WIDE * view)

    def jacobian(self, k):
        return approx_derivative(self.residual, k, method="2-point", sparsity=(self.pattern, self.groups)).toarray()

    def solve(self, start=None, steps=250):
        return least_squares(
            self.residual,
            self.start if start is None else start,
            jac=self.jacobian,
            x_scale="jac",
            loss="soft_l1",
            f_scale=1.5,
            max_nfev=steps,
        )


def summary(problem, result):
    """Landmarks with one standard deviation, and the misfit in each view."""
    k, names = result.x, problem.views.names
    out, points = problem.project(k)
    spread = np.clip(np.diag(np.linalg.pinv(result.jac.T @ result.jac)), 0, None)
    sd = 100 * np.sqrt(spread)[problem.first :].reshape(-1, 3)
    error = (out - problem.uv) * (problem.weight > 0)
    lines = problem.line_errors(k, points)
    seen = [{names[v] for v in problem.view[problem.point == i]} for i in range(len(points))]
    for v, _, i, _, _ in problem.lines:
        seen[i].add(names[v])

    def rms(values):
        return round(float(np.sqrt(np.mean(values))), 2) if len(values) else None

    of = np.array([q[0] for q in problem.lines])
    record = {
        "note": "Solved from evidence.json. Vehicle millimetres. sd is one standard deviation of the fit, not a tolerance.",
        "hub_height": round(k[HUB] * 1000, 1),
        "rms": {name: rms((error[problem.view == v] ** 2).sum(1)) for v, name in enumerate(names)},
        "line_rms": {name: rms(lines[of == v] ** 2) for v, name in enumerate(names)} if len(of) else {},
        "side_camera": [round(float(a), 5) for a in k[SIDE:HUB]],
        "cameras": {name: [round(float(a), 5) for a in problem.camera(k, v)] for v, name in enumerate(names) if v},
        "points": {
            name: {"at": points[i].round(1).tolist(), "sd": sd[i].round(1).tolist(), "views": sorted(seen[i])}
            for i, name in enumerate(problem.names)
        },
    }
    return record, error, lines


def report(problem, record, error, lines, limit=2.0):
    """Print the fit and every reading that misses by more than limit times its own accuracy."""
    names = problem.views.names
    print("rms", record["rms"], "lines", record["line_rms"], "hub height", record["hub_height"])
    for row, e, v, w in zip(problem.rows, error, problem.view, problem.weight):
        if np.hypot(*(e * w)) > limit:
            print(f"  large {row[0]} {row[1]:+d} {row[2]} {e[0]:.2f} {e[1]:.2f}")
    for (v, s, i, _, w), e in zip(problem.lines, lines):
        if abs(e) * w / problem.sigma[v] > limit:
            print(f"  large line {names[v]} {s:+d} {problem.names[i]} {e:.2f}")


def outline_cameras(evidence, landmarks):
    """Cameras of the views that give only an outline, fitted to the finished landmarks."""
    views = Views(evidence)
    names = [name for name, view in evidence["views"].items() if view["kind"] == "outline"]
    return {name: [round(float(a), 5) for a in [*views.settled(evidence["held_out"][name], landmarks)[0], 0, 0]] for name in names}


def solve(folder, height, hub):
    """Solve a car's evidence.json and rewrite its landmarks.json."""
    folder = Path(folder)
    evidence = json.loads((folder / "evidence.json").read_text(encoding="utf-8"))
    problem = Problem(evidence, height, hub)
    result = problem.solve()
    # A perturbed start shows whether the answer depends on the first guess.
    nudge = np.random.default_rng(5).normal(0, 0.5, problem.guess.size)
    other = problem.solve(problem.start + np.r_[np.zeros(problem.first), nudge])
    shift = 100 * np.abs(result.x - other.x)[problem.first :].max()
    print(f"cost {result.cost:.1f}, perturbed start {other.cost:.1f}, largest landmark difference {shift:.2f} mm")
    record, error, lines = summary(problem, result)
    record["cameras"] |= outline_cameras(evidence, record)
    report(problem, record, error, lines)
    for name, p in record["points"].items():
        print("%-16s %6.0f %6.0f %6.0f  sd %3.0f %3.0f %3.0f  %s" % (name, *p["at"], *p["sd"], " ".join(p["views"])))
    text = json.dumps(record, separators=(",", ":")).replace('},"', '},\n"').replace(',"cameras"', ',\n"cameras"')
    target = folder / "landmarks.json"
    target.with_suffix(".tmp").write_text(text + "\n", encoding="utf-8")
    target.with_suffix(".tmp").replace(target)
    return record
