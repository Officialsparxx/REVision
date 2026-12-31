"""Reopen the routed surfaces and verify the welded topology of the Y.

Only the outer tube skins listed here participate. This is a static
crossing test, not a pressure, flow or minimum bend radius assessment.
"""

import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from ..review.intersections import scan
from ..review.source_check import require
from .audit import bounds, cross, read_groups
from .clearance import merged, triangles
from .source import digest, report

EXPECTED = {
    "battery": {"Lead": 2},
    "inlet": {"L67 clean duct": 1, "IAT branch": 1},
    "relayCenter": {"Charge route": 1, "Starter route": 1, "Loom branch": 3},
    "brakeUnit": {
        "Brake vacuum": 1,
        "Vacuum coupling": 1,
        "Brake circuit envelope": 2,
        "Front pipe route": 2,
    },
    "hydraulic": {"Steering tube": 1, "Power steering line": 2, "Rack line": 2},
    "feed": {"Supply, return and EVAP": 3, "Pipe at bulkhead": 3},
    "aircon": {"Evaporator outlet": 1, "Liquid line": 1, "Suction return": 1, "Discharge route": 1},
    "cruise": {"Throttle Bowden cable": 2},
    "coolant": {
        "Upper hose": 1,
        "Lower hose": 1,
        "Heater": 2,
        "Transmission cooler flex": 2,
        "Transmission cooler tube": 2,
    },
    "rack": {"Tie rod": 2, "Inner tie shank": 2, "Balance pipe": 2},
    "brakeHoses": {
        "Rear brake hose": 2,
        "Front brake hose": 2,
        "Parking brake route": 2,
        "Parking brake forward": 1,
        "Rear brake hardline": 2,
        "Rear line at axle": 2,
    },
    "fillerNeck": {"Filler hose": 1, "Vent hose": 1, "Steel neck": 1, "Metal vent": 1},
    "lines": {"Rear flex section": 3, "Left rail pipe": 3},
    "rearPipe": {"Rear pipe": 1, "Twin outlet throat": 1, "Y branch": 2, "Inlet sleeve": 2},
}


def sweeps(name, pieces):
    expected = EXPECTED[name]

    def skin(patch):
        # In a ring grid column 0 advances first. A reversed face is
        # a bore, and a single strip is the annular closure of the wall.
        f = patch.mesh.t
        # Both necks use the same YZ frame. The right side has -X as
        # its sweep direction, so the outside quads wind oppositely.
        if name == "rack" and patch.label in {"Tie rod", "Inner tie shank"} and f.shape[1] == 4:
            if patch.mesh.p[:,0].mean() < 0:
                f = f[:,::-1]
            require(np.array_equal(f[0], [0,1,49,48]), "Tie shank orientation")
        return (
            patch.label in expected
            and f.shape[1] == 4
            and f[0, 0] == 0
            and f[0, 1] == 1
            and f[0, 3] >= 12
            and len(f) > 2 * f[0, 3]
        )

    patches = [patch for patch in pieces if skin(patch)]
    actual = Counter(p.label for p in patches)
    require(actual == expected, f"Unexpected routed surfaces on {name} {actual}")
    return patches


def components(edges):
    _, ids = np.unique(edges.ravel(), return_inverse=True)
    a, b = ids.reshape(-1, 2).T
    n = int(ids.max()) + 1
    graph = coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n))
    return int(connected_components(graph, directed=False, return_labels=False))


def fork_check(parts):
    # Exact equality only. This index exists solely inside the test.
    # The original mesh remains split by its actual authoring records.
    mesh = merged(q.mesh for q in parts)
    points, ids = np.unique(mesh.p, axis=0, return_inverse=True)
    tri = ids.ravel()[mesh.t]
    edges = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    sign = np.where(edges[:, 0] < edges[:, 1], 1, -1)
    keys, idx, count = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True)
    require(not np.any(keys[:, 0] == keys[:, 1]), "Collapsed fork edge")
    require(count.max() == 2, "Nonmanifold fork edge")
    require(np.all(np.bincount(idx.ravel(), weights=sign)[count == 2] == 0), "Split winding")
    boundary = keys[count == 1]
    _, degree = np.unique(boundary.ravel(), return_counts=True)
    require(len(boundary) > 0 and np.all(degree == 2), "Broken open mouth")
    loops = components(boundary)
    euler = len(points) - len(keys) + len(tri)
    require(components(keys) == 1 and loops == 3 and euler == -1, "Disconnected or capped Y")
    spans = points[boundary.ravel()]
    require(
        np.count_nonzero(spans[:, 1] == 1498) == 256
        and np.count_nonzero(spans[:, 1] == 3155) == 320
        and len(boundary) == 288,
        "Unmatched throat or port stations",
    )
    return dict(
        vertices=len(points),
        edges=len(keys),
        triangles=len(tri),
        euler=euler,
        openLoops=loops,
        boundaryEdges=len(boundary),
        upstream=128,
        downstream=[80, 80],
    )


def inspect(panels):
    result = {"groups": {}, "crossings": 0, "pairs": 0, "skins": 0}
    for name in sorted(EXPECTED):
        parts = sweeps(name, panels[name])
        records = []
        checks = []
        boxes = []
        for i, piece in enumerate(parts):
            box = bounds([piece])
            boxes.append(box)
            mesh = triangles(piece.mesh)
            hits = sum(len(a) for a, _ in scan(mesh.p[mesh.t], share=mesh.t))
            records.append(dict(index=i, label=piece.label, triangles=len(mesh.t), selfCrossings=hits))
            result["crossings"] += hits
            result["skins"] += 1
        for i, j in combinations(range(len(parts)), 2):
            a, b = boxes[i], boxes[j]
            result["pairs"] += 1
            if np.any(a[3:] < b[:3]) or np.any(b[3:] < a[:3]):
                continue
            pair = cross([parts[i]], [parts[j]])
            if pair["pairs"]:
                checks.append(dict(indices=[i, j], **pair))
                result["crossings"] += pair["pairs"]
        result["groups"][name] = dict(skins=records, crossings=checks)
        if name == "rearPipe":
            result["fork"] = fork_check(parts)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = read_groups(args.manifest, ["bay", "cooling", "suspension", "tank", "pipes"], set(EXPECTED))
    result = inspect(data)
    result["manifestSha256"] = digest(args.manifest)
    report(args.output, result)
    print({k: v for k, v in result.items() if k != "groups"})
    require(result["crossings"] == 0, "Check the recorded route intersections")


if __name__ == "__main__":
    main()
