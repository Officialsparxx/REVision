"""Closed four-door trim. The side-glass and door-seam paths come from the GP sedan drawing."""

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from cabin.riviera97.surfaces import circle, rounded

from ..shape import curve, monotone
from .align import easing
from .craft import OCCUPANTS, X, Y, Z, arc, face_at, interpolate
from .instruments import BLACK, BONE, SIGNAL
from .seats import seam

GLASS = curve("side", "glass")
LOWER = monotone(np.vstack([[[490, 599]], GLASS[:13]]))
POST = monotone(curve("side", "bpillar")[:, ::-1])
EDGE = curve("side", "doors")
LEADING = monotone(EDGE[39:, ::-1])
TRAILING = monotone(EDGE[:29, ::-1])


def upturn(y, rear):
    """Relief above the aft floor kick-up, shared by card and pocket."""
    return 89 * easing(y, 1750, 1930) if rear else 0.0


def close_card(piece, q, hand):
    # A fan to one central point would cut through the rear threshold.
    # Join the two sides at matching longitudinal positions on each hem.
    count = q.shape[1]
    turn = count // 10
    fore, aft = count * 3 // 4, count // 4
    # Close the two rounded ends locally. Near either extremum y changes
    # by less than a float32 display unit across several successive samples.
    first, last = fore + turn, aft + count - turn
    a = np.arange(first, last) % count
    b = (a + 1) % count
    d = (2 * fore - a) % count
    c = (d - 1) % count
    cap = [np.c_[a, b, c], np.c_[a, c, d]]
    for index, axis in ((0, -1), (-1, 1)):
        faces = cap.copy()
        points = [q[index]]
        for i, end in enumerate((fore, aft)):
            use = np.arange(end - turn, end + turn + 1) % count
            points.append(q[index, use].mean(0, keepdims=True))
            faces.append(np.c_[use, np.roll(use, -1), np.full(len(use), count + i)])
        f = np.vstack(faces)
        piece.put("gpVinyl", np.vstack(points), f if hand == axis else f[:, ::-1], "Card hem", 194)


def card(piece, hand, rear, params):
    """Graded section with a turned seal at the belt line. No guessed glass mechanism."""
    profile = interpolate(
        [
            (-40, 813, 3, 43),
            (-21, 815, 24, 17),
            (38, 815, 33, 3),
            (145, 812, 40, 0),
            (319, 804, 49, 0),
            (502, 792, 44, 0),
            (552, 793, 40, 0),
            (585, 799, 31, 6),
            (603, 806, 21, 15),
            (612, 811, 10, 22),
        ],
        8,
    )
    z, x, radius, end = profile.T

    def belt(y):
        fade = np.clip((2760 - y) / 720, 0, 1)
        return LOWER(y) - 18 + params.sill * fade - 10 * (1 - fade)

    # Preserve room for the pillar trim between the two door hems at
    # every height. Its forward datum follows the sedan door seam.
    edge_z = z + (62 + upturn(1580, rear)) * (1 - easing(z, -40, 251))
    center = POST(edge_z) + 18
    first = (center + 37 if rear else LEADING(z) + 10) + end
    last = (TRAILING(z) - 10 if rear else center - 37) - end
    t = np.linspace(0, 2 * np.pi, 192, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    norm = (c**10 + s**10) ** 0.1
    path = 0.5 + s / norm * 0.5
    y = first[:, None] + (last - first)[:, None] * path
    blend = np.clip((z[:, None] - 305) / 307, 0, 1)
    top = belt(y)
    height = z[:, None] + (top - 612) * blend**2
    height += (62 + upturn(y, rear)) * (1 - easing(height, -40, 251))

    def taper(u, v):
        if not rear:
            return 0
        # Follow the narrowing rear door shoulder as the glass sill rises.
        phase = np.clip((u - 1620) / 942, 0, 1)
        return np.clip((v - 510) / 125, 0, 1) * (19 + 37 * phase)

    ax = x[:, None] + c / norm * radius[:, None] - blend * 0.19 * (top - 597)
    ax -= taper(y, height)
    q = np.stack([hand * ax, y, height], axis=2)
    piece.skin("gpVinyl", q, caps=False, label="Molded side card")
    close_card(piece, q, hand)
    # A straight inner lip ends before the tight turn of each moulded cap.
    # A tube following the corner itself would fold on its inner radius.
    ys = np.linspace(last[-1] - 7, first[-1] + 7, 201)
    zs = belt(ys)
    xs = x[-1] - radius[-1] - 0.19 * (zs - 597) - taper(ys, zs)
    seam(piece, np.c_[hand * xs, ys, zs], "Inner weatherstrip", 5.6, False)
    seam(piece, q[39, 49:144], "Belt welt", 1.9, False)


def cushion(piece, hand, rear):
    """Sculpted leather insert with pinched edges between the sewn ribs."""
    if rear:
        controls = [
            (1635, 434, 446),
            (1671, 361, 480),
            (1888, 291, 525),
            (2184, 299, 555),
            (2448, 355, 568),
            (2517, 439, 539),
            (2538, 485, 494),
        ]
    else:
        controls = [
            (737, 426, 437),
            (817, 350, 457),
            (976, 300, 483),
            (1216, 277, 521),
            (1438, 346, 534),
            (1508, 395, 516),
            (1520, 456, 467),
        ]
    shape = np.array(controls)
    lo, hi = shape[0, 0], shape[-1, 0]
    ribs = 14 if not rear else 15
    u, v = np.meshgrid(np.linspace(0, 1, ribs * 15 + 1), np.linspace(0, 1, 67))
    y = lo + u * (hi - lo)
    low, high = np.moveaxis(PchipInterpolator(shape[:, 0], shape[:, 1:])(y), -1, 0)
    z = low + (high - low) * v
    pinch = np.sin(u * ribs * np.pi) ** 2
    edge = np.clip(v * (1 - v) * u * (1 - u) * 90, 0, 1)
    seat = 742.2 - 12 * edge**0.4 - 5 * pinch**0.54
    q = np.stack([hand * seat, y, z], axis=2)
    piece.patch("gpInsert", q, -hand * X, label="Pleated door insert", light=175 + 24 * pinch + 20 * edge)
    outer = np.vstack([q[0], q[1:, -1], q[-1, -2::-1], q[-2:0:-1, 0]])
    piece.patch("gpWelt", [outer, outer + hand * 45 * X], ring=True, flip=hand < 0, label="Inset reveal")
    # The end seams are under 12 mm tall and the pleated edge has long,
    # steep spans beside them. Roll the welt at constant arc length so the
    # 2 mm bead can round each corner without doubling back.
    edge = np.vstack([outer, outer[0]])
    along = arc(edge)
    steps = int(np.ceil(along[-1]))
    path = PchipInterpolator(along, edge)(np.arange(steps) * (along[-1] / steps))
    seam(piece, gaussian_filter1d(path, 2.4, axis=0, mode="wrap"), "Door welt", 2, closed=True)
    for i in range(1, ribs):
        piece.pipe("gpStitch", q[:, 15 * i], 0.93, 9, label="Inset tuck")


def release(piece, hand, rear):
    f = face_at((746 * hand, 1857 if rear else 978, 445), -hand * Y)
    f = f.offset(0, 0, 0, hand * -9.5)
    # Asymmetric return around a forward hinge.
    outline = []
    for d, w, h, r in [
        (-39, 222, 103, 49),
        (32, 236, 111, 54),
        (44, 227, 99, 46),
        (45, 204, 74, 35),
        (30, 186, 61, 29),
    ]:
        p = rounded(0, 0, w, h, r, 20)
        p[:, 1] *= 1 - 0.22 * p[:, 0] / 119 * hand
        outline.append((d, p))
    f.loft("Handle escutcheon", "gpVinyl", outline)
    f.flat("Handle well", "gpDeep", outline[-1][1], 30)
    f.key("Latch tab", "gpWelt", -65 * hand, 7, 39, 29, 12, 28, 43, 4)
    f.key("Latch indicator", SIGNAL, -72 * hand, 7, 6.2, 23, 3, 42, 44, 0.8)
    f.key("Lock slider", "gpRubber", -55 * hand, 6, 18, 26, 5, 42, 47, 2)
    if not rear:
        f.key("Power lock", BLACK, -4, -48, 55, 17.5, 7, 33, 47, 3)
        f.print("LOCK", -2, -48, 47.18, 3.75, 0.59, BONE)
    piece.panel(f)
    t = np.linspace(0, 1, 39)
    center = 61 * hand - t * hand * 97
    d = 36 + 16 * np.sin(t * 2) + 7 * t
    rings = []
    for u, depth, r in zip(center, d, t, strict=True):
        x, y = rounded(0, 0, 14 - 4 * r, 25 - 8 * r, 5 - 2 * r, 8).T
        rings.append(f.at(u, y + 3.5 * np.cos(r * np.pi), depth + x))
    piece.skin("gpChrome", rings, label="Interior pull")


def grille(f, w, h, name):
    """Dished oval with a perforated face over a darker speaker cavity."""
    rim = circle(0, 0, 1, 120)
    f.loft(
        name,
        "gpWelt",
        [(d, rim * [w / 2 - r, h / 2 - r]) for d, r in [(-12, 1), (0, 0), (5, 2), (7, 6), (7, 10), (4, 13)]],
    )
    holes = []
    for i in range(-int(h / 13), int(h / 13) + 1):
        for j in range(-int(w / 14), int(w / 14) + 1):
            x, y = 7.3 * (j + (i % 2) * 0.5), 6.3 * i
            if (x / (w / 2 - 17)) ** 2 + (y / (h / 2 - 17)) ** 2 < 1:
                holes.append(circle(x, y, 2.06, 12))
    panel = rim * [w / 2 - 13, h / 2 - 13]
    f.flat(name + " perforations", "gpVinyl", panel, 4, holes)
    f.flat(name + " backing", "gpDeep", panel, 1)


def pod(piece, hand, rear):
    stations = [
        (762, -hand * 757, 391, 14, 12),
        (807, -hand * 739, 364, 33, 35),
        (906, -hand * 728, 335, 55, 46),
        (1002, -hand * 723, 299, 65, 51),
        (1104, -hand * 724, 262, 68, 51),
        (1281, -hand * 727, 248, 64, 49),
        (1402, -hand * 753, 258, 42, 42),
        (1450, -hand * 772, 289, 22, 21),
    ]
    if rear:
        stations = [(y + 878, ax, z + 21, r, h) for y, ax, z, r, h in stations]
    piece.loft("gpVinyl", stations, Y, -X, 3.54, 88, 7, label="Armrest and pull")
    shift = 878 if rear else 0
    p = -Y + 0.355 * Z
    f = face_at((707 * hand, 970 + shift, 360 + 21 * rear), -X, p)
    f.key("Window flags", "gpWelt", 0, 0, 66, 159, 24, -28, 3, 5)
    master = hand == 1 and not rear
    if master:
        f.cap("Mirror well", BLACK, 0, 52, 18, 3, 5, 1.2)
        f.cap("Mirror stick", "gpVinyl", 0, 52, 10.1, 5, 20, 2.9)
        f.print("L", -22, 51, 3.23, 3.7, 0.68, BONE)
        f.print("R", 22, 51, 3.23, 3.7, 0.68, BONE)
        f.key("Window lock", BLACK, 0, 18, 43, 15, 6, 3, 7)
        f.print("LOCK", 0, 18, 7.12, 3, 0.62, BONE)
    for i in range(4 if master else 1):
        x = (-1 if i % 2 == 0 else 1) * 14 if master else 0
        y = -13 - (i // 2) * 37 if master else 0
        f.key("Window switch", BLACK, x, y, 24, 32, 8, 3, 7, 1.4)
        f.key("Rocker", "gpRubber", x, y, 19, 28.5, 6, 6, 14, 3)
        f.stroke(
            "Power window mark",
            BONE,
            [(x - 6, y - 4), (x + 6, y - 4), (x + 6, y + 4), (x, y + 4), (x - 6, y), (x - 6, y - 4)],
            14.12,
            0.71,
        )
    piece.panel(f)
    grab = face_at((717 * hand, 1179 + shift, 299 + rear * 21), -X, -Y + 0.092 * Z)
    grab.key("Hand pull", "gpWelt", 0, 0, 61, 165, 28, -19, 9, 4)
    grab.key("Recess", "gpDeep", 0, 0, 45, 146, 19, 8.88, 9.44, 0.25)
    piece.panel(grab)


def lower(piece, hand, rear):
    if not rear:
        f = face_at((757 * hand, 680, 156), -hand * Y)
        f.cap("Front woofer bezel", "gpVinyl", 0, 0, 86, -44, -4, 8, 96)
        grille(f, 164, 161, "Front door speaker")
        piece.panel(f)
    aft = 2267 if rear else 1420
    f = face_at((765 * hand, aft, 148 if rear else 71), -hand * Y)
    f.key("Reflector surround", "gpRubber", 0, 0, 142, 51, 24, -48, 1, 3)
    f.key("Door courtesy", "gpRedLens", 0, 0, 128, 36, 16.5, 0.6, 6, 2)
    for x in range(-53, 54, 4):
        y = 15 if abs(x) < 46 else 10
        f.stroke("Fluting", SIGNAL, [(x, -y), (x, y)], 6.08, 0.56)
    piece.panel(f)
    y0 = 1930 if rear else 1061
    half = 216 if rear else 266
    outline = []
    for z, w, d in [
        (15, 0.73, 13),
        (33, 0.88, 26),
        (92, 0.98, 41),
        (144, 1, 48),
        (165, 0.99, 47),
        (166, 0.978, 42),
        (144, 0.96, 42),
        (91, 0.94, 32),
        (45, 0.86, 17),
    ]:
        q = rounded(748, y0, d * 2, w * 2 * half, min(d - 0.1, 29), 23)
        # Keep the circular ends and subdivide both long edges so they
        # can curve with the rear step instead of spanning a straight chord.
        top, bottom = np.split(q, 2)
        q = np.vstack(
            [
                top,
                np.linspace(top[-1], bottom[0], 51)[1:-1],
                bottom,
                np.linspace(bottom[-1], top[0], 51)[1:-1],
            ]
        )
        current = np.column_stack((q[:, 0] * hand, q[:, 1], z + 0.04 * (q[:, 1] - y0) + (1 if rear else 3)))
        # Keep a real lip and return over the varying bottom edge.
        current[:, 2] += (24 + upturn(current[:, 1], rear)) * (1 - easing(z, 15, 189))
        outline.append(current)
    piece.patch("gpVinyl", outline, ring=True, flip=hand < 0, label="Open map pocket")
    for ring, mat, direction, name in [
        (outline[0], "gpVinyl", -Z, "Pocket underside"),
        (outline[-1], "gpWelt", Z, "Pocket base"),
    ]:
        left, right = np.split(np.roll(ring, -23, axis=0), 2)
        piece.patch(mat, [left, right[::-1]], direction, label=name)


def build(studio, params):
    for hand, side, name in OCCUPANTS:
        for rear in (False, True):
            key = "Rear" if rear else "Front"
            title = ("Left rear" if hand == 1 else "Right rear") if rear else name
            piece = studio.part(
                "card" + key + "." + side,
                title + " door trim",
                "doorCards",
                "Closed sedan door trim. Pocket, pleats, switches and seals are visual estimates.",
                (hand * 620, 0, 0),
                "roadTest",
                "handbook",
                "speakers",
            )
            card(piece, hand, rear, params)
            cushion(piece, hand, rear)
            release(piece, hand, rear)
            pod(piece, hand, rear)
            lower(piece, hand, rear)
