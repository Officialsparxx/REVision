"""Outside mirrors: a painted shell with a black rim, on a short foot at the window corner.

The shell sweeps from its rim to one point near the inner front corner. Rim, slant and sweep
are fitted to six outlines in five photos of the 1997 1/2 car (4 mm rms) and to the drawn side profile
(4 mm). The mirrors fold: the right one on that car sits about 25 mm further back and was left out.
Wall thickness, the depth of the glass and the joint at the foot are estimates.
"""

import numpy as np

from ..common.mesh import grid, outward, unit
from ..common.surface import fair, poly, ring, soft
from .shape import SURFACE

# Rim as seen along the car, (X, Z), before the fitted stretch. Averaged from both rear photos.
RIM = [(826, 712), (832, 730), (841, 743), (856, 752), (874, 756), (895, 755.5), (919, 752.5), (944, 747), (968, 739), (988, 728), (1007, 714), (1019, 699), (1026, 686),
       (1029.5, 673), (1026, 662), (1014, 652), (996, 643), (976, 637), (951, 631), (926, 626), (902, 623), (880, 621), (862, 623), (845, 636), (833, 658), (827, 685)]  # fmt: skip
# Mirror glass in the same view.
GLASS = [(851, 678), (853, 693), (860, 709), (874, 723), (893, 734), (916, 738), (944, 733), (968, 721), (988, 706), (1001, 692), (1002, 680), (989, 664), (969, 650), (940, 640), (906, 632), (888, 640), (870, 657), (857, 670)]  # fmt: skip
# Stretch and shift of the rim, its station at the outer end and its slant, then the front
# point (X, Y, Z) and how full the shell is outward, upward and on the hidden sides.
FIT = dict(wide=1.109, high=0.979, dx=-0.3, dz=1.3, y=835.3, slant=0.248, x0=826.8, y0=687.9, z0=658.4, out=1.29, up=1.60, low=6.9)
CENTRE = np.array([930.0, 688.0])


def placed(points, par, blur, radius):
    """Smooth outline from readings, with the fitted stretch and shift."""
    p = ring(soft(poly(fair(points, corner=80, blur=blur)), radius), 2.0)
    return CENTRE + (p - CENTRE) * [par["wide"], par["high"]] + [par["dx"], par["dz"]]


def rim(par=FIT, count=132):
    """Rim as (X, Y, Z), evenly spaced, with the outward directions across the car."""
    p = placed(RIM, par, 6, 14)
    p = p[np.linspace(0, len(p), count, endpoint=False).astype(int)]
    way = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
    n = unit(np.c_[way[:, 1], -way[:, 0]])
    n *= np.sign(((p - p.mean(0)) * n).sum())
    return np.c_[p[:, 0], par["y"] - par["slant"] * (1033 - p[:, 0]), p[:, 1]], n


def shell(par=FIT, count=132, steps=30):
    """Rows of points from the rim to the front point."""
    p, _ = rim(par, count)
    tip = np.array([par["x0"], par["y0"], par["z0"]])
    way = unit(p[:, [0, 2]] - tip[[0, 2]])
    right, up = np.clip(way[:, 0], 0, 1) ** 2, np.clip(way[:, 1], 0, 1) ** 2
    full = par["out"] * right + par["up"] * up + par["low"] * (1 - right - up)
    rows = []
    for t in 1 - np.cos(np.linspace(0, np.pi / 2, steps)):
        # Even steps along the curve near its steep end.
        t = np.sin(np.pi / 2 * t) if t < 1 else 1.0
        # The front point stays a tiny ring, because a single point has no direction.
        k = np.maximum((1 - t**full) ** (1 / full), 0.003)
        rows.append(np.c_[tip[0] + (p[:, 0] - tip[0]) * k, p[:, 1] + (tip[1] - p[:, 1]) * t, tip[2] + (p[:, 2] - tip[2]) * k])
    return np.stack(rows)


def build(kit):
    p, n = rim()
    out = np.c_[n[:, 0], 0 * n[:, 0], n[:, 1]]
    middle = p.mean(0)
    # Rolled lip, then a flat rim to the edge of the glass and a short wall down to it.
    a = np.linspace(0, np.pi / 2, 6)[1:, None, None]
    lip = p - out * 7 * (1 - np.cos(a)) + np.array([0, 7.0, 0]) * np.sin(a)
    body = grid(np.concatenate([shell()[::-1], lip]), closed=True)
    body = outward(body, middle - [0, 60, 0])
    kit.add("mirror", "paint", body)
    pane = placed(GLASS, FIT, 5, 12)
    angle = lambda q: np.arctan2(*(q - CENTRE).T)  # noqa: E731
    order = np.argsort(angle(pane))
    at, turn = angle(pane)[order], angle(p[:, [0, 2]])
    edge = np.stack([np.interp(turn, at, pane[order, i], period=2 * np.pi) for i in (0, 1)], axis=1)
    station = lambda q, back: FIT["y"] - FIT["slant"] * (1033 - q[:, 0]) + back  # noqa: E731
    flat = np.c_[edge[:, 0], station(edge, 6.0), edge[:, 1]]
    deep = np.c_[edge[:, 0], station(edge, -5.0), edge[:, 1]]
    kit.add("mirror", "trim", outward(grid(np.stack([lip[-1], flat]), closed=True), middle - [0, 400, 0]))
    kit.add("mirror", "trim", outward(grid(np.stack([flat, deep]), closed=True), middle).flipped())
    # The glass bulges a little.
    c = deep.mean(0)
    rows = [c + (deep - c) * k + [0, 4.0 * (1 - k * k), 0] for k in (1.02, 0.85, 0.65, 0.42, 0.2, 0.001)]
    kit.add("mirror", "chrome", outward(grid(np.stack(rows), closed=True), middle - [0, 400, 0]))
    foot(kit)


# Joint between arm and shell, and the foot of the arm on the corner panel, both as (Y, Z).
NECK = [(718, 652), (723, 667), (738, 676), (759, 677), (778, 669), (785, 653), (778, 638), (759, 630), (737, 631), (723, 638)]
FOOT = [(641, 616), (648, 638), (664, 656), (690, 674), (716, 690), (730, 686), (727, 664), (716, 638), (706, 617), (672, 613)]


def foot(kit):
    """Arm that flares out onto the painted corner panel. Its front end is drawn, the rest is estimated."""
    way = np.linspace(-np.pi, np.pi, 72, endpoint=False)
    turned = []
    for points in (NECK, FOOT):
        q = ring(soft(poly(fair(points, corner=80, blur=6)), 8), 1.0)
        c = q.mean(0)
        a = np.arctan2(*(q - c)[:, ::-1].T)
        order = np.argsort(a)
        turned.append(np.stack([np.interp(way, a[order], q[order, k], period=2 * np.pi) for k in (0, 1)], axis=1))
    neck, base = turned
    skin = SURFACE.lift(base, "side")[:, 0] - 2.0
    middle = neck.mean(0)
    rows = [np.c_[np.full(72, 852.0), middle + (neck - middle) * 0.02], np.c_[np.full(72, 850.0), middle + (neck - middle) * 0.8], np.c_[np.full(72, 844.0), neck]]
    for t in np.sin(np.linspace(0, np.pi / 2, 14)[1:]):
        # The section hardly changes near the shell and turns into the panel at its foot.
        f = 1 - np.sqrt(max(1 - t**2.4, 0))
        rows.append(np.c_[844 + (skin - 844) * t, neck + (base - neck) * f])
    m = grid(np.stack(rows), closed=True)
    kit.add("mirror", "paint", outward(m, np.array([830.0, 725, 655])))


__all__ = ["FIT", "build", "rim", "shell"]
