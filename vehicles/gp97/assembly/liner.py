"""Cabin boundary surfaces referenced to the exact GP roof and glass definitions."""

import numpy as np
import shapely as sh
from scipy.ndimage import gaussian_filter1d

from cabin.riviera97.surfaces import rounded

from ..mesh import unit
from ..outline import lift
from ..parts import backlight, openings, windshield
from ..shape import normals
from .align import easing, span, warp
from .craft import OCCUPANTS, X, Y, Z, face_at, interpolate, oval
from .doors import POST, grille


def ceiling(piece, params):
    # For every arch, stop above the front and backlight reveals. The center
    # and both edges therefore follow the same shifts as their exterior glass.
    x = np.linspace(-611, 611, 125)
    planes = [sh.LineString([(abs(value), 200), (abs(value), 3210)]) for value in x]
    at_front = sh.bounds(sh.intersection(windshield(), planes))[:, 3]
    at_back = sh.bounds(sh.intersection(backlight(), planes))[:, 1]
    if not np.all(at_back - at_front > 560):
        raise ValueError("Header curve missing over liner")
    t = np.linspace(0, 1, 103)[:, None]
    y = (1 - t) * (at_front + 4) + t * (at_back - 6)
    crown = lift(np.c_[np.tile(abs(x), len(y)), y.ravel()], "top")
    crown[:, 0] *= np.sign(np.tile(x, len(y)))
    inset = (34 + 20 * (abs(x / 611) ** 5)[None] + 9 * np.exp(-np.minimum(t, 1 - t) * 20)).ravel()
    outside = crown + warp(crown, params)
    lower = (outside - inset[:, None] * normals(crown)).reshape(len(t), len(x), 3)
    inside = (outside - 16 * normals(crown)).reshape(lower.shape)
    piece.patch("gpLiner", lower, -Z, label="Headlining")
    for i, direction in [(0, -Y), (-1, Y)]:
        piece.patch("gpLiner", [lower[i], inside[i]], direction, label="Header")
        piece.pipe("gpWelt", lower[i], 5, 18, label="Glass reveal")
    for i, direction in [(0, -X), (-1, X)]:
        piece.patch("gpLiner", [lower[:, i], inside[:, i]], direction, label="Cantrail")

    def point(x0, y0):
        # Bracket the desired lamp/visor location on the actual authored pad.
        column = np.argmin(abs(x - x0))
        strip = lower[:, column]
        return np.array([x0, y0, np.interp(y0, strip[:, 1], strip[:, 2])])

    return point


def lamps(piece, point):
    pad = point(0, 1357)
    f = face_at(pad - 8 * Z, -X, Y + 0.105 * Z)
    f.key("Overhead lamp", "gpVinyl", 0, 0, 182, 127, 29, -21, 9, 8)
    for hand in (1, -1):
        f.key("Reading lens", "gpDiffuser", 40 * hand, -16, 68, 68, 23, 8.7, 14, 2.7)
        f.key("Lamp switch", "gpWelt", 42 * hand, 35, 37, 18, 9, 9, 15, 2.9)
        for x in range(-24, 26, 4):
            f.stroke("Prism", "gpSilverInk", [(x + 40 * hand, -41), (x + 40 * hand, 8)], 14.2, 0.75)
    piece.panel(f)
    for hand in (1, -1):
        at = point(hand * 343, 1235)
        visor = face_at(at - 33 * Z, -X, Y + 0.116 * Z)
        visor.key("Folded visor", "gpLiner", 0, 0, 385, 157, (41, 37, 19, 30), -16, 13, 10)
        visor.stroke("Visor welt", "gpWelt", rounded(0, 0, 360, 131, 19), 13.13, 1.27, True)
        visor.key("Vanity door", "gpVisor", 0, -3, 206, 105, 11, 13, 18, 3)
        visor.key("Vanity tab", "gpVinyl", 0, 46, 49, 9, 4, 17, 22, 2)
        for x in (-161, 161):
            piece.pipe(
                "gpVisor",
                [visor.at(x, -58, -2), point(hand * 343 - x, 1177) + 5 * Z],
                11,
                24,
                label="Visor clip",
            )
        piece.panel(visor)
        grab = np.array(
            [
                [hand * 542, y, point(hand * 542, y)[2] - h]
                for y, h in [(1839, 1), (1852, 42), (1873, 56), (2012, 56), (2038, 38), (2046, 3)]
            ]
        )
        piece.pipe("gpVisor", grab, [16, 13, 13, 13, 13, 16], 32, 5, label="Assist handle")


def channel(piece, name, root, hand):
    """Continuous return across the closing seam. Use the side direction
    as a stable radial reference around the entire window perimeter."""
    root = gaussian_filter1d(root, 5, axis=0, mode="wrap")
    edge = root - 21 * hand * X
    piece.patch("gpWelt", [edge, root], ring=True, flip=hand > 0, label=name + " return")
    tangent = unit(np.roll(root, -1, axis=0) - np.roll(root, 1, axis=0))
    if abs(tangent[:, 0]).max() > 0.95:
        raise ValueError("Side channel folds across the car")
    v = unit(np.cross(tangent, X))
    u = np.cross(v, tangent)
    for path, finish, rad, label in [
        (root, "gpRubber", 5.9, " weatherstrip"),
        (edge, "gpVinyl", 7.6, " welt"),
    ]:
        x, y = oval(24).T
        rings = path[:, None] + rad * (x[:, None] * u[:, None] + y[:, None] * v[:, None])
        piece.patch(finish, rings, ring=True, loop=True, label=name + label)


def trim(piece, hand, params, ceiling_at):
    """Use the same daylight opening for the inner channels and the outer glass."""
    _, _, panes, _, _ = openings()
    for name, profile in panes.items():
        border = profile.buffer(3, quad_segs=6).exterior
        stations = sh.line_interpolate_point(
            border, np.linspace(0, border.length, int(border.length / 3), endpoint=False)
        )
        yz = sh.get_coordinates(stations)
        # Near the roof the returns turn inward. Only use the side ray where
        # it meets the body, so tiny drawing overshoots cannot cross the cabin.
        p = lift(yz, "side")
        if p[:, 0].min() < 550:
            raise ValueError(f"Window channel misses skin at {name}")
        p[:, 0] *= hand
        p += warp(p, params)
        shoulder = np.clip((p[:, 2] - 640) / 300, 0, 1)
        # End the upper channel over the cantrail instead of carrying the
        # deep lower seal through the liner and the rear assist handle.
        offset = 32 - 21 * easing(p[:, 2], 847, 950)
        root = p - offset[:, None] * hand * X - 21 * shoulder[:, None] * Z
        # The interior return dives behind the mirror sail at the
        # forward corner. Keep the A-pillar and exterior pane intact.
        sail = span(p[:, 1], 673, 759, 854, 986) * span(p[:, 2], 510, 600, 670, 756)
        root[:, 0] -= hand * 61 * sail
        channel(piece, name, root, hand)

    def surround(aperture, a, b, radii, label, *, join_roof=False):
        # The silhouette approaches a tangent at the header. A horizontal
        # ray can land on the centre roof. Use the actual top-view aperture.
        y = np.linspace(a, b, int(abs(a - b) / 3) + 1)
        lines = [sh.LineString([(0, station), (970, station)]) for station in y]
        x = sh.bounds(sh.intersection(aperture, lines))[:, 2]
        if not np.all(x > 500):
            raise ValueError("Missing aperture at " + label)
        q = lift(np.c_[x, y], "top")
        thickness = np.linspace(*radii, len(q))
        p = q + warp(q, params) - (thickness + 14)[:, None] * normals(q) - X * 15
        # Blend the offset normals at the cowl transition. The actual pane
        # and its perimeter stay on their source coordinates.
        p = gaussian_filter1d(p, 3.5, axis=0, mode="nearest")
        p[:, 0] *= hand
        if join_roof:
            # Turn the C-pillar under the headlining and feed a continuous
            # molding along the roof. Never extend the pillar across the reveal.
            f = easing(y, 2224, 2406)
            arc = 2220 + 1.12 * (y - 2190)
            rail = np.array([ceiling_at(hand * 574, v) - 22 * Z for v in arc])
            p = rail + f[:, None] * (p - rail)
            p[:, 2] -= 21 * span(p[:, 1], 2160, 2245, 2355, 2440)
            thickness = 11 + f * (thickness - 11)
            extension = np.array(
                [
                    ceiling_at(hand * 574, v) - (22 + 21 * easing(v, 2160, 2245)) * Z
                    for v in np.linspace(2220, 1165, 440)[1:]
                ]
            )
            p = np.vstack([p, extension])
            thickness = np.r_[thickness, np.full(len(extension), 11)]
        piece.pipe("gpVisor", p, thickness, 52, label=label)

    surround(windshield(), 474, 1082, (26, 34), "Windshield garnish")
    piece.loft(
        "gpVinyl",
        [
            (z, hand * x, float(POST(z)) + 18, r, 31)
            for z, x, r in [
                (21, 755, 47),
                (84, 753, 48),
                (167, 753, 49),
                (280, 752, 49),
                (410, 756, 46),
                (505, 759, 44),
                (577, 759, 44),
                (612, 758, 45),
                (715, 721, 40),
            ]
        ],
        power=4.15,
        label="Lower B-pillar",
    )
    piece.loft(
        "gpVisor",
        [
            (574, 765 * hand, float(POST(574)) + 18, 43, 31),
            (634, 752 * hand, float(POST(634)) + 18, 42, 32),
            (736, 714 * hand, 1618, 42, 48),
            (900, 645 * hand, 1644, 37, 41),
            # Turn toward the cantrail under the headliner. The wider
            # trial cut across both door seals at the roof return.
            (974, 618 * hand, 1651, 23, 51),
            (987, 615.75 * hand, 1655, 17.25, 59),
        ],
        power=3.5,
        label="Upper B-pillar",
    )
    surround(backlight(), 2810, 2190, (32, 28), "Rear window and roof garnish", join_roof=True)


def parcel(piece):
    sections = interpolate(
        [
            (-691, 2559, 2829, 600),
            (-608, 2558, 2911, 625),
            (-435, 2560, 3003, 648),
            (0, 2562, 3114, 651),
            (435, 2560, 3003, 648),
            (608, 2558, 2911, 625),
            (691, 2559, 2829, 600),
        ],
        13,
    )
    x, lo, hi, z = sections.T
    # Return behind the seat shoulders. Cut a central pocket for the
    # installed high-mount lamp, including its concealed mounting base.
    lo = 2652 - 48 * np.clip((np.abs(x) - 534) / 151, 0, 1)
    hi = np.minimum(hi, 2847 + 265 * np.clip((np.abs(x) - 100) / 63, 0, 1))
    v = np.linspace(0, 1, 44)[:, None]
    y = lo + (hi - lo) * v
    height = z + v * 44 - 12 * np.sin(v * np.pi)
    q = np.stack([np.broadcast_to(x, y.shape), y, height], axis=2)
    piece.patch("gpCarpet", q, Z, label="Package shelf")
    piece.patch("gpFelt", [q[0], q[0] + 17 * Y - 159 * Z], -Y, label="Seat back return")
    piece.patch("gpVinyl", [q[-1], q[-1] + 38 * Z], -Y, label="Rear reveal")
    for hand in (1, -1):
        f = face_at([hand * 416, 2762, 666], -X, -Y - 0.09 * Z)
        f.key("Rear speaker frame", "gpVinyl", 0, 0, 245, 177, 73, -46, 0, 11)
        grille(f, 226, 155, "Shelf speaker")
        piece.panel(f)


def build(studio, params):
    pad = studio.part(
        "headliner",
        "Solid roof lining and visors",
        "lining",
        "Elevations follow the revised outer roof. Pad depth, visor swing and lamps estimated.",
        (0, 0, 430),
        "roadTest",
        "handbook",
        "parent",
    )
    at = ceiling(pad, params)
    lamps(pad, at)
    for hand, side, name in OCCUPANTS:
        garnish = studio.part(
            "garnish." + side,
            name + " side pillar trim",
            "lining",
            "Channels follow the sedan drawing. Inner sections and anchors estimated.",
            (hand * 450, 0, 180),
            "handbook",
            "parent",
        )
        trim(garnish, hand, params, at)
    parcel(
        studio.part(
            "shelf",
            "Package shelf and grilles",
            "lining",
            "Estimated shelf and speakers. Retains the separate high-mounted stop lamp.",
            (0, 380, 320),
            "handbook",
            "speakers",
            "parent",
        )
    )
