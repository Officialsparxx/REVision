"""Millimetre face geometry. +u reads to the right, +v up, +d faces the occupants."""

from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
import shapely as sh


def unit(v):
    return np.array(v) / np.linalg.norm(v)


def rounded(x, y, w, h, r, n=8):
    """Counterclockwise rounded rectangle. Radii run from upper right around the face."""
    r = np.minimum(np.broadcast_to(r, 4), min(w, h) * 0.499)
    corners = []
    for i, (dx, dy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        t = np.linspace(i, i + 1, n) * np.pi / 2
        corners.append(
            np.column_stack(
                [x + dx * (w / 2 - r[i]) + r[i] * np.cos(t), y + dy * (h / 2 - r[i]) + r[i] * np.sin(t)]
            )
        )
    return np.vstack(corners)


def circle(x, y, radius, n=64):
    t = np.arange(n) * 2 * np.pi / n
    return np.column_stack([x + radius * np.cos(t), y + radius * np.sin(t)])


@dataclass
class Surface:
    name: str
    finish: str
    points: np.ndarray
    faces: np.ndarray
    channel: str | None = None


@lru_cache(maxsize=512)
def triangles(region):
    if not region.is_valid:
        raise ValueError(sh.is_valid_reason(region))
    tris = sh.constrained_delaunay_triangles(region)
    coords = sh.get_coordinates(sh.orient_polygons(tris)).reshape(-1, 4, 2)[:, :3]
    points, indices = np.unique(coords.reshape(-1, 2), axis=0, return_inverse=True)
    return points, indices.reshape(-1, 3)


@dataclass
class Face:
    origin: np.ndarray
    right: np.ndarray
    up: np.ndarray
    normal: np.ndarray
    surfaces: list = field(default_factory=list)

    @contextmanager
    def channel(self, name):
        """Bind all patches of a component, including lettering, to one control."""
        start = len(self.surfaces)
        yield
        for surface in self.surfaces[start:]:
            if surface.channel is not None:
                raise ValueError(f"Surface {surface.name} has more than one control")
            surface.channel = name

    def at(self, u, v, depth=0):
        return self.origin + np.stack(np.broadcast_arrays(u, v, depth), axis=-1) @ np.array(
            [self.right, self.up, self.normal]
        )

    def offset(self, u, v, depth=0, degrees=0):
        c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
        return Face(
            self.at(u, v, depth),
            self.right * c + self.up * s,
            self.up * c - self.right * s,
            self.normal,
            self.surfaces,
        )

    def flat(self, name, finish, polygon, depth, holes=(), reverse=False):
        region = sh.Polygon(polygon, holes) if not isinstance(polygon, sh.Geometry) else polygon
        xy, indices = triangles(region)
        pts = self.at(*xy.T, depth)
        self.surfaces.append(Surface(name, finish, pts, indices[:, ::-1] if reverse else indices))

    def stroke(self, name, finish, path, depth, width, loop=False):
        line = sh.LinearRing(path) if loop else sh.LineString(path)
        self.flat(name, finish, line.buffer(width / 2, quad_segs=3), depth)

    def loft(self, name, finish, planes, reverse=False):
        rings = np.array([self.at(*p.T, h) for h, p in planes])
        rows, count, _ = rings.shape
        a = np.arange(rows * count).reshape(-1, count)[:-1]
        b = np.roll(a, -1, axis=1)
        q = np.stack([a, b, b + count, a + count], axis=-1).reshape(-1, 4)
        self.surfaces.append(Surface(name, finish, rings.reshape(-1, 3), q[:, ::-1] if reverse else q))

    def key(self, name, finish, x, y, w, h, r, back, front, edge=0.5, holes=()):
        """Separate skin and shoulder normals preserve planar labels at grazing angles."""
        edge = min(edge, (front - back) * 0.47, min(w, h) * 0.29)

        def ring(cut):
            return rounded(x, y, w - 2 * cut, h - 2 * cut, np.maximum(0.07, np.array(r) - cut), 6)

        tip = ring(edge)
        self.loft(
            name,
            finish,
            [
                (back, ring(0.12 * edge)),
                (front - edge, ring(0)),
                (front - edge * 0.31, ring(0.21 * edge)),
                (front - edge * 0.06, ring(0.59 * edge)),
                (front, tip),
            ],
        )
        self.flat(name, finish, tip, front, holes)
        self.flat(name, finish, ring(0.12 * edge), back, reverse=True)

    def revolve(self, name, finish, x, y, profile, n=54):
        self.loft(name, finish, [(depth, circle(x, y, r, n)) for depth, r in profile])

    def cap(self, name, finish, x, y, r, back, front, edge=0.35, n=48):
        e = min(edge, 0.55 * r, 0.48 * (front - back))
        self.revolve(
            name,
            finish,
            x,
            y,
            [
                (back, r - 0.2 * e),
                (front - e, r),
                (front - 0.3 * e, r - 0.22 * e),
                (front - 0.05 * e, r - 0.63 * e),
                (front, r - e),
            ],
            n,
        )
        self.flat(name, finish, circle(x, y, r - e, n), front)

    def print(self, text, u, v, d, height=2.6, width=0.64, finish="ivory", weight=0.128, name="Legends"):
        from .typeface import lettering

        pos, idx = lettering(text, height, width, weight)
        self.surfaces.append(
            Surface(name + " · " + text, finish, self.at(u + pos[:, 0], v + pos[:, 1], d), idx)
        )
