"""W sedan floor study, carpet, inner sills and luggage bay.

One height field drives both the underside and footwells. Stations are
author controls. The bumper-to-dash checks are for scale and do not
determine a stamped panel, weld, gauge or service datum.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from cabin.riviera97.surfaces import circle, triangles

from ..datums import WB
from ..mesh import unit
from ..shape import _wall, curve
from .align import easing, span
from .craft import OCCUPANTS, X, Y, Z, face_at, interpolate, quad_grid
from .occupant import SEATS

PAN = "gpFloor"
DRESS = "gpEcoat"
DECK = 3292
# Footwell, heel board, rear pan and luggage floor. The arched rear
# return leaves space for the tank crown on the forward edge of the boot.
SECTION = np.array(
    [
        [316, 191, 535],
        [384, 49, 551],
        [444, -29, 649],
        [512, -76, 754],
        [535, -91, 774],
        [604, -109, 852],
        [724, -114, 856],
        [852, -119, 856],
        [980, -123, 856],
        [1455, -123, 856],
        [1620, -137, 856],
        [1778, -134, 855],
        [1827, -121, 851],
        [1887, -46, 842],
        [1921, -16, 836],
        [2073, -12, 818],
        [2257, -9, 771],
        [2377, -8, 704],
        [2411, -1, 614],
        [2454, 47, 551],
        [2519, 145, 544],
        [2572, 169, 541],
        [2670, 168, 541],
        [2810, 157, 541],
        [2943, 103, 541],
        [3040, 98, 542],
        [3186, 97, 567],
        [3276, 93, 726],
        [3395, 95, 800],
        [3541, 109, 793],
        [3660, 166, 709],
        [3701, 254, 536],
    ],
    float,
)
PROFILE = PchipInterpolator(SECTION[:, 0], SECTION[:, 1:], axis=0, extrapolate=False)


def height(x, y, press=True):
    z, width = np.moveaxis(PROFILE(y), -1, 0)
    # Lead the exhaust channel around the RH edge of the tank.
    mid = -487 * easing(y, 1524, 2122)
    crown = (1 - easing(abs(x - mid), 56, 177)) * span(y, 320, 523, 1812, 1942)
    z = z + crown * (95 - 32 * easing(y, 1477, 1758))
    skirt = span(y, 446, 621, 2070, 2402)
    z = z + skirt * (easing(abs(x), 701, 811) * 81 - easing(abs(x), 812, 850) * 14)
    r = np.hypot(x, y - DECK)
    z = z - 171 * (1 - easing(r, 280, 339))
    if press:
        # Taper the visual strengthening beads into the flatter hems.
        xx = abs(x)
        for pos in [231, 334, 438, 533, 643]:
            z = z - 7 * (1 - easing(abs(xx - pos), 8, 24)) * span(y, 602, 659, 1540, 1683)
        for pos in [115, 309, 421]:
            z = z + 6 * (1 - easing(abs(xx - pos), 9, 21)) * span(y, 1908, 2020, 2328, 2399)
        z = z + 6 * (1 - easing(abs(r - 238), 5, 16)) + 19 * (1 - easing(r, 49, 79))
        z = z + 7 * (1 - easing(abs(xx - 403), 18, 28)) * span(y, 3010, 3075, 3498, 3539)
    return z, width


def section_grid(lo, hi, nx, ny, limit=None, press=True, *, pad=0, stations=()):
    sy = np.unique(
        np.r_[np.linspace(lo, hi, ny), stations, SECTION[(SECTION[:, 0] > lo) & (SECTION[:, 0] < hi), 0]]
    )
    if hi > DECK:
        # Add intermediate sections on the steep drawn spare well. Keep all
        # original stations and halve the cross-car sample pitch.
        mid = (sy[:-1] + sy[1:]) * 0.5
        sy = np.sort(np.r_[sy, mid[abs(mid - DECK) <= 350]])
        nx = 2 * nx - 1
    w = PROFILE(sy)[:, 1] - pad
    if limit is not None:
        w = np.minimum(limit, w)
    u = np.linspace(-1, 1, nx)
    if hi > DECK:
        # The sides flare quickly beyond the rear suspension. Keep the
        # centre columns parallel through the spare and its two outer beads.
        # Stretch only the apron beyond them, away from the deep draw.
        core = 480
        fraction = 0.60
        if w.min() <= core:
            raise ValueError("No apron outside spare well")
        wing = np.maximum(0, abs(u) - fraction) / (1 - fraction)
        x = np.sign(u) * (core * np.minimum(1, abs(u) / fraction) + wing * (w[:, None] - core))
    else:
        x = w[:, None] * u
    y = np.broadcast_to(sy[:, None], x.shape)
    return np.stack((x, y, height(x, y, press)[0]), axis=-1)


def firewall(piece, material, layers, label, reverse=False):
    """Cut real passes in the new skin without regridding the curved cowl."""
    openings = sh.union_all(
        [
            sh.Point(x, z).buffer(r, quad_segs=24)
            for x, z, r in (
                (325, 240, 33) if reverse else (313, 226, 29),
                (-83, 222, 18),
                (-83, 268, 18),
            )
        ]
    )
    perforate(piece, material, layers, label, openings, [0, 2], reverse)


def perforate(piece, material, layers, label, openings, plane, reverse=False):
    """Return true cut edges in the original grid's triangle planes."""
    q = np.asarray(layers)
    f = quad_grid(q)
    points = q.reshape(-1, 3)
    regions = sh.polygons(points[f][:, :, plane])
    sh.prepare(openings)
    cut = sh.intersects(openings, regions)
    keep, indices = np.unique(f[~cut], return_inverse=True)
    piece.put(
        material, points[keep], indices.reshape(-1, 4)[:, ::-1] if reverse else indices.reshape(-1, 4), label
    )
    for corners in f[cut]:
        for ids in ([0, 1, 2], [0, 2, 3]):
            face = points[corners[ids]]
            xz = face[:, plane]
            region = sh.Polygon(xz).difference(openings)
            if region.is_empty:
                continue
            planar, tri = triangles(region)
            # Lift back to the exact original triangle by barycentric weight.
            uv = np.linalg.solve((xz[1:] - xz[0]).T, (planar - xz[0]).T).T
            p = face[0] + uv @ (face[1:] - face[0])
            piece.put(material, p, tri[:, ::-1] if reverse else tri, label)


def plate(piece):
    pan = section_grid(316, 3701, 229, 452)
    piece.patch(PAN, pan, -Z, label="Formed floor and spare well")
    for side in (0, -1):
        edge = pan[:, side]
        up = np.array([0, 0, 31])
        piece.patch(DRESS, [edge, edge + up], X if side else -X, label="Return")
    ledge = pan[-1]
    piece.patch(DRESS, [ledge, ledge + [0, 19, 79], ledge + [0, 13, 145]], Y, label="Tail return")
    # Toe board wraps forward from the front edge. Place the center high
    # cowl near the later sedan's dash scale check, with wider outer cheeks.
    x0 = pan[0, :, 0]
    layers = [pan[0]]
    for z, w, aft, sweep in [
        (234, 539, 289, 25),
        (282, 550, 242, 44),
        (352, 605, 219, 53),
        (483, 693, 208, 87),
        (524, 747, 197, 128),
        (558, 785, 220, 156),
    ]:
        f = x0 / x0.max()
        layers.append(np.stack([f * w, aft + sweep * f**2, z - 24 * f**6], axis=-1))
    firewall(piece, "paint", layers, "Dash and toe board")
    firewall(piece, "gpFelt", np.array(layers[1:-1]) - 7 * Y, "Dash insulator")
    piece.pipe("gpRubber", layers[-1], 8, label="Plenum seal")
    for sx in (-1, 1):
        for n, y in enumerate(SEATS[sx].mounts):
            x = sx * np.linspace(136, 717, 96)
            z = height(x, np.full_like(x, y), False)[0]
            q = []
            for dy, rise in REINFORCEMENT:
                h = z + rise
                # A flat seat for the pedestal across the tunnel transition.
                h += (rise / 40) * np.minimum(0, -123 - z)
                q.append(np.c_[x, np.full_like(x, y + dy), h])
            piece.patch(DRESS, q, Z, label=("Front" if not n else "Rear") + " seat reinforcement")
        piece.loft(
            DRESS,
            [
                (417, -sx * 776, -78, 32, 25),
                (495, -sx * 791, -74, 49, 56),
                (647, -sx * 806, -72, 55, 58),
                (2040, -sx * 803, -62, 54, 64),
                (2221, -sx * 790, -63, 57, 71),
                (2393, -sx * 730, -56, 48, 63),
            ],
            Y,
            -X,
            5.8,
            count=68,
            label="Sill inner",
        )
        piece.pipe(
            PAN,
            [
                (sx * 825, y, z)
                for y, z in ((483, -108), (606, -112.5), (2033, -112.5), (WB - 525, -112.5), (2339, -109))
            ],
            5,
            step=24,
            label="Pinch seam",
        )
        for y in (606, WB - 525):
            piece.block("gpSteel", (sx * 806, y, -111), (59, 106, 13), 5, 2, "Lift reinforcement")


# Stations on each reinforcement in the body frame, shared with the carpet.
REINFORCEMENT = np.array(
    [(-59, 0), (-43, 6), (-37, 25), (-27, 40), (29, 40), (39, 34), (44, 9), (53, 2), (64, 0)], float
)


def lining(x, y):
    """Carpet follows the floor ribs and crosses each seat support."""
    surface = height(x, y, False)[0]
    for side, seat in SEATS.items():
        for center in seat.mounts:
            z = height(x, np.full_like(x, center), False)[0]
            rise = np.interp(y - center, *REINFORCEMENT.T)
            pressed = z + rise * (1 + np.minimum(0, -123 - z) / 40)
            coverage = span(side * x, 110, 136, 717, 741) * span(y - center, -75, -59, 64, 80)
            surface += coverage * np.maximum(0, pressed - surface)
    return surface


def carpet(piece):
    features = []
    openings = []
    for side, seat in SEATS.items():
        for y in seat.mounts:
            features.extend(y + REINFORCEMENT[:, 0])
            # Access under each pedestal. Only the outboard forward
            # bolt is a measured reference. The cut margins are inferred.
            for sign in (-1, 1):
                x = seat.cushion + 173 * sign
                bx = seat.bolt[0] if side == sign else x + 26 * sign
                openings.append(sh.box(min(x, bx) - 19, y - 30, max(x, bx) + 19, y + 30))
    q = section_grid(331, 2429, 181, 251, 742, False, pad=12, stations=features)
    x, y = q[..., 0], q[..., 1]
    x *= 1 - 0.314 * (1 - span(y, 449, 623, 2210, 2370))
    q[..., 2] = lining(x, y) + 13
    perforate(piece, "gpCarpet", q, "Footwells and toe board", sh.union_all(openings), [0, 1])
    firewall(piece, "gpCarpet", [q[0], q[0] + [0, -13, 101]], "Toe insulation", reverse=True)
    for hand, _, _ in OCCUPANTS:
        for y0, y1 in ((608, 944), (1513, 1837)):
            y, u = np.meshgrid(np.linspace(y0, y1, 70), np.linspace(-1, 1, 73), indexing="ij")
            edge = 194 - 16 * (2 * (y - y0) / (y1 - y0) - 1) ** 8
            x = hand * (432 + u * edge)
            mat = np.stack([x, y, 20 + lining(x, y)], axis=-1)
            piece.patch("gpFelt", mat, Z, label="Floor mat")
            for line in (mat[:, 0], mat[:, -1], mat[0], mat[-1]):
                piece.pipe("gpStitch", line, 2, count=10, label="Mat binding")
        piece.block("gpVinyl", (hand * 781, 1216, 10), (63, 1230, 10), 4, 2, "Threshold")
        piece.loft(
            "gpVinyl",
            [
                (y, -hand * 781, z, 30, 5)
                for y, z in [(1829, 10), (1854, 19), (1892, 73), (1924, 88), (2049, 90), (2090, 88)]
            ],
            Y,
            -X,
            power=4.3,
            count=48,
            label="Rear threshold",
        )
        for i in range(4):
            piece.pipe(
                "gpWelt", [(hand * (761 + i * 11), y, 14.6) for y in (651, 1490)], 1.45, 12, label="Tread"
            )
    y, x = np.meshgrid(np.linspace(637, 811, 30), np.linspace(275, 542, 36), indexing="ij")
    pad = np.stack([x, y, 24 + height(x, y, False)[0]], axis=-1)
    piece.patch("gpRubber", pad, Z, label="Driver heel pad")
    for row in pad[2:-2:2]:
        piece.pipe("gpWelt", row, 1.65, 12, label="Heel pad rib")


def rails(piece, hand):
    """Rear side members and aft end of the front extensions."""

    def draw(profile, label):
        # Land the upper flanges just below the lowest bead above the
        # section. Sample the shared height field across the full width.
        samples = interpolate(profile, 18)
        y, x, z, w, d = samples.T
        sweep = hand * x[:, None] + np.linspace(-1, 1, 63) * (w[:, None] + 13)
        floor = height(sweep, np.maximum(y[:, None], SECTION[0, 0]))[0]
        high = np.minimum(z + d, floor.min(axis=1) - 3.6)
        low = np.minimum(z - d, high - 17)
        z = (high + low) * 0.5
        d = (high - low) * 0.5
        t = np.linspace(0, 2 * np.pi, 88, endpoint=False)
        c, s = np.cos(t), np.sin(t)
        norm = (c**6 + s**6) ** (1 / 6)
        xw = hand * x[:, None] - w[:, None] * c / norm
        q = np.stack([xw, np.broadcast_to(y[:, None], xw.shape), z[:, None] + d[:, None] * s / norm], axis=-1)
        piece.skin(DRESS, q, label=label)
        for side in (-1, 1):
            inner = np.stack([hand * x + side * w, y, z + 0.6 * d], axis=-1)
            piece.patch(PAN, [inner, inner + side * 13 * X], Z, label="Flange")
        for i in range(5, len(y) - 1, 15):
            piece.turn(
                "gpRubber",
                (hand * x[i], y[i], low[i]),
                -Z,
                [(-3, 12), (1.5, 13), (2.5, 11)],
                36,
                label="Body plug",
            )

    draw(
        [
            (209, 479, 16, 41, 46),
            (242, 477, 7, 41, 45),
            (276, 473, -2, 43, 44),
            (319, 474, -6, 43, 45),
            (361, 478, -28, 41, 50),
            (501, 471, -94, 42, 48),
            (627, 468, -130, 43, 36),
            (1304, 471, -127, 42, 31),
            (1496, 541, -127, 33, 29),
            (1680, 677, -120, 29, 25),
        ],
        "Front extension",
    )
    draw(
        [
            (1831, 696, -77, 37, 44),
            (2014, 664, -53, 43, 48),
            (2207, 615, -36, 43, 49),
            (2383, 555, -9, 43, 48),
            (2541, 501, 76, 44, 54),
            (2700, 489, 113, 44, 35),
            (2758, 488, 115, 44, 36),
            (2850, 487, 111, 44, 32),
            (2915, 487, 96, 43, 18),
            (2958, 487, 89, 43, 24),
            (3190, 482, 94, 45, 45),
            (3456, 487, 113, 42, 43),
            (3653, 490, 185, 45, 49),
        ],
        "Rear rail",
    )


def arches(piece, hand):
    """Keep the sedan opening. Return around each tower with an open suspension bay."""
    for axle in (0.0, 2807.0):
        p = curve("side", "lower")
        p = p[(np.abs(p[:, 0] - axle) < 412) & (p[:, 1] > -148)]
        d = p[np.argsort(np.unwrap(np.arctan2(p[:, 0] - axle, p[:, 1])))] - [axle, 0]
        first = np.minimum(_wall(d[:, 1], axle + d[:, 0]) - 14, 896)
        a = np.linspace(0, 1, 21)[:, None]
        b = easing(a, 0.02, 0.29)
        y = d[:, 0] * (1.012 + 0.024 * b)
        z = d[:, 1] * (1.012 + 0.032 * b)
        if axle:
            # The quarter and fascia return toward the axle at both
            # lower corners. Tuck the hem behind their visible lip.
            low = 1 - easing(z, 0, 127)
            scale = 1 - (0.024 * (1 - easing(a, 0, 0.29)) + 0.026 * low)
            y *= scale
            z *= scale
            first -= 12
        edge = 547 + 162 * (1 - easing(abs(y - (33 if not axle else 10)), 89, 198)) * easing(z, 201, 280)
        # Outer cheeks wrap the battery / air cleaner up front and the
        # muffler bodies aft. Keep the authored curved tire opening.
        cheek = easing(y if axle else -y, 120, 249)
        edge += (718 - edge) * cheek
        # The inner hem ends outboard of the toe board or rear kick-up.
        apron = easing(-y if axle else y, 133, 215)
        edge += ((803 if axle else 697) - edge) * apron
        rows = np.stack([hand * (first + a * (edge - first)), y + axle, z], axis=-1)
        # The cross section of the lip faces radially inward.
        piece.patch("gpFelt", rows, -Z, label="Wheel arch liner")
        opening = rows[-1]
        a = np.linspace(0, 1, 13)[:, None]
        lip = 1 - easing(abs(opening[:, 1] - axle - 25), 120, 232)
        drop = opening - [0, axle, 0]
        # Turn outward relative to the wheel radius at the end of the liner.
        # A fold through the chord would enter the tire near the arch corners.
        contour = drop * np.array([1.0, 1.058, 1.075])
        contour[:, 0] -= hand * (12 + 32 * lip * (1 - cheek[-1]))
        folds = opening + a[..., None] * (contour - drop)
        piece.patch(DRESS, folds, hand * X, label="Liner return at strut pocket")
        for v in (0.28, 0.77):
            path = rows[round(v * (len(rows) - 1))]
            piece.pipe("gpRubber", path, 2.4, 12, label="Raised rib")
            for q in path[2:-1:5]:
                axis = unit((np.array([q[0], axle, 0.0]) - q))
                piece.turn("gpDeep", q, axis, [(-2.4, 6), (2.8, 6), (3.7, 4.7)], 20, label="Liner retainer")


def spare(piece):
    """GT equipment reference for scale. Do not infer the GTP tire build."""
    center = np.array([0.0, DECK, 10.0])
    lip = 15 * 25.4 / 2
    rolling = lip + 125 * 0.7
    side = 125 / 2
    tire = [(-52, lip), (-58, 206), (-side, 223), (-61, 244), (-53, 263), (-44, 274), (-37, rolling)]
    for z in [-22, 0, 22]:
        tire.extend([(z - 3, rolling), (z - 2, rolling - 5), (z + 2, rolling - 5), (z + 3, rolling)])
    tire.extend([(-z, r) for z, r in tire[:7][::-1]])
    piece.turn("tire", center, Z, tire, count=192, closed=True, label="T125/70D15 reference")
    for r in [209, 215, 236, 245]:
        piece.torus(
            "tireMark",
            center + Z * np.interp(r, [205, 223, 244], [58, side, 61]),
            Z,
            r,
            0.9,
            144,
            8,
            "Sidewall rib",
        )
    disc = [
        (-52, 198),
        (-50.8, lip),
        (-34, lip),
        (-17, 176),
        (8, 176),
        (31, 187),
        (50.8, lip),
        (56, 198),
        (58, 195),
        (55, 188),
        (32, 183),
        (9, 172),
        (-19, 172),
        (-36, 187),
        (-53, 187),
        (-56, 196),
    ]
    piece.turn("gpEcoat", center, Z, disc, 144, closed=True, label="Four inch rim")
    piece.turn(
        "gpSteel",
        center,
        Z,
        [(-27, 170), (-20, 174), (2, 134), (21, 88), (21, 81), (17, 81), (17, 87), (-4, 132)],
        144,
        closed=True,
        label="Spare dish",
    )
    # The bolt circle comes from the vehicle. Diameters, boss heights
    # and seat profile are inferred for the compact wheel reference.
    carrier = face_at(center, X, Y)
    outline = circle(0, 0, 81, 144)
    openings = [circle(0, 0, 35.6, 128)]
    for t in np.arange(5) * 2 * np.pi / 5:
        at = 57.5 * np.array([np.cos(t), np.sin(t)])
        openings.append(circle(*at, 7.9, 52))
        piece.turn(
            "gpSteel",
            center + np.r_[at, 0],
            Z,
            [(21, 7.9), (21, 12), (22, 12), (24, 11), (24, 9)],
            52,
            closed=True,
            label="Lug seat envelope",
        )
    for z in (17, 21):
        carrier.flat("Spare center", "gpSteel", outline, z, openings, reverse=z == 17)
    for hole in openings:
        carrier.loft("Spare wheel bore", "gpSteel", [(17, hole), (21, hole)], reverse=True)
    piece.panel(carrier)
    stem = height(0, DECK)[0] - center[2] + 0.75
    piece.turn("gpZinc", center, Z, [(stem, 5), (65, 5)], 48, label="Retaining stem")
    piece.turn("gpDeep", center, Z, [(26, 53), (32, 51), (36, 23), (47, 19)], label="Wheel retainer")
    piece.block("gpDeep", center + 52 * Z, (84, 16, 16), 5, 2, "Hand grip")


def trunk(piece):
    row = section_grid(2527, 3658, 159, 95, 737, False, pad=15)
    x = row[..., 0]
    floor = row.copy()
    floor[..., 2] = 14 + np.maximum(row[..., 2], 105 - 6 * easing(abs(x), 334, 421))
    # The seat return travels aft as it rises to meet the lower edge of the
    # separate package shelf. Draw both side hems into the same corners.
    u = np.linspace(0, 1, 45)[:, None]
    pull = 154 * easing(u, 0, 0.84)
    rise = 484 - floor[0, :, 2]
    seat = floor[0] + np.stack(
        [-(pull / floor[0, -1, 0]) * floor[0, :, 0], np.broadcast_to(139 * u, (len(u), len(rise))), rise * u],
        axis=-1,
    )
    piece.patch("gpCarpet", floor, Z, label="Trunk mat over spare")
    piece.patch("gpFelt", seat, Y, label="Seat return")
    for i, sense in ((0, X), (-1, -X)):
        edge = floor[:, i]
        y = edge[:, 1]
        z = np.interp(y, [2527, 2723, 3001, 3270, 3535, 3660], [484, 602, 583, 510, 392, 346])
        position = span(y, 2528, 2648, 2970, 3162)
        inward = (154 + 20 * position) * (1 - easing(y, 2970, 3162)) - 6 * easing(y, 3010, 3162)
        section = np.broadcast_to(edge, (len(u), *edge.shape)).copy()
        section[..., 1] += 139 * u * (1 - easing(y, 2527, 2870))
        section[..., 2] += u * (z - edge[:, 2])
        section[..., 0] += sense[0] * easing(u, 0, 0.84) * inward
        # Turn inward near the tower foot before the strut seat flares.
        section[..., 0] += sense[0] * 101 * position * span(u, 0, 0.19, 0.21, 0.69)
        section[:, 0] = seat[:, i]
        piece.patch("gpFelt", section, sense, label="Luggage bay side")
    panel = floor[-1]
    piece.patch("gpFelt", [panel, panel + [0, 26, 97], panel + [0, 12, 212]], -Y, label="Sill lining")
    piece.pipe("gpVinyl", panel + [0, 12, 212], 10, label="Scuff trim")
    for dx in (-44, 44):
        piece.block("gpSteel", [dx, 2652, 396], [31, 24, 149], 12, 4, "Pass-through flange")
    # The service plate belongs to the pan, not the mat.
    piece.block("gpEcoat", [0, 2604, 173], [261, 228, 5], 18, 1.8, "Fuel pump access")
    for hx in (-102, 102):
        for hy in (-94, 94):
            piece.turn(
                "gpZinc", [hx, 2604 + hy, 175], Z, [(0, 8), (2, 8), (3, 6)], 24, label="Plate retainer"
            )


def build(studio):
    base = studio.part(
        "pan",
        "Toe board, floor and inner sills",
        "structure",
        "Reconstructed W floor with estimated beads and reinforcements. No body repair datums.",
        (0, 0, -386),
        "body",
        "se2001",
        "pmg97",
    )
    plate(base)
    for hand, tag, name in OCCUPANTS:
        rails(
            studio.part(
                "rail." + tag,
                name + " side members",
                "structure",
                "Rail profiles, plugs and terminations estimated. No weld or crash model.",
                (hand * 344, 0, -308),
                "body",
            ),
            hand,
        )
        arches(
            studio.part(
                "liners." + tag,
                name + " side wheel liners",
                "structure",
                "Opening follows the original fender drawing. Returns around struts are estimated.",
                (hand * 296, 0, 201),
                "body",
                "roadTest",
            ),
            hand,
        )
    carpet(
        studio.part(
            "carpet",
            "Footwells, mats and thresholds",
            "lining",
            "Shared floor profile with inferred trim, toe-board padding and heel pad.",
            (0, 0, 185),
            "body",
            "roadTest",
        )
    )
    spare(
        studio.part(
            "compact",
            "Temporary spare and retainer",
            "boot",
            "Four-door GT reference T125/70D15 on a 15 × 4 rim. GTP stamping, hold-down and fit unknown.",
            (0, 170, 284),
            "handbook",
            "spare",
        )
    )
    trunk(
        studio.part(
            "trunkTrim",
            "Luggage bay and access panel",
            "boot",
            "Inferred side trim, carpet over the spare well and fuel sender service panel.",
            (0, 105, 460),
            "handbook",
            "body",
        )
    )
