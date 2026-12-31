"""Audit section coverage, number of displayed faces and every saved intersection."""

import argparse
import base64
import gzip
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import numpy as np

from ..review.source_check import require
from .cuts import RECORD, frame, inputs, surfaces
from .source import digest, report


def expected(points, faces, ids, at, corner):
    """Cut by isolating the lone vertex on one side of the plane.

    This construction is independent of the section writer's edge traversal.
    Check both endpoint orders because screen directions can be reversed.
    """
    side = points[:, 1] > at
    n = side[faces].sum(1)
    wh = np.flatnonzero((n == 1) | (n == 2))
    tri = faces[wh]
    odd = np.argmax(side[tri] == (n[wh] == 1)[:, None], axis=1)
    anchor = points[tri[np.arange(len(tri)), odd]]
    ends = points[tri[np.arange(len(tri))[:, None], (odd[:, None] + [1, 2]) % 3]]
    v = ends - anchor[:, None, :]
    along = (at - anchor[:, 1, None]) / v[:, :, 1]
    require(np.all((along >= 0) & (along <= 1)), "Outside face")
    q = anchor[:, None, :] + v * along[:, :, None]
    q[ends[:, :, 1] == at] = ends[ends[:, :, 1] == at]
    line = q[:, :, [0, 2]]
    mask = anchor[:, 1] != at
    if corner:
        mask &= (line[:, :, 0] >= -520).any(1) & (line[:, :, 0] <= 245).any(1) & (line[:, :, 1] <= 615).any(1)
    return line[mask], ids[wh[mask]]


def read(chart, table):
    checks = defaultdict(dict)
    keys = set()
    total = 0
    for j, s in enumerate(chart["sections"]):
        data = gzip.decompress(base64.b64decode(s["data"], validate=True))
        require(sha256(data).hexdigest() == s["digest"], "Section data changed")
        points = np.frombuffer(data, RECORD)
        require(np.isfinite(points["edge"]).all() and len(points) == s["count"], "Bad segment data")
        end = 0
        # The JSON names map each group to contiguous (row, offset, length) ranges.
        for key, segments in s["traces"].items():
            keys.add(key)
            for i, start, count in segments:
                entry = table["entries"][i]
                require(start == end and count > 0 and i not in checks[j], "Overlapping range")
                require(entry["group"] == "gp97|body|" + key, "Wrong part")
                checks[j][i] = points[start : start + count]
                end += count
        require(end == len(points), "Missing segments")
        total += end
    require(keys == set(table["partBounds"]), "Missing parts")
    return checks, total


def check(source, file):
    table, proof = inputs(source)
    chart = json.loads(file.read_bytes())
    sections = chart["sections"]
    require(chart["schema"] == 1 and chart["tableSha256"] == table["tableSha256"], "Stale study")
    checks, total = read(chart, table)
    planes = defaultdict(list)
    for j, cut in enumerate(sections):
        code = cut["axis"]
        origin, axes = frame(code)
        require(abs(abs(np.linalg.det(axes)) - 1) < 1e-14, "Bad basis")
        require(np.array_equal(cut["right"], axes[0]) and np.array_equal(cut["up"], axes[2]), "Axis mismatch")
        require(np.array_equal(cut["origin"], origin + axes[1] * cut["distance"]), "Wrong offset")
        planes[code].append((j, cut["distance"]))
    peak = 0.0
    for i, key, p, t, ids in surfaces(source, table, proof):
        for code, stations in planes.items():
            origin, axes = frame(code)
            xyz = (p - origin) @ axes.T
            lo, hi = xyz[:, 1].min(), xyz[:, 1].max()
            for j, dist in stations:
                if not lo <= dist < hi:
                    continue
                data = checks[j].pop(i, None)
                line, indices = expected(xyz, t, ids, dist, code in ("L", "R"))
                if data is None:
                    require(not len(indices), f"Missing {code} {dist} {i} {key}")
                    continue
                require(np.array_equal(indices, data["triangle"]), f"Missing faces {code} {dist} {i} {key}")
                same = abs(line - data["edge"]).max((1, 2))
                rev = abs(line[:, ::-1] - data["edge"]).max((1, 2))
                peak = max(peak, float(np.minimum(same, rev).max()))
    require(peak < 1e-8 and not any(checks.values()), "Unexpected segment endpoints")
    return dict(
        tableSha256=table["tableSha256"],
        fileSha256=digest(file),
        sections=len(sections),
        parts=len(table["partBounds"]),
        segments=total,
        maxEndpointAxisErrorMM=peak,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("chart", type=Path)
    cli.add_argument("results", type=Path)
    args = cli.parse_args()
    results = check(args.source, args.chart)
    report(args.results, results)
    print(results)
