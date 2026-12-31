"""Surface tools for the Malibu. Dimensional coordinates throughout.

A sheet is a two-parameter function. Cut its boundaries in the parameter
plane *before* evaluation. A patch keeps its source quads. Irregular panels
keep constrained triangles and have separate edges, reveals and returns.
"""

from collections import defaultdict
from contextlib import contextmanager

import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import Delaunay

from .applications import HUB


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1).astype(float, copy=False)


def xy(x, y):
    return np.stack(np.broadcast_arrays(x, y), axis=-1)


def mix(a, b, t):
    return a + (b - a) * t


def unit(v):
    return v / np.maximum(1e-14, np.linalg.norm(v, axis=-1, keepdims=True))


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def band(t, start, end, fade):
    return ease((t - start) / fade) * ease((end - t) / fade)


def bell(t):
    return np.exp(-np.square(t))


def span(a, b, n):
    return np.linspace(a, b, n + 1)


def angles(n):
    return np.arange(n) * (2 * np.pi / n)


def graph(*points, smooth=False):
    x, y = np.asarray(points, float).T
    f = CubicSpline(x, y, bc_type="natural") if smooth else PchipInterpolator(x, y)
    return lambda s: f(np.clip(s, x[0], x[-1]))


def bezier(start, *commands, n=20):
    """2D or 3D, one endpoint or cubic controls and endpoint per command."""
    a = np.array(start, float)
    t = span(0, 1, n)[1:, None]
    out = [a[None]]
    for cmd in commands:
        if len(cmd) == len(a):
            a = np.array(cmd, float)
            out.append(a[None])
        else:
            b, c, d = np.asarray(cmd, float).reshape(3, len(a))
            out.append(a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t**2 * (1 - t) + d * t**3)
            a = d
    return np.concatenate(out)


def oval(u, v, a, b, n=96, power=2):
    t = angles(n)
    x, y = np.cos(t), np.sin(t)
    r = (abs(x) ** power + abs(y) ** power) ** (-1 / power)
    return xy(u + a * r * x, v + b * r * y)


def rounded(vertices, radius, n=8):
    """Quadratic corner rounding. Radius specifies control setback."""
    a = np.asarray(vertices, float)
    e = np.roll(a, -1, axis=0) - a
    length = np.linalg.norm(e, axis=1)
    e = e / length[:, None]
    k = np.minimum(np.minimum(length, np.roll(length, 1)) * 0.49, radius)[:, None]
    p = (a - k * np.roll(e, 1, axis=0))[:, None]
    q = (a + k * e)[:, None]
    t = span(0, 1, n)[None, :, None]
    return ((1 - t) ** 2 * p + 2 * t * (1 - t) * a[:, None] + t**2 * q).reshape(-1, a.shape[1])


def outline(polygon, step=3):
    return sh.get_coordinates(sh.segmentize(polygon.exterior, step))[:-1]


def ring(path, radius, count=12, closed=False):
    """Sweep a decorative bead with a finite allowance at sharp corners."""
    p = np.asarray(path)
    chord = np.roll(p, -1, axis=0) - p
    length = np.linalg.norm(chord, axis=1)
    outgoing = unit(chord)
    incoming = np.roll(outgoing, 1, axis=0)
    if not closed:
        incoming[0], outgoing[-1] = outgoing[0], incoming[-1]
        length[-1] = np.inf
    d = unit(incoming + outgoing)
    # Each miter consumes r*tan(half turn) of a segment.
    # Keep the centre line and all its samples, taper only the trim radius
    # where the available chord won't support two rings at full width.
    sine = 0.5 * np.linalg.norm(incoming - outgoing, axis=1)
    secant = 1 / np.sqrt(np.maximum(1 - sine * sine, 1e-12))
    cost = sine * secant
    room = 0.83 * length / np.maximum(cost + np.roll(cost, -1), 1e-12)
    width = np.minimum(np.minimum(room, np.roll(room, 1)), radius)
    for _ in range(4):
        width = np.minimum(width, np.roll(width, 1) + 0.47 * np.roll(length, 1))
        width = np.minimum(width, np.roll(width, -1) + 0.47 * length)
    e = np.eye(3)[np.max(abs(d), axis=0).argmin()]
    a = unit(np.cross(d, e))
    # A very non-planar path can point along every world axis.
    if np.min(np.linalg.norm(np.cross(d, e), axis=1)) < 0.06:
        a[0] = unit(np.cross(d[0], np.eye(3)[abs(d[0]).argmin()]))
        for i in range(1, len(p)):
            a[i] = unit(a[i - 1] - np.dot(a[i - 1], d[i]) * d[i])
    b = np.cross(d, a)
    # Parallel transport each preceding basis vector by the shortest
    # rotation to the next tangent. Spread the small loop closure twist.
    previous = np.roll(d, 1, axis=0)
    start = np.roll(a, 1, axis=0)
    k = np.sum(start * incoming, axis=1) / np.maximum(1e-12, 1 + np.sum(previous * incoming, axis=1))
    middle = start - (previous + incoming) * k[:, None]
    k = np.sum(middle * d, axis=1) / np.maximum(1e-12, 1 + np.sum(incoming * d, axis=1))
    aligned = middle - (incoming + d) * k[:, None]
    twist = np.arctan2(np.sum(aligned * b, axis=1), np.sum(aligned * a, axis=1))
    phi = twist.cumsum() - twist[0]
    if closed:
        delta = np.arctan2(np.sin(twist.sum()), np.cos(twist.sum()))
        phi -= np.r_[0, length[:-1].cumsum()] * delta / length.sum()
    t = angles(count)[None, :, None] + phi[:, None, None]
    # Miter planes cut the circular extrusion along ellipses. Their
    # projections along the common chord are circular on both ends.
    radial = a[:, None] * np.cos(t) + b[:, None] * np.sin(t)
    bend = unit(outgoing - incoming)[:, None]
    radial += bend * (secant - 1)[:, None, None] * np.sum(radial * bend, axis=2, keepdims=True)
    return p[:, None] + width[:, None, None] * radial


def _triangles(region, pitch):
    """Staggered interior grid with explicit recovery of boundary edges.

    Sample original curves, then use circumcircle triangulation in the flat
    parameter space. No centroid test is accepted until all boundary edges
    exist. Check area and local edge counts before mapping to the model.
    """
    if not region.is_valid or region.area <= 0:
        raise ValueError(f"Invalid panel outline: {sh.is_valid_reason(region)}")
    rings = [np.asarray(r.coords)[:-1] for r in sh.get_rings(sh.segmentize(region, pitch))]
    x0, y0, x1, y1 = region.bounds
    gy = np.arange(y0 + pitch * 0.6, y1, pitch * np.sqrt(0.75))
    gx = np.arange(x0 + pitch * 0.6, x1, pitch)
    x, y = np.meshgrid(gx, gy)
    x[::2] += 0.5 * pitch
    interior = region.buffer(-pitch * 0.58, quad_segs=2)
    sh.prepare(interior)
    mask = sh.contains_xy(interior, x, y)
    inner = xy(x[mask], y[mask])
    sh.prepare(region)
    for _ in range(12):
        boundary = np.concatenate(rings)
        p = np.vstack((boundary, inner))
        t = Delaunay(p - p.mean(axis=0)).simplices
        # Qhull can triangulate the nearly collinear continuation of an
        # outer edge. Its centroid rounds back onto the line. Reject these
        # zero-area candidates before determining boundary incidence.
        a, b, c = p[t].transpose(1, 0, 2)
        area2 = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        t = t[area2 > 1e-9]
        centroids = p[t].mean(axis=1)
        f = t[sh.contains_xy(region, *centroids.T)]
        # Every undirected interior edge is traversed twice, all others once.
        ids = np.arange(len(boundary), dtype=np.int64)
        nxt = ids + 1
        ends = np.cumsum([len(r) for r in rings])
        nxt[ends - 1] = np.r_[0, ends[:-1]]
        required = np.minimum(ids, nxt) * len(p) + np.maximum(ids, nxt)
        a = f.astype(np.int64, copy=False)
        b = np.roll(a, 1, axis=1)
        keys, count = np.unique(np.minimum(a, b) * len(p) + np.maximum(a, b), return_counts=True)
        exterior = keys[count == 1]
        missing = ~np.isin(required, exterior)
        if not missing.any():
            if len(exterior) != len(required) or np.any(count > 2):
                raise ValueError("Unexpected free edge in panel")
            u, v, w = p[f].transpose(1, 0, 2)
            area = ((v[:, 0] - u[:, 0]) * (w[:, 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[:, 0] - u[:, 0])) / 2
            if np.any(area <= 0) or not np.isclose(area.sum(), region.area, atol=1e-5, rtol=1e-10):
                raise ValueError("Incorrect sheet area before forming")
            return p, f
        for i, miss in enumerate(np.split(missing, ends[:-1])):
            if not miss.any():
                continue
            r = rings[i]
            mids = (r + np.roll(r, -1, axis=0)) * 0.5
            rings[i] = np.insert(r, np.flatnonzero(miss) + 1, mids[miss], axis=0)
    raise ValueError("Could not recover all panel edges. Check for coincident controls.")


class Model:
    """Collect a common master and named mutually exclusive component sets."""

    def __init__(self):
        self.data = defaultdict(list)
        self.slot = ("shell", "common")
        self.part_info = {}

    @contextmanager
    def choice(self, slot, key):
        before = self.slot
        self.slot = (slot, key)
        try:
            yield
        finally:
            self.slot = before

    def add(self, layer, name, finish, p, f, *, paired=True, outward=None, flip=False):
        p = np.asarray(p, float).reshape(-1, 3)
        if not np.isfinite(p).all() or not len(f):
            raise ValueError(name)
        if outward is not None:
            a, b, c = p[f[:, :3]].transpose(1, 0, 2)
            flip = np.sum(np.cross(b - a, c - a) * outward) < 0
        if flip:
            f = np.roll(f[:, ::-1], 1, axis=1)
        p = p - [0.0, 0.0, HUB]
        for right in range(1 + int(paired)):
            label = name + ((".R" if right else ".L") if paired else "")
            group = layer + (("R" if right else "L") if paired and layer.endswith("Wheel") else "")
            if self.part_info.setdefault(label, (group, self.slot)) != (group, self.slot):
                raise ValueError(f"Conflicting component ownership for {label}")
            piece = (p * [-1, 1, 1], np.roll(f[:, ::-1], 1, axis=1)) if right else (p, f)
            self.data[label, finish, f.shape[1]].append(piece)

    def grid(self, layer, name, finish, p, outward=None, *, paired=True, loop=False, wrap=False, flip=False):
        """First index along length, second across. Close columns/rows with loop/wrap."""
        m, n, k = p.shape
        if k != 3 or min(m, n) < 2:
            raise ValueError(f"Empty patch on {name}")
        v = np.arange(m * n, dtype=np.int32).reshape(m, n)
        if loop:
            v = np.column_stack((v, v[:, 0]))
        if wrap:
            v = np.vstack((v, v[0]))
        f = np.stack((v[:-1, :-1], v[1:, :-1], v[1:, 1:], v[:-1, 1:]), axis=-1).reshape(-1, 4)
        # At a tangent corner (notably the hood header), start the quad
        # on the diagonal that stays inside rather than across its notch.
        if not loop:
            a, b, c, d = p.reshape(-1, 3)[f].transpose(1, 0, 2)
            folded = np.sum(np.cross(b - a, c - a) * np.cross(c - a, d - a), axis=1) <= 0
            f[folded] = np.roll(f[folded], 1, axis=1)
        self.add(layer, name, finish, p, f, outward=outward, paired=paired, flip=flip)

    def bead(self, layer, name, finish, path, radius, *, paired=True, closed=False, n=10):
        self.grid(
            layer,
            name,
            finish,
            ring(path, radius, n, closed),
            loop=True,
            wrap=closed,
            flip=True,
            paired=paired,
        )

    def cap(self, layer, name, finish, p, outward, *, paired=True, center=None):
        """Convex caps have a single centre with a triangle fan."""
        i = np.arange(len(p), dtype=np.int32)
        f = np.column_stack((np.full_like(i, len(p)), i, np.roll(i, -1)))
        self.add(
            layer,
            name,
            finish,
            np.vstack((p, p.mean(0) if center is None else center)),
            f,
            outward=outward,
            paired=paired,
        )

    def sheet(self, layer, name, finish, region, fn, pitch=4, *, paired=True, flip=False, outward=None):
        for piece in sh.get_parts(region):
            if piece.geom_type != "Polygon" or piece.is_empty:
                raise ValueError(f"Non-polygon cut in {name}")
            try:
                uv, f = _triangles(piece, pitch)
            except ValueError as e:
                raise ValueError(f"{name}: {e}") from e
            self.add(layer, name, finish, fn(*uv.T), f, paired=paired, flip=flip, outward=outward)

    def rows(self):
        for (part, finish, _), cells in self.data.items():
            layer, (slot, key) = self.part_info[part]
            starts = np.cumsum([0] + [len(p) for p, _ in cells[:-1]])
            yield (
                dict(part=part, layer=layer, slot=slot, choice=key, material=finish),
                np.vstack([p for p, _ in cells]),
                np.vstack([f + i for (_, f), i in zip(cells, starts)]).astype("<u4"),
            )
