"""Triangle surfaces cut along signed distances, so gaps stay parallel."""

from dataclasses import dataclass

import numpy as np

from .datums import NOSE, TAIL, WIDTH
from .shape import body, normals, settle


@dataclass
class Mesh:
    p: np.ndarray
    n: np.ndarray
    t: np.ndarray

    def compact(self):
        used = np.zeros(len(self.p), dtype=bool)
        used[self.t] = True
        return Mesh(self.p[used], self.n[used], (np.cumsum(used) - 1)[self.t])

    def moved(self, depth):
        return Mesh(self.p + self.n * np.asarray(depth, dtype=float).reshape(-1, 1), self.n, self.t)

    def flipped(self):
        return Mesh(self.p, -self.n, self.t[:, ::-1])

    def mirrored(self):
        s = np.array([-1.0, 1, 1])
        return Mesh(self.p * s, self.n * s, self.t[:, ::-1])


EMPTY = Mesh(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), dtype=int))
# Copies of a part to keep: 1 as built, -1 mirrored to the other side of the car.
BOTH, BUILT, MIRRORED = (1, -1), (1,), (-1,)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def join(meshes):
    meshes = [m for m in meshes if len(m.t)]
    if not meshes:
        return EMPTY
    offset = np.cumsum([0] + [len(m.p) for m in meshes[:-1]])
    return Mesh(
        np.vstack([m.p for m in meshes]),
        np.vstack([m.n for m in meshes]),
        np.vstack([m.t + o for m, o in zip(meshes, offset)]),
    )


def cut(mesh, d, snap=0.06):
    """Insert the zero line of d into the triangles. Returns the mesh and each triangle's side.

    Neighbours share every new point, so the surface stays closed along the line.
    """
    s = np.sign(np.where(np.abs(d) < snap, 0, d)).astype(int)
    t, k = mesh.t, s[mesh.t]
    whole = ~((k > 0).any(1) & (k < 0).any(1))
    kept, side = [t[whole]], [np.where(k[whole].sum(1) >= 0, 1, -1)]
    t, k = t[~whole], k[~whole]
    if not len(t):
        return mesh, side[0]
    edges = np.sort(np.vstack([t[:, [i, (i + 1) % 3]] for i in range(3)]), axis=1)
    edges = np.unique(edges[s[edges[:, 0]] * s[edges[:, 1]] < 0], axis=0)
    i, j = edges.T
    w = (d[i] / (d[i] - d[j]))[:, None]
    p = np.vstack([mesh.p, mesh.p[i] * (1 - w) + mesh.p[j] * w])
    n = np.vstack([mesh.n, unit(mesh.n[i] * (1 - w) + mesh.n[j] * w)])
    key = i.astype(np.int64) * len(mesh.p) + j

    def new(a, b):
        return len(mesh.p) + np.searchsorted(key, np.minimum(a, b).astype(np.int64) * len(mesh.p) + np.maximum(a, b))

    touch = (k == 0).any(1)
    # One corner on the line: a single new point opposite it.
    q, first = t[touch], np.argmax(k[touch] == 0, axis=1)
    a, b, c = (q[np.arange(len(q)), (first + m) % 3] for m in range(3))
    m = new(b, c)
    kept += [np.c_[a, b, m], np.c_[a, m, c]]
    side += [s[b], s[c]]
    # Otherwise the odd corner is separated from the other two.
    q, r = t[~touch], k[~touch]
    first = np.argmax(r == -np.sign(r.sum(1))[:, None], axis=1)
    a, b, c = (q[np.arange(len(q)), (first + m) % 3] for m in range(3))
    ab, ac = new(a, b), new(a, c)
    kept += [np.c_[a, ab, ac], np.c_[ab, b, c], np.c_[ab, c, ac]]
    side += [s[a], s[b], s[b]]
    return Mesh(p, n, np.vstack(kept)), np.concatenate(side)


def clip(mesh, distance):
    """Keep the side where distance is positive."""
    if not len(mesh.t):
        return mesh
    m, side = cut(mesh, distance(mesh.p) if callable(distance) else distance)
    return Mesh(m.p, m.n, m.t[side > 0]).compact()


def refine(mesh, chosen, place=None):
    """Halve the edges of the chosen triangles. Neighbours are split to stay closed.

    place puts new points on the exact surface. Without it they stay on the triangle.
    """
    t = mesh.t
    if not chosen.any():
        return mesh
    sides = np.sort(np.stack([t, np.roll(t, -1, axis=1)], axis=-1), axis=-1)
    key = sides[..., 0].astype(np.int64) * len(mesh.p) + sides[..., 1]
    marked = np.unique(key[chosen])
    where = np.searchsorted(marked, key)
    hit = marked[np.minimum(where, len(marked) - 1)] == key
    a, b = np.divmod(marked, len(mesh.p))
    p, n = (mesh.p[a] + mesh.p[b]) / 2, unit(mesh.n[a] + mesh.n[b])
    if place:
        p, n = place(p, n)
    count = hit.sum(1)
    out = [t[count == 0]]
    new = len(mesh.p) + where
    # Rotate so that a single split edge comes first and a single whole edge comes last.
    for k in (1, 2, 3):
        row = count == k
        if not row.any():
            continue
        q, m, h = t[row], new[row], hit[row]
        first = np.argmax(h, axis=1) if k == 1 else (np.argmin(h, axis=1) + 1) % 3 if k == 2 else np.zeros(len(q), int)
        pick = (first[:, None] + np.arange(3)) % 3
        (i, j, l), (ij, jl, li) = np.take_along_axis(q, pick, 1).T, np.take_along_axis(m, pick, 1).T
        if k == 1:
            out += [np.c_[i, ij, l], np.c_[ij, j, l]]
        elif k == 2:
            out += [np.c_[ij, j, jl], np.c_[i, ij, jl], np.c_[i, jl, l]]
        else:
            out += [np.c_[i, ij, li], np.c_[ij, j, jl], np.c_[li, jl, l], np.c_[ij, jl, li]]
    return Mesh(np.vstack([mesh.p, p]), np.vstack([mesh.n, n]), np.vstack(out))


def slope(mesh, distance, h=1.5, reach=60.0):
    """A view's signed distance divided by its slope along the surface, and that direction.

    An outline drawn in one view stretches where the surface turns away from it.
    Without this step the gap would widen there.
    """
    d, way = distance(mesh.p), np.zeros_like(mesh.p)
    near = np.abs(d) < reach
    p, n = mesh.p[near], mesh.n[near]
    a = unit(np.cross(n, np.where(np.abs(n[:, 2:]) < 0.8, [[0, 0, 1.0]], [[1.0, 0, 0]])))
    b = np.cross(n, a)
    ga, gb = ((distance(p + h * v) - distance(p - h * v)) / (2 * h) for v in (a, b))
    g = np.hypot(ga, gb)
    way[near] = (a * ga[:, None] + b * gb[:, None]) / np.maximum(g, 1e-6)[:, None]
    d = d.copy()
    d[near] /= np.clip(g, 0.25, 2.0)
    return d, way


def fitted(mesh, distance, levels, tolerance=0.12, passes=3):
    """Refine triangles where a straight cut would miss a curved outline."""
    for _ in range(passes):
        d, _ = slope(mesh, distance, reach=80.0)
        e = np.sort(np.vstack([mesh.t[:, [i, (i + 1) % 3]] for i in range(3)]), axis=1)
        poor = np.zeros(len(mesh.t), dtype=bool)
        length = np.linalg.norm(mesh.p[e[:, 0]] - mesh.p[e[:, 1]], axis=1)
        for level in levels:
            a, b = d[e[:, 0]] - level, d[e[:, 1]] - level
            k = np.flatnonzero((a * b < 0) & (length > 1.2))
            if not len(k):
                continue
            w = (a[k] / (a[k] - b[k]))[:, None]
            i, j = e[k].T
            at = Mesh(mesh.p[i] * (1 - w) + mesh.p[j] * w, unit(mesh.n[i] * (1 - w) + mesh.n[j] * w), mesh.t[:0])
            miss = np.abs(slope(at, distance, reach=80.0)[0] - level) > tolerance
            poor[k[miss] % len(mesh.t)] = True
        if not poor.any():
            break
        mesh = refine(mesh, poor)
    return mesh


def split(mesh, distance, gap=4.0):
    """Return the two sides of a cut with a parallel gap between them."""
    if not len(mesh.t):
        return mesh, mesh
    mesh = fitted(mesh, distance, (gap / 2, -gap / 2) if gap else (0,))
    d, _ = slope(mesh, distance)
    if gap:
        return clip(mesh, d - gap / 2), clip(mesh, -d - gap / 2)
    m, side = cut(mesh, d)
    return tuple(Mesh(m.p, m.n, m.t[side * k > 0]).compact() for k in (1, -1))


def bands(mesh, distance, levels):
    """Add mesh lines at fixed distances from an outline, without opening the surface."""
    if len(mesh.t):
        mesh = fitted(mesh, distance, levels)
        for level in levels:
            mesh, _ = cut(mesh, slope(mesh, distance)[0] - level)
    return mesh


def relief(mesh, distance, profile, levels, amount=None, h=0.02):
    """Raise the surface by a profile of the distance to an outline and tilt its normals.

    Put a level at both ends of every slope, where the profile is flat. A profile with a
    hard edge needs one more level just outside it, or its tilt spreads to the next point.
    """
    mesh = bands(mesh, distance, levels)
    if not len(mesh.t):
        return mesh
    d, way = slope(mesh, distance)
    # Points on a level take its exact value. A steep profile would magnify a small miss.
    for level in levels:
        d = np.where(np.abs(d - level) < 0.25, level, d)
    k = 1.0 if amount is None else amount(mesh.p)
    tilt = k * (profile(d + h) - profile(d - h)) / (2 * h)
    return Mesh(mesh.p + mesh.n * (k * profile(d))[:, None], unit(mesh.n - tilt[:, None] * way), mesh.t)


def placed(mesh, f, times=3):
    """Move a panel onto another surface close to it."""
    p = settle(mesh.p, times, f=f)
    p[np.abs(mesh.p[:, 0]) < 1e-6, 0] = 0
    return Mesh(p, normals(p, f=f), mesh.t)


def shaded(mesh):
    """Area-weighted normals from the triangles, for displaced points."""
    p, t = mesh.p, mesh.t
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, t[:, k], f)
    return Mesh(p, unit(n), t)


def oriented(mesh):
    """Keep geometric winding in agreement with the stored normals."""
    face = np.cross(mesh.p[mesh.t[:, 1]] - mesh.p[mesh.t[:, 0]], mesh.p[mesh.t[:, 2]] - mesh.p[mesh.t[:, 0]])
    wrong = (face * mesh.n[mesh.t].sum(1)).sum(1) < 0
    return Mesh(mesh.p, mesh.n, np.where(wrong[:, None], mesh.t[:, ::-1], mesh.t))


def rim(mesh):
    """Directed boundary edges, except those on the centre plane."""
    e = np.concatenate([mesh.t[:, [0, 1]], mesh.t[:, [1, 2]], mesh.t[:, [2, 0]]])
    key = e[:, 0].astype(np.int64) * len(mesh.p) + e[:, 1]
    back = e[:, 1].astype(np.int64) * len(mesh.p) + e[:, 0]
    e = e[~np.isin(key, back)]
    return e[(np.abs(mesh.p[e][:, :, 0]) > 0.05).any(1)]


def edge_frame(mesh, keep=None):
    """Cut edges with their points, normals and the direction pointing out of the panel."""
    e = rim(mesh)
    if len(e) and keep is not None:
        e = e[keep(mesh.p[e].mean(1))]
    if not len(e):
        return None
    used, local = np.unique(e, return_inverse=True)
    local = local.reshape(-1, 2)
    p, n = mesh.p[used], mesh.n[used]
    side = unit(np.cross(mesh.p[e[:, 1]] - mesh.p[e[:, 0]], mesh.n[e].sum(1)))
    out = np.zeros_like(p)
    for k in (0, 1):
        np.add.at(out, local[:, k], side)
    out = out - n * (out * n).sum(1, keepdims=True)
    # An edge that starts on the centre plane stays on it.
    out[np.abs(p[:, 0]) < 0.05, 0] = 0
    return local, p, n, unit(out)


def ribbon(local, rows, tilt):
    k, i, j = len(rows[0]), local[:, 0], local[:, 1]
    t = [np.r_[np.c_[j, i, i + k] + r * k, np.c_[j, i + k, j + k] + r * k] for r in range(len(rows) - 1)]
    return oriented(Mesh(np.vstack(rows), np.vstack(tilt), np.vstack(t)))


def hem(mesh, depth=12.0, radius=1.6, keep=None, along=None, turns=3):
    """Roll the cut edge over and turn it inward.

    The edge moves outward by the radius, so cut the gap wider by twice that amount.
    along gives the inward direction: one vector for openings with parallel walls, or a
    function of the points where small steps in the surface would twist the flange.
    """
    frame = edge_frame(mesh, keep)
    if frame is None:
        return EMPTY
    local, p, n, out = frame
    rows, tilt = [], []
    for a in np.linspace(0, np.pi / 2, turns + 1):
        rows.append(p + radius * (np.sin(a) * out - (1 - np.cos(a)) * n))
        tilt.append(np.cos(a) * n + np.sin(a) * out)
    way = inwards(p, n, along)
    wall = unit(out - way * (out * way).sum(1, keepdims=True))
    return ribbon(local, [*rows, rows[-1] + way * depth], [*tilt[:-1], wall, wall])


def inwards(p, n, along):
    if along is None:
        return -n
    return along(p) if callable(along) else np.broadcast_to(unit(np.array(along, dtype=float)), n.shape)


def channel(mesh, depth=12.0, radius=1.6, width=8.0, keep=None, along=None):
    """Dark strip under a gap, running below the neighbouring panel."""
    frame = edge_frame(mesh, keep)
    if frame is None:
        return EMPTY
    local, p, n, out = frame
    low = p + radius * out + (radius + depth) * inwards(p, n, along)
    return ribbon(local, [low, low + width * out], [n, n])


def returns(mesh, depth=12.0, direction=None, keep=None):
    """Turn the cut edge inward with a sharp corner."""
    e = rim(mesh)
    if len(e) and keep is not None:
        e = e[keep(mesh.p[e].mean(1))]
    if not len(e):
        return EMPTY
    a, b = mesh.p[e[:, 0]], mesh.p[e[:, 1]]
    da = -mesh.n[e[:, 0]] * depth if direction is None else np.broadcast_to(direction, a.shape)
    db = -mesh.n[e[:, 1]] * depth if direction is None else np.broadcast_to(direction, a.shape)
    n = unit(np.cross(da, b - a))
    k = len(e)
    i = np.arange(k)
    p = np.vstack([a, b, b + db, a + da])
    return Mesh(p, np.tile(n, (4, 1)), np.vstack([np.c_[i, i + 3 * k, i + 2 * k], np.c_[i, i + 2 * k, i + k]]))


def grid(rows, flip=False, closed=False):
    """Smooth-shaded patch from rows of points."""
    q = np.asarray(rows, dtype=float)
    if closed:
        q = np.concatenate([q, q[:, :1]], axis=1)
    r, c, _ = q.shape
    du = np.gradient(q, axis=1)
    if closed:
        du[:, 0] = du[:, -1] = (q[:, 1] - q[:, -2]) / 2
    n = unit(np.cross(np.gradient(q, axis=0), du))
    a = np.arange(r * c).reshape(r, c)
    t = np.concatenate(
        [np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:]], -1), np.stack([a[:-1, :-1], a[1:, 1:], a[:-1, 1:]], -1)]
    ).reshape(-1, 3)
    m = Mesh(q.reshape(-1, 3), n.reshape(-1, 3), t)
    return m.flipped() if flip else m


def outward(mesh, centre):
    """Face a closed or bowl-shaped patch away from a point or a matching row of points."""
    if ((mesh.p - centre) * mesh.n).sum() < 0:
        mesh = Mesh(mesh.p, -mesh.n, mesh.t)
    return oriented(mesh)


def tube(path, radius, n=14, closed=False):
    """Round bar along a path. The radius may vary."""
    path = np.array(path, dtype=float)
    t = unit(np.gradient(path, axis=0))
    if closed:
        t[[0, -1]] = unit((path[1] - path[-2])[None])
    u = unit(np.cross(t, np.where(np.abs(t[:, 2:]) > 0.9, [[1.0, 0, 0]], [[0, 0, 1.0]])))
    v = np.cross(t, u)
    a = np.arange(n) * 2 * np.pi / n
    r = np.broadcast_to(radius, len(path))[:, None, None]
    m = grid(path[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]), closed=True)
    return outward(m, np.repeat(path, n + 1, axis=0))


def net(f, low, high, step, centre=False, even=3):
    """Mesh the zero level of a signed distance as near-square quads.

    Every vertex ends on the exact surface. With centre set, the first column of
    cells straddles the plane X = 0, so both halves of the car share its points.
    The function must be distance-like, because blocks far from zero are skipped.
    """
    axes = [np.arange(int((b - a) / step) + 2) * step + a for a, b in zip(low, high)]
    if centre:
        axes[0] = np.arange(int(high[0] / step) + 2) * step - step / 2
    n = [len(a) for a in axes]
    middle = [a[np.minimum(np.arange(2, k + 2, 4), k - 1)] for a, k in zip(axes, n)]
    coarse = f(np.stack(np.meshgrid(*middle, indexing="ij"), axis=-1).reshape(-1, 3))
    pick = np.ix_(*[np.minimum(np.arange(k) // 4, len(m) - 1) for k, m in zip(n, middle)])
    v = coarse.reshape([len(m) for m in middle])[pick]
    near = np.argwhere(np.abs(v) < 8.5 * step)
    v[tuple(near.T)] = f(np.stack([a[i] for a, i in zip(axes, near.T)], axis=-1))
    cells = [k - 1 for k in n]
    total, count, quads = np.zeros((np.prod(cells), 3)), np.zeros(np.prod(cells)), []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        cut = [slice(None)] * 3, [slice(None)] * 3
        cut[0][a], cut[1][a] = slice(0, -1), slice(1, None)
        e = np.argwhere((v[tuple(cut[0])] < 0) != (v[tuple(cut[1])] < 0))
        e = e[(e[:, b] > 0) & (e[:, b] < n[b] - 1) & (e[:, c] > 0) & (e[:, c] < n[c] - 1)]
        v0, v1 = v[tuple(e.T)], v[tuple((e + np.eye(3, dtype=int)[a]).T)]
        p = np.stack([x[i] for x, i in zip(axes, e.T)], axis=-1)
        p[:, a] += step * v0 / (v0 - v1)
        ring = []
        for db, dc in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            cell = e.copy()
            cell[:, b] += db
            cell[:, c] += dc
            ring.append(np.ravel_multi_index(tuple(cell.T), cells))
            np.add.at(total, ring[-1], p)
            np.add.at(count, ring[-1], 1)
        q = np.stack(ring, axis=1)
        quads.append(np.where((v0 < 0)[:, None], q, q[:, ::-1]))
    used, q = np.unique(np.vstack(quads), return_inverse=True)
    q = q.reshape(-1, 4)
    p = total[used] / count[used][:, None]
    middle = (np.unravel_index(used, cells)[0] == 0) & centre
    # Even out the net, then return each vertex to the exact surface.
    sides = np.sort(np.vstack([q[:, [i, (i + 1) % 4]] for i in range(4)]), axis=1)
    pairs = np.unique(sides, axis=0)
    degree = np.bincount(pairs.ravel(), minlength=len(p))
    edge = np.bincount(sides.ravel(), minlength=len(p)) // 2 != degree
    for _ in range(even):
        mean = np.zeros_like(p)
        np.add.at(mean, pairs[:, 0], p[pairs[:, 1]])
        np.add.at(mean, pairs[:, 1], p[pairs[:, 0]])
        mean /= degree[:, None]
        p = np.where((edge & ~middle)[:, None], p, 0.4 * p + 0.6 * mean)
        p[middle, 0] = 0
        p = settle(p, 1, f=f)
    p = settle(p, 3, f=f)
    p[middle, 0] = 0
    d = np.linalg.norm(p[q[:, 0]] - p[q[:, 2]], axis=1) <= np.linalg.norm(p[q[:, 1]] - p[q[:, 3]], axis=1)
    t = np.vstack([q[d][:, [0, 1, 2]], q[d][:, [0, 2, 3]], q[~d][:, [0, 1, 3]], q[~d][:, [1, 2, 3]]])
    return Mesh(p, normals(p, f=f), t).compact()


def skin(step=12.0, window=None, tolerance=0.1):
    """Left half of the body. A window in Y builds only that length.

    Triangles are halved where the surface bends more than the tolerance between points.
    Every window uses the same lattice, so neighbouring lengths share their points.
    """
    low, high = window or (NOSE - 30, TAIL + 30)
    low = max(low, NOSE - 30)
    low = NOSE - 30 + step * np.floor((low - NOSE + 30) / step)
    high = min(high, TAIL + 30)
    mesh = net(body, (0, low, -300), (WIDTH / 2 + 24, high, 1090), step, centre=True)

    def place(p, n):
        middle = np.abs(p[:, 0]) < 1e-6
        p = settle(p, 2)
        p[middle, 0] = 0
        return p, normals(p)

    for _ in range(2):
        e = mesh.t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
        bend = np.abs(body(mesh.p[e].mean(1))).reshape(-1, 3).max(1)
        mesh = refine(mesh, bend > tolerance, place)
    return mesh
