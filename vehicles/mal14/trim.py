"""Removable exterior details. Appearance only, without hidden mechanisms."""

import numpy as np

from .form import PULLS, base
from .geometry import angles, ease, graph, mix, oval, span, xyz
from .glass import pane, rail, roof

OUT = [1, 0, 0]
AFT = [0, 1, 0]


def mirror(m):
    layer = "mirrors"
    # The sail stays in the opening, the foot and casing move as one.
    u, v = oval(656, 988, 72, 33, power=2.8).T
    m.grid(layer, "mirror.foot", "seal", pane(u, v, span(-4, 9, 6)[:, None]), loop=True)
    m.cap(layer, "mirror.pad", "black", pane(u, v, 9), OUT)
    y, z = oval(0, 0, 1, 1, 80, power=2.7).T
    t = span(0, 1, 44)[:, None]
    p = xyz(791 + 115 * t - 7 * z, 651 + 54 * t + y * (67 - 24 * t), 976 + 21 * t + z * (27 - 10 * t))
    m.grid(layer, "mirror.neck", "black", p, loop=True, flip=True)
    m.bead(layer, "mirror.pivot", "seal", p[22], 1.6, closed=True)
    # Paired housing sections. Radius is indexed forward to rearward in
    # local casing coordinates. The aft opening has its own rubber lip.
    scale = graph(
        (0, 0.07),
        (0.05, 0.38),
        (0.17, 0.655),
        (0.36, 0.853),
        (0.62, 0.975),
        (0.8, 1),
        (0.94, 0.995),
        (1, 0.973),
    )

    def section(a, t, r=1.0):
        c, s = np.cos(a), np.sin(a)
        q = (abs(c) ** 3.32 + abs(s) ** 3.32) ** (-1 / 3.32)
        x = r * 94 * q * c
        z = r * 56 * q * s * (1 - 0.12 * c)
        return xyz(
            924 + x - 11 * (1 - t) ** 2,
            640 + t * 125 + 0.27 * x - 0.049 * z + 4 * c * c * r,
            1024 + z + 4 * c * r + 3 * t,
        )

    angle0, angle1 = -0.315, np.pi + 0.315
    a = angles(142)
    p = section(a, 0, scale(0))
    m.cap(layer, "mirror.nose", "black", p, [0, -1, 0])
    top = span(angle0, angle1, 81)
    bottom = span(angle1, 2 * np.pi + angle0, 61)
    t = span(0, 1, 58)[:, None]
    # Build the seal, body and bezel on one mating outline.
    m.grid(layer, "mirror.chin", "black", section(bottom, t, scale(t)))
    for edge in (angle0, angle1):
        m.bead(layer, "mirror.seam", "gap", section(edge, t[:, 0], scale(t[:, 0])), 1.05)
    with m.choice("mirrors", "black"):
        m.grid(layer, "mirror.cap", "black", section(top, t, scale(t)))
    with m.choice("mirrors", "indicator"):
        name = "mirror.indicator"
        # Narrow wraparound clear signal above the lower seam.
        s = span(0.134, 0.862, 81)
        h = ease((s - 0.125) / 0.124) * ease((0.87 - s) / 0.119)
        edge = -0.247 + 0.05 * s
        sweep = span(0, 1, 9)[:, None]
        band = section(edge + (sweep - 0.14) * 0.175 * h, s, scale(s) + 0.018 + 0.009 * np.sin(sweep * np.pi))
        m.grid(layer, name + ".lens", "flute", band, flip=True)
        m.bead(layer, name + ".reflector", "polish", band[2], 1.17)
        m.bead(layer, name + ".diffuser", "silver", band[-1], 1.04)
        for i in range(18, 72, 7):
            m.bead(layer, name + ".flutes", "bright", band[1:-1, i], 0.68, n=7)
    m.bead(layer, "mirror.belt", "seal", section(a, 0.857, scale(0.857)), 1.26, closed=True)
    rings = np.stack(
        [
            section(a, t, r)
            for t, r in (
                (1, 0.973),
                (1.023, 0.963),
                (1.034, 0.945),
                (1.034, 0.897),
                (1.016, 0.873),
                (0.93, 0.873),
            )
        ]
    )
    m.grid(layer, "mirror.bezel", "black", rings, loop=True)
    m.cap(layer, "mirror.backing", "gap", rings[-1], AFT)
    r = span(0.028, 0.853, 38)[:, None]
    p = section(a, 1.012 - 0.044 * r**2, r)
    m.grid(layer, "mirror.glass", "mirror", p, AFT, loop=True)
    m.cap(layer, "mirror.glass", "mirror", p[0], AFT)
    m.bead(layer, "mirror.surround", "dark", p[-1], 1.7, closed=True)


def handles(m):
    layer = "handles"
    # Front and rear cups are stamped into the skins. The y-coordinate
    # controls grip length and the two pads contact their own door only.
    u, v = oval(0, 0, 1, 1, n=48, power=2.38).T
    crest = graph(
        (-112, 6),
        (-108, 12),
        (-101, 15),
        (-86, 18),
        (-51, 20.6),
        (-13, 21.5),
        (44, 21.3),
        (82, 19.5),
        (101, 17.8),
        (110, 14),
        (114, 10),
        (115, 7),
    )
    root = graph(
        (-112, 3),
        (-108, -3),
        (-95, -6),
        (-80, -4),
        (-61, 4),
        (-45, 6),
        (42, 6),
        (60, 2),
        (71, -8),
        (94, -5),
        (111, -1),
        (115, 5),
    )
    half = graph(
        (-112, 3), (-108, 12), (-102, 15), (-75, 16), (28, 17.3), (86, 17.4), (108, 15), (114, 10), (115, 4)
    )
    for i, (y, z) in enumerate(PULLS):
        strike = base(y + 107, z + 7.6)[0] - 4
        part = "pull.front" if not i else "pull.rear"

        def grip(s):
            outer, inner = crest(s), root(s)
            return xyz(strike + mix(inner, outer, (u + 1) / 2) - 0.8 * v, y + s, z + 0.071 * s + half(s) * v)

        for s in (-92, 93):
            by, bz = oval(s, 0, 23, 17.7, n=64, power=3.5).T
            m.bead(layer, part + ".pad", "seal", base(y + by, z + 0.071 * by + bz, 1.0), 1.62, closed=True)
        with m.choice("handles", "paint"):
            name = part
            color = "pearl"
            for low, high, detail in ((-112, 64, "grip"), (66, 115, "cap")):
                p = grip(span(low, high, 100 if low < 0 else 36)[:, None])
                m.grid(layer, name + "." + detail, color, p, loop=True)
                m.cap(layer, name + "." + detail, color, p[0], [0, -1, 0])
                m.cap(layer, name + "." + detail, color, p[-1], AFT)
        m.grid(layer, part + ".joint", "gap", grip(np.array([[64.0], [66.0]])), loop=True)
        if not i:
            # A visible key cylinder on the driver's door only.
            x = strike + crest(87)
            a = angles(48)
            p = np.stack(
                [
                    xyz(x + d, y + 87 + r * np.cos(a), z + 6 + r * np.sin(a))
                    for d, r in ((-4, 10.5), (0.5, 10.5), (1, 9.7), (1.5, 8.2))
                ]
            )
            m.grid(layer, "driver.lock", "polish", p, OUT, loop=True, paired=False)
            m.cap(layer, "driver.key", "steel", p[-1], OUT, paired=False)
            m.bead(
                layer, "driver.slot", "gap", xyz(x + 1.6, y + 87, z + span(1.8, 10.2, 9)), 1.45, paired=False
            )


def aerial(m):
    # Swept fin on the metal just ahead of the upper backlight edge.
    # Keep it within the nominal envelope. The height convention is open.
    x, y = oval(0, 0, 1, 1, n=103, power=2.45).T
    p = []
    for h, w, half_length, c in (
        (-0.7, 41, 73, 2406),
        (2, 41, 73, 2406),
        (5, 39, 72, 2406),
        (8, 36, 69, 2407),
        (14, 30, 62, 2412),
        (22, 23, 52, 2420),
        (31, 17, 43, 2427),
        (37, 13, 34, 2432),
        (41, 9, 26, 2438),
        (43, 7, 18, 2444),
        (44, 4, 9, 2448),
    ):
        s = c + y * half_length
        p.append(roof(rail(s, x * w), s, h))
    m.grid("roof", "fin.boot", "seal", np.stack(p[:2]), loop=True, paired=False, flip=True)
    m.grid("roof", "fin.shell", "pearl", np.stack(p[1:]), loop=True, paired=False, flip=True)
    m.cap("roof", "fin.shell", "pearl", p[-1], [0, 0, 1], paired=False)


def side_trim(m):
    # The applique on the package illustration is split at the B-pillar.
    with m.choice("molding", "molding"):
        for side, start, end in (("front", 585, 1560), ("rear", 1574, 2225)):
            s = span(start, end, 232)
            h = 1 + 11.7 * ease((s - start) / 36) * ease((end - s) / 37)
            a = span(0, np.pi, 16)[:, None]
            p = base(s, 598 + 0.052 * (s - 585) + np.cos(a) * h, (h * 0.92) * np.sin(a) ** 0.71)
            m.grid(side + "Door", "molding." + side, "pearl", p, OUT)
            m.bead(side + "Door", "molding." + side, "gap", p[-1], 1.2)


def trim(m):
    mirror(m)
    handles(m)
    aerial(m)
    side_trim(m)
