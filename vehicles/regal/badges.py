"""Emblem, script, lettering, rear window heater and the high-mounted stop lamp.

The 1997 1/2 study by another author introduced these details. Here their strokes and places
are read from photos of a real car. Thickness, relief and colours are estimates.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator
from shapely.affinity import scale, translate

from ..common import kit as K
from ..common.mesh import Mesh, grid, hem, outward, relief, tube
from ..common.surface import smooth
from .shape import SURFACE, mark

S = SURFACE


def behind(p):
    return p[:, 1] - 3150


def curve(points, step=1.5):
    """Even points on a smooth line through the readings."""
    p = np.asarray(points, dtype=float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    keep = np.r_[True, np.diff(d) > 1e-6]
    return PchipInterpolator(d[keep], p[keep])(np.linspace(0, d[-1], max(int(d[-1] / step), 4)))


def plate(polygon, origin, up, face, lift, thick=1.0, step=2.0):
    """Flat piece with thin edges. The outline runs across the car and along a second direction."""
    xy, t = K.triangulate(polygon, step)
    p = origin + np.c_[xy[:, 0], np.zeros((len(xy), 2))] + xy[:, 1:] * up + face * lift
    a, b, c = p[t[0]]
    t = t if np.cross(b - a, c - a) @ face > 0 else t[:, ::-1]
    return Mesh(p, np.tile(face, (len(p), 1)), t), thick


def add_plate(kit, name, mat, piece, copies):
    m, thick = piece
    kit.add(name, mat, m, copies)
    kit.add(name, mat, hem(m, thick, 0.2), copies)


# ---- emblem ---------------------------------------------------------------------------

# Outer radius of the ring, and the three shields as (left, right, top, point) in shares of it.
RING = 43.5
SHIELDS = ((-0.607, -0.220, 0.21, -0.71, "shieldRed"), (-0.200, 0.190, 0.36, -0.555, "shieldPlain"), (0.200, 0.610, 0.49, -0.41, "shieldBlue"))


def shield(left, right, top, foot):
    """Straight sides that close in a pointed arch."""
    t = np.linspace(0, 1, 15)
    half = (right - left) / 2 * (1 - t**2.3)
    z = top + (foot - top) * (0.32 + 0.68 * t)
    c = (left + right) / 2
    return sh.Polygon([(left, top), (right, top), *zip(c + half, z), *zip((c - half)[::-1], z[::-1])])


def shields(size):
    """Outline, coloured field and slanted bar of each shield, in millimetres."""
    for left, right, top, foot, colour in SHIELDS:
        whole = scale(shield(left, right, top, foot), size, size, origin=(0, 0))
        field = whole.buffer(-0.044 * size)
        c = (left + right) / 2 * size
        bar = sh.LineString([(c - 0.17 * size, (top - 0.03) * size), (c + 0.19 * size, (top - 0.60) * size)]).buffer(0.055 * size, cap_style="flat")
        yield whole, field, field.intersection(bar), colour


def crest(kit):
    """Round emblem on the grille, 11 mm behind the even front face and leaning back with it."""
    z = mark("emblem")[0][2]
    low, high = S.lift([(0, z - 25), (0, z + 25)], "front") * [0, 1, 1]
    up = (high - low) / np.linalg.norm(high - low)
    face = np.array([0, -up[2], up[1]])
    origin = (low + high) / 2 + [0, 11.0, 0]
    around = np.linspace(0, 2 * np.pi, 73)
    circle = lambda r, lift: origin + np.c_[r * np.sin(around), 0 * around, 0 * around] + (r * np.cos(around))[:, None] * up + face * lift  # noqa: E731
    body = grid(np.stack([circle(r, lift) for r, lift in ((RING, -16), (RING, -1.5), (0.80 * RING, -1.5), (0.77 * RING, 0.6), (0.75 * RING, 0.8), (0.02, 1.6))]))
    kit.add("crest", "gloss", outward(body, origin - 30 * face), K.BUILT)
    kit.add("crest", "chrome", tube(circle(0.975 * RING, -1.2), 1.5, 10, closed=True), K.BUILT)
    for whole, field, bar, colour in shields(RING):
        add_plate(kit, "crest", "chrome", plate(whole, origin, up, face, 2.4, 1.6), K.BUILT)
        add_plate(kit, "crest", colour, plate(field.difference(bar.buffer(0.2)), origin, up, face, 2.8, 0.4), K.BUILT)


def wheel_badge():
    """The same emblem, plain and raised, for the middle of a wheel cap. X points outboard."""
    flat = np.eye(3)[0]
    for whole, field, _, _ in shields(34.0):
        ring = whole.difference(field)
        xy, t = K.triangulate(ring, 1.6)
        # Seen from outside the left of the emblem points to the front of the car.
        m = Mesh(np.c_[np.full(len(xy), 67.4), xy[:, 0], xy[:, 1]], np.tile(flat, (len(xy), 1)), t)
        yield m
        yield hem(m, 1.4, 0.2)


# ---- script and lettering -------------------------------------------------------------


def script(kit):
    """Raised script on both front doors. The right one is read, the left one takes its strokes."""
    strokes = [S.traced(f"script{i}") for i in range(6)]
    every = np.vstack(strokes)
    middle = (every[:, 1].min() + every[:, 1].max()) / 2
    left = S.traced("scriptLeft")[0, 1]
    for p in strokes:
        for copies, y in ((K.MIRRORED, p[:, 1]), (K.BUILT, left + middle - p[:, 1])):
            c = curve(S.lift(np.c_[y, p[:, 2]], "side"))
            c = c + S.normals(c) * 0.9
            width = 1.75 * np.sqrt(np.clip(np.minimum(np.arange(len(c)) + 0.6, len(c) - np.arange(len(c)) - 0.4) / 2.5, 0.2, 1))
            kit.add("fenderScript", "chrome", tube(c, width, 10), copies)


def lamp_badge(kit, sunk):
    """The two letters on the right tail lamp: bright edge, black face."""
    for name in ("badgeG", "badgeS"):
        p = S.traced(name)[:, [0, 2]]
        line = sh.LineString(curve(p, 1.0))
        if name == "badgeG":
            line = sh.union_all([line, sh.LineString(S.traced("badgeBar")[:, [0, 2]])])
        for mat, wide, lift in (("chrome", 2.4, 2.2), ("gloss", 1.5, 2.6)):
            m = S.lattice(line.buffer(wide), "rear", (1.2, 1.2), behind)
            m = sunk(m, -lift)
            kit.add("GS", mat, m, K.MIRRORED)
            kit.add("GS", mat, hem(m, 2.4 if mat == "chrome" else 0.4, 0.2), K.MIRRORED)


def _box(a, b, c, d):
    return sh.box(a, c, b, d)


def letters():
    """Wide letters with short serifs, each in a box one unit wide and high."""
    foot, head = (0.0, 0.17), (0.83, 1.0)
    stem = lambda a, b: _box(a, b, 0, 1)  # noqa: E731
    bowl = lambda c, d, r: _box(0.25, 1.0 - r, c, d).union(sh.box(0.45, c, 1.0, d).buffer(-r).buffer(r))  # noqa: E731
    hole = lambda c, d: _box(0.36, 0.80, c, d)  # noqa: E731
    b = sh.union_all([_box(0, 0.6, *foot), _box(0, 0.6, *head), stem(0.12, 0.36), bowl(0.44, 1.0, 0.2), bowl(0.0, 0.56, 0.2)]).difference(sh.union_all([hole(0.62, 0.83), hole(0.17, 0.40)]))
    u = sh.union_all([_box(0, 0.42, *head), _box(0.60, 1.0, *head), _box(0.10, 0.32, 0.25, 1), _box(0.70, 0.90, 0, 1), sh.box(0.10, 0, 0.90, 0.9).buffer(-0.24).buffer(0.24).difference(sh.box(0.32, 0.17, 0.70, 1.0))])
    i = sh.union_all([_box(0, 1, *foot), _box(0, 1, *head), stem(0.30, 0.70)])
    ring = sh.box(0, 0, 1, 1).buffer(-0.35).buffer(0.35)
    c = ring.difference(sh.box(0.26, 0.17, 0.80, 0.83).buffer(-0.12).buffer(0.12)).difference(_box(0.74, 1.1, 0.36, 0.70))
    arm = lambda p, q, w: sh.LineString([p, q]).buffer(w, cap_style="flat")  # noqa: E731
    k = sh.union_all([_box(0, 0.42, *foot), _box(0, 0.42, *head), stem(0.10, 0.32), _box(0.56, 0.95, *head), arm((0.28, 0.40), (0.80, 0.90), 0.09), arm((0.44, 0.60), (0.88, 0.05), 0.11), _box(0.62, 1.0, *foot)]).intersection(sh.box(0, 0, 1, 1))
    return b, u, i, c, k


# Middle and width of the five letters across the car, read from straight behind, and their height.
WORD = ((142.0, 35.0), (68.6, 38.9), (0.0, 16.0), (-70.0, 30.0), (-143.0, 33.0))
TALL = 16.8


def sunk_word(mesh, side):
    """The maker's name, pressed 1.6 mm into the rear bumper. side is 1 for the left half, -1 for the mirrored right one."""
    z = S.traced("word")[0, 2]
    # Seen from behind the letters run from the left side of the car to the right.
    parts = [scale(translate(shape, -0.5, -0.5), -width * side, TALL, origin=(0, 0)) for shape, (_, width) in zip(letters(), WORD)]
    word = sh.union_all([translate(p, x * side, z) for p, (x, _) in zip(parts, WORD)])
    return relief(mesh, S.region(word, "rear", behind, 0.6), lambda d: -1.6 * smooth(d / 1.0), (0, 0.35, 0.7, 1.0))


# ---- rear window ----------------------------------------------------------------------


def heater(kit, glass, border):
    """Heating wires on the inside of the rear window, 29 mm apart along the glass, and two uprights."""
    clear = glass.buffer(-border - 14)
    a, b = clear.bounds[1], clear.bounds[3]
    y = np.linspace(a, b, 400)
    p = S.lift(np.c_[0 * y, y], "top")
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    rows = np.interp(np.arange(22.0, along[-1] - 10, 29.0), along, y)
    reach = lambda q: clear.intersection(sh.LineString([(0, q), (900, q)])).bounds[2]  # noqa: E731
    line = lambda c: tube(c - S.normals(c) * 2.4, 0.55, 5)  # noqa: E731
    for q in rows:
        x = np.linspace(0, reach(q), 60)
        kit.add("heater", "wire", line(S.lift(np.c_[x, np.full(60, q)], "top")))
    up = np.linspace(rows[1], rows[-3], 80)
    kit.add("heater", "wire", line(S.lift(np.c_[np.full(80, 180.0), up], "top")))


def stop_lamp(kit):
    """High-mounted stop lamp on the shelf, 206 mm wide, placed from two photos. Its housing is an estimate."""
    x, y, z = mark("stopLamp")[0] * [0, 1, 1]
    face = sh.box(-103, -9.5, 103, 9.5).buffer(-7).buffer(7)
    up, out = np.array([0, 0, 1.0]), np.array([0, 1.0, 0])
    add_plate(kit, "stopLamp", "lampred", plate(face, np.array([x, y, z]), up, out, 0, 6.0, 4.0), K.BUILT)
    q = K.ring_points(sh.box(-128, -21, 128, 17).buffer(-14).buffer(14), 120)
    rows = [np.c_[q[:, 0] * k, np.full(len(q), y - 1.0 - d), z + q[:, 1] * k] for k, d in ((0.80, 0), (0.97, 0), (1.0, 4), (1.04, 60), (1.06, 150))]
    kit.add("stopLamp", "trim", outward(grid(np.stack(rows), closed=True), np.array([0, y - 80, z])), K.BUILT)


__all__ = ["crest", "heater", "lamp_badge", "script", "stop_lamp", "sunk_word", "wheel_badge"]
