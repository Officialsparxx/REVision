"""Measure original batches across systems without staging the whole car again.

Author frame, millimetres. Crossings are transverse triangle pairs only. The
test excludes coplanar contact, a touch on an edge, containment and fit.
"""

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tools.native_geometry import row_bytes

from ..mesh import Mesh
from ..review.intersections import scan
from ..review.source_check import require
from . import codec, package, power
from .clearance import merged


@dataclass
class Patch:
    finish: str
    label: str
    mesh: Mesh


def open_stage(path, subset=None):
    """Decode selected records from a verified section, including its occurrence."""
    path = Path(path)
    group = json.loads((path / "index.json").read_bytes())["group"]
    index = package.checked(group, path)
    panels = defaultdict(list)
    with (path / "geometry.bin").open("rb") as g, (path / "normals.bin").open("rb") as n:
        for entry, proof in zip(index["entries"], index["rows"], strict=True):
            name = codec.key(entry)
            if subset is not None and name not in subset:
                g.seek(row_bytes(entry), 1)
                if group == "body":
                    n.seek(24 * entry["n"], 1)
                continue
            row = codec.decode(g, n if group == "body" else None, entry)
            require(codec.hashes(row) == proof["digests"], name)
            p = codec.installed(row, power.TRANSLATION)
            i = j = 0
            for label, size, count, *_ in proof["labels"]:
                faces = row.mesh.t[j : j + count]
                require(faces.min() >= i and faces.max() < i + size, "Part label range " + name)
                mesh = Mesh(p[i : i + size], None, faces - i)
                panels[name].append(Patch(row.material, label, mesh))
                i += size
                j += count
            require(i == len(p) and j == len(row.mesh.t), name)
    return dict(panels)


def bounds(blocks):
    p = np.vstack([block.mesh.p for block in blocks])
    return np.r_[p.min(0), p.max(0)]


def stack(blocks):
    cloud = merged(b.mesh for b in blocks)
    sizes = [len(b.mesh.t) * (b.mesh.t.shape[1] - 2) for b in blocks]
    return cloud.p[cloud.t], np.repeat(np.arange(len(blocks)), sizes)


def cross(first, second):
    """Count tested surfaces and give the affected labels, even on a quad."""
    a, ia = stack(first)
    b, ib = stack(second)
    counts = Counter()
    lo, hi = [], []
    for i, j in scan(a, b):
        counts.update((first[x].label, second[y].label) for x, y in zip(ia[i], ib[j], strict=True))
        lo.append(np.maximum(a[i].min(1), b[j].min(1)).min(0))
        hi.append(np.minimum(a[i].max(1), b[j].max(1)).max(0))
    result = dict(pairs=sum(counts.values()), triangles=[len(a), len(b)])
    if counts:
        result["labels"] = [[*key, n] for key, n in counts.most_common()]
        result["bounds"] = np.r_[np.min(lo, axis=0), np.max(hi, axis=0)].tolist()
    return result


def read_groups(source, names, subset=None):
    folders = json.loads(source.read_bytes())
    panels = {}
    for group in names:
        data = open_stage(source.parent / folders[group], subset)
        require(not (panels.keys() & data.keys()), "Overlapping study sections")
        panels.update(data)
    return panels


def coordinates(blocks, label):
    return np.vstack([patch.mesh.p for patch in blocks if patch.label == label])


def test_pairs(panels, pairs):
    """Fail closed on missing targets. Record both sides of every check."""
    results = {}
    for a, b in pairs:
        require(a != b and b + "/" + a not in results and a + "/" + b not in results, "Repeated pair")
        results[a + "/" + b] = cross(panels[a], panels[b])
    return results
