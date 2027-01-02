"""Partial wheel cavities from the common arch master, in hub-frame mm.

Liner proportions and the two lower ends are visual estimates. Neither the
plastic nor the sheet is a solid. Keep the medial openings free for future
survey of the suspension, brake hoses, attachment flanges and rear axle.
"""

import numpy as np
from scipy.interpolate import PchipInterpolator

from vehicles.common.mesh import grid
from vehicles.common.surface import smooth

from .arches import section
from .design import D, wheel_centers
from .panels import paired


def ribs(v, centers, radius):
    return sum(np.exp(-((v - center) / radius)**2) for center in centers)


def front_liner(a, right):
    """Roll from the fender into the narrower crown and the two end aprons."""
    t = a.station()
    width = PchipInterpolator(
        [0, 0.055, 0.16, 0.32, 0.46, 0.58, 0.70, 0.84, 0.92, 1],
        [206, 217, 176, 121, 107, 98, 134, 185, 215, 219],
    )(t)
    # Handed trailing scallop and the small turned-in flap nearest the rocker.
    relief = smooth((t - 0.83) / 0.054) * smooth((0.966 - t) / 0.039)
    width -= (37 if right else 16) * relief
    u = np.linspace(0, 1, 63)[:, None]
    depth = width * u
    height = 12 * smooth(depth / 24) + 10 * u - 3.5 * smooth((u - 0.93) / 0.06)
    height += 4.7 * ribs(t, (0.348, 0.425), 0.0088) * smooth((u - 0.08) / 0.12) * smooth((1 - u) / 0.15)
    height += (12 if right else 5) * relief * smooth((u - 0.38) / 0.17)
    height += 6 * smooth((t - 0.962) / 0.022) * smooth(depth / 16)
    q = a.lip + height[..., None] * a.radial
    q[..., 0] -= depth
    return q


def quarter(a):
    """Narrow folded outer hem opening into a larger rear wheel tub."""
    t = a.station()
    u = np.linspace(0, 1, 46)[:, None]
    width = 104 + 36 * (2 * t - 1)**2 + 13 * smooth((t - 0.816) / 0.064)
    d = u * width
    relief = smooth((t - 0.76) / 0.025) * smooth((0.951 - t) / 0.031)
    h = 16 * smooth(d / 32) + 5 * u + 7.5 * relief * smooth((u - 0.17) / 0.12)
    h -= 3.1 * ribs(d, (14, 31), 4.6) * smooth(d / 9)
    q = a.lip + h[..., None] * a.radial
    q[..., 0] -= d
    return q


def inner(a, edge, rear):
    """Blend the adjoining panels into a radiused return and part of the inner wall."""
    t = a.station()
    toward = (2 * t - 1)**2
    wall_x = (579 + 18 * toward - 10 * smooth((t - 0.65) / 0.23)
              if rear else 546 + 15 * toward + 23 * smooth((t - 0.625) / 0.19))
    bend = (38 if rear else 47) - 9 * toward
    width = edge[:, 0] - wall_x - bend
    if np.any(width < 8):
        raise ValueError("Revisit wheelhouse sections after changing the outer panel")
    u = np.linspace(0, 1, 50)[:, None]
    d = width * u
    raise_by = (29 - toward * 8) * smooth(u) + 4.3 * smooth(d / 12)
    raise_by -= 4.3 * ribs(d, (21,), 6.7) * smooth(d / 12) * smooth((1 - u) / 0.12)
    skin = edge + raise_by[..., None] * a.radial
    skin[..., 0] -= d

    theta = np.linspace(0, np.pi / 2, 23)[:, None]
    corner = skin[-1] - (bend * (1 - np.cos(theta)))[..., None] * a.radial
    corner[..., 0] -= bend * np.sin(theta)
    v = np.linspace(0, 1, 48)[1:, None]
    # Scale in toward the hub, so the return cannot self-intersect at a
    # change of curvature in the stamped arch. Stop before the mechanism.
    center = np.array([D["wheelbase"] if rear else 0, 0])
    reach = 0.48 if rear else 0.37
    inner = corner[-1] + np.zeros((len(v), 1, 1))
    inner[..., 1:] += (reach * v)[..., None] * (center - corner[-1, :, 1:])
    if rear:
        panel = smooth((t - 0.721) / 0.031) * smooth((0.957 - t) / 0.036)
        inner[..., 0] -= 16 * panel * smooth(v / 0.28) * smooth((1.06 - v) / 0.17)
    return grid(np.concatenate([skin, corner[1:], inner]))


def front(a, right):
    rows = front_liner(a, right)
    return {"frontLiner.liner": grid(rows), "frontApron.trim": inner(a, rows[-1], False)}


def build():
    fore, aft = section("front"), section("rear")
    rows = quarter(aft)
    shared = {"rearHem.trim": grid(rows), "rearTub.liner": inner(aft, rows[-1], True)}
    return paired(shared, front(fore, False), front(fore, True))


def tire_screen(mesh, corner):
    """Lower bound on separation from a filled, square-shouldered free-size cylinder.

    For each triangle take two separating directions, axial and in the YZ
    plane toward its centroid. Project all three vertices onto each. A positive
    bound excludes contact for this pair of models. Zero or negative is
    inconclusive. These projections are not distances to the true sidewall.
    """
    hub = wheel_centers()[corner]
    p = mesh.p[mesh.t] - hub
    axis = np.maximum(p[..., 0].min(1), -p[..., 0].max(1)) - D["section"] / 2
    yz = p[..., 1:]
    v = yz.mean(axis=1)
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-10)
    radial = np.einsum("ijk,ik->ij", yz, v).min(1) - D["radius"]
    return float(np.maximum(axis, radial).min())
