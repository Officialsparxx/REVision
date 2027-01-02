"""Blend the hood and deck into the same opening curves used by the glazing.

Parameter u goes aft. Each row spans center to the left edge of the opening.
The crown profiles, panel gaps, raised strakes and returns are estimates.
"""

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from vehicles.common.mesh import Mesh, cut, grid, join, tube, unit
from vehicles.common.surface import smooth

from . import shape
from .panels import boundary, paired


def _arc(front, t):
    if front:
        stations = np.linspace(shape.FRONT, shape.FENDER, len(t))
    else:
        stations = np.linspace(shape.REAR, shape.QUARTER, len(t))
    return shape.boundaries(stations)[2]


def _glass(front, t):
    _, cowl, hatch, _ = shape.glass()
    row = cowl if front else hatch
    return CubicSpline(np.linspace(0, 1, len(row)), row)(t)


def _center(high, low, u, front):
    y = high[1] * (1 - u) + low[1] * u
    if front:
        z = PchipInterpolator(
            [high[1], -797, -610, -315, -10, low[1]],
            [high[2], 430, 476, 521, 557, low[2]],
        )(y)
    else:
        z = PchipInterpolator(
            [high[1], 3260, 3340, 3460, 3520, low[1]],
            [high[2], 656, 642, 617, 592, low[2]],
        )(y)
    return np.c_[np.zeros_like(y), y, z]


def surface(front):
    """Boundary interpolation with one center rib and one outer fender section."""
    edge = shape.glass()[3]
    y = boundary(shape.FENDER, edge[0, 1]) if front else boundary(edge[-1, 1], shape.QUARTER)
    t = np.linspace(0, 1, 409)
    u = (y - y[0]) / (y[-1] - y[0])
    start, stop = _arc(front, t), _glass(front, t)
    if not front:
        start, stop = stop, start
    rail = shape.boundaries(y)[2]
    center = _center(start[0], stop[0], u, front)
    if not np.allclose(rail[[0, -1]], [start[-1], stop[-1]], atol=1e-6, rtol=0):
        raise ValueError("Lid at the glass opening does not meet the side panel")
    q = (1 - u[:, None, None]) * start + u[:, None, None] * stop
    # Relative width, instead of transverse parameter, keeps the crown horizontal
    # on the centerline as the front edge turns sharply around the lamps.
    x = q[:, :, 0] / q[:, -1:, 0]
    q += (1 - x[..., None] ** 2) * (center - q[:, 0])[:, None, :]
    q += x[..., None] ** 2 * (rail - q[:, -1])[:, None, :]
    a = u[:, None]
    blend = 16 * a**2 * (1 - a) ** 2
    if front:
        # The non-SS hood has a shallow center swell and two longitudinal
        # breaks fading as they meet the cowl. No central induction opening.
        def ridge(at, width):
            return np.exp(-((x - at) / width) ** 2)

        ripple = 12 * ridge(0.70 + 0.045 * a, 0.069) - 9 * ridge(0.55, 0.093)
        ripple += 6 * ridge(0.90, 0.052) - 4 * ridge(0.82, 0.042)
        q[:, :, 2] += ripple * blend * smooth((1 - x) / 0.12) * smooth(x / 0.12)
    else:
        q[:, :, 2] += (9 * np.sin(np.pi * x) ** 2 + 4 * np.sin(2 * np.pi * x) ** 2) * blend
    q[0], q[-1] = start, stop
    q[:, 0], q[:, -1] = center, rail
    return q


def _patch(q):
    mesh = grid(q, flip=True)
    # Shared tangent at the mirror plane. Endpoints are kept unchanged.
    mid = mesh.n[::q.shape[1]]
    mid[:, 0] = 0
    mid[:] = unit(mid)
    if np.any(mesh.n[:, 2] <= 0):
        raise ValueError("A lid surface folds over in plan")
    return mesh


def _seam(p, front):
    """Distance in plan from the opening line. The curved end is a separate edge."""
    x, y = p[:, :2].T
    if front:
        return x - PchipInterpolator([-1100, -932, -600, 0, 540, 700], [394, 457, 565, 668, 741, 752])(y)
    return x - PchipInterpolator([2400, 2680, 2950, 3210, 3380, 3577], [879, 854, 825, 784, 715, 611])(y)


def _divide(mesh, front):
    # Two cuts use the same analytic seam, to create a continuous dark insert.
    m, sign = cut(mesh, _seam(mesh.p, front) + 2.2)
    lid = Mesh(m.p, m.n, m.t[sign < 0]).compact()
    rest = Mesh(m.p, m.n, m.t[sign > 0]).compact()
    split, sign = cut(rest, _seam(rest.p, front) - 2.2)
    gap = Mesh(split.p, split.n, split.t[sign < 0]).compact()
    wing = Mesh(split.p, split.n, split.t[sign > 0]).compact()
    return lid, wing, gap


def cap(front):
    q = surface(front)
    lid, wing, gap = _divide(_patch(q), front)
    name = "hood" if front else "deck"
    adjacent = "fenderTop" if front else "quarterTop"
    # The opening line stops where it meets the front/rear edge and the glass.
    end = q[0 if front else -1]
    rim = end[_seam(end, front) <= 0]
    if not min(len(lid.t), len(wing.t), len(gap.t), len(rim)):
        raise ValueError(f"Missing opening near {name}")
    return {
        name + ".paint": lid, adjacent + ".paint": wing, name + "Gap.seal": gap,
        name + "Edges.seal": join([tube(rim, 1.7), tube(q[-1 if front else 0], 3.3)]),
    }


def build():
    return paired({**cap(True), **cap(False)})
