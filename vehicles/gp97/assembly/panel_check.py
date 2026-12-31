"""Compare rigid panel seams, face connectivity and transverse intersections.

Indices correspond between the two body revisions. This test deliberately
keeps crossings already present in the earlier surface study visible.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from ..review.intersections import example, scan
from ..review.source_check import require
from .audit import open_stage
from .clearance import merged
from .contacts import CHECKS
from .seal_stage import check_faces
from .source import PARENT, collect, digest, read, report

SIDES = ("L", "R")
GLASS = ["windshield", "backlight", *(f"glass.{k}.{s}" for k in ("front", "rear", "quarter") for s in SIDES)]
PANELS = ["quarterRoof", "roofJoint.L", "roofJoint.R", "cowl", "hood", "decklid"]
PAIRS = [
    *CHECKS,
    ("windshield", "quarterRoof"),
    ("backlight", "quarterRoof"),
    ("windshield", "cowl"),
    ("hood", "cowl"),
    ("quarterRoof", "decklid"),
    ("quarterRoof", "hood"),
]
for side in SIDES:
    first, rear, fixed = ["glass." + k + "." + side for k in ("front", "rear", "quarter")]
    a, b, band = "doorFront." + side, "doorRear." + side, "roofJoint." + side
    PAIRS.extend(
        [
            (first, a),
            (rear, b),
            (fixed, b),
            (first, b),
            (rear, a),
            (first, rear),
            (rear, fixed),
            ("windshield", a),
            ("windshield", first),
            ("backlight", b),
            ("backlight", fixed),
            (a, b),
            ("quarterRoof", band),
            ("mirror." + side, first),
        ]
    )
    PAIRS.extend(("quarterRoof", part) for part in (a, b, first, rear, fixed))
    PAIRS.extend((band, part) for part in (a, b, first, rear, fixed))
GROUPS = {"joints": PAIRS, "panes": [(k, k) for k in GLASS], "skin": [(k, k) for k in PANELS]}


def crossings(a, b, same):
    tris = a.p[a.t]
    other = None if same else b.p[b.t]
    found = []
    for i, j in scan(tris, other, share=a.t if same else None):
        found.extend(zip(i.tolist(), j.tolist(), strict=True))
    return set(found)


def bounds(mesh, ids):
    points = mesh.p[mesh.t[ids]].reshape(-1, 3)
    return np.r_[points.min(0), points.max(0)].tolist()


def delta(a, b, old, now, labels):
    def categories(hits):
        first, second = labels[a], labels[b]
        return dict(sorted(Counter(first[i] + "/" + second[j] for i, j in hits).items()))

    original = crossings(old[a], old[b], a == b)
    changed = crossings(now[a], now[b], a == b)
    new = changed - original
    record = dict(
        original=len(original), current=len(changed), added=len(new), removed=len(original - changed)
    )
    record["previousMaterials"] = categories(original)
    record["currentMaterials"] = categories(changed)
    record["addedMaterials"] = categories(new)
    if new:
        ordered = sorted(new)
        record.update(
            examples=ordered[:5],
            firstBounds=bounds(now[a], [i for i, _ in ordered]),
            secondBounds=bounds(now[b], [j for _, j in ordered]),
        )
    return record


def analyze(original, body, proof, group, output):
    example()
    package = json.loads(proof.read_bytes())
    require(
        package["parent"] == PARENT and package["sources"]["body"] == digest(body / "index.json"),
        "Wrong body",
    )
    pairs = GROUPS[group]
    names = {k for pair in pairs for k in pair}
    old = list(read(original, names))
    before = {k: collect(old, k) for k in sorted(names)}
    stage = open_stage(body, names)
    after = {k: merged(p.mesh for p in items) for k, items in stage.items()}
    labels = {name: [p.finish for p in items for _ in range(len(p.mesh.t))] for name, items in stage.items()}
    counts = {}
    for k, m in before.items():
        n = after[k]
        expected = m.t.copy()
        pos = 0
        for row in old:
            if row.part == k:
                end = pos + len(row.mesh.t)
                expected[pos:end] = check_faces(row.parent, expected[pos:end], package.get("reveal"))
                pos = end
        require(
            pos == len(expected) and n.p.shape == m.p.shape and np.array_equal(n.t, expected),
            "Incompatible faces on " + k,
        )
        counts[k] = [len(m.p), len(m.t)]
    results = {}
    for a, b in pairs:
        name = a + "/" + b
        require(name not in results and (b + "/" + a) not in results, "Duplicate pair")
        row = delta(a, b, before, after, labels)
        results[name] = row
        if row["original"] or row["current"]:
            print(name, *(row[k] for k in ("original", "current", "added", "removed")), flush=True)
    report(
        output,
        dict(
            tableSha256=package["tableSha256"],
            parent=PARENT,
            body=package["sources"]["body"],
            group=group,
            parts=counts,
            checks=results,
        ),
    )
    print(
        group, len(results), "comparisons,", sum(r["added"] for r in results.values()), "new triangle pairs"
    )


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("group", choices=GROUPS)
    for param in ("original", "body", "proof", "output"):
        cmd.add_argument(param, type=Path)
    args = cmd.parse_args()
    analyze(args.original, args.body, args.proof, args.group, args.output)
