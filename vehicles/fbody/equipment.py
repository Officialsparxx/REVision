"""Exterior DG7 cases and hook-type blades in depressed park.

Blade length and the local face-plane spans are replacement dimensions.
Profiles, mount positions, right curvature and arm construction are estimates.
"""

from functools import lru_cache

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator, RectBivariateSpline
from scipy.optimize import brentq

from cabin.riviera97.typeface import lettering
from vehicles.common.kit import ring_points
from vehicles.common.mesh import Mesh, grid, join, tube, unit

from .canopy import sections
from .design import HERE, INCH, read
from .panels import brightwork, outline, paired

SIZES = {d["id"]: d["value"] * INCH for d in read(HERE / "body.json")["dimensions"]
         if d["unit"] == "in" and d["value"] is not None}
BLADE = SIZES["blade"]
# Longitudinal parameter at the blade center, fraction of half-glass at the
# center and at the visible arm pivot. Both point toward the passenger side.
PARK = {"L": (11.8, 0.427, 0.886), "R": (10.8, -0.438, 0.073)}


@lru_cache(maxsize=1)
def _windscreen():
    top = sections()[0][:32]
    q = np.concatenate([top[:, :0:-1] * [-1, 1, 1], top], axis=1)
    axes = np.arange(len(q)), np.linspace(-1, 1, q.shape[1])
    return [RectBivariateSpline(*axes, c) for c in np.moveaxis(q, -1, 0)]


def _glass(row, u):
    """Evaluate the same double-curved exterior used for the visible windshield."""
    def point(i, j):
        return np.stack([f.ev(row, u, dx=i, dy=j) for f in _windscreen()], axis=-1)

    if np.any(np.abs(u) > 1) or np.min(row) < 0 or np.max(row) > 31:
        raise ValueError("Wiper leaves the cowl patch")
    return point(0, 0), unit(np.cross(point(0, 1), point(1, 0)))


def contact(side):
    """Fix the polyline length at the wiping edge, including the windshield bow."""
    row, center, _ = PARK[side]
    t = np.linspace(-1, 1, 241)

    def path(half):
        return _glass(row - 3 * t + 2 * (1 - t**2), center + half * t)

    def error(half):
        p = path(half)[0]
        return np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1)) - BLADE

    return path(brentq(error, 0.24, 0.46))


def _strip(p, normal, profile):
    """Sweep an ordered cross-section through the changing local frame."""
    tangent = unit(np.gradient(p, axis=0))
    across = unit(np.cross(normal, tangent))
    out = np.cross(tangent, across)
    a, b = np.asarray(profile).T
    q = p[:, None] + a[None, :, None] * across[:, None] + b[None, :, None] * out[:, None]
    return grid(q, closed=True, flip=True)


def _yoke(p, normal, a, b, base, rise, width):
    t = np.linspace(-1, 1, b - a + 1)
    w = width
    spine = p[a:b + 1] + (base + rise * (1 - t**2))[:, None] * normal[a:b + 1]
    return _strip(spine, normal[a:b + 1], [
        (-w, -3), (w, -3), (w, 1.8), (w - 1, 3), (1 - w, 3), (-w, 1.8),
    ])


def blade(side):
    p, normal = contact(side)
    rubber = _strip(p, normal, [
        (-0.6, 0), (0, 0), (0.6, 0), (1.6, 5.2), (3.7, 5.8), (3.7, 8),
        (2, 8.4), (2, 10), (-2, 10), (-2, 8.4), (-3.7, 8), (-3.7, 5.8), (-1.6, 5.2),
    ])
    rails = [_strip(p, normal, [(x - 1, 8), (x + 1, 8), (x + 1, 9.6), (x - 1, 9.6)])
             for x in (-3, 3)]
    bridges = [_yoke(p, normal, 60, 180, 21, 11, 5.5)]
    for i in (0, 120):
        bridges.append(_yoke(p, normal, i + 27, i + 93, 15, 6, 4.8))
        for c in (i + 27, i + 93):
            bridges.append(_yoke(p, normal, c - 21, c + 21, 10, 6, 4))
            for j in (c - 21, c + 21):
                bridges.append(_yoke(p, normal, j - 2, j + 2, 8, 1, 5))
    # Dogleg on the driver arm. Keep both arms down in the black cowl area.
    _, center, pivot = PARK[side]
    station = np.array([0, 0.18, 0.4, 0.62, 0.82, 0.94, 1])
    t = np.linspace(0, 1, 161)
    row = [2, 3, 5, 4, 5, 10, 13.8] if side == "L" else [2, 3, 3.5, 4.5, 7, 10, 12.8]
    arm, up = _glass(PchipInterpolator(station, row)(t), pivot * (1 - t) + center * t)
    lift = PchipInterpolator(station, [16, 22, 25, 27, 29, 33, 36])(t)
    spine = arm + lift[:, None] * up
    head = _strip(spine[:36], up[:36], [
        (-11, -7), (11, -7), (11, 4), (9, 7), (-9, 7), (-11, 4),
    ])
    bar = _strip(spine[28:], up[28:], [
        (-6, -3), (6, -3), (6, 2), (4, 4), (-4, 4), (-6, 2),
    ])
    socket = tube(arm[0] + np.outer([0, 4, 19, 21, 22], up[0]), [15, 15, 14, 12, 1], n=48)
    clip = _yoke(p, normal, 115, 125, 31, 5, 7)
    return {
        side + ".blade.seal": rubber, side + ".rails.steel": join(rails),
        side + ".bridges.trim": join([*bridges, clip]),
        side + ".arm.trim": join([head, bar, socket]),
    }


def _end(center, ring, normal):
    """A radial fan closes a small end without collapsing a grid row."""
    p = np.vstack((ring, center))
    i = np.arange(len(ring))
    indices = np.c_[i, np.roll(i, -1), np.full_like(i, len(i))]
    if normal[1] > 0:
        indices = indices[:, ::-1]
    return Mesh(p, np.broadcast_to(unit(np.asarray(normal)), p.shape), indices)


OUT = unit(np.array([1, 0.28, 0]))
FACE = unit(np.array([-0.28, 1, 0.11]))
UP = np.cross(OUT, FACE)
ORIGIN = np.array([905, 933, 596])
SHELL = np.array([191, 109])


def position(uv, depth):
    return ORIGIN + uv @ np.stack([OUT, UP]) + np.asarray(depth)[..., None] * FACE


def insert(side, contour, land):
    """Local outboard-positive coordinates, then reflect the finished right part."""
    size = np.array([SIZES["glass" + side], SIZES["glassH"]])
    edge = contour * size
    # Right convexity is pictorial. No radius or installed aiming angle was found.
    bow = 3.2 if side == "R" else 0.0

    def pane(uv, lift=0):
        return position(uv, -9 + lift - bow * np.sum(uv**2, axis=-1) / (size[0] / 2)**2)

    lip = grid([
        land, position(contour * SHELL * 0.93, -7.5), position(contour * (size + 6), -14.8),
        position(edge, -15), pane(edge, -1.5), pane(edge),
    ], closed=True)
    rings = [pane(r * edge) for r in np.linspace(1, 0.034, 40)]
    glass = join([grid(rings, closed=True), _end(pane(np.zeros(2)), rings[-1], FACE)])
    result = {"lip.trim": lip, "glass.mirror": glass}
    if side == "R":
        legends = []
        for text, level in (("OBJECTS IN MIRROR ARE CLOSER", -30), ("THAN THEY APPEAR", -36)):
            uv, faces = lettering(text, 4.15, 0.655, 0.107)
            uv = uv + [6, level]
            slope = 2 * bow * uv / (size[0] / 2)**2
            normals = unit(FACE + slope @ np.stack([OUT, UP]))
            legends.append(Mesh(pane(uv, 0.075), normals, faces[:, ::-1]))
        result["legend.instrument"] = join(legends)
    return result


def mirror():
    """Sweep one shell. Retain distinct inner lips, glass and markings."""
    template = outline([
        (-83, 42), (-79, 46), (-65, 47), (-25, 45), (16, 38), (48, 29),
        (67, 18), (80, 0), (83, -17), (80, -29), (72, -38), (53, -44),
        (22, -46), (-34, -45), (-52, -43), (-59, -39), (-65, -26),
        (-75, 3), (-82, 32),
    ], spacing=0.8)
    p = ring_points(sh.orient_polygons(template), 240)
    contour = (p - p.min(axis=0)) / np.ptp(p, axis=0) - 0.5

    def section(depth, scale, shift=0, lift=0):
        return position(contour * SHELL * scale, 0) + [shift, depth, lift]

    # Ease out of the rounded front tip into the broad painted shell.
    a = np.linspace(0.035, np.pi / 2, 65)
    cap = [section(-19 - 121 * np.cos(t), np.sin(t), -27 * np.cos(t), -6 * np.cos(t)) for t in a]
    cap += [section(y, r) for y, r in ((-4, 1), (-1, 0.995), (0, 0.978), (0, 0.951), (-3, 0.935))]
    nose = _end(ORIGIN + [-27, -140, -6], cap[0], -FACE)
    footprint = outline([(710, 514), (757, 537), (861, 544), (875, 523),
                         (846, 490), (801, 481), (733, 491)])
    pad = brightwork(footprint, "mount", "seal", 0, 4)
    # Fair the base upward into the forward underside of the shell.
    t = np.linspace(0, 1, 41)
    arc = np.arange(96) * np.pi / 48
    x = (872 + 22 * t)[:, None] + (15 + 19 * t)[:, None] * np.cos(arc)
    y = (788 + 66 * t)[:, None] + (65 - 12 * t)[:, None] * np.sin(arc)
    z = np.broadcast_to((490 + 94 * t)[:, None], x.shape)
    base = grid(np.stack((x, y, z), axis=-1), closed=True, flip=True)
    shell = {**pad, "base.paint": base, "case.paint": join([grid(cap, closed=True), nose])}
    return paired(shell, insert("L", contour, cap[-1]), insert("R", contour, cap[-1]))


def build():
    return {**mirror(), **blade("L"), **blade("R")}
