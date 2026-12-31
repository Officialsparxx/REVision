"""Building blocks for panels, lamps and trim, for any car's Surface.

Wall depths, radii and everything behind an opening are visual estimates. Dark backings
only stop the view through the car.
"""

import numpy as np
import shapely as sh
from scipy.ndimage import gaussian_filter, spline_filter

from .mesh import EMPTY, Mesh, channel, clip, cut, edge_frame, grid, hem  # isort: skip
from .mesh import join, oriented, refine, ribbon, rim, shaded, split, unit  # isort: skip
from .surface import Field, sampled, smooth

# Copies of a part to keep: 1 as built, -1 mirrored to the other side of the car.
BOTH, BUILT, MIRRORED = (1, -1), (1,), (-1,)

# Linear colour, metalness, roughness. The viewer already knows most of these names.
PALETTE = {
    "paint": [[0.337, 0.015, 0.035], 0.54, 0.235],
    "solar": [[0.012, 0.031, 0.042], 0.3, 0.178],
    "outerlens": [[0.80, 0.84, 0.86], 0.0, 0.12],
    "candy": [[0.42, 0.006, 0.010], 0.05, 0.16],
    "citrine": [[0.74, 0.146, 0.004], 0.05, 0.2],
    "lampred": [[0.36, 0.006, 0.010], 0.15, 0.3],
    "lampdark": [[0.075, 0.006, 0.010], 0.1, 0.34],
    "signal": [[0.74, 0.146, 0.004], 0.05, 0.3],
    "chrome": [[0.72, 0.74, 0.76], 0.95, 0.183],
    "alloy": [[0.56, 0.58, 0.60], 0.82, 0.29],
    "steel": [[0.20, 0.21, 0.22], 0.7, 0.45],
    "cast": [[0.33, 0.33, 0.33], 0.75, 0.42],
    "tire": [[0.021, 0.024, 0.027], 0.0, 0.86],
    "trim": [[0.016, 0.017, 0.019], 0.05, 0.55],
    "seal": [[0.018, 0.019, 0.021], 0.05, 0.34],
    "gloss": [[0.010, 0.011, 0.013], 0.05, 0.13],
    "liner": [[0.009, 0.012, 0.015], 0.0, 0.95],
    "white": [[0.75, 0.75, 0.72], 0.0, 0.5],
}


class Kit:
    """Finished parts as (group, material, mesh, copies)."""

    def __init__(self, surface, below):
        self.surface, self.below = surface, below
        self.rows, self.wide, self.sheets = [], [], []

    def add(self, name, mat, mesh, copies=BOTH):
        if len(mesh.t):
            self.rows.append((name, mat, mesh, copies))

    def arch(self, p):
        """Free lower edge: wheel arches, rocker and bumper bottoms."""
        return (np.abs(self.below(p)) < 2.5) & (p[:, 2] < 420) & (np.abs(p[:, 0]) > 300)

    def panel(self, name, mesh, mat="paint", depth=13.0, radius=1.5, copies=BOTH):
        """Sheet with rolled edges. Seams get a dark channel, free edges a wider flange."""

        def owner(p):
            """0 for a seam, 1 for a free lower edge, then one number per bumper opening."""
            k = np.where(self.arch(p), 1, 0)
            for i, (hole, *_) in enumerate(self.wide):
                k = np.where(np.abs(hole(p)) < 1.5, i + 2, k)
            return k

        self.add(name, mat, mesh, copies)
        self.sheets.append((name, mesh))
        # Flanges follow the plain body, not the small ledges and mouldings on it.
        inner = lambda p: -self.surface.normals(p)  # noqa: E731
        self.add(name, mat, hem(mesh, depth, radius, lambda p: owner(p) == 0, inner), copies)
        self.add(name, "liner", channel(mesh, depth, radius, keep=lambda p: owner(p) == 0, along=inner), copies)
        self.add(name, mat, hem(mesh, 22.0, 3.0, lambda p: owner(p) == 1, inner), copies)
        for i, (_, wide, deep, along) in enumerate(self.wide):
            self.add(name, mat, hem(mesh, deep, wide, lambda p, i=i: owner(p) == i + 2, along, 6), copies)


class Soft(Field):
    """Blurred signed distance with smooth slopes, for free-form parts."""

    def __init__(self, polygon, blur=5.0, step=2.0, pad=60):
        super().__init__(polygon, pad, step)
        self.values = spline_filter(gaussian_filter(self.values, blur / step), order=3, mode="nearest")

    def __call__(self, u, v):
        at = np.stack([(u - self.origin[0]) / self.step, (v - self.origin[1]) / self.step])
        return sampled(self.values, at)


def upright(polygon, y, sign, step=6.0):
    """Flat face at one station, facing along sign times Y."""
    a, b, c, d = polygon.bounds
    x, z = (np.linspace(lo - 2, hi + 2, int((hi - lo) / step) + 3) for lo, hi in ((a, c), (b, d)))
    q = np.stack(np.meshgrid(x, z, indexing="ij"), axis=-1)
    m = grid(np.stack([q[..., 0], np.full(q.shape[:2], float(y)), q[..., 1]], axis=-1))
    n = np.tile([0.0, sign, 0.0], (len(m.p), 1))
    field = Field(polygon, 20, 1.5)
    return clip(oriented(Mesh(m.p, n, m.t)), lambda p: field(p[:, 0], p[:, 2]))


def by_side(mesh, d):
    """Both sides of a line without a gap."""
    for _ in range(2):
        value = d(mesh.p)
        mesh = refine(mesh, (np.abs(value[mesh.t]) < 6).any(1) & (np.ptp(value[mesh.t], axis=1) > 2.5))
    m, side = cut(mesh, d(mesh.p))
    return tuple(Mesh(m.p, m.n, m.t[side * k > 0]).compact() for k in (1, -1))


def between(face, front, back):
    """Side walls that join the rim of a patch in two positions. They face inward."""
    local, _, _, out = edge_frame(face)
    used = np.unique(rim(face))
    return ribbon(local, [front[used], back[used]], [-out, -out])


def flap_handle(kit, name, panel, outline, cup, lock=None):
    """Oval pull: a raised ring, a recessed cup and a flat lever across its upper half."""
    if not len(panel.t) or panel.p[:, 1].min() > outline.bounds[0] or panel.p[:, 1].max() < outline.bounds[2]:
        return panel
    s = kit.surface
    where = lambda p: np.abs(p[:, 0]) - 430  # noqa: E731
    _, panel = split(panel, s.region(outline, "side", where, 2.0), 3.0)
    ring, bowl = Soft(outline, 1.5, 1.0, 40), Soft(cup, 1.5, 1.0, 40)
    m = s.lattice(outline.buffer(-0.6), "side", (2.0, 2.0), where)
    middle = (cup.bounds[1] + cup.bounds[3]) / 2
    m, under = by_side(m, lambda p: p[:, 2] - middle + 0.4)
    for part, lower in ((m, False), (under, True)):
        y, z = part.p[:, 1], part.p[:, 2]
        rise = 3.0 * smooth(ring(y, z) / 4) * (1 - smooth(bowl(y, z) / 4))
        if lower:
            deep = -26 * smooth(bowl(y, z) / 14) ** 0.8
        else:
            # The lever covers the upper half and leans in a little toward its free edge.
            deep = -(2.0 + 5.0 * smooth((middle + 16 - z) / 16)) * smooth(bowl(y, z) / 3)
        kit.add(name, "paint", shaded(part.moved(rise + deep)))
    # Short dark wall between the lever's edge and the cup.
    a, b, c, d = cup.bounds
    y = np.linspace(a + 5, c - 5, 40)
    edge = s.lift(np.c_[y, np.full(40, middle)], "side")
    n = s.normals(edge)
    kit.add(name, "liner", grid(np.stack([edge - 7 * n, edge - 26 * n])))
    if lock is not None:
        from .mesh import tube

        at = s.lift([lock], "side")[0]
        axis = s.normals(at[None])[0]
        kit.add(name, "steel", tube(at + axis * np.array([[-20.0], [-16.0], [-15.2], [-15.0]]), [8.5, 8.5, 7.6, 0.3], 24))
    return panel


# ---- wheels ---------------------------------------------------------------------------


def revolve(profile, n=108, flip=False):
    """Turn a profile of (outward position, radius) around the axle."""
    profile = np.array(profile, dtype=float)
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    rows = np.stack([np.repeat(profile[:, :1], n, 1), profile[:, 1:] * np.cos(a), profile[:, 1:] * np.sin(a)], axis=-1)
    return grid(rows, flip=flip, closed=True)


def rounded(profile, step=5.0):
    """Resample a profile so revolved normals change only near its corners."""
    p = np.array(profile, dtype=float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.unique(np.r_[np.linspace(0, d[-1], int(d[-1] / step) + 2), d])
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def tread(mesh, radius, pitches=78):
    """Cuts across the ribs, slanted and staggered. A generic pattern, not that of a certain tire."""
    p, r = mesh.p, np.hypot(mesh.p[:, 1], mesh.p[:, 2])
    way, x = np.arctan2(p[:, 2], p[:, 1]), np.abs(p[:, 0])
    # Shoulder blocks are cut deep, the ribs between them carry fine slits.
    turn = pitches * way / (2 * np.pi) + np.where(p[:, 0] < 0, 0.5, 0.0)
    shoulder = smooth((x - 50) / 3) * (1 - smooth((x - 97) / 8))
    middle = 1 - smooth((x - 44) / 2)
    off = lambda q: np.abs((q + 0.5) % 1 - 0.5) * 2 * np.pi * radius / pitches  # noqa: E731
    deep = 5.0 * shoulder * (1 - smooth((off(turn + x / 160) - 1.2) / 1.8)) + 2.2 * middle * (1 - smooth((off(turn + 0.5 + p[:, 0] / 90) - 0.5) / 1.6))
    deep = deep * smooth((r - (radius - 6)) / 3)
    k = (1 - deep / r)[:, None]
    return shaded(Mesh(np.c_[p[:, 0], p[:, 1:] * k], mesh.n, mesh.t))


def tire(width, radius, rim_radius, bead, lip, turns=108):
    """Tire section with five plain ribs."""
    w, r = width / 2, radius
    a = [(-bead + 14, lip - 2), (-bead + 1, lip - 3), (-bead - 7, lip + 4), (-w + 5, rim_radius + 38), (-w, rim_radius + 62),
         (-w + 3, rim_radius + 92), (-w + 14, r - 18), (-w + 23, r - 7), (-w + 36, r - 2)]  # fmt: skip
    ribs = []
    for x in np.linspace(-62, 62, 5):
        ribs += [(x - 13, r - 0.4), (x - 5, r), (x + 5, r), (x + 13, r - 0.4)]
        if x < 60:
            ribs += [(x + 13.4, r - 7), (x + 17.6, r - 7)]
    side = [(-x, q) for x, q in a[::-1]]
    return revolve(np.vstack([rounded(a, 7.0), ribs, rounded(side, 7.0)]), turns)


def ring_points(polygon, count):
    """Evenly spaced points around a flat outline."""
    return sh.get_coordinates(sh.line_interpolate_point(polygon.exterior, np.arange(count) / count, normalized=True))


def triangulate(region, step=5.0):
    """Even triangles inside a flat outline that may have holes."""
    from scipy.spatial import Delaunay

    a, b, c, d = region.bounds
    u, v = np.meshgrid(np.arange(a, c, step), np.arange(b, d, step * 0.866))
    u = u + (np.arange(len(u)) % 2)[:, None] * step / 2
    pts = sh.points(u.ravel(), v.ravel())
    pts = pts[sh.contains(region.buffer(-step * 0.45), pts)]
    edge = sh.get_coordinates(sh.segmentize(region, step))
    xy = np.unique(np.round(np.vstack([edge, sh.get_coordinates(pts)]), 6), axis=0)
    t = Delaunay(xy).simplices
    t = t[sh.contains(region.buffer(0.02), sh.points(xy[t].mean(1)))]
    u, v = xy[t[:, 1]] - xy[t[:, 0]], xy[t[:, 2]] - xy[t[:, 0]]
    area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    return xy, np.where(area[:, None] < 0, t[:, ::-1], t)[np.abs(area) > 1e-6]


def rotor(radius, thickness, face=6.0):
    x, t, r = face, thickness, radius
    return revolve(rounded([(x - t, 84), (x - t, r - 1), (x - t + 1, r), (x - 1, r), (x, r - 1), (x, 84), (42, 78), (44, 74), (44, 34)], 12.0), 90, flip=True)


def caliper(rear):
    """Plain block over the disc. Its shape is a stand-in."""
    a = np.linspace(-0.42, 0.42, 21) + (np.pi if rear else 0.0)
    w0, w1 = (-34, 27) if not rear else (-24, 24)
    section = sh.box(w0, 88, w1, 158).buffer(-9).buffer(9)
    edge = sh.get_coordinates(section.exterior)[:-1]
    rows = np.stack([np.c_[edge[:, 0], edge[:, 1] * np.cos(q), edge[:, 1] * np.sin(q)] for q in a])
    ends = [np.repeat(rows[i].mean(0)[None], len(edge), 0) * 0.5 + rows[i] * 0.5 for i in (0, -1)]
    mid = [np.repeat(rows[i].mean(0)[None], len(edge), 0) * 0.97 + rows[i] * 0.03 for i in (0, -1)]
    return grid(np.concatenate([[mid[0], ends[0]], rows, [ends[1], mid[1]]]), closed=True)


__all__ = ["BOTH", "BUILT", "MIRRORED", "PALETTE", "EMPTY", "Kit", "Soft", "upright", "by_side", "between", "flap_handle",
           "revolve", "rounded", "tire", "triangulate", "rotor", "caliper", "join", "unit"]  # fmt: skip
