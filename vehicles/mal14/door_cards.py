"""Interior panels, stationary pulls, pockets and switches.

Catalog transverse room is only a guide for the drawings. True standards
datums, measurement planes and unloaded locations are unknown. Separate
the visual cards from the stock exterior and from any future door inner.
"""

import numpy as np
import shapely as sh

from .applications import MM, value
from .cabin_tools import Panel, beads, section
from .form import center_cut, edge, front_cut, rear_cut, shoulder
from .geometry import bell, bezier, ease, mix, outline, rounded, span, xy, xyz
from .openings import polygon

HIP = np.array([value(k + "Hip", "in") * MM / 2 for k in ("front", "rear")])
TOP = np.array([value(k + "Shoulder", "in") * MM / 2 for k in ("front", "rear")])


def panel(y, z, d=0):
    ratio = ease((y - 1490) / 190)
    low = mix(*HIP, ratio)
    high = mix(*TOP, ratio)
    x = mix(low, high, ease((z - 501) / 364)) + 22 * bell((z - 361) / 94)
    x += 23 * ease((793 - y) / 166) + 14 * ease((y - 2216) / 139)
    x -= 8 * bell((z - 738 - 43 * ratio) / 33)
    x += 15 * ease((z - edge(y) + 47) / 44)
    return xyz(x - d, y, z)


def shell(m, back):
    low, high = (center_cut, rear_cut) if back else (front_cut, center_cut)
    first, last = (1564, 2760) if back else (407, 1629)
    name = "aft" if back else "fore"
    layer = "rearCards" if back else "frontCards"
    z = span(292, 1120, 128)
    y = span(first, last, 127)
    skin = polygon(np.vstack((xy(low(z) + 8, z), xy(high(z) - 8, z)[::-1])))
    belt = polygon(np.vstack((xy(y, edge(y)), [last, 249], [first, 249])))
    skin = skin.intersection(belt)
    a = Panel(m, layer, panel, paired=True, flip=True)
    # Return to glass, exterior and sill. Keep the two sides separate.
    s, h = outline(skin, 6).T
    cap = panel(s, h)
    end = shoulder(s)[..., 0] - 7
    t = span(0, 1, 12)[:, None]
    outer = xyz(mix(cap[:, 0], end, t), s, h + 4 * np.sin(np.pi * t))
    m.grid(layer, name + ".ledge", "titanium", outer, loop=True)
    m.bead(layer, name + ".lip", "titanium", cap, 3.12, closed=True)
    m.bead(layer, name + ".seal", "soft", outer[-1] - [1, 0, 2.2], 4.6, closed=True)
    # Pockets recessed into the card. Returns use the same cut.
    if back:
        tray = polygon(rounded([(1722, 582), (2065, 609), (2103, 506), (2008, 415), (1853, 386)], 34))
        speaker = polygon(rounded([(1607, 354), (1786, 355), (1714, 534), (1605, 534)], 43))
        seam = bezier(
            (1576, 796),
            (1705, 794, 2041, 783, 2242, 768),
            (2197, 892, 2151, 920, 2082, 940),
            (1873, 966, 1672, 978, 1575, 978),
        )
    else:
        tray = polygon(
            rounded([(762, 583), (1164, 586), (1188, 471), (1117, 418), (914, 404), (849, 361)], 38)
        )
        speaker = polygon(rounded([(550, 358), (708, 363), (779, 520), (550, 521)], 42))
        seam = bezier(
            (728, 761),
            (913, 747, 1283, 739, 1479, 735),
            (1453, 830, 1416, 852, 1320, 874),
            (1169, 913, 797, 925, 648, 906),
        )
    if not skin.contains(tray) or not skin.contains(speaker):
        raise ValueError("Check door cut")
    a.surface(name + ".card", "titanium", skin - tray, 0, 7.5)
    a.surface(name + ".pocket", "sideTrim", tray, -66, 7)
    a.edge(name + ".pocket", "sideTrim", tray, 0, -66, 5)
    a.border(name + ".pocket", "titanium", tray, 1.1, 3.7)
    middle = polygon(seam).intersection(skin.buffer(-1))
    a.inlay(name + ".inset", "sideTrim" if back else "soft", middle, 0, 10, 6)
    a.border(name + ".inset", "sideTrim" if back else "soft", middle, 8.1, 3.72)
    # Grilles are visual perforation marks, with no implied speaker driver.
    a.inlay(name + ".grille", "sideTrim", speaker, 0, 3.1, 6)
    a.border(name + ".grille", "sideTrim", speaker, 2.87, 1.41)
    x0, y0, x1, y1 = speaker.bounds
    u, v = np.meshgrid(np.arange(x0, x1, 5.4), np.arange(y0, y1, 4.64))
    u[::2] += 2.7
    ok = sh.contains_xy(speaker.buffer(-5), u, v)
    a.dots(name + ".perforations", "softEdge", np.c_[u[ok], v[ok]], 1.52, 3.49, n=6)
    if not back:
        for z, material, r in [
            (797, "softEdge", 2.36),
            (813, "polish", 3.4),
            (832, "softEdge", 1.89),
            (847, "softEdge", 1.5),
        ]:
            y = span(705, 940, 57)
            m.bead(layer, "fore.flash", material, panel(y, z - 5 * (y - 710) / 218, 12), r)
    latch(a, back, name)
    arm(m, back, layer, name)


def latch(p, back, name):
    y, z = (1794, 868) if back else (1058, 829)
    shape = polygon(rounded([(y - 123, z - 48), (y + 92, z - 37), (y + 122, z + 49), (y - 88, z + 46)], 25))
    recess = polygon(rounded([(y - 75, z - 26), (y + 76, z - 18), (y + 94, z + 31), (y - 59, z + 31)], 12))
    p.inlay(name + ".pull", "soft", shape - recess, 9, 12)
    p.border(name + ".pull", "soft", shape, 17, 6.72)
    p.inlay(name + ".pull", "gap", recess, 9, 3)
    p.border(name + ".ring", "brushed", recess, 18.2, 2.15)
    # Chrome lever and its dark pivot pad.
    lever = polygon(
        rounded(
            [
                (y - 65, z - 17),
                (y + 58, z - 13),
                (y + 65, z - 2),
                (y - 25, z + 1),
                (y - 37, z + 16),
                (y - 54, z + 16),
            ],
            6,
        )
    )
    p.inlay(name + ".handle", "polish", lever, 11, 17)
    p.border(name + ".handle", "polish", lever, 27.9, 1.94)
    p.pad(name + ".pivot", "control", y - 46, z + 9, 31, 23, 17, r=6, height=6)
    if not back:
        for dz in (-10, 10):
            p.pad(name + ".lock", "control", y - 81, z + dz, 17, 18, 24, r=5, height=6)
            p.pad(name + ".lock", "label", y - 81, z + dz - 2, 5, 4, 24.65, r=0.92, height=1)
            p.arc(
                name + ".icon",
                "label",
                y - 81,
                z + dz,
                2.26,
                24.7,
                start=0,
                end=154 if dz < 0 else 219,
                size=0.45,
                n=14,
            )


def lip(t, back):
    return (
        (672 if back else 642)
        + (73 if back else 84) * (1 - ease((t + 0.13) / 0.56))
        - 6 * bell((t - 0.51) / 0.22)
    )


def arm(m, back, layer, name):
    y0, y1 = (1740, 2220) if back else (893, 1514)
    # Padded rail with full top, return to the door and bound edges.
    t = span(0, 1, 128)[:, None]
    c, s = section(68, 3.69)

    def bar(t, c, s):
        width = (58 if back else 62) * (1 - 0.42 * t - 0.17 * t**8 - 0.42 * (1 - t) ** 12)
        r = 31 - 7 * t - 9 * t**16 - 10 * (1 - t) ** 15
        y = mix(y0, y1, t)
        return xyz(675 + width * c + 17 * t, y, lip(t, back) + s * r)

    q = bar(t, c, s)
    m.grid(layer, name + ".rest", "titanium", q, loop=True, flip=False)
    m.cap(layer, name + ".rest", "titanium", q[0], [0, -1, 0])
    m.cap(layer, name + ".rest", "titanium", q[-1], [0, 1, 0])
    for sign in (-1, 1):
        path = bar(t.ravel(), sign, 0)
        m.bead(layer, name + ".welt", "sideTrim", path, 1.76)
        beads(m, layer, name + ".seam", "thread", path + [0, 0, 5], 0.61, steps=80, paired=True)
    curve = bar(t.ravel(), -0.51, -0.965)
    m.bead(layer, name + ".base", "sideTrim", curve, 7.7)
    # Left-front master switch bank and rotary control. One rocker for
    # every other door. Move the cluster with the slope of the hand rest.
    for side in (-1, 1):
        master = side == 1 and not back

        def local(u, v, d, side=side):
            y = y0 + 117 - v
            t = (y - y0) / (y1 - y0)
            return xyz(side * (668 - u), y, lip(t, back) + d)

        p = Panel(m, layer, local, flip=side < 0)
        part = name + (".left" if side > 0 else ".right")
        p.pad(part + ".insert", "sideTrim", 0, 0, 61, 160 if master else 109, 32, r=22, height=14, bevel=3)
        p.pad(part + ".bank", "piano", 0, -11, 49 if master else 31, 90 if master else 39, 34, r=9, height=5)
        if master:
            p.circle("left.mirror", "soft", 0, 56, [(19, 28), (19, 34), (16, 36), (13, 36)])
            p.circle("left.mirror", "control", 0, 56, [(14, 33), (13, 42), (11, 44), (9, 44)])
            p.arc("left.index", "softEdge", 0, 56, 10, 44.12, size=0.54, n=28)
            p.dots("left.mark", "label", [(0, 71), (-15, 56), (15, 56)], 1.21, 36.3, n=10)
        buttons = [(-11, -28), (-11, 8), (11, -28), (11, 8)] if master else [(0, -11)]
        for x, y in buttons:
            p.pad(part + ".switch", "control", x, y, 19, 29, 38, r=3, height=6, bevel=1.41)
            p.pad(part + ".rib", "soft", x, y - 10, 19, 6, 40.1, r=2, height=5, bevel=1.57)
            p.stroke(
                part + ".legend",
                "label",
                np.array([(-3, 1), (-3, 6), (3, 6), (3, 1)]) + [x, y],
                38.56,
                0.54,
                closed=True,
            )


def door_cards(m):
    shell(m, False)
    shell(m, True)
