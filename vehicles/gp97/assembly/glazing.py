"""Glass, roof and beltline measurements from installed triangles.

The fixed panes have a ceramic border and clear surface in separate batches.
Cancel internal edges across material, mirroring and section boundaries
before measuring. Rounded coordinates are keys only. Distances use doubles.
"""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from ..datums import CVS
from ..mesh import rim
from ..review import plan
from ..review.measure import centerline, crossings, projected_hood, tallest_pane
from ..review.source_check import require
from .source import PARENT, collect, read, report

SIDES = ("front", "rear", "quarter")
FIXED = ("windshield", "backlight")
NAMES = {
    *FIXED,
    "hood",
    "fasciaFront",
    "fasciaRear",
    "decklid",
    "quarterRoof",
    "rocker.L",
    "roofJoint.L",
    "roofJoint.R",
    *("glass." + name + ".L" for name in SIDES),
}
# KAR21001-09, tables 7 and 10 (2001 SE sedan). Segment lengths in mm.
# The printed total is a sum, not another statistically independent point.
SE = dict(header=1244, base=1563, side=808, total=4423, angle=25)


def outline(mesh):
    """Trace one continuous edge including both halves of the center seam."""
    edges = rim(mesh)
    points = np.unique(edges)
    keys = dict(zip(map(int, points), map(tuple, np.round(mesh.p[points], 6))))
    seen = {}
    for i, j in edges:
        a, b = keys[i], keys[j]
        if (b, a) in seen:
            del seen[b, a]
        else:
            require((a, b) not in seen and a != b, "ambiguous pane edge")
            seen[a, b] = i
    forward = {a: b for a, b in seen}
    require(len(forward) == len(seen) and set(forward) == set(forward.values()), "open glass loop")
    start = min(forward)
    key, indices = start, []
    while key in forward:
        end = forward.pop(key)
        indices.append(seen[key, end])
        key = end
    require(key == start and not forward, "disconnected glass edges")
    return np.array(indices, dtype=np.int64)


def length(points):
    return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())


def perimeter(points, up, slope=1):
    """Estimate corner stations by supporting lines at a stated angle in the chord plane.

    The FMVSS 212 sheet has a schematic trapezoid. Nothing establishes where
    its four lengths divide a rounded corner. Report chord and arc separately.
    """
    x, h = points[:, 0], points[:, 1:] @ up
    end = {}
    for key, top in (("header", 1), ("base", -1)):
        for sign, side in ((1, "L"), (-1, "R")):
            end[key + side] = int((sign * x + slope * top * h).argmax())
    ordered = sorted(end, key=end.get)
    result = {}
    for a, b in zip(ordered, ordered[1:] + ordered[:1]):
        if a[0] == b[0]:
            key = a[:-1]
        else:
            require(a[-1] == b[-1], "crossed pane")
            key = "side" + a[-1]
        line = np.roll(points, -end[a], axis=0)[: (end[b] - end[a]) % len(points) + 1]
        result[key] = dict(arc=length(line), chord=float(np.linalg.norm(line[-1] - line[0])))
    require(len(result) == 4, "missing pane corner")
    total = length(np.vstack((points, points[:1])))
    require(abs(sum(v["arc"] for v in result.values()) - total) < 1e-7, "perimeter closure")
    return dict(total=total, lengths=result, corners={k: points[i].tolist() for k, i in end.items()})


def pane(rows, name):
    mesh = collect(rows, name, ("solar", "gloss"))
    points = mesh.p[outline(mesh)]
    seam = np.unique(mesh.p[abs(mesh.p[:, 0]) < 1e-5, 1:], axis=0)
    if name == "backlight":
        seam = seam[::-1]
    chord = seam[-1] - seam[0]
    up = chord / np.linalg.norm(chord)
    return dict(
        angle=float(np.degrees(np.arctan2(up[1], abs(up[0])))),
        centerArc=length(seam),
        centerChord=float(np.linalg.norm(chord)),
        maximumSpan=float(np.ptp(mesh.p[:, 0])),
        centerEndsYZ=seam[[0, -1]].tolist(),
        edgeVertices=len(points),
        edge=perimeter(points, up),
        sensitivity={str(deg): perimeter(points, up, np.tan(np.radians(deg)))["lengths"] for deg in (35, 55)},
    )


def survey(rows):
    """Same section definitions as the original comparison. Use the actual pieces and stations."""
    tables = defaultdict(dict)
    marks = plan.records()
    for r in rows:
        name = r.part.removesuffix(".L")
        tables[r.parent][name, r.material] = (r.mesh, r.light)
        if r.material == "paint":
            plan.observe(marks, r.part, r.parent, r.mesh.p, r.mesh.t)
    tables = list(tables.values())
    nose = centerline(tables, "fasciaFront", "paint")[:, 0].min()
    tail = centerline(tables, "fasciaRear", "paint")[:, 0].max()
    hood = centerline(tables, "hood", "paint")
    band = centerline(tables, "windshield", "gloss")
    projections = projected_hood(hood, band)
    panes = [tallest_pane(tables, "glass." + key) for key in SIDES]
    main = max(panes, key=lambda p: p["height"])
    rocker = collect(rows, "rocker.L", ("paint",))
    edges = rocker.p[rocker.t[:, [0, 1, 2, 0]], 1:]
    floor = crossings(
        np.stack((edges[:, :-1], edges[:, 1:]), axis=2).reshape(-1, 2, 2), main["station"]
    ).min()
    rails = [collect(rows, "roofJoint." + s).p for s in ("L", "R")]
    span = rails[0][:, 0].max() - rails[1][:, 0].min()
    strip = rails[0][rails[0][:, 0].argmax()]
    values = dict(
        A=None,
        B=tail - centerline(tables, "backlight", "solar")[:, 0].max(),
        C=main["height"],
        D=main["bottom"] - floor,
        E=span,
    )
    return dict(
        survey=values,
        delta={k: v - CVS[k] if v is not None else None for k, v in values.items()},
        sideOpenings=panes,
        roofStation=strip[1],
        projectedHood=[dict(v, fromNose=v["intersection"] - nose) for v in projections],
        windshieldBandFront=band[:, 0].min() - nose,
        backlightBandRear=tail - centerline(tables, "backlight", "gloss")[:, 0].max(),
        drawing=plan.finish(marks),
        panes={name: pane(rows, name) for name in FIXED},
    )


def summarize(data):
    for name, info in data["panes"].items():
        print(name, "inclination", round(info["angle"], 2), "arc", round(info["centerArc"], 2))
        print(
            "Edge",
            round(info["edge"]["total"], 2),
            "mm",
            {k: round(v["arc"], 2) for k, v in info["edge"]["lengths"].items()},
        )
        print("Corners", {k: np.round(v, 1).tolist() for k, v in info["edge"]["corners"].items()})
    print("Survey", {k: round(float(v), 2) if v is not None else None for k, v in data["survey"].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    result = survey(list(read(args.native, NAMES)))
    summarize(result)
    report(args.out, dict(parent=PARENT, comparisons=SE, before=result))
