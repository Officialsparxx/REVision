"""Underside in vehicle mm. Styling surfaces only, with no structural or weld claim.

Trace the visible swages in the straight-on F87 MM6 photo and compare its
aft steps to the second, CC1 vehicle. No floor-cut template, jack points,
fastener datums, true stamped thickness or stock running clearances.
"""

import numpy as np

from vehicles.common.surface import smooth
from vehicles.gp97.assembly.craft import Piece, X, Y, Z

from . import shape
from .cabin import emit
from .floor import PAN, cargo_samples, carpet, half_width, layout
from .planar import homography, mapped

# BaT 14865, IMG 8832 620 x 413 crop, front upward, driver right.
# Four approximate limits of the rocker envelope. Station and edge choice
# are assumptions. The camera is below the floor, plates at other depths
# will move relative to the beads. Preserve the raw pixel observations.
CORNERS = np.array([[46, 12], [584, 12], [537, 312], [85, 312]])
SWAGES = (
    [(170, 185), (172, 228), (174, 269), (184, 279), (197, 281), (204, 274), (204, 239), (204, 186)],
    [(211, 185), (210, 272), (222, 281), (232, 281), (242, 272), (241, 237)],
    [(392, 230), (392, 271), (404, 282), (414, 282), (421, 273), (429, 156), (430, 111)],
    [(443, 70), (438, 146), (430, 272), (436, 278), (451, 276), (459, 265), (469, 156), (471, 98)],
)
PLUGS = np.array([[211, 292], [421, 293]])


def piece(label):
    return Piece(label, "underbody", "F87 styling estimate", (0, 0, 0), ("vehicles/fbody/chassis.json",))


def registration():
    y = np.array([PAN["panA"], PAN["panB"]])
    x = shape.boundaries(y)[0][:, 0]
    frame = np.array([[-x[0], y[0]], [x[0], y[0]], [x[1], y[1]], [-x[1], y[1]]])
    return homography(CORNERS, frame), frame


def crease(x, y, points, half):
    """Rounded trough around a traced polyline, without cut-through geometry."""
    best = np.full(x.shape, (4 * half)**2)
    for a, b in zip(points[:-1], points[1:], strict=True):
        d = b - a
        u, v = x - a[0], y - a[1]
        w = np.clip((u * d[0] + v * d[1]) / (d @ d), 0, 1)
        best = np.minimum(best, (u - w * d[0])**2 + (v - w * d[1])**2)
    return np.exp(-best / half**2)


def features(x, y, registration):
    """Shallow U channels and the small circular seats visible on the pan."""
    cuts = [crease(x, y, mapped(registration, path), 11.5) for path in SWAGES]
    depth = 7 * np.maximum.reduce(cuts)
    for cx, cy in mapped(registration, PLUGS):
        r = np.hypot(x - cx, y - cy)
        depth += 6.5 * np.exp(-((r - 54) / 12)**2) - 4.2 * smooth((50 - r) / 16)
    return depth


def metal_height(x, y):
    """The tunnel and the heel levels follow the same upper master as the carpet."""
    z = carpet(x, y)[..., 2] - PAN["floorDepth"]
    # On the underside round out the square shoulders of the trim tunnel.
    ax = abs(x)
    cove = smooth((ax - 45) / 75) * smooth((208 - ax) / 88)
    # The sheet splits from the carpet near the upturned sides and below
    # the two rear seat pans. Do not turn these allowances into a gauge.
    return z + 17 * cove - 55 * smooth((ax - 604) / 142) - 12 * smooth((y - 1855) / 151)


def pans(matrix):
    """Floor in transverse rows with local pressings fading out at the perimeter."""
    part = piece("Passenger floor and tunnel")
    y = np.linspace(256, 2260, 455)[:, None]
    x, y = np.broadcast_arrays(half_width(y) * np.linspace(-1, 1, 401), y)
    press = features(x, y, matrix)
    z = metal_height(x, y) + press
    q = np.stack((x, y, z), axis=-1)
    part.patch("primer", q, -Z, label="Footwells and tunnel")
    # Circular faces only. Model intact covers without speculating about
    # the hole below or selecting a production seal from appearance alone.
    for cx, cy in mapped(matrix, PLUGS):
        angle = np.arange(72) * 2 * np.pi / 72
        profile = [(19.5, 0.6), (19.1, -0.9), (17.4, -1.85), (15, -2.1), (13.5, -1.1), (2, -1.4)]
        rings = []
        for radius, dz in profile:
            xp, yp = cx + radius * np.cos(angle), cy + radius * np.sin(angle)
            zp = metal_height(xp, yp) + features(xp, yp, matrix)
            rings.append(np.c_[xp, yp, zp + dz])
        part.patch("seal", rings, -Z, ring=True, label="Circular cover lip")
        part.fan("seal", rings[-1], True, "Circular cover center", 213)
    return emit(part, "lowerPan"), q


def sill_returns(floor):
    """Meet the lower edge of the actual side surface and turn the narrow seam down."""
    part = piece("Rocker margins")
    mask = (floor[:, 0, 1] > 451) & (floor[:, 0, 1] < 2098)
    for sign, column in ((1, -1), (-1, 0)):
        start = floor[mask, column]
        y = start[:, 1]
        end = shape.boundaries(y)[0] * [sign, 1, 1]
        # The narrow turned edge is independent of the wide outer return.
        depth = np.abs(end[:, 0] - start[:, 0])
        if np.any(depth < 49):
            raise ValueError("Rocker return folded inside the floor")
        edge = end - sign * (depth * 0.57)[:, None] * X
        edge[:, 2] += 8
        part.patch("primer", [start, start + 8 * sign * X - 5 * Z, edge - 7 * sign * X, edge],
                   -Z, label="Inner sill transition")
        part.patch("overspray", [edge, edge + 6 * sign * X + 4 * Z, end - 14 * sign * X + 1.6 * Z, end],
                   -Z, label="Outer rocker underside")
        depth = 15 * smooth((y - 451) / 123) * smooth((2098 - y) / 98) + 2.5
        part.patch("overspray", [edge, edge - depth[:, None] * Z, edge - depth[:, None] * Z + 1.4 * sign * X,
                                  edge + 1.4 * sign * X], flip=(sign < 0), label="Downturned edge")
    return emit(part, "lowerSills")


def brace(matrix):
    """Visible stamped face. Estimate the lips, recess and depth without mounting hardware."""
    part = piece("Tunnel reinforcement comparison")
    u = np.linspace(-1, 1, 179)[None, :]
    v = np.linspace(-1, 1, 49)[:, None]
    px = 310 + 84 * u + np.zeros_like(v)
    py = 203 + 16 * v - 2.5 * u
    x, y = np.moveaxis(mapped(matrix, np.stack((px, py), axis=-1)), -1, 0)
    ends = smooth((abs(u) - 0.69) / 0.19)
    press = smooth((0.89 - abs(v)) / 0.20) * (1 - ends)
    recess = smooth((0.145 - abs(u + 0.32)) / 0.054) * smooth((0.41 - abs(v)) / 0.17)
    pad = np.linspace(metal_height(x[:, 0], y[:, 0]), metal_height(x[:, -1], y[:, -1]), x.shape[1]).T
    z = pad - 15 - 17 * (1 - ends) + 7.5 * press + 3.6 * recess
    face = np.stack((x, y, z), axis=-1)
    part.patch("trim", face, -Z, label="Stamped tunnel brace face")
    for side, direction in ((-1, Y), (0, -Y)):
        line = face[side]
        height = (11 + 14 * (1 - ends.T)) * Z
        part.patch("trim", [line, line + direction + 1.5 * Z, line + direction + height],
                   direction, label="Tunnel brace return")
    for col in (0, -1):
        p = face[:, col]
        part.patch("trim", [p, p + 13 * Z], X if col else -X, label="Tunnel brace end")
    return emit(part, "tunnelBrace")


def load_well(last):
    """Form a second surface below the cargo trim. Move the near and far bends apart."""
    part = piece("Storage compartment")
    _, level, back = layout()
    shelf = cargo_samples()
    q = shelf.copy()
    x, y, z = np.moveaxis(shelf, 2, 0)
    drop = smooth((level - z) / 100)
    q[..., 0] *= 1 + 0.025 * drop
    # Spread in station before the fast vertical drop. Tying the lateral
    # walls' longitudinal offset to height would double them back at the bend.
    q[..., 1] += (2 * smooth((y - back + 270) / 123) - 1) * 18 * smooth((y - back + 638) / 153)
    q[..., 2] -= 21 + 8 * drop
    if not (np.diff(q[..., 1], axis=0) > 0).all():
        raise ValueError("Load well folded at one of its returns")
    # Interpolate the shared stations, never a second fitted load height.
    u = np.linspace(0, 1, len(last))
    start = np.stack([np.interp(u, np.linspace(0, 1, len(axis)), axis) for axis in q[0].T], axis=-1)
    t = np.linspace(0, 1, 25)[:, None, None]
    ramp = last + (start - last) * t
    ramp[..., 2] = last[:, 2] + (start[:, 2] - last[:, 2]) * smooth(t[..., 0])
    part.patch("primer", ramp, -Z, label="Rise to load floor")
    part.patch("primer", q, -Z, label="Lower load floor")
    for side, sign in ((0, -1), (-1, 1)):
        edge = q[41:-1, side]
        upper = np.c_[edge[:, 0] + 2 * sign, edge[:, 1], np.full(len(edge), level + 15)]
        wall = np.linspace(edge, upper, 24)
        part.patch("primer", wall, sign * X, label="Outer well wall")
    return emit(part, "rearPan")


def build():
    matrix, _ = registration()
    main, floor = pans(matrix)
    return {**main, **sill_returns(floor), **brace(matrix), **load_well(floor[-1])}
