"""Measure radial gaps from actual triangle edges of the four tapered seats.

Use sections at five interior stations. First intersections from the measured
stud axis give the male surface and inner ear surface respectively. The test
does not evaluate threads, contact pressure or clearance of real components.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from ..mesh import unit
from .audit import read_groups
from .cuts import intersect, split
from .source import digest, report, require


def profile(parts, name, vertices, hand):
    matches = [
        p.mesh
        for p in parts
        if p.label == name and len(p.mesh.p) == vertices and p.mesh.p[:, 0].mean() * hand > 0
    ]
    require(len(matches) == 1, "Unexpected joint surface " + name)
    return matches[0]


def radial(section, rays):
    # Intersect the line t*ray with a + u*(b-a) analytically. Adjacent
    # edges can agree at a vertex. Keep the nearest positive crossing.
    a, b = section.transpose(1, 0, 2)
    dx, dy = (b - a).T
    x, y = rays.T[:, :, None]
    det = x * dy - y * dx
    valid = abs(det) > 1e-12
    safe = np.where(valid, det, 1)
    t = (a[:, 0] * dy - a[:, 1] * dx) / safe
    u = (a[:, 0] * y - a[:, 1] * x) / safe
    selected = valid & (t > 0) & (u >= -1e-9) & (u <= 1 + 1e-9)
    require(selected.any(axis=1).all(), "Missing perimeter")
    return np.where(selected, t, np.inf).min(axis=1)


def survey(stud, seat, fit):
    origin, tip = np.asarray(fit["studMM"])
    along = unit(tip - origin)
    v = stud.p[0] - origin
    right = unit(v - (v @ along) * along)
    basis = np.stack([right, along, np.cross(along, right)], axis=1)
    limits = np.sort((np.asarray(fit["boreMM"]) - origin) @ along)
    theta = np.radians(np.arange(360))
    rays = np.column_stack([np.cos(theta), np.sin(theta)])
    results = []
    for station in np.linspace(*limits, 7)[1:-1]:
        a, b = [radial(intersect((m.p - origin) @ basis, split(m.t), station)[0], rays) for m in (stud, seat)]
        residual = b - a
        nominal = fit["cone"]["diametersMM"][0] / 2 - station / 12
        require(abs(a.max() - nominal) < 1e-7 and abs(b.max() - nominal) < 1e-7, "Seat radius differs")
        peak = nominal * (1 - np.cos(np.pi / 36))
        require(
            abs(residual.min()) < 1e-7 and abs(residual.max() - peak) < 1e-7, "Unexplained radial difference"
        )
        results.append(
            dict(
                fromLargeEndMM=float(station),
                nominalRadiusMM=float(nominal),
                rays=len(theta),
                minMM=float(residual.min()),
                maxMM=float(residual.max()),
                predictedMM=float(peak),
            )
        )
    return results


def check(source, pins, output):
    data = json.loads(pins.read_bytes())
    require(not data["baseline"] and data["manifestSha256"] == digest(source), "Check corrected pins")
    panels = read_groups(
        source, ["suspension"], {"rack", "control.L", "control.R", "knuckle.front.L", "knuckle.front.R"}
    )
    tests = {}
    for hand, side in ((1, "L"), (-1, "R")):
        corner = data["corners"][side]
        knuckle = panels["knuckle.front." + side]
        for joint, host, face, n in (
            ("ball", "control." + side, "Ball stud bore", 144),
            ("tie", "rack", "Tie stud bore", 432),
        ):
            pin = profile(panels[host], "Joint stem", 72, hand)
            bore = profile(knuckle, face, n, hand)
            tests[joint + "." + side] = survey(pin, bore, corner[joint])
    rows = [r for items in tests.values() for r in items]
    result = dict(
        suspension=data["suspension"],
        cuts=tests,
        radialComparisons=sum(r["rays"] for r in rows),
        minimumMM=min(r["minMM"] for r in rows),
        maximumMM=max(r["maxMM"] for r in rows),
        maxPredictionErrorMM=max(abs(r["maxMM"] - r["predictedMM"]) for r in rows),
    )
    print({k: v for k, v in result.items() if k != "cuts"})
    report(output, result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "pins", "output"):
        cli.add_argument(key, type=Path)
    check(**vars(cli.parse_args()))
