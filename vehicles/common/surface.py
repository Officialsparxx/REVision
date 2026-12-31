"""Smooth body surfaces fitted to measured points, and one signed distance made from them.

A body is a few sheets: a wall that runs around the car, a lid for the hood and the deck,
side glass and a roof. Each sheet is the smoothest one that passes its points within their
accuracy, so a car needs readings and a few radii instead of hand-tuned tables.

Views: side (Y, Z), front and rear (X, Z), top (X, Y). A Roll unrolls the surface around an
inner axis and keeps an outline true where it wraps around a corner.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates, spline_filter
from scipy.sparse import csr_matrix, diags, identity, kron, vstack
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

from .mesh import Mesh, clip, grid, net, oriented, outward, refine, unit
from .mesh import normals as normals_of
from .mesh import settle as settle_on

# ---- scalar helpers -------------------------------------------------------------------


def monotone(points):
    points = np.array(points, dtype=float)
    points = points[np.argsort(points[:, 0], kind="stable")]
    points = points[np.r_[True, np.diff(points[:, 0]) > 1e-3]]
    f = PchipInterpolator(*points.T, extrapolate=False)
    (a, va), (b, vb) = points[0], points[-1]
    return lambda v: np.where(v <= a, va, np.where(v >= b, vb, np.nan_to_num(f(np.clip(v, a, b)))))


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def smax(a, b, r):
    """Maximum with a circular blend of radius r where both are close to zero."""
    top = np.maximum(a, b)
    return np.where(top < -r, top, np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r)


def smin(a, b, r):
    return -smax(-a, -b, r)


def eased(a, b, r):
    """Maximum with a blend whose curvature starts at zero, so highlights run across it.

    It cuts the corner by as much as an arc of radius r.
    """
    k = 1.757 * r
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h**3 * k / 6


def share(a, b, r):
    """How far a moves eased(a, b, r): one where a forms the surface, zero where b does."""
    k = 1.757 * r
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.where(a >= b, 1 - h**2 / 2, h**2 / 2)


def sampled(values, at, order=3):
    """Table values at positions counted in cells. Outside the table its edge value holds.

    The positions are limited first. SciPy itself reads foreign memory when one of them is
    undefined or larger than a 64-bit integer, which ends Python at random.
    """
    lost = ~np.isfinite(at).all(axis=0)
    last = np.reshape(np.array(values.shape) - 1.0, (-1,) + (1,) * (at.ndim - 1))
    out = map_coordinates(values, np.clip(np.where(lost, 0.0, at), 0.0, last), order=order, mode="nearest", prefilter=False)
    return np.where(lost, np.nan, out) if lost.any() else out


# ---- sheets ---------------------------------------------------------------------------


class Table:
    """Curvature-continuous table over (u, v) with its two slopes."""

    def __init__(self, low, step, values):
        self.low, self.step = np.array(low, dtype=float), np.array(step, dtype=float)
        self.values = values
        slopes = np.gradient(values, *self.step)
        self.tables = [spline_filter(t, order=3, mode="nearest") for t in (values, *slopes)]

    def __call__(self, u, v, slopes=False):
        u, v = np.broadcast_arrays(u, v)
        at = np.stack([(u - self.low[0]) / self.step[0], (v - self.low[1]) / self.step[1]])
        out = [sampled(t, at) for t in self.tables[: 3 if slopes else 1]]
        return out if slopes else out[0]


def _basis(t, count):
    """Cubic B-spline weights of points at knot coordinate t, as a sparse matrix."""
    i = np.clip(np.floor(t).astype(int), 0, count - 4)
    w = t - i
    cells = np.stack([(1 - w) ** 3, 3 * w**3 - 6 * w**2 + 4, 3 * (w - w**2) * w + 3 * w + 1, w**3], axis=1) / 6
    rows = np.repeat(np.arange(len(t)), 4)
    return csr_matrix((cells.ravel(), (rows, (i[:, None] + np.arange(4)).ravel())), shape=(len(t), count))


def _bend(count, order):
    if order == 0:
        return identity(count, format="csr")
    if order == 1:
        return diags([-1.0, 1.0], [0, 1], shape=(count - 1, count), format="csr")
    return diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(count - 2, count), format="csr")


class Sheet(Table):
    """Smoothest bicubic sheet near scattered points (u, v, height, sd).

    knots is the spacing of its control points. stiff weighs bending along u and along v:
    at 1, bending a square metre to a radius of one metre costs as much as missing one
    point by its accuracy. Beyond the points the sheet runs on straight.
    """

    def __init__(self, low, high, knots, points, stiff, mirror=(), fine=4, rounds=4, doubt=3.0):
        low, high, knots = (np.array(a, dtype=float) for a in (low, high, knots))
        points = np.array(points, dtype=float)[:, :4]
        # A mirror (axis, position) copies the points across a plane of symmetry.
        for axis, at in mirror:
            other = points.copy()
            other[:, axis] = 2 * at - other[:, axis]
            points = np.vstack([points, other])
        inside = ((points[:, :2] > low - knots) & (points[:, :2] < high + knots)).all(1)
        self.points = points = points[inside]
        n = np.ceil((high - low) / knots).astype(int) + 3
        where = np.clip((points[:, :2] - low) / knots, 0, n - 3)
        a = [_basis(where[:, k], n[k]) for k in (0, 1)]
        model = _pairs(a[0], a[1], n)
        area = np.sqrt(knots.prod())
        bend = vstack(
            [
                stiff[0] * area / knots[0] ** 2 * kron(_bend(n[0], 2), _bend(n[1], 0)),
                stiff[1] * area / knots[1] ** 2 * kron(_bend(n[0], 0), _bend(n[1], 2)),
                np.sqrt(2 * stiff[0] * stiff[1]) * area / knots.prod() * kron(_bend(n[0], 1), _bend(n[1], 1)),
            ]
        ).tocsr()
        hold = 1e-9 * identity(n.prod(), format="csr")
        smoothness = bend.T @ bend + hold
        w = 1 / points[:, 3]
        # A few rounds of reweighting keep one bad reading from bending the sheet. Misses
        # beyond doubt times the accuracy count less and less.
        for _ in range(rounds):
            scaled = diags(w) @ model
            c = spsolve((scaled.T @ scaled + smoothness).tocsc(), scaled.T @ (w * points[:, 2]))
            self.miss = model @ c - points[:, 2]
            w = 1 / points[:, 3] / np.sqrt(np.maximum(np.abs(self.miss / points[:, 3]) / doubt, 1))
        m = [int((n[k] - 3) * fine) + 1 for k in (0, 1)]
        eval_ = [_basis(np.arange(m[k]) / fine, n[k]) for k in (0, 1)]
        super().__init__(low, knots / fine, eval_[0] @ c.reshape(n) @ eval_[1].T)


def _pairs(a, b, n):
    """Row-wise Kronecker product of two sparse matrices with four entries per row."""
    count = a.shape[0]
    ia, ib = a.indices.reshape(count, 4), b.indices.reshape(count, 4)
    va, vb = a.data.reshape(count, 4), b.data.reshape(count, 4)
    at = (ia[:, :, None] * n[1] + ib[:, None, :]).reshape(count, 16)
    value = (va[:, :, None] * vb[:, None, :]).reshape(count, 16)
    return csr_matrix((value.ravel(), at.ravel(), np.arange(count + 1) * 16), shape=(count, n.prod()))


# ---- the wall around the car ----------------------------------------------------------


class Plan:
    """Reference outline seen from above: from the nose around the left side to the tail.

    It gives each place a length along the outline and a distance outside it. The wall
    sheet then holds the small remaining offsets by length and height.
    """

    def __init__(self, points, blur=60.0, step=8.0, reach=340.0):
        half = np.array(points, dtype=float)
        loop = np.vstack([half, half[-2:0:-1] * [-1, 1], half[:1]])
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))]
        fine = CubicSpline(t, loop, bc_type="periodic")(np.arange(0, t[-1], 2.0))
        fine = gaussian_filter1d(fine, blur / 2.0, axis=0, mode="wrap")
        nose, tail = np.argmin(fine[:, 1]), np.argmax(fine[:, 1])
        fine = np.roll(fine, -nose, axis=0)
        fine = fine[: (tail - nose) % len(fine) + 1]
        fine[[0, -1], 0] = 0
        self.line = fine
        self.along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]
        self.length = self.along[-1]
        x = np.arange(-6 * step, fine[:, 0].max() + reach, step)
        y = np.arange(fine[0, 1] - reach, fine[-1, 1] + reach, step)
        q = np.stack(np.meshgrid(x, y, indexing="ij"), axis=-1).reshape(-1, 2)
        far, s = self._nearest(np.c_[np.abs(q[:, 0]), q[:, 1]])
        shape = (len(x), len(y))
        self.far = Table((x[0], y[0]), (step, step), far.reshape(shape))
        self.at = Table((x[0], y[0]), (step, step), s.reshape(shape))

    def _nearest(self, q):
        line = self.line
        k = cKDTree(line).query(q)[1]
        best, place = np.full(len(q), np.inf), np.zeros(len(q))
        for i in (np.maximum(k - 1, 0), np.minimum(k, len(line) - 2)):
            a, v = line[i], line[i + 1] - line[i]
            t = np.clip(((q - a) * v).sum(1) / (v * v).sum(1), 0, 1)
            d = np.linalg.norm(q - a - v * t[:, None], axis=1)
            place = np.where(d < best, self.along[i] + t * np.linalg.norm(v, axis=1), place)
            best = np.minimum(best, d)
        ring = sh.Polygon(np.vstack([line, line[::-1] * [-1, 1]]))
        return np.where(sh.contains_xy(ring, *q.T), -best, best), place

    def __call__(self, x, y):
        """Distance outside the reference outline and length along it."""
        return self.far(x, y), self.at(x, y)

    def readings(self, p, sd):
        """Points on the wall as sheet data: length, height, offset, accuracy."""
        p = np.atleast_2d(np.asarray(p, dtype=float))
        far, s = self._nearest(np.c_[np.abs(p[:, 0]), p[:, 1]])
        return np.c_[s, p[:, 2], far, np.broadcast_to(sd, len(p))]


def wall(plan, sheet):
    """Signed distance to the wall. The sheet holds offsets from the plan outline."""

    def f(x, y, z):
        far, s = plan(x, y)
        d, ds, dz = sheet(s, z, slopes=True)
        return (far - d) / np.sqrt(1 + ds**2 + dz**2)

    return f


def lid(sheet):
    """Signed distance to a sheet of heights over (X, Y)."""

    def f(x, y, z):
        t, tx, ty = sheet(x, y, slopes=True)
        return (z - t) / np.sqrt(1 + tx**2 + ty**2)

    return f


def flank(sheet):
    """Signed distance to a sheet of half widths over (Y, Z)."""

    def f(x, y, z):
        s, sy, sz = sheet(y, z, slopes=True)
        return (x - s) / np.sqrt(1 + sy**2 + sz**2)

    return f


# ---- outlines -------------------------------------------------------------------------


def outline_distance(polygon, q, spacing=2.0):
    """Distance from points to the outline of a polygon.

    The nearest of many samples along the outline picks the three segments to test.
    """
    rings = [np.array(r.coords) for g in sh.get_parts(polygon) for r in (g.exterior, *g.interiors)]
    first, last, back, on, at = [], [], [], [], []
    count = 0
    for r in rings:
        a, b = r[:-1], r[1:]
        n = np.maximum(np.ceil(np.linalg.norm(b - a, axis=1) / spacing), 1).astype(int)
        k = np.repeat(np.arange(len(a)), n)
        t = (np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n)) / n[k]
        at.append(a[k] + (b - a)[k] * t[:, None])
        on.append(k + count)
        first.append(a)
        last.append(b)
        turn = np.arange(len(a)) + count
        back.append(np.c_[np.roll(turn, 1), turn, np.roll(turn, -1)])
        count += len(a)
    first, last, back = np.vstack(first), np.vstack(last), np.vstack(back)
    near = np.concatenate(on)[cKDTree(np.vstack(at)).query(q)[1]]
    best = np.full(len(q), np.inf)
    for k in back[near].T:
        a, v = first[k], last[k] - first[k]
        t = np.clip(((q - a) * v).sum(1) / np.maximum((v * v).sum(1), 1e-12), 0, 1)
        best = np.minimum(best, np.linalg.norm(q - a - v * t[:, None], axis=1))
    return best


class Field:
    """Bilinear signed distance to a polygon, sampled every few millimetres."""

    def __init__(self, polygon, pad=60, step=4.0):
        sh.prepare(polygon)
        a, b, c, d = polygon.bounds
        self.origin, self.step = np.array([a - pad, b - pad]), step
        n, m = int((c - a + 2 * pad) / step) + 2, int((d - b + 2 * pad) / step) + 2
        u, v = np.meshgrid(np.arange(n) * step + a - pad, np.arange(m) * step + b - pad, indexing="ij")
        dist = outline_distance(polygon, np.c_[u.ravel(), v.ravel()])
        self.values = np.where(sh.contains_xy(polygon, u.ravel(), v.ravel()), dist, -dist).reshape(n, m)

    def __call__(self, u, v):
        at = np.stack([(u - self.origin[0]) / self.step, (v - self.origin[1]) / self.step])
        return sampled(self.values, at, 1)


def poly(points):
    """Valid polygon through points. Undefined points would crash the geometry library at random."""
    points = np.asarray(points, dtype=float)
    if not np.isfinite(points).all():
        raise ValueError(f"{(~np.isfinite(points)).any(axis=1).sum()} of {len(points)} outline points are undefined.")
    p = sh.make_valid(sh.Polygon(points))
    return max(p.geoms, key=lambda g: g.area) if p.geom_type != "Polygon" else p


def half(points):
    """Half outline in a view, closed well past the centre plane so insets do not reach it."""
    points = np.asarray(points, dtype=float)
    return poly(np.vstack([[[-250, points[0, 1]]], points, [[-250, points[-1, 1]]]]))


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


def ring(polygon, step):
    """Evenly spaced points around an outline."""
    n = max(int(polygon.exterior.length / step), 12)
    return sh.get_coordinates(sh.line_interpolate_point(polygon.exterior, np.arange(n) / n, normalized=True))


def gathered(paths, centre, taper=150.0, step=3.0):
    """One edge read in several photos as a single line: mean distance from a centre by direction.

    The weight of each path fades towards its ends, so the mean has no steps where one stops.
    """
    rows = []
    for p in paths:
        p = np.asarray(p, dtype=float)
        p = p[np.isfinite(p).all(axis=1)]
        q, along = p - centre, np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        way = np.unwrap(np.arctan2(q[:, 0], q[:, 1]))
        far, end = np.hypot(*q.T), np.minimum(along, along[-1] - along)
        if way[-1] < way[0]:
            way, far, end = way[::-1], far[::-1], end[::-1]
        ahead = np.r_[True, way[1:] > np.maximum.accumulate(way)[:-1]]
        rows.append((way[ahead], far[ahead], end[ahead]))
    size = np.mean([row[1].mean() for row in rows])
    low, high = min(row[0][0] for row in rows), max(row[0][-1] for row in rows)
    at = np.linspace(low, high, max(int((high - low) * size / step), 8))
    total, weight = np.zeros((2, len(at)))
    for way, far, end in rows:
        w = np.where((at >= way[0]) & (at <= way[-1]), 0.02 + smooth(np.interp(at, way, end) / taper), 0)
        total, weight = total + w * np.interp(at, way, far), weight + w
    total, at = (total / np.maximum(weight, 1e-9))[weight > 0], at[weight > 0]
    return np.c_[np.sin(at), np.cos(at)] * total[:, None] + centre


# ---- one car's surface ----------------------------------------------------------------


class Roll:
    """Angle around an inner axis, measured as length along one reference section."""

    def __init__(self, surface, centre, zero, turn, keep, at, span):
        self.surface = surface
        self.centre, self.zero, self.turn = (np.array(v, dtype=float) for v in (centre, zero, turn))
        self.keep = keep
        self.angle = np.radians(np.linspace(*span, 241))
        p = self.points(self.angle, np.full(241, float(at)))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        self.length = s - np.interp(0, self.angle, s)

    def points(self, angle, kept):
        c = np.tile(self.centre, (len(angle), 1))
        c[:, self.keep] = kept
        return self.surface.march(c, 1000 * (np.cos(angle)[:, None] * self.zero + np.sin(angle)[:, None] * self.turn), 1.15)

    def flat(self, p):
        q = p - self.centre
        q[:, 0] = np.abs(p[:, 0]) - self.centre[0]
        return np.interp(np.arctan2(q @ self.turn, q @ self.zero), self.angle, self.length)

    def lift(self, s, kept):
        return self.points(np.interp(s, self.length, self.angle), kept)


class Surface:
    """Everything that needs the body function f(x, y, z) of one car, given for x >= 0."""

    def __init__(self, f, box, views=None, landmarks=None):
        self.f, self.box = f, box
        self.views, self.landmarks = views, landmarks
        self.rolls = {}
        if views:
            self.outlines = {q["name"]: q for q in views.evidence["outlines"]}

    def __call__(self, p):
        x, y, z = np.moveaxis(np.asarray(p, dtype=float), -1, 0)
        return self.f(np.abs(x), y, z)

    def normals(self, p, h=0.8):
        return normals_of(self, p, h)

    def settle(self, p, times=4, reach=8.0):
        return settle_on(self, p, times, reach)

    def march(self, c, d, start):
        """First crossing from outside along c + t d, in units of d."""
        size = np.linalg.norm(d, axis=1)
        t = np.full(len(d), float(start))
        for _ in range(26):
            t = np.maximum(t - 0.8 * self(c + d * t[:, None]) / size, 0)
        for _ in range(6):
            h = 0.4 / size
            a, b = self(c + d * t[:, None]), self(c + d * (t + h)[:, None])
            t = np.maximum(t - np.clip(a * h / np.where(np.abs(b - a) < 0.02, 0.02, b - a), -12 / size, 12 / size), 0)
        return c + d * t[:, None]

    def cast(self, p, axis, sign):
        """Lift points of a view onto the surface, looking along one axis."""
        c = np.array(p, dtype=float)
        c[:, axis] = {0: 0.0, 1: 1400.0, 2: 200.0}[axis]
        d = np.zeros((len(c), 3))
        d[:, axis] = sign * {0: 1000.0, 1: 2700.0, 2: 1000.0}[axis]
        return self.march(c, d, 1.0)

    def seen(self, view, pixels, sign=1):
        """Points of the surface behind the pixels of one photograph.

        A pixel on the body's outline can miss the surface narrowly. It gets the point where
        its ray passes closest. A clear miss is an error in the reading.
        """
        eye, d = self.views.ray(self.landmarks["cameras"][view], pixels, view)
        t = np.full(len(d), 0.6 * np.linalg.norm(eye - [0, 1400, 0]))
        near, gap = t.copy(), np.full(len(d), np.inf)
        for _ in range(120):
            f = self(eye + d * t[:, None])
            closer = np.abs(f) < gap
            near, gap = np.where(closer, t, near), np.where(closer, np.abs(f), gap)
            # Without the limit a ray that has passed the body would run away ever faster.
            t = t + np.clip(0.8 * f, -400, 400)
        if gap.max() > 60:
            raise ValueError(f"{(gap > 60).sum()} of {len(d)} pixels in view {view} miss the body by up to {gap.max():.0f} mm.")
        return (eye + d * np.where(np.abs(self(eye + d * t[:, None])) < 1, t, near)[:, None]) * [sign, 1, 1]

    def passing(self, view, pixels):
        """Where the ray through each pixel passes closest to the body, and the distance there.

        On the outline of the car the distance is zero. It is positive where the photo shows
        the car larger than the body.
        """
        eye, d = self.views.ray(self.landmarks["cameras"][view], pixels, view)
        reach = np.linalg.norm(eye - [0, 1400, 0])
        t = np.repeat(np.linspace(reach - 3200, reach + 3200, 200)[None], len(d), 0)
        width, row = 6400 / 200, np.arange(len(d))

        def gaps():
            return self((eye + d[:, None] * t[..., None]).reshape(-1, 3)).reshape(t.shape)

        for _ in range(3):
            best = t[row, gaps().argmin(1)]
            t, width = best[:, None] + np.linspace(-width, width, 20), width / 10
        f = gaps()
        k = f.argmin(1)
        return eye + d * t[row, k][:, None], f[row, k]

    def traced(self, name):
        """Outline read from a photo, placed on the surface."""
        q = self.outlines[name]
        return self.seen(q["view"], q["pixels"], q["sign"])

    def flat(self, p, view):
        p = np.asarray(p, dtype=float)
        if view in self.rolls:
            s = self.rolls[view].flat(p)
            return np.c_[np.abs(p[:, 0]), s] if view == "lid" else np.c_[s, p[:, 2]]
        u = p[:, 1] if view == "side" else np.abs(p[:, 0])
        return np.c_[u, p[:, 1] if view == "top" else p[:, 2]]

    def lift(self, points, view):
        """Place points of a view on the left half of the surface."""
        a, b = np.asarray(points, dtype=float).T
        if view == "lid":
            return self.rolls[view].lift(b, a)
        if view in self.rolls:
            return self.rolls[view].lift(a, b)
        o = np.zeros_like(a)
        if view == "side":
            return self.cast(np.c_[o, a, b], 0, 1)
        if view == "top":
            return self.cast(np.c_[a, b, o], 2, 1)
        return self.cast(np.c_[a, o, b], 1, -1 if view == "front" else 1)

    def region(self, polygon, view, where=None, step=3.0):
        """Signed distance to an outline in one view. Positive inside."""
        field = Field(polygon, pad=90, step=step)

        def d(p):
            out = field(*self.flat(p, view).T)
            return np.minimum(out, where(p)) if where else out

        return d

    def placed(self, mesh, f, times=3):
        """Move a panel onto another surface close to it."""
        g = lambda p: f(np.abs(p[..., 0]), p[..., 1], p[..., 2])  # noqa: E731
        p = settle_on(g, mesh.p, times)
        p[np.abs(mesh.p[:, 0]) < 1e-6, 0] = 0
        return Mesh(p, normals_of(g, p), mesh.t)

    def lattice(self, polygon, view, step, where=None):
        """Regular mesh on the surface inside an outline, for parts that need fine relief."""
        low, high = np.array(polygon.bounds[:2]), np.array(polygon.bounds[2:])
        step = np.array(step, dtype=float)
        u, v = (np.arange(int((h - a) / s) + 4) * s + a - s for a, h, s in zip(low, high, step))
        uv = np.stack(np.meshgrid(u, v, indexing="ij"), axis=-1)
        p = self.lift(uv.reshape(-1, 2), view)
        m = grid(p.reshape(*uv.shape[:2], 3))
        return clip(oriented(Mesh(m.p, self.normals(m.p), m.t)), self.region(polygon, view, where, float(step.min())))

    def bead(self, polygon, view, middle, width, height, sink=1.5, step=5.0, turns=9):
        """Half-round strip around an outline. Its distances run along the surface."""
        p = self.lift(ring(polygon, step), view)
        n = self.normals(p)
        out = unit(np.cross(np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0), n))
        if sh.contains_xy(polygon, self.flat(p + 3 * out, view)).mean() > 0.5:
            out = -out
        rows = []
        for a in np.linspace(0, np.pi, turns):
            q = self.settle(p + out * (middle - width / 2 * np.cos(a)), 3)
            rows.append(q + self.normals(q) * (height * np.sin(a) - sink))
        m = grid(np.stack(rows), closed=True)
        c = self.settle(p + out * middle, 3)
        c = np.vstack([c, c[:1]])
        return outward(m, np.tile(c - 4 * self.normals(c), (turns, 1)))

    def skin(self, step=12.0, window=None, tolerance=0.1):
        """Left half of the body. A window in Y builds only that length.

        Triangles are halved where the surface bends more than the tolerance between points.
        Every window uses the same lattice, so neighbouring lengths share their points.
        """
        nose, tail, width, low, high = self.box
        a, b = window or (nose - 30, tail + 30)
        a = nose - 30 + step * np.floor((max(a, nose - 30) - nose + 30) / step)
        b = min(b, tail + 30)
        mesh = net(self, (0, a, low), (width / 2 + 24, b, high), step, centre=True)

        def place(p, n):
            middle = np.abs(p[:, 0]) < 1e-6
            p = self.settle(p, 2)
            p[middle, 0] = 0
            return p, self.normals(p)

        for _ in range(2):
            e = mesh.t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
            bend = np.abs(self(mesh.p[e].mean(1))).reshape(-1, 3).max(1)
            mesh = refine(mesh, bend > tolerance, place)
        return mesh
