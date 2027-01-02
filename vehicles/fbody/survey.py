"""Compare hand-read Z28 landmarks across pinhole views without shipping photographs.

This is a shape study. Priors stabilize depth, especially at the ends. They are
neither part tolerances nor evidence that a camera was actually calibrated.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix

from vehicles.common.cameras import Views, aimed

from .design import D, HERE, read

# log focal length, rotation, eye in metres and optical center in 100 px
N_CAMERA = 9


def landmarks(data):
    """Keep scale and a horizontal axle line fixed even if a seed is edited."""
    initial = data["initial_mm"]
    means = {key: row[:3] for key, row in initial.items()}
    widths = {key: row[3:] or [65, 105, 80] for key, row in initial.items()}
    for suffix, y in (("F", 0), ("R", D["wheelbase"])):
        for head in ("cap", "rimTop", "rimBottom"):
            key = head + suffix
            means[key][1] = y
            widths[key][1] = 0
            if head == "cap":
                means[key][2] = widths[key][2] = 0
    means["roof"][2] = D["height"] - D["hubHeight"]
    means["nose"][1] = -D["frontOverhang"]
    means["tail"][1] = D["wheelbase"] + D["rearOverhang"]
    return list(initial), np.array(list(means.values()), float), np.array(list(widths.values()), float)


class View:
    """A near side and optional far side, referenced to a common set of landmarks."""

    def __init__(self, row, names, registration):
        self.row = row
        if row["side"] not in (-1, 1):
            raise ValueError("Expected a left or right camera")
        self.center = np.asarray(row["size"]) / 2
        self.ids = list(row["points"])
        self.point = np.array([names.index(k.removeprefix("-")) for k in self.ids])
        self.sign = np.array([[row["side"] * (-1 if k.startswith("-") else 1), 1, 1] for k in self.ids])
        self.pixels = np.array([p[:2] for p in row["points"].values()], float)
        self.scale = 1.5 * np.array([p[2] if len(p) > 2 else 1 for p in row["points"].values()])
        if not np.all((self.pixels >= 0) & (self.pixels < 2 * self.center)) or np.any(self.scale <= 0):
            raise ValueError("Invalid photo readings")
        self.register = np.array([k.removeprefix("-") in registration for k in self.ids])
        self.start = aimed(row["eye"], row["aim"], row["focal"])[:N_CAMERA]

    def miss(self, camera, positions):
        absolute = positions[self.point] * self.sign
        return Views.placed(camera, absolute) + self.center - self.pixels

    def residual(self, camera, positions, register=False):
        err = self.miss(camera, positions) / self.scale[:, None]
        # Allow a crop. The focal length starts from the rough framing and wheel size.
        prior = np.r_[(camera[0] - self.start[0]) / 0.5, camera[7:9] / 0.20]
        return np.r_[(err[self.register] if register else err).ravel(), prior]

    def register_only(self, positions, *, all_points=False):
        """Refit the camera without moving landmarks. Use all readings only for training."""
        if not all_points and (self.register.sum() < 6 or self.register.all()):
            raise ValueError("Separate registration and comparison readings are required")
        solved = least_squares(
            self.residual, self.start, args=(positions, not all_points), x_scale="jac", loss="soft_l1",
            max_nfev=500,
        )
        if not solved.success or not np.all(np.isfinite(solved.x)):
            raise ValueError(f"Camera solution failed for {self.row['url']}. {solved.message}")
        return solved.x

    def report(self, camera, positions, held_out):
        raw = self.miss(camera, positions)
        use = ~self.register if held_out else np.ones(len(raw), bool)
        error = np.linalg.norm(raw[use], axis=1)
        return dict(
            source=self.row["source"],
            status="camera only" if held_out else "fitted",
            registration=[k for k, r in zip(self.ids, self.register, strict=True) if r] if held_out else [],
            count=len(error),
            median_px=round(float(np.median(error)), 2),
            p90_px=round(float(np.percentile(error, 90)), 2),
            camera=camera.tolist(),
            residual_px={k: r.tolist() for k, r in zip(self.ids, raw.round(2), strict=True)},
        )


class Survey:
    def __init__(self, data):
        self.names, self.mean, self.width = landmarks(data)
        self.rows = {}
        self.checks = {}
        if set(data["fitSources"]) & set(data["checkSources"]):
            raise ValueError("A source cannot be fitted and held out")
        for name, row in data["views"].items():
            photo = View(row, self.names, data["registration"])
            if row["source"] in data["fitSources"]:
                self.rows[name] = photo
            elif row["source"] in data["checkSources"]:
                self.checks[name] = photo
            else:
                raise ValueError(f"No evidence role for {name}")
        self.counts = np.bincount(np.concatenate([v.point for v in self.rows.values()]), minlength=len(self.names))
        self.free = (self.width > 0) & (self.counts[:, None] > 0)
        self.first = len(self.rows) * N_CAMERA
        self.start = np.concatenate([*(v.start for v in self.rows.values()), np.zeros(self.free.sum())])

    def unpack(self, state):
        xyz = self.mean.copy()
        xyz[self.free] += self.width[self.free] * state[self.first:]
        return state[:self.first].reshape(-1, N_CAMERA), xyz

    def residual(self, state):
        cameras, xyz = self.unpack(state)
        errors = [view.residual(c, xyz) for view, c in zip(self.rows.values(), cameras, strict=True)]
        return np.concatenate([*errors, state[self.first:]])

    def pattern(self):
        """A reading depends on only one camera and the free coordinates of its point."""
        shape = (len(self.residual(self.start)), len(self.start))
        matrix = lil_matrix(shape, dtype=np.int8)
        places = np.full(self.mean.shape, -1, int)
        places[self.free] = np.arange(self.first, shape[1])
        start = 0
        for i, view in enumerate(self.rows.values()):
            stop = start + len(view.point) * 2 + 3
            matrix[start:stop, i * N_CAMERA:(i + 1) * N_CAMERA] = 1
            for j, point in enumerate(view.point):
                for col in places[point]:
                    if col >= 0:
                        matrix[start + j * 2:start + j * 2 + 2, col] = 1
            start = stop
        for i in range(self.free.sum()):
            matrix[start + i, self.first + i] = 1
        return matrix.tocsr()

    def solve(self):
        initial = self.start.copy()
        # Start the joint fit with cameras registered to the provisional shape.
        # This uses only the training set, avoiding gross perspective errors in
        # the robust loss at the first step.
        for i, view in enumerate(self.rows.values()):
            initial[i * N_CAMERA:(i + 1) * N_CAMERA] = view.register_only(self.mean, all_points=True)
        result = least_squares(
            self.residual, initial, jac_sparsity=self.pattern(), x_scale="jac", loss="soft_l1",
            f_scale=1.5, ftol=1e-6, xtol=1e-7, max_nfev=300,
        )
        if not result.success:
            raise ValueError(result.message)
        cameras, xyz = self.unpack(result.x)
        if not np.isfinite(xyz).all() or np.any(xyz[:, 0] < 0):
            raise ValueError("Invalid side or nonfinite point in survey")
        photos = {k: self.rows[k].report(c, xyz, False) for k, c in zip(self.rows, cameras, strict=True)}
        for k, view in self.checks.items():
            photos[k] = view.report(view.register_only(xyz), xyz, True)
        return dict(
            note="Estimated positions, rounded to mm for inspection only. Pixel errors are not physical uncertainty.",
            method="Signed pixel error = projection minus reading. Registration points excluded from check scores.",
            readings={k: int(n) for k, n in zip(self.names, self.counts, strict=True)},
            seed_only=[k for k, n in zip(self.names, self.counts, strict=True) if not n],
            estimated_mm={k: a.tolist() for k, a, n in
                          zip(self.names, xyz.round().astype(int), self.counts, strict=True) if n},
            views=photos,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New local report file")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a fresh report")
    report = Survey(read(HERE / "photos.json")).solve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf8") as file:
        json.dump(report, file, indent=2)
        file.write("\n")
    for name, row in report["views"].items():
        print(name, row["status"], row["count"], "median", row["median_px"], "p90", row["p90_px"], "px")


if __name__ == "__main__":
    main()
