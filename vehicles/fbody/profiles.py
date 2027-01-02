"""Planar wheel-end sections in millimetres. X outboard, +Y right and +Z up.

The same constrained triangulation handles open pad slots, inner holes
and the notches on the center cap. Keep the edges at their true vertices.
"""

import numpy as np
import shapely as sh

from vehicles.common.mesh import Mesh, grid, join


def flat(footprint, x):
    """Triangulate a plane with outward (+X) winding, including holes."""
    if footprint.is_empty or not footprint.is_valid:
        raise ValueError("Need a nonempty, valid wheel-end profile")
    faces = sh.orient_polygons(sh.constrained_delaunay_triangles(footprint))
    q = sh.get_coordinates(faces).reshape(-1, 4, 2)[:, :3]
    yz, t = np.unique(q.reshape(-1, 2), axis=0, return_inverse=True)
    p = np.c_[np.full(len(yz), x), yz]
    return Mesh(p, np.broadcast_to(np.array([1., 0., 0.]), p.shape), t.reshape(-1, 3))


def slab(footprint, start, end):
    """Extrude one plane with unsmoothed boundaries at the two flat faces."""
    low, high = sorted((start, end))
    if low == high:
        raise ValueError("Zero profile depth")
    faces = [flat(footprint, low).flipped(), flat(footprint, high)]
    for polygon in sh.get_parts(sh.orient_polygons(footprint)):
        for loop in (polygon.exterior, *polygon.interiors):
            yz = sh.get_coordinates(loop)[:-1]
            sides = [np.c_[np.full(len(yz), x), yz] for x in (low, high)]
            faces.append(grid(sides, flip=True, closed=True))
    return join(faces)


def rounded(footprint, r):
    """Round sharp corners for appearance. Critical dimensions belong upstream."""
    contour = footprint.buffer(-r, quad_segs=12).buffer(r, quad_segs=12)
    if contour.geom_type != "Polygon" or contour.is_empty:
        raise ValueError("Radius breaks apart the section")
    return contour.simplify(0.0005)


def centered(points, radius):
    """Mirror a right-hand contour from the top center toward the bottom."""
    other = [(-y, z) for y, z in reversed(points) if y > 0]
    shape = sh.Polygon([*points, *other])
    if not shape.is_valid:
        raise ValueError("Invalid bilateral contour")
    return rounded(shape, radius) if radius else shape


def move(mesh, x=0, y=0, z=0):
    return Mesh(mesh.p + [x, y, z], mesh.n, mesh.t)
