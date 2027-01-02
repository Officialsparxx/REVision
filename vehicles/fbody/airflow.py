"""Lower radiator blade and the two slotted outer fascia pans.

See exterior.json and body.json. One nominal blade and one reflected outer
profile. The installed stations and ribs are appearance estimates. Omit the
separate equipment-dependent air baffle, screw seats and mounting pattern.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from vehicles.common.kit import triangulate
from vehicles.common.mesh import Mesh, grid, join, shaded

from . import shape
from .design import D, HERE, read
from .panels import paired, rect

A = {d["id"]: d["value"] for d in read(HERE / "body.json")["dimensions"]}
AT = -721


def blade():
    """Front face bends into the top shelf. The short outer wings step up."""
    half = A["damSpan"] / 2
    bottom = A["damZ"] - D["hubHeight"]
    x = np.linspace(-half, half, 801)
    u = abs(x) / half
    y = AT + 17 * u**2
    step = PchipInterpolator(
        [0, 0.564, 0.594, 0.607, 0.619, 0.633, 0.652, 0.912, 0.974, 0.993, 1],
        [0, 0, 1, 6, 20, 27, 29, 37, 42, 48, 59],
    )(u)
    z = bottom + step

    def at(depth, h):
        return np.c_[x, y + depth, np.broadcast_to(h, len(x))]

    edge = [at(8.0, z + 1.8), at(7.4, z + 0.4), at(6.0, z), at(4.8, z + 0.55), at(4, z + 1.7)]
    sections = [at(4 * (1 - t)**2 - 2 * t * (1 - t), (z + 1.7) * (1 - t) - 97 * t)
                for t in np.linspace(0, 1, 53)]
    lip = [at(0.45, -94), at(1.7, -91.7), at(4.1, -90.4), at(7.5, -90), at(29, -90)]
    front = grid(np.stack([*edge[:-1], *sections, *lip], axis=1))
    inside = [at(8, z + 1.8), at(6.4, (z - 96) / 2), at(4.1, -97), at(7.6, -94), at(29, -94)]
    back = grid(np.stack(inside, axis=1), flip=True)
    folded = grid(np.stack([inside[-1], lip[-1]], axis=1), flip=True)
    # Central web stops inboard of both shallow returns. No mounting coordinates.
    t = np.linspace(-0.70, 0.70, 401)
    a = np.linspace(0, 1, 21)[None, :]
    xx = half * t[:, None]
    web = np.stack(np.broadcast_arrays(xx, AT + 17 * t[:, None]**2 + 10 + 12 * a, -90 + 48 * a), -1)
    return {
        "airDam.10229657.trim": join([front, back, folded]),
        "damWeb.liner": grid(web),
    }


def vent_slots():
    """Slot rows are transverse. A short fore-aft rib divides two of them."""
    return [
        rect(532, -957, 122, 27, 3.6),
        rect(501, -897, 61, 29, 3.6),
        rect(609, -897, 114, 29, 3.6),
        rect(501, -834, 61, 31, 3.6),
        rect(639, -834, 174, 31, 3.6),
    ]


def pan_height(x, y):
    """A recessed ledge at the blade and an upturn below the fender."""
    return (-93 + 0.014 * (y + 800) + 4.6 * ((x - 510) / 350)**2
            + 12.5 * np.exp(-((y - AT - 19) / 41)**4))


def tray(xy, depth=0):
    x, y = xy.T
    return np.c_[xy, pan_height(x, y) + depth]


def outer():
    # Carry the fascia curve into the rolled edge of the pan. The mounting
    # heights of the actual RH and LH parts have not been measured.
    fascia = shape.boundaries(np.linspace(-1345, -421, 273))[0]
    lip = fascia[:, :2]
    center = np.array([433, -444])
    border = center + (lip - center) * 0.951
    inner = np.array([
        [814, -447], [765, -455], [712, -450], [663, -428], [635, -416],
        [495, -416], [495, -593], [470, -593], [470, -655],
        [492, -655], [492, -733], [443, -733], [443, -879], [449, -879],
        [449, -892], [443, -892],
    ])
    outside = sh.Polygon(np.vstack((border, inner)))
    slots = vent_slots()
    if not outside.is_valid or not all(outside.contains(slot) for slot in slots):
        raise ValueError("Check slotted pan against lower fascia")
    sheet = outside.difference(sh.union_all(slots))
    xy, t = triangulate(sheet, 3.7)
    cells = t[sh.contains_xy(sheet, *xy[t].mean(axis=1).T)]
    pts = tray(xy)
    bottom = shaded(Mesh(pts, None, cells[:, ::-1])).compact()
    opening = []
    for slot in slots:
        edge = sh.get_coordinates(sh.segmentize(sh.orient_polygons(slot), 2.0).exterior)[:-1]
        middle = np.array(slot.centroid.coords[0])
        rows = [tray(edge + (middle - edge) * t, rise)
                for t, rise in ((0, 0), (0.013, 0.8), (0.026, 2.7), (0.035, 9), (0.041, 15))]
        opening.append(grid(rows, closed=True))
    rolls = []
    for v, rise in ((0, 0), (0.11, 1.2), (0.18, 4.6), (0.24, 9), (0.34, 10),
                    (0.85, 10), (0.94, 9), (1, 4.5)):
        p = tray(border + v * (lip - border), rise)
        p[:, 2] += v * (fascia[:, 2] - pan_height(*lip.T))
        rolls.append(p)
    # Each rear corner of the pan turns upward ahead of the tire.
    q = np.linspace(0, 1, 91)
    foot = np.c_[495 + 140 * q, np.full_like(q, -416)]
    wall = np.c_[np.full_like(q, 495), -593 + 177 * q]
    returns = []
    for path, height in ((foot, 0.5 + 0.5 * np.cos(q * 1.5)), (wall, 0.3 + 0.7 * q**0.45)):
        root = tray(path)
        rows = [root + np.c_[4 * v * np.ones_like(q), -7 * v * np.ones_like(q), 131 * v * height]
                for v in np.linspace(0, 1, 35)]
        returns.append(grid(rows))
    return {
        "slottedPan.trim": bottom, "ventReturns.liner": join(opening),
        "panLip.trim": grid(rolls), "panWalls.trim": join(returns),
    }


def build():
    return {**blade(), **paired(outer())}
