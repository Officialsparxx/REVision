"""A wheel-local master per face, placed at four independent nominal datums.

The visual dish, recesses, tire loading and tread are estimates. No joint
face, bolt, drilled seat, valve hole or specific service brake is installed.
"""

import numpy as np
import shapely as sh

from .applications import CAP, HUB, LUGS, MM, PCD, TF, TR, WB, WHEELS
from .geometry import Model, angles, bell, ease, graph, mix, oval, rounded, span, xy, xyz
from .marks import emblem

X = (1, 0, 0)


def radial(x, r, theta):
    return xyz(x, r * np.sin(theta), HUB + r * np.cos(theta))


def revolution(m, name, mat, section, n=224, *, dy=0, dz=0, flip=False, loop=False):
    x, r = np.asarray(section).T
    p = radial(x[:, None], r[:, None], angles(n)) + [0, dy, dz]
    m.grid("wheel", name, mat, p, loop=True, wrap=loop, flip=flip)


def tire(m, wheel):
    """The size code sets the free diameter and section, not ground height."""
    w = wheel.section / 2
    r = wheel.radius
    bead = wheel.inches * MM / 2
    tag = f"tire.{wheel.inches}"

    def skin(x, radius, a):
        p = radial(x, radius, a)
        # Estimated static flat patch, local to the lower tread. Preserve
        # both nominal sidewall extrema and the fore/aft diameter.
        z = p[..., 2]
        roll = min(24.0, r - HUB - 4)
        p[..., 2] = np.where(z >= roll, z, np.maximum(z + roll, 0) ** 2 / (4 * roll))
        return p

    # Bead and shoulder profile, visible molded ridges, outer and inner.
    for side in (1, -1):
        a = angles(288)
        shape = np.array(
            [
                (0.86 * w, bead + 3),
                (0.94 * w, bead + 8),
                (0.954 * w, bead + 14),
                (0.963 * w, bead + 15.1),
                (0.963 * w + 0.7, bead + 16.3),
                (0.968 * w, bead + 17.8),
                (0.978 * w, bead + 24),
                (0.996 * w, mix(bead, r, 0.455)),
                (w, mix(bead, r, 0.559)),
                (0.998 * w, mix(bead, r, 0.65)),
                (0.99 * w, mix(bead, r, 0.738)),
                (0.975 * w, r - 23.1),
                (0.973 * w + 0.85, r - 22.2),
                (0.97 * w + 0.84, r - 21),
                (0.965 * w, r - 20.4),
                (0.96 * w, r - 17.5),
                (0.938 * w, r - 13),
                (0.914 * w, r - 9),
                (0.881 * w, r - 6),
                (0.845 * w, r - 4),
            ]
        )
        m.grid(
            "wheel",
            tag + ".wall",
            "sidewall",
            skin(side * shape[:, 0, None], shape[:, 1, None], a),
            flip=side == 1,
            loop=True,
        )
        for k in (0.33, 0.37, 0.698, 0.709, 0.72):
            z = mix(bead, r, k)
            u = np.interp(z, shape[:, 1], shape[:, 0])
            p = skin(
                side * (u + np.array([-0.14, 0.64, 0.74, -0.14])[:, None]),
                z + np.array([-0.86, -0.46, 0.38, 0.83])[:, None],
                a,
            )
            m.grid("wheel", tag + ".bead", "rubber", p, flip=side == 1, loop=True)
    # Four recessed circumferential grooves and alternating lateral blocks.
    # All pattern settings here describe appearance only.
    u = np.array(
        [
            -0.845,
            -0.79,
            -0.66,
            -0.583,
            -0.567,
            -0.552,
            -0.495,
            -0.482,
            -0.459,
            -0.32,
            -0.229,
            -0.215,
            -0.198,
            -0.129,
            -0.11,
            -0.089,
            0,
        ]
    )
    u = np.r_[u, -u[-2::-1]]
    g = np.array([4, 2.8, 1.7, 1.15, 1.65, 6.6, 6.6, 1.75, 0.91, 0.5, 0.21, 0.45, 6.9, 6.7, 0.68, 0.16, 0])
    h = np.r_[g, g[-2::-1]]
    t = angles(720)
    x = u[:, None] * w
    theta = t + (0.049 * np.abs(u[:, None]) ** 1.55 + x * 0.00017)
    # Symmetric section with an illustrative shallow sipe every 10 samples.
    freq = 0.5 + 0.5 * np.cos(72 * t)
    wave = 3.6 * freq**7 * np.minimum(1, abs(u[:, None]) * 2.7)
    wave *= ease((0.845 - abs(u[:, None])) / 0.075)
    # Preserve exact quadrant extrema at the tire centre.
    m.grid("wheel", tag + ".tread", "tread", skin(x, r - h[:, None] - wave, theta), loop=True)
    for sign in (-1, 1):
        t = angles(68)[:, None, None]
        u = span(0.682, 0.943, 9)[None, :, None]
        edge = t + 0.044 * u**1.65 + np.array([-0.0041, 0.0041])[None, None]
        radius = r - np.interp(
            u, [0.682, 0.79, 0.845, 0.881, 0.914, 0.938, 0.943], [1.8, 2.8, 4, 6, 9, 13, 13.9]
        )
        grooves = skin(w * sign * u, radius + 0.24, edge)
        for p in grooves:
            m.grid("wheel", tag + ".sipes", "groove", p, flip=sign == -1)


def gap_profile(style, radius, theta, narrow=False):
    """Space between neighbouring spokes in the wheel's radial plane."""
    # Each section gives radius and the half-angle of the space between
    # spokes. The narrower slot of the 17-inch pair tapers toward its root.
    if style == "R1H":
        sections = [(63, 6), (75, 14), (96, 18.2), (0.84 * radius, 21.9), (0.985 * radius, 22.8)]
    elif style == "Q68":
        sections = [(62, 7.8), (88, 17.6), (117, 20.4), (0.84 * radius, 22.4), (0.985 * radius, 23.5)]
    elif style == "R1U":
        sections = (
            [(82, 3.8), (98, 5.4), (0.82 * radius, 6.8), (0.98 * radius, 7.3)]
            if narrow
            else [(79, 6.1), (99, 12.3), (0.85 * radius, 16), (0.98 * radius, 16.9)]
        )
    else:
        sections = (
            [(87, 6), (106, 7.4), (0.865 * radius, 9.4), (0.975 * radius, 10)]
            if narrow
            else [(75, 6.1), (98, 9.4), (0.82 * radius, 12.2), (0.975 * radius, 12.5)]
        )
    r, a = np.array(sections).T
    outer = span(-a[-1], a[-1], 12)[1:-1]
    u = np.r_[r, np.full_like(outer, r[-1]), r[::-1]]
    v = theta + np.deg2rad(np.r_[-a, outer, a[::-1]])
    return sh.Polygon(
        rounded(
            xy(u * np.sin(v), u * np.cos(v)),
            np.r_[
                6.0,
                np.full(len(r) - 2, 4.0),
                7.5,
                np.full(len(outer), 1.0),
                7.5,
                np.full(len(r) - 2, 4.0),
                6.0,
            ],
            5,
        )
    )


def disk(m, tag, mat, x, radius, dy=0, dz=0, n=80):
    p = radial(x, radius, angles(n)) + [0, dy, dz]
    m.cap("wheel", tag, mat, p, X)


def wheel_face(m, style, w):
    width, radius = w.width * MM / 2, w.inches * MM / 2
    finish = "milled" if w.finish == "machined" else "alloy"
    inner = "pocket" if w.finish == "machined" else "steel"
    lip = width + 7
    # Front dish and deep rim. Back and contact geometry deliberately open.
    revolution(
        m,
        "barrel",
        "gunmetal",
        [
            (-width - 4, radius + 4),
            (-width - 9, radius),
            (-width - 7, radius - 5),
            (-width, radius - 9),
            (12, radius - 12),
            (55, radius - 14),
            (lip - 21, radius - 13),
            (lip - 8, radius - 7),
        ],
        256,
        flip=True,
    )
    revolution(
        m,
        "lip",
        finish,
        [
            (lip - 9, radius - 11),
            (lip - 2, radius - 5),
            (lip, radius + 3),
            (lip - 0.6, radius + 7),
            (lip - 2, radius + 9),
            (lip - 6, radius + 10),
            (lip - 10, radius + 8),
        ],
        320,
        flip=True,
    )
    bow = graph(
        (0, CAP - 6),
        (33, CAP - 6),
        (54, CAP - 10),
        (69, CAP - 7),
        (85, CAP - 1),
        (radius * 0.69, lip + 1.8),
        (radius * 0.88, lip + 2.1),
        (radius, lip - 1.5),
    )

    def face(u, v, d=0):
        r = np.hypot(u, v)
        # The five wider spokes have a pressed centre. Narrow variants
        # have paired facets with a ridge along each arm.
        a = np.arctan2(u, v)
        amp = ease((r - 68) / 47) * ease((radius - r) / 31)
        inset = 1.6 * np.cos(10 * a)
        if style == "R1H":
            # Short recessed panel with a wide, flat outboard land.
            arc = np.sin(2.5 * a)
            inset = 3.9 * ease((0.53 - abs(arc)) / 0.08) * ease((radius * 0.625 - r) / 6.5)
            inset += 1.8 * bell(arc / 0.42)
        if style == "Q68":
            inset = 1.6 * bell(np.sin(2.5 * a) / 0.37)
        return xyz(bow(r) - amp * inset + d, u, HUB + v)

    gap = []
    lug = []
    for a in angles(LUGS):
        gap.append(gap_profile(style, radius, a + np.pi / LUGS))
        if w.inches in (17, 18):
            gap.append(gap_profile(style, radius, a, True))
        u, v = PCD / 2 * np.sin(a), PCD / 2 * np.cos(a)
        lug.append(sh.Polygon(oval(u, v, 17.3, 17.3, n=48)))
    cap = sh.Polygon(oval(0, 0, 30, 30, n=92))
    disc = sh.Polygon(oval(0, 0, radius - 2, radius - 2, n=264))
    p = disc - sh.union_all([*gap, *lug, cap])
    if p.geom_type != "Polygon" or len(p.interiors) != len(gap) + LUGS + 1:
        raise ValueError(f"Inspect the wheel aperture pattern for {style}")
    m.sheet("wheel", "face", finish, p, face, 2.7)
    for void in gap:
        u, v = sh.get_coordinates(sh.segmentize(void.exterior, 3))[:-1].T
        c = void.centroid

        def at(k, lift):
            return face(mix(u, c.x, k), mix(v, c.y, k), lift)

        m.grid(
            "wheel",
            "spokeFillets",
            finish,
            np.stack(
                [at(k, d) for k, d in ((0, 0), (0.018, -0.14), (0.04, -0.53), (0.059, -1.37), (0.082, -3.25))]
            ),
            X,
            loop=True,
        )
        m.grid(
            "wheel",
            "spokeReturns",
            inner,
            np.stack(
                [
                    at(k, d)
                    for k, d in ((0.082, -3.25), (0.094, -6.1), (0.103, -12.9), (0.113, -22.5), (0.13, -29.5))
                ]
            ),
            X,
            loop=True,
        )
    # Visual lug covers only. No thread, seat, stack or wrench flats.
    for a in angles(LUGS):
        u, v = PCD / 2 * np.sin(a), PCD / 2 * np.cos(a)
        t = angles(48)
        outer = face(u + 17.3 * np.sin(t), v + 17.3 * np.cos(t))
        rim = radial(CAP - 13, 15.8, t) + [0, u, v]
        m.grid("wheel", "lugRim", inner, np.stack((outer, rim)), X, loop=True)
        revolution(m, "lugShade", "dark", [(CAP - 13, 15.8), (CAP - 26, 14), (CAP - 25, 7)], 48, dy=u, dz=v)
        revolution(
            m,
            "lugCover",
            "bright",
            [(CAP - 22, 11.1), (CAP - 11, 11.8), (CAP - 7, 10.8), (CAP - 5, 8.8), (CAP - 4.7, 6)],
            40,
            dy=u,
            dz=v,
        )
        disk(m, "lugCover", "bright", CAP - 4.7, 6, u, v, 40)
    revolution(
        m,
        "center",
        "dark",
        [(CAP - 8, 30.3), (CAP - 2, 30), (CAP - 0.9, 29), (CAP - 0.1, 28.6)],
        96,
    )
    disk(m, "center", "alloy", CAP, 28.6, n=96)
    emblem(m, "wheel", "capMark", lambda u, v, d: xyz(CAP + 0.55 + d, u, HUB + v), 46)
    # A muted barrel shadow gives visual depth without selecting one of
    # the incompatible optional brake packages.
    disk(m, "shadow", "under", -17, radius - 10, n=150)
    revolution(
        m,
        "shadowRing",
        "graphite",
        [(-16, radius * 0.46), (-15, radius * 0.49), (-15, radius * 0.71), (-16, radius * 0.724)],
        192,
        flip=True,
    )


def place(m, drawing, part_code):
    """Four placements of one editable design. There is no axle mesh."""
    for (part, mat, _), cells in drawing.data.items():
        if part.endswith(".R"):
            continue
        for axle, track, y in (("front", TF, 0), ("rear", TR, WB)):
            for p, f in cells:
                m.add(
                    axle + "Wheel",
                    ".".join((axle, part_code, part.removesuffix(".L"))),
                    mat,
                    p + [track / 2, y, HUB],
                    f,
                )


def wheels(m):
    seen = set()
    for code, wheel in WHEELS.items():
        if code == "PZJ":
            # One ten-spoke master. The machined option changes only the finish.
            continue
        if wheel.inches not in seen:
            seen.add(wheel.inches)
            master = Model()
            tire(master, wheel)
            with m.choice("tires", str(wheel.inches)):
                place(m, master, "P" + wheel.tire.replace("/", "-"))
        master = Model()
        wheel_face(master, code, wheel)
        with m.choice("wheels", code):
            place(m, master, "tenSpoke" if code == "Q48" else code)
