"""Check the moving glass joints in assembled, native-resolution coordinates."""

import argparse
import json
from pathlib import Path

import numpy as np

from ..review.intersections import example, scan
from ..review.source_check import require
from .align import Shape, move
from .source import PARENT, collect, read, report

CHECKS = [
    *((f"wiper.{choice}.{side}", "windshield") for side in "LR" for choice in ("manual", "service")),
    *((f"roofJoint.{side}", pane) for side in "LR" for pane in ("windshield", "backlight")),
    ("heater", "backlight"),
    ("highStop", "backlight"),
    ("highStop", "heater"),
    ("insideMirror", "windshield"),
    ("decklid", "backlight"),
    ("decklid", "highStop"),
    ("decklid", "heater"),
    ("hood", "windshield"),
    *((f"wiper.{choice}.{side}", "hood") for side in "LR" for choice in ("manual", "service")),
]


def cross(a, b):
    pairs, limits = 0, []
    points = a.p[a.t]
    for hit, _ in scan(points, b.p[b.t]):
        pairs += len(hit)
        region = points[hit]
        limits.extend((region.min((0, 1)), region.max((0, 1))))
    result = dict(pairs=pairs)
    if limits:
        result["range"] = [np.min(limits, axis=0).tolist(), np.max(limits, axis=0).tolist()]
    return result


def check(rows):
    example()
    panels = {part: collect(rows, part) for part in {k for pair in CHECKS for k in pair}}
    results = {}
    for a, b in CHECKS:
        record = cross(panels[a], panels[b])
        results[a + "/" + b] = record
        if record["pairs"]:
            print(a, b, record, flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--trial", type=json.loads, default={})
    args = parser.parse_args()
    names = {key for pair in CHECKS for key in pair}
    shape = Shape(**args.trial)
    moved = [move(row, shape)[0] for row in read(args.native, names)]
    checks = check(moved)
    report(args.out, dict(parent=PARENT, checks=checks))
    require(all(q["pairs"] == 0 for q in checks.values()), "Review panel crossings")
    print(len(checks), "glass and trim checks passed")
