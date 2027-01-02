"""Handed only through wheel placement. N96 crown and argent screw-on covers.

The smooth interior is deliberately unthreaded. The cover's visible height
and axial location are estimates, independent of nut seat or engagement.
See camaro.json for the two distinct thread callouts and the trim conflict.
"""

import numpy as np
import shapely as sh
from shapely import affinity

from vehicles.common.kit import revolve
from vehicles.common.mesh import Mesh, grid, join, unit
from vehicles.gp97.review.running_gear import valve as gp_valve

from .design import D, INCH
from .emblem import bowtie
from .profiles import flat

CAP = D["capSpan"] * INCH / 2
POCKET = 20.0
DISH = 32.5
START = 69.5


def cap_outline(centers):
    disk = sh.Point(0, 0).buffer(CAP, quad_segs=180)
    scallops = [sh.Point(c).buffer(POCKET + 1.8, quad_segs=54) for c in centers]
    return disk.difference(sh.union_all(scallops))


def hub_cover(centers):
    cap = cap_outline(centers)
    # Scallops leave the fastener ends exposed. Keep the visible edge reveal.
    surround = cap.difference(sh.Point(0, 0).buffer(DISH, quad_segs=96))
    buttons = []
    for theta in np.arange(D["lugs"]) * (2 * np.pi / D["lugs"]):
        yz = D["dimpleRing"] * np.array([np.sin(theta), np.cos(theta)])
        surround = surround.difference(sh.Point(yz).buffer(2.8, quad_segs=15))
        profile = [(89.3, 2.8), (89.22, 2.4), (88.96, 2.1), (88.7, 1.6), (88.56, 1), (88.54, 0.1)]
        dimple = revolve(profile, 60, flip=True)
        buttons.append(Mesh(dimple.p + np.r_[0, yz], dimple.n, dimple.t))
        buttons.append(flat(sh.Point(yz).buffer(0.1, quad_segs=15), 88.54))
    outline = sh.get_coordinates(sh.orient_polygons(cap).exterior)[:-1]
    side = grid([np.c_[np.full(len(outline), x), outline * scale]
                 for x, scale in ((81, 1.008), (88, 1.008), (88.7, 1.005), (89.3, 1))],
                closed=True, flip=True)
    ring = revolve([(89.3, DISH), (89.2, 32), (88.1, 31.6), (88, 30.1),
                    (90.45, 29.4), (91, 28.7)], 384, flip=True)
    field = flat(sh.Point(0, 0).buffer(28.7, quad_segs=96), 91)
    symbol = flat(affinity.scale(bowtie(), xfact=0.534, yfact=0.534, origin=(0, 0)), 91.28)
    return {
        "hubCap.alloy": join([side, flat(surround, 89.3), ring, field, *buttons]),
        "bowtie.lampred": symbol,
    }


def cover():
    """611-621 reference, one closed hex end with a ribbed socket and outer ring."""
    end, width = D["coverDepth"], D["coverFlats"]
    shoulder = end - 10.9
    socket = D["coverThread"] / 2
    # Coordinate 0 is the open inboard end. Model no retention or helical flanks.
    section = [
        (shoulder - 2, socket - 0.7), (1.5, socket - 0.7), (0, socket - 0.15),
        (0, socket + 0.85), (1.1, socket + 1.1), (12.0, socket + 1.1),
        (12.0, 15.4), (12.45, 15.96), (14.1, 15.96), (14.65, 15.41),
        (14.65, 13.8), (shoulder - 0.5, 13.8), (shoulder, 13.22), (shoulder, 9.16),
    ]
    sleeve = revolve(section, 144, flip=True)
    a = np.arange(6) * np.pi / 3
    hexagon = sh.Polygon(np.c_[np.cos(a), np.sin(a)] * (width - 1.6) / np.sqrt(3))
    # Round six corners while keeping exactly 19 mm between the parallel faces.
    hexagon = sh.orient_polygons(hexagon.buffer(0.8, quad_segs=15))
    q = sh.get_coordinates(hexagon.exterior)[:-1]
    rings = []
    for depth, k in ((shoulder - 0.22, 1), (end - 1.2, 1), (end - 0.3, 0.977), (end, 0.938)):
        rings.append(np.c_[np.full(len(q), depth), q * k])
    head = grid(rings, closed=True, flip=True)
    top = flat(affinity.scale(hexagon, xfact=0.938, yfact=0.938, origin=(0, 0)), end)
    ribs = []
    for theta in np.arange(12) * np.pi / 6:
        u = np.array([np.cos(theta), np.sin(theta)])
        v = np.array([-u[1], u[0]])
        yz = np.array([[12.96, -0.68], [13.8, -0.41], [13.97, 0], [13.8, 0.41], [12.96, 0.68]])
        ribs.append(grid([np.c_[np.full(len(yz), depth), yz @ np.stack((u, v))]
                          for depth in (1.6, 12.3)], flip=True))
    return join([sleeve, head, top, *ribs])


def valve_frame():
    """N96 pose only. Stem centerline points outboard and radially inward."""
    phi = -2 * np.pi / D["lugs"]
    radial = np.array([0, np.sin(phi), np.cos(phi)])
    tangent = np.array([0, np.cos(phi), -np.sin(phi)])
    tilt = np.deg2rad(D["stemTilt"])
    axis = np.array([np.cos(tilt), 0., 0.]) - radial * np.sin(tilt)
    center = [D["stemAxial"], 0, 0] + D["stemStation"] * radial
    return center, np.stack([axis, tangent, np.cross(axis, tangent)])


def valve():
    """Undo only the original GP97 placement. Keep its mesh and topology intact."""
    m = gp_valve()
    axis = unit(np.array([1., 0., 0.79]))
    tangent = np.array([0., 1., 0.])
    source = np.stack([axis, tangent, np.cross(axis, tangent)])
    p = (m.p - [76.55, 0, -197]) @ source.T
    end = D["stemLength"] * INCH
    if not np.allclose([p[:, 0].min(), p[:, 0].max()], [-1.4, end + 1.85], atol=1e-9, rtol=0):
        raise ValueError("Review 274288 master or original wheel placement")
    center, transform = valve_frame()

    def place(mesh):
        return Mesh(mesh.p @ transform + center, mesh.n @ transform, mesh.t)

    # The small glint between cap and neck and molded grips are independent layers.
    collar = revolve([(end - 8.05, 3.8), (end - 8, 3.93), (end - 7.65, 3.93)], 96, flip=True)
    flutes = []
    for angle in np.arange(32) * np.pi / 16:
        t = angle + np.linspace(-0.07, 0.07, 7)
        r = 5.03 + 0.27 * np.cos((t - angle) / 0.14 * np.pi)
        q = np.c_[np.cos(t) * r, np.sin(t) * r]
        flutes.append(grid([np.c_[np.full(len(q), end + x), q * scale]
                            for x, scale in ((-5.25, 0.95), (-4.95, 1), (1.1, 0.99), (1.36, 0.93))],
                           flip=True))
    return {
        "valve.274288.seal": place(Mesh(p, m.n @ source.T, m.t)),
        "capGrip.seal": place(join(flutes)),
        "neck.brass": place(collar),
    }


def trim(centers, crown):
    walls, covers = [], []
    master = cover()
    for center in centers:
        a = np.arange(144) * (2 * np.pi / 144)
        rays = np.c_[np.cos(a), np.sin(a)]
        edge = center + POCKET * rays
        rim = np.c_[crown(np.linalg.norm(edge, axis=1)), edge]
        inner = np.c_[np.full(len(a), 79), center + 17.4 * rays]
        floor = np.c_[np.full(len(a), 71), center + 16.4 * rays]
        shadow = np.c_[np.full(len(a), 70), center + 11 * rays]
        walls.append(grid([rim, inner, floor, shadow], closed=True, flip=True))
        covers.append(Mesh(master.p + np.r_[START, center], master.n, master.t))
    # Back the reveal around the scalloped cap. This is just a shadow surface.
    reveal = sh.Point(0, 0).buffer(CAP + 2, quad_segs=180)
    for c in centers:
        reveal = reveal.difference(sh.Point(c).buffer(17.5, quad_segs=36))
    walls.append(flat(reveal, 79))
    return {**hub_cover(centers), **valve(), "pockets.trim": join(walls), "covers.silver": join(covers)}
