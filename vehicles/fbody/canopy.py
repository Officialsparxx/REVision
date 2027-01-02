"""Upper outer surfaces of the closed removable-roof coupe.

The elevation fixes the longitudinal sections. All transverse controls,
seam widths and beads are visual estimates. No inner skin or swept glass.
"""

import numpy as np
from scipy.interpolate import PchipInterpolator

from vehicles.common.mesh import Mesh, cut, grid, join, tube, unit
from vehicles.common.surface import smooth

from .design import D, curves, sample


def sections():
    """Match longitudinal stations from cowl to deck, with the crown leading at the cowl."""
    sketch = curves()
    # Explicit station breaks keep the front header, T-bar and broad rear sail separate.
    s = np.linspace(0, 4, 641)
    crown = sample(sketch["crown"], s)
    rail = sample(sketch["rail"], s)
    belt = sample(sketch["belt"], np.linspace(0, 2, 801))
    sill_z = PchipInterpolator(*belt.T)(rail[:, 0])
    if not np.all(rail[1:-1, 1] > sill_z[1:-1]):
        raise ValueError("The upper rail must stay above the sill")

    # Estimated curve in plan. Interpolate widths at the longitudinal breaks.
    stations = [0, 0.42, 1, 1.5, 2, 2.7, 3, 3.65, 4]
    root = D["roofHalfWidth"]
    span = PchipInterpolator(stations, [836, 739, 648, root, root, 653, 679, 790, 856])(s)
    base = PchipInterpolator([0, 1, 2, 3, 4], [836, 856, 864, 868, 856])(s)
    if np.any(span > base + 1e-8) or 2 * base.max() >= D["width"]:
        raise ValueError("Check glass widths against the body")

    # Half transverse section from the center to the junction with the side window.
    v = np.linspace(0, 1, 137)[None, :]
    x = span[:, None] * v
    y = crown[:, :1] + (rail[:, :1] - crown[:, :1]) * v**2
    # Behind the band, the hatch glass wraps onto the side without a bar.
    # At the roll, match the transverse slope after removing the component
    # along the rail. The outer portion of the crown takes the extra camber.
    camber = 0.72 * v**2 + 0.28 * v**6
    drop = crown[:, 1] - rail[:, 1]
    k = np.gradient(rail[:, 0])
    dy = 2 * (rail[:, 0] - crown[:, 0])
    dx = span - dy * np.gradient(span) / k
    slope = np.divide(sill_z - rail[:, 1], (base - span) * 1.23,
                      out=np.zeros_like(span), where=(base - span > 1e-6))
    slope[-1] = slope[-2]
    target = -(dx * slope + dy * np.gradient(rail[:, 1]) / k) / drop
    power = np.clip((target - 0.72) / 0.64, 2, 32)[:, None]
    wrap = 0.36 * v**2 + 0.64 * v**power
    blend = smooth((s[:, None] - 2.52) / 0.48)
    z = crown[:, 1:] - drop[:, None] * (camber + blend * (wrap - camber))
    top = np.stack([x, y, z], axis=-1)
    # Roll the frame into the side glass. All rows share their first point with the top.
    w = np.linspace(0, 1, 73)[None, :]
    sx = span[:, None] + (base - span)[:, None] * (w + 0.23 * w * (1 - w))
    sz = rail[:, 1:] + (sill_z[:, None] - rail[:, 1:]) * w
    side = np.stack([sx, np.broadcast_to(rail[:, :1], sx.shape), sz], axis=-1)
    side[:, 0] = top[:, -1]
    side[[0, -1]] = side[[0, -1], :1]
    return top, side


def _side(rows):
    """A single vertex at either tip of the window gives true triangle fans."""
    patch = grid(rows[1:-1], flip=True)
    cols = rows.shape[1]
    front, rear = len(patch.p), len(patch.p) + 1
    points = np.vstack([patch.p, rows[0, 0], rows[-1, 0]])
    normals = np.vstack([patch.n, patch.n[cols // 2], patch.n[-1 - cols // 2]])
    i = np.arange(cols - 1)
    j = i + len(patch.p) - cols
    first = np.c_[np.full_like(i, front), i + 1, i]
    last = np.c_[j, j + 1, np.full_like(j, rear)]
    return Mesh(points, normals, np.vstack([patch.t, first, last]))


def _split(patch, names):
    """Material changes share the very same evaluated edge vertices."""
    # common.mesh.grid concatenates the first triangles of every cell, then the seconds.
    labels = np.tile(names.ravel(), 2)
    if len(labels) != len(patch.t):
        raise ValueError("Unexpected common grid ordering")
    for key in np.unique(labels):
        yield key, Mesh(patch.p, patch.n, patch.t[labels == key]).compact()


def _divide(patch, start, slope):
    """Insert one sloping divider from the rail, with matching edges on both surfaces."""
    distance = patch.p[:, 1] - start[1] - slope * (start[2] - patch.p[:, 2])
    mesh, which = cut(patch, distance)
    return tuple(Mesh(mesh.p, mesh.n, mesh.t[which == sign]).compact() for sign in (-1, 1))


def _grid_lines(top):
    """Visible impression of the C49 grid. Count, spacing and trace width estimated."""
    trace = []
    for i in range(490, 606, 7):
        rail = top[i, :117].copy()
        rail[:, 2] -= 0.5
        trace.append(tube(rail, 0.36, n=10))
    trace.append(tube(top[487:606, 116] - [0, 0, 0.5], 0.9, n=14))
    return join(trace)


def build():
    top, side = sections()
    # Increasing s is aft. Increasing v points toward vehicle left.
    outer = grid(top, flip=True)
    if np.min(outer.n[:, 2]) <= 0:
        raise ValueError("Folded glazing section")
    # The two halves share a horizontal transverse tangent at X = 0.
    outer.n[::top.shape[1], 0] = 0
    outer.n[::top.shape[1]] /= np.linalg.norm(outer.n[::top.shape[1]], axis=1)[:, None]
    sides = _side(side)
    edge = outer.n.reshape(*top.shape)[:, -1]
    adjacent = sides.n[:-2].reshape(*side[1:-1].shape)[:, 0]
    common = unit(edge[480:-1] + adjacent[479:])
    edge[480:-1] = adjacent[479:] = common
    sides.n[-1] = edge[-1]
    zones = np.full((640, 136), "windshield.solar", dtype="U32")
    zones[:6] = "cowl.gloss"
    zones[148:163] = "header.gloss"
    zones[163:320] = "removable.solar"
    zones[163:320, :9] = "spine.gloss"
    zones[320:480] = "band.gloss"
    zones[480:] = "hatch.solar"
    zones[632:] = "hatchEdge.gloss"
    zones[:320, -3:] = "reveal.seal"
    zones[163:320, 9:14] = "innerRim.frit"
    zones[163:170, 14:-3] = "panelFront.frit"
    zones[314:320, 14:-3] = "panelRear.frit"
    zones[163:320, -10:-3] = "panelOutside.frit"
    zones[480:484] = "hatchRim.frit"
    half = dict(_split(outer, zones))

    # Draw the side panes from the same rail. The door seam slopes toward
    # the back at its base. Its neighbor is the black side of the roof band.
    half["door.solar"], aft = _divide(sides, top[320, -1], 0.51)
    half["sail.gloss"], half["wrap.solar"] = _divide(aft, top[480, -1], 1.34)

    half["drip.seal"] = tube(top[:321, -1], 6, n=18)
    half["belt.seal"] = tube(side[:, -1], 5, n=18)
    half["joint.seal"] = join([tube(top[i], 3.5, n=16) for i in (163, 320, 480)])
    half["center.seal"] = tube(top[163:321, 9], 3.5, n=16)
    half["grid.heater"] = _grid_lines(top)
    # Keep distinct left and right pieces. Reflection also reverses winding.
    return {
        label + "." + key: mesh if label == "L" else mesh.mirrored()
        for label in ("L", "R") for key, mesh in half.items()
    }
