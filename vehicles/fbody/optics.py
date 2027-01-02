"""Reflector, lens and duct surfaces on the bumper sections.

Visual relief only. No photometry, beam alignment or assumed bulb mount.
"""

import numpy as np
import shapely as sh
from shapely import affinity

from vehicles.common.kit import ring_points
from vehicles.common.mesh import grid, join

from . import shape
from .panels import face

FRONT = np.array([0, -1, 0])
BACK = -FRONT


def translated(points, distance, direction):
    """Follow the face in S,Z but recess parts along one direction to avoid twisted walls."""
    return shape.skin(*np.moveaxis(points, -1, 0)) + np.asarray(distance)[..., None] * direction


def shrink(region, amount):
    p = region.centroid.coords[0]
    return affinity.scale(region, 1 - amount, 1 - amount, origin=p)


def return_wall(region, profile, axis, pitch=2.0):
    """Smooth transition from a cutout to its insert. Inset is fractional about the centroid."""
    polygon = sh.orient_polygons(region)
    edge = ring_points(polygon, max(80, int(np.ceil(polygon.length / pitch))))
    inward = np.array(polygon.centroid.coords[0]) - edge
    return grid([translated(edge + f * inward, rise, axis) for f, rise in profile], closed=True, flip=True)


def dome(region, level, crown, axis, pitch=2.0):
    """Thin outer lens with a controlled bulge and a continuous perimeter."""
    def height(s, z):
        uv = np.c_[s, z]
        clearance = sh.distance(sh.points(uv), region.boundary)
        # The center flattens out, and all edges meet the same level.
        t = np.minimum(clearance / max(1.0, clearance.max()), 1)
        return level + crown * t * (2 - t)

    return face(region, height, pitch, axis)


def mirror_bowl(s, z, rx, rz, axis=FRONT, tilt=0.0, facets=32, depth=39, setback=8):
    """Fluted paraboloid, bezel and small lamp center, in unrolled lens coordinates."""
    a = np.arange(facets * 5) * (2 * np.pi / (facets * 5))
    ray = np.c_[rx * np.cos(a), rz * np.sin(a) + tilt * np.cos(a)]
    uv = np.array([s, z])
    rings = []
    for t in np.linspace(1, 0.12, 31):
        rise = -setback - depth * (1 - t**2) + 1.25 * t * (np.cos(a * facets) - 1)
        rings.append(translated(uv + t * ray, rise, axis))
    bowl = grid(rings, closed=True, flip=True)
    trim = grid([translated(uv + t * ray, h - setback, axis)
                 for t, h in ((1.05, -3), (1.04, 0), (1.02, 0.75), (1, 0))], closed=True, flip=True)
    heights = [(0.12, 0), (0.119, 0.31), (0.107, 0.42), (0.081, 0.49), (0.038, 0.52), (0.002, 0.53)]
    bulb = grid([translated(uv + t * ray, -setback - depth * (1 - h), axis)
                 for t, h in heights], closed=True, flip=True)
    return join([bowl, trim]), bulb


def prismatic(region, level, pitch, height, axis, cross_pitch=None):
    """Ribs or rectangular prism cells clipped to one field below the separate cover."""
    start, bottom = region.bounds[:2]

    def relief(s, z):
        ridges = np.cos((s - start) * 2 * np.pi / pitch)
        if cross_pitch:
            ribs = np.cos((z - bottom) * 2 * np.pi / cross_pitch)
            ridges = 0.58 * ridges + 0.34 * ribs + 0.08 * ridges * ribs
        return level + height * ridges

    return face(region, relief, step=min(1.6, pitch / 5, (cross_pitch or pitch) / 5), axis=axis)
