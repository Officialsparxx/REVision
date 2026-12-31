"""Removable visual details. All dimensions are mm. See docs/grand-prix.md for readings.

Only the blade lengths and service molding width below are product figures.
The surrounding sections, park angles, mounting, relief and finish are estimates.
"""

import numpy as np
from scipy.interpolate import PchipInterpolator

from ..mesh import Mesh, join, oriented, tube, unit
from ..outline import lift
from ..shape import hood_edge, normals
from .emblems import emblems

BLADE = {"manual": 20 * 25.4, "service": 22 * 25.4}
JOINT_WIDTH = 26.27  # GM 22743310, product width. Installed original section unknown.
# US 1997 brochure p. 13, 842 x 992, top half. Center of the thin painted line.
PLAN = np.array([[359, 59], [390, 62], [420, 63], [450, 63], [480, 63]])
FINISHES = {
    "enamel": [[0.36, 0.004, 0.012], 0.42, 0.19],
    "graphite": [[0.052, 0.054, 0.058], 0.48, 0.35],
    "rubber": [[0.010, 0.012, 0.014], 0.03, 0.79],
    "tireMark": [[0.026, 0.029, 0.033], 0.0, 0.68],
    "mirrorGlass": [[0.66, 0.7, 0.72], 0.97, 0.13],
}


def sweep(path, up, section):
    """Closed, convex cross sections with shared ring vertices and hard end caps."""
    tangent = unit(np.gradient(path, axis=0))
    across = unit(np.cross(tangent, up))
    upright = unit(np.cross(across, tangent))
    w, h = np.asarray(section, dtype=float).T
    rings = path[:, None] + across[:, None] * w[:, None] + upright[:, None] * h[:, None]
    r, c, _ = rings.shape
    a = np.arange(r * c).reshape(r, c)
    b = np.roll(a, -1, axis=1)
    tri = np.vstack(
        [
            np.c_[a[:-1].ravel(), a[1:].ravel(), b[1:].ravel()],
            np.c_[a[:-1].ravel(), b[1:].ravel(), b[:-1].ravel()],
        ]
    )
    n = unit(np.cross(np.gradient(rings, axis=0), np.roll(rings, -1, axis=1) - np.roll(rings, 1, axis=1)))
    if np.sum(n * (rings - rings.mean(axis=1, keepdims=True))) < 0:
        n *= -1
    pieces = [Mesh(rings.reshape(-1, 3), n.reshape(-1, 3), tri)]
    for i, sign in ((0, -1), (-1, 1)):
        faces = np.c_[np.zeros(c - 2, int), np.arange(1, c - 1), np.arange(2, c)]
        pieces.append(Mesh(rings[i], np.tile(sign * tangent[i], (c, 1)), faces))
    return oriented(join(pieces))


def rounded(width, height, bevel, z=0):
    """Beveled rectangular section, measured from the centerline."""
    a, b = width / 2, height / 2
    return [
        (sx * (a - u), z + sy * (b - v))
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))
        for u, v in ([(0, bevel), (bevel, 0)] if sx == sy else [(bevel, 0), (0, bevel)])
    ]


def roof_joint():
    # Separate longitudinal and lateral scales because the plan is an illustration.
    stations = (PLAN[:, 0] - 103) * 4991 / (684.5 - 103) - 1087
    span = (127.5 - PLAN[:, 1]) * 1845 / (127.5 - 18.5) / 2
    # End just inside the painted bridge between the two glazing openings.
    y = np.linspace(1120, 2175, 188)
    x = PchipInterpolator(stations, span)(np.clip(y, *stations[[0, -1]]))
    p = lift(np.c_[x, y], "top")
    a = JOINT_WIDTH / 2
    section = [
        (-a, -0.7),
        (a, -0.7),
        (a, 0.45),
        (a - 0.7, 1.3),
        (a - 2, 2.1),
        (a - 5, 2.65),
        (0, 3.0),
        (5 - a, 2.65),
        (2 - a, 2.1),
        (0.7 - a, 1.3),
        (-a, 0.45),
    ]
    return sweep(p, normals(p), section), p


def arc(points):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def blade_path(side, length):
    # Follow the parked direction of the source, seated on the modeled windshield.
    # X is positive on the driver side. The two arms park in the same direction.
    x0, rise = (651, 32) if side == "L" else (-31, 46)
    u = np.linspace(0, 1, 193)
    x = x0 - 580 * u
    p = lift(np.c_[x, hood_edge(x) + 48 + rise * u**3], "top")
    n = normals(p)
    p -= 2.8 * n  # solar and frit surfaces sit 3 mm below the analytical envelope
    s = arc(p)
    end = np.searchsorted(s, length)
    if end >= len(s):
        raise ValueError("Blade exceeds its measured path")
    t = (length - s[end - 1]) / (s[end] - s[end - 1])
    for q in (p, n):
        q[end] = q[end - 1] + t * (q[end] - q[end - 1])
    return p[: end + 1], unit(n[: end + 1])


def wiper(side, length):
    p, n = blade_path(side, length)
    u = arc(p) / length
    lip = sweep(p, n, [(-0.42, 0), (0.42, 0), (2.1, 6), (1.7, 7), (-1.7, 7), (-2.1, 6)])
    carrier = sweep(p + 8 * n, n, rounded(7.0, 3.6, 0.65))
    frame = []
    # The six claws, bridges, joint and wet arm are visual estimates, without pivots for motion.
    for x in (0.045, 0.25, 0.40, 0.60, 0.75, 0.955):
        k = np.argmin(abs(u - x))
        frame.append(sweep(p[k - 1 : k + 2] + 9 * n[k - 1 : k + 2], n[k - 1 : k + 2], rounded(9, 7, 1)))
    for start, stop, base, rise, width in (
        (0.045, 0.25, 10, 5, 6),
        (0.25, 0.40, 10, 5, 6),
        (0.6, 0.75, 10, 5, 6),
        (0.75, 0.955, 10, 5, 6),
        (0.15, 0.325, 14, 4, 7),
        (0.675, 0.85, 14, 4, 7),
        (0.235, 0.765, 18, 5.5, 8),
    ):
        sel = (u >= start - 0.003) & (u <= stop + 0.003)
        f = np.clip((u[sel] - start) / (stop - start), 0, 1)
        bridge = p[sel] + n[sel] * (base + 4 * rise * f * (1 - f))[:, None]
        frame.append(sweep(bridge, n[sel], rounded(width, 4.5, 0.7)))
    center = np.argmin(abs(u - 0.5))
    hook = slice(center - 5, center + 6)
    frame.append(sweep(p[hook] + 24 * n[hook], n[hook], rounded(14, 10, 2)))
    # Place an independent stub on the cowl. No linkage or swept-area claim.
    x0 = 690 if side == "L" else -10
    q = np.linspace(0, 1, 64)
    x = x0 + (p[center, 0] - x0) * q
    reach = p[center, 1] - hood_edge(p[center, 0])
    y = hood_edge(x) + 15 + (reach - 15) * q**4
    arm = lift(np.c_[x, y], "top")
    up = normals(arm)
    arm += up * (6 + 20 * q**0.65)[:, None]
    arm[-1] = p[center] + 28 * n[center]
    frame.extend(
        [
            sweep(arm, up, rounded(11, 6, 1)),
            sweep(arm[:15], up[:15], rounded(16, 9, 1.7)),
            tube([arm[0] - 14 * up[0], arm[0] + 4 * up[0]], 9, 22),
        ]
    )
    hose = tube(arm[2:-4] + 5.8 * unit(np.cross(np.gradient(arm, axis=0), up))[2:-4], 1.5, 10)
    return {"rubber": join([lip, hose]), "trim": join([carrier, *frame])}, p


def details():
    result, readings = {}, {}

    def add(part, mat, m, light):
        result[part, mat] = oriented(m), np.full(len(m.p), light)

    roof, path = roof_joint()
    readings["roof"] = dict(
        planPixels=PLAN.tolist(),
        path_mm=arc(path)[-1],
        width_mm=JOINT_WIDTH,
        outsideSpan_mm=2 * roof.p[:, 0].max(),
    )
    for side in ("L", "R"):
        add("roofJoint." + side, "seal", roof if side == "L" else roof.mirrored(), 0.92)
        for version, length in BLADE.items():
            key = f"wiper.{version}.{side}"
            pieces, path = wiper(side, length)
            readings[key] = dict(path_mm=arc(path)[-1], ends=path[[0, -1]].tolist())
            for mat, m in pieces.items():
                add(key, mat, m, 0.75)
    for key, mat, mesh in emblems():
        add(key, mat, mesh, 0.95)
    return result, readings
