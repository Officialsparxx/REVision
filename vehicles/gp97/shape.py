"""One implicit outer surface. Negative is inside the body.

The side view controls the centre profile. The end views control the width at
each height. Plan curvature has no drawn view. Its two exponents and depths
are estimates tuned to the lamps, which appear in both a side and an end view.
"""

import json
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates

from .datums import NOSE, ROOF, TAIL, WIDTH

CONTROLS = json.loads((Path(__file__).parent / "controls.json").read_text(encoding="utf-8"))["curves"]


def curve(view, name):
    return np.array(CONTROLS[view][name], dtype=float)


def monotone(points):
    points = np.array(points, dtype=float)
    points = points[np.argsort(points[:, 0], kind="stable")]
    points = points[np.r_[True, np.diff(points[:, 0]) > 1e-3]]
    f = PchipInterpolator(*points.T, extrapolate=False)
    (a, va), (b, vb) = points[0], points[-1]
    return lambda v: np.where(v <= a, va, np.where(v >= b, vb, np.nan_to_num(f(np.clip(v, a, b)))))


def smax(a, b, r):
    """Maximum with a circular blend of radius r where both are close to zero."""
    top = np.maximum(a, b)
    return np.where(top < -r, top, np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r)


def smin(a, b, r):
    return -smax(-a, -b, r)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Field:
    """Bilinear signed distance to a polygon, sampled every few millimetres."""

    def __init__(self, polygon, pad=60, step=4.0):
        sh.prepare(polygon)
        a, b, c, d = polygon.bounds
        self.origin, self.step = np.array([a - pad, b - pad]), step
        n, m = int((c - a + 2 * pad) / step) + 2, int((d - b + 2 * pad) / step) + 2
        u, v = np.meshgrid(np.arange(n) * step + a - pad, np.arange(m) * step + b - pad, indexing="ij")
        pts = sh.points(u.ravel(), v.ravel())
        dist = sh.distance(polygon.boundary, pts)
        self.values = np.where(sh.contains(polygon, pts), dist, -dist).reshape(n, m)

    def __call__(self, u, v):
        at = np.stack([(u - self.origin[0]) / self.step, (v - self.origin[1]) / self.step])
        # Reject a failed surface solve before converting its coordinates to
        # grid indices. Keep the nearest-edge extrapolation for valid queries.
        if not np.all(np.abs(at) < 2**30):
            raise ValueError("Invalid Grand Prix surface coordinates")
        return map_coordinates(self.values, at, order=1, mode="nearest")


HALF = WIDTH / 2
# Plan curvature exponent and depth at the nose and tail.
FACE = ((2.3, 800.0), (3.0, 450.0))


def wrap(x, end):
    n, depth = FACE[end]
    u = np.minimum(np.abs(x) / HALF, 0.99999)
    return depth * (1 - (1 - u**n) ** (1 / n))


_top = curve("side", "top")
_hood = _top[(_top[:, 0] < 290)]
_glass = _top[(_top[:, 0] > 270)]
_rear = np.vstack([_glass[_glass[:, 0] > 1700], curve("side", "backlight")])
_lower = curve("side", "lower")
_nose = _lower[: np.argmin(np.abs(_lower[:, 0] + 978) + np.abs(_lower[:, 1] + 56)) + 1]

# The spoiler hides the centre of the lid. This continues the visible part.
centre_top = monotone(
    np.vstack([_hood, [[420, 628], [1500, 690], [2900, 745], [3080, 738], [3200, 716], [3323, 691],
                       [3500, 670], [3640, 644], [3720, 610], [3800, 540]]])
)
nose = monotone(
    np.vstack([[[-330, -860], [-200, -905], [-120, -940]], _nose[:, ::-1],
               [[-20, -1010], [150, NOSE], [185, NOSE + 3], [420, -760], [560, -480], [700, -200]]])
)
_tail = curve("side", "tail")
tail = monotone(
    np.vstack([[[-330, 3680], [-160, 3725]], _tail[:, ::-1], curve("side", "tail_lens")[:, ::-1],
               [[215, TAIL], [680, 3630], [800, 3500]]])
)
_seam = curve("side", "hood_seam")
shoulder = monotone(
    np.vstack([[[-1000, 372]], _seam + [0, 34], [[800, 652], [1600, 672], [2300, 706], [2938, 742],
                                                 [3125, 716], [3465, 696], [3687, 662]]])
)
# Half-width below the shoulder, averaged from the two end views.
_side_drop = PchipInterpolator(
    [-60, 0, 20, 48, 84, 130, 172, 215, 262, 330, 480, 600, 700, 760, 800, 900],
    [690, 738, 768, 806, 838, 866, 884, 902, 912, 918, 923, 921, 916, 908, 896, 850],
)


def side_width(y, z):
    lateral = _side_drop(np.clip(shoulder(y) - z, -60, 900)) / 923
    plan = 1 - 0.022 * smooth((-150 - y) / 700) - 0.03 * smooth((y - 2950) / 750)
    # The rocker tucks under at one height regardless of the rising shoulder.
    tuck = 34 * np.clip((-20 - z) / 130, 0, 2) ** 1.6
    # The body-side moulding, not the sheet metal, reaches the overall width.
    return (HALF - 5) * lateral * plan - tuck


hood_edge = monotone([[-1000, 330], [-763, 345], [-321, 487], [100, 575], [457, 626]])
_front_house = curve("front", "greenhouse")
_rear_house = curve("rear", "greenhouse")
front_house = monotone(np.abs(_front_house[_front_house[:, 0] > 200][:, ::-1]))
rear_house = monotone(np.vstack([np.abs(_rear_house[_rear_house[:, 0] > 200][:, ::-1]), [[560, 800]]]))
windshield = monotone(np.vstack([[[-250, -900], [0, 380], [100, 508], [200, 566]], _glass[_glass[:, 0] <= 1790], [[1850, ROOF]]]))
backlight = monotone(np.vstack([[[1700, ROOF]], _rear[_rear[:, 0] > 1850], [[3200, 688], [3300, 600], [3600, -900]]]))

_clad = monotone(curve("side", "cladding"))


def lower_body(x, y, z):
    x = np.abs(x)
    s = side_width(y, z)
    # Ground-effects panel, standing slightly proud below its drawn upper edge.
    s = s + 5 * smooth((_clad(y) - z) / 10) * smooth((y + 1100) / 100)
    side = x - s
    edge = hood_edge(y)
    front = smooth((900 - y) / 500)
    u = x / edge
    drop = front * (24 * u**2 + 14 * np.maximum(u - 1, 0) ** 2)
    # Paired hood ridges fade at the cowl and nose.
    ridge = 5 * np.exp(-(((u - 0.80) / 0.13) ** 2)) - 3 * np.exp(-(((u - 0.50) / 0.16) ** 2))
    drop = drop - front * ridge * smooth((y + 720) / 420) * smooth((330 - y) / 300)
    drop = drop + (1 - front) * 16 * (x / 700) ** 2
    top = 0.93 * (z - centre_top(y) + drop)
    body = smax(side, top, 46.0)
    k = 0.9
    body = smax(body, k * (nose(z) + wrap(x, 0) - y), 30.0)
    body = smax(body, k * (y - tail(z) + wrap(x, 1)), 22.0)
    return np.maximum(body, -270 - z)


def greenhouse(x, y, z):
    x = np.abs(x)
    t = smooth((y - 500) / 2100)
    half = (1 - t) * front_house(z) + t * rear_house(z)
    side = 0.92 * (x - half)
    sweep = x**2 / 650.0**2
    roof = np.minimum(windshield(y - 80 * sweep), backlight(y + 200 * sweep * smooth((y - 1800) / 700)))
    crown = 9 * (x / 426) ** 2
    slope = np.where(y < 1200, 0.86, np.where(y > 2300, 0.92, 1.0))
    return smax(side, slope * (z - roof + crown), 26.0)


def body(p):
    x, y, z = np.moveaxis(np.asarray(p, dtype=float), -1, 0)
    return smin(lower_body(x, y, z), greenhouse(x, y, z), 9.0)


def normals(p, h=0.6):
    g = np.stack([body(p + h * e) - body(p - h * e) for e in np.eye(3)], axis=-1)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)


def spine(p):
    return np.stack([np.zeros(len(p)), np.clip(p[:, 1], -620, 3380), np.full(len(p), 215.0)], axis=1)


def project(target, start=1.7, steps=90):
    """Outermost crossing along the ray from the interior spine."""
    c = spine(target)
    d = target - c
    hi = np.full(len(d), start)
    lo = np.zeros(len(d))
    live = np.ones(len(d), dtype=bool)
    for t in np.linspace(start, 0, steps):
        i = np.flatnonzero(live)
        if not len(i):
            break
        inside = body(c[i] + d[i] * t) < 0
        lo[i[inside]] = t
        hi[i[~inside]] = t
        live[i[inside]] = False
    for _ in range(26):
        mid = (lo + hi) / 2
        inside = body(c + d * mid[:, None]) < 0
        lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
    return c + d * ((lo + hi) / 2)[:, None]


def cast(p, axis, sign, far=1200.0):
    """Lift points of a view onto the surface, looking along one axis."""
    p = np.array(p, dtype=float)
    base = {0: 0.0, 1: 1400.0, 2: 200.0}[axis]
    d = np.zeros(3)
    d[axis] = sign
    c = p.copy()
    c[:, axis] = base
    span = {0: 1000.0, 1: 2700.0, 2: 1000.0}[axis]
    lo, hi = np.zeros(len(p)), np.full(len(p), span)
    live = np.ones(len(p), dtype=bool)
    for t in np.linspace(span, 0, 160):
        i = np.flatnonzero(live)
        if not len(i):
            break
        inside = body(c[i] + d * t) < 0
        lo[i[inside]], hi[i[~inside]] = t, t
        live[i[inside]] = False
    for _ in range(26):
        mid = (lo + hi) / 2
        inside = body(c + d * mid[:, None]) < 0
        lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
    return c + d * ((lo + hi) / 2)[:, None]
