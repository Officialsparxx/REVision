"""Four inset rear lamps, high stop, valance and selected exterior trim."""

import numpy as np
import shapely as sh
from scipy.optimize import brentq

from .applications import TAIL, value
from .body import BOOT
from .fascia import AFT, border, field, surround
from .form import R, base, rear, sill
from .geometry import angles, bezier, ease, outline, oval, rounded, span, xy, xyz
from .marks import emblem, text_mark
from .openings import INNER, OUTER, REFLECTOR, STOP, polygon


def reverse(m, name, p, lift):
    """Clear insert with fluted backing behind a thin clear lens."""
    layer = "rearLamp"
    field(m, rear, layer, name + ".clear", "silver", p, lift - 7, 2.7)
    border(m, rear, layer, name + ".edge", "bright", p, lift - 3.2, 2.1)
    field(m, rear, layer, name + ".cover", "crystal", p, lift, 2.2)
    low, bottom, high, top = p.bounds
    for u in np.arange(low + 2, high, 6.35):
        q = sh.LineString([(u, bottom - 3), (u + 3, top + 3)]) & p.buffer(-2.8)
        if q.length > 4:
            m.bead(layer, name + ".cuts", "flute", rear(*sh.get_coordinates(q).T, lift - 4.8), 1.74, n=7)
    for z in np.arange(bottom + 7, top - 1, 8):
        line = sh.LineString([(low - 1, z), (high + 1, z + 2)]) & p.buffer(-1.9)
        if line.length > 3:
            m.bead(
                layer,
                name + ".cuts",
                "polish",
                rear(*sh.get_coordinates(sh.segmentize(line, 3)).T, lift - 3.9),
                0.84,
                n=6,
            )


def clusters(m):
    layer = "rearLamp"
    # Left/right lid inserts stay separate from the adjacent fender lenses.
    for i, (label, shape) in enumerate((("inboard", INNER), ("outboard", OUTER))):
        surround(m, rear, layer, label + ".bucket", "claret", shape, 1, -36)
        field(m, rear, layer, label + ".base", "claret", shape, -36, 4)
        border(m, rear, layer, label + ".gasket", "gap", shape, 0.8, 3.2)
        border(m, rear, layer, label + ".ruby", "ruby", shape.buffer(-5), 1.1, 4.6)
        # The outer corner is separate from both central elements.
        if i:
            side = polygon(
                bezier(
                    (900, 906),
                    (982, 911, 1092, 988, 1153, 1055),
                    (929, 1048),
                    (906, 1033, 952, 966, 900, 906),
                )
            )
            field(m, rear, layer, "corner.prism", "red", side, -6, 2.8)
            for u in np.arange(954, 1132, 10):
                cut = sh.LineString([(u - 42, 900), (u + 24, 1062)]) & side
                if cut.length > 4:
                    m.bead(
                        layer,
                        "corner.ribs",
                        "ruby",
                        rear(*sh.get_coordinates(sh.segmentize(cut, 3)).T, -4),
                        1.94,
                        n=7,
                    )
        with m.choice("rearLights", "bulb"):
            if i:
                white = polygon(
                    rounded([(691, 906), (702, 940), (887, 946), (895, 916), (855, 900), (732, 895)], 13)
                )
                red = polygon(rounded([(700, 947), (710, 1037), (894, 1044), (903, 950)], 22))
            else:
                white = polygon(rounded([(459, 896), (452, 935), (617, 937), (610, 894)], 11))
                red = polygon(rounded([(452, 940), (448, 1021), (628, 1033), (616, 941)], 16))
            red = red & shape.buffer(-9)
            white = white & shape.buffer(-9)
            reverse(m, label + ".lower", white, 4.2)
            field(m, rear, layer, label + ".bulb", "ruby", shape - white, -19, 3.0)
            field(m, rear, layer, label + ".bath", "red", red, -11, 2.8)
            border(m, rear, layer, label + ".edge", "ruby", red, -9, 5.8)
            border(m, rear, layer, label + ".prism", "signal", red.buffer(-11), -7, 2.1)
            for k in (0, 1, 2, 3):
                border(m, rear, layer, label + ".rings", "ruby", red.buffer(-14 - k * 4), -8.1, 1.25, n=7)
            field(m, rear, layer, label + ".lens", "redLens", shape.buffer(-3) - white, 5.0, 2.8)
            border(m, rear, layer, label + ".border", "red", white, 4.0, 2.65)
        with m.choice("rearLights", "led"):
            # Taller ruby surround, clear central box, repeated recessed
            # light cells and a red optical panel. Counts are illustrative.
            a = 793 if i else 533
            white = polygon(oval(a, 963, 63 if i else 51, 42, n=84, power=4.8))
            pad = polygon(oval(a, 964, 106 if i else 87, 74, n=120, power=4.8))
            pad = pad.intersection(shape.buffer(-10))
            field(m, rear, layer, label + ".ledBase", "ruby", shape - white, -18, 3.6)
            field(m, rear, layer, label + ".ledBath", "claret", pad - white, -13, 2.7)
            border(m, rear, layer, label + ".ledBorder", "red", pad, -4.3, 5.2)
            border(m, rear, layer, label + ".ledRecess", "red", white.buffer(9), -3.5, 3.7)
            for j in range(30):
                point = pad.buffer(-10).exterior.interpolate((j + 0.5) / 30, normalized=True)
                u, z = point.x, point.y
                if white.distance(point) < 8:
                    continue
                uv = oval(u, z, 4.9, 4.25, n=13)
                m.cap(layer, label + ".cells", "signal", rear(*uv.T, -4), AFT)
            reverse(m, label + ".inner", white, 4.2)
            field(m, rear, layer, label + ".ledLens", "redLens", shape.buffer(-3) - white, 5.0, 2.85)
    for name, p, pair in (("centerStop", STOP, False), ("marker", REFLECTOR, True)):
        surround(m, rear, layer, name, "black", p, 1, -9, pair=pair)
        field(m, rear, layer, name, "red", p, -8, pair=pair)
        field(m, rear, layer, name, "redLens", p, 1.8, 2.2, pair=pair)
        border(m, rear, layer, name, "claret", p, 0.5, 2.75, pair=pair)
        border(m, rear, layer, name, "ruby", p.buffer(-4), 0.9, 2.1, pair=pair)
        u1, z1, u2, z2 = p.bounds
        for u in np.arange(u1 + 10, u2 - 8, 12.1):
            line = sh.LineString([(u, z1), (u, z2)]) & p.buffer(-6)
            if line.length > 3:
                m.bead(layer, name, "signal", rear(*sh.get_coordinates(line).T, -5), 1.8, n=6, paired=pair)


def valance(m):
    layer = "valance"
    u = span(0, 1228, 342)
    z = sill(R - u)
    top = z + 56 - 52 * ease((u - 787) / 257)
    bottom = 235 + 13 * (u / 1024) ** 2 + 23 * ease((u - 760) / 375)
    bottom = np.minimum(bottom, z - 8)
    outer = polygon(np.vstack((xy(u, top), xy(u, bottom)[::-1])))

    def skirt(u, z, d=0):
        tau = ease((u - 844) / 377)
        p = rear(u, np.maximum(z, 330) * (1 - tau) + z * tau, d)
        # Fold under from the last painted edge. Stand proud of the skin.
        p[..., 1] += (17 - 93 * ease((336 - z) / 142)) * (1 - tau)
        p[..., 0] -= (51 + 76 * tau) * ease((sill(R - u) + 3 - z) / 77)
        p[..., 2] = z
        return p

    m.bead(layer, "valance.line", "seal", skirt(u, top, -1.3), 3.2)
    m.grid(
        layer,
        "valance.return",
        "dark",
        np.stack([skirt(u, top, d) for d in (-23, -17, -9, -4, 0)]),
        [0, 0, 1],
    )
    # Both 2.5 and turbo LTs retain a concealed outlet in this exterior.
    with m.choice("valance", "plain"):
        m.sheet(layer, "valance.plain", "dark", outer, skirt, 3.5, flip=True)
    with m.choice("valance", "brightTips"):
        opening = polygon(oval(562, 254, 75, 72, n=118))
        m.sheet(layer, "valance.relieved", "graphite", outer - opening, skirt, 3.45, flip=True)
        trim = sh.LineString(outline(opening)).intersection(outer)
        for curve in sh.get_parts(trim):
            m.bead(layer, "valance.bead", "seal", skirt(*sh.get_coordinates(curve).T, 0.45), 3.6)
        # Open tips only. No pipe routing, wall or system fit.
        a = angles(104)

        def mouth(od, inset):
            return xyz(
                562 + od * np.cos(a),
                TAIL - 116 - inset - 8 * np.cos(a) + 12 * np.sin(a),
                254 + od * np.sin(a),
            )

        m.grid(
            layer,
            "outlet.finisher",
            "polish",
            np.stack(
                [
                    mouth(*row)
                    for row in (
                        (50, 165),
                        (51, 42),
                        (52, 19),
                        (52, 7),
                        (51, 2),
                        (49, 0.4),
                        (46, 0),
                        (43, 1),
                        (41, 5),
                    )
                ]
            ),
            AFT,
            loop=True,
        )
        m.grid(
            layer,
            "outlet.throat",
            "seal",
            np.stack([mouth(*row) for row in ((41, 5), (40, 9), (39, 29), (38, 91), (38, 154))]),
            loop=True,
        )
        m.cap(layer, "outlet.shade", "under", mouth(38, 154), AFT)


def plate_origin():
    # PI1134. Interpret the horizontal arrow from the left shut line to
    # the outer bottom corner, in rear elevation. Both datums are estimates.
    z = value("ecoBreak", "mm", "estimated") + value("ecoAbove", "mm")
    edge = base(np.interp(z, BOOT[:, 1], BOOT[:, 0]), z)[0]
    x = edge - value("ecoInboard", "mm")
    return brentq(lambda u: rear(u, z, 3.5)[0] - x, 400, 670), z


def eco_mark(m, key, left, bottom):
    """One hand-drawn visual emblem, with separate application placements."""
    # Plate aspect ratio and section estimated from PI1134. Use the
    # green field, arcing silver bar and small lettering in the photo.
    layer = "powerBadge"
    field_shape = polygon(
        rounded([(left - 40, bottom), (left, bottom), (left, bottom + 20), (left - 40, bottom + 20)], 1.6, 6)
    )
    with m.choice("badge", key):
        surround(m, rear, layer, key + ".edge", "bright", field_shape, 3.5, 0, pair=False)
        field(m, rear, layer, key + ".face", "polish", field_shape, 3.5, 0.98, pair=False)
        green = field_shape.buffer(-1.15)
        field(m, rear, layer, key + ".field", "green", green, 3.9, 0.9, pair=False)
        bar = bezier((-5, 11.3), (6, 16.4, 22, 8.1, 37.2, 14.5), n=59)
        m.bead(
            layer,
            key + ".bar",
            "polish",
            rear(left - bar[:, 0], bottom + bar[:, 1], 4.67),
            1.13,
            paired=False,
            n=16,
        )
        text_mark(
            m,
            key + ".script",
            "ECO",
            lambda a, b: rear(left - 11 - a, bottom + 3.5 + b, 4.7),
            0.81,
            "polish",
            layer,
        )


def badgework(m):
    emblem(m, "badges", "deck.emblem", lambda u, z, d: rear(-u, 957 + z, 9.0 + d), 227)
    # Registration recess left blank on every car.
    for mark in ("LS", "LT", "LTZ", "ECO"):
        with m.choice("legend", mark):
            text_mark(
                m,
                "legend." + mark,
                "MALIBU" + (" " + mark if mark != "ECO" else ""),
                lambda a, b: rear(-341 - a, 821 + b, 5.6),
                3.35,
            )
    eco_mark(m, "ecoLeft", *plate_origin())
    # The eAssist badge is on the right after MALIBU. Its placement is
    # estimated independently. Do not reuse the LKW service dimensions.
    eco_mark(m, "ecoRight", -516, 820)
    with m.choice("badge", "turbo"):
        text_mark(
            m, "turbo.letters", "TURBO", lambda a, b: rear(504 - a, 820 + b, 5.6), 3.2, "red", "powerBadge"
        )
    # Small camera housing on the two package illustrations only.
    with m.choice("camera", "camera"):
        camera = polygon(rounded([(-28, 750), (28, 750), (21, 766), (-21, 766)], 4))
        field(m, rear, "deck", "camera.shroud", "black", camera, 8, 1.75, pair=False)
        border(m, rear, "deck", "camera.rim", "seal", camera, 6.8, 2.2, pair=False)
        field(
            m,
            rear,
            "deck",
            "camera.eye",
            "projector",
            polygon(oval(0, 757, 6.5, 5.8, n=40)),
            9,
            1.9,
            pair=False,
        )
    with m.choice("camera", "standard"):
        # Recess shadow under the latch. No latch solid.
        m.bead("deck", "deck.handhold", "seal", rear(span(-69, 69, 48), 758, 1.8), 3.1, paired=False)


def tail(m):
    clusters(m)
    valance(m)
    badgework(m)
