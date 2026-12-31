"""Grille, lower opening with fog lamps, handles, exhaust, wipers and backings.

Positions come from the photos and the drawings. Wall depths, bar sections and everything
behind an opening are visual estimates.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from ..common import kit as K
from ..common.mesh import EMPTY, Mesh, clip, grid, hem, outward, returns, shaded, split, tube, unit
from ..common.surface import fair, half, poly, soft
from . import badges
from .datums import WB
from .shape import LANDMARKS, SURFACE, VIEWS, line, mark

S = SURFACE


def ahead(p):
    return -250 - p[:, 1]


def behind(p):
    return p[:, 1] - 3150


def half_width(y, z):
    """Half width of the body side at a place, from the outside in."""
    y, z = np.broadcast_arrays(np.asarray(y, dtype=float), np.asarray(z, dtype=float))
    return S.lift(np.c_[y.ravel(), z.ravel()], "side")[:, 0].reshape(y.shape)


# ---- front bumper ---------------------------------------------------------------------

MOUTH_TOP, MOUTH_LOW = 57.0, -7.0


def mouth_outline():
    """One long opening. The fog lamps sit at its ends and the drawing divides the middle."""
    top = S.traced("fogPocketTop")
    low = S.traced("lipTop")
    top = top[np.argsort(top[:, 0])][:, [0, 2]]
    low = low[np.argsort(low[:, 0])][:, [0, 2]]
    low = low[low[:, 0] > 395] + [0, 5]
    tip = max(top[-1, 0], low[-1, 0]) + 2
    p = np.vstack([[[0, MOUTH_TOP], [430, MOUTH_TOP]], top[top[:, 0] > 470], [[tip, (top[-1, 1] + low[-1, 1]) / 2]], low[::-1], [[330, MOUTH_LOW], [0, MOUTH_LOW]]])
    return soft(half(fair(p, False, 60, 10)), 14)


def fog_face():
    """Upright plane through the solved corners of the fog lamp glass."""
    a, b = (mark("fogInTop")[0] + mark("fogInLow")[0]) / 2, mark("fogOut")[0]
    way = unit(b[:2] - a[:2])
    return a, way, np.array([way[1], -way[0], 0.0])


def on_plane(name, a, n):
    """Photo outline on an upright plane."""
    q = S.outlines[name]
    eye, d = VIEWS.ray(LANDMARKS["cameras"][q["view"]], q["pixels"], q["view"])
    eye, d = eye * [q["sign"], 1, 1], d * [q["sign"], 1, 1]
    return eye + d * (((a - eye) @ n) / (d @ n))[:, None]


def mouth(kit, rest):
    shape = mouth_outline()
    hole = S.region(shape, "front", ahead, 2.0)
    inside, rest = split(rest, hole, 0)
    kit.wide.append((hole, 9.0, 30.0, (0, 1, 0)))
    kit.add("intake", "liner", Mesh(inside.p + [0, 150, 0], inside.n, inside.t))
    kit.add("intake", "liner", returns(inside, direction=np.array([0, 150.0, 0])))
    # Divider in the middle, drawn as a narrow upright panel.
    z = np.linspace(MOUTH_LOW - 6, MOUTH_TOP + 6, 8)
    face = S.lift(np.c_[0 * z, z], "front")[:, None] + [0, 46, 0]
    x = np.array([-24, -24, -22, -18, 0, 18, 22, 24, 24])
    d = np.array([80, 6, 2, 0, 0, 0, 2, 6, 80])
    post = grid(face + np.stack([x + 0 * z[:, None], d + 0 * z[:, None], 0 * x + 0 * z[:, None]], axis=-1))
    kit.add("intake", "trim", outward(post, np.array([0, -850.0, 20])), K.BUILT)
    # Painted pillar between the opening and each fog lamp, just behind the bumper's face.
    x = np.array([402, 402, 404, 409, 418, 433, 442, 447, 449, 449.0])
    d = np.array([90, 14, 7, 3, 2, 2, 3, 7, 14, 90.0])
    z = np.linspace(MOUTH_LOW - 8, MOUTH_TOP + 8, 9)
    q = np.stack(np.meshgrid(z, x, indexing="ij"), axis=-1)
    pillar = S.lift(q[..., ::-1].reshape(-1, 2), "front").reshape(*q.shape[:2], 3) + np.array([0, 1.0, 0]) * d[None, :, None]
    kit.add("intake", "lower", outward(grid(pillar), np.array([425, -850.0, 25])))
    fog(kit)
    return rest


def fog(kit):
    a, way, n = fog_face()
    q = on_plane("fogLens", a, n)
    flat = np.c_[(q - a)[:, :2] @ way, q[:, 2]]
    lens = soft(poly(fair(flat, corner=60, blur=4)), 6)
    place = lambda uv, depth: a * [1, 1, 0] + np.c_[uv[:, :1] * way, uv[:, 1]] - n * np.reshape(depth, (-1, 1))  # noqa: E731

    def sheet(region, depth, step=4.0):
        xy, t = K.triangulate(region, step)
        value = depth(*xy.T) if callable(depth) else np.full(len(xy), float(depth))
        m = Mesh(place(xy, value), np.tile(n, (len(xy), 1)), t)
        return outward(shaded(m) if callable(depth) else m, a - n * 500)

    kit.add("fogLamp", "outerlens", sheet(lens.buffer(-3), 0.0, 6.0))
    ring = lens.difference(lens.buffer(-4))
    kit.add("fogLamp", "alloy", sheet(ring, -1.0, 2.5))
    outer = np.array(lens.segmentize(4.0).exterior.coords)[:-1]
    edge = [place(outer, d) for d in (-1.0, 24.0)]
    kit.add("fogLamp", "trim", outward(grid(np.stack(edge), closed=True), np.append(place(np.array([[lens.centroid.x, lens.centroid.y]]), 10.0)[0][:2], lens.centroid.y)))
    u0, _, u1, _ = lens.bounds
    c = np.array([u0 + 0.42 * (u1 - u0), lens.centroid.y])
    bowl = lambda u, v: np.clip(46 - ((u - c[0]) ** 2 / 210 + (v - c[1]) ** 2 / 30), 5, 46) + 0.7 * np.cos(2 * np.pi * u / 11)  # noqa: E731
    kit.add("fogLamp", "chrome", sheet(lens.buffer(-3.5), bowl, 3.0))
    p = place(np.tile(c, (4, 1)), np.array([44.0, 20.0, 14.0, 12.0]))
    kit.add("fogLamp", "chrome", tube(p, [8, 8, 5.5, 0.3], 18))


def grille_outline():
    """Half of the dark opening as (X, Z), from the straight front photo with both ends averaged."""
    p = S.traced("grilleOpening")[:, [0, 2]]
    p = p[p[:, 0] > 2]
    return half(fair(np.vstack([[0, p[0, 1]], p, [0, p[-1, 1]]]), False, 70, 8))


def grille(kit, rest):
    shape = grille_outline()
    # The painted edge rolls inward by 14 mm and ends at the dark opening.
    hole = S.region(shape.buffer(14.0), "front", ahead, 2.0)
    inside, rest = split(rest, hole, 0)
    kit.wide.append((hole, 14.0, 20.0, (0, 1, 0)))
    kit.add("grille", "liner", Mesh(inside.p + [0, 66, 0], inside.n, inside.t))
    kit.add("grille", "liner", returns(inside, direction=np.array([0, 66.0, 0])))
    back = np.array([0, 24.0, 0])
    # Flat black frame, wider at the top than at the sides and the bottom.
    low, high = shape.bounds[1], shape.bounds[3]
    clear = shape.buffer(-9.0).intersection(sh.box(-900, 0, shape.bounds[2] - 11, high - 16)).buffer(-8).buffer(8)
    right = sh.box(0, 0, 900, 900)
    xy, t = K.triangulate(shape.buffer(1.0).difference(clear).intersection(right), 5.0)
    p = S.lift(xy, "front") + back
    m = shaded(outward(Mesh(p, S.normals(p - back), t), np.array([0, 0.0, 320])))
    kit.add("grille", "trim", m)
    kit.add("grille", "trim", hem(m, 14.0, 1.5, lambda q: q[:, 0] > 1, (0, 1, 0)))
    # Evenly spaced bars that follow the bumper's curve. Two of them are thicker.
    a, b = clear.bounds[1], clear.bounds[3]
    for k, z in enumerate(np.linspace(b, a, 14)[1:-1], 1):
        cut = clear.intersection(sh.LineString([(0, z), (600, z)]))
        if cut.is_empty:
            continue
        x = np.linspace(0, cut.bounds[2] + 4, 40)
        p = S.lift(np.c_[x, np.full(40, z)], "front") + back + [0, 6, 0]
        wide = 1.7 if k in (5, 9) else 1.0
        rows = [p + [0, dy, dz * wide] for dy, dz in ((24, 2.2), (4, 2.4), (0.8, 2.0), (0, 0), (0.8, -2.0), (4, -2.4), (24, -2.2))]
        m = grid(np.stack(rows, axis=1))
        kit.add("grille", "trim", outward(m, np.repeat(p + [0, 12, 0], len(rows), axis=0)))
    # Emblem on an upright bar that follows the slope of the grille.
    post = S.lift(np.c_[np.zeros(9), np.linspace(low + 6, high - 6, 9)], "front") * [0, 1, 1] + [0, 28, 0]
    kit.add("grille", "trim", tube(post, 3.8, 10), K.BUILT)
    badges.crest(kit)
    return rest


# ---- sides ----------------------------------------------------------------------------


def belt(y):
    """Lower edge of the side glass."""
    p = np.vstack([line("glassLow", 760.0), line("glassRear", 700.0)])
    low = {}
    for a, b in p:
        k = round(a / 60)
        low[k] = min(low.get(k, 1e9), b)
    q = np.array([[k * 60, v] for k, v in sorted(low.items()) if v < 700])
    return np.interp(y, *q.T)


def belt_low(y):
    """Lower edge of the strip below the side windows."""
    p = line("belt", 840.0)
    return np.interp(y, *p[np.argsort(p[:, 0])].T)


def handle(kit, name, leaf, front):
    key = "handleFront" if front else "handleRear"
    ring, cup = (poly(fair(line(k, 880.0, 4.0))) for k in (key, key + "Cup"))
    y0, z0, y1, z1 = cup.bounds
    lock = (y1 - 0.24 * (y1 - y0), z0 + 0.27 * (z1 - z0)) if front else None
    return K.flap_handle(kit, name, leaf, ring, cup, lock)


def wipers(kit, window):
    """Two parked blades behind the hood edge, placed from the high front photo. Their shape is an estimate."""
    from .parts import glass_base

    if window and not (window[0] < 520 and window[1] > 200):
        return
    t = np.linspace(0, 1, 40)
    for a, b in ((600.0, -15.0), (-190.0, -775.0)):
        x = a + (b - a) * t

        def along(aft, height, x=x):
            """A line behind the lower edge of the glass, at a height above it."""
            p = S.lift(np.c_[np.abs(x), glass_base(x) + aft], "top") * np.c_[np.sign(x) + (x == 0), np.ones(len(x)), np.ones(len(x))]
            return p + S.normals(p) * np.reshape(height, (-1, 1))

        # Both lie down in the trough. From the height of the photos the hood hides them.
        blade = along(6 + 16 * t**2, 3 + 2 * t)
        arm = along(-16 + 26 * (t / 0.5) ** 1.5, 4 + 10 * t)[:21]
        kit.add("wipers", "trim", tube(blade, np.r_[0.3, np.full(38, 4.0), 0.3], 8), K.BUILT)
        kit.add("wipers", "trim", tube(arm, np.r_[np.linspace(6.5, 4, len(arm) - 1), 0.3], 8), K.BUILT)


# ---- rear -----------------------------------------------------------------------------


def _exhaust_places():
    """Both tips on one plane just ahead of the bumper's rear face, from the 1997 rear photo."""
    y = 3786.0
    out = []
    for name in ("exhaustA", "exhaustB"):
        q = S.outlines[name]
        eye, d = VIEWS.ray(LANDMARKS["cameras"][q["view"]], q["pixels"], q["view"])
        p = eye + d * ((y - eye[1]) / d[:, 1])[:, None]
        out.append((np.array([np.abs((p[:, 0].min() + p[:, 0].max()) / 2), y, (p[:, 2].min() + p[:, 2].max()) / 2]), np.ptp(p[:, 2]) / 2))
    return out


TIPS = _exhaust_places()
BORES = tuple(("exhaust", (float(c[0]), float(c[2])), float(c[1])) for c, _ in TIPS[:1])


def exhaust(kit, window):
    """Twin round tips on the right side only. Their length and wall are estimates."""
    if window and not (window[0] < 3790 and window[1] > 3500):
        return
    a = np.linspace(0, 2 * np.pi, 49)[:-1]
    for c, r in TIPS:
        ring = lambda back, q, c=c: np.c_[c[0] + q * np.sin(a), np.full(48, c[1] + back), c[2] + q * np.cos(a)]  # noqa: E731
        out = grid(np.stack([ring(*q) for q in ((-190, r + 3), (-6, r + 3), (-1.5, r + 2.2), (0, r + 0.5), (-1.5, r - 1.2), (-6, r - 2))]), closed=True)
        kit.add("exhaust", "chrome", outward(out, np.append(c[:1], [c[1] - 95, c[2]]) + 0 * out.p), K.MIRRORED)
        bore = grid(np.stack([ring(*q) for q in ((-6, r - 2), (-60, r - 2.5), (-150, r - 4), (-150, 0.5))]), closed=True)
        kit.add("exhaust", "liner", outward(bore, np.append(c[:1], [c[1] - 95, c[2]]) + 0 * bore.p).flipped(), K.MIRRORED)


def lock(kit, lid):
    """Trunk lock."""
    if not len(lid.t) or lid.p[:, 1].max() < 3700:
        return lid
    z = mark("lock")[0][2]
    cup, lid = split(lid, S.region(sh.Point(0, z).buffer(14.5, 32), "rear", behind, 1.5), 1.0)
    kit.add("decklid", "steel", cup.moved(1.0))
    kit.add("decklid", "steel", hem(cup.moved(1.0), 6.0, 1.0))
    return lid


# ---- hidden backings ------------------------------------------------------------------


def cabin(kit, panels, rear_glass):
    """Dark inner faces and a cover at belt height. No interior is claimed."""
    for m in panels:
        m = clip(m, lambda p: p[:, 2] - 545).moved(-15.0)
        # Drop the few triangles that a tight outside corner turns over.
        if not len(m.t):
            continue
        face = np.cross(m.p[m.t[:, 1]] - m.p[m.t[:, 0]], m.p[m.t[:, 2]] - m.p[m.t[:, 0]])
        good = (face * m.n[m.t].sum(1)).sum(1) > 0
        kit.add("innerTrim", "trim", Mesh(m.p, m.n, m.t[good]).compact().flipped() if good.any() else EMPTY)
    from .parts import glass_base, hood_edge

    y = np.linspace(210, 3090, 72)
    z = np.interp(y, [210, 600, 2600, 3090], [556, 580, 640, 680])
    w = np.minimum(half_width(y, z) - 44, np.interp(y, [210, 330, 470, 560], [560, 700, 790, 900]))
    x = np.linspace(0, 1, 14)
    kit.add("backing", "liner", grid(np.stack([np.c_[x * a, np.full(14, b), np.full(14, c)] for a, b, c in zip(w, y, z)])))
    # Rear end of the cover, up to the black border of the glass.
    pane = rear_glass.buffer(-14)
    x = np.linspace(0, 0.95, 30) * pane.bounds[2]
    edge = [pane.intersection(sh.LineString([(a, 2500), (a, 3400)])).bounds[3] for a in x]
    top = S.lift(np.c_[x, edge], "top")
    shelf = grid(np.stack([np.c_[x / x[-1] * w[-1], np.full(30, y[-1]), np.full(30, z[-1])], top - 7 * S.normals(top)]))
    kit.add("backing", "liner", outward(shelf, np.array([0.0, 3700, 600])))
    # Front end, under the cowl.
    x = np.linspace(0, 780, 34)
    top = S.lift(np.c_[x, (hood_edge(x) + glass_base(x)) / 2 + 20], "top") - [0, 0, 15]
    kit.add("backing", "liner", outward(grid(np.stack([top * [1, 1, 0] + [0, 0, 548], top])), np.array([0.0, -500, 570])))


def underside(kit, window):
    """Wheel housings and plain plates that stop light. They do not describe the underbody."""

    def floor(y):
        return np.interp(y, [-760, -520, -400, 3050, 3300, 3570], [-38, -58, -104, -104, -78, -60])

    # The lower front end of each opening belongs to the line of the next panel.
    for axle, name in ((0.0, ("chin", "archFrontFore", "archFrontAft")), (WB, ("rocker", "archRear", "archRearAft"))):
        if window and not (window[0] < axle + 400 and window[1] > axle - 400):
            continue
        p = np.vstack([line(k) for k in name])
        p = p[(np.abs(p[:, 0] - axle) < 420) & (p[:, 1] > -110)]
        d = p[np.argsort(np.arctan2(p[:, 0] - axle, p[:, 1]))] - [axle, 0]
        keep = np.r_[True, np.hypot(*np.diff(d, axis=0).T) > 6]
        d = d[keep]
        # The outer edge tucks in behind the fender flange, 8 mm inside the skin.
        skin_ = np.minimum(half_width(axle + d[:, 0] * 1.03, d[:, 1] * 1.03) - 8, 898)
        rows = [np.c_[skin_, axle + d[:, 0] * 1.012, d[:, 1] * 1.012]]
        for x, k in ((np.minimum(840, skin_ - 25), 1.035), (560, 1.035), (558, 0.6), (558, 0.03)):
            rows.append(np.c_[np.broadcast_to(x, len(d)), axle + d[:, 0] * k, d[:, 1] * k])
        kit.add("wheelhouse", "liner", outward(grid(np.stack(rows)), np.array([700, axle, -40.0])).flipped())
        # The openings end above the rockers. Close the view across the car below them.
        y = np.linspace(*((-405, 500) if axle == 0 else (WB - 480, WB + 400)), 28)
        across = grid(np.stack([np.c_[np.full(28, 560.0), y, floor(y) + (14 - floor(y)) * k] for k in (0.0, 0.5, 1.0)]))
        kit.add("wheelhouse", "liner", outward(across, np.array([0.0, axle, -60.0])))
    # Ends of the hollow rockers, behind their rounded corners.
    z = np.linspace(-92, 40, 12)
    for y, sign in ((455.0, -1), (WB - 440, 1)):
        if not window or window[0] < y < window[1]:
            end = sh.Polygon([(562, -92), *zip(half_width(y, z) - 22, z), (562, 40)])
            kit.add("wheelhouse", "liner", K.upright(end, y, sign, 20.0))
    # Inner side of the rockers, from the floor down to the flange along their lower edge.
    foot = line("rocker")
    foot = foot[(foot[:, 0] < WB - 397) & (foot[:, 1] < -100)]
    y = np.linspace(410, WB - 400, 46)
    low = np.interp(y, *foot[np.argsort(foot[:, 0])].T) + 2
    inner = np.stack([np.c_[np.full(46, 780.0), y, floor(y)], np.c_[half_width(y, low) - 20, y, low]])
    kit.add("backing", "liner", outward(grid(inner), np.array([900, 1400.0, -60])))
    # Behind the rear corners of the bumper.
    y = np.linspace(WB + 400, 3560, 12)
    across = [np.c_[np.interp(y, [WB + 400, 3560], [560, 698]), y, floor(y) + (130 - floor(y)) * k] for k in (0.0, 0.5, 1.0)]
    kit.add("backing", "liner", outward(grid(np.stack(across)), np.array([0.0, 3400, 0])))
    y = np.linspace(-760, 3570, 88)
    near = (np.abs(y) < 420) | (np.abs(y - WB) < 420)
    w = np.where(near, 558, np.interp(y, [-760, -500, 3300, 3570], [600, 790, 790, 700]))
    x = np.linspace(0, 1, 10)
    plate = grid(np.stack([np.c_[x * a, np.full(10, b), np.full(10, c)] for a, b, c in zip(w, y, floor(y))]), flip=True)
    if window:
        plate = clip(plate, lambda p: np.minimum(p[:, 1] - window[0], window[1] - p[:, 1]))
    kit.add("backing", "liner", plate)
    if not window or window[1] > 3700:
        # From its rear end up to the inside of the bumper's lower edge.
        from .parts import lower_outline

        foot = np.array(lower_outline().exterior.coords)
        foot = foot[(foot[:, 0] > 3230) & (foot[:, 1] < 120)]
        foot = foot[np.argsort(foot[:, 0])]
        x = np.linspace(0, 705, 48)
        z = np.zeros(48)
        for _ in range(4):
            edge = S.lift(np.c_[x, z], "rear")
            z = np.interp(edge[:, 1], *foot.T) + 7
        edge = edge - 7 * S.normals(edge)
        near = np.c_[x * 698 / 705, np.full(48, 3560.0), np.full(48, -61.0)]
        rows = np.stack([near, near * 0.45 + edge * 0.55 - [0, 0, 10], edge])
        kit.add("backing", "liner", outward(grid(rows), np.array([0.0, 3500, 400])))
        # The plate behind the corner of the bumper runs on above the outer end of this one.
        side = rows[:, -1]
        kit.add("backing", "liner", outward(grid(np.stack([side, side * [1, 1, 0] + [0, 0, 130]])), np.array([0.0, 3560, 0])))
    # Black air dam below the front bumper. Its lower edge is placed by two photos of a real
    # car. The side drawing shows its outer end. Its depth is an estimate.
    if not window or window[0] < -560:
        at = [0, 255, 400, 511, 550, 577, 590, 596]
        x = np.unique(np.r_[np.linspace(0, 540, 22), np.linspace(540, 596, 15)])
        low = PchipInterpolator(at, [-151, -150, -149, -148, -146, -140, -122, -99])(x)
        y = PchipInterpolator(at, [-900, -885, -866, -840, -822, -800, -772, -745])(x)
        rows = [(0, -44 + 0 * x), (-3, 0.5 * low - 22), (0, low + 9), (4, low + 2), (12, low), (60, low + 2), (150, np.full(len(x), -88.0))]
        kit.add("intake", "trim", outward(grid(np.stack([np.c_[x, y + d, z] for d, z in rows])), np.array([200, -600.0, -90])))


__all__ = ["BORES", "belt", "cabin", "exhaust", "fog", "grille", "handle", "lock", "mouth", "underside", "wipers"]
