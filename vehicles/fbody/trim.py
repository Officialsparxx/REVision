"""Shared styling tools for the two F4 doors and aft quarter trim.

Use only non-mating, visible inserts in this module. XY here means longitudinal
station and height. X in the vehicle frame is positive to the driver's side.
"""

import numpy as np
import shapely as sh

from cabin.riviera97.surfaces import circle
from vehicles.common.kit import ring_points, triangulate
from vehicles.gp97.assembly.craft import Y, Z, face_at


def relief(part, shape, label, finish, x, depth, radius=4, pitch=4):
    """Dense applique following a lateral surface function. Turn the lip away from the cabin."""
    inset = shape.buffer(-radius, quad_segs=8)
    if not inset.is_valid or inset.geom_type != "Polygon" or inset.is_empty or inset.interiors:
        raise ValueError(f"Check perimeter of {label}")
    points, triangles = triangulate(inset, pitch)
    y, z = points.T
    part.put(finish, np.c_[x(y, z), points], triangles[:, ::-1], label)
    # Offset one common sampled edge in its local normal direction. The
    # surface and its exact roll share the same inner perimeter stations.
    border = sh.orient_polygons(sh.segmentize(inset, pitch))
    path = sh.get_coordinates(border.exterior)[:-1]
    path = np.round(path, 6)
    side = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)
    normal = np.c_[side[:, 1], -side[:, 0]] / np.linalg.norm(side, axis=1)[:, None]
    rings = []
    for d, offset in [(0, 0), (0.07, 0.38), (0.29, 0.71), (0.62, 0.92), (1, 1)]:
        p = path + radius * offset * normal
        rings.append(np.c_[x(*p.T) + d * radius, p])
    if depth > radius:
        rings.append(np.c_[x(*p.T) + depth, p])
    part.patch(finish, rings, ring=True, label=label + " return")
    return rings


def speaker(part, label, outline, x, pitch=5.3, support=None):
    """Staggered perforations in a shaped grille. Nothing behind it implies a bolt pattern."""
    path = sh.orient_polygons(outline)
    a, b, c, d = path.bounds
    shell = ring_points(path, 192)
    inset = ring_points(sh.orient_polygons(path.buffer(-6)), 192)
    # Align by perimeter phase, since polygon offsetting can move the start point.
    start = np.argmin(np.sum((inset - shell[0])**2, axis=1))
    inset = np.roll(inset, -start, axis=0)
    inward = np.c_[np.full(len(inset), x), inset]
    seat = np.full(len(shell), x + 31) if support is None else np.maximum(x + 9, support(*shell.T) + 2.5)
    part.patch("trim", [
        np.c_[seat, shell],
        np.c_[np.full(len(shell), x + 3), shell],
        np.c_[np.full(len(shell), x - 1.5), (shell + inset) / 2],
        inward,
    ], ring=True, flip=True, label=label + " rim")
    # The inner face uses the same inset loop; coordinate order reverses in the left door frame.
    pane = sh.Polygon(inset)
    safe = pane.buffer(-4)
    face = face_at([x, 0, 0], -Y, Z)
    holes = []
    for row, z in enumerate(np.arange(b, d, pitch * np.sqrt(3) / 2)):
        yy = np.arange(a + pitch * (row % 2) / 2, c, pitch)
        for y in yy[sh.contains_xy(safe, yy, z)]:
            holes.append(circle(-y, z, pitch * 0.319, 12))
    if not holes:
        raise ValueError(f"Check grille shape for {label}")
    panel = inset * [-1, 1]
    face.flat(label + " perforations", "darkLeather", panel, 0, holes)
    face.flat(label + " backing", "instrument", panel, -6.5)
    part.panel(face)


def strap(part, path, widths, label, primary="belt"):
    """Flat ribbon on a resting path. Edges are visible but anchors are unspecified."""
    q = np.array(path)
    width = np.array(widths)
    stripes = q[:, None] + np.linspace(-0.5, 0.5, 13)[:, None] * width[:, None]
    part.patch(primary, stripes, -Y, label=label)
    for col in (0, -1):
        part.pipe("welt", stripes[:, col], 0.7, 10, label=label + " hem")
