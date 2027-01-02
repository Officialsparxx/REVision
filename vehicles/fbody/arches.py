"""Shared fender and quarter openings. One exact sampled return per axle."""

from dataclasses import dataclass

import numpy as np
import shapely as sh
from scipy.optimize import brentq

from vehicles.common.mesh import grid, join

from . import shape
from .design import HERE, curves, read, sample


@dataclass(frozen=True)
class Arch:
    yz: np.ndarray
    edge: np.ndarray
    radial: np.ndarray
    lip: np.ndarray

    def station(self):
        length = np.linalg.norm(np.diff(self.yz, axis=0), axis=1)
        return np.r_[0, length.cumsum()] / length.sum()


def cutline(name):
    """Closed by the lower chord below the rocker. Include both rocker crossings."""
    path = curves()[name + "Arch"]
    t = np.linspace(0, len(path), 721)
    p = sample(path, t)
    dz = p[:, 1] - shape.heights(p[:, 0])[0]
    ends = np.flatnonzero(np.diff(dz >= 0))
    if len(ends) != 2 or dz[0] >= 0 or not np.all(np.diff(p[:, 0]) > 0):
        raise ValueError(f"Check the {name} wheel opening")

    def height(u):
        y, z = sample(path, np.array([u]))[0]
        return float(z - shape.heights(np.array([y]))[0][0])

    a, b = [brentq(height, t[i], t[i + 1]) for i in ends]
    inner = t[(t > a + 1e-8) & (t < b - 1e-8)]
    return np.vstack((p[0], sample(path, np.r_[a, inner, b]), p[-1]))


def opening(name):
    return sh.Polygon(cutline(name))


def section(name):
    p = cutline(name)[1:-1]
    edge = shape.skin(*p.T)
    tangent = np.gradient(p, axis=0)
    up = np.c_[-tangent[:, 1], tangent[:, 0]] / np.linalg.norm(tangent, axis=1)[:, None]
    radial = np.c_[np.zeros(len(edge)), up]
    record = read(HERE / "chassis.json")
    (depth,) = (d["value"] for d in record["dimensions"] if d["id"] == "outerLip")
    return Arch(p, edge, radial, edge + [-depth, 0, 0] + 4 * radial)


def lower_opening(name):
    """Seven rolled brow rows and three turned-back rows, shared with the liner edge."""
    a = section(name)
    brow = []
    for amount, rise in ((0, 0), (1.2, 1.3), (3, 2), (7, 2.8), (10, 2.5), (15, 1.2), (20, 0.02)):
        brow.append(shape.wrap(*(a.yz + a.radial[:, 1:] * amount).T, rise))
    fold = grid([a.edge, a.edge + [-6, 0, 0] + 1.2 * a.radial, a.lip])
    return {name + "Roll.paint": join([grid(brow, flip=True), fold])}
