"""Look for transverse self-intersections within the new formed skins.

Run one bounded group at a time. The independent installed checks compare
separate parts. This test also sees folds inside a single author patch.
Intentional joins between separate patches, tangencies and coplanar overlaps
are outside this test.
"""

import argparse
import json
from pathlib import Path

from ..review.intersections import scan
from ..review.source_check import require
from .audit import read_groups
from .clearance import triangles
from .source import digest, report

SECTIONS = (
    "trim",
    "seats",
    "structure",
    "suspension",
    "cockpit",
    "bay",
    "cooling",
    "tank",
    "pipes",
    "shafts",
)


def folds(panels):
    counts = {}
    errors = []
    for name, parts in panels.items():
        faces = hits = patches = 0
        for i, part in enumerate(parts):
            if len(part.mesh.t) < 2:
                continue
            mesh = triangles(part.mesh)
            count = sum(len(a) for a, _ in scan(mesh.p[mesh.t], share=mesh.t))
            faces += len(mesh.t)
            patches += 1
            if count:
                errors.append(dict(part=name, label=part.label, patch=i, crossings=count))
                hits += count
        counts[name] = dict(patches=patches, triangles=faces, crossings=hits)
    return dict(groups=counts, issues=errors)


def inspect(manifest, section):
    manifest_id = digest(manifest)
    folder = manifest.parent / json.loads(manifest.read_bytes())[section]
    index = folder / "index.json"
    source = digest(index)
    panels = read_groups(manifest, [section])
    require(bool(panels), "No panels")
    result = folds(panels)
    require(digest(manifest) == manifest_id and digest(index) == source, "Source changed during inspection")
    return dict(section=section, sourceSha256=source, manifestSha256=manifest_id, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("section", choices=SECTIONS)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = inspect(args.manifest, args.section)
    report(args.output, result)
    print(
        args.section,
        {
            key: sum(d[key] for d in result["groups"].values())
            for key in ("patches", "triangles", "crossings")
        },
    )
    for issue in result["issues"][:8]:
        print(issue)


if __name__ == "__main__":
    main()
