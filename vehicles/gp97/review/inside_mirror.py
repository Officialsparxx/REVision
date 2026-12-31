"""Optional manual inside mirror. GM service successor 13524917 is a length reference.

The two equipment choices are on the 1997 owner's manual PDF page 127.
The 1997 US brochure page 4 provides a location cue. It cannot identify
the switch type. This is a visual reconstruction, not a mounting definition.
"""

import numpy as np

from ..mesh import Mesh, grid, join, oriented, tube, unit
from ..outline import lift
from ..shape import body, normals
from .details import sweep

LENGTH = 257.25  # GM product length, mm. Other dimensions and placement are estimates.


def housing():
    """Local X spans the mirror, Y faces the driver, Z points up."""

    def ring(length, height, depth, radius):
        arc = np.concatenate([np.linspace(i * np.pi / 2, (i + 1) * np.pi / 2, 13) for i in range(4)])
        corners = np.repeat([[1, 1], [-1, 1], [-1, -1], [1, -1]], 13, axis=0)
        x, z = (
            corners * [length / 2 - radius, height / 2 - radius] + radius * np.c_[np.cos(arc), np.sin(arc)]
        ).T
        return np.c_[x, np.full(len(x), depth), z]

    def cover(boundary, sign):
        p = np.vstack((boundary, boundary.mean(0)))
        edge = np.arange(len(boundary))
        indices = np.c_[edge, np.roll(edge, -1), np.full(len(edge), len(edge))]
        return oriented(Mesh(p, np.tile([0.0, sign, 0.0], (len(p), 1)), indices))

    # Thin lip and a flat inset reflective face. The service listing does not
    # identify how its quoted overall width relates to the visible face.
    rows = [
        ring(60, 20, -34, 8),
        ring(156, 39, -33, 12),
        ring(220, 50, -30, 14),
        ring(245, 56, -23, 16),
        ring(253, 60, -15, 16),
        ring(LENGTH, 63, -6, 15),
        ring(LENGTH, 63, 0, 15),
        ring(LENGTH - 2, 61, 1.6, 14),
        ring(LENGTH - 8, 55, 1.8, 12),
        ring(LENGTH - 10, 53, 0.7, 11),
        ring(LENGTH - 10, 53, -1.1, 11),
    ]
    shell = grid(np.stack(rows), closed=True)
    if shell.n[0, 1] > 0:
        shell = shell.flipped()
    glass = cover(ring(LENGTH - 9.8, 53.2, -0.8, 11), 1)
    lever = sweep(
        np.array([[-13.0, -8.0, -32.0], [13.0, -8.0, -32.0]]),
        [0.0, 0.0, 1.0],
        [(-1, 4), (3, 4), (7, -6), (6, -9), (-2, -10), (-5, -8)],
    )
    return oriented(join([cover(rows[0], -1), shell, lever])), glass


def installed():
    """Place the adjustable assembly behind the glass in the sedan frame."""
    shell, glass = housing()
    if abs(np.ptp(shell.p[:, 0]) - LENGTH) > 1e-8:
        raise ValueError("Unexpected mirror length")
    yaw, pitch = np.radians([10.0, -3.0])
    lateral = np.array([np.cos(yaw), -np.sin(yaw), 0.0])
    rearward = np.array([np.sin(yaw) * np.cos(pitch), np.cos(yaw) * np.cos(pitch), np.sin(pitch)])
    rotation = np.stack([lateral, rearward, np.cross(lateral, rearward)])
    centre = np.array([0.0, 1064.0, 885.0])

    def place(m):
        return Mesh(m.p @ rotation + centre, m.n @ rotation, m.t)

    anchor = lift(np.array([[0.0, 975.0]]), "top")
    up = normals(anchor)[0]
    point = anchor[0] - 4.2 * up
    across = np.array([1.0, 0.0, 0.0])
    toward = unit(np.cross(up, across))
    pad_path = point + np.linspace(-18, 18, 17)[:, None] * toward
    shoe = sweep(
        pad_path, up, [(-10, -10), (10, -10), (12, -8), (12, -2), (10, 0), (-10, 0), (-12, -2), (-12, -8)]
    )
    start, end = point - 8 * up, centre - 32 * rearward
    arm = tube(
        [start + (end - start) * t for t in (0, 0.05, 0.11, 0.18, 0.25, 0.73, 0.81, 0.88, 0.95, 1)],
        [8, 11, 11, 8, 6, 6, 8, 12, 12, 10],
        32,
    )
    trim = oriented(join([place(shell), shoe, arm]))
    if np.max(body(trim.p)) > -3.5:
        raise ValueError("Check the bracket against the windshield")
    return {"trim": trim, "mirrorGlass": place(glass)}
