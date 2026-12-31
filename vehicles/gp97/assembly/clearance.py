"""Directional distances from model vertices to complete indexed triangles.

Use only as a model diagnostic. Thin features can cross between vertices.
A signed projected distance is not a physical clearance certificate.
"""

import numpy as np
import shapely as sh

from ..mesh import Mesh, join
from ..review.source_check import require


def triangles(mesh):
    if mesh.t.shape[1] == 3:
        return mesh
    require(mesh.t.shape[1] == 4, "Unrecognised face")
    f = mesh.t[:, (0, 1, 2, 0, 2, 3)].reshape(-1, 3)
    return Mesh(mesh.p, mesh.n, f)


def merged(surfaces):
    meshes = [triangles(m) for m in surfaces if len(m.t)]
    require(meshes, "Empty contact panel")
    return join([Mesh(m.p, m.n if m.n is not None else np.zeros_like(m.p), m.t) for m in meshes])


class Projection:
    """Spatially index the original triangles in a plane normal to one axis."""

    def __init__(self, mesh, axis=2, sign=1):
        require(sign in (-1, 1), "Unexpected direction")
        self.sign = sign
        self.axis = axis
        tri = mesh.p[triangles(mesh).t]
        self.uv = (axis + 1) % 3, (axis + 2) % 3
        i, j = self.uv
        a, b, c = tri.transpose(1, 0, 2)
        u, v = b - a, c - a
        det = u[:, i] * v[:, j] - u[:, j] * v[:, i]
        keep = abs(det) > 1e-10
        self.a, self.u, self.v = a[keep], u[keep], v[keep]
        self.inverse = 1 / det[keep]
        self.faces = np.flatnonzero(keep)
        edge = tri[keep]
        lo, hi = edge.min(1), edge.max(1)
        self.index = sh.STRtree(sh.box(lo[:, i] - 1e-8, lo[:, j] - 1e-8, hi[:, i] + 1e-8, hi[:, j] + 1e-8))

    def hits(self, points):
        """Yield indices of probe, triangle and signed separation."""
        i, j = self.uv
        k = self.axis
        for start in range(0, len(points), 2048):
            p = points[start : start + 2048]
            qi, t = self.index.query(sh.points(p[:, i], p[:, j]))
            a, u, v = self.a[t], self.u[t], self.v[t]
            h = p[qi] - a
            x = (h[:, i] * v[:, j] - h[:, j] * v[:, i]) * self.inverse[t]
            y = (u[:, i] * h[:, j] - u[:, j] * h[:, i]) * self.inverse[t]
            hit = (x >= -1e-8) & (y >= -1e-8) & (x + y <= 1 + 1e-8)
            dist = self.sign * (x * u[:, k] + y * v[:, k] - h[:, k])
            yield qi[hit] + start, self.faces[t[hit]], dist[hit]

    def first(self, points):
        d = np.full(len(points), np.inf)
        for probe, _, gap in self.hits(points):
            np.minimum.at(d, probe, gap)
        return d

    def probe(self, p):
        d = self.first(p)
        use = np.isfinite(d)
        result = dict(rays=len(p), hits=int(use.sum()))
        if use.any():
            k = d.argmin()
            result.update(min=float(d[k]), negative=int((d < -1e-6).sum()), point=p[k].tolist())
        return result
