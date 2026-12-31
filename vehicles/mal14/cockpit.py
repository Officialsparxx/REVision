"""Transverse instrument panel, driver hood and lower fascia.

The outer stations meet the windshield and front side trim. These are
shape controls taken from photos, without structural or joining data.
"""

import numpy as np

from .cabin_tools import Panel, beads
from .form import lower_glass
from .geometry import bell, ease, graph, mix, rounded, span, xyz
from .openings import polygon
from .steering import DRIVER

WIDTH = 762
Y = graph(
    (410, 499),
    (511, 605),
    (624, 696),
    (689, 727),
    (743, 724),
    (782, 709),
    (813, 694),
    (857, 697),
    (883, 709),
    (906, 694),
    (946, 641),
)
X_SHAPE = graph((0, -13), (112, -39), (196, -17), (306, -3), (488, 0), (618, -4), (762, -14))


def panel_level(x):
    return X_SHAPE(abs(x))


def front(u, v, d=0):
    x = -u
    # The thin band between upper and lower pads bends around the stack
    # and sweeps outwards. Set the radio and instrument openings back.
    pull = 87 * bell((x / 161) ** 2) + 99 * bell(((x - DRIVER) / 196) ** 3) * ease((v - 595) / 162)
    y = Y(v) + 20 * bell((abs(x) - 595) / 252) + 13 * bell((abs(x) - 155) / 90) - pull
    z = v + panel_level(x) * (0.5 + 0.5 * ease((v - 530) / 240))
    return xyz(x, y + d, z)


def brow(x, t):
    cowl = lower_glass(False, x / lower_glass(False, 1)[0])
    lip = front(-x, 886)
    y = mix(cowl[..., 1] - 3, lip[..., 1], t)
    z = mix(cowl[..., 2] - 22, lip[..., 2], t**1.66)
    z += 19.5 * np.sin(np.pi * t) - 16 * bell((t - 0.08) / 0.075)
    z += 15 * bell(x / 195) * ease(t / 0.51)
    z -= 15 * bell(x / 195) * ease((t - 0.72) / 0.28)
    return xyz(x, y, z)


def top(m):
    u = span(-WIDTH, WIDTH, 216)
    t = span(0, 1, 79)[:, None]
    m.grid("dash", "ip.top", "slate", brow(u, t), [0, 0, 1], paired=False)
    for tag, material, lo, hi, steps in [
        ("bottom", "soft", 408, 578, 23),
        ("base", "slate", 578, 658, 21),
        ("lower", "slate", 658, 781, 27),
        ("stripe", "piano", 781, 857, 20),
        ("lip", "slate", 857, 886, 17),
    ]:
        p = front(-u, span(lo, hi, steps)[:, None])
        m.grid("dash", "ip." + tag, material, p, [0, 1, 0], paired=False)
    for v, r, shade in [
        (658, 2.6, "gap"),
        (780, 3.1, "soft"),
        (787, 2, "softEdge"),
        (803, 1.5, "brushed"),
        (813, 3.61, "polish"),
        (819, 0.84, "ice"),
        (837, 1.6, "softEdge"),
        (850, 2.6, "soft"),
        (856, 2.89, "gap"),
    ]:
        m.bead("dash", "ip.sweep", shade, front(-u, v, 2), r, paired=False)
    # Stitches on the curved upper lip on dressed interiors.
    with m.choice("rimCover", "wrapped"):
        for x in [span(-723, -150, 90), span(611, 733, 22)]:
            beads(m, "dash", "ip.stitch", "thread", front(-x, 871, 1.6), 0.61, steps=int(np.ptp(x) / 6))
    c = lower_glass(False, u / lower_glass(False, 1)[0])
    shelf = np.stack([brow(u, 0), c - xyz(0, 5, 1.1)])
    m.grid("dash", "ip.screenSeal", "seal", shelf, [0, 1, 0], paired=False)

    # Defrost grilles on the upper pad, with louver leading edges.
    def deck(x, v, d):
        return brow(x, 0.604 - v / 269) + xyz(0, 0, d)

    p = Panel(m, "dash", deck, paired=True, flip=True)
    triangular = polygon(rounded([(588, 9), (657, 48), (720, 14), (687, -31)], 21))
    p.inlay("ip.demister", "soft", triangular, -0.21, 2.3)
    p.border("ip.demister", "softEdge", triangular, 1.7, 2.32)
    q = triangular.buffer(-6)
    p.surface("ip.demister", "gap", q, 2.18)
    for x, v, r in [(624, 10, 17), (650, 12, 35), (677, 8, 38), (698, 10, 21)]:
        a = span(-0.49, 0.49, 18)
        m.bead("dash", "ip.flute", "softEdge", deck(x + a * 19, v + r * a, 4), 2.09)
    # Upper defogger opening and light sensor at the windshield center.
    for v in [0.205, 0.221, 0.237]:
        m.bead("dash", "ip.defog", "gap", brow(span(-555, 555, 180), v) + [0, 0, 0.8], 1.91, paired=False)
    sensor = Panel(m, "dash", lambda u, v, d: brow(-u, 0.27 - v / 285) + xyz(0, 0, d))
    sensor.surface(
        "ip.center", "softEdge", polygon(rounded([(-107, 18), (107, 18), (69, -42), (-69, -42)], 19)), 3
    )
    sensor.circle("ip.cell", "black", 0, -8, [(15, 1), (14, 6), (11, 10), (6, 12)], n=40)


def hood(m):
    # A padded visor in front of the two separate recessed clocks.
    u = span(-1, 1, 115)
    v = span(0, 1, 63)[:, None]
    x = DRIVER + 222 * u
    peak = 987 - 45 * u**2 - 74 * abs(u) ** 8
    end = xyz(x, 801 - 61 * u**4, peak)
    start = brow(x, 0.156) - [0, 0, 26]
    line = mix(start, end, v[..., None])
    line[..., 2] += np.sin(v * np.pi) * 40
    line[..., 2] -= 72 * abs(u) ** 12 * (1 - v)
    m.grid("cluster", "ip.hood", "slate", line, [0, 0, 1], paired=False)
    a = span(0, np.pi, 16)[:, None]
    lead = end + xyz(0, 17 * np.sin(a), 12 * (np.cos(a) - 1))
    m.grid("cluster", "ip.hood", "slate", lead, [0, 1, 0], paired=False)
    shell = end - [0, 0, 24]
    m.grid("cluster", "ip.hood.trim", "soft", np.stack([shell, shell - [0, 89, 0]]), [0, 0, -1], paired=False)
    m.bead("cluster", "ip.hood.trim", "soft", shell, 2.06, paired=False)
    for side in (1, -1):
        corner = 0 if side < 0 else -1
        p = line[:, corner]
        q = p - [side * 16, 29, 88]
        m.grid("cluster", "ip.hood.side", "slate", np.stack([p, q]), [side, 0, 0], paired=False)
        r = shell[corner]
        m.grid(
            "cluster",
            "ip.hood.wall",
            "soft",
            np.stack(
                [np.stack([r, r - [side * 31, 40, 66]]), np.stack([r - [0, 95, 0], r - [side * 31, 110, 90]])]
            ),
            [-side, 0, 0],
            paired=False,
        )
    back = mix(743 + 29 * u**10, peak - 12, v)
    m.grid("cluster", "ip.mask", "soft", xyz(x, 643 - 0.12 * (back - 860), back), [0, 1, 0], paired=False)


def instruments(m):
    p = Panel(m, "dash", front)
    # Passenger glove compartment lower lid, open lip and release recess.
    door = polygon(rounded([(167, 649), (695, 649), (655, 493), (253, 493)], 26))
    p.inlay("ip.glove", "slate", door, -6, 12, 5.7)
    p.border("ip.glove", "gap", door, 6.1, 1.65)
    handle = polygon(rounded([(287, 625), (391, 625), (375, 592), (278, 592)], 7))
    p.inlay("ip.handle", "soft", handle, 5, 5)
    p.border("ip.handle", "softEdge", handle, 9, 1.67)
    p.stroke("ip.handle", "slate", [(293, 616), (374, 616)], 12, 4)
    p.pad("ip.fuseDoor", "softEdge", -603, 594, 119, 55, 3, r=10, height=7, bevel=2)
    p.border(
        "ip.fuseDoor",
        "gap",
        polygon(rounded([(-664, 562), (-542, 562), (-542, 624), (-664, 624)], 9)),
        3,
        1.37,
    )
    # Outer registers and knurled thumb wheels.
    for side in (-1, 1):
        x = 659 * side

        def register(u, v, d, side=side):
            return front(u, v, d + 6.2 + 12 * bell((-u - 612) / 69))

        q = Panel(m, "dash", register)
        vent = polygon(rounded([(x - 66, 787), (x + 66, 787), (x + 66, 854), (x - 66, 854)], 8))
        q.inlay("ip.vent", "gap", vent, -6, 7)
        q.border("ip.vent", "soft", vent, 1, 2.95)
        for z in [794, 806, 818, 830, 842]:
            u = span(-62, 62, 20) + x
            m.bead(
                "dash",
                "ip.grate",
                "polish" if z == 818 else "softEdge",
                register(u, z, 4),
                2.64 if z == 818 else 1.75,
                paired=False,
            )
        q.pad("ip.vent.move", "control", x - side * 25, 820, 6, 56, 7, r=2, height=14)
        q.pad("ip.vent.slot", "control", x + side * 75, 819, 19, 55, 7, r=3, height=12)
        q.pad("ip.vent.roll", "softEdge", x + side * 75, 819, 11, 40, 12, r=5, height=9)
        for y in range(806, 835, 5):
            q.pad("ip.vent.tread", "soft", x + side * 75, y, 11, 2.5, 13, r=0.91, height=3)
    # Left-hand lighting control and dimmer.
    p.circle("ip.switch", "soft", -653, 721, [(45, -12), (43, 7), (38, 11), (27, 10)])
    p.circle("ip.rotary", "polish", -653, 721, [(27, 6), (27, 15), (25, 16), (22, 14)])
    p.circle("ip.rotary", "control", -653, 721, [(22, 14), (22, 24), (20, 26), (17, 27)])
    p.pad("ip.index", "label", -653, 736, 2.3, 5, 27.45, r=0.64, height=1)
    t = np.deg2rad(span(29, 148, 4))
    p.dots("ip.switch", "label", np.c_[-653 + 32 * np.cos(t), 721 + 32 * np.sin(t)], 1.66, 11.1, n=15)
    p.pad("ip.lamp", "softEdge", -594, 721, 19, 47, 7, r=5, height=12)


def cockpit(m):
    top(m)
    hood(m)
    instruments(m)
