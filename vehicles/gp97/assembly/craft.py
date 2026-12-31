"""Small parametric surface tools for the optional GTP studies.

All placements are in the author frame. Keep loft sides as quads and
retain the triangle topology of panel faces. Only the GPU and GLB use
the two-triangle display decomposition of a quad.
"""

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from cabin.riviera97.surfaces import Face

from ..mesh import Mesh, unit
from .source import Surface

X, Y, Z = np.eye(3)
OCCUPANTS = ((1, "L", "Driver"), (-1, "R", "Passenger"))


def face_at(at, right=-X, up=Z):
    """Use a right-handed frame to place the shared line and panel primitives."""
    right, up = unit(np.asarray(right, float)), unit(np.asarray(up, float))
    if abs(right @ up) > 1e-8:
        raise ValueError("Panel frame is not square")
    return Face(np.array(at, float), right, up, np.cross(right, up))


def along(axis):
    w = unit(np.array(axis, float))
    if w @ w < 0.99:
        raise ValueError("Zero rotation axis")
    u = unit(np.cross(Z if abs(w[2]) < 0.82 else Y, w))
    return u, np.cross(w, u), w


def arc(path):
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]


def interpolate(stations, per_span=5):
    """Shape-preserving spline with each author point in the result."""
    q = np.asarray(stations, float)
    if not np.all(np.diff(q[:, 0]) > 0):
        raise ValueError("Expected strictly ordered stations")
    t = np.r_[np.linspace(q[:-1, 0], q[1:, 0], per_span, endpoint=False).T.ravel(), q[-1, 0]]
    return np.c_[t, PchipInterpolator(q[:, 0], q[:, 1:], axis=0)(t)]


def oval(count, power=2):
    t = np.arange(count) * (2 * np.pi / count)
    uv = np.c_[np.cos(t), np.sin(t)]
    return uv / np.sum(abs(uv) ** power, axis=1, keepdims=True) ** (1 / power)


def quad_grid(rows, ring=False, loop=False):
    r, c = rows.shape[:2]
    a = np.arange(c * r).reshape(r, c)
    b, d = np.roll(a, -1, 1), np.roll(a, -1, 0)
    f = np.stack([a, b, np.roll(d, -1, 1), d], axis=-1)
    return f[: None if loop else -1, : None if ring else -1].reshape(-1, 4)


def path_frame(path, tangent=None):
    """Transport the radial frame along a hose without flipping at the poles."""
    t = unit(np.gradient(path, arc(path), axis=0) if tangent is None else tangent)
    u = np.zeros_like(path)
    u[0] = along(t[0])[0]
    for i in range(1, len(t)):
        b = t[i - 1] + t[i]
        if b @ b < 1e-9:
            raise ValueError("A path reverses direction")
        u[i] = unit(u[i - 1] - b * (u[i - 1] @ t[i]) * 2 / (b @ b))
    return u, np.cross(t, u)


@dataclass
class Piece:
    name: str
    layer: str
    note: str
    offset: tuple
    sources: tuple
    items: list = field(default_factory=list)

    def put(self, material, p, f, label="", light=213):
        p = np.ascontiguousarray(p, dtype="<f8").reshape(-1, 3)
        f = np.asarray(f, dtype=np.int64)
        if (
            not len(f)
            or f.ndim != 2
            or f.shape[1] not in (3, 4)
            or f.min() < 0
            or f.max() >= len(p)
            or not np.isfinite(p).all()
        ):
            raise ValueError(f"Invalid surface {self.name}, {label}")
        values = np.broadcast_to(light, len(p)).astype("u1")
        self.items.append((material, p, f, label, values))

    def panel(self, face):
        for part in face.surfaces:
            self.put(part.finish, part.points, part.faces, part.name)

    def patch(self, mat, rows, direction=None, ring=False, loop=False, flip=False, label="", light=213):
        q = np.array(rows, float)
        t = quad_grid(q, ring, loop)
        if direction is not None:
            p = q.reshape(-1, 3)
            normals = np.cross(p[t[:, 2]] - p[t[:, 0]], p[t[:, 3]] - p[t[:, 1]])
            flip = normals.sum(0) @ direction < 0
        self.put(mat, q, t[:, ::-1] if flip else t, label, np.broadcast_to(light, q.shape[:-1]).ravel())

    def fan(self, mat, ring, flip, label, light):
        q = np.asarray(ring)
        idx = np.arange(len(q))
        faces = np.c_[idx, np.roll(idx, -1), np.full(len(q), len(q))]
        self.put(mat, np.vstack((q, q.mean(0))), faces[:, ::-1] if flip else faces, label, light)

    def skin(self, mat, rings, caps=True, label="", light=213, reverse=False):
        rings = np.array(rings, float)
        e = rings[0] - rings[0].mean(0)
        along_path = rings[-1].mean(0) - rings[0].mean(0)
        backwards = np.cross(e, np.roll(e, -1, axis=0)).sum(0) @ along_path < 0
        self.patch(mat, rings, ring=True, flip=backwards != reverse, label=label, light=light)
        if caps:
            self.fan(mat, rings[0], not backwards, label, 185)
            self.fan(mat, rings[-1], backwards, label, 212)

    def loft(
        self, mat, stations, axis=Z, right=X, power=3, count=80, per_span=5, caps=True, label="", warp=None
    ):
        """Stations hold distance, two centers and two section radii, in a fixed frame."""
        w, u = np.asarray(axis), np.asarray(right)
        if abs(u @ w) > 1e-8:
            raise ValueError("Choose two perpendicular loft axes")
        v = np.cross(w, u)
        points = interpolate(stations, per_span)
        s, a, b, width, depth = points.T
        if np.min(points[:, 3:]) <= 0:
            raise ValueError(f"Invalid section of {label}")
        c = np.c_[s, a, b] @ np.stack((w, u, v))
        x, y = oval(count, power).T
        q = c[:, None] + (width[:, None] * x)[:, :, None] * u + (depth[:, None] * y)[:, :, None] * v
        if warp:
            q = warp(q, points, x, y)
        self.skin(mat, q, caps, label)
        return q

    def block(self, mat, center, size, radius=4.0, edge=None, label="Molding", axes=None):
        w, d, h = size
        f = face_at(center, *(axes or (-X, Z)))
        f.key(label, mat, 0, 0, w, h, radius, -d / 2, d / 2, radius * 0.6 if edge is None else edge)
        self.panel(f)

    def bead(self, mat, path, radius, count=10, label=""):
        """Sweep a closed border once, without coincident start and end caps."""
        path = np.asarray(path, float)
        if len(path) < 3 or np.any(np.linalg.norm(np.roll(path, -1, axis=0) - path, axis=1) < 1e-8):
            raise ValueError(f"Rolled border must use an open list of distinct stations at {label}")
        q = path - path.mean(axis=0)
        normal = unit(np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0))
        edges = unit(np.roll(q, -1, axis=0) - q)
        t = unit(np.roll(edges, 1, axis=0) + edges)
        if np.linalg.norm(np.cross(t, normal), axis=1).min() < 0.25:
            raise ValueError(f"Rolled border folds across its plane at {label}")
        v = unit(np.cross(t, normal))
        u = np.cross(v, t)
        a, b = oval(count).T
        rings = path[:, None] + radius * (a[:, None] * u[:, None] + b[:, None] * v[:, None])
        self.patch(mat, rings, ring=True, loop=True, label=label)

    def pipe(self, mat, path, radius, count=24, step=0, caps=True, label=""):
        q = np.asarray(path, float)
        lengths = arc(q)
        if not np.all(np.diff(lengths) > 0):
            raise ValueError(f"Zero path interval in {self.name} {label}")
        r = np.broadcast_to(radius, len(q))
        tangent = None
        if step and len(q) > 2:
            # Preserve each control ring. Distribute samples within its
            # span to avoid nearly coincident rings on opposite sides of a knot.
            pieces = [
                np.linspace(a, b, int((b - a) / step) + 2, endpoint=False)
                for a, b in zip(lengths[:-1], lengths[1:], strict=True)
            ]
            t = np.concatenate([*pieces, lengths[-1:]])
            curve = CubicSpline(lengths, q, axis=0, bc_type="natural")
            q, tangent = curve(t), curve(t, 1)
            r = PchipInterpolator(lengths, r)(t)
        u, v = path_frame(q, tangent)
        x, y = oval(count).T
        rings = q[:, None] + r[:, None, None] * (x[:, None] * u[:, None] + y[:, None] * v[:, None])
        # Parallel transport defines the winding locally, including U bends.
        self.patch(mat, rings, ring=True, label=label)
        if caps:
            self.fan(mat, rings[0], True, label, 192)
            self.fan(mat, rings[-1], False, label, 213)

    def turn(self, mat, center, axis, profile, count=72, caps=True, closed=False, label=""):
        """Axisymmetric envelope with (axial coordinate, radius) profile."""
        u, v, w = along(axis)
        z, r = np.asarray(profile, float).T
        if (r <= 0).any():
            raise ValueError("Use a planar cap for a center point")
        x, y = oval(count).T
        rings = (
            np.asarray(center) + z[:, None, None] * w + r[:, None, None] * (x[:, None] * u + y[:, None] * v)
        )
        if closed:
            self.patch(mat, rings, ring=True, loop=True, label=label)
        else:
            self.skin(mat, rings, caps, label)

    def torus(self, mat, center, axis, radius, wire, count=96, segments=16, label=""):
        t = np.arange(segments) * 2 * np.pi / segments
        self.turn(
            mat,
            center,
            axis,
            np.c_[wire * np.sin(t), radius + wire * np.cos(t)],
            count=count,
            closed=True,
            label=label,
        )

    def batches(self, key):
        grouped = defaultdict(list)
        for material, p, f, label, light in self.items:
            grouped[material, f.shape[1]].append((p, f, label, light))
        for (material, _), items in sorted(grouped.items()):
            p = np.vstack([item[0] for item in items])
            offset = np.cumsum([0] + [len(item[0]) for item in items[:-1]])
            f = np.vstack([item[1] + start for item, start in zip(items, offset, strict=True)])
            labels = [[label, len(q), len(t)] for q, t, label, _ in items]
            yield Surface(key, material, Mesh(p, None, f), np.concatenate([v[-1] for v in items])), labels


@dataclass
class Studio:
    pieces: dict = field(default_factory=dict)

    def part(self, key, name, layer, note, offset, *sources):
        if key in self.pieces or not note or not sources:
            raise ValueError(f"Invalid or repeated part {key}")
        self.pieces[key] = Piece(name, layer, note, offset, sources)
        return self.pieces[key]
