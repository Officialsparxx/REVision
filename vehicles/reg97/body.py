"""Regal lower shell, wheel openings and deck surfaces.

s follows the left belt from grille centre to tail centre. Along the doors
it is Y. Each end turns in plan and has its own height and bumper sections.
The upper boundary is shared with the hood, pillars and deck.
"""

import numpy as np

from .datums import HUB, NOSE, TAIL, WB, WIDTH
from .surface import bell, curve, mix, smooth, span, xyz

F, R = -1680.0, 4450.0
COWL, BACK = 355.0, 3020.0
DECK_EDGE = 619.0
EDGE = 392.0
# Estimated longitudinal ordinates in mm. Guide views and chosen stations
# are described in docs/regal-1997.md. s is deliberately not arc length.
belt = curve(
    (F, 768),
    (-1380, 759),
    (-1190, 756),
    (-960, 770),
    (-800, 793),
    (-500, 826),
    (-300, 864),
    (0, 914),
    (COWL, 949),
    (650, 951),
    (1480, 978),
    (2190, 1006),
    (2600, 1035),
    (BACK, 1055),
    (3300, 1046),
    (3630, 1023),
    (3890, 996),
    (R, 1004),
)
clad = curve((F, 390), (-650, 398), (0, 405), (1400, 424), (2700, 444), (3380, 466), (R, 457))
floor = curve(
    (F, 210),
    (-620, 233),
    (-392, 219),
    (392, 199),
    (1750, 204),
    (WB - 392, 210),
    (WB + 392, 247),
    (3560, 248),
    (3900, 253),
    (R, 253),
)
swage = curve((F, 490), (-850, 504), (-392, 521), (420, 563), (1720, 590), (2410, 602), (3300, 615), (R, 604))
# Plan sections. Depth fraction runs from the middle of the bumper to
# the tangent on the side. Independent of the shoulder's vertical roll.
_plan_x = curve(
    (0, 0), (0.2, 0.26), (0.4, 0.52), (0.56, 0.723), (0.69, 0.858), (0.80, 0.941), (0.90, 0.986), (1, 1)
)
_plan_y = curve(
    (0, 0), (0.08, 0.003), (0.25, 0.031), (0.45, 0.117), (0.60, 0.218), (0.73, 0.382), (0.84, 0.584), (1, 1)
)
_front = curve(
    (160, 115),
    (205, 78),
    (230, 61),
    (285, 50),
    (369, 29),
    (409, 16),
    (457, 1),
    (477, 0),
    (508, 5),
    (545, 26),
    (572, 49),
    (615, 63),
    (690, 78),
    (736, 97),
    (757, 107),
    (768, 120),
    (830, 196),
)
_rear = curve(
    (200, 145),
    (281, 81),
    (311, 52),
    (405, 30),
    (475, 16),
    (540, 3),
    (575, 0),
    (615, 5),
    (652, 33),
    (689, 95),
    (726, 129),
    (795, 130),
    (871, 139),
    (936, 147),
    (975, 134),
    (992, 136),
    (1004, 157),
    (1080, 100),
)


def window(s, a, b, r):
    return smooth((s - a) / r) * smooth((b - s) / r)


def pocket(s, z, u, v, a, b, n=4):
    return smooth((1.2 - ((abs(s) - u) / a) ** n - ((z - v) / b) ** n) * 1.8)


def side(s, z, lift=0, *, recessed=True):
    """Sample parent sheet, plus normal-like offset for reveals or trim."""
    s, z = np.broadcast_arrays(s, z)
    front, rear = s < -500, s > 3300
    q = np.where(front, (s - F) / (-500 - F), np.where(rear, (R - s) / (R - 3300), 1))
    x, y = _plan_x(q), _plan_y(q)
    dz = np.maximum(0, belt(s) - z)
    width = WIDTH / 2 - 9.6 - 11 * bell((s - 1330) / 855) - 13 * (1 - y)
    width -= 11 * bell((s + 490) / 460) + 9 * bell((s - 3390) / 410)
    # Upper roll and the slightly concave break below the door highlights.
    roll = 104 * (1 - np.sqrt(np.clip(1 - (np.maximum(0, 1 - dz / 176)) ** 2, 0, 1))) + 22 * bell(dz / 252)
    width -= roll * smooth((q - 0.56) / 0.44) + 2.1 * bell((dz - 245) / 57)
    width -= 14 * bell((z - 428) / 142) + 56 * bell((z - 157) / 154)
    width += 5.8 * smooth((clad(s) - z) / 7.0)
    width += 3.2 * bell((z - clad(s) - 8) / 6)
    # Wheel lip is local to each arch. It does not change track.
    dist = np.minimum(abs(s), abs(s - WB))
    arch = (dist**2.28 + np.maximum(0, z - HUB) ** 2.28) ** (1 / 2.28)
    width += 9 * bell((arch - 400) / 38) + 3 * bell((arch - 397) / 9)
    # Recesses carry through the end surfaces, including below the lights.
    df, dr = abs(s - F), abs(R - s)
    lamp_centre = 675 + 46 * smooth((df - 432) / 659)
    recess = 36 * pocket(df, z, 0, 653, 392, 82) + 33 * pocket(df, z, 797, lamp_centre, 366, 69)
    recess += 30 * pocket(df, z, 0, 305, 792, 43, 10)
    recess += 10 * pocket(dr, z, 0, 831, 909, 107, 6)
    recess += 75 * pocket(dr, z, 0, 794, 222, 124, 8)
    # Small pull cups. Keep the stock finish inside each pocket.
    for sy, sz in PULLS:
        width -= 13 * pocket(s, z, sy, sz, 105, 42)
    # A transverse normal in the horizontal plane keeps relief continuous
    # through the bumper ends and out onto the flanks.
    t = np.pi / 2 * smooth((q - 0.31) / 0.69)
    if not recessed:
        recess = 0
    a = NOSE + _front(z) + recess
    b = TAIL - _rear(z) - recess
    pos = np.where(front, mix(a, -500, y), np.where(rear, mix(b, 3300, y), s))
    return xyz(width * x + lift * np.sin(t), pos + lift * np.cos(t) * np.sign(s - 1400), z)


PULLS = [(1398.0, 795.0), (2393.0, 839.0)]
# Door cutlines are functions of height, not constant-Y planes.
leading = curve((180, 552), (250, 526), (360, 496), (560, 474), (726, 478), (857, 497), (954, 550))
post = curve((180, 1630), (290, 1589), (539, 1569), (811, 1569), (983, 1600))
trailing = curve(
    (180, 2235),
    (250, 2299),
    (387, 2332),
    (532, 2382),
    (671, 2470),
    (759, 2594),
    (849, 2647),
    (945, 2659),
    (1043, 2652),
)


def opening(y, z):
    """Signed side projection. Positive in metal, negative in wheel wells."""
    dy = np.minimum(abs(y), abs(y - WB))
    dz = np.maximum(z - HUB, 0)
    return ((dy / EDGE) ** 2.30 + (dz / np.where(y < 1300, 398, 393)) ** 2.30) ** (1 / 2.30) - 1


def bumper_edge(z, rear=False):
    """Longitudinal station where the bumper joint touches the arch lip."""
    rise = (z - HUB) / (393 if rear else 398)
    offset = EDGE * (1 - rise**2.30) ** (1 / 2.30)
    return WB + offset if rear else -offset


def arch(car, name, centre, ry):
    angle = span(0, np.pi, 228)
    y = centre + EDGE * np.sign(np.cos(angle)) * abs(np.cos(angle)) ** (2 / 2.30)
    z = HUB + ry * np.sin(angle) ** (2 / 2.30)
    edge = side(y, z)
    inside = xyz(623, y, z)
    car.patch(name + ".liner", "under", np.stack([edge, edge - [12, 0, 2], inside]), [0, 0, -1])
    car.patch(name + ".liner", "under", np.stack([inside, xyz(623, y, 202.0)]), [1, 0, 0])
    car.bead(name + ".hem", "pearl", edge, 2.6)
    for pos, sign in ((centre - EDGE, 1), (centre + EDGE, -1)):
        z = span(floor(pos), HUB, 25)
        p = side(pos, z)
        car.patch(name + ".liner", "under", np.stack([p, xyz(623, pos, z)]), [0, sign, 0])
        car.bead(name + ".hem", "graphite", p, 2)


def sheet(car):
    """Keep the arch and shut lines independently editable on one side surface."""
    arch(car, "frontWing", 0, 398)
    arch(car, "quarter", WB, 393)
    for name, a, b in [("nose", F, -EDGE), ("wings", -EDGE, WB + EDGE), ("tail", WB + EDGE, R)]:
        s = span(a, b, int(np.ceil((b - a) / (4.4 if name == "wings" else 5.3))))
        u = s[:, None]
        outward = [1, (-1 if a < 0 else 1), 0]
        bottom = clad(u)
        z = mix(floor(u), bottom, span(0, 1, 42))
        if name == "wings":
            split_sheet(car, side(u, z), lower=True)
        else:
            if name == "tail":
                car.patch("tail.lower.L", "graphite", side(u, z), outward, paired=False)
                notch = 60 * window(R - u, 425, 674, 43)
                zr = mix(floor(u) + notch, bottom, span(0, 1, 42))
                car.patch("tail.lower.R", "graphite", side(u, zr) * [-1, 1, 1], [-1, 1, 0], paired=False)
            else:
                car.patch(name + ".lower", "graphite", side(u, z), outward)
        z = mix(bottom, belt(u), 1 - (1 - span(0, 1, 125)) ** 1.56)
        if name == "wings":
            split_sheet(car, side(u, z))
        else:
            car.patch(name, "pearl", side(u, z), outward)
        if name == "wings":
            s = span(EDGE, WB - EDGE, 350)
        car.bead(name + ".reveal", "shadow", side(s, clad(s), 1), 3.2)
        car.bead(name + ".edge", "bright", side(s, clad(s) + 5, 1.6), 2.0)
        low = side(s, floor(s))
        if name != "tail":
            car.patch(name + ".return", "under", np.stack([low, low * [0.91, 1, 1] + [0, 0, -6]]), [0, 0, -1])
        else:
            for sign, lip in [(1, low), (-1, side(s, zr[:, 0]))]:
                inner = lip.copy()
                inner[:, 0] = 0.94 * lip[:, 0]
                inner[:, 1] = lip[:, 1] - 180 * smooth((s - 3160) / 600)
                inner[:, 2] += 6
                car.patch(
                    "tail.return", "under", np.stack([lip, inner]) * [sign, 1, 1], [0, 0, -1], paired=False
                )
    for k, fn in enumerate((leading, post, trailing)):
        z = span((250, 250, 251)[k], (belt(550), belt(1600), belt(2652))[k], 121)
        car.bead("shutLines", "gap", side(fn(z), z, -0.7), 2.35)
    y = span(526, 2299, 180)
    car.bead("shutLines", "gap", side(y, 250, -0.7), 2.2)
    # Sill and floor are light traps, no underbody or frame claims.
    s = span(EDGE, WB - EDGE, 150)
    car.patch("floor", "under", xyz(span(0, 827, 6), s[:, None], floor(s[:, None]) - 3), [0, 0, -1])
    # Close the underside visually behind the wheels. No exposed running gear.
    for a, b in [(-917, EDGE), (WB - EDGE, WB + 882)]:
        k = span(a, b, 136)[:, None]
        q = span(0, 1, 25)
        z = (
            194
            + 34 * bell((k - 1390) / 650)
            + 92 * q**5
            + 85 * smooth((-k - 690) / 230)
            + 105 * smooth((k - 3450) / 192)
        )
        car.patch("floor", "under", xyz(628 * q, k, z), [0, 0, -1])


def split_sheet(car, p, lower=False):
    """Slice the two side fields in YZ at the three door seams.

    Split straddling faces against the true boundary. A common intersection
    vertex is shared by each pair of adjacent facets on the same panel.
    """
    ids = np.arange(p.shape[0] * p.shape[1]).reshape(p.shape[:2])
    f = np.stack([ids[:-1, :-1], ids[1:, :-1], ids[1:, 1:], ids[:-1, 1:]], axis=-1).reshape(-1, 4)
    p = p.reshape(-1, 3)
    y, z = p[:, 1], p[:, 2]
    cutlines = [y - fn(z) for fn in (leading, post, trailing)]
    label = sum((d >= 0).astype(int) for d in cutlines)
    clearance = opening(y, z)
    label[clearance <= 1e-10] = -1
    material = "graphite" if lower else "pearl"
    for j, name in enumerate(("frontWing", "frontDoor", "rearDoor", "quarter")):
        if lower:
            name += ".lower"
        mask = label[f] == j
        part = f[mask.all(1)]
        if len(part):
            idx, inv = np.unique(part, return_inverse=True)
            car.add(name, material, p[idx], inv.reshape(-1, 4), True)
        cut = f[mask.any(1) & ~mask.all(1)]
        if not len(cut):
            continue
        # Preserve quads away from the junction and triangulate only the
        # convex slivers touching the seam.
        kept, index, faces = [], {}, []
        for face in cut:
            poly = []
            for a, b in zip(face, np.roll(face, -1)):
                if label[a] == j:
                    if a not in index:
                        index[a] = len(kept)
                        kept.append(p[a])
                    poly.append(index[a])
                if (label[a] == j) != (label[b] == j):
                    key = min(a, b), max(a, b)
                    if key not in index:
                        boundary = min(label[a], label[b])
                        da, db = (clearance if boundary < 0 else cutlines[boundary])[[a, b]]
                        index[key] = len(kept)
                        kept.append(mix(p[a], p[b], da / (da - db)))
                    poly.append(index[key])
            for i in range(2, len(poly)):
                faces.append((poly[0], poly[i - 1], poly[i]))
        car.add(name, material, np.array(kept), np.array(faces), True)
