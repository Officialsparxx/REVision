"""Headlamps, tail lamps and the plate pocket between them.

Outlines, the split between the units and the amber parts come from photos of a real car.
The lamp glass is much flatter than the bumper cover, so its inner end sits deep in a
painted scoop. Reflectors, bulb covers and ribs are visual estimates.
"""

from functools import lru_cache

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from shapely.affinity import translate

from ..common.kit import between, by_side
from ..common.mesh import Mesh, channel, clip, grid, hem, join, oriented, ribbon, shaded, split, tube, unit
from ..common.surface import Field, fair, half, poly, smooth, soft
from .shape import LANDMARKS, SURFACE, VIEWS, averaged, crossing, mark

S = SURFACE


def ahead(p):
    return -250 - p[:, 1]


def behind(p):
    return p[:, 1] - 3150


class Face:
    """Lamp glass between its lower and its upper edge. Places are (length from the inner end, Z)."""

    LEVEL = 345.0
    # Visible part of the glass, once it is known.
    inside = None

    def __init__(self, low, high):
        """Both edges as points (X, Y, Z), station by station from the inner end outward."""
        low, high = np.array(low, dtype=float), np.array(high, dtype=float)
        rake = (high - low)[:, :2] / (high - low)[:, 2:]
        p = np.c_[low[:, :2] + rake * (self.LEVEL - low[:, 2:]), rake]
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
        t = np.arange(0, d[-1], 2.0)
        q = np.stack([PchipInterpolator(d, v)(t) for v in p.T], axis=1)
        q = gaussian_filter1d(q, 14, axis=0, mode="nearest")
        self.curve, self.rake = q[:, :2], q[:, 2:]
        self.length = np.r_[0, np.cumsum(np.hypot(*np.diff(self.curve, axis=0).T))]
        self.way = unit(np.gradient(self.curve, axis=0))

    def point(self, s, z, depth=0.0):
        """Place on the glass, moved inward by a depth. Returns points and outward normals."""
        x, y, a, b, u, v = (np.interp(s, self.length, q[:, i]) for q in (self.curve, self.way, self.rake) for i in (0, 1))
        # The curve runs from the inner end outward, so its outer side is on the right.
        n = unit(np.stack([b, -a, a * v - b * u], axis=-1))
        up = z - self.LEVEL
        p = np.stack([x + u * up, y + v * up, z + 0 * x], axis=-1)
        return p - n * np.reshape(depth, np.shape(depth) + (1,) * (np.ndim(p) - np.ndim(depth))), n

    def gap(self, p):
        """Rough distance in front of the glass along Y, and the place behind it."""
        order = np.argsort(self.curve[:, 0])
        s = np.interp(np.abs(p[:, 0]), self.curve[order, 0], self.length[order])
        y, v = np.interp(s, self.length, self.curve[:, 1]), np.interp(s, self.length, self.rake[:, 1])
        return y + v * (p[:, 2] - self.LEVEL) - p[:, 1], s

    def seen(self, name):
        """Photo outline on the glass, as (length, Z)."""
        q = S.outlines[name]
        eye, d = VIEWS.ray(LANDMARKS["cameras"][q["view"]], q["pixels"], q["view"])
        eye, d = eye * [q["sign"], 1, 1], d * [q["sign"], 1, 1]
        t = np.linspace(2500, 11000, 900)
        out = []
        for way in d:
            p = eye + way * t[:, None]
            g, s = self.gap(p)
            k = int(np.argmax((g[:-1] > 0) & (g[1:] <= 0)))
            w = g[k] / (g[k] - g[k + 1])
            out.append([s[k] + (s[k + 1] - s[k]) * w, p[k, 2] + (p[k + 1, 2] - p[k, 2]) * w])
        return np.array(out)

    def held(self, p, place):
        """Keep the edge of the glass 4 mm below the paint.

        From 35 mm inside its edge the glass may stand up to 12 mm in front of the even body
        surface. The photos show it bulge out from under the hood.
        """
        free = 0.0 if self.inside is None else 16.0 * smooth(self.inside(*place.T) / 35)
        for _ in range(3):
            p = p - S.normals(p) * np.maximum(S(p) + 4.0 - free, 0)[:, None]
        return p

    def patch(self, polygon, step, depth=0.0):
        """Mesh of the glass inside a (length, Z) outline, or of a face at a depth behind it.

        depth may be a function of the place. What lies behind the glass follows it.
        """
        a, b, c, d = polygon.bounds
        s, z = (np.arange(int((hi - lo) / h) + 3) * h + lo - h for lo, hi, h in ((a, c, step[0]), (b, d, step[1])))
        q = np.stack(np.meshgrid(s, z, indexing="ij"), axis=-1)
        p, n = self.point(q[..., 0], q[..., 1])
        m = grid(p)
        m = oriented(Mesh(m.p, n.reshape(-1, 3), m.t))
        field = Field(polygon, 20, 1.0)
        flat = q.reshape(-1, 2)
        # The mesh keeps its places as extra columns while it is cut.
        carried = Mesh(np.c_[m.p, flat], m.n, m.t)
        cut = _clip_flat(carried, field)
        place = cut.p[:, 3:]
        value = depth(*place.T) if callable(depth) else depth
        value = np.broadcast_to(value, len(cut.p))
        return shaded(Mesh(self.held(cut.p[:, :3], place) - cut.n * value[:, None], cut.n, cut.t)), place


def _clip_flat(mesh, field):
    from ..common import mesh as M

    d = field(mesh.p[:, 3], mesh.p[:, 4])
    m, side = M.cut(mesh, d)
    return Mesh(m.p, m.n, m.t[side > 0]).compact()


# ---- front ----------------------------------------------------------------------------


# The two joints of the corner lamp are seen through the glass. Its outline against the background in
# four photos of both cars shows how far the glass stands in front of them.
IN_FRONT = {"splitLow": 15.0, "splitTop": 15.0, "ambLow": 8.0, "ambTop": 8.0}


def glass():
    """Headlamp glass through its edges. One low and one high photo place the inner two thirds,
    the solved landmarks of all views the corner lamp."""
    x = (450.0, 500.0, 560.0, 620.0, 680.0)
    low = [crossing("lampLowHigh", "lampLowFront", a) for a in x]
    high = [crossing("lampTopHigh", "lampTopFront", a) for a in x]
    joint = {k: mark(k)[0] for k in IN_FRONT}
    joint = {k: p + d * unit(S.normals(p[None])[0] * [1, 1, 0]) for (k, p), d in zip(joint.items(), IN_FRONT.values())}
    low += [joint["splitLow"], joint["ambLow"]]
    high += [joint["splitTop"], joint["ambTop"]]
    tip = mark("lampTip")[0]
    low.append(tip - [1, 8, 26])
    high.append(tip + [-1, -2, 26])
    # Run on at both ends, so every outline and the painted opening fit on the surface.
    for q in (low, high):
        q.insert(0, q[0] + (q[0] - q[1]) * 2.6)
        q.append(q[-1] + (q[-1] - q[-2]) * 0.35)
    return Face(low, high)


def height(polygon, s):
    """Lowest and highest place of an outline at a length."""
    cut = polygon.intersection(sh.LineString([(s, -500), (s, 1500)]))
    return cut.bounds[1::2] if not cut.is_empty else (np.nan, np.nan)


def scoop(near):
    """Painted opening around the lamp, as (length around the nose, Z).

    It follows the glass closely from the corner lamp outward. Inboard its upper edge is the
    hood as seen from above, and it grows wider toward the bottom and the inner end, where
    the outline comes from the 1997 photo.
    """
    wide = poly(fair(S.flat(S.traced("lampOpening"), "nose"), blur=8))
    end = S.flat(S.traced("lampSplit"), "nose")[:, 0].mean()
    edge = S.flat(S.traced("lampTopHigh"), "nose")
    edge = edge[np.argsort(edge[:, 0])]
    slope, base = np.polyfit(*edge[:7].T, 1)
    s = np.arange(wide.bounds[0] + 1.5, end, 4.0)
    rows = []
    for a in s:
        hood = np.interp(a, *edge.T) if a > edge[0, 0] else base + slope * a
        tight = height(near, a)
        low, high = height(wide, a) if a < wide.bounds[2] - 2 else tight
        if a < near.bounds[0] + 10:
            rows.append((min(hood + 0.5, high), low))
            continue
        # Both edges close in on the glass toward the corner lamp.
        k, m = smooth((end - a) / 70), smooth((end - 20 - a) / 170)
        rows.append((k * (hood + 0.5) + (1 - k) * (tight[1] + 5), min(tight[0] - 5, m * low + (1 - m) * (tight[0] - 5))))
    top, low = np.array(rows).T
    inner = poly(np.vstack([np.c_[s, top], np.c_[s, low][::-1]]))
    return soft(near.buffer(5.0).union(inner).buffer(0), 9)


def raised(face, lens, opening):
    """Let the glass run on behind the upper edge of the opening, where it lies deep."""
    a, _, b, _ = lens.bounds
    s = np.arange(a + 12, b - 5, 4.0)
    top = np.array([height(lens, q)[1] for q in s])
    p, _ = face.point(s, top)
    edge = np.array([height(opening, q)[1] for q in S.flat(p, "nose")[:, 0]])
    more = np.nan_to_num(edge - top) - 3 + 16 * smooth((-S(p) - 8) / 25)
    ends = smooth((s - s[0]) / 45) * smooth((s[-1] - s) / 25)
    new = gaussian_filter1d(top + ends * np.maximum(more, 0), 3, mode="nearest")
    middle = lens.centroid.y
    lens = lens.union(poly(np.vstack([np.c_[s, new], [[s[-1], middle], [s[0], middle]]]))).buffer(0)
    return soft(poly(fair(np.array(lens.simplify(0.4).segmentize(8.0).exterior.coords)[:-1], corner=80, blur=9)), 8)


def head(kit, rest):
    face = glass()
    opening = scoop(poly(fair(S.flat(S.traced("lampLens"), "nose"), blur=6)))
    lens = raised(face, soft(poly(fair(face.seen("lampLens"), blur=5)), 8), opening)
    hole = S.region(opening, "nose", ahead)
    _, rest = split(rest, hole, 0)
    # The bumper cover, the hood and the fender roll straight into the recess, without a seam.
    kit.wide.append((hole, 1.5, 4.0, (0, 1, 0)))

    # Painted walls from the edge of the opening back to a plate just behind the glass.
    edge = np.array(opening.segmentize(6.0).exterior.coords)[:-1]
    p = S.lift(edge, "nose")
    n = S.normals(p)
    p = p - n * 1.5
    _, s = face.gap(p)
    around = poly(np.c_[s, p[:, 2]])
    face.inside = Field(around.intersection(lens), 40, 2.0)
    front, way = face.point(s, p[:, 2])
    back = face.held(front, np.c_[s, p[:, 2]]) - 9.0 * way
    k = np.arange(len(p))
    # The walls run level into the car while the bumper below the lamp slopes, so their own
    # direction gives their normals. All of them face into the opening. One sign serves the
    # whole ring, because the lamp sweeps back too far to judge it from the middle.
    side = unit(np.cross(np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0), back - p))
    side = side * np.sign(((back.mean(0) - p) * side).sum())
    walls = ribbon(np.c_[k, np.roll(k, -1)], [p, p * 0.6 + back * 0.4, back], [side, side, side])
    kit.add("headlamp", "paint", walls)
    around = around.buffer(5)
    # Dark seal around the glass. The photos show it much wider at the inner end.
    a = lens.bounds[0]
    wide = [lens.buffer(w).intersection(sh.box(a - 40, 0, a + reach, 900)) for w, reach in ((15, 14), (13, 34), (11, 56), (9, 80), (7, 106))]
    seal = sh.union_all([lens.buffer(4.5), *wide]).buffer(20).buffer(-20)
    kit.add("headlamp", "paint", face.patch(around.difference(seal.buffer(-2)).buffer(0), (5.0, 5.0), 9.0)[0])
    ring, _ = face.patch(seal.difference(lens.buffer(-2)).buffer(0), (4.0, 4.0), 2.5)
    kit.add("headlamp", "seal", ring)
    kit.add("headlamp", "seal", hem(ring, 8.0, 1.0))

    line = {k: np.poly1d(np.polyfit(q[:, 1], q[:, 0], 1)) for k in ("lampSplit", "lampAmber") for q in [face.seen(k)]}
    beyond = lambda k, side, gap: poly([[line[k](z) + side * g, z] for z, g in ((200, gap), (480, gap), (480, 900), (200, 900))])  # noqa: E731
    main = lens.intersection(beyond("lampSplit", -1, 1.5))
    corner = lens.intersection(beyond("lampSplit", 1, 1.5))
    amber = corner.intersection(beyond("lampAmber", 1, 0))
    corner = corner.intersection(beyond("lampAmber", -1, 0))
    for part, mat in ((main, "outerlens"), (corner, "outerlens"), (amber, "citrine")):
        kit.add("headlamp", mat, face.patch(part, (4.0, 4.0))[0])
    # Deep skirt of the glass, seen as a pale rim.
    rimmed, _ = face.patch(lens, (4.0, 4.0), 0.6)
    kit.add("headlamp", "alloy", hem(rimmed, 9.0, 0.6))

    # Three bowls behind the main glass, level ribs in the corner lamp. The innermost bowl is
    # the amber turn signal.
    bulbs = face.seen("lampReflector")
    bulbs = bulbs[np.argsort(bulbs[:, 0])]
    border = face.seen("lampTurn")[:, 0].mean()

    def deep(s, z):
        d = [np.full(len(s), 8.0)]
        for (at, up), reach, wideness in zip(bulbs, (34, 58, 62), (60, 95, 150)):
            d.append(reach - ((s - at) ** 2 + (z - up) ** 2) / wideness)
        # A soft maximum rounds the ridges between the bowls.
        d = 5 * np.log(np.exp(np.clip(np.array(d) / 5, -50, 50)).sum(0))
        return d + 0.7 * np.cos(2 * np.pi * s / 13) * smooth((d - 14) / 20)

    m, place = face.patch(main.buffer(-0.8), (2.2, 3.4), deep)
    carried = Mesh(np.c_[m.p, place], np.c_[m.n, 0 * place], m.t)
    # The amber insert lets light through, so it needs a bright back of its own, which runs on
    # a little behind the next bowl.
    bright = clip(carried, lambda p: border + 4 - p[:, 3])
    bowl, turn, bright = (Mesh(q.p[:, :3], q.n[:, :3], q.t) for q in (*by_side(carried, lambda p: p[:, 3] - border), bright))
    kit.add("headlamp", "chrome", bowl)
    kit.add("headlamp", "citrine", turn)
    kit.add("headlamp", "alloy", bright.moved(-1.5))
    kit.add("headlamp", "chrome", between(m, *_front_back(face, main.buffer(-0.8), (2.2, 3.4), deep)))
    # The corner lamp and the amber end are chambers of their own with walls up to the glass.
    ribs = lambda s, z: 14 + 1.5 * np.abs(np.sin(np.pi * z / 8.0))  # noqa: E731
    for part, step, back, mat in ((corner, (6.0, 1.4), ribs, "alloy"), (amber, (3.0, 3.0), lambda s, z: 11 + 0 * s, "chrome")):
        m, _ = face.patch(part.buffer(-0.8), step, back)
        kit.add("headlamp", mat, join([m, between(m, *_front_back(face, part.buffer(-0.8), step, back))]))
    # Dark floor of the narrow joints between the chambers.
    for k, wide in (("lampSplit", 2.4), ("lampAmber", 0.9)):
        strip = lens.intersection(beyond(k, 1, -wide)).intersection(beyond(k, -1, -wide))
        kit.add("headlamp", "liner", face.patch(strip, (1.0, 6.0), 7.5)[0])
    for (at, up), reach, size, mat in zip(bulbs, (30, 54, 58), (13, 10, 15), ("signal", "chrome", "chrome")):
        c, n = face.point(np.array([at]), np.array([up]))
        kit.add("headlamp", mat, tube(c[0] - n[0] * np.array([[reach], [18], [12], [10]]), [size, size, size * 0.7, 0.4], 22))
    return rest


def _front_back(face, polygon, step, deep):
    """The same patch at the glass and at the reflector, for the walls between them."""
    front, _ = face.patch(polygon, step, 2.0)
    back, _ = face.patch(polygon, step, deep)
    return front.p, back.p


# ---- rear -----------------------------------------------------------------------------


def lens_joint(past=0.0):
    """Joint between body and trunk lid through the lamp, from top to bottom. It is straight from behind."""
    top, foot = (mark(k)[0][[0, 2]] for k in ("gapTop", "gapLow"))
    way = (foot - top) / np.hypot(*(foot - top))
    return S.lift(np.linspace(top - way * past, foot + way * past, 12), "rear")


@lru_cache(None)
def whole_lens():
    """Outer edge of the lamp glass from the tip to the middle of the car, bevel included.

    The part on the rear quarter is the mean of three photos from the left, right and behind.
    """
    top, foot = (S.flat(mark(k)[0][None], "tail")[0] for k in ("gapTop", "gapLow"))
    outer = averaged("quarterLens", "tail", (top + foot) / 2 + [60, 0])
    if outer[0, 1] < outer[-1, 1]:
        outer = outer[::-1]
    high, low = (S.flat(S.traced(k), "tail") for k in ("deckLensTop", "deckLensLow"))
    high, low = high[high[:, 0] < top[0] - 12][::-1], low[low[:, 0] < foot[0] - 12]
    p = np.vstack([[[-60, high[0, 1]]], high, outer, low, [[-60, low[-1, 1]]]])
    return soft(poly(fair(p, corner=50, blur=6)), 10)


@lru_cache(None)
def crease():
    """Groove below the lamp, where the shelf on the bumper meets the lamp band, as (length around the tail, Z)."""
    s, z = np.arange(210.0, 641.0, 10.0), np.arange(366.0, 390.0, 0.5)
    q = np.stack(np.meshgrid(s, z, indexing="ij"), axis=-1)
    p = S.lift(q.reshape(-1, 2), "tail")
    deep = (inward(p) * p).sum(1).reshape(q.shape[:2])
    return np.c_[s, gaussian_filter1d(z[deep.argmax(1)], 3, mode="nearest")]


def panel_outline():
    """Opening for the whole lamp band. The dark gap around the glass is wider below it.

    From the plate to the corner of the car it reaches down to the groove. Short of it, a
    ragged strip of paint from the lamp side would stay on the bumper.
    """
    glass_ = whole_lens()
    s = np.arange(100.0, 741.0, 10.0)
    fade = smooth((s - 620) / 100)
    low = (1 - fade) * (np.interp(s, *crease().T) - 0.5) + fade * np.array([height(glass_, q)[0] - 10 for q in s])
    groove = poly(np.vstack([np.c_[s, low], [[s[-1], 450], [s[0], 450]]]))
    return soft(sh.union_all([groove, *(translate(glass_, 0, -d).buffer(4.0) for d in (0.0, 3.0, 6.0))]), 10)


def lens_outlines(opening):
    """One slanted joint between body and trunk lid parts the glass."""
    glass_ = whole_lens()
    middle = S.flat(lens_joint(40.0), "tail")
    middle = np.vstack([middle[0] + [0, 300], middle, middle[-1] - [0, 300]])
    outer, inner = (poly(np.vstack([middle + [3.8 * k, 0], (middle + [2000 * k, 0])[::-1]])) for k in (1, -1))
    return soft(glass_.intersection(outer), 5), soft(glass_.intersection(inner), 5)


# How far the tail lamp glass sits below the even surface, by distance from the centre plane.
# Five photos of both cars place the joint and the clear bars. The rest is drawn between them.
SUNK = PchipInterpolator([0, 100, 206, 286, 420, 560, 650, 720, 785, 1100], [6, 12, 16.5, 19.5, 16.5, 13, 8, 3.5, 1.5, 1.5])


@lru_cache(None)
def _facing():
    """Which way the lamp faces half way up, level with the ground, by length around the tail."""
    s = np.arange(0.0, 960.0, 10.0)
    n = S.normals(S.lift(np.c_[s, np.full(len(s), 490.0)], "tail")) * [1, 1, 0]
    return s, unit(gaussian_filter1d(unit(n), 2, axis=0, mode="nearest"))


def inward(p):
    """Level direction into the lamp for places on it.

    The body curves under along the lower edge of the lamp, more tightly than the glass is
    deep. Moved along the normals there, the glass would fold and end 12 mm too high.
    """
    s, n = _facing()
    at = S.flat(p, "tail")[:, 0]
    return -unit(np.stack([np.interp(at, s, q) for q in n.T], axis=1))


def sunk(m, extra=0.0):
    """Move part of the lamp inward by its depth and an extra amount."""
    return Mesh(m.p + inward(m.p) * (SUNK(np.abs(m.p[:, 0])) + extra)[:, None], m.n, m.t)


def pocket(kit, rest):
    """Recess for the plate, with a flat floor. Its depth is an estimate. No plate is modelled."""
    hole = S.region(half(plate_outline()), "rear", behind, 2.0)
    face, rest = split(rest, hole, 0)
    kit.wide.append((hole, 4.0, 14.0, (0, -1, 0)))
    if len(face.t):
        back = face.p.copy()
        back[:, 1] = 3744 + 0.06 * (back[:, 2] - 440)
        kit.add("platePocket", "gloss", oriented(Mesh(back, np.tile([0.0, 1.0, 0.0], (len(back), 1)), face.t)))
        kit.add("platePocket", "gloss", between(face, face.p, back))
    return rest


def tail(kit, rest):
    rest = pocket(kit, rest)
    opening = panel_outline()
    hole = S.region(opening, "tail", behind)
    piece, rest = split(rest, hole, 4.0)
    # The panels around the lamp roll in level too. Along the body's own normals, the bumper would
    # come up through the collar. Their cut edges lie 1.3 to 2 mm outside the outline.
    kit.wide.append((lambda p: hole(p) + 1.7, 1.5, 13.0, inward))
    quarter, deck = lens_outlines(opening)
    outer, surround = split(piece, S.region(quarter, "tail", behind, 2.0), 0)
    inner, surround = split(surround, S.region(deck, "tail", behind, 2.0), 0)
    lens = join([outer, inner])
    kit.add("taillamp", "gloss", sunk(surround, 1.5))
    # Black collar from the edge of the body down to the frame around the glass.
    kit.add("taillamp", "gloss", hem(piece.moved(-1.0), 26.0, 0.6, along=inward))
    kit.add("taillamp", "liner", channel(piece, 13.0, 0.6, along=inward))
    kit.add("taillamp", "candy", sunk(lens))
    kit.add("taillamp", "gloss", hem(sunk(lens), 14.0, 0.8, along=inward))
    # Even red reflector behind the glass.
    recess = S.region(half(plate_outline()), "rear", behind, 2.0)
    for polygon in (quarter, deck.intersection(sh.box(0, 0, 3000, 1000))):
        m = S.lattice(polygon.buffer(1.0), "tail", (9.0, 9.0), behind)
        _, m = split(m, recess, 0)
        if not len(m.t):
            continue
        kit.add("taillamp", "lampred", sunk(m, 7.5))
    # Five clear windows on each side of the plate for the reversing lights, 80 by 8.5 mm.
    ends = np.array([mark(k)[0] for k in ("barTopIn", "barTopOut", "barLowIn", "barLowOut")])
    low, high = ends[::2, 0].mean(), ends[1::2, 0].mean()
    for z in np.linspace(ends[:2, 2].mean(), ends[2:, 2].mean(), 5):
        bar = sh.box(low + 2, z - 2.25, high - 2, z + 2.25).buffer(2.0)
        kit.add("taillamp", "white", sunk(S.lattice(bar, "rear", (6.0, 2.0), behind), -0.4))
    return rest


def plate_outline():
    """Half outline of the plate recess as (X, Z). It runs down into the tray in the bumper."""
    p = S.traced("recess")
    top, side = p[:, 2].max(), np.abs(p[:, 0]).max()
    return np.array([[0, top], [side - 30, top], [side - 12, top - 4], [side - 3, top - 13], [side, top - 32], [side, 372], [side - 5, 360], [side - 14, 350], [0, 350]])


__all__ = ["Face", "glass", "head", "tail", "plate_outline", "panel_outline"]
