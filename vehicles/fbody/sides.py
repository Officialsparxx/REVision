"""Outer doors, fender and rear quarter sections. No hidden structure or latch fit."""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from vehicles.common.mesh import join
from vehicles.common.surface import smooth

from . import badges, shape
from .arches import lower_opening, opening
from .panels import boundary, brightwork, face, line, paired, painted, panel_area, rect, surround

# Door gaps lean above the molding and curl inward at the sill. Y at each Z.
Z = [-180, -100, 0, 160, 240, 375, 470, 548, 610, 700]
LEAD = PchipInterpolator(Z, [700, 673, 643, 615, 611, 619, 648, 711, 788, 865])
TRAIL = PchipInterpolator(Z, [1966, 1998, 2030, 2076, 2084, 2080, 2063, 2039, 2009, 1960])
GAP = 6.5


def skins():
    s = boundary(shape.FENDER, shape.QUARTER)
    uncut = panel_area(s)
    for axle in ("front", "rear"):
        uncut = uncut.difference(opening(axle))
    z = np.linspace(-150, 750, 247)
    lead = np.c_[LEAD(z), z]
    trail = np.c_[TRAIL(z), z]
    front = sh.Polygon([[-1000, z[0]], *lead, [-1000, z[-1]]])
    door = sh.Polygon(np.vstack([lead, trail[::-1]]))
    back = sh.Polygon([[3400, z[0]], *trail, [3400, z[-1]]])
    return tuple(uncut.intersection(r.buffer(-GAP / 2)) for r in (front, door, back))


def _seam(p):
    """Only the actual door and rocker joints have returns here."""
    y, z = p[:, 1], p[:, 2]
    return (np.minimum(abs(y - LEAD(z)), abs(y - TRAIL(z))) < 4.5) | (
        (z < -65) & (y > 410) & (y < 2175)
    )


def handle(door):
    """Cut the handle recess in the door. Distinct paddle, cup and lock barrel face."""
    s, z = 1868, 464
    pad = rect(s, z, 167, 59, 13)
    lock = sh.Point(s + 104, z + 8).buffer(14, quad_segs=32)
    panel = door.difference(pad).difference(lock)
    parts = painted(panel, "door", keep=_seam)
    parts["pocket.seal"] = surround(pad, [(-0.4, 0.0), (1, -1.5), (3, -8.0), (5, -11)])
    parts["cup.gloss"] = face(pad.buffer(-3.5), -11.5, step=2)
    paddle = rect(s, z + 7.5, 158, 35, 8)

    def tilt(y, h):
        return 3.4 - 0.085 * (h - z)

    parts["paddle.paint"] = join([
        face(paddle, tilt, 1.6),
        surround(paddle, [(0, -8), (0, tilt)], pitch=1.5),
    ])
    parts["barrel.trim"] = join([surround(lock, [(0, 0), (1, 1.2), (3, 1.7)]), face(lock.buffer(-2.5), 1.55, 1)])
    parts.update(brightwork(sh.Point(s + 104, z + 8).buffer(9, quad_segs=24), "key", "chrome", 1.55, 1))
    parts.update(brightwork(rect(s + 104, z + 8, 3, 11, 1.2), "slot", "liner", 2.55, 0.25, 0.6))
    return parts


def strips():
    """Three paint-to-match protective moldings, with gaps at both door seams."""
    result = {}
    for name, a, b in [("fender", 397, 604), ("door", 619, 2077), ("quarter", 2092, 2200)]:
        y = np.linspace(a, b, int((b - a) / 2) + 2)
        _, crease, _ = shape.heights(y)
        taper = 0.28 + 0.72 * smooth(np.minimum(y - a, b - y) / 7)
        result[name + "Strip.paint"] = line(y, crease + 0.5, 1.2, 9.5 * taper, 4.8 * taper, 24)
        result[name + "StripBase.seal"] = line(y, crease - 7, 0.4, 3.0 * taper, 1.4 * taper, 12)
    return result


def quarter(panel, left):
    parts = {}
    if left:
        # The right side carries the antenna instead. Do not mirror the fuel door.
        center = 2992, 423
        outer = sh.Point(*center).buffer(82, quad_segs=90)
        panel = panel.difference(outer)
        parts["fuelGap.seal"] = join([
            surround(outer, [(0, 0), (0.8, -2.5), (1.5, -7.5), (9, -7.5)]),
            face(outer.buffer(-8.5), -7.5, step=4),
        ])
        parts.update(painted(outer.buffer(-5), "fuel", radius=1.1, step=2))
    parts.update(painted(panel, "quarter", keep=_seam))
    return parts


def build():
    front, door, rear = skins()
    common = {
        **painted(front, "fender", keep=_seam),
        **lower_opening("front"),
        **handle(door),
        **strips(),
        **lower_opening("rear"),
    }
    left = {**quarter(rear, True), **badges.lettering(503, 273, 1, 0.94)}
    right = {**quarter(rear, False), **badges.lettering(503, 273, -1, 0.94)}
    return paired(common, left, right)
