"""Targeted triangle crossings in the decoded visual study. No clearance or fit inference.

Test only transverse crossings through both face interiors. Coplanar contact,
touching at an edge, containment and overlaps inside other assemblies are out of scope.
"""

import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh

from ..shape import normals
from .source_check import decode

EPS = 1e-7  # Numerical boundary exclusion in model mm. This is not a fit tolerance.


def dot(a, b):
    return np.einsum("ij,ij->i", a, b)


def normal(t):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return n / np.linalg.norm(n, axis=1)[:, None]


def section(t, d, axis):
    """Project the two intersections with the cutting plane onto the common line."""
    side = d > 0
    # The lone vertex on one side forms both crossing edges.
    i = np.argmax(side == (np.sum(side, axis=1) == 1)[:, None], axis=1)
    row = np.arange(len(t))
    base = t[row, i]
    height = d[row, i]
    along = dot(base, axis)

    def endpoint(j):
        return along + dot(t[row, j] - base, axis) * height / (height - d[row, j])

    x, y = endpoint((i + 1) % 3), endpoint((i + 2) % 3)
    return np.minimum(x, y), np.maximum(x, y)


def crossings(a, b):
    na, nb = normal(a), normal(b)
    da = np.einsum("ijk,ik->ij", a - b[:, :1], nb)
    db = np.einsum("ijk,ik->ij", b - a[:, :1], na)
    idx = np.flatnonzero((da.min(1) < -EPS) & (da.max(1) > EPS) & (db.min(1) < -EPS) & (db.max(1) > EPS))
    if not len(idx):
        return idx
    axis = np.cross(na[idx], nb[idx])
    axis /= np.linalg.norm(axis, axis=1)[:, None]
    lo, hi = section(a[idx], da[idx], axis)
    other, end = section(b[idx], db[idx], axis)
    return idx[np.minimum(hi, end) - np.maximum(lo, other) > EPS]


def scan(a, b=None, share=None):
    """Use a 2D interval tree and remaining-axis bounds before the 3D predicate."""
    self_check = b is None
    b = a if self_check else b
    lo, hi = a.min(1), a.max(1)
    low, high = b.min(1), b.max(1)
    keep = ((high >= lo.min(0)) & (low <= hi.max(0))).all(1)
    ids = np.flatnonzero(keep)
    if not len(ids):
        return
    # Prefer a projection in which the candidate boxes are small.
    span = np.maximum(1, high[ids].max(0) - low[ids].min(0))
    x, y, z = np.argsort(((high[ids] - low[ids]) / span).mean(0))

    def boxes(start, end):
        return sh.box(start[:, x], start[:, y], end[:, x], end[:, y])

    tree = sh.STRtree(boxes(low[ids], high[ids]))
    for start in range(0, len(a), 256):
        i, j = tree.query(boxes(lo[start : start + 256], hi[start : start + 256]))
        i += start
        j = ids[j]
        mask = (lo[i, z] <= high[j, z]) & (hi[i, z] >= low[j, z])
        if self_check:
            mask &= i < j
        i, j = i[mask], j[mask]
        if share is not None:
            separate = ~(share[i, :, None] == share[j, None, :]).any((1, 2))
            i, j = i[separate], j[separate]
        for k in range(0, len(i), 8192):
            hits = crossings(a[i[k : k + 8192]], b[j[k : k + 8192]]) + k
            if len(hits):
                yield i[hits], j[hits]


def surfaces(folder):
    layers = defaultdict(list)
    table = json.loads((folder / "gp97.json").read_bytes())
    with gzip.open(folder / "gp97.gz", "rb") as g, gzip.open(folder / "gp97Normals.gz", "rb") as n:
        for row in table["entries"]:
            p, _, t, _ = decode(g, n, row)
            key = row["group"].split("|")[2]
            layers[key].append((row["mat"], p, t))
    return layers


def observations(folder):
    layers = surfaces(folder)

    def trace(part, mat=None, threshold=0):
        return np.concatenate(
            [p[t] for m, p, t in layers[part] if (not mat or mat == m) and len(t) >= threshold]
        )

    report = {}

    def inspect(label, a, b=None, share=None, relief=False):
        pairs = list(scan(a, b, share))
        info = {"pairs": sum(len(i) for i, _ in pairs)}
        if pairs:
            tri = a[np.concatenate([i for i, _ in pairs])]
            info["boundsA"] = [tri.min((0, 1)).round(2).tolist(), tri.max((0, 1)).round(2).tolist()]
            if relief:
                # The base intentionally sinks 0.1-0.2 mm into the skin. Only
                # the side walls, perpendicular to the panel normal, may pierce it.
                info["maxNormalAlignment"] = float(np.abs(dot(normal(tri), normals(tri.mean(1)))).max())
                info["role"] = "Relief edge at panel"
        if relief and info.get("maxNormalAlignment", 1) >= 0.05:
            raise ValueError(f"Review missing relief contact or crossed faces at {label}: {info}")
        if not relief and pairs:
            raise ValueError(f"Review new triangle crossings at {label}: {info}")
        report[label] = info

    for side in "LR":
        pod = "mirror." + side
        ((_, p, t),) = [m for m in layers[pod] if m[0] == "paint" and len(m[2]) > 10000]
        inspect(pod + " housing", p[t], share=t)
        for mat in ("mirrorGlass", "trim"):
            inspect(pod + " " + mat, trace(pod, mat), p[t])
        for axle in ["front", "rear"]:
            key = "wheels." + axle + "."
            disc = trace(key + "brakes." + side)
            caliper = trace(key + "caliper." + side)
            caps = trace(key + "covers." + side)
            for mat in ("alloy", "gloss"):
                wheel = trace(key + "wheel." + side, mat)
                inspect(key + side + " " + mat + " - caliper", caliper, wheel)
                inspect(key + side + " " + mat + " - rotor", disc, wheel)
                inspect(key + side + " " + mat + " - covers", caps, wheel)
            inspect(key + side + " rotor - covers", caps, disc)
            inspect(key + side + " caliper - covers", caps, caliper)
            inspect(key + side + " brake", caliper, disc)
        for version in ("manual", "service"):
            wiper = "wiper." + version + "." + side
            for mat in ("trim", "rubber"):
                inspect(wiper + " " + mat, trace(wiper, mat), trace("windshield"))
        joint = "roofJoint." + side
        for glass in ("windshield", "backlight"):
            inspect(joint + " " + glass, trace(joint), trace(glass))
        inspect(
            "door emblem " + side,
            trace("doorEmblem." + side),
            trace("doorFront." + side, "paint"),
            relief=True,
        )
    for lamp in ("heater", "highStop"):
        inspect(lamp + " backlight", trace(lamp), trace("backlight"))
    inspect("highStop heater", trace("highStop"), trace("heater"))
    inspect("insideMirror windshield", trace("insideMirror"), trace("windshield"))
    for badge, base in [
        ("noseEmblem", "fasciaFront"),
        ("frontScript", "fasciaFront"),
        ("deckScript", "decklid"),
        ("valanceScript", "valance"),
    ]:
        inspect(badge, trace(badge), trace(base), relief=True)
    return report


def example():
    a = np.array([[[0, 0, 0], [3, 0, 0], [0, 3, 0]]], float)
    b = np.array([[[1, 1.5, -1], [1.5, 1, 1], [0.5, 0, 0]]])
    cases = [b, b + np.array([1.9, 1.8, 0]), a, b + np.array([0, 0, 1])]
    assert crossings(np.repeat(a, 4, axis=0), np.concatenate(cases)).tolist() == [0]
    assert len(list(scan(a, b))) == 1 and not list(scan(a))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--report", type=Path)
    options = cli.parse_args()
    example()
    results = observations(options.folder)
    for key, value in results.items():
        if value["pairs"]:
            print(key, value)
    print(
        len(results),
        "targeted comparisons.",
        sum(row["pairs"] > 0 for row in results.values()),
        "with transverse crossings.",
    )
    if options.report:
        with options.report.open("x", encoding="utf-8") as f:
            table = json.loads((options.folder / "gp97.json").read_bytes())
            json.dump(
                dict(
                    revision=table["revision"],
                    tableSha256=table["tableSha256"],
                    scope=__doc__,
                    epsilon_mm=EPS,
                    comparisons=results,
                ),
                f,
                indent=2,
            )
            f.write("\n")
