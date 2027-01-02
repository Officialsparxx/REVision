"""Molded carpets, sills, rear quarter trim and the visible rear belt set.

The earlier GM heel references and the published occupant widths guide these
surfaces. Hidden floor stampings, belts and wheelhouses do not follow from them.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from cabin.riviera97.surfaces import rounded
from vehicles.common.mesh import unit
from vehicles.gp97.assembly.craft import X, Y, Z, face_at

from .cabin import C, emit, piece, seating
from .floor import carpet, half_width
from .panels import paired
from .shape import glass
from .trim import speaker, strap


def lining():
    part = piece("Neutral carpet")
    t = np.linspace(256, 2260, 301)[:, None]
    floor = carpet(half_width(t) * np.linspace(-1, 1, 257), t)
    part.patch("carpet", floor, Z, label="Molded carpet")
    # Forward returns stop at the back of the dashboard without locating a firewall.
    for sign in (-1, 1):
        u = np.linspace(269, 784, 79)
        p = carpet(sign * half_width(u), u)
        part.patch("sand", [p, p + [-sign * 6, 0, 83], p + [-sign * 23, 0, 214],
                            p + [-sign * 27, 0, 407]], -sign * X, label="Kick panel")
    return emit(part, "carpet")


def mat(driver):
    """Tapered unmarked mats. Passenger footwell has no driver's heel texture."""
    part = piece("Neutral floor mat")
    mid = 404
    axis = np.linspace(-1, 1, 72)
    t = np.linspace(0, 1, 137)[:, None]
    y = 438 + 652 * t + 22 * axis**8 * (1 - 2 * t)
    width = 223 - 57 * (1 - t)**2.1 - 9 * t**4
    x = mid + axis * width + 28 * (1 - t)**3
    # Build on the correct side of the floor before the final paired reflection.
    sign = 1 if driver else -1
    q = carpet(sign * x, y) * [sign, 1, 1] + 7.75 * Z
    part.patch("carpet", q, Z, label="Front mat")
    edge = np.vstack((q[0, :-1], q[:-1, -1], q[-1, :0:-1], q[:0:-1, 0]))
    part.patch("welt", [edge - 5.5 * Z, edge], ring=True, label="Mat binding")
    part.bead("welt", edge, 1.98, 10, label="Rolled mat edge")
    if driver:
        for sign in (-1, 1):
            for x0 in np.linspace(0, 139, 16):
                t = np.linspace(-1, 1, 47)
                p = carpet(mid + sign * (x0 + 13 * (1 - t**2)), 755 + (114 - 0.34 * x0) * t)
                part.pipe("welt", p + 8.1 * Z, 1.17, 9, label="Heel pad rib")
    return emit(part, "floorMat")


def sill():
    part = piece("Interior sill tread")
    frame = face_at([779, 1336, -32], X, Y)
    frame.key("Painted opening return", "paint", 0, 0, 146, 1354, 32, -34, -5, 6.1)
    frame.key("Sill molding", "dash", 0, 0, 94, 1260, 22, -11, 4.7, 5.1)
    for x in (-20, 15):
        for y in np.linspace(-477, 477, 33):
            frame.key("Tread pad", "trim", x, y, 28, 17, 5, 4.4, 6.73, 1.04)
            for z in (-4.2, 0, 4.2):
                frame.key("Non-slip rib", "dash", x, y + z, 21.8, 1.37, 0.58, 6.47, 7.04, 0.21)
    part.panel(frame)
    part.pipe("seal", [[830, 686, -15], [836, 1054, -17], [837, 1821, -12], [832, 1975, -10]],
              7.25, 21, step=5, label="Lower weatherstrip")
    return emit(part, "sill")


def quarter(part):
    """Section constrained to the rear hip and shoulder references at the provisional station."""
    _, station, h = seating(True)
    waist = C["rearHip"] / 2
    shoulder = C["rearShoulder"] / 2
    dz = np.array([-216, -152, -81, -25, 21, 76, 116, 151, 194, 230, 254, 284, 337, 379, 406, 495, 565])
    section = PchipInterpolator(h + dz,
        [656, 615, 598, 592, waist, 589, 605, 615, 677, 705, shoulder + 4, shoulder, 732, 748, 756, 780, 812])
    # Stations include SgRP and the four vertical limits to make section comparisons exact.
    y = np.unique(np.r_[np.linspace(2023, 2460, 85), station])
    belt = glass()[0](y)
    values = h + np.unique(np.r_[np.linspace(-196, 430, 89), dz[2:-2]])
    z = np.vstack((np.broadcast_to(values[:, None], (len(values), len(y))),
                   np.linspace(values[-1], belt[:, 2] - 19, 20)[1:]))
    offset = PchipInterpolator([2023, 2048, 2091, station, 2204, 2305, 2390, 2460],
                               [137, 105, 17, 0, 1, -32, -86, -117])

    def molding(y, z):
        # Recess the panel behind the separate grille. Its rolled lip
        # is the closest visible feature in the rear shoulder band.
        reach = np.clip((z - h - 175) / 62, 0, 1) * np.clip((h + 461 - z) / 57, 0, 1)
        nest = 39 * reach * np.clip((2351 - y) / 67, 0, 1)
        return section(z) + nest + offset(y) * (0.56 + 0.44 * np.clip((210 - z) / 155, 0, 1))

    x = molding(y, z)
    q = np.stack([x, np.broadcast_to(y, x.shape), z], axis=-1)
    part.patch("sand", q, -X, label="Rear armrest and quarter")
    part.patch("sand", [q[-1], q[-1] + [8, 0, 9], belt - [21, 0, 6]], Z, label="Quarter sill")
    part.pipe("seal", belt - [12, 0, 4], 5.34, 14, label="Rear glass seal")
    part.patch("sand", [q[:, 0], q[:, 0] + [24, -4, 0], q[:, 0] + [87, 6, 0]], -Y, label="Front edge")
    seam = sh.segmentize(sh.Polygon(rounded(2192, h - 20, 242, 101, 22, 20)), 3.0)
    path = sh.get_coordinates(seam)[:-1]
    part.bead("welt", np.c_[molding(*path.T) - 0.23, path], 0.82, 9, label="Lower panel seam")
    grille = sh.Polygon([(2076, h + 231), (2160, h + 216), (2295, h + 327),
                         (2298, h + 382), (2250, h + 398), (2083, h + 404), (2058, h + 374)])
    speaker(part, "Quarter grille", grille.buffer(-33).buffer(33), shoulder + 1.5, support=molding)
    # The seam on the carpeted side turns down beside the rear seat cushion.
    part.pipe("welt", q[19, :52], 1.48, 12, label="Panel reveal")


def webbing(part):
    x, y, z = seating(True)
    s = np.linspace(0, 1, 107)
    path = PchipInterpolator([0.0, 0.17, 0.38, 0.68, 0.91, 1],
        [[223, -6, -27], [239, 37, 62], [244, 81, 159],
         [250, 163, 303], [252, 236, 406], [251, 269, 444]], axis=0)(s) + [x, y, z]
    across = np.broadcast_to([45, 0, 0], path.shape)
    strap(part, path, across, "Resting rear belt")
    f = face_at(path[86], X, unit(0.54 * Y + Z))
    f.key("Rear latch grip", "sand", 0, 0, 59, 33, 6, -9, 9, 3)
    f.key("Rear latch tongue", "steel", 0, -35, 28.6, 43, 3.6, 5, 9, 0.93,
          holes=[rounded(0, -35, 16, 25, 2.5)])
    f.flat("Tongue opening shadow", "belt", rounded(0, -35, 16, 25, 2.5), 7.2)
    part.panel(f)
    part.block("sand", [x - 199, y, z + 32], [37, 51, 77], 7.1, label="Rear buckle")
    part.block("vermilion", [x - 199, y - 6, z + 69], [28, 24, 11], 3.8, label="Buckle release")


def build():
    part = piece("Neutral quarter trim")
    belt = piece("Exposed rear belts")
    quarter(part)
    webbing(belt)
    half = {**sill(), **emit(part, "quarterTrim"), **emit(belt, "rearBelt")}
    return {**lining(), **paired(half, left=mat(True), right=mat(False))}
