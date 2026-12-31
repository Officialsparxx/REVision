"""Camera registration and pixel checks on actual assembled surface vertices.

Purely numerical. These tests read no third-party image or personal metadata.
The front and rear rim centers are estimated from their centers of decoration.
The outer lip extents help bound perspective, but cannot calibrate a camera.
"""

import json

import numpy as np
from scipy.optimize import least_squares

from .applications import APPLICATIONS, CAP, HERE, TF, TR, WB
from .master import active


def extent(p):
    return np.r_[p.min(axis=0), p.max(axis=0)]


def projection(camera, size, side, focal):
    """Axis convention as modeled. Roll, yaw, pitch in degrees. Focal in px."""
    scale, offx, offy, a, b, c = camera
    yaw, pitch, roll = np.deg2rad([a, b, c])
    s = 1 if side == "L" else -1
    xref = (TF + TR) / 4 + CAP

    def project(p):
        x, y, z = p.T
        u = s * (y - WB / 2)
        n = s * x - xref
        h = np.cos(yaw) * u - np.sin(yaw) * n
        d = np.sin(yaw) * u + np.cos(yaw) * n
        v = np.cos(pitch) * z - np.sin(pitch) * d
        depth = np.cos(pitch) * d + np.sin(pitch) * z
        k = 1 / (1 - depth * scale / focal)
        dx = scale * (np.cos(roll) * h + np.sin(roll) * v) + offx
        dy = scale * (np.sin(roll) * h - np.cos(roll) * v) + offy
        return np.column_stack((dx * k + size[0] / 2, dy * k + size[1] / 2))

    return project


def register(image, app, points, focal):
    side = image["side"]
    w, h = image["size"]
    sign = 1 if side == "L" else -1
    front, rear = np.array([image["front"], image["rear"]])
    jigs = []
    for axis, track, y, obs in (("front", TF, 0, front), ("rear", TR, WB, rear)):
        center = np.array([[sign * (track / 2 + CAP), y, 0.0]])
        design = "tenSpoke" if app.wheel in ("Q48", "PZJ") else app.wheel
        lip = points[axis + "." + design + ".lip." + side]
        jigs.append((center, lip, obs))

    def error(k):
        proj = projection(k, (w, h), side, focal)
        diffs = []
        for center, lip, obs in jigs:
            diffs.extend((proj(center)[0] - obs[:2]) * 2)
            diffs.extend(extent(proj(lip)) - obs[2:])
        # Rough eye line, estimated from the background. Focal length and
        # tilt trade off against each other in broadside photographs.
        horizon = h / 2 - focal * np.tan(np.deg2rad(k[4]))
        diffs.extend([k[3] / 5, (horizon - image["horizon"]) / (0.018 * h), k[5] / 3])
        return diffs

    initial = np.r_[
        np.linalg.norm(front[:2] - rear[:2]) / WB,
        0.5 * (front[:2] + rear[:2] - [w, h]),
        0,
        image.get("tilt", 9),
        0,
    ]
    solution = least_squares(error, initial, bounds=([0.01, -w, -h, -22, -2, -8], [2.0, w, h, 22, 25, 8]))
    if not solution.success:
        raise ValueError("Inspect the photo anchors")
    return projection(solution.x, (w, h), side, focal), solution.x, solution.fun[:12]


def compare(image, app, points, focal):
    proj, camera, anchor = register(image, app, points, focal)
    sign = 1 if image["side"] == "L" else -1
    suffix = "." + image["side"]

    def part(key):
        return proj(points[key + suffix])

    def end(p, first=True):
        return p[(p[:, 0] * sign * (1 if first else -1)).argmin()]

    def high(p):
        return p[p[:, 1].argmin()]

    def pull(door):
        label = "pull." + door + "."
        e = extent(np.vstack((part(label + "grip"), part(label + "cap"))))
        return (e[:2] + e[2:]) / 2

    glass = part("window.satin")
    roof = np.vstack([proj(p) for k, p in points.items() if k.startswith("roof.")])
    actual = {
        "roof": high(roof),
        "fin": high(proj(points["fin.shell"])),
        "glassFront": end(glass),
        "glassRear": end(glass, False),
        "glassHigh": high(glass),
        "lampRear": end(part("lamp.gasket"), False),
        "lampFront": end(part("outboard.gasket")),
        "pullFront": pull("front"),
        "pullRear": pull("rear"),
        "doorTop": high(part("window.doorGap")),
        "archFront": high(part("front.arch")),
        "archRear": high(part("rear.arch")),
        "nose": end(proj(points["nose.skin.L"] if sign > 0 else points["nose.skin.R"])),
        "tail": end(part("tail.skin"), False),
    }
    if sign < 0:
        actual["fuel"] = part("fuel.reveal").mean(axis=0)
    errors = {}
    for name, observed in image["points"].items():
        errors[name] = [
            None if v is None else round(float(g - v), 2) for g, v in zip(actual[name], observed, strict=True)
        ]
    return dict(
        focalPx=focal,
        camera=camera.round(4).tolist(),
        errorsPx=errors,
        worstRimPx=round(float(abs(anchor.reshape((2, -1))[:, 2:]).max()), 2),
    )


def analyze(rows):
    views = json.loads((HERE / "photo-checks.json").read_text(encoding="utf-8"))
    output = []
    for img in views["images"]:
        app = next(a for a in APPLICATIONS if a.code == img["code"])
        points = {}
        for r, p, _ in rows:
            if active(r, app):
                points.setdefault(r["part"], []).append(p)
        points = {k: (p[0] if len(p) == 1 else np.vstack(p)) for k, p in points.items()}
        checks = [compare(img, app, points, f) for f in img["focalPx"]]
        output.append(
            dict(
                source=img["source"],
                locator=img["locator"],
                side=img["side"],
                code=app.code,
                hypotheses=checks,
            )
        )
    return output
