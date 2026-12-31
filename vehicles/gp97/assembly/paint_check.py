"""Locate inherited paint crossings on decoded exterior rows in installed mm.

Report the union of both participating triangles' bounds, a conservative
area in which to inspect the crossing. Material and part filters matter.
The laminated channels, trim and inter-part seams have independent checks.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from ..review.intersections import example
from ..review.source_check import require
from . import codec
from .audit import open_stage
from .clearance import merged
from .panel_check import crossings
from .source import PARENT, collect, digest, read, report

PARTS = ("quarterRoof", "hood")


def locate(index, part, rows, patches):
    before = collect(rows, part, ("paint",))
    after = merged(p.mesh for p in patches if p.finish == "paint")
    require(np.array_equal(before.t, after.t) and before.p.shape == after.p.shape, part + " connectivity")

    # Recover local face numbers in the native archive, where the body is first.
    labels = [
        (i, entry["t"])
        for i, entry in enumerate(index["entries"])
        if codec.key(entry) == part and entry["mat"] == "paint"
    ]
    sizes = [len(p.mesh.t) for p in patches if p.finish == "paint"]
    require(sizes == [n for _, n in labels], part + " rows")
    starts = np.cumsum([0] + sizes)
    require(starts[-1] == len(after.t), part + " triangles")

    def native(face):
        row = int(np.searchsorted(starts, face, side="right") - 1)
        return [labels[row][0], int(face - starts[row])]

    hits = crossings(after, after, True)
    require(hits == crossings(before, before, True), part + " changed paint crossings")
    result = dict(pairs=len(hits), triangles=len(after.t), nativePairs=[])
    if hits:
        points = after.p[after.t[np.asarray(sorted(hits))]].reshape(-1, 3)
        result.update(
            minMM=points.min(0).tolist(),
            maxMM=points.max(0).tolist(),
            nativePairs=[[native(i), native(j)] for i, j in sorted(hits)],
        )
    return result


def analyze(original, body, proof, output):
    example()
    package = json.loads(proof.read_bytes())
    section = body / "index.json"
    require(package["parent"] == PARENT and package["sources"]["body"] == digest(section), "Body identity")
    index = json.loads(section.read_bytes())
    stage = open_stage(body, set(PARTS))
    rows = list(read(original, set(PARTS)))
    results = {key: locate(index, key, rows, stage[key]) for key in PARTS}
    report(
        output,
        dict(
            tableSha256=package["tableSha256"],
            parent=PARENT,
            body=package["sources"]["body"],
            description="Paint against paint within each named group. Zero-based native [row, triangle] pairs. Bounds include all vertices of both faces in installed X left, Y aft, Z up millimetres.",
            checks=results,
        ),
    )
    for part, data in results.items():
        print(part, data["pairs"], data.get("minMM"), data.get("maxMM"))


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "body", "proof", "output"):
        cmd.add_argument(name, type=Path)
    analyze(**vars(cmd.parse_args()))
