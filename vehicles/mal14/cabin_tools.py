"""Local sketch planes for the visible cabin furniture and small trim.

The axes in each function start from the common front axle datum with Z
measured from the assumed road, just as in the body lofts. Positive depth
on a panel faces its viewer. All section dimensions are drawing estimates.
"""

import numpy as np
import shapely as sh

from .geometry import angles, mix, outline, oval, rounded, span, xyz
from .openings import polygon


def frontal(u, v, d=0):
    """Look forward from the rear seat. Positive u is passenger side."""
    return xyz(-u, d, v)


def plan(u, v, d=0):
    """Look down at a plan drawing with its nose up."""
    return xyz(-u, -v, d)


def smooth_square(theta, power):
    cs, sn = np.cos(theta), np.sin(theta)
    x = np.sign(cs) * abs(cs) ** (2 / power)
    y = np.sign(sn) * abs(sn) ** (2 / power)
    return x, y


def section(count, power):
    """Superellipse with extra samples close to its four axis crossings."""
    # Smooth angular redistribution ensures even spacing where a high
    # exponent would leave a long unsampled flat.
    t = angles(count)
    c, s = np.cos(t), np.sin(t)
    inv = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
    return c * inv, s * inv


def contour(x, y, w, h, corner):
    return rounded(
        [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)],
        corner,
        6,
    )


def rect(x, y, w, h, corner=2):
    return polygon(contour(x, y, w, h, corner))


def loft(m, layer, name, mat, rings, front, *, paired=False, flip=False, caps=True):
    m.grid(layer, name, mat, np.stack(rings), loop=True, paired=paired, flip=flip)
    if caps:
        m.cap(layer, name, mat, rings[0], -np.asarray(front), paired=paired)
        m.cap(layer, name, mat, rings[-1], front, paired=paired)


def cushion(
    m,
    layer,
    name,
    mat,
    profiles,
    *,
    power=3.6,
    paired=False,
    count=80,
    frame=None,
    front=(0, 0, 1),
    flip=True,
):
    """Loft annular sections (center x, y, z, half width, half depth)."""
    c, s = section(count, power)
    rings = []
    for x, y, z, a, b in profiles:
        u, v = x + a * c, y + b * s
        rings.append(frame(u, v, z) if frame else xyz(u, v, z))
    loft(m, layer, name, mat, rings, front, paired=paired, flip=flip)


class Panel:
    def __init__(self, model, layer, fn=frontal, *, paired=False, flip=False):
        self.m = model
        self.layer = layer
        self.fn = fn
        self.paired = paired
        self.flip = flip

    def surface(self, name, mat, region, d, pitch=5):
        self.m.sheet(
            self.layer,
            name,
            mat,
            region,
            lambda u, v: self.fn(u, v, d),
            pitch,
            paired=self.paired,
            flip=self.flip,
        )

    def edge(self, name, mat, region, d0, d1, step=4):
        for part in sh.get_parts(region):
            for ring in sh.get_rings(sh.orient_polygons(part)):
                pts = sh.get_coordinates(sh.segmentize(ring, step))[:-1]
                self.m.grid(
                    self.layer,
                    name,
                    mat,
                    np.stack([self.fn(*pts.T, d) for d in (d0, d1)]),
                    loop=True,
                    paired=self.paired,
                    flip=(d1 > d0) != self.flip,
                )

    def inlay(self, name, mat, region, depth, rise, pitch=4):
        self.edge(name, mat, region, depth, depth + rise, pitch)
        self.surface(name, mat, region, depth + rise, pitch)

    def pad(self, name, mat, x, y, w, h, d, *, r=2, height=3, bevel=0.5):
        """A raised rectangular key or cover, with a gently eased front rim."""
        b = min(bevel, min(w, h) * 0.14, height * 0.74, r * 0.83)
        q = []
        for inset, depth in ((0, d - height), (0, d - b), (0.22 * b, d - 0.27 * b), (b, d)):
            uv = contour(x, y, w - 2 * inset, h - 2 * inset, r - inset * 0.75)
            q.append(self.fn(*uv.T, depth))
        self.m.grid(self.layer, name, mat, np.stack(q), loop=True, paired=self.paired, flip=not self.flip)
        k = len(q[-1])
        i = np.arange(k, dtype=np.int32)
        f = np.c_[np.full_like(i, k), i, np.roll(i, -1)]
        self.m.add(
            self.layer, name, mat, np.vstack((q[-1], self.fn(x, y, d))), f, paired=self.paired, flip=self.flip
        )

    def circle(self, name, mat, x, y, profile, *, n=56, cap=True):
        """Revolve a radial section around a visible control axis."""
        c, s = section(n, 2)
        rings = [self.fn(x + c * r, y + s * r, h) for r, h in profile]
        if len(profile) > 1:
            self.m.grid(
                self.layer, name, mat, np.stack(rings), loop=True, paired=self.paired, flip=not self.flip
            )
        if cap:
            i = np.arange(n, dtype=np.int32)
            self.m.add(
                self.layer,
                name,
                mat,
                np.vstack((rings[-1], self.fn(x, y, profile[-1][1]))),
                np.c_[np.full_like(i, n), i, np.roll(i, -1)],
                paired=self.paired,
                flip=self.flip,
            )

    def stroke(self, name, mat, path, d, radius=1, *, closed=False, n=8):
        self.m.bead(
            self.layer,
            name,
            mat,
            self.fn(*np.asarray(path).T, d),
            radius,
            paired=self.paired,
            closed=closed,
            n=n,
        )

    def border(self, name, mat, region, d, radius=1.3, *, step=4):
        self.stroke(name, mat, outline(region, step), d, radius, closed=True)

    def arc(self, name, mat, x, y, r, d, *, start=0, end=360, size=0.75, n=60):
        full = end - start == 360
        t = angles(n) if full else np.deg2rad(span(start, end, n))
        self.stroke(name, mat, np.c_[x + r * np.cos(t), y + r * np.sin(t)], d, size, closed=full)

    def dots(self, name, mat, centers, radius, d, n=8):
        """Small face details drawn as disc fans in a single indexed patch."""
        x, y = np.array(centers).T
        circ = oval(0, 0, radius, radius, n=n)
        a, b = np.vstack((circ, [0, 0])).T
        p = self.fn(x[:, None] + a[None, :], y[:, None] + b[None, :], d)
        idx = np.arange(n, dtype=np.int32)
        f = np.c_[np.full_like(idx, n), idx, np.roll(idx, -1)][None, :, :]
        f = f + np.arange(len(centers), dtype=np.int32)[:, None, None] * (n + 1)
        self.m.add(self.layer, name, mat, p, f.reshape(-1, 3), paired=self.paired, flip=self.flip)


def beads(m, layer, name, mat, guide, r, *, paired=False, steps=48):
    """Regular small upholstery stitches along a 3D seam."""
    n = len(guide)
    distance = np.r_[0, np.linalg.norm(np.diff(guide, axis=0), axis=1).cumsum()]
    a = np.linspace(0, distance[-1], steps + 1)
    ticks = mix(a[:-1, None], a[1:, None], np.array([0, 0.61]))
    pts = np.stack([np.interp(ticks, distance, guide[:, axis]) for axis in range(3)], axis=2)
    if n < 2 or np.min(np.linalg.norm(pts[:, 0] - pts[:, 1], axis=1)) <= 0:
        raise ValueError("Check upholstery path")
    # Adjacent bars are separate. No hidden return across the upholstery.
    tangent = pts[:, 1] - pts[:, 0]
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    aux = np.eye(3)[np.argmin(abs(tangent), axis=1)]
    ca = np.cross(tangent, aux)
    ca /= np.linalg.norm(ca, axis=1, keepdims=True)
    cb = np.cross(tangent, ca)
    t = angles(6)[None, :, None]
    v = pts[:, :, None, :] + r * (ca[:, None] * np.cos(t) + cb[:, None] * np.sin(t))[:, None]
    i = np.arange(6)
    j = (i + 1) % 6
    f = np.c_[i, j, j + 6, i + 6][None, :, :] + (12 * np.arange(steps))[:, None, None]
    m.add(layer, name, mat, v, f.reshape(-1, 4).astype(np.int32), paired=paired)
