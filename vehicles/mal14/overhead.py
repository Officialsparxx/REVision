"""Inner reveals, headliner, sun opening, overhead trim and mirror."""

import numpy as np

from .cabin_tools import Panel, rect
from .form import A_POST, C_POST, center_cut, edge, shoulder
from .geometry import bell, bezier, ease, mix, outline, rounded, span, xy, xyz
from .glass import LIGHT, RF, RR, glass, pane, rail, roof, sun_opening, top
from .openings import polygon


def liner(x, s, d=0):
    q = rail(s, x)
    return roof(q, s, -39 - 15 * q**8 - d)


def headlining(m):
    s = span(RF, RR, 124)
    width = pane(s, top(s))[:, 0] - 28
    region = polygon(np.vstack((xy(width, s), xy(-width[::-1], s[::-1]))))
    cut = sun_opening()
    inner = cut.buffer(-34)
    p = Panel(m, "headliner", liner, flip=True)
    # The closed glass remains at its original exterior design stations.
    with m.choice("roof", "steel"):
        p.surface("ceiling.solid", "roofLiner", region, 0, 10)
    with m.choice("roof", "sunroof"):
        p.surface("ceiling.open", "roofLiner", region - inner, 0, 10)
        x, y = outline(inner, 3).T
        outer = liner(x, y)
        a = span(0, 1, 12)[:, None, None]
        toward = roof(rail(y, x * 1.026), y + (y - 1555) * 0.055, -7)
        m.grid("headliner", "ceiling.lip", "pillarTrim", mix(outer, toward, a), paired=False, loop=True)
        p.border("ceiling.stitch", "pillarTrim", inner, 1.21, 3.1)
        p.border("ceiling.stitch", "softEdge", inner, -11, 2.6)
        outer = liner(*outline(inner.buffer(12), 3).T, -12)
        m.bead("headliner", "ceiling.seal", "seal", outer, 4, closed=True, paired=False)
    # Connect fixed edges to the window headers. These are no guide to
    # roof strength, fastening, glass thickness or curtain-airbag paths.
    for aft, sign in [(False, 1), (True, -1)]:
        y = RR if aft else RF
        tag = "upperRear" if aft else "upperFront"
        q = span(-1, 1, 162)
        inner = liner(q * (pane(y, top(y))[0] - 28), y)
        upper = glass(aft, q * 0.942, 0.941, -7)
        a = span(0, 1, 23)[:, None, None]
        band = mix(inner, upper, a)
        band[..., 2] -= 17 * np.sin(np.pi * a[..., 0])
        m.grid("headliner", tag, "roofLiner", band, [0, sign, -1], paired=False)
        m.bead("headliner", tag + ".edge", "pillarTrim", upper, 4.62, paired=False)
        m.grid(
            "headliner",
            tag + ".join",
            "pillarTrim",
            np.stack([upper, glass(aft, q * 0.96, 0.975)]),
            [0, sign, 0],
            paired=False,
        )
    p = mix(liner(width, s), pane(s, top(s), -24), span(0, 1, 12)[:, None, None])
    m.grid("headliner", "ceiling.side", "pillarTrim", p, [-1, 0, 0])


def pillars(m):
    s = span(A_POST, C_POST, 391)[1:-1]
    wall = polygon(
        np.vstack(([A_POST, edge(A_POST)], xy(s, top(s)), [C_POST, edge(C_POST)], xy(s, edge(s))[::-1]))
    )
    light = LIGHT.buffer(-22)

    # Return to each side window below the existing weatherstrip.
    def side(y, z, d=0):
        return pane(y, z, -38 - d)

    m.sheet("pillars", "pillar.wall", "pillarTrim", wall - light, side, 5.39, flip=True)
    y, z = outline(light, 5).T
    m.grid("pillars", "pillar.innerReturn", "pillarTrim", np.stack([side(y, z), pane(y, z, -7)]), loop=True)
    m.bead("pillars", "pillar.rubber", "seal", pane(y, z, -10), 4.65, closed=True)
    m.bead("pillars", "pillar.aperture", "pillarTrim", side(y, z), 4.9, closed=True)
    for aft in (False, True):
        y0, y1 = (C_POST, RR) if aft else (A_POST, RF)
        tag = "postC" if aft else "postA"
        t = span(0, 1, 197)
        u = span(0, 1, 26)[:, None, None]
        a = 0.734 + 0.038 * t if aft else 0.843 - 0.016 * t
        y = mix(y0, y1, t)
        r = side(y, top(y))
        c = glass(aft, a, t, -12)
        p = mix(c, r, u)
        p[..., 0] -= 12 * np.sin(np.pi * u[..., 0])
        p[..., 1] += (-19 if aft else 18) * np.sin(np.pi * u[..., 0])
        p[..., 2] -= 8 * np.sin(np.pi * u[..., 0])
        m.grid("pillars", tag, "pillarTrim", p, [-1, -1 if aft else 1, 0])
        m.grid(
            "pillars",
            tag + ".reveal",
            "pillarTrim",
            np.stack([c, glass(aft, a + 0.017, t, -1)]),
            [-1, -1 if aft else 1, 0],
        )
        m.bead("pillars", tag + ".seal", "seal", glass(aft, a, t, -5), 3.14)
        if not aft:
            # Round inset along the lower A-post, visible inside the LS.
            def patch(u, v, d):
                t = 0.147 + v / 828
                y = mix(A_POST, RF, t)
                a = glass(False, 0.843 - 0.016 * t, t, -12)
                b = side(y, top(y))
                f = 0.525 + u / 96
                co = np.sin(f * np.pi)
                return mix(a, b, np.asarray(f)[..., None]) + xyz(
                    -12 * co - d * 0.6, 18 * co + 0.8 * d, -8 * co
                )

            pad = Panel(m, "pillars", patch, paired=True, flip=True)
            pad.circle("postA.insert", "lightPanel", 0, 0, [(29, 0), (28, 2), (25, 3), (24, 1)])
            pad.arc("postA.insert", "roofPlastic", 0, 0, 26, 2.4, size=1.64)
            u, v = np.meshgrid(np.arange(-23, 24, 3.3), np.arange(-23, 24, 3.3))
            k = u * u + v * v < 23**2
            pad.dots("postA.dot", "titanium", np.c_[u[k], v[k]], 0.72, 3.42, n=6)
    # Upper and lower B trim are two shells. Their seam follows the glass base.
    for mat, lo, hi in [("pillarTrim", 985, 1386), ("sideTrim", 307, 985)]:
        z = span(lo, hi, 61)[:, None]
        u = span(-1, 1, 42)
        y = center_cut(z) + u * (67 + 8 * ease((z - 1004) / 249))
        x = 725 - 0.254 * np.maximum(0, z - 964) - 19 * bell((z - 1255) / 132) + 10 * u**6
        core = xyz(x, y, z)
        m.grid("pillars", "postB." + mat, mat, core, [-1, 0, 0])
        for i in (0, -1):
            q = core[:, i]
            r = np.where((q[:, 2] >= 989)[:, None], pane(q[:, 1], q[:, 2], -12), shoulder(q[:, 1]))
            r[:, 2] = q[:, 2]
            m.grid("pillars", "postB." + mat, mat, np.stack([q, r]), [0, 1 if i else -1, 0])

    # The upper belt guide is trim only. No hardware behind this surface.
    def adjust(y, z, d):
        return xyz(644 - 0.30 * (z - 1200) - d, 1601 + y, z)

    panel = Panel(m, "pillars", adjust, paired=True, flip=True)
    panel.pad("postB.escutcheon", "pillarTrim", 0, 1190, 74, 148, 5, r=20, height=28, bevel=6)
    panel.pad("postB.slot", "soft", 0, 1198, 43, 78, 8, r=13, height=6)
    panel.pad("postB.guide", "softEdge", 0, 1204, 65, 29, 19, r=11, height=24, bevel=4)


def accessories(m):
    # Underside with positive depth into the cabin. Stowed visors.
    def front(x, y, d):
        h = 1367 - 49 * (x / 636) ** 2 + 0.165 * (y - 1152)
        return xyz(x, y, h - d)

    p = Panel(m, "overhead", front, paired=True, flip=True)
    p.pad("shade", "roofLiner", 354, 1166, 424, 147, 11, r=29, height=31, bevel=9)
    p.border("shade.welt", "pillarTrim", rect(354, 1166, 416, 139, 26), 10.3, 2.1)
    p.pad("shade.hinge", "roofPlastic", 534, 1102, 50, 30, 10, r=12, height=22, bevel=4)
    p.pad("shade.clip", "roofPlastic", 174, 1102, 16, 26, 19, r=8, height=24)
    # Header console, translucent map-light panels and switch rolls.
    q = Panel(m, "overhead", front, flip=True)
    q.pad("dome.shell", "pillarTrim", 0, 1156, 245, 178, 22, r=40, height=46, bevel=11)
    q.pad("dome.plate", "roofPlastic", 0, 1160, 221, 152, 27, r=29, height=19, bevel=7)
    q.pad("dome.hatch", "pillarTrim", 0, 1196, 169, 63, 31, r=20, height=12, bevel=3)
    q.pad("dome.catch", "roofPlastic", 0, 1216, 76, 19, 34, r=8, height=6)
    for sign in (1, -1):
        q.pad("dome.light", "lightPanel", 75 * sign, 1127, 51, 53, 32, r=14, height=11, bevel=4)
        q.pad("dome.button", "pillarTrim", sign * 30, 1121, 23, 35, 31, r=6, height=5)
    q.pad("dome.button", "pillarTrim", 0, 1121, 22, 35, 31, r=7, height=6)
    with m.choice("roof", "sunroof"):
        q.pad("dome.roofSwitch", "titanium", 0, 1150, 76, 14, 33, r=5, height=6)
    # Rear reading light and outboard grab handles.
    q = Panel(m, "overhead", liner, flip=True)
    q.pad("rear.lamp", "roofPlastic", 0, 2043, 173, 88, 11, r=19, height=23, bevel=7)
    q.pad("rear.lens", "lightPanel", 0, 2044, 143, 59, 13, r=11, height=4, bevel=2)
    for u in [-54, 54]:
        q.pad("rear.button", "pillarTrim", u, 2044, 19, 29, 17, r=6, height=7)
    for y in (1384, 2049):
        guide = bezier((-111, 4), (-119, 36, -99, 48, -76, 48), (83, 48), (103, 48, 113, 37, 110, 4), n=37)
        x = 602 if y < 1700 else 611
        path = liner(x - 0.44 * guide[:, 1], guide[:, 0] + y, guide[:, 1])
        m.bead("overhead", "grab.handle", "roofPlastic", path, 10.1, n=22)
        for t in (-110, 110):
            p = Panel(m, "overhead", liner, paired=True, flip=True)
            p.pad("grab.mount", "pillarTrim", x, y + t, 44, 56, 19, r=11, height=31, bevel=6)


def mirror(m):
    # Location is illustrative. The mount does not identify a mirror RPO.
    a = glass(False, 0, 0.645, -7)
    b = np.array([0, 928, 1258])
    path = bezier(a, (*a + [0, 26, -28], *b + [0, -28, 3], *b))
    m.bead("insideMirror", "inner.stem", "soft", path, 11.5, paired=False, n=24)
    m.bead(
        "insideMirror",
        "inner.adaptor",
        "gap",
        np.stack([a - [0, 8, -4], a + [0, 15, -13]]),
        20.3,
        paired=False,
        n=32,
    )

    def frame(u, v, d):
        return xyz(-u + 0.133 * d, 947 + 0.133 * u + d, 1248 + v + 0.063 * d)

    p = Panel(m, "insideMirror", frame)
    shape = polygon(
        rounded(
            [(-133, 42), (132, 42), (124, -29), (68, -35), (49, -43), (-46, -43), (-68, -35), (-126, -29)], 12
        )
    )
    glass_area = polygon(rounded([(-126, 36), (125, 36), (118, -23), (65, -29), (-65, -29), (-120, -23)], 9))
    p.inlay("inner.back", "soft", shape, -27, 31)
    p.border("inner.frame", "soft", shape, 2, 4.8)
    p.inlay("inner.face", "mirror", glass_area, 4, 1.9)
    p.border("inner.lip", "gap", glass_area, 6.2, 1.8)
    for i, x in enumerate([-29, 0, 29]):
        p.pad("inner.keys", "control", x, -36, 21, 9, 5, r=3, height=4)
        p.dots("inner.marks", ["label", "blue", "hot"][i], [(x, -36)], 2.71, 5.71, n=18)


def overhead(m):
    headlining(m)
    pillars(m)
    accessories(m)
    mirror(m)
