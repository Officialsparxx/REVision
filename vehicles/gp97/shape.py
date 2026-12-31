"""One implicit outer surface. Negative is inside the body.

Smooth sheets bound the body: nose, tail, side wall and top below the glass, then
pillars and roof above it. The centre profile follows the side drawing. Widths and
plan curvature follow the photo landmarks in landmarks.json where one exists. The
remaining table entries are estimates that keep each sheet smooth between them.
"""

import json
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter
from scipy.spatial import cKDTree

from .cameras import EVIDENCE, photo_ray
from .datums import HEIGHT, HUB_HEIGHT

HERE = Path(__file__).parent
CONTROLS = json.loads((HERE / "controls.json").read_text(encoding="utf-8"))["curves"]
LANDMARKS = json.loads((HERE / "landmarks.json").read_text(encoding="utf-8"))


def curve(view, name):
    return np.array(CONTROLS[view][name], dtype=float)


def landmark(name):
    return np.array(LANDMARKS["points"][name]["at"], dtype=float)


def monotone(points):
    points = np.array(points, dtype=float)
    points = points[np.argsort(points[:, 0], kind="stable")]
    points = points[np.r_[True, np.diff(points[:, 0]) > 1e-3]]
    f = PchipInterpolator(*points.T, extrapolate=False)
    (a, va), (b, vb) = points[0], points[-1]
    return lambda v: np.where(v <= a, va, np.where(v >= b, vb, np.nan_to_num(f(np.clip(v, a, b)))))


def hood_edge(x):
    """Rear edge of the hood. The sight lines over it end 20 to 50 mm further aft."""
    return 238 + 80 * (np.abs(x) / 740) ** 1.9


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


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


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


def check_grid(at):
    """Reject undefined grid positions before ndimage converts them to integer offsets.

    Keep the original extrapolation, including the cubic shoulders beyond
    each edge. Even one billion cells is far outside any body table. Stop a
    failed solve here instead of folding its points onto an arbitrary edge.
    """
    if not np.all(np.abs(at) < 2**30):
        raise ValueError("Invalid Grand Prix surface coordinates")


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
        check_grid(at)
        return map_coordinates(self.values, at, order=1, mode="nearest")


class Sheet:
    """Curvature-continuous table over (u, v) with its two slopes."""

    def __init__(self, u, v, rows, step, blur, even=True):
        u, v, rows = np.array(u, dtype=float), np.array(v, dtype=float), np.array(rows, dtype=float)
        grid = [a[0] + np.arange(int(round((a[-1] - a[0]) / s)) + 1) * s for a, s in ((v, step[1]), (u, step[0]))]
        if even:
            # Mirror across the first station so no crease forms there.
            u, rows = np.r_[2 * u[0] - u[3:0:-1], u], np.c_[rows[:, 3:0:-1], rows]
        table = PchipInterpolator(u, rows, axis=1, extrapolate=True)(grid[1])
        table = PchipInterpolator(v, table, axis=0, extrapolate=True)(grid[0])
        pad = 24
        table = np.pad(table, ((pad, pad), (0, 0)), mode="reflect", reflect_type="odd")
        table = np.pad(table, ((0, 0), (pad, 0)), mode="reflect", reflect_type="even" if even else "odd")
        table = np.pad(table, ((0, 0), (0, pad)), mode="reflect", reflect_type="even" if even == "both" else "odd")
        table = gaussian_filter(table, (blur[1], blur[0]))
        self.low = np.array([grid[0][0], grid[1][0]]) - pad * np.array([step[1], step[0]])
        self.step = np.array([step[1], step[0]], dtype=float)
        slopes = np.gradient(table, step[1], step[0])
        self.tables = [spline_filter(t, order=3, mode="nearest") for t in (table, slopes[1], slopes[0])]

    def __call__(self, u, v, slopes=False):
        u, v = np.broadcast_arrays(u, v)
        at = np.stack([(v - self.low[0]) / self.step[0], (u - self.low[1]) / self.step[1]])
        check_grid(at)
        out = [map_coordinates(t, at, order=3, mode="nearest", prefilter=False) for t in self.tables[: 3 if slopes else 1]]
        return out if slopes else out[0]


# Side wall: greatest half width at each station, and how far it falls away with height.
# The body-side moulding, not the sheet metal, reaches the overall width on the doors.
_WALL_Z = [-330, -200, -139, -100, -50, 0, 60, 130, 200, 330, 400, 450, 500, 550, 600, 650, 700, 760]
_WALL = {
    -700: (922, [110, 60, 32, 22, 14, 9, 6, 3, 1, 1, 30, 58, 80, 102, 126, 155, 190, 240]),
    -205: (922, [110, 60, 34, 24, 15, 10, 6, 3, 1, 1, 30, 58, 80, 102, 126, 155, 190, 240]),
    0: (922, [110, 62, 38, 27, 18, 12, 7, 3, 1, 1, 22, 44, 64, 85, 109, 137, 172, 225]),
    160: (920, [111, 64, 41, 30, 20, 14, 8, 4, 1, 0, 10, 22, 38, 57, 81, 110, 145, 200]),
    350: (919, [112, 66, 46, 35, 24, 17, 10, 5, 2, 0, 3, 7, 14, 26, 46, 76, 112, 170]),
    650: (917, [115, 72, 52, 41, 31, 23, 15, 7, 2, 0, 1, 2, 5, 13, 30, 56, 92, 150]),
    1600: (916, [116, 74, 54, 43, 33, 24, 16, 8, 3, 0, 1, 2, 5, 14, 32, 58, 92, 150]),
    2250: (914, [116, 74, 54, 43, 33, 24, 16, 8, 3, 0, 2, 5, 11, 25, 46, 75, 110, 165]),
    2500: (912, [116, 76, 58, 46, 35, 26, 17, 8, 3, 0, 2, 6, 14, 31, 54, 84, 118, 172]),
    2807: (909, [118, 80, 62, 50, 41, 34, 26, 16, 7, 0, 2, 5, 11, 23, 43, 72, 108, 170]),
    3060: (904, [125, 85, 64, 52, 44, 37, 30, 20, 9, 0, 1, 3, 8, 20, 38, 66, 104, 172]),
    3250: (898, [125, 85, 64, 52, 44, 37, 30, 20, 9, 0, 1, 3, 8, 20, 38, 66, 104, 172]),
    3950: (898, [125, 85, 64, 52, 44, 37, 30, 20, 9, 0, 1, 3, 8, 20, 38, 66, 104, 172]),
}
_wall = Sheet(_WALL_Z, list(_WALL), [[w - d for d in drop] for w, drop in _WALL.values()], (5, 25), (3.0, 3.0), False)


class End:
    """Nose or tail as one closed plan outline at each height.

    The outline is polar in a frame scaled by the local half width and depth. At its
    station it takes over from the side wall with the same position and slope.
    """

    def __init__(self, station, sign, shares, rows):
        self.station, self.sign = station, sign
        z = np.array(list(rows), dtype=float)
        y = np.array(list(rows.values()), dtype=float)
        depth = sign * (y[:, 0] - station)
        fine = np.arange(z[0], z[-1] + 1, 4.0)
        smooth_depth = gaussian_filter(np.pad(PchipInterpolator(z, depth)(fine), 24, mode="reflect", reflect_type="odd"), 1.8)[24:-24]
        self.depth = CubicSpline(fine, smooth_depth)
        u = np.arcsin(shares)
        t = np.linspace(0, np.pi / 2, 181)
        angle = np.linspace(0, np.pi / 2, 91)
        table = []
        for row, d in zip(y, depth):
            offset = np.r_[sign * (row[:-1] - station) / d, 0.0]
            e = PchipInterpolator(np.r_[-u[3:0:-1], u], np.r_[offset[3:0:-1], offset])(t)
            table.append(np.interp(angle, np.arctan2(np.sin(t), e), np.hypot(np.sin(t), e)))
        # Smoothing would push the widest point out by 1.5 mm. Take that back near the station.
        table, near = np.array(table), smooth((angle - 1.05) / (np.pi / 2 - 1.05))
        for _ in range(4):
            self.sheet = Sheet(angle, z, table, (angle[1], 4), (3.5, 1.8), "both")
            table -= (self.sheet(np.full(len(z), np.pi / 2), z) - 1)[:, None] * near

    def __call__(self, x, y, z):
        a, az, ay = _wall(z, y, slopes=True)
        d, dz = self.depth(z), self.depth(z, 1)
        s, e = x / a, self.sign * (y - self.station) / d
        r = np.maximum(np.hypot(s, e), 0.05)
        rho, turn, rise = self.sheet(np.arctan2(s, e), z, slopes=True)
        fs, fe = s / r - turn * e / r**2, e / r + turn * s / r**2
        along = fe * self.sign / d - fs * s * ay / a
        slope = np.sqrt((fs / a) ** 2 + along**2 + (fs * s * az / a + fe * e * dz / d + rise) ** 2)
        return (r - rho) / slope


# Nose: Y at each height and lateral station. X is a share of the local half width.
# A nearly flat ledge between Z 222 and Z 190 carries the lamps back from the bumper.
_NOSE_X = np.array([0, 165, 300, 440, 590, 700, 790, 861, 905, 917, 923]) / 923
_NOSE = {
    -330: [-850, -848, -838, -815, -775, -725, -665, -580, -465, -380, -205],
    -200: [-930, -928, -918, -895, -855, -808, -745, -655, -520, -410, -205],
    -115: [-985, -983, -971, -946, -906, -868, -812, -725, -575, -435, -205],
    -60: [-1020, -1017, -1000, -969, -927, -886, -829, -748, -578, -440, -205],
    -20: [-1046, -1042, -1024, -989, -941, -894, -833, -756, -588, -450, -205],
    60: [-1074, -1067, -1045, -1007, -954, -902, -836, -759, -596, -458, -205],
    110: [-1087, -1079, -1057, -1019, -962, -905, -837, -759, -598, -460, -205],
    155: [-1083, -1077, -1056, -1018, -961, -904, -834, -755, -595, -458, -205],
    178: [-1074, -1067, -1052, -1015, -958, -901, -830, -748, -590, -454, -205],
    190: [-1065, -1057, -1048, -1010, -953, -894, -820, -735, -580, -448, -205],
    200: [-1058, -1049, -1036, -996, -937, -877, -800, -706, -568, -452, -205],
    210: [-1052, -1042, -1018, -968, -908, -843, -762, -650, -515, -425, -205],
    222: [-1044, -1034, -990, -918, -844, -774, -686, -540, -442, -388, -205],
    262: [-1012, -1004, -966, -905, -838, -773, -684, -537, -440, -386, -205],
    300: [-980, -973, -946, -895, -832, -772, -682, -534, -438, -384, -205],
    340: [-945, -940, -920, -880, -825, -766, -676, -528, -434, -380, -205],
    400: [-890, -886, -870, -838, -787, -728, -638, -500, -415, -365, -205],
    450: [-835, -832, -816, -785, -735, -675, -588, -460, -388, -346, -205],
    640: [-560, -557, -545, -522, -485, -440, -372, -300, -260, -240, -205],
}
_nose = End(-205.0, -1, _NOSE_X, _NOSE)

# Tail: drawn centre profile and a plan offset for the bumper, the lamps and the deck.
# Corners: the rear photo's right silhouette, its left lamp end and the drawn lamp outline.
_TAIL_X = np.array([0, 165, 300, 440, 560, 640, 700, 750, 790, 820, 850, 870, 885, 896, 902]) / 902
_BUMPER = np.array([0, 3, 10, 25, 50, 77, 110, 150, 196, 238, 288, 336, 388, 462, 0])
_LAMPS = np.array([0, 0, 1, 3, 10, 31, 66, 122, 194, 268, 352, 411, 459, 493, 0])
_DECK = np.array([0, 0, 1, 3, 8, 22, 46, 88, 152, 224, 302, 360, 406, 451, 0])
_TAIL = {
    **{-330: 3600, -200: 3690, -110: 3745, -71: 3780, -48: 3805, -22: 3828, 6: 3849, 30: 3872, 59: 3889, 93: 3898},
    **{127: 3902, 162: 3904, 196: 3903, 231: 3901, 265: 3895, 298: 3886, 328: 3869, 350: 3842, 365: 3814, 389: 3788},
    **{421: 3768, 454: 3752, 505: 3749, 530: 3746, 553: 3739, 577: 3730, 596: 3717, 618: 3701, 640: 3680},
    **{700: 3610, 820: 3450},
}


def _tail_row(z, centre):
    offset = _BUMPER + (_LAMPS - _BUMPER) * smooth((z - 325) / 75)
    offset = offset + (_DECK - offset) * smooth((z - 470) / 150)
    # Low down the whole corner draws in with the shorter tail.
    offset = offset * min(1.0, (centre - 3230) / (674 if z < 300 else 521))
    return [*(centre - offset[:-1]), 3230.0]


_tail = End(3230.0, 1, _TAIL_X, {z: _tail_row(z, c) for z, c in _TAIL.items()})

# Top below the glass: drawn hood seam and belt at X 785, plus the crown above them.
_seam = curve("side", "hood_seam")
edge_height = monotone(
    [[-1100, 190], [-1000, 262], [-900, 306], [-800, 344], *(_seam + [0, 6]), [700, 604], [900, 605], [1200, 611], [1500, 619],
     [1800, 634], [2100, 652], [2300, 667], [2450, 686], [2600, 707], [2750, 721], [2850, 726], [2942, 726], [3050, 720],
     [3141, 712], [3250, 697], [3371, 675], [3476, 662], [3593, 645], [3690, 620], [3800, 585], [3950, 520]]
)
# The photos place the hood lip about 25 mm ahead of the drawing. Split the difference.
_hood = curve("side", "top")
_hood = _hood[_hood[:, 0] < 180] - [1, 0] * np.clip((-820 - _hood[_hood[:, 0] < 180][:, :1]) / 137, 0, 1) * 13
crown = monotone(
    [[-1100, 78], *[[y, z - float(edge_height(y))] for y, z in _hood[::-1]], [233, 14], [500, 12], [2600, 14], [2850, 19],
     [3000, 20], [3141, 18], [3250, 10], [3371, 7], [3950, 7]]
)
_TOP_X = np.array([0, 200, 400, 600, 700, 785, 860, 923, 1000])
_top_y = np.arange(-1100, 3951, 25)
_top = Sheet(
    _TOP_X, _top_y, [float(edge_height(y)) + float(crown(y)) * (1 - (_TOP_X / 785) ** 2.3) for y in _top_y], (10, 25), (2.5, 1.0)
)
# Paired creases drawn from the grille corners to the windshield corners. The left photo
# shows them reach the rear edge of the hood.
crease = monotone([[-930, 339], [-600, 440], [-200, 540], [300, 624]])
shoulder_radius = monotone(
    [[-1000, 60], [-820, 40], [-640, 42], [-450, 44], [-250, 42], [0, 42], [300, 48], [520, 50], [900, 42], [2100, 42],
     [2450, 55], [2800, 80], [3100, 62], [3380, 38], [3600, 34], [3800, 40]]
)

# Cabin: outer half width at each height, then a centre profile that sweeps back at the sides.
_CABIN_Z = [540, 600, 670, 735, 812, 872, 926, 960, 992, 1020, 1060, 1110]
_CABIN = {
    200: [874, 849, 818, 790, 755, 726, 699, 677, 652, 621, 550, 430],
    1000: [874, 849, 818, 790, 755, 726, 699, 677, 652, 621, 550, 430],
    1600: [866, 841, 810, 782, 747, 718, 691, 672, 651, 622, 552, 430],
    2270: [858, 833, 801, 773, 738, 709, 683, 665, 641, 609, 540, 420],
    2577: [853, 827, 796, 768, 733, 703, 676, 656, 631, 599, 530, 410],
    3400: [853, 827, 796, 768, 733, 703, 676, 656, 631, 599, 530, 410],
}
_cabin = Sheet(_CABIN_Z, list(_CABIN), list(_CABIN.values()), (5, 50), (2.0, 2.0), False)
_line = np.vstack([curve("side", "top")[::-1], curve("side", "backlight")[1:]])
_line = np.vstack([[[-400, 100], [-100, 400], [120, 540]], _line[_line[:, 0] > 200], [[3230, 668], [3330, 560], [3450, 380], [4000, -600]]])
# The drawn roof line stands 2.9 mm above the documented height. The height wins.
_line[:, 1] -= (_line[:, 1].max() - (HEIGHT - HUB_HEIGHT)) * smooth((_line[:, 1] - 750) / 250)
_roof_y = np.arange(-400, 4001, 20)
_roof = Sheet([0, 330, 660, 990], _roof_y, np.repeat(monotone(_line)(_roof_y)[:, None], 4, axis=1), (110, 20), (0.1, 1.2))


def around(x, y, z):
    """Signed distance to the plan outline at each height."""
    s, sz, sy = _wall(z, y, slopes=True)
    f = (x - s) / np.sqrt(1 + sz**2 + sy**2)
    for end in (_nose, _tail):
        hit = end.sign * (y - end.station) > 0
        if hit.any():
            f[hit] = end(x[hit], y[hit], z[hit])
    return f


def hood_lift(x, y):
    """Extra height toward the rear edge of the hood.

    The sedan photo puts that edge about 9 mm above the drawing and the front photo about
    13 mm. Split the difference. The cowl behind the edge keeps its height.
    """
    across = np.clip(1 - (x / 790) ** 4, 0, 1)
    return 7 * across * smooth((y + 650) / 450) * (1 - smooth((y - hood_edge(x) - 2) / 26))


def lower_body(x, y, z):
    t, tx, ty = _top(x, y, slopes=True)
    t = t + 5 * np.exp(-(((x - crease(y)) / 75) ** 2)) * smooth((y + 930) / 300) * smooth((430 - y) / 150)
    t = t + hood_lift(x, y)
    top = (z - t) / np.sqrt(1 + tx**2 + ty**2)
    return np.maximum(eased(around(x, y, z), top, shoulder_radius(y)), -290 - z)


def sweep(x, y):
    """Station on the centre line that has the same roof height."""
    front = 142 * (x / 738) ** 3.1 * smooth((1750 - y) / 650)
    rear = 225 * (x / 685) ** 2.4 * smooth((y - 1800) / 600)
    return y - front + rear


def greenhouse(x, y, z):
    s, sz, _ = _cabin(z, y, slopes=True)
    side = (x - s) / np.sqrt(1 + sz**2)
    x = np.minimum(x, 900)
    at = sweep(x, y)
    r, _, slope = _roof(np.minimum(x, 980), at, slopes=True)
    rx = slope * (sweep(x + 5, y) - at) / 5
    crowned = 22 * (x / 600) ** 2.5 * smooth((y - 900) / 500) * smooth((2500 - y) / 500)
    # The cabin volume stops inside the lower body, clear of the door skin.
    return np.maximum(eased(side, (z - r + crowned) / np.sqrt(1 + slope**2 + rx**2), 40.0), 515 - z)


def body(p):
    x, y, z = np.moveaxis(np.asarray(p, dtype=float), -1, 0)
    x = np.abs(x)
    return smin(lower_body(x, y, z), greenhouse(x, y, z), 9.0)


def normals(p, h=0.8, f=None):
    f = f or body
    g = np.stack([f(p + h * e) - f(p - h * e) for e in np.eye(3)], axis=-1)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)


def settle(p, times=4, reach=8.0, f=None):
    """Move nearby points onto the surface along its gradient."""
    f = f or body
    for _ in range(times):
        g = np.stack([f(p + 0.8 * e) - f(p - 0.8 * e) for e in np.eye(3)], axis=-1) / 1.6
        move = f(p) / np.maximum((g**2).sum(1), 0.05)
        p = p - g * np.clip(move, -reach, reach)[:, None]
    return p


def _march(c, d, start):
    """First crossing from outside along c + t d, in units of d."""
    size = np.linalg.norm(d, axis=1)
    t = np.full(len(d), float(start))
    for _ in range(26):
        t = np.maximum(t - 0.8 * body(c + d * t[:, None]) / size, 0)
    for _ in range(6):
        h = 0.4 / size
        a, b = body(c + d * t[:, None]), body(c + d * (t + h)[:, None])
        t = np.maximum(t - np.clip(a * h / np.where(np.abs(b - a) < 0.02, 0.02, b - a), -12 / size, 12 / size), 0)
    return c + d * t[:, None]


def cast(p, axis, sign):
    """Lift points of a view onto the surface, looking along one axis."""
    c = np.array(p, dtype=float)
    c[:, axis] = {0: 0.0, 1: 1400.0, 2: 200.0}[axis]
    d = np.zeros((len(c), 3))
    d[:, axis] = sign * {0: 1000.0, 1: 2700.0, 2: 1000.0}[axis]
    return _march(c, d, 1.0)


OUTLINES = {q["name"]: q for q in EVIDENCE["outlines"]}


def traced(name, station=None):
    """Outline read from a photo, placed on the surface or on a plane of constant Y."""
    q = OUTLINES[name]
    eye, d = photo_ray(LANDMARKS["cameras"][q["view"]], q["pixels"], q["view"])
    if station is None:
        t = np.full(len(d), 2000.0)
        for _ in range(110):
            t += 0.8 * body(eye + d * t[:, None])
    else:
        t = (station - eye[1]) / d[:, 1]
    return (eye + d * t[:, None]) * [q["sign"], 1, 1]
