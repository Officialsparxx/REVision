"""Facelift sedan daylight openings, fixed roof or closed sunroof, parked wipers."""

import numpy as np
import shapely as sh

from .applications import HEIGHT, RAIL
from .form import A_POST, C_POST, center_cut, edge, lower_glass, shoulder
from .geometry import bezier, graph, mix, rounded, span, xy, xyz
from .openings import polygon

RF, RR = 1156.0, 2488.0
top = graph(
    (A_POST, 918),
    (516, 981),
    (559, 1034),
    (701, 1144),
    (860, 1248),
    (1021, 1331),
    (RF, 1371),
    (1376, 1400),
    (1651, 1410),
    (1884, 1408),
    (2080, 1399),
    (2264, 1379),
    (2395, 1342),
    (2548, 1277),
    (2840, 1173),
    (3040, 1121),
    (C_POST, 1094),
)
crown = graph(
    (RF, 1417),
    (1352, 1446),
    (1532, 1459),
    (1740, HEIGHT),
    (1945, 1460),
    (2138, 1452),
    (2264, 1441),
    (RR, 1401),
)
# Outer reveal follows the dynamic kick into the short quarter glass.
LIGHT = polygon(
    bezier(
        (509, 927),
        (525, 999, 644, 1077, 839, 1191),
        (1050, 1315, 1159, 1373, 1520, 1385),
        (1843, 1392, 2150, 1379, 2290, 1339),
        (2432, 1298, 2535, 1195, 2651, 1093),
        (2492, 1064, 1998, 1032, 1621, 1003),
        (1170, 970, 802, 944, 509, 927),
        n=55,
    )
)


def pane(s, z, lift=0):
    dz = z - edge(s)
    # Tumblehome is estimated. Do not derive section depth from roof height.
    x = shoulder(s)[..., 0] - 0.385 * dz + 0.000087 * dz * dz + lift
    return xyz(x, s, z)


def roof(q, s, lift=0):
    outside = pane(s, top(s))
    v = abs(q)
    z = mix(crown(s), top(s), 0.52 * v**2 + 0.30 * v**6 + 0.18 * v**16)
    return xyz(q * outside[..., 0], s, z + lift)


def glass(aft, q, t, lift=0):
    """t=0 is the lower closure, t=1 the shared roof header."""
    start, end = (C_POST, RR) if aft else (A_POST, RF)
    s = mix(start, end, t)
    k = abs(q)
    root = lower_glass(aft, 0)
    outside = pane(s, top(s))
    bow = np.sin(t * np.pi)
    y = s + (root[1] - start) * (1 - k**2.18) * (1 - t) + (30 if aft else -27) * bow * (1 - k**2)
    # Hold the crown tangent at the header and use a steeper lower glass
    # tangent. The perimeter along the side remains on the roof rails.
    dy = end - root[1] + (-30 if aft else 27) * np.pi
    step = -0.1 if aft else 0.1
    slope = (crown(end + step) - crown(end)) / step
    rise = crown(end) - root[2]
    lo = (251 if aft else 395) - rise
    hi = rise - dy * slope
    height = mix(root[2], crown(end), t) + (1 - t) * t * ((1 - t) * lo + t * hi)
    trans = mix(0.72 * k**2 + 0.28 * k**6, 0.52 * k**2 + 0.30 * k**6 + 0.18 * k**16, t)
    z = mix(height, top(s), trans)
    return xyz(q * outside[..., 0], y + lift * (0.58 if aft else -0.58), z + lift * 0.81)


def rail(s, x):
    return x / pane(s, top(s))[..., 0]


def sun_opening():
    return polygon(rounded([(-452, 1261), (452, 1261), (469, 1849), (-469, 1849)], 89, n=30))


def roof_panel(m):
    # The pressed panel around a sunroof has a different cutout. It is
    # never placed on top of the continuous roof.
    y = span(RF, RR, 258)
    width = pane(y, top(y))[..., 0]
    outline = polygon(np.vstack((xy(width, y), xy(-width[::-1], y[::-1]))))
    hole = sun_opening()

    def point(x, s, lift=0):
        return roof(rail(s, x), s, lift)

    with m.choice("roof", "steel"):
        q = span(-1, 1, 362)
        m.grid("roof", "roof.solid", "pearl", roof(q, y[:, None]), [0, 0, 1], paired=False)
    with m.choice("roof", "sunroof"):
        m.sheet("roof", "roof.aperture", "pearl", outline - hole, point, 4, paired=False)
        m.sheet("roof", "roof.sunGlass", "sun", hole.buffer(-8), point, 4.5, paired=False)
        m.sheet("roof", "roof.weatherstrip", "seal", hole - hole.buffer(-8), point, 2.4, paired=False)
        x, s = sh.get_coordinates(sh.segmentize(hole.exterior, 3))[:-1].T
        m.bead("roof", "roof.perimeter", "gap", point(x, s, -0.65), 1.5, closed=True, paired=False)
        m.bead(
            "roof",
            "roof.bond",
            "seal",
            point(0.989 * x, 1555 + (s - 1555) * 0.98, -1.8),
            2.8,
            closed=True,
            paired=False,
        )
    # Outer gutter on each side, parallel to the centreline in plan.
    offset = span(0, 1, 10)[:, None]
    x = RAIL - 14 * offset
    m.grid("roof", "roof.gutter", "seal", point(x, y, 0.8 + 1.8 * np.sin(np.pi * offset)), [0, 0, 1])
    m.bead("roof", "roof.gutterEdge", "gap", point(RAIL, y, 0.5), 1.25)


def windscreen(m, aft):
    layer = "backlight" if aft else "windshield"
    s = span(0, 1, 203 if aft else 181)[:, None]
    width = 0.793 + 0.049 * s - 0.013 * s**4 if aft else 0.903 - 0.033 * s
    width -= (0.017 if aft else 0.046) * (1 - s) ** 10
    width -= 0.019 * s**13
    target = [0, 0.45 if aft else -0.5, 1]
    # Frit, weatherstrip and rail are separate from the glazing. Coordinates
    # are unchanged from the exterior study. The shader now lets light through.
    for key, mat, low, high, n in (
        ("frit", "frit", width - 0.039, width - 0.012, 9),
        ("seal", "seal", width - 0.012, width, 8),
        ("pillar", "pearl", width, 1.0, 49 if aft else 24),
    ):
        q = mix(low, high, span(0, 1, n))
        m.grid("roof" if key == "pillar" else layer, layer + "." + key, mat, glass(aft, q, s), target)
    m.bead("roof", layer + ".rubber", "gap", glass(aft, width.ravel(), s.ravel(), 0.5), 2.2)
    q = (width - 0.039) * span(-1, 1, 346)
    p = glass(aft, q, s)
    trim = 13 if aft else 9
    for code, mat, section in (
        ("lower", "frit", p[: trim + 1]),
        ("pane", "solar", p[trim:-6]),
        ("upper", "frit", p[-7:]),
    ):
        m.grid(layer, layer + "." + code, mat, section, target, paired=False)
    m.bead("roof", layer + ".header", "seal", p[-1], 2.5, paired=False)
    if aft:
        # Visually indicated heater grid. Conductor layout not measured.
        for i, v in enumerate(np.linspace(0.134, 0.882, 13)):
            u = np.interp(v, s.ravel(), width.ravel()) - 0.054
            m.bead(
                layer,
                f"backlight.heater{i:02}",
                "heater",
                glass(True, span(-u, u, 124), v, 0.49),
                0.49,
                paired=False,
                n=6,
            )
        m.bead(
            layer,
            "backlight.bus",
            "heater",
            glass(True, (width - 0.05).ravel()[24:-18], s.ravel()[24:-18], 0.55),
            0.78,
            n=7,
        )


def side_windows(m):
    s = span(A_POST, C_POST, 679)[1:-1]
    surround = polygon(
        np.vstack(([A_POST, edge(A_POST)], xy(s, top(s)), [C_POST, edge(C_POST)], xy(s, edge(s))[::-1]))
    )
    if not surround.contains(LIGHT):
        raise ValueError(f"Glass crosses the roof at {(LIGHT - surround).bounds}")
    inside = LIGHT.buffer(-12)
    dark = inside.buffer(-7)
    m.sheet("roof", "pillar.outer", "pearl", surround - LIGHT, pane, 3.8)
    m.sheet("sideGlass", "window.satin", "bright", LIGHT - inside, lambda s, z: pane(s, z, 2.4), 2.2)
    m.sheet("sideGlass", "window.rubber", "seal", inside - dark, pane, 2.4)
    for mat, region, d, r in (
        ("gap", LIGHT, 0, 2.7),
        ("polish", LIGHT, 2.4, 1.9),
        ("bright", inside, 2.0, 2.3),
        ("seal", dark, -1.7, 2.6),
    ):
        p = sh.get_coordinates(sh.segmentize(region.exterior, 2.5))[:-1]
        m.bead("sideGlass", "window.edge", mat, pane(*p.T, d), r, closed=True)
    # Split at the center post and the rear roll-up window guide.
    z = span(934, 1410, 99)
    b = center_cut(z)
    B = polygon(np.vstack((xy(b - 64, z), xy(b[::-1] + 66, z[::-1]))))
    D = polygon([(2207, 964), (2231, 964), (2261, 1370), (2237, 1370)])
    M = polygon([(472, 897), (787, 904), (691, 1074), (464, 1120)])
    for label, mat, shape in (("bPost", "black", B), ("guide", "black", D), ("sail", "seal", M)):
        m.sheet(
            "sideGlass", "window." + label, mat, dark.intersection(shape), lambda s, z: pane(s, z, -1.0), 3.0
        )
    glass_parts = sorted(sh.get_parts(dark - B - D - M), key=lambda part: part.bounds[0])
    if len(glass_parts) != 3:
        raise ValueError("Check the framed glass cuts")
    for name, region in zip(("frontPane", "rearPane", "quarterPane"), glass_parts, strict=True):
        m.sheet("sideGlass", name, "solar", region, lambda s, z: pane(s, z, -4.0), 4.0)
        q = sh.get_coordinates(sh.segmentize(region.exterior, 3))[:-1]
        m.bead("sideGlass", name + ".channel", "seal", pane(*q.T, -2.8), 2.5, closed=True)
    z = span(1001, 1409, 136)
    m.bead("sideGlass", "window.doorGap", "gap", pane(center_cut(z), z, 0.3), 2.25)
    m.bead("roof", "roof.headerBead", "pearl", pane(s, top(s), -0.7), 1.6)


def wipers(m):
    # Two unequal sweeps, parked at the lower edge. Blade, spine, knuckle
    # and arm lie on the windshield map. No rotation axis or sweep implied.
    for key, p, a, b, t in (
        ("driver", 0.77, 0.836, -0.106, 0.046),
        ("passenger", 0.024, -0.121, -0.813, 0.065),
    ):
        name = "wiper." + key
        u = span(0, 1, 105)
        q = mix(a, b, u)
        v = t + 0.016 * np.sin(np.pi * u) - 0.024 * u
        spine = glass(False, q, v, 6.0)
        m.bead("wipers", name + ".rubber", "seal", glass(False, q, v, 3.0), 3.35, paired=False)
        m.bead("wipers", name + ".spine", "wiper", spine, 4.1, paired=False)
        m.bead(
            "wipers",
            name + ".arm",
            "wiper",
            glass(False, mix(p, q[50], u), mix(0.012, v[50], u), 14 + 4 * np.sin(np.pi * u)),
            5.1 - 1.6 * u,
            paired=False,
        )
        m.bead(
            "wipers", name + ".link", "black", glass(False, q[45:57], v[45:57], 11), 7.2, paired=False, n=16
        )


def greenhouse(m):
    side_windows(m)
    roof_panel(m)
    windscreen(m, False)
    windscreen(m, True)
    wipers(m)
