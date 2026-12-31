"""Crown, glazing and shared hood/deck edges. Estimated outer surfaces."""

import numpy as np

from .body import BACK, COWL, DECK_EDGE, F, R, belt, side
from .datums import HEIGHT
from .surface import bell, curve, mix, smooth, span, xyz

rail = curve(
    (COWL, belt(COWL)),
    (555, 1062),
    (770, 1180),
    (970, 1277),
    (1140, 1344),
    (1320, 1386),
    (1510, 1402),
    (1840, 1407),
    (2170, 1398),
    (2330, 1366),
    (2510, 1298),
    (2700, 1207),
    (BACK, belt(BACK)),
)
sweep = curve((COWL, -191), (1120, -82), (1580, 0), (2060, 13), (2340, 89), (BACK, 156))
rise = curve((COWL, 24), (1030, 34), (1360, 31), (1840, HEIGHT - 1407), (2220, 29), (BACK, 12))
# Explicit limits keep the rear pane behind the divider, in the door.
daylight = curve(
    (579, 969),
    (617, 1002),
    (786, 1124),
    (988, 1243),
    (1165, 1311),
    (1310, 1341),
    (1525, 1356),
    (1860, 1366),
    (2140, 1355),
    (2250, 1334),
    (2365, 1298),
    (2518, 1202),
    (2608, 1115),
    (2639, 1059),
)
OUT = [1, 0, 0]


def sill(s):
    return side(s, belt(s))[..., 0]


def cabin(s, z, lift=0):
    e = z - belt(s)
    return xyz(sill(s) - 0.352 * e - 0.000325 * e**2 + lift, s, z)


def rollover(s):
    # Round the roof into the door aperture, tapering out before the
    # cowl and deck joins. Preserve the center crown and the side datum.
    return 24 * smooth((s - 795) / 470) * smooth((2690 - s) / 488)


def top(s, q, h=0):
    z = rail(s)
    roll = rollover(s)
    width = cabin(s, z - roll)[..., 0]
    height = z + rise(s) * (1 - q * q) - roll * abs(q) ** 35 + h
    return xyz(q * width, s + sweep(s) * (1 - q * q), height)


def horizontal(t, q, rear):
    """Coons blend from curved leading edge to the windscreen or backlight."""
    t, q = np.broadcast_arrays(t, q)
    start, stop, end = (R, 3710.0, BACK) if rear else (F, -890.0, COWL)
    u = mix(start, stop, q)
    outer = mix(stop, end, t)
    edge = side(outer, belt(outer))
    at = side(u, belt(u))
    across = top(end, q)
    correction = edge - mix(side(stop, belt(stop)), top(end, 1.0), t[..., None])
    p = mix(at, across, t[..., None]) + q[..., None] ** 3 * correction
    # Long highlights along the hood and a less pronounced deck shoulder.
    if rear:
        bulge = 10 + 5 * bell((q - 0.71) / 0.055)
    else:
        bulge = 32 + 36 * (1 - t) ** 3
        bulge += 7.8 * bell((q - 0.728) / 0.056) - 5 * bell((q - 0.594) / 0.16)
        bulge += 4 * bell((q - 0.95) / 0.045) + 3 * bell(q / 0.016)
    p[..., 2] += np.sin(np.pi * t) * bulge * (1 - q**6)
    return p


def lids(car):
    for rear, name in enumerate(("hood", "deck")):
        seam = DECK_EDGE / (R - 3710) if rear else 0.94
        t = span(0, 1, 164)[:, None]
        for label, lo, hi in ((name, 0, seam), ("rearShoulder" if rear else "frontShoulder", seam, 1)):
            q = span(lo, hi, max(18, round((hi - lo) * 136)))
            car.patch(label, "pearl", horizontal(t, q, rear), [0, 0, 1])
        car.bead(name + ".side", "gap", horizontal(t[:, 0], seam, rear), 2.3)
        for u in (0.0, 1.0):
            car.bead(name + ".edge", "gap", horizontal(np.array(u), span(0, seam, 140), rear), 2.1)


def greenhouse(car):
    roof = [0, 0, 1]
    for name, begin, end, border in (("windscreen", COWL, 1150.0, 0.954), ("backlight", 2310.0, BACK, 0.896)):
        s = span(begin, end, 138)[:, None]
        q = span(0, 1, 111)
        car.patch(name + ".frame", "pearl", top(s, q), roof)
        # Rounded seal corners. Inset a dark ceramic border below the optic.
        for inset, material, height in ((0, "seal", 1.2), (14, "solar", 2.1)):
            v = span(begin + 7 + inset, end - 9 - inset, 118)[:, None]
            distance = np.minimum(v - v[0], v[-1] - v)
            rounding = 0.106 * (1 - np.sqrt(1 - np.maximum(0, 1 - distance / 95) ** 2))
            w = (border - inset / 600 - rounding) * q
            patch = top(v, w, height)
            car.patch(name, material, patch, roof)
            if not inset:
                outline = np.vstack([patch[0], patch[1:, -1], patch[-1, -2::-1]])
                car.bead(name + ".weatherstrip", "seal", outline, 3.05)
            elif name == "backlight":
                # Visible horizontal grid only. No terminals or routing.
                for row in patch[10:-7:8]:
                    car.bead("backlight.grid", "darkMetal", row, 0.68)
    car.patch("roof", "pearl", top(span(1150, 2310, 194)[:, None], span(0, 1, 108)), roof)
    s = span(COWL, BACK, 372)
    car.bead("dripRail", "darkMetal", top(s, 0.981, 0.4), 2.6)
    car.bead("dripRail", "pearl", top(s, 0.987, 0.65), 2.3)
    # Solid roof, the two parked arms and their separate blades.
    for i, (a, b) in enumerate([(-0.88, 0.015), (0.03, 0.923)]):
        q = span(a, b, 76)
        v = COWL + 22 + 29 * (q - a) + 13 * np.sin(np.pi * (q - a) / (b - a))
        car.bead("wipers", "seal", top(v, q, 9), 5, paired=False)
        car.bead("wipers", "wiper", top(v + 1, q, 13), 3.6, paired=False)
        p = span(0, 1, 46)
        car.bead(
            "wipers",
            "wiper",
            top(COWL + 7 + p * 41, a + 0.055 + p * 0.406, 12 + 13 * np.sin(np.pi * p)),
            5,
            paired=False,
        )
        for start in (0.2, 0.49):
            j = round(start * 76)
            arm = top(v[j : j + 24], q[j : j + 24], 16 + 9 * np.sin(np.linspace(0, np.pi, 24)))
            car.bead("wipers", "wiper", arm, 2.6, paired=False)
    # The pillars and closure stay opaque behind the dark display glass.
    s = span(COWL + 0.05, BACK - 0.05, 392)[:, None]
    car.patch("pillars", "pearl", cabin(s, mix(belt(s), rail(s) - rollover(s), span(0, 1, 60))), OUT)
    for label, a, b in (
        ("frontGlass", 579, 1531),
        ("bPillar", 1531, 1671),
        ("rearGlass", 1671, 2274),
        ("divider", 2274, 2302),
        ("fixedGlass", 2302, 2639),
    ):
        # Incline B-post and the narrow rear separator against the roof.
        slide = {579: 0, 1531: 50, 1671: -4, 2274: 15, 2302: 15, 2639: 0}

        def pane(u, v, inset=0, a=a, b=b):
            s = mix(a + slide[a] * v + inset, b + slide[b] * v - inset, u)
            lo, hi = belt(s) + 6 + inset, daylight(s) - inset
            return cabin(s, mix(lo, hi, v), 3 + inset * 0.25)

        u = span(0, 1, max(8, int((b - a) / 5)))[:, None]
        v = span(0, 1, 62)
        car.patch(label, "seal", pane(u, v), OUT)
        if "Glass" in label:
            car.patch(label, "solar", pane(u, v, 6), OUT)
        if label == "fixedGlass":
            # The rear corner of the pane, dark frit and trailing door
            # contour are three different photographic landmarks.
            edge = 0.828 + 0.071 * v
            border = pane(mix(edge, 0.999, span(0, 1, 27)[:, None]), v, 6) + [1.1, 0, 0]
            car.patch(label + ".frit", "seal", border, OUT)
            car.bead(label + ".frit", "gap", border[0], 1.25)
        elif label in ("bPillar", "divider"):
            car.patch(label, "darkMetal", pane(u, v, 3), OUT)
            car.bead(label + ".edge", "gap", pane(0.09, v, 3), 1.9)
        for edge in (0.0, 1.0):
            car.bead(label + ".frame", "seal", pane(u[:, 0], edge), 5.4)
        car.bead(label + ".frame", "seal", pane(1, v), 3.2)
    s = span(579, 2639, 241)
    car.bead("windowSill", "darkMetal", cabin(s, belt(s) + 1, 3), 4)
    car.bead("upperReveal", "darkMetal", cabin(s, daylight(s) + 5, 2), 3)
    p = span(0, 1, 93)
    for start, end in ((1600, 1635), (2653, 2281)):
        s = mix(start, end, p)
        h = mix(belt(s), rail(s) - rollover(s), p)
        if start > 2000:
            h = np.maximum(h, daylight(s) + 11 * p)
        car.bead("frameGap", "gap", cabin(s, h, 3), 2.3)
    s = span(550, 1113, 97)
    extent = (s - 550) / (1113 - 550)
    car.bead(
        "frameGap",
        "gap",
        cabin(s, daylight(s) + 0.37 * (rail(s) - daylight(s)) - 57 * (1 - extent) ** 9, 2),
        1.8,
    )
