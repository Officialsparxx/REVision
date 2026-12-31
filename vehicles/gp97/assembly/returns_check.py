"""Inspect both fixed-window returns directly on two installed native sections.

Recover strip identities and topology from the unmodified rows. Take every
distance and profile sample on the two decoded bodies, without recomputing
either shape. Preserve source row and vertex indices for the close-up.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from tools.native_geometry import row_bytes

from ..review.source_check import require
from . import codec, package, reveal, seal_stage
from .source import PARENT, digest, read, report


def installed(folder, expected, source):
    require(digest(folder / "index.json") == expected, "Unexpected body")
    index = package.checked("body", folder)
    out = {}
    with (folder / "geometry.bin").open("rb") as g, (folder / "normals.bin").open("rb") as n:
        for i, entry in enumerate(index["entries"]):
            if i not in source:
                g.seek(row_bytes(entry), 1)
                n.seek(24 * entry["n"], 1)
                continue
            row = codec.decode(g, n, entry)
            old, new = source[i], row.mesh
            require(row.part == old.part and row.material == old.material, "Different glass row")
            require(codec.hashes(row) == index["rows"][i]["digests"], "Changed installed data")
            faces = seal_stage.check_faces(i, new.t, index.get("reveal"))
            require(new.p.shape == old.mesh.p.shape and np.array_equal(faces, old.mesh.t), "Topology")
            out[i] = new.p
    require(out.keys() == source.keys(), "Incomplete body")
    return out


def boundary(triangles):
    pairs = np.vstack((triangles[:, :2], triangles[:, 1:], triangles[:, [2, 0]]))
    edges, count = np.unique(np.sort(pairs, axis=1), axis=0, return_counts=True)
    require(count.max() <= 2, "Nonmanifold rolled strip")
    return edges[count == 1]


def directed(a, b):
    """Test all endpoints and midpoints of a against the actual segments of b."""
    start, end = b.transpose(1, 0, 2)
    direction = end - start
    squared = (direction * direction).sum(axis=1)
    require(len(squared) > 0 and squared.min() > 0, "Degenerate reference edge")
    points = np.vstack((a.reshape(-1, 3), a.mean(axis=1)))
    # The distance to the nearest endpoint is an upper bound. No segment
    # whose midpoint is farther than that plus half its length can win.
    center = cKDTree(b.mean(axis=1))
    limit = cKDTree(b.reshape(-1, 3)).query(points)[0] + np.sqrt(squared.max()) / 2 + 1e-9
    candidates = center.query_ball_point(points, limit)
    count = np.fromiter(map(len, candidates), int)
    require(count.min() >= 1, "Distance bound")
    ids = np.concatenate(candidates)
    offset = np.repeat(points, count, axis=0) - start[ids]
    axis = direction[ids]
    t = ((offset * axis).sum(axis=1) / squared[ids]).clip(0, 1)
    distances = np.linalg.norm(offset - t[:, None] * axis, axis=1)
    return np.minimum.reduceat(distances, count.cumsum() - count)


def gaps(position, first, second):
    a = position[first]
    b = position[second]
    distances = np.r_[directed(a, b), directed(b, a)]
    return dict(
        segments=[len(first), len(second)],
        samples=len(distances),
        minMM=float(distances.min()),
        medianMM=float(np.median(distances)),
        maxMM=float(distances.max()),
    )


def profile(c, role, phase, valid, rows, faces, old, new):
    """Pick a complete top station nearest the centerline with both indexed chains."""
    candidates = np.flatnonzero((role == 1) & (phase == 4) & valid & (c[:, 2] > 855))
    links = {tuple(sorted((a, b))) for tri in faces for a, b in zip(tri, np.roll(tri, 1), strict=True)}
    for i in candidates[np.argsort(abs(c[candidates, 0]), kind="stable")]:
        same = valid & (np.linalg.norm(c - c[i], axis=1) < 1e-7)
        chains = []
        for sign in (1, -1):
            ids = np.flatnonzero(same & (role == sign))
            chain = ids[np.argsort(phase[ids])]
            if not np.array_equal(phase[chain], np.arange(5)):
                break
            if not all(tuple(sorted(e)) in links for e in zip(chain[:-1], chain[1:], strict=True)):
                break
            chains.append(chain)
        if len(chains) == 2:
            break
    else:
        raise ValueError("No matched upper station")
    ids = np.array(chains)
    require(abs(new[ids, 0]).max() < 30, "Expected a station near the roof center")
    # Common local basis for the two measurements, before any screen scaling.
    origin = new[ids[0, 0]]
    down = new[ids[1, 0]] - origin
    down /= np.linalg.norm(down)
    across = old[ids[0, -1]] - old[ids[1, -1]]
    across -= down * (down @ across)
    across /= np.linalg.norm(across)
    basis = np.array([across, down, np.cross(across, down)])
    require(np.allclose(basis @ basis.T, np.eye(3)), "Invalid basis")
    return dict(
        vertices=rows[ids].tolist(),
        originMM=origin.tolist(),
        basis=basis.tolist(),
        beforeMM=old[ids].tolist(),
        afterMM=new[ids].tolist(),
        beforeLocalMM=((old[ids] - origin) @ basis.T).tolist(),
        afterLocalMM=((new[ids] - origin) @ basis.T).tolist(),
    )


def inspect(part, source, previous, current):
    strips = [r for r in source.values() if r.part == part and r.material == "seal"]
    require(len(strips) == 2, "Expected both fixed seal batches")
    band = np.vstack([r.mesh.p for r in source.values() if r.part == part and r.material == "gloss"])
    labels = np.concatenate([reveal.components(r.mesh) + i * 8 for i, r in enumerate(strips)])
    labels[labels % 8 < 2] %= 8
    p = np.vstack([s.mesh.p for s in strips])
    n = np.vstack([s.mesh.n for s in strips])
    station, center = {"windshield": (930, [0, 640, 822]), "backlight": (2690, [0, 2710, 822])}[part]
    c, _, role, phase, valid = reveal.edges(p, n, labels, band, center)
    clips = reveal.section_blend(p, n, role, valid, station)
    at_end = valid & (phase == 4)
    for k, i, j, _ in clips:
        at_end[k] = at_end[i] and at_end[j]
    rows = np.array([(s.parent, i) for s in strips for i in range(len(s.mesh.p))])
    faces = np.vstack((strips[0].mesh.t, strips[1].mesh.t + len(strips[0].mesh.p)))
    lines = boundary(faces)
    tips = [(role == sign) & at_end for sign in (1, -1)]
    ends = [lines[mask[lines].all(axis=1)] for mask in tips]
    for end, mask in zip(ends, tips, strict=True):
        require(np.array_equal(np.flatnonzero(mask), np.unique(end)), "Incomplete return")
    old, new = [np.vstack([body[s.parent] for s in strips]) for body in (previous, current)]
    before = gaps(old, *ends)
    after = gaps(new, *ends)
    hit = profile(c, role, phase, valid, rows, faces, old, new)
    print(part, "before", before, "after", after, flush=True)
    return dict(before=before, after=after, profile=hit)


def analyze(original, prior, body, proof, output):
    meta = json.loads(proof.read_bytes())
    require(meta["parent"] == PARENT, "Original exterior")
    src = {r.parent: r for r in read(original, set(seal_stage.FIXED))}
    parent = meta["reveal"]["parentSection"]
    expected = meta["sources"]["body"]
    old, new = installed(prior, parent, src), installed(body, expected, src)
    records = {k: inspect(k, src, old, new) for k in seal_stage.FIXED}
    report(
        output,
        dict(
            tableSha256=meta["tableSha256"],
            parentSection=parent,
            body=expected,
            method="Both directions from each segment endpoint and midpoint to the nearest opposing tip segment. "
            "Repeated samples retained. The profile uses row and vertex indices starting at zero.",
            checks=records,
        ),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "prior", "body", "proof", "output"):
        cli.add_argument(name, type=Path)
    analyze(**vars(cli.parse_args()))
