"""Upright rear seat and closed hatch cargo trim.

The cover can be isolated to show the unoccupied well. It is not a second
roof or an alternative representation of the load floor. Depth, tie-downs,
rear closure and storage provisions are estimates from M4907 p31–32.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from cabin.riviera97.surfaces import rounded
from vehicles.gp97.assembly.craft import X, Y, Z, face_at, oval

from .cabin import emit, piece
from .floor import cargo_samples, layout
from .panels import paired
from .trim import speaker


def cargo_floor():
    part = piece("Upper load floor and lower roof storage well")
    _, h, rear = layout()
    q = cargo_samples()
    part.patch("carpet", q[:41], Z, label="Upper cargo shelf")
    part.patch("wellFelt", q[40:], label="Deep storage well")
    for sign in (-1, 1):
        end = q[:, -1 if sign > 0 else 0]
        # Only the lower portion of the well requires a lining behind the side trim.
        segment = end[41:-1]
        wall = np.linspace(segment, np.c_[segment[:, 0], segment[:, 1],
                                          np.full(len(segment), h + 38)], 19)
        part.patch("wellFelt", wall, -X * sign, label="Lower well wall")
    # Front of the rear hatch latch panel, not the sheet metal behind the lamps.
    part.loft("sand", [
        (h - 40, 0, rear + 62, 629, 44), (h, 0, rear + 72, 665, 72),
        (h + 86, 0, rear + 83, 691, 84), (h + 138, 0, rear + 97, 702, 103),
        (h + 162, 0, rear + 91, 691, 93), (h + 178, 0, rear + 74, 661, 56),
    ], power=5.2, count=160, label="Trim at liftgate")
    return emit(part, "trunkFloor")


def cover():
    _, h, rear = layout()
    part = piece("Stowed roof area covering")
    q = face_at([0, rear - 204, h + 14], X, Y)
    q.key("Carpeted shade", "carpet", 0, 0, 1064, 437, 19, -11, 1.6, 5.85)
    perimeter = rounded(0, 0, 1057, 431, 17, 24)
    part.bead("welt", q.at(*perimeter.T), 2.3, 12, label="Bound cover edge")
    q.stroke("Fold", "welt", [(-525, -198), (525, -198)], 1.87, 1.76)
    part.panel(q)
    return emit(part, "wellCover")


def shoulder():
    start, h, rear = layout()
    part = piece("Wheel arch trim and hatch speaker")
    # Upper edges curve outwards and rise behind the rear seat.
    stations = [
        (start - 91, 588, 750, h - 71, 581), (start + 19, 557, 773, h - 45, 606),
        (start + 152, 546, 791, h - 39, 615), (start + 320, 542, 792, h - 32, 613),
        (start + 459, 542, 791, h - 18, 601), (rear - 286, 538, 778, h - 23, 578),
        (rear - 130, 535, 751, h - 9, 549), (rear, 532, 706, h - 11, 519),
        (rear + 87, 536, 685, h - 5, 497),
    ]
    at = np.linspace(stations[0][0], stations[-1][0], 174)
    y, a, b, low, high = PchipInterpolator(np.array(stations)[:, 0], stations)(at).T
    t = np.linspace(0, 1, 73)[:, None]
    x = a + (b - a) * t**2.47
    z = low + (high - low) * (1 - (1 - t)**1.24)
    q = np.stack((x, np.broadcast_to(y, x.shape), z), axis=-1)
    part.patch("sand", q, -X, label="Quarter lower cargo trim")
    part.patch("sand", [q[-1], q[-1] + [12, 0, 1], q[-1] + [31, 0, -7]], Z, label="Deck roll")
    part.pipe("seal", q[-1] + [19, 0, 4], 6.24, 16, label="Hatch seal impression")
    foot = face_at([375, start + 264, h + 2.2], X, Y)
    foot.key("Shelf anchor", "trim", 0, 0, 42, 41, [13, 13, 7, 7], -5, 4, 3)
    foot.cap("Anchor center", "instrument", 0, 0, 9.4, 3, 6.8)
    part.pipe("seal", foot.at([-14, -12, -6, 6, 12, 14], [-8, 0, 9, 9, 0, -8],
                              [4, 10, 14, 14, 10, 4]), 3.2, 16, step=1.5, label="Anchor loop")
    part.panel(foot)
    grille = piece("Oval cargo grille")
    outline = sh.Polygon(oval(154, 2.45) * [118, 66])
    speaker(grille, "Rear grille", outline, 0, pitch=4.35)
    angle = np.radians(39)
    rotation = np.stack([X * np.cos(angle) - Z * np.sin(angle), Y, X * np.sin(angle) + Z * np.cos(angle)])
    for mat, p, faces, label, _ in grille.items:
        part.put(mat, p @ rotation + [602, start + 284, h + 159], faces, label)
    return emit(part, "cargoSide")


def build():
    return {**cargo_floor(), **cover(), **paired(shoulder())}
