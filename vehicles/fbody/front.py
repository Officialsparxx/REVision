"""Domestic facelift fascia, standard black grille and the three distinct lamp housings."""

import numpy as np
import shapely as sh
from shapely import affinity

from vehicles.common.kit import ring_points
from vehicles.common.mesh import grid, join

from . import badges, shape
from .optics import FRONT, dome, mirror_bowl, prismatic, return_wall, shrink
from .panels import boundary, face, line, outline, paired, panel_area, rect

# Visible boundaries read from the fascia photos, in unrolled S and height Z.
# No inferred lens thickness, hinge movement, reflector focus or bulb location.
HEAD = outline([
    (-1372, 276), (-1360, 316), (-1337, 341), (-1300, 354), (-1204, 365),
    (-1100, 377), (-1000, 389), (-922, 397), (-869, 389), (-822, 366),
    (-802, 326), (-818, 292), (-862, 266), (-927, 249), (-1097, 230),
    (-1243, 220), (-1315, 225), (-1358, 245),
])
SIGNAL = outline([
    (-1174, 112), (-1165, 139), (-1134, 145), (-996, 150), (-855, 156),
    (-819, 154), (-804, 143), (-812, 117), (-861, 100), (-990, 88),
    (-1110, 83), (-1154, 88),
])
DUCT = outline([
    (-1201, -58), (-1152, -37), (-1034, 12), (-957, 35), (-910, 38),
    (-878, 25), (-863, -12), (-876, -46), (-933, -62), (-1050, -70), (-1159, -69),
])
MOUTH = outline([
    (shape.FRONT + u, z)
    for u, z in [
        (0, 160), (290, 158), (433, 156), (494, 151), (519, 133),
        (526, 89), (518, 19), (492, -20), (430, -38), (246, -43), (0, -47),
        (-246, -43), (-430, -38), (-492, -20), (-518, 19), (-526, 89),
        (-519, 133), (-494, 151), (-433, 156), (-290, 158),
    ]
])


def headlamp():
    """Black surround, silver backing, unequal reflectors and clear outer cover."""
    screen = shrink(HEAD, 0.083)
    inner, bulb_a = mirror_bowl(-1254, 289, 84, 54, tilt=3, facets=31, depth=45)
    outer, bulb_b = mirror_bowl(-1004, 313, 131, 64, tilt=13, facets=42, depth=49)
    return {
        "headReturn.paint": return_wall(HEAD, [(0, 0), (0.02, -2), (0.05, -9), (0.068, -18)], FRONT),
        "headRim.gloss": return_wall(HEAD, [(0.054, -14), (0.064, -5), (0.08, -2), (0.10, -6),
                                             (0.103, -67)], FRONT),
        "headBack.silver": face(shrink(HEAD, 0.10), -67, axis=FRONT),
        "highBeam.chrome": inner,
        "lowBeam.chrome": outer,
        "filaments.bulb": join([bulb_a, bulb_b]),
        "headCover.outerlens": dome(screen, -2, 7.5, FRONT),
    }


def park():
    lens = shrink(SIGNAL, 0.084)
    # Two different fields of ridges meet in the amber cover.
    first = lens.intersection(sh.box(-1200, 60, -997, 180))
    last = lens.intersection(sh.box(-997, 60, -765, 180))
    return {
        "signalLip.paint": return_wall(SIGNAL, [(0, 0), (0.03, -2), (0.05, -12), (0.07, -23)], FRONT),
        "signalSeal.seal": return_wall(SIGNAL, [(0.053, -15), (0.074, -8), (0.09, -9), (0.096, -24)], FRONT),
        "turn.signal": prismatic(first, -19, 5, 1.55, FRONT),
        "marker.signal": prismatic(last, -19, 9, 1.65, FRONT),
        "turnCover.citrine": dome(lens, -8, 4.2, FRONT, pitch=1.6),
    }


def fog():
    """Outboard lamp at the wide end of a long tapered, body-colored scoop."""
    center = -921, -10
    basin = affinity.scale(DUCT, xfact=0.79, yfact=0.79, origin=center)
    lamp = sh.Point(*center).buffer(33, quad_segs=46)
    bowl, bulb = mirror_bowl(*center, 27, 27, depth=21, facets=26, setback=72)
    # Front-facing returns narrow towards the lamp, not the middle of the duct.
    p = ring_points(sh.orient_polygons(DUCT), 427)
    wall = []
    for amount, setback in ((0, 0), (0.02, 1), (0.046, 5), (0.10, 19), (0.21, 65)):
        points = p + amount * (np.asarray(center) - p)
        wall.append(shape.skin(*points.T) - setback * FRONT)
    return {
        "scoop.paint": grid(wall, closed=True, flip=True),
        "scoopBack.trim": face(basin.difference(lamp), -65, step=2, axis=FRONT),
        "fogRim.gloss": return_wall(lamp, [(0, -65), (0.055, -63), (0.16, -66), (0.17, -77)], FRONT, pitch=1.2),
        "fog.chrome": bowl,
        "fogBulb.bulb": bulb,
        "fogCover.outerlens": dome(shrink(lamp, 0.13), -65, 4.6, FRONT, pitch=1.4),
    }


def grille():
    """10280356. Two banks of three ducts flank the recessed center inscription."""
    plate = shrink(MOUTH, 0.04)
    slots = []
    for sign in (-1, 1):
        for z, at, width in ((-2, 374, 182), (55, 385, 203), (112, 383, 193)):
            slots.append(rect(shape.FRONT + sign * at, z, width, 46, 21))
    letters = badges.camaro(shape.FRONT, 54, 1.02)
    cut = plate.difference(sh.union_all([*slots, letters]))
    lip = [(0, 0), (0.012, -0.4), (0.021, -2), (0.029, -7), (0.047, -18)]
    ducts = [(0, -18), (0.035, -19), (0.065, -22), (0.09, -29), (0.10, -57), (0.14, -88)]
    blades = []
    for x in (-1, 1):
        for height in (26.5, 83.5):
            s = shape.FRONT + x * np.linspace(185, 485, 160)
            z = np.full_like(s, height)
            fade = np.clip((np.abs(s - shape.FRONT) - 185) / 120, 0.05, 1)
            blades.append(line(s, z, -15.5, 2.7 * fade, 3.7 * fade))
    return {
        "grilleLip.paint": return_wall(MOUTH, lip, FRONT),
        "grille.trim": face(cut, -18, step=2.2, axis=FRONT),
        "camaro.gloss": face(letters, -21, step=1.25, axis=FRONT),
        "grilleVanes.trim": join(blades),
        "grilleDucts.trim": join([return_wall(slot, ducts, FRONT) for slot in slots]),
        "grilleOcclusion.liner": join([face(shrink(slot, 0.14), -88, axis=FRONT) for slot in slots]),
    }


def build():
    s = boundary(shape.FRONT, shape.FENDER)
    half = panel_area(s)
    for window in (MOUTH, HEAD, SIGNAL, DUCT):
        half = half.difference(window)
    # The bumper-to-fender joint runs up to the headlamp and back along the crease.
    side = np.linspace(-808, shape.FENDER, 105)
    _, belt, _ = shape.heights(side)
    vertical = np.linspace(1, 0, 90)
    seam = np.r_[-808 - 4 * vertical, side[1:]]
    h = np.r_[belt[0] + 145 * vertical, belt[1:]]
    parts = {
        "fascia.paint": face(half, step=3.2),
        "coverJoint.seal": line(seam, h, 0.1, 1.7, 0.65),
        **headlamp(), **park(), **fog(),
    }
    return {**paired(parts), **grille(), **badges.front()}
