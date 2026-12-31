"""Visible carpet, sill covers, rear shelf and pedal faces. Road datum in mm."""

import numpy as np

from .cabin_tools import Panel, beads
from .form import lower_glass, shoulder
from .geometry import bell, ease, mix, rounded, span, xyz
from .openings import polygon


def carpet(y, x):
    end = ease((y - 1839) / 366)
    arch = 1 - ease((y - 390) / 197) + end
    z = 282 + 23 * end + 8 * bell((y - 952) / 476)
    z = z + 67 * ease((abs(x) - 587) / 134)
    z += 45 * bell(x / 137) ** 2 * ease((y - 1320) / 314)
    z += 67 * arch * ease((abs(x) - 436) / 228)
    return xyz(x, y, z)


def floor(m):
    u = span(-723, 723, 154)
    v = span(459, 2210, 152)[:, None]
    p = carpet(v, u)
    m.grid("carpet", "carpet.field", "carpet", p, [0, 0, 1], paired=False)
    t = span(0, 1, 36)[:, None, None]
    sole = mix(p[0], xyz(u, 345 + 52 * (abs(u) / 723) ** 4, 733), t)
    sole[..., 1] -= 35 * np.sin(t[..., 0] * np.pi)
    m.grid("carpet", "carpet.firewall", "carpet", sole, [0, 1, 0], paired=False)
    m.grid(
        "carpet",
        "carpet.back",
        "carpet",
        np.stack([p[-1], xyz(u * 0.917, 2303, 663)]),
        [0, -1, 0],
        paired=False,
    )
    y = span(422, 2281, 142)
    z = span(283, 627, 35)[:, None]
    m.grid("carpet", "carpet.rail", "sideTrim", xyz(738 + 12 * bell((z - 383) / 111), y, z), [-1, 0, 0])
    # Footwells and side scuff covers are separate from the sill bodywork.
    for tag, a, b in [("forward", 529, 1502), ("aft", 1621, 2139)]:
        p = Panel(m, "carpet", lambda u, v, d: xyz(u, v, d), paired=True)
        p.pad(tag + ".scuff", "sideTrim", 737, (a + b) / 2, 103, b - a, 326, r=22, height=53, bevel=9)
        for x in [707, 718, 729, 740]:
            p.pad(tag + ".scuff", "titanium", x, (a + b) / 2, 4, b - a - 122, 328, r=1, height=6)
    for tag, a, b in [("forward", 480, 1160), ("aft", 1370, 1836)]:
        plan = polygon(rounded([(166, a), (578, a + 4), (643, b - 104), (632, b), (139, b - 3)], 39))
        m.sheet("carpet", tag + ".mat", "mat", plan, lambda x, y: carpet(y, x) + [0, 0, 5], 8)
        x, y = np.array(plan.exterior.coords)[:-1].T
        m.bead("carpet", tag + ".binding", "carpet", carpet(y, x) + [0, 0, 7], 3, closed=True)
        guide = plan.buffer(-8).segmentize(5)
        x, y = np.array(guide.exterior.coords).T
        beads(
            m, "carpet", tag + ".thread", "sideTrim", carpet(y, x) + [0, 0, 6], 0.53, paired=True, steps=220
        )
    # Dash underside and the front extension of the console tunnel.
    y = span(321, 766, 48)
    z = span(282, 628, 35)[:, None]
    m.grid("carpet", "tunnel.sides", "sideTrim", xyz(141 + 29 * ease((451 - z) / 131), y, z), [1, 0, 0])
    m.grid(
        "carpet",
        "tunnel.back",
        "soft",
        xyz(span(-141, 141, 36), 764 - 46 * ease((z - 497) / 104), z),
        [0, 1, 0],
        paired=False,
    )


def pedals(m):
    # Only the visible patches of the pedals and dead pedal in the US car.
    for tag, x, y, z, w, h in [
        ("footrest", 557, 488, 389, 92, 188),
        ("brake", 382, 532, 396, 126, 59),
        ("accelerator", 255, 521, 378, 49, 126),
    ]:

        def fn(u, v, d, x=x, y=y, z=z):
            return xyz(x - u, y - 0.29 * v + d, z + v + 0.29 * d)

        p = Panel(m, "pedals", fn)
        p.pad(tag + ".pad", "rubber", 0, 0, w, h, 0, r=7, height=19, bevel=4)
        if tag == "brake":
            for i in range(-3, 4):
                for sign in (-1, 1):
                    p.stroke(
                        "brake.tread",
                        "dark",
                        [(2 * sign, i * 6.7 - 3), ((w / 2 - 12) * sign, i * 6.7 + 3)],
                        0.8,
                        1.71,
                    )
        else:
            for a in span(-w * 0.35, w * 0.35, 7 if tag == "footrest" else 4):
                p.pad(tag + ".tread", "dark", a, 0, 4, h - 22, 2, r=1.79, height=5)
        # Backed in shadow. No modeled pivot or contact location.
        if tag == "footrest":
            p.pad("footrest.back", "mat", 0, 0, w - 10, h - 4, -16, r=4, height=94)
        else:
            p.pad(tag + ".shadow", "soft", 0, 48, 23, 138, -22, r=5, height=84)


def deck(m):
    def shelf(x, y, d=0):
        # y is longitudinal progression from seat back to lower rear glass.
        p = lower_glass(True, x / 855.43)
        z = mix(1023 - 18 * (x / 720) ** 4, p[..., 2] - 13, y)
        return xyz(x, mix(2520 + 24 * (x / 720) ** 4, p[..., 1], y), z - 16 * np.sin(y * np.pi) + d)

    x = span(-787, 787, 156)
    t = span(0, 1, 98)[:, None]
    p = shelf(x, t)
    m.grid("parcel", "parcel.trim", "carpet", p, [0, 0, 1], paired=False)
    m.grid(
        "parcel",
        "parcel.upright",
        "sideTrim",
        np.stack([p[0], xyz(x * 0.91, 2303, 485)]),
        [0, -1, 0],
        paired=False,
    )
    m.bead("parcel", "parcel.seam", "soft", p[-1], 5, paired=False)
    # The registration of the CHMSL lens is part of the exterior master.
    # Recesses suggest the speaker finish only.
    q = Panel(m, "parcel", lambda a, b, d: shelf(a, (b - 2416) / 786, d), paired=True)
    q.pad("parcel.blank", "softEdge", 476, 2834, 254, 192, 4, r=60, height=7)
    for a in np.arange(-71, 74, 6):
        dist = 92 * np.sqrt(1 - (a / 83) ** 2)
        v = span(476 - dist, 476 + dist, 22)
        m.bead("parcel", "parcel.slot", "mat", q.fn(v, a + 2834, 6), 1.5, n=6)
    # Form a quarter trim return across the outboard edge of the bench.
    # At the front it tucks under the door card rather than ending in
    # a flat ledge above the side cushion.
    t = span(0, 1, 83)[:, None]
    s = span(0, 1, 120)
    y0 = 2158 + 249 * t
    y = y0 + s * (183 + 555 * ease((t - 0.356) / 0.51))
    x = 755 - 92 * ease(s / 0.142) + 61 * ease((s - 0.143) / 0.507) + 12 * ease(t)
    z = mix(461, 1019 + 29 * s**2, t)
    corner = xyz(x, y, z)
    m.grid("parcel", "parcel.corner", "sideTrim", corner, [-1, 0, 0])
    a = span(0, 1, 22)[:, None, None]
    s = corner[-1, :, 1]
    p = shoulder(s) - [24, 0, 0]
    rounded_corner = mix(corner[-1], p, a) + xyz(
        -6 * np.sin(np.pi * a[..., 0]), 0, 10 * np.sin(np.pi * a[..., 0])
    )
    m.grid("parcel", "parcel.closure", "sideTrim", rounded_corner, [0, 0, 1])
    m.grid("parcel", "parcel.edge", "pillarTrim", np.stack([p - [27, 0, -9], p - [27, 0, 75]]), [-1, 0, 0])
    m.bead("parcel", "parcel.roll", "sideTrim", corner[-1], 4)


def footwell(m):
    floor(m)
    pedals(m)
    deck(m)
