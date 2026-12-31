"""Outlines in one view, as signed distances on the surface and as points placed back on it.

Views: side (Y, Z), front and rear (X, Z), top (X, Y). Three more views unroll the
surface: nose and tail around the vertical axis (length, Z), lid around the car's
width (X, length). They keep an outline true where it wraps around a corner.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d

from .mesh import Mesh, clip, grid, oriented, outward, unit
from .shape import Field, _march, cast, normals, settle


def poly(points):
    p = sh.make_valid(sh.Polygon(points))
    return max(p.geoms, key=lambda g: g.area) if p.geom_type != "Polygon" else p


def half(points):
    """Half outline in a view, closed well past the centre plane so insets do not reach it."""
    points = np.asarray(points, dtype=float)
    return poly(np.vstack([[[-250, points[0, 1]]], points, [[-250, points[-1, 1]]]]))


def ahead(p):
    return -250 - p[:, 1]


def behind(p):
    return p[:, 1] - 3150


def outboard(p):
    return np.abs(p[:, 0]) - 430


def soft(p, r):
    """Round both inside and outside corners."""
    p = p.buffer(-r).buffer(2 * r).buffer(-r)
    return max(p.geoms, key=lambda g: g.area) if p.geom_type != "Polygon" else p


def fair(points, closed=True, corner=45.0, blur=0.0, step=3.0):
    """Smooth line through sparse readings. Turns sharper than the corner angle stay sharp.

    blur evens out hand readings over about that length in mm.
    """
    p = np.asarray(points, dtype=float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 0.3]]
    if closed and np.linalg.norm(p[0] - p[-1]) < 0.3:
        p = p[:-1]
    n = len(p)
    a, b = unit(p - np.roll(p, 1, axis=0)), unit(np.roll(p, -1, axis=0) - p)
    sharp = (a * b).sum(1) < np.cos(np.radians(corner))
    if not closed:
        sharp[[0, -1]] = True
    at = np.flatnonzero(sharp)
    loop = not len(at)
    if loop:
        # Overlap the ends by four points, then keep one full turn.
        spans = [np.arange(-4, n + 5) % n]
    else:
        spans = [np.arange(i, j + 1) % n for i, j in zip(at, np.r_[at[1:], at[0] + n] if closed else at[1:])]
    out = []
    for k in spans:
        q = p[k]
        t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(q, axis=0), axis=1)))]
        if len(q) > 2:
            u = np.linspace(0, t[-1], int(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / step) + 8)
            u = np.unique(np.r_[u, t[[4, -5]]]) if loop else u
            line = CubicSpline(t, q)(u)
        else:
            u, line = t, q
        if loop:
            line = line[(u >= t[4] - 1e-9) & (u < t[-5] - 1e-9)]
        if blur and len(line) > 3:
            line = _even(line, blur, loop)
        out.append(line if loop or (not closed and k[-1] == n - 1) else line[:-1])
    return np.vstack(out)


def _even(line, blur, loop):
    """Gaussian average along a line of points. Open ends stay in place."""
    if loop:
        line = np.vstack([line, line[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    m = max(int(s[-1] / 2), 8)
    u = np.linspace(0, s[-1], m + 1)
    q = np.stack([np.interp(u, s, line[:, i]) for i in range(2)], axis=1)
    size = blur / (s[-1] / m)
    if loop:
        return gaussian_filter1d(q[:-1], size, axis=0, mode="wrap")
    pad = min(int(4 * size) + 1, m)
    q = np.vstack([2 * q[0] - q[pad:0:-1], q, 2 * q[-1] - q[-2 : -pad - 2 : -1]])
    return gaussian_filter1d(q, size, axis=0)[pad:-pad]


class Roll:
    """Angle around an inner axis, measured as length along one reference section."""

    def __init__(self, centre, zero, turn, keep, at, span):
        self.centre, self.zero, self.turn = (np.array(v, dtype=float) for v in (centre, zero, turn))
        self.keep = keep
        self.angle = np.radians(np.linspace(*span, 241))
        p = self.points(self.angle, np.full(241, float(at)))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        self.length = s - np.interp(0, self.angle, s)

    def points(self, angle, kept):
        c = np.tile(self.centre, (len(angle), 1))
        c[:, self.keep] = kept
        return _march(c, 1000 * (np.cos(angle)[:, None] * self.zero + np.sin(angle)[:, None] * self.turn), 1.15)

    def flat(self, p):
        q = p * [1, 1, 1] - self.centre
        q[:, 0] = np.abs(p[:, 0]) - self.centre[0]
        return np.interp(np.arctan2(q @ self.turn, q @ self.zero), self.angle, self.length)

    def lift(self, s, kept):
        return self.points(np.interp(s, self.length, self.angle), kept)


ROLLS = {
    "nose": Roll((0, -205, 0), (0, -1, 0), (1, 0, 0), 2, 280, (0, 100)),
    "tail": Roll((0, 3230, 0), (0, 1, 0), (1, 0, 0), 2, 545, (0, 122)),
    "lid": Roll((0, 3400, 300), (0, 0, 1), (0, 1, 0), 0, 0, (-62, 84)),
}


def flat(p, view):
    p = np.asarray(p, dtype=float)
    if view in ROLLS:
        s = ROLLS[view].flat(p)
        return np.c_[np.abs(p[:, 0]), s] if view == "lid" else np.c_[s, p[:, 2]]
    u = p[:, 1] if view == "side" else np.abs(p[:, 0])
    return np.c_[u, p[:, 1] if view == "top" else p[:, 2]]


def lift(points, view):
    """Place points of a view on the left half of the surface."""
    a, b = np.asarray(points, dtype=float).T
    if view == "lid":
        return ROLLS[view].lift(b, a)
    if view in ROLLS:
        return ROLLS[view].lift(a, b)
    o = np.zeros_like(a)
    if view == "side":
        return cast(np.c_[o, a, b], 0, 1)
    if view == "top":
        return cast(np.c_[a, b, o], 2, 1)
    return cast(np.c_[a, o, b], 1, -1 if view == "front" else 1)


class Region:
    """Signed distance to an outline in one view. Positive inside."""

    def __init__(self, polygon, view, where=None, step=3.0):
        self.field, self.view, self.where = Field(polygon, pad=90, step=step), view, where

    def __call__(self, p):
        d = self.field(*flat(p, self.view).T)
        return np.minimum(d, self.where(p)) if self.where else d


def lattice(polygon, view, step, where=None):
    """Regular mesh on the surface inside an outline, for parts that need fine relief."""
    low, high = np.array(polygon.bounds[:2]), np.array(polygon.bounds[2:])
    step = np.array(step, dtype=float)
    u, v = (np.arange(int((h - a) / s) + 4) * s + a - s for a, h, s in zip(low, high, step))
    uv = np.stack(np.meshgrid(u, v, indexing="ij"), axis=-1)
    p = lift(uv.reshape(-1, 2), view)
    m = grid(p.reshape(*uv.shape[:2], 3))
    return clip(oriented(Mesh(m.p, normals(m.p), m.t)), Region(polygon, view, where, float(step.min())))


def ring(polygon, step):
    """Evenly spaced points around an outline."""
    n = max(int(polygon.exterior.length / step), 12)
    return sh.get_coordinates(sh.line_interpolate_point(polygon.exterior, np.arange(n) / n, normalized=True))


def bead(polygon, view, middle, width, height, sink=1.5, step=5.0, turns=9):
    """Half-round strip around an outline. Its distances run along the surface."""
    p = lift(ring(polygon, step), view)
    n = normals(p)
    out = unit(np.cross(np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0), n))
    if sh.contains_xy(polygon, flat(p + 3 * out, view)).mean() > 0.5:
        out = -out
    rows = []
    for a in np.linspace(0, np.pi, turns):
        q = settle(p + out * (middle - width / 2 * np.cos(a)), 3)
        rows.append(q + normals(q) * (height * np.sin(a) - sink))
    m = grid(np.stack(rows), closed=True)
    centre = settle(p + out * middle, 3)
    return outward(m, np.tile(np.vstack([centre, centre[:1]]) - 4 * normals(np.vstack([centre, centre[:1]])), (turns, 1)))
