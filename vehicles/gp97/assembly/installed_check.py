"""One CPU-only installation check at a time, using the verified batches.

Reject disjoint part and patch bounds before testing original triangles.
Both wheel and wiper choices are checked against nearby equipment. No
collision calculation uses exploded offsets, normals or display colours.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from ..review.source_check import require
from .audit import cross, open_stage
from .source import digest, report

# Compare the routing and mounts as installed. Exclude the old backing
# sheets and approximate early tire liners, retained for comparison only.
OMIT = {"backing", "innerTrim", "wheelhouse.L", "wheelhouse.R"}
SECTIONS = {
    "bay": ("bay", "bay power cooling suspension tank pipes body shafts structure cockpit"),
    "cooling": ("cooling", "cooling power suspension tank pipes body shafts structure"),
    "floor": ("tank pipes", "tank pipes suspension shafts structure body power"),
    "engine": ("power", "body structure suspension shafts cockpit"),
    "corners": ("suspension shafts", "body structure suspension shafts"),
    "inside": ("cockpit seats trim", "body structure"),
    # Include adjoining finishes and stamped parts in the diagnostic reports.
    # Some crossings here are intentional joins. Preserve the labels so they
    # can be distinguished from visible interferences during review.
    "furnishings": ("cockpit seats trim", ""),
    "support": ("structure", "body"),
    "interface": ("cockpit seats trim", "suspension shafts tank pipes cooling bay power"),
}


def boxes(patches):
    lo = np.array([piece.mesh.p.min(0) for piece in patches])
    hi = np.array([piece.mesh.p.max(0) for piece in patches])
    return (lo.min(0), hi.max(0)), (lo, hi)


def intersections(x, y):
    a, b = x
    c, d = y
    return ((a <= d) & (c <= b)).all(-1)


def active(patches, patch_bounds, region):
    return [patches[i] for i in np.flatnonzero(intersections(patch_bounds, region))]


def scope(manifest, choice):
    first, groups = SECTIONS[choice]
    locations = json.loads(manifest.read_bytes())
    labels = {}
    panels = {}
    revisions = {}
    for group in dict.fromkeys(first.split() + groups.split()):
        path = manifest.parent / locations[group]
        section = open_stage(path)
        revisions[group] = digest(path / "index.json")
        require(not (panels.keys() & section.keys()), "Repeated panel names")
        for name, patches in section.items():
            if name not in OMIT:
                panels[name] = patches
                labels[name] = group
    selected = {k for k, v in labels.items() if v in first.split()}
    if choice == "floor":
        selected.add("brakeHoses")
    require(bool(selected) and selected <= panels.keys(), "No targets")
    return panels, labels, selected, revisions


def evaluate(manifest, choice):
    panels, labels, selected, revisions = scope(manifest, choice)
    limits, patches = {}, {}
    for key, section in panels.items():
        limits[key], patches[key] = boxes(section)

    observations = {}
    tests = exact = 0
    for a in sorted(selected):
        for b in sorted(panels):
            # Test within bay, cooler or chassis, including mount
            # contacts. Shared internals and cabin fit are separate tests.
            if b in selected and (b <= a or choice in ("engine", "inside", "interface")):
                continue
            tests += 1
            if not intersections(limits[a], limits[b]):
                continue
            left = active(panels[a], patches[a], limits[b])
            right = active(panels[b], patches[b], limits[a])
            if not left or not right:
                continue
            exact += 1
            hit = cross(left, right)
            if hit["pairs"]:
                observations[a + "/" + b] = hit
    return dict(
        scope=choice,
        revisions=revisions,
        selected=sorted(selected),
        sections=labels,
        pairs=tests,
        triangleTests=exact,
        contacts=observations,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("choice", choices=SECTIONS)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = evaluate(args.manifest, args.choice)
    report(args.output, result)
    print(
        args.choice,
        result["pairs"],
        "part pairs,",
        result["triangleTests"],
        "after bounds,",
        len(result["contacts"]),
        "with transverse crossings",
    )


if __name__ == "__main__":
    main()
