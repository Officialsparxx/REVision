"""Isolated 1997 front bucket trim study in the original cabin frame, mm.

This revision starts from the existing seat and 16-point webbing sections.
Only the visible mouldings and upholstery are represented. The guides are
shaped around the illustrative ribbon. No restraint dimensions or anchor
positions are inferred from the clearances in this model.
"""

import numpy as np
import shapely as sh

from .details import embroidered, strip_line
from .surfaces import Face, Surface, rounded, unit


def _ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def inner_skirt(points):
    """Tuck the gathered apron inward on the console side of a front bucket.

    The previous gathering pushed the skirt through the console at mid-height.
    Use a broad smooth pull across the fabric rather than clipping it to the
    plastic. Keep the sewn edge, lower attachment edge and all existing quads.
    """
    if points.ndim != 2 or points.shape[1] != 3 or len(points) % 18:
        raise ValueError("Expected front cushion apron rings with 18 stations")
    shell = np.asarray(points, dtype=float).reshape(-1, 18, 3).copy()
    x, y, z = np.moveaxis(shell, -1, 0)
    side = np.sign(x.mean())
    if np.any(side * x <= 0):
        raise ValueError("Expected a single front seat")
    fade = _ease((146.0 - side * x) / 55.0)
    fade *= _ease((y + 299.0) / 96.0) * _ease((131.0 - y) / 94.0)
    fade *= _ease((z - 305.0) / 44.0) * _ease((443.0 - z) / 43.0)
    station = np.arange(18)
    fade *= _ease(station / 3.7) * _ease((17 - station) / 3.7)
    x += side * 9.8 * fade
    return shell.reshape(-1, 3)


def _frame(webbing, height):
    """Right-handed frame with width along the actual belt, depth along travel."""
    rings = np.asarray(webbing, dtype=float).reshape(-1, 16, 3)
    centres = rings.mean(axis=1)
    if len(rings) < 3 or centres[0, 2] <= centres[-1, 2]:
        raise ValueError("Expected upper-to-lower belt stations")
    i = np.argmin(abs(centres[:, 2] - height))
    if not 0 < i < len(rings) - 1:
        raise ValueError("Guide height outside webbing stations")
    normal = unit(centres[i - 1] - centres[i + 1])
    across = rings[i, 0] - rings[i, 8]
    across = unit(across - normal * np.dot(across, normal))
    if across[0] * centres[i, 0] < 0:
        across *= -1
    return Face(centres[i], across, np.cross(normal, across), normal)


def _lip(frame, name, finish, outer, inner, half_depth, radius):
    """Rounded outer and inner returns of a pierced moulding."""
    def profile(dims, inset):
        w, h, r = dims
        return rounded(0, 0, w - 2 * inset, h - 2 * inset, r - inset, 14)

    theta = np.linspace(0, np.pi / 2, 9)
    bottom = [(-half_depth + radius * (1 - np.cos(t)), radius * (1 - np.sin(t))) for t in theta]
    sections = bottom + [(-h, inset) for h, inset in reversed(bottom)]
    frame.loft(name, finish, [(h, profile(outer, cut)) for h, cut in sections])
    frame.loft(name, finish, [(h, profile(inner, -cut)) for h, cut in sections], reverse=True)
    for sign in (-1, 1):
        frame.flat(
            name,
            finish,
            profile(outer, radius),
            sign * half_depth,
            [profile(inner, -radius)],
            reverse=sign < 0,
        )


def shoulder_loop(webbing):
    """Wrap the observed shoulder trim around the inclined 47 mm belt."""
    p = _frame(webbing, 1012.0).offset(-7.4, 3.6, 0)
    _lip(p, "Shoulder guide", "pillar", (92.8, 40.8, 17.4), (71.8, 20.4, 8.4), 5.92, 4.12)
    p.key("Shoulder saddle", "pillar", 0, 24.0, 64.3, 21.5, 7.7, -18.4, 3.7, 2.67)
    p.key("Shoulder mounting pad", "leather", 0, 34.2, 57.4, 23.6, 7.2, -24.5, -8.9, 3.1)
    p.cap("Guide recess", "seam", 0, 24.5, 3.41, 3.54, 3.81, 0.09)
    # Visible dark centre only. The attachment beneath the saddle is unknown.
    p.cap("Guide detail", "plate", 0, 24.5, 2.49, 3.79, 3.97, 0.08)
    return p.surfaces


def _upper_return(webbing):
    """Recess the visible end of the ribbon inside an unmeasured pillar shroud."""
    p = _frame(webbing, 1261.6)
    # The existing web terminates here. Close the visible throat behind it.
    # Do not model a spool, bolt or structural hard point.
    stations = [
        (-11.6, 68.3, 27.7, 10.7),
        (-10.9, 70.5, 30.1, 11.2),
        (-8.8, 72.4, 32.7, 12.5),
        # The crest rolls under the inner roof trim above the return.
        (5.7, 74.1, 34.2, 13.8),
        (14.8, 73.5, 33.0, 14.3),
        (18.6, 71.6, 31.4, 14.0),
        (21.7, 67.5, 27.5, 13.4),
        (23.4, 58.5, 20.2, 10.0),
        (24.2, 47.1, 11.9, 5.8),
    ]
    outside = [(d, rounded(0, 0, w, h, r, 15)) for d, w, h, r in stations]
    slot = rounded(0, 0, 56.4, 17.5, 7.1, 15)
    base = rounded(0, 0, 59.0, 21.0, 9.2, 15)
    p.loft("Upper return cover", "pillar", outside)
    p.flat("Upper return cover", "pillar", outside[-1][1], outside[-1][0])
    p.flat("Upper return cover", "pillar", outside[0][1], outside[0][0], [slot], reverse=True)
    p.loft(
        "Upper return lining",
        "blackout",
        [(-11.6, slot), (-9.0, rounded(0, 0, 54.2, 14.2, 6.0, 15)), (19.2, base)],
        reverse=True,
    )
    p.flat("Upper return lining", "blackout", base, 19.2, reverse=True)
    return p.surfaces


def _plate_frame():
    """Face the viewer outboard with positive local U pointing to the nose."""
    angle = np.radians(14.0)
    c, s = np.cos(angle), np.sin(angle)
    return Face(
        np.array([673.0, 126.0, 440.0]),
        np.array([0.0, -c, s]),
        np.array([0.0, -s, -c]),
        np.array([1.0, 0.0, 0.0]),
    )


def _plate():
    """Form the shoulders, two cloth slots and the empty tongue opening."""
    p = _plate_frame()
    body = sh.Polygon(rounded(-3.0, 0.0, 44.0, 45.8, [13.8, 12.8, 13.9, 13.4], 18))
    neck = sh.Polygon([(4, -22.6), (30.2, -10.3), (30.2, 10.3), (4, 22.6)])
    blade = sh.Polygon(rounded(37.5, 0, 36.8, 21.4, 3.95, 15))
    blank = sh.orient_polygons((body | neck | blade).buffer(1.3).buffer(-1.52))
    edge = np.asarray(blank.exterior.coords[:-1])
    # The folded end passes behind the bridge and out through the second opening.
    holes = [rounded(-3, v, 29.7, 9.6, 4.2, 15) for v in (-11.4, 11.4)]
    holes.append(rounded(42.52, 0.0, 15.9, 12.8, 1.73, 12))
    p.loft("Latch plate", "chrome", [(-1.12, edge), (1.12, edge)])
    for opening in holes:
        p.loft("Rolled slot", "chrome", [(-1.12, opening), (1.12, opening)], reverse=True)
    for sign in (-1, 1):
        p.flat("Latch plate", "chrome", edge, sign * 1.12, holes, reverse=sign < 0)
    p.key("Stamping ridge", "chrome", 19.4, 0.0, 2.87, 26.3, 1.4, 1.0, 2.45, 0.66)
    p.key("Folded web bridge", "alloy", -3.0, 0.0, 29.7, 10.86, 5.4, 1.08, 2.02, 0.42)
    return p.surfaces


def _boot():
    """Taper the sill cover around a dark, open return for the lower strap."""
    p = Face(
        np.array([677.0, 126.0, 0.0]),
        np.array([0.0, -1.0, 0.0]),
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
    )
    stations = [
        (290, -13, 1.8, 98, 32.8, 13.6),
        (294, -13, 1.8, 99, 33.6, 14.1),
        (317, -10, 1.1, 94, 32.0, 14.2),
        (341, -5.5, 0.45, 84.0, 30.9, 14.6),
        (362, -2.8, 0.0, 74.8, 29.6, 13.9),
        (376, -1.0, 0.0, 68.4, 27.4, 12.5),
        (381, -0.4, 0.0, 65.4, 25.8, 11.9),
        (384.0, 0.0, 0.0, 62.7, 23.7, 10.8),
        (385.5, 0.0, 0.0, 60.3, 21.7, 9.7),
    ]
    shell = [(d, rounded(u, v, w, h, r, 15)) for d, u, v, w, h, r in stations]
    rim = rounded(0, 0, 56.2, 17.4, 7.3, 15)
    lip = rounded(0, 0, 53.0, 14.9, 5.5, 15)
    bottom = rounded(-4.1, -1.3, 59.4, 19.9, 6.2, 15)
    p.loft("Lower boot", "pillar", shell)
    p.flat("Lower boot", "pillar", shell[0][1], shell[0][0], reverse=True)
    p.flat("Lower boot", "pillar", shell[-1][1], shell[-1][0], [rim])
    p.loft("Boot return", "leather", [(385.5, rim), (383.5, lip)])
    p.loft("Boot throat", "blackout", [(383.5, lip), (347.0, bottom)])
    p.flat("Boot throat", "blackout", bottom, 347.0)
    return p.surfaces


def _row_norm(v):
    lengths = np.linalg.norm(v, axis=1, keepdims=True)
    if np.any(lengths < 1e-7):
        raise ValueError("Degenerate belt frame")
    return v / lengths


def _sweep(name, finish, grid):
    """Retain ring-major point order and outward quads around the fabric."""
    n = grid.shape[1]
    i = np.arange(grid.size // 3).reshape(-1, n)[:-1]
    j = np.roll(i, -1, axis=1)
    faces = np.stack((j, j + n, i + n, i), -1)
    return Surface(name, finish, grid.reshape(-1, 3), faces.reshape(-1, 4))


def _shoulder_path(webbing):
    """Move the guide area over the bolster while retaining the end stations."""
    rings = np.array(webbing, dtype=float, copy=True).reshape(-1, 16, 3)
    z = rings[:, :, 2].mean(axis=1)
    # The previous opening was suspended forward of the top of the bolster.
    # A common displacement at each station keeps the original ribbon section.
    weight = _ease((z - 687.0) / 309.0) * _ease((1234.0 - z) / 196.0)
    rings += weight[:, None, None] * np.array([29.0, 35.0, 0.0])
    return rings.reshape(-1, 3)


def _section_path(webbing):
    """Keep the original upper ribbon, then fold it through both plate slots."""
    rings = np.asarray(webbing, dtype=float).reshape(-1, 16, 3)
    centre = (rings[:, 0] + rings[:, 8]) * 0.5
    across = _row_norm(rings[:, 0] - rings[:, 8])
    p = _plate_frame()
    u, v, d = ((centre - p.origin) @ np.array([p.right, p.up, p.normal]).T).T
    if np.any(np.diff(v) <= 0) or v[0] > -500.0 or v[-1] < 58.0:
        raise ValueError("Unexpected front belt path")
    # Retain every original station. Extra sections resolve the two folds.
    samples = np.r_[np.linspace(-97, -24, 40), np.linspace(-23, 23, 117), np.linspace(24, 68, 30)]
    s = np.sort(np.r_[v, samples[np.min(abs(samples[:, None] - v), axis=1) > 0.12]])
    # New samples can share the upper interval without being original rings.
    # Lookup by station value so a fold boundary never consumes an extra row.
    original = v <= -97.0
    upper = np.searchsorted(s, v[original])
    side = np.column_stack([np.interp(s, v, a) for a in across.T])
    tuck = _ease((s + 97.0) / 76.0)
    out = _ease((s - 18.0) / 32.0)
    u = np.interp(s, v, u) * (1 - tuck) + tuck * (-3.0 - out * (s * 0.25 - 3.0))
    # Leave the belt and its existing datum above the lower bolster in place.
    d = np.interp(s, v, d) + 13.6 * _ease((s + 210) / 151)
    fold = _ease((abs(s) - 5.25) / 12.3)
    d = d * (1 - tuck) + tuck * (-5.93 + 12.48 * fold - 2.85 * out)
    path = p.at(u, s, d)
    w = _row_norm(side * (1 - tuck[:, None]) + p.right * tuck[:, None])
    tangent = _row_norm(np.gradient(path, s, axis=0))
    deep = _row_norm(np.cross(tangent, w))
    width = 20.8 + (47.0 - 20.8) * np.where(s < 0, _ease((-s - 17.0) / 48.0), _ease((s - 17.0) / 31.0))
    a = np.arange(16) * (np.pi / 8.0)
    xy = np.column_stack((np.cos(a), np.sin(a)))
    xy[abs(xy) < 1e-10] = 0
    h, t = (np.sign(xy) * abs(xy) ** 0.32).T
    ribbon = path[:, None, :] + (0.5 * width[:, None] * h)[..., None] * w[:, None, :]
    relief = 0.73 * t + 1.23 * (1 - h**2)
    ribbon += deep[:, None, :] * relief[None, :, None]
    ribbon[upper] = rings[original] + (path[upper] - centre[original])[:, None]
    return ribbon, path, w, deep, width, s


def _ribbon(webbing):
    ribbon, path, w, deep, width, s = _section_path(webbing)
    yield _sweep("Front webbing", "belt", ribbon)
    angle = np.arange(8) * (np.pi / 4.0)
    roll = w[:, None] * np.cos(angle)[None, :, None] + deep[:, None] * np.sin(angle)[None, :, None]
    for sign in (-1, 1):
        edge = path + sign * (width * 0.5 - 2.3)[:, None] * w - 0.83 * deep
        yield _sweep("Woven edge", "welt", edge[:, None] + 0.46 * roll)
    # Visible reinforcing stitches on the folded-over portion of the ribbon.
    # Their spacing and the concealed stitching pattern are illustrative.
    for centre, count in [(-262.0, 5), (-111.0, 5), (44.8, 5)]:
        for j in range(count):
            at = centre + 2.12 * j
            k = np.searchsorted(s, at)
            weight = (at - s[k - 1]) / (s[k] - s[k - 1])
            line = (1.0 - weight) * ribbon[k - 1] + weight * ribbon[k]
            front = line[9:16]
            yield embroidered(front, -deep[k], pitch=3.4, diameter=0.49, name="Webbing stitches")


def front_belt(webbing):
    """Replace visible front belt, guide, plate and boot for one side only."""
    side = int(np.sign(webbing[:, 0].mean()))
    if not side or np.any(webbing[:, 0] * side <= 0):
        raise ValueError("Expected a single front belt")
    reflection = np.array([side, 1, 1])
    reference = _shoulder_path(webbing * reflection)
    parts = [*_ribbon(reference), *shoulder_loop(reference), *_plate(), *_boot(), *_upper_return(reference)]
    for part in parts:
        if side < 0:
            part.points *= reflection
            part.faces = part.faces[:, ::-1].copy()
        yield part


def apron(surface):
    """Keep the lockstitch on the revised cushion skirt."""
    points = inner_skirt(surface.points)
    grid = points.reshape(-1, 18, 3)
    outward = grid[:, 0] - grid[:, 0].mean(0)
    outward[:, 2] = 0
    yield Surface(surface.name, surface.finish, points, surface.faces)
    yield strip_line(grid, 3.13, outward, "Skirt lockstitch", True, 4.37, 0.9)


def replacements(group, surface):
    """Supersede a single reviewed patch, leaving unrelated equipment alone."""
    name = surface.name
    if group in ("bucketL", "bucketR"):
        if name == "Skirt lockstitch":
            return ()
        if "cushion apron" in name:
            return tuple(apron(surface))
    if group == "belts":
        if name in ("Latch plate", "Plate heel", "Belt slide"):
            return ()
        if name.startswith("Front belt • "):
            prefix, part, side = name.split(" • ")
            if side not in ("L", "R") or prefix != "Front belt":
                raise ValueError(f"Unexpected front belt name {name}")
            if part == "webbing":
                return tuple(front_belt(surface.points))
            if part in ("edging", "adjuster", "guide clip", "guide ring", "lower boot", "upper anchor"):
                return ()
            raise ValueError(f"Unreviewed front belt patch {name}")
    return (surface,)
