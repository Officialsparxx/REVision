"""Separate right front or rear J65 comparison in the working-band frame.

Exterior casting relief is a visual study after L4692 and L4697. The discs
have no rotation in this frame. Neither bracket has an attachment pattern.
Keep the working faces and the replacement CAD as separate references.
"""

import argparse
from math import cos, pi, sin
from pathlib import Path

import numpy as np
import shapely as sh

from vehicles.common.kit import revolve
from vehicles.common.mesh import Mesh, grid, join, unit

from .brake_shape import arc, assessment, faces, pads
from .braking import AXLES, dimensions, metadata
from .profiles import centered, flat, move, rounded, slab


def rotate(mesh, matrix):
    """Rows of a proper, orthonormal change of basis."""
    return Mesh(mesh.p @ matrix, mesh.n @ matrix, mesh.t)


def radial(mesh, theta):
    c, s = cos(theta), sin(theta)
    return rotate(mesh, [[1, 0, 0], [0, c, -s], [0, s, c]])


def bridge_section(plan, low, high):
    """Wrap an X versus arc-length drawing on two precise cylindrical radii.

    Split the planar faces along generators. A single chord over the whole
    arch would hit the disc and would erase the recess in the middle.
    """
    radius = (low + high) / 2
    x0, y0, x1, y1 = plan.bounds
    plan = sh.orient_polygons(plan)
    rows = np.linspace(y0, y1, int((y1 - y0) / 2) + 2)
    pieces = []
    for a, b in zip(rows, rows[1:]):
        strip = sh.intersection(plan, sh.box(x0 - 1, a, x1 + 1, b), grid_size=0.0001)
        pieces.extend(part for part in sh.get_parts(strip) if part.area > 0)
    # The faces have identical boundaries, including the central opening.
    top = join(flat(piece, high) for piece in pieces)
    lower = Mesh(top.p - [high - low, 0, 0], top.n, top.t).flipped()
    # Union preserves split vertices on the perimeter but drops internal cuts.
    wall = sh.orient_polygons(sh.union_all(pieces, grid_size=0.0001))
    if wall.geom_type != "Polygon" or len(wall.interiors) != len(plan.interiors):
        raise ValueError("Unexpected bridge topology")
    surfaces = [top, lower]
    for ring in [wall.exterior, *wall.interiors]:
        xy = sh.get_coordinates(ring)[:-1]
        surfaces.append(grid([np.c_[np.full(len(xy), z), xy] for z in (low, high)],
                             flip=True, closed=True))
    mesh = join(surfaces)
    r, x, y = mesh.p.T
    c, s = np.cos(y / radius), np.sin(y / radius)
    p = np.c_[x, r * s, r * c]
    nr, nx, ny = mesh.n.T
    ny = ny * radius / r
    return Mesh(p, unit(np.c_[nx, nr * s + ny * c, nr * c - ny * s]), mesh.t)


def bridge(front):
    a = 94 if front else 55
    guide = sh.Polygon([
        (-55, -a + 12), (-28, -a), (40, -a + 3), (46, -a + 11),
        (46, a - 11), (40, a - 3), (-28, a), (-55, a - 12),
    ])
    aperture = sh.Polygon([(-16, -11), (20, -8), (29, -4), (29, 4), (20, 8), (-16, 11)])
    plan = rounded(guide, 6).difference(rounded(aperture, 3.6))
    return bridge_section(plan, 156.3, 167.2 if front else 165)


def ribs(front):
    """Four paired fins at the front. The rear has three tall and two short fins."""
    if front:
        ends = [(-71, 145), (-65, 164), (-56, 173), (-41, 175), (-6, 170), (2, 166),
                (-7, 161), (-48, 161), (-54, 143)]
        fins = [(sign * angle, 1.9, 0) for sign in (-1, 1) for angle in (0.116, 0.228, 0.34, 0.452)]
    else:
        ends = [(-76, 147), (-63, 170), (-55, 173), (-32, 169), (-24, 164), (-40, 160), (-57, 144)]
        fins = [(angle, 2.6, 0) for angle in (-0.115, 0, 0.115)]
        fins.extend([(-0.25, 3.4, -6), (0.25, 3.4, -6)])
    profile = rounded(sh.Polygon(ends), 2.1)
    shapes = []
    for angle, half, shift in fins:
        fin = slab(profile, -half, half)
        # (thickness, X, Z) to (X, -thickness, Z)
        fin = rotate(fin, [[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        shapes.append(radial(move(fin, z=shift), angle))
    return join(shapes)


def fingers(front, contact):
    """Convex top rim and two arched cutaways at front, one cutaway at rear."""
    span, radius = (88, 166.5) if front else (54, 164)
    edge = [(y, arc(radius, y)) for y in np.linspace(0, span, 51)]
    if front:
        edge += [(89, 135), (70, 105), (65, 100), (55.5, 100)]
        edge += [(37.5 + 18 * cos(t), 124 + 18 * sin(t)) for t in np.linspace(0, pi, 48)]
        edge += [(18.6, 100), (13.8, 99), (0, 99.2)]
    else:
        edge += [(50, 137), (44, 119), (39, 113), (23.5, 113),
                 (21.6, 119), (11.3, 141), (7, 143), (0, 143)]
    profile = centered(edge, 2.25)
    # Small crown in the exposed outer face. The backing-side face remains planar.
    skin = slab(profile, contact, 44)
    x, y, z = skin.p.T
    f = (x - contact) / (44 - contact)
    delta = 3.8 * (1 - (y / span) ** 2)
    p = np.c_[x + f * delta, y, z]
    nx, ny, nz = skin.n.T
    nx = nx / (1 + delta / (44 - contact))
    n = unit(np.c_[nx, ny + nx * 7.6 * f * y / span ** 2, nz])
    return Mesh(p, n, skin.t)


def turned(section, y, z, flip=True):
    return move(revolve(section, 144, flip=flip), y=y, z=z)


def piston_group(d, contact):
    two = d["Count"] == 2
    centers = [-d["PistonSpan"] / 2, d["PistonSpan"] / 2] if two else [0]
    z = 122.5 if two else 132
    parts = {}
    r = d["Piston"] / 2
    a = -contact
    for i, y in enumerate(centers):
        # Visible diameter and lip only. No bore length or seal contact inferred.
        cup = [(a - 15, 13), (a - 3, 13), (a - 1, 14), (a, 15),
               (a, r - 1), (a - 1, r), (a - 15, r)]
        mat = "trim" if two else "steel"
        parts[f"piston{i + 1}." + mat] = turned(cup, y, z, flip=False)
        boot = [(a - 3, r), (a - 2, r + 1), (a - 2, r + 2), (a - 4.5, r + 3),
                (a - 5, r + 4), (a - 3.8, r + 5.3), (a - 5, r + 6.8), (a - 7, r + 7)]
        parts[f"boot{i + 1}.seal"] = turned(boot, y, z, flip=False)
        end = -78 if two else -82
        profile = [(end, 26), (end + 0.8, 29.5), (end + 3.7, 32), (end + 12, 32.5),
                   (a - 9, 33.6), (a - 6, 32.1), (a - 6, 29)]
        barrel = turned(profile, y, z)
        cap = flat(sh.Point(y, z).buffer(26, quad_segs=36), end).flipped()
        parts[f"cylinder{i + 1}.cast"] = join([barrel, cap])
    return parts


def carrier(d, contact):
    """Outer and inner rails below the shoes. Omit unlocated mounting bores."""
    front = d["Count"] == 2
    a = d["PinSpan"] / 2
    z = 126 if front else 145
    stock = []
    for inside in (False, True):
        # Lower inboard arch drops below the piston bell. The narrow outer
        # bar follows the lower edges of the two friction blocks.
        if inside:
            center, height, rise = (86, 16, -7) if front else (91, 19, 1)
            lo, hi = -61, -43
        else:
            center, height, rise = (97, 5.8, -6.6) if front else (109, 6, -1)
            lo, hi = contact + 1, contact + 5
        b = center + rise
        edge = [(0, center), (a * 0.18, center - 1.5), (a * 0.44, b),
                (a - 21, b), (a - 13, b + 5), (a - 10, z + 11),
                (a + 8, z + 12), (a + 13, z + 4), (a + 11, b + 11),
                (a + 7, b + 3), (a - 6, b - height), (a * 0.52, b - height),
                (a * 0.2, center - height - 2), (0, center - height)]
        stock.append(slab(centered(edge, 3 if inside else 1.6), lo, hi))
    for sign in (-1, 1):
        # A bridge over the ring on each side, outside the sliding housing.
        bar = rounded(sh.box(-55, -12, contact + 6, 12), 4)
        stock.append(radial(bridge_section(bar, 155.1, 174), sign * np.arctan2(a, z)))
    return join(stock)


def guides(d):
    front = d["Count"] == 2
    z = 126 if front else 145
    centers = [-d["PinSpan"] / 2, d["PinSpan"] / 2]
    rubber, collars = [], []
    for y in centers:
        bellows = [(-57, 8.2), (-55.3, 9.3)]
        for i in range(4):
            x = -54.8 + i * 3.1
            bellows += [(x, 9.7), (x + 1.1, 10.3), (x + 2.2, 8.4)]
        bellows += [(-42.2, 8.6), (-41, 9.2), (-39.6, 9.2)]
        rubber.append(turned(bellows, y, z))
        # No guide bolt, seat or thread. The shallow end is a separate cover.
        collar = [(-78, 6.7), (-77.5, 7.1), (-76, 7.1), (-75.4, 9.2), (-74, 9.5),
                  (-72.6, 9.5), (-72.5, 8.3), (-63.2, 8.3)]
        collars.append(turned(collar, y, z))
        collars.append(flat(sh.Point(y, z).buffer(6.7, quad_segs=36), -78).flipped())
    return {"slideBoots.seal": join(rubber), "guideEnds.alloy": join(collars)}


def crossover(d):
    front = d["Count"] == 2
    a = d["PinSpan"] / 2
    z = 126 if front else 145
    band = centered([(0, z + 15), (a - 20, z + 14), (a + 4, z + 13),
                     (a + 10, z + 8), (a + 11, z - 5), (a + 4, z - 12),
                     (a - 16, z - 12), (a - 36, z - 13), (0, z - 15)], 4.5)
    if front:
        plate = rounded(sh.box(-51, 110, 51, 141), 8)
        base, inlet = -83, (-40, 125)
    else:
        plate = rounded(sh.Polygon([(-30, 144), (30, 144), (29, 131), (9, 113),
                                    (-9, 113), (-30, 128)]), 4)
        base, inlet = -87, (-19, 130)
    body = [slab(band, -72, -54), slab(plate, base, base + 10)]
    # An empty inlet without the temporary red plug seen on the vendor photos.
    y, level = inlet
    body.append(turned([(base + 1, 9.5), (base - 1.5, 9.5), (base - 2, 8.8),
                        (base - 2, 5.5), (base, 5)], y, level, flip=False))
    shadow = flat(sh.Point(y, level).buffer(5, quad_segs=36), base - 0.08).flipped()
    tip = [(-14, 0.6), (-13.8, 2.4), (-11, 4.7), (-7, 5.2),
           (-6, 6.2), (-3, 6), (-2, 4.6), (2, 4.6)]
    bleed = revolve(tip, 96, flip=True)
    if front:
        bleed = rotate(bleed, [[0, -1, 0], [1, 0, 0], [0, 0, 1]])
        bleed = move(bleed, -66, 80, 142)
    else:
        bleed = move(bleed, base, 18, 133)
    return {"rearCrossbar.cast": join(body), "inlet.trim": shadow, "bleedCover.seal": bleed}


def build(axle):
    d = dimensions(axle)
    front = d["Count"] == 2
    contact = d["Disc"] / 2 + d["Depth"] + d["Backing"]
    return {
        **faces(d), **pads(d),
        "housing.cast": bridge(front), "stiffeners.cast": ribs(front),
        "fingers.cast": fingers(front, contact),
        **piston_group(d, contact),
        "carrier.steel": carrier(d, contact),
        **guides(d), **crossover(d),
    }


def review(axle):
    info = metadata(axle)
    info.update(padCheck=assessment(axle),
                pose="Isolated right " + axle + ". Estimated. No installed angle or mounting bores.",
                conversion="Native float64 mm [X,Y,Z]. GLB float32 m [X,Z,-Y]. Original triangles.")
    return info


def write_comparison(axle, out):
    from .export import write

    info = review(axle)
    meshes = build(axle)
    if info != review(axle):
        raise ValueError("Source changed while building")
    return write(out, meshes, info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("axle", choices=AXLES)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    print(write_comparison(args.axle, args.out))
