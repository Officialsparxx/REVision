"""Parametric patch tools. Preserve the source quads and closed seams."""

from collections import defaultdict

import numpy as np

from .datums import HUB


def xyz(a, b, c):
    return np.stack(np.broadcast_arrays(a, b, c), axis=-1).astype(float)


def mix(a, b, t):
    return a + (b - a) * t


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def bell(x):
    return np.exp(-x * x)


def curve(*points):
    """Shape-preserving cubic section, as in app/coach/surfaces.mjs."""
    x, y = np.array(points, float).T
    h = np.diff(x)
    if np.any(h <= 0):
        raise ValueError("Section stations must increase")
    d = np.diff(y) / h
    a, b = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    slopes = np.zeros_like(x)
    slopes[0], slopes[-1] = d[0], d[-1]
    k = d[1:] * d[:-1] > 0
    slopes[1:-1][k] = (a[k] + b[k]) / (a[k] / d[:-1][k] + b[k] / d[1:][k])

    def sample(v):
        v = np.clip(v, x[0], x[-1])
        i = np.searchsorted(x[1:-1], v)
        t = (v - x[i]) / h[i]
        return mix(y[i], y[i + 1], t * t * (3 - 2 * t)) + h[i] * t * (1 - t) * (
            (1 - t) * slopes[i] - t * slopes[i + 1]
        )

    return sample


def span(a, b, n):
    return np.linspace(a, b, n + 1)


def turns(n):
    return np.arange(n) * (2 * np.pi / n)


def oval(u, v, a, b, power=2, n=96):
    # Constant polar direction, so even the axes of a rounded rectangle
    # are sampled finely. Angles here are in the scaled ellipse plane.
    c, s = np.cos(turns(n)), np.sin(turns(n))
    f = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
    return np.stack((u + a * c * f, v + b * s * f), axis=-1)


def unit(p):
    return p / np.maximum(np.linalg.norm(p, axis=-1, keepdims=True), 1e-14)


def tube(path, r, closed=False, count=10):
    """Sweep a round bead along a path using a stable reference direction."""
    p = np.asarray(path)
    d = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0))
    e = np.eye(3)[abs(d).max(axis=0).argmin()]
    a = unit(np.cross(d, e))
    b = np.cross(d, a)
    t = turns(count)[:, None]
    return p[:, None] + r * (a[:, None] * np.cos(t) + b[:, None] * np.sin(t))


class Assembly:
    """Collect by part and finish. Reflect only explicitly paired parts."""

    def __init__(self):
        self.data = defaultdict(list)

    def add(self, name, finish, p, f, paired):
        p = p.reshape(-1, 3) - [0.0, 0.0, HUB]
        if not np.isfinite(p).all():
            raise ValueError(name)
        if paired:
            self.data[name + ".L", finish, f.shape[1]].append((p, f))
            self.data[name + ".R", finish, f.shape[1]].append((p * [-1, 1, 1], f[:, ::-1]))
        else:
            self.data[name, finish, f.shape[1]].append((p, f))

    def patch(self, name, finish, p, outward=None, *, paired=True, loop=False, wrap=False, flip=False):
        """Rows × columns. loop closes columns, wrap closes rows."""
        p = np.asarray(p, float)
        m, n, _ = p.shape
        ids = np.arange(m * n).reshape(m, n)
        if loop:
            ids = np.c_[ids, ids[:, 0]]
        if wrap:
            ids = np.vstack((ids, ids[0]))
        f = np.stack((ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]), axis=-1).reshape(-1, 4)
        if outward is not None:
            a, b, c, d = p.reshape(-1, 3)[f].transpose(1, 0, 2)
            flip = np.sum(np.cross(c - a, d - b) * outward) < 0
        self.add(name, finish, p, f[:, ::-1] if flip else f, paired)

    def bead(self, name, finish, p, r, *, paired=True, closed=False, count=10):
        self.patch(name, finish, tube(p, r, closed, count), paired=paired, loop=True, wrap=closed, flip=True)

    def face(self, name, finish, p, outward, *, paired=True):
        """A convex cap. Keep the centre unique instead of a collapsed quad."""
        i = np.arange(len(p))
        f = np.c_[np.full(len(p), len(p)), i, np.roll(i, -1)]
        p = np.vstack((p, p.mean(0)))
        a, b, c = p[f].transpose(1, 0, 2)
        if np.sum(np.cross(b - a, c - a) * outward) < 0:
            f = f[:, ::-1]
        self.add(name, finish, p, f, paired)

    def rows(self):
        for key, pieces in self.data.items():
            offsets = np.cumsum([0] + [len(p) for p, _ in pieces[:-1]])
            yield (
                key,
                np.vstack([p for p, _ in pieces]),
                np.vstack([f + i for (_, f), i in zip(pieces, offsets)]),
            )
