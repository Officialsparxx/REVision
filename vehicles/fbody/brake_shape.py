"""J65 working bands and a right-hand pad set for isolated comparison.

A dimensioned 1999 axial stack and replacement outline guides. Contact
at the two reference planes is a construction convention only. No
clearance or axial placement in the wheel is implied. See braking.json.
"""

from math import sqrt

import numpy as np
import shapely as sh
from shapely import affinity

from vehicles.common.kit import revolve
from vehicles.common.mesh import join

from .braking import dimensions
from .profiles import centered, slab


def arc(radius, y):
    return sqrt(radius * radius - y * y)


def lining(d):
    """Tapered ends. Interpret nominal length as a tangent span, pending a drawing."""
    half = d["Length"] / 2
    outer = d["Working"] / 2
    inner = outer - d["Width"]
    # The swept radius bounds the active lining, including the end relief.
    front = d["Count"] == 2
    floor = inner - (5.55 if front else 6.1)
    end = arc(outer, half)
    points = [(y, arc(outer, y)) for y in np.linspace(0, half * 0.9, 76)]
    limit = sqrt(inner * inner - floor * floor)
    points += [(half, end - 3.0), (half, floor + (12 if front else 10)),
               (half - 5.5, floor + (8.7 if front else 5.8)), (max(half * 0.72, limit + 1), floor)]
    points += [(y, arc(inner, y)) for y in np.linspace(limit, 0, 41)]
    shape = centered(points, 1.4)
    return shape


def plate(d, inboard):
    """Steel shoe envelope constrained by HB249 or HB250. Ears are provisional."""
    h = d["InnerHeight" if inboard and "InnerHeight" in d else "Height"]
    front = d["Count"] == 2
    a = d["Span"] / 2
    upper = d["Working"] / 2 + (5.4 if front else 4.15)
    floor = upper - h
    end = a - (11.7 if front else 10.2)
    r = d["Working"] / 2 + 1.1
    points = [(0, upper), (7.5, upper), (10, r + 0.2)]
    points += [(y, arc(r, y)) for y in np.linspace(12, end, 76)]
    if front:
        points += [
            (a - 7, 124.4), (a - 1.4, 124.4), (a - 1.4, 112.7),
            (a - 4, 111.4), (a - 4, 108.5), (a, 108.5), (a, 99.3),
            (a - 8.4, 99.3), (a - 12, 103.0), (a - 17, 96.3),
            (52, floor), (34.8, floor), (24, 96.3), (11, 98.5), (0, 99.2),
        ]
    else:
        points += [
            (a - 6.0, 142), (a, 142), (a, 131.6), (a - 4.3, 131.6),
            (a - 4.3, 126), (a, 126), (a, 120.2), (a - 9, 120.2),
            (a - 12, 115), (37.5, 111.5),
        ]
        if inboard:
            points += [(31, 111), (21, 107), (13, floor + 2), (5, floor), (0, floor)]
        else:
            points += [(33, floor), (23, 112), (10, 115.5), (0, 116.5)]
    profile = centered(points, 0.92)
    # Remove small envelope loss from rounding at the two short tabs.
    y0, z0, y1, z1 = profile.bounds
    profile = affinity.scale(profile, xfact=d["Span"] / (y1 - y0), yfact=h / (z1 - z0),
                             origin=(0, upper))
    return affinity.translate(profile, yoff=upper - profile.bounds[-1])


def faces(d):
    """Four surfaces per axle contribute to swept area. Show the two here."""
    outer, inner = d["Working"] / 2, d["Inner"] / 2
    t = d["Disc"] / 2
    return {
        "band.outboard.steel": revolve([(t, inner), (t, outer)], 960),
        "band.inboard.steel": revolve([(-t, inner), (-t, outer)], 960, flip=True),
    }


def pads(d):
    base = lining(d)
    # Narrow relief through the working portion of the pad, ending before the shoe.
    slot = sh.box(-1.1, 0, 1.1, d["Working"])
    lands = base.difference(slot)
    parts = {}
    for sign, label in ((-1, "inboard"), (1, "outboard")):
        x0 = sign * d["Disc"] / 2
        x1 = x0 + sign * d["Depth"]
        bottom = x1 - sign * 1.5
        parts[label + ".lining.trim"] = join([slab(lands, x0, bottom), slab(base, bottom, x1)])
        parts[label + ".shoe.steel"] = slab(plate(d, sign < 0), x1, x1 + sign * d["Backing"])
    return parts


def assessment(axle):
    """Report gross and grooved plan areas independently of the GM calculations."""
    d = dimensions(axle)
    base = lining(d)
    net = base.difference(sh.box(-1.1, 0, 1.1, d["Working"]))
    # These are left out of shaping. GM 1999 sheet 12A, cm² per axle.
    gross, effective = (274.2, 262.4) if axle == "front" else (111.2, 111.2)
    return {
        "method": "Four pad planforms per axle. Earlier GM areas held out. Slot estimated. No wear.",
        "gross_cm2": base.area * 4 / 100,
        "gross1999_cm2": gross,
        "withSlot_cm2": net.area * 4 / 100,
        "effective1999_cm2": effective,
        "slotWidthEstimate_mm": 2.2,
        "limits": "Includes neither chamfer loss nor a functional pressure distribution.",
    }
