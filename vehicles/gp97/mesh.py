"""Triangle surfaces cut along signed distances, so gaps stay parallel."""

from dataclasses import dataclass

import numpy as np

from .datums import NOSE, TAIL, WIDTH
from .shape import normals, project


@dataclass
class Mesh:
    p: np.ndarray
    n: np.ndarray
    t: np.ndarray

    def compact(self):
        used, inverse = np.unique(self.t, return_inverse=True)
        return Mesh(self.p[used], self.n[used], inverse.reshape(-1, 3))

    def moved(self, depth):
        return Mesh(self.p + self.n * np.asarray(depth).reshape(-1, 1), self.n, self.t)

    def flipped(self):
        return Mesh(self.p, -self.n, self.t[:, ::-1])

    def mirrored(self):
        s = np.array([-1.0, 1, 1])
        return Mesh(self.p * s, self.n * s, self.t[:, ::-1])


def join(meshes):
    meshes = [m for m in meshes if len(m.t)]
    offset = np.cumsum([0] + [len(m.p) for m in meshes[:-1]])
    return Mesh(
        np.vstack([m.p for m in meshes]),
        np.vstack([m.n for m in meshes]),
        np.vstack([m.t + o for m, o in zip(meshes, offset)]),
    )


def clip(mesh, distance):
    """Keep the side where distance is positive and cut crossing triangles."""
    d = distance(mesh.p) if callable(distance) else distance
    d = np.where(np.abs(d) < 1e-6, 1e-6, d)
    s = d[mesh.t] > 0
    count = s.sum(1)
    out = [mesh.t[count == 3]]
    new_p, new_n, size = [], [], len(mesh.p)
    for want in (1, 2):
        tri, flag = mesh.t[count == want], s[count == want]
        if not len(tri):
            continue
        # Rotate the odd corner to the front.
        first = np.argmax(flag if want == 1 else ~flag, axis=1)
        a, b, c = (tri[np.arange(len(tri)), (first + k) % 3] for k in range(3))

        def cut(i, j):
            nonlocal size
            w = (d[i] / (d[i] - d[j]))[:, None]
            new_p.append(mesh.p[i] * (1 - w) + mesh.p[j] * w)
            new_n.append(mesh.n[i] * (1 - w) + mesh.n[j] * w)
            index = np.arange(size, size + len(i))
            size += len(i)
            return index

        # Order each edge the same way so neighbours produce identical points.
        ab, ac = cut(np.minimum(a, b), np.maximum(a, b)), cut(np.minimum(a, c), np.maximum(a, c))
        if want == 1:
            out.append(np.c_[a, ab, ac])
        else:
            out += [np.c_[ab, b, c], np.c_[ab, c, ac]]
    p = np.vstack([mesh.p, *new_p]) if new_p else mesh.p
    n = np.vstack([mesh.n, *new_n]) if new_n else mesh.n
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    m = Mesh(p, n, np.vstack(out)).compact()
    # Weld duplicate cut points and drop triangles that collapsed.
    key, index, inverse = np.unique(np.round(m.p, 4), axis=0, return_index=True, return_inverse=True)
    t = inverse.reshape(-1)[m.t]
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return Mesh(m.p[index], m.n[index], t[keep]).compact()


def split(mesh, distance, gap=4.0):
    """Return the two sides of a cut with a parallel gap between them."""
    return (
        clip(mesh, lambda p: distance(p) - gap / 2),
        clip(mesh, lambda p: -distance(p) - gap / 2),
    )


def subdivide(mesh, times=1):
    """Split each triangle in four. Used where a flat lens gets a shaped floor."""
    for _ in range(times):
        e = np.sort(np.stack([mesh.t, np.roll(mesh.t, -1, axis=1)], axis=-1), axis=-1)
        pairs, index = np.unique(e.reshape(-1, 2), axis=0, return_inverse=True)
        m = index.reshape(-1, 3) + len(mesh.p)
        p = np.vstack([mesh.p, mesh.p[pairs].mean(1)])
        n = np.vstack([mesh.n, mesh.n[pairs].mean(1)])
        a, b, c = mesh.t.T
        x, y, z = m.T
        mesh = Mesh(p, n, np.vstack([np.c_[a, x, z], np.c_[x, b, y], np.c_[z, y, c], np.c_[x, y, z]]))
    return mesh


def faceted_normals(mesh):
    """Area-weighted normals of displaced points."""
    p, t = mesh.p, mesh.t
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, t[:, k], f)
    return Mesh(p, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), t)


def rim(mesh):
    e = np.concatenate([mesh.t[:, [0, 1]], mesh.t[:, [1, 2]], mesh.t[:, [2, 0]]])
    key = e[:, 0].astype(np.int64) * len(mesh.p) + e[:, 1]
    back = e[:, 1].astype(np.int64) * len(mesh.p) + e[:, 0]
    return e[~np.isin(key, back)]


def returns(mesh, depth=12.0, direction=None, keep=None):
    """Turn the cut edge inward so a panel shows its thickness at a gap."""
    e = rim(mesh)
    if keep is not None:
        mid = mesh.p[e].mean(1)
        e = e[keep(mid)]
    if not len(e):
        return Mesh(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int))
    a, b = mesh.p[e[:, 0]], mesh.p[e[:, 1]]
    da = -mesh.n[e[:, 0]] * depth if direction is None else np.broadcast_to(direction, a.shape)
    db = -mesh.n[e[:, 1]] * depth if direction is None else np.broadcast_to(direction, a.shape)
    n = np.cross(da, b - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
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
    n = np.cross(np.gradient(q, axis=0), du)
    size = np.linalg.norm(n, axis=-1, keepdims=True)
    n = np.where(size > 1e-9, n / np.maximum(size, 1e-12), 0)
    a = np.arange(r * c).reshape(r, c)
    t = np.concatenate(
        [np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:]], -1), np.stack([a[:-1, :-1], a[1:, 1:], a[:-1, 1:]], -1)]
    ).reshape(-1, 3)
    m = Mesh(q.reshape(-1, 3), n.reshape(-1, 3), t)
    return m.flipped() if flip else m


def skin(step=15.0):
    """Left half of the body from a box of rays. Shared edges use the same rays."""
    half, low, high = WIDTH / 2, -290.0, 1060.0

    def span(a, b, s=step):
        return np.linspace(a, b, int(np.ceil((b - a) / s)) + 1)

    x, y = span(0, half), span(NOSE, TAIL)
    # Closer rows follow the cladding edge and the step under the tail lamps.
    bands = [(low, 50, step), (50, 104, 6.0), (104, 378, step), (378, 470, 5.0), (470, high, step)]
    z = np.unique(np.concatenate([span(a, b, s) for a, b, s in bands]))
    patches = []

    def patch(u, v, make, flip):
        g = np.stack(np.broadcast_arrays(*make(u[:, None], v[None, :])), axis=-1).astype(float)
        r, c = g.shape[:2]
        a = np.arange(r * c).reshape(r, c)
        t = np.concatenate([np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:]], -1),
                            np.stack([a[:-1, :-1], a[1:, 1:], a[:-1, 1:]], -1)]).reshape(-1, 3)
        patches.append((g.reshape(-1, 3), t[:, ::-1] if flip else t))

    patch(y, z, lambda u, v: (half, u, v), False)
    patch(x, y, lambda u, v: (u, v, high), False)
    patch(x, z, lambda u, v: (u, NOSE, v), False)
    patch(x, z, lambda u, v: (u, TAIL, v), True)
    offset = np.cumsum([0] + [len(p) for p, _ in patches])
    p = np.vstack([q for q, _ in patches])
    t = np.vstack([q + o for (_, q), o in zip(patches, offset)])
    _, index, inverse = np.unique(np.round(p, 5), axis=0, return_index=True, return_inverse=True)
    p, t = project(p[index]), inverse.reshape(-1)[t]
    n = normals(p)
    # Zero-area corners carry no surface.
    area = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1)
    t = t[area > 1e-4]
    face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    wrong = (face * n[t].mean(1)).sum(1) < 0
    t[wrong] = t[wrong][:, ::-1]
    return Mesh(p, n, t).compact()
