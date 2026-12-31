"""Test whether a vertical front-window correction survives camera uncertainty.

Rim-only fits on installed wheel vertices. Preserve the historical comparisons.
Every trial projects the two window revisions with exactly the same camera.
The spread is a sensitivity check, never a statistical confidence interval.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from ..review.source_check import require
from . import archive, audit, pose
from .clearance import merged
from .source import PARENT, collect, digest, read, report

WHEELS = ["wheels." + key + ".wheel.L" for key in ("front", "rear")]
PANE = "glass.front.L"


def measured_wheels(data):
    ends = []
    rings = []
    for i, name in enumerate(WHEELS):
        p = np.vstack([bit.mesh.p for bit in data[name] if bit.finish == "alloy"])
        local = (p - pose.origin(i, 1)) @ pose.rotation(i, 1)
        radius = np.linalg.norm(local[:, 1:], axis=1)
        tip = p[radius < 0.15]
        require(len(tip) >= 48, "Check tip")
        center = 0.5 * (tip.min(axis=0) + tip.max(axis=0))
        require(np.max(abs(np.linalg.norm(tip - center, axis=1) - 0.1)) < 1e-8, "Tip radius")
        ends.append(center)
        lip = p[(abs(radius - 218) < 1e-6) & (abs(local[:, 0] - 85.55) < 1e-6)]
        require(len(lip) == 145, "Wheel lip")
        rings.append(lip)
    return np.stack(ends), np.stack(rings)


def fit(config, ends, rings, depth_factor, shift):
    hubs, principal = np.asarray(config["hubs"]), np.asarray(config["principal"])
    targets = np.asarray(config["rims"]) + shift
    start = config["start"]
    depth = start[3] * depth_factor
    guess = [*start[:3], depth, targets[1] / 436]

    # Principal point at the image center. Front cap on its given ray.
    def camera(p):
        yaw, pitch, roll = np.radians(p[:3])
        h = np.array([np.sin(yaw), np.cos(yaw), 0])
        f = np.array([-np.cos(yaw) * np.cos(pitch), np.sin(yaw) * np.cos(pitch), -np.sin(pitch)])
        v = np.cross(h, f)
        uv = np.c_[h * np.cos(roll) - v * np.sin(roll), -h * np.sin(roll) - v * np.cos(roll)]

        def project(world):
            q = world - ends[0]
            return principal + ((q @ uv) * p[4] + hubs[0] - principal) / (1 + (q @ f) / p[3])[..., None]

        return project

    def cost(p):
        project = camera(p)
        sizes = np.ptp(project(rings), axis=1).ravel()
        return np.r_[
            project(ends)[1] - hubs[1],
            (sizes - targets) / 2,
            p[2] / 0.6,
            (p[1] - start[1]) / 4,
            np.log(p[3] / depth) / 0.65,
        ]

    result = least_squares(
        cost, guess, x_scale="jac", bounds=([-30, -15, -3, 4500, 0.1], [80, 15, 3, 80000, 0.5])
    )
    require(result.success, "No solution")
    project = camera(result.x)
    return project, dict(
        parameters=result.x.tolist(),
        rearErrorPx=(project(ends)[1] - hubs[1]).tolist(),
        rimErrorPx=(np.ptp(project(rings), axis=1).ravel() - targets).tolist(),
    )


def compare(mesh, project, observations):
    obs = np.asarray(observations)
    values = list(archive.limits(mesh, project, obs[:, 0]))
    require(None not in values, "Unmatched window station")
    residual = np.asarray(values) - obs[:, 1:]
    return dict(
        meanAbs=float(abs(residual).mean()),
        bias=residual.mean(axis=0).tolist(),
        openingError=float(np.diff(residual, axis=1).mean()),
        openingAbs=float(abs(np.diff(residual, axis=1)).mean()),
        midHeightError=float(residual.mean()),
        residuals=residual.tolist(),
    )


def cases():
    yield "central", 1, np.zeros(4)
    for factor in (0.6, 1.6):
        yield "depth" + str(factor), factor, np.zeros(4)
    for i, name in enumerate(("frontW", "frontH", "rearW", "rearH")):
        for step in (1, -1):
            shift = np.zeros(4)
            shift[i] = step
            yield f"{name}{step:+d}", 1, shift


def check(base, body, proof, output):
    package = json.loads(proof.read_bytes())
    spec = package["sources"]["body"]
    require(package["parent"] == PARENT and spec == digest(body / "index.json"), "Use the installed body")
    installed = audit.open_stage(body, {*WHEELS, PANE})
    old = collect(list(read(base / "GTP-1997-native", {PANE})), PANE, ("solar",))
    new = merged(bit.mesh for bit in installed[PANE] if bit.finish == "solar")
    ends, rings = measured_wheels(installed)
    historical = json.loads((base / "Inspection.json").read_bytes())
    require(historical["extents"]["tableSha256"] == PARENT, "Check photo readings")
    profile = historical["photo"]["profile"]
    ref = profile["reference"]
    front = next(row for row in profile["glass"] if row["pane"] == "front")
    book = dict(
        hubs=ref["points"],
        rims=ref["rimDiameters"],
        start=[29.25, 0.25, 0, 19700],
        principal=[830, 496],
        panes={"front": [[row[k] for k in ("x", "photoTop", "photoBase")] for row in front["rows"]]},
    )
    views = {"book": book}
    for name in ("111", "112"):
        views[name] = dict(archive.VIEWS[name], principal=[540, 360])
    result = dict(
        tableSha256=package["tableSha256"],
        body=spec,
        leftAnchorsMM=ends.tolist(),
        status="Pixel sensitivity. The two side openings share the same installed wheel camera in each trial.",
        views={},
    )
    for name, data in views.items():
        marks = data["panes"]["front"]
        trials = {}
        for label, factor, shift in cases():
            project, info = fit(data, ends, rings, factor, shift)
            trials[label] = dict(
                **info, previous=compare(old, project, marks), revised=compare(new, project, marks)
            )
        result["views"][name] = dict(front=marks, readings=len(marks), trials=trials)
        print(name, len(marks), "verticals", len(trials), "camera assumptions")
        for label in ("previous", "revised"):
            print(
                label,
                *(
                    f"{k} {trials['central'][label][k]:+.2f} [{min(t[label][k] for t in trials.values()):+.2f},"
                    f"{max(t[label][k] for t in trials.values()):+.2f}]"
                    for k in ("midHeightError", "openingError", "meanAbs")
                ),
            )
    report(output, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("review", "body", "proof", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    check(args.review, args.body, args.proof, args.output)
