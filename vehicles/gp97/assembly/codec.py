"""Independent readback of native rows and measurements for the assembled car.

The geometry stream retains authored source positions. Only comparisons
and bounds use installed coordinates, before any pose for inspection.
"""

import io
from hashlib import sha256

import numpy as np

from tools.native_geometry import encode_surface

from ..mesh import Mesh
from ..review.pack import scene_axes
from ..review.source_check import require
from .source import Surface


def author(points):
    return np.c_[points[:, 0], -points[:, 2], points[:, 1]]


def key(entry):
    return entry["group"].split("|")[2]


def decode(geometry, normals, entry):
    """Read one f64 triangle or quad batch. The original row codec uses 32-bit lanes."""
    n, corners, t = (entry[k] for k in ("n", "corners", "t"))
    require(entry["encoding"] == "native-f64-v1", "Unexpected precision")
    require(corners in (3, 4) and t % (corners - 2) == 0, "Invalid face arity")
    deltas = np.frombuffer(geometry.read(24 * n), "u1").reshape(24, n).T.copy().view("<u4")
    xyz = np.cumsum(deltas, axis=0, dtype="<u4").view("<f8")
    index = np.frombuffer(geometry.read(4 * corners * t // (corners - 2)), "<u4").reshape(-1, corners)
    faces = np.cumsum(index, axis=0, dtype="<u4")
    light = np.frombuffer(geometry.read(n), "u1")
    require(len(light) == n and geometry.read(-n % 4) == bytes(-n % 4), "Invalid lighting")
    axes = None
    if normals is not None:
        axes = author(np.frombuffer(normals.read(24 * n), "<f8").reshape(n, 3))
        require(np.all(abs(np.sum(axes * axes, axis=1) - 1) < 0.005), f"Invalid normals at {key(entry)}")
    require(faces.max() < n and np.isfinite(xyz).all(), key(entry))
    return Surface(key(entry), entry["mat"], Mesh(author(xyz), axes, faces), light)


def hashes(surface):
    m = surface.mesh
    fields = dict(xyz=m.p, faces=np.asarray(m.t, "<u4"), light=surface.light)
    if m.n is not None:
        fields["normals"] = m.n
    return {field: sha256(np.ascontiguousarray(v)).hexdigest() for field, v in fields.items()}


def installed(row, translation):
    p = row.mesh.p
    return p + translation if row.part.startswith("power.") else p


def bounds(row, translation):
    p = installed(row, translation)
    return np.r_[p.min(0), p.max(0)].tolist()


def extend(boxes, name, b):
    if name in boxes:
        a = boxes[name]
        b = np.r_[np.minimum(a[:3], b[:3]), np.maximum(a[3:], b[3:])].tolist()
    boxes[name] = b


def quality(mesh, shift=None):
    """Check the actual display split without changing the authored topology."""
    cloud = mesh.p if shift is None else mesh.p + shift
    f = mesh.t
    quad = f.shape[1] == 4
    report = dict(flat=0, reversedQuad=0, collapsedInGLB=0)
    # Bound the largest temporary vectors independently of draw-call size.
    for start in range(0, len(f), 49152):
        points = cloud[f[start : start + 49152]]
        for export in (False, True):
            q = (points * 0.001).astype("f4").astype("f8") if export else points
            a, b, c = q[:, 0], q[:, 1], q[:, 2]
            normal = np.cross(b - a, c - a)
            count = int(np.sum(~normal.any(axis=1)))
            if quad:
                other = np.cross(c - a, q[:, 3] - a)
                count += int(np.sum(~other.any(axis=1)))
                if not export:
                    report["reversedQuad"] += int(np.sum((normal * other).sum(1) < 0))
            report["collapsedInGLB" if export else "flat"] += count
    return report


def encode(row, section, translation, labels):
    name, m = row.part, row.mesh
    fields, data = encode_surface(scene_axes(m.p), m.t, row.light)
    entry = dict(section=section, group="gp97|body|" + name, mat=row.material, **fields)
    require(sum(p[1] for p in labels) == len(m.p) and sum(p[2] for p in labels) == len(m.t), name)
    normals = b"" if m.n is None else scene_axes(m.n).astype("<f8", copy=False).tobytes()
    g, n = io.BytesIO(data), io.BytesIO(normals)
    copy = decode(g, n if normals else None, entry)
    require(not g.read(1) and not n.read(1), "Trailing surface bytes")
    require(row.part == copy.part and row.material == copy.material, name)
    # Compare all coordinate bits including signed zero, all face corners
    # and every original visibility value, independent of compressed size.
    proof = hashes(row)
    require(proof == hashes(copy), f"Changed native surface {name}, {row.material}")
    box = bounds(copy, translation)
    report = quality(m, translation if section == "series" else None)
    return entry, data, normals, dict(digests=proof, labels=labels, bounds=box, check=report)
