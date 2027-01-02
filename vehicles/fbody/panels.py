"""Small parts on the Camaro perimeter. All offsets are styling estimates, in mm."""

import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline

from vehicles.common.kit import ring_points, triangulate
from vehicles.common.mesh import Mesh, channel, grid, hem, join, shaded, unit

from . import shape


def paired(half, left=None, right=None):
    """Reflect only the shared pieces. Side-specific inserts can replace a named panel."""
    result = {}
    for side, overrides in (("L", left or {}), ("R", right or {})):
        for name, mesh in (half | overrides).items():
            result[side + "." + name] = mesh if side == "L" else mesh.mirrored()
    return result


def rect(s, z, w, h, r):
    """Rounded rectangle in the unrolled panel coordinates, by center and full size."""
    x, y = w / 2 - r, h / 2 - r
    if not (x > 0 and y > 0 and r > 0):
        raise ValueError("Corner radius does not fit")
    return sh.box(s - x, z - y, s + x, z + y).buffer(r, quad_segs=15)


def outline(points, spacing=2.0):
    """Periodic cubic through distinct landmarks. Chord length limits corner overshoot."""
    p = np.array([*points, points[0]], float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    curve = CubicSpline(t, p, bc_type="periodic")
    path = sh.Polygon(curve(np.linspace(0, t[-1], int(t[-1] / spacing) + 1, endpoint=False)))
    if not path.is_valid:
        raise ValueError("The panel outline crosses itself")
    return path


def boundary(start, end, step=3.0):
    """Stations of a shared edge. The canopy and painted surfaces reuse each point."""
    def interval(a, b):
        return np.linspace(a, b, int(np.ceil(abs(a - b) / step)) + 1)

    glass = shape.glass()[-1][:, 1]
    if start == shape.FENDER and end == shape.QUARTER:
        return np.r_[interval(start, glass[0])[:-1], glass, interval(glass[-1], end)[1:]]
    return interval(start, end)


def panel_area(s):
    bottom, _, edge = shape.heights(s)
    # Include support points on the vertical cuts shared by adjacent sections.
    right = np.c_[np.full(239, s[-1]), np.linspace(bottom[-1], edge[-1], 241)[1:-1]]
    left = np.c_[np.full(239, s[0]), np.linspace(edge[0], bottom[0], 241)[1:-1]]
    return sh.Polygon(np.vstack([np.c_[s, bottom], right, np.c_[s, edge][::-1], left]))


def face(region, offset=0.0, step=4.0, axis=None):
    """Trace the real boundaries first, then sample the panel between them.

    Offset is signed along the outer normal. Varying offsets get new normals.
    No imported mesh, hidden level of detail or exploded pose is involved.
    """
    if region.is_empty or not region.is_valid or region.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("A trim face requires valid polygonal outlines")
    uv, cells = triangulate(region, step)
    # The shared sampler keeps a small margin. Exclude triangles in curved openings.
    centers = uv[cells].mean(axis=1)
    cells = cells[sh.contains_xy(region, *centers.T)]
    s, z = uv.T
    n = shape.normal(s, z)
    height = offset(s, z) if callable(offset) else offset
    axis = n if axis is None else np.asarray(axis)
    xyz = shape.skin(s, z) + np.asarray(height)[..., None] * axis
    mesh = Mesh(xyz, n, cells).compact()
    return shaded(mesh) if callable(offset) else mesh


def painted(region, name, keep=None, step=4.0, offset=0.0, radius=1.4):
    """Cut outer sheet with rolled edge and a dark recess beneath seams."""
    mesh = face(region, offset, step)
    edge = hem(mesh, depth=10, radius=radius, keep=keep, turns=5)
    back = channel(mesh, depth=10, radius=radius, keep=keep)
    result = {name + ".paint": join([mesh, edge])}
    if len(back.t):
        result[name + ".liner"] = back
    return result


def surround(region, profile, pitch=2.0):
    """Sweep (inset, rise) across a perimeter, ordered from outside inward.

    Derive the inward direction from each tangent and the painted surface.
    This avoids a twist where the outline becomes vertical.
    """
    if not region.is_valid or region.geom_type != "Polygon":
        raise ValueError("Invalid surround")
    poly = sh.orient_polygons(region)
    edge = ring_points(poly, max(64, int(np.ceil(poly.exterior.length / pitch))))
    tangent = unit(np.roll(edge, -1, axis=0) - np.roll(edge, 1, axis=0))
    inside = np.c_[-tangent[:, 1], tangent[:, 0]]
    rows = []
    for inset, rise in profile:
        s, z = (edge + inset * inside).T
        rows.append(shape.wrap(s, z, rise(s, z) if callable(rise) else rise))
    return grid(rows, closed=True, flip=True)


def brightwork(region, name, material, base=0.0, raise_by=2.0, step=1.5):
    """Top and narrow wall of a raised trim part."""
    part = face(region, base + raise_by, step)
    wall = surround(region, [(0, base), (0, base + raise_by)], pitch=step)
    edges = [surround(sh.Polygon(r), [(0, base + raise_by), (0, base)], pitch=step)
             for r in region.interiors]
    return {name + "." + material: join([part, wall, *edges])}


def line(s, z, rise, width, depth, count=16):
    """Elliptical molding section along an open path of unrolled coordinates."""
    p = shape.wrap(s, z, rise)
    along = unit(np.gradient(p, axis=0))
    across = unit(np.cross(shape.normal(s, z), along))
    outward = unit(np.cross(along, across))
    angle = np.arange(count) * 2 * np.pi / count
    a = np.broadcast_to(width, len(p))[:, None] * np.cos(angle)
    b = np.broadcast_to(depth, len(p))[:, None] * np.sin(angle)
    return grid(p[:, None, :] + a[..., None] * across[:, None, :] + b[..., None] * outward[:, None, :],
                closed=True, flip=True)
