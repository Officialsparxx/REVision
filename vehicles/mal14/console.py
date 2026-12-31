"""Asymmetric Malibu tunnel, drinks recesses, lever boots and padded lid.

All design stations are estimates in the body frame. The LS reference and
the overview in the owner's manual agree on the offset cup holders. No
mechanism, release travel or console-to-floor interface is inferred.
"""

import numpy as np
import shapely as sh

from .cabin_tools import Panel, beads, cushion, loft, rect, section
from .geometry import bell, mix, oval, rounded, span, xyz
from .indicia import legend
from .openings import polygon


def table(u, v, d=0):
    return xyz(-u, 1100 - v, 536 + 0.045 * v + d)


def cups(m, top):
    holes = []
    for i, (x, y, r) in enumerate(((58, 178, 46), (-54, -86, 51))):
        name = f"cup{i}"
        holes.append(polygon(oval(x, y, r - 0.9, r - 0.9)))
        top.circle(
            name,
            "satin",
            x,
            y,
            [(r + 2.7, -2), (r + 2, 1.5), (r + 0.5, 2.4), (r - 1.5, 2.3), (r - 2.8, 0.65), (r - 2.8, -3)],
            n=88,
            cap=False,
        )
        top.circle(
            name,
            "mat",
            x,
            y,
            [(r - 2.75, -2.5), (r - 3.5, -4), (r - 7, -67), (r - 9, -71), (r - 13, -73)],
            n=88,
        )
        top.arc(name, "gap", x, y, r - 16, -72.3, size=1, n=76)
        top.arc(name, "softEdge", x, y, r - 23, -72.2, size=0.7, n=76)
        # Soft raised ribs inside each well.
        for a in np.deg2rad(np.arange(4) * 90 + 45):
            u = span(-0.25, 0.25, 18) + a
            v = span(0, 1, 15)[:, None]
            rad = r - 2.85 - 4.5 * v - 5.6 * bell((u - a) / 0.13) * np.sin(np.pi * v)
            m.grid(
                "console",
                name,
                "control",
                table(x + rad * np.cos(u), y + rad * np.sin(u), -6 - 53 * v),
                paired=False,
                flip=True,
            )
    for i, (x, y, w, h) in enumerate(((58, 251, 89, 36), (-54, -3, 95, 36))):
        region = rect(x, y, w, h, 11)
        name = f"tray{i}"
        holes.append(region)
        top.edge(name, "soft", region, -29, 0)
        top.surface(name, "mat", region, -29)
        top.border(name, "satin", region, 0.4, 0.94)
        for j in range(-2, 3):
            top.stroke(name, "softEdge", [[x - 34, y + j * 5], [x + 34, y + j * 5]], -28.1, 0.9)
    return holes


def selector(m, top):
    x, y = -48, 157
    plate = rect(-54, 139, 99, 231, 36)
    well = rect(x, 139, 67, 200, 24)
    slot = rect(-92, 146, 16, 156, 7)
    top.inlay("range.surround", "polish", plate - well - slot, -3, 5)
    top.border("range.surround", "satin", plate, 1.2, 1.85)
    top.edge("range.boot", "gap", well, -6, 1)
    top.surface("range.boot", "under", well, -6)
    top.border("range.boot", "dark", well, 1.8, 2.1)
    top.inlay("range.indicator", "piano", slot, -6, 7)
    for i, ch in enumerate("PRNDM"):
        legend(top, "range.letter", ch, -92, 205 - i * 23, 1.65, 5.4, mat="marker" if i == 0 else "label")
    top.arc("range.letter", "steel", -92, 89, 4.31, 1.5, size=0.53, n=24)
    # Gather the gaiter around an upright stem. Allow the rear to drape
    # farther than the front, with angular pleats fading at the collar.
    c, s = section(120, 3.6)
    v = span(0, 1, 44)[:, None]
    a = np.arctan2(s, c)
    pleat = 1 + 0.133 * np.sin(np.pi * v) ** 0.85 * np.sin(9 * a + 4.5 * v + 0.62 * np.cos(7 * a))
    b = mix(34, 15, v**0.68) * pleat
    length = mix(99, 15, v**0.44) * pleat
    boot = table(x + c * b, 139 + 18 * v + s * length, -2 + v * 65)
    m.grid("console", "range.gather", "vinyl", boot, loop=True, paired=False, flip=True)
    for col in (36, 88):
        beads(m, "console", "range.seam", "softEdge", boot[:, col], 0.72, steps=18)
    top.circle("range.neck", "polish", x, y, [(17, 55), (18, 64), (17, 67), (13, 69), (13, 80)])
    cushion(
        m,
        "console",
        "range.grip",
        "leather",
        [
            (x, y, 72, 16, 17),
            (x, y, 80, 18, 20),
            (x, y, 104, 21, 22),
            (x, y, 117, 25, 26),
            (x, y, 128, 26, 28),
            (x, y, 137, 24, 27),
            (x, y, 143, 20, 23),
            (x, y, 146, 17, 19),
        ],
        frame=table,
        power=2.46,
    )
    cushion(
        m,
        "console",
        "range.bright",
        "satin",
        [
            (x, y, 135, 25, 28),
            (x, y, 142, 23, 25.5),
            (x, y, 146, 20, 22),
            (x, y, 148, 17, 20),
            (x, y, 149, 13, 16),
        ],
        frame=table,
        power=2.55,
    )
    top.pad("range.manual", "control", x, y, 25, 27, 150, r=8, height=3, bevel=1)
    for j, symbol in enumerate("+-"):
        top.pad("range.rocker", "softEdge", x, y + 6 - 12 * j, 22, 11, 151.4, r=3, height=2, bevel=1)
        legend(top, "range.mark", symbol, x, y + 6 - 12 * j, 151.9, h=4.8)
    return plate


def brake(m, top):
    slot = polygon(rounded([(13, 116), (113, 116), (120, -160), (13, -171)], 18))
    top.edge("lever.niche", "sideTrim", slot, 0, -65)
    top.surface("lever.niche", "mat", slot, -65)
    top.border("lever.niche", "titanium", slot, 0.89, 1.32)

    # Hand brake on passenger side, parked. Section u horizontal, v vertical.
    def frame(a, b, t):
        return table(69 + a, t, 23 + 0.22 * t + b)

    c, s = section(68, 2.46)
    rings = []
    for t, rx, rz in ((-168, 38, 47), (-139, 37, 38), (-104, 24, 29), (-79, 20, 21), (-67, 18, 19)):
        rings.append(frame(c * rx, s * rz, t))
    loft(m, "console", "lever.boot", "vinyl", rings, [0, -1, 0], flip=True)
    cushion(
        m,
        "console",
        "lever.handle",
        "control",
        [
            (0, 0, -76, 18, 18),
            (0, 0, -73, 20, 20),
            (0, 0, -60, 19, 18),
            (0, 0, 51, 14, 16),
            (0, 0, 69, 15, 17),
            (0, 0, 75, 13, 14),
        ],
        power=2.64,
        frame=frame,
        front=[0, -1, 0],
    )
    cushion(
        m,
        "console",
        "lever.button",
        "satin",
        [(0, 2, 74, 9, 9), (0, 2, 80, 9, 9), (0, 2, 84, 7, 7)],
        power=2.3,
        frame=frame,
        front=[0, -1, 0],
    )
    return slot


def armrest(m):
    # Soft upper shell is interchangeable with trim-specific upholstery.
    c, s = section(112, 5.4)
    frame = np.array(
        [
            (1440, 573, 114, 142),
            (1440, 586, 121, 149),
            (1435, 593, 122, 151),
            (1434, 611, 121, 150),
            (1433, 622, 116, 146),
            (1433, 629, 109, 136),
            (1433, 632, 101, 125),
            (1433, 634, 74, 102),
        ]
    )
    rings = [xyz(c * w, y + s * depth, z - 7.3 * s) for y, z, w, depth in frame]
    loft(m, "console", "rest.pad", "titanium", rings, [0, 0, 1], flip=True)
    m.bead("console", "rest.edge", "sideTrim", rings[2], 1.76, closed=True, paired=False)
    p = np.vstack([rings[5], rings[5][0]]) + [0, 0, 0.78]
    beads(m, "console", "rest.pipe", "thread", p, 0.52, steps=163)
    cushion(
        m,
        "console",
        "rest.can",
        "sideTrim",
        [
            (0, 1406, 280, 123, 176),
            (0, 1434, 397, 125, 156),
            (0, 1440, 567, 124, 154),
            (0, 1440, 578, 118, 146),
        ],
        power=5.9,
    )
    cushion(
        m, "console", "rest.break", "gap", [(0, 1440, 554, 119, 146), (0, 1440, 583, 118, 144)], power=5.6
    )


def console(m):
    # Base with a continuous outer shell and a rolled upper lip. Deep wells
    # continue into the empty section below the trim plate.
    ins = polygon(rounded([(-133, 354), (133, 354), (117, -176), (-117, -176)], 18))
    top = Panel(m, "console", table)
    body = ins.buffer(8)
    top.edge("tunnel.return", "sideTrim", body, -251, -5)
    top.inlay("tunnel.return", "sideTrim", body - ins, -6, 5)
    top.border("tunnel.roll", "sideTrim", body, -5, 4.18)
    top.border("tunnel.edge", "brushed", ins, -1, 1.66)
    holes = cups(m, top)
    holes.extend((selector(m, top), brake(m, top)))
    top.surface("tunnel.top", "satin", ins - sh.union_all(holes), 0, 4.7)
    top.surface("tunnel.under", "mat", body, -251, 12)
    armrest(m)
    with m.choice("accessory", "outlet"):
        # Electronics and Entertainment. Cover closed, manual p. 5-6.
        q = Panel(m, "console", lambda u, v, d: xyz(-u, 1591 + d, 442 + v))
        q.pad("ac.surround", "piano", 0, 0, 73, 74, 3, r=7, height=13)
        q.pad("ac.cover", "softEdge", 0, -7, 62, 48, 5, r=3, height=4)
        q.pad("ac.release", "soft", 0, 23, 66, 10, 7, r=4, height=6)
        q.dots("ac.lamp", "softEdge", [(0, 44)], 3.31, 6, n=18)
