"""One editable N96 visual master at the wheel center, with +X outboard.

The bead references and the five cap centers are constrained by the listed
nominals. All face depths, relief, pocket, cap and flange profiles are estimates.
There is no seat, mounting pad, thread, hub interface or disc placement.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from vehicles.common.kit import revolve, rounded, triangulate
from vehicles.common.mesh import Mesh, grid, join, oriented, unit

from . import tire
from .design import D, INCH, curves, sample
from .wheel_trim import CAP, POCKET, trim

BEAD = D["beadWidth"] * INCH / 2
RIM = D["rim"] * INCH / 2
PCD = D["circle"] * INCH
LUGS = D["lugs"]
LIP = D["lip"]
# x from the wheel center plane, as a function of distance from the axle.
CROWN = PchipInterpolator([0, 36, 66, 89, 135, 171, 202], [90, 89, 88, 87, 89, 94, 97])


def turn(points, angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.asarray(points) @ np.array([[c, -s], [s, c]])


def pocket_centers():
    return [turn([0, PCD / 2], (k + 0.5) * 2 * np.pi / LUGS) for k in range(LUGS)]


def windows():
    """Two unlike openings per sector. Preserve the exact drawing outline at the face."""
    sketch = curves()
    for slot, name, center in ((0, "wide", 139), (0.5, "narrow", 150)):
        path = sketch[name]
        if path[0][0] != path[-1][-1]:
            raise ValueError(f"Close the {name} window sketch")
        edge = sample(path, np.arange(24 * len(path)) / 24)
        for k in range(LUGS):
            angle = (k + slot) * 2 * np.pi / LUGS
            yield turn(edge, angle), turn([0, center], angle)


def face():
    # The five pockets break into the cap reveal. Cutting all six at once leaves
    # a single boundary. Neither the recess nor the plug models the nut's seat.
    holes = [sh.Point(0, 0).buffer(CAP + 1.2, quad_segs=180)]
    holes.extend(sh.Point(c).buffer(POCKET, quad_segs=36) for c in pocket_centers())
    region = sh.Point(0, 0).buffer(201, quad_segs=120).difference(sh.union_all(holes))
    walls = []
    for edge, center in windows():
        opening = sh.Polygon(edge)
        if not opening.is_valid or not region.contains(opening):
            raise ValueError("Wheel opening crosses another boundary")
        region = region.difference(opening)
        # Rolled lip and tapered return. Only the outer silhouette was observed.
        rows = []
        for a in np.linspace(0, np.pi / 2, 13):
            yz = edge + 0.085 * (center - edge) * np.sin(a)
            rows.append(np.c_[CROWN(np.linalg.norm(yz, axis=1)) - 6 * (1 - np.cos(a)), yz])
        deep = edge + 0.17 * (center - edge)
        rows.append(np.c_[CROWN(np.linalg.norm(deep, axis=1)) - 31, deep])
        walls.append(grid(np.stack(rows), closed=True, flip=True))
    yz, t = triangulate(region, step=3)
    r = np.linalg.norm(yz, axis=1)
    normals = unit(np.c_[np.ones(len(r)), -CROWN(r, 1)[:, None] * yz / r[:, None]])
    front = Mesh(np.c_[CROWN(r), yz], normals, t)
    return join([front, *walls])


def build():
    if D["radius"] != RIM + D["section"] * 0.5:
        raise ValueError("Check P245/50ZR16 section and bead")
    joint = (float(CROWN(201)), 201)
    barrel = [joint, (68, 197), (54, 191), (36, 184), (3, 184),
              (-20, 190), (-70, 199), (-BEAD, RIM), (-BEAD - 7, LIP)]
    lip = [joint, (101, 202), (107, 206), (109, 212), (108, LIP),
           (105, LIP), (BEAD + 1, 214), (BEAD, RIM)]
    return {
        **tire.build(),
        "barrel.alloy": revolve(rounded(barrel, 3), 480, flip=True),
        "flange.alloy": revolve(rounded(lip, 2), 480),
        "face.alloy": oriented(face()),
        **trim(pocket_centers(), CROWN),
    }
