"""2002 Camaro Neutral leather study. Preserve the single shared cover design.

All pad widths, piping, switches, recliner shapes and belt paths are estimates.
The visible belt ends deliberately stop before the unverified anchorage points.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from vehicles.common.kit import ring_points
from vehicles.common.mesh import unit
from vehicles.gp97.assembly.craft import X, Y, Z, face_at
from vehicles.gp97.assembly.seats import quilt, seam

from .cabin import C, emit, piece, seating
from .panels import outline, paired


def cushion(part, rear):
    x, y, z = seating(rear)
    # Station from SgRP, center height, half width, half thickness, side bolster.
    if rear:
        controls = [
            (-346, -49, 143, 12, 0), (-338, -43, 182, 36, 5), (-319, -44, 208, 54, 16),
            (-269, -56, 221, 63, 25), (-183, -79, 223, 62, 45), (-48, -94, 220, 56, 60),
            (41, -87, 207, 52, 42), (88, -61, 175, 41, 12), (102, -52, 149, 19, 0),
        ]
    else:
        controls = [
            (-453, -14, 151, 14, 0), (-447, -11, 192, 32, 1), (-429, -12, 230, 52, 4),
            (-384, -17, 247, 65, 10), (-305, -31, 251, 69, 24), (-222, -56, 249, 67, 42),
            (-120, -78, 242, 62, 47), (-4, -87, 234, 57, 36), (68, -81, 221, 49, 14),
            (107, -72, 204, 32, 5), (117, -70, 145, 12, 0),
        ]
    c = np.array(controls, float)
    station = c[:, 0] + y
    positions = np.c_[station, np.full(len(c), -x), z + c[:, 1], c[:, 2:4]]
    at = PchipInterpolator(station, positions[:, 2:])
    rise = PchipInterpolator(station, c[:, -1])
    power = 3.6 if rear else 4.1

    def pillow(s, a, b):
        return rise(s) * np.maximum(0, b)**1.5 * np.exp(-((abs(a) - 0.78) / 0.21)**2)

    def wrap(q, stations, a, b):
        q[..., 2] += pillow(stations[:, :1], a, b)
        return q

    pad = part.loft("leather", positions, Y, -X, power, 192, 10, warp=wrap, label="Seat cushion")
    for i in (11, 85):
        seam(part, pad[:, i], "Cushion boxing", 0.95)

    def insert(u, v, depth):
        s = y + (-331 + 369 * v if rear else -442 + 472 * v)
        height, width, thick = np.moveaxis(at(s), -1, 0)
        a = u * ((0.712 - 0.047 * v) if rear else (0.698 - 0.112 * v))
        b = (1 - abs(a)**power)**(1 / power)
        level = height + thick * b + pillow(s, a, b)
        return np.stack((x + width * a, s, level + depth + 1.7), axis=-1)

    quilt(part, insert, 7 if rear else 8, 0.52, "Longitudinal cushion pleats")


def backrest(part, rear):
    x, y, z = seating(rear)
    # Height, fore/aft deviation, half width, half thickness, wing projection.
    # The front head restraint grows out of the back. No separate headrest posts.
    if rear:
        controls = [
            (-21, 0, 214, 13, 0), (2, 0, 236, 35, 16), (39, -6, 248, 40, 26),
            (138, -9, 249, 44, 29), (297, -16, 246, 44, 26), (396, -21, 240, 42, 9),
            (433, -24, 219, 39, 2), (447, -25, 200, 28, 0), (C["rearBackRise"], -26, 169, 9, 0),
        ]
    else:
        controls = [
            (-45, 23, 155, 21, 0), (-29, 19, 203, 48, 17), (20, 4, 227, 68, 41),
            (94, -8, 237, 75, 55), (204, -6, 241, 72, 67), (297, -5, 231, 66, 55),
            (379, -8, 210, 60, 34), (438, -17, 184, 57, 19), (494, -30, 154, 56, 8),
            (558, -48, 140, 61, 4), (612, -61, 134, 61, 3), (648, -73, 113, 48, 0),
            (669, -81, 81, 28, 0), (677, -84, 38, 11, 0),
        ]
    c = np.array(controls, float)
    angle = np.deg2rad(C["fold99" if rear else "recline99"])
    station = c[:, 0] + z
    center = y + (76 if rear else 79) + c[:, 1] + c[:, 0] * np.tan(angle)
    positions = np.c_[station, np.full(len(c), x), center, c[:, 2:4]]
    at = PchipInterpolator(station, positions[:, 2:])
    rise = PchipInterpolator(station, c[:, -1])
    power = 4.4 if rear else 3.7

    def wing(s, a, b):
        return rise(s) * np.exp(-((abs(a) - 0.74) / 0.23)**2) * np.maximum(-b, 0)**1.6

    def wrap(q, stations, a, b):
        q[..., 1] -= wing(stations[:, :1], a, b)
        return q

    pad = part.loft("leather", positions, Z, X, power, 192, 10, warp=wrap, label="Rolled backrest")
    for i in (10, 86, 107, 181):
        seam(part, pad[:, i], "Backrest boxing", 0.95, double=i >= 96)

    def front(s, a, relief):
        position, width, thick = np.moveaxis(at(s), -1, 0)
        b = -(1 - abs(a)**power)**(1 / power)
        p = position + b * thick - wing(s, a, b)
        return np.stack((x + a * width, p - relief, s), axis=-1)

    def panel(u, v, depth):
        # Taper and round the corners where the pleats meet the head restraint.
        s = z + (77 + 311 * v if rear else -20 + 484 * v)
        s -= 23 * u**4 * v**5
        a = (0.68 if rear else 0.578 + 0.107 * v**2) * u * (1 - 0.09 * v**9)
        return front(s, a, depth + 1.7)

    quilt(part, panel, 7 if rear else 8, 0.49 if rear else 0.62, "Backrest pleats")
    t = np.linspace(0, 1, 57)
    for sign in [-1, 1]:
        outer = 0.989 if rear else 0.947
        inner = (0.68 if rear else 0.685) * 0.91
        level = z + (365 if rear else 441) + (41 if rear else 98) * t
        line = front(level, sign * (inner + (outer - inner) * t), 0.76)
        seam(part, line, "Shoulder seam", 0.85)
    if rear:
        # The lower row is a separate round bolster in views 17 and 18.
        # Follow the backrest rather than copying the rear cushion onto it.
        u, v = np.meshgrid(np.linspace(-1, 1, 7 * 24 + 1), np.linspace(0, 1, 44))
        level = z - 17 + 94 * v
        ribs = np.sin((u + 1) * 7 * np.pi / 2)**2
        roll = (34 + 5.1 * ribs**0.55) * np.sin(np.pi * v)**0.7
        q = front(level, (0.72 + 0.04 * (1 - v)) * u, roll + 3.1)
        part.patch("insert", q, -Y, label="Rear lumbar roll")
        for edge in (q[0], q[-1], q[:, 0], q[:, -1]):
            seam(part, edge, "Roll binding", 0.9)
        for line in range(1, 7):
            part.pipe("stitch", q[:, line * 24], 0.79, 8, label="Roll tuck")


def recliner(arm):
    """The rising black pull encloses an open, tapered slot over the Neutral valance."""
    outside = outline([(-76, -1), (-65, -16), (-42, -19), (46, -11), (80, 3),
                       (83, 12), (54, 15), (-15, 18), (-56, 18)], 1)
    inside = outline([(-68, 0), (-55, -11), (-37, -12), (16, -5), (30, 0),
                      (27, 7), (-25, 11), (-57, 11)], 1)
    face = outside.difference(inside)
    arm.flat("Lever", "gloss", face, 18)
    arm.flat("Lever", "gloss", face, 6, reverse=True)
    for hole, shape in ((False, outside), (True, inside)):
        p = ring_points(sh.orient_polygons(shape), 192)
        arm.loft("Handle rim", "gloss", [(6, p), (18, p)], reverse=hole)
    arm.cap("Release pivot", "trim", 65, 2, 9, -3, 11, 1.2)


def hardware():
    """Outboard recliner lever and shoulder guide. The right form is a visual reflection."""
    x, y, z = seating()
    part = piece("Seat side trim")
    face = face_at([x + 231, y - 173, z - 81], Y, Z)
    face.key("Seat valance", "sand", 0, 0, 464, 89, [32, 44, 31, 23], -31, 17, 10)
    recliner(face.offset(92, 19, 17, 12))
    part.panel(face)
    loop = np.array([
        [132, 271, 586], [199, 276, 587], [218, 283, 577], [218, 293, 544],
        [213, 295, 527], [192, 294, 521], [135, 283, 521],
    ]) + [x, y, z]
    part.pipe("sand", loop, 5.5, count=20, step=4, label="Shoulder guide")
    return emit(part, "seatHardware")


def restraint():
    x, y, z = seating()
    part = piece("Visible belt webbing and buckle")
    # The guide and upper webbing are visible from the door. End near the
    # pillar, without defining a fastening point or retractor behind it.
    path = np.array([
        (0, 294, 53, -61), (1, 286, 87, 86), (2, 256, 182, 302), (3, 205, 252, 470),
        (4, 180, 284, 552), (5, 184, 314, 598), (6, 265, 434, 676), (7, 346, 495, 691),
    ])
    p = PchipInterpolator(path[:, 0], path[:, 1:])(np.linspace(0, 7, 151)) + [x, y, z]
    tangent = unit(np.gradient(p, axis=0))
    across = unit(np.cross(Y, tangent))
    perpendicular = unit(np.cross(tangent, across))
    u = np.linspace(-1, 1, 17)
    rows = p[:, None] + across[:, None] * (23 * u)[:, None] - perpendicular[:, None] * (1.2 * u**2)[:, None]
    part.patch("belt", rows, label="Resting front webbing")
    for i in (0, -1):
        part.pipe("welt", rows[:, i], 0.75, 9, label="Webbing selvedge")
    tongue = face_at([x + 217, y + 229, z + 404], Y, Z)
    tongue.key("Sliding latch grip", "sand", 0, 0, 63, 31, 9, -11, 9, 4)
    tongue.key("Latch face", "steel", 0, -26, 26, 29, 5, -3, 2, 1.5)
    tongue.key("Latch opening shadow", "liner", 0, -29, 12, 10, 2, 2, 2.3, 0.1)
    part.panel(tongue)
    part.pipe("trim", [[x - 227, y + 75, z - 65], [x - 247, y + 28, z + 6]], 12, label="Buckle stalk")
    part.block("sand", [x - 247, y + 14, z + 44], [34, 46, 85], 9, label="Buckle shell")
    part.block("vermilion", [x - 247, y + 11, z + 87], [26, 29, 9], 4, label="Release")
    return emit(part, "belt")


def power():
    x, y, z = seating()
    part = piece("AG1 controls")
    face = face_at([x + 231, y - 284, z - 80], Y, Z)
    for i in (-1, 1):
        face.key("Power rocker", "trim", i * 37, 0, 18, 22, 4, 16, 25, 2)
        face.key("Rocker ridge", "dash", i * 37, 0, 15, 4, 1.5, 25, 26, 0.5)
    face.cap("Switch ring", "trim", 0, 0, 13, 16, 23)
    face.cap("Round control", "dash", 0, 0, 9, 23, 29)
    part.panel(face)
    return emit(part, "power")


def center_back():
    """Center of the single folding rear back and the short raised divider below it."""
    _, y, z = seating(True)
    part = piece("Rear center section")
    stations = [
        [z + dz, 0, y + dy, width, depth] for dz, dy, width, depth in [
            (-12, 91, 146, 24), (12, 93, 132, 49), (126, 131, 126, 51),
            (298, 224, 113, 52), (412, 280, 137, 47), (446, 291, 153, 34), (453, 290, 168, 14),
        ]
    ]
    center = part.loft("leather", stations, power=4.8, count=104, per_span=9,
                       label="Continuous back center")
    for side in (-1, 1):
        seam(part, center[:, 78 + side * 12], "Rear center welt", 1.15)
    tunnel = [
        [y + dy, 0, z + dz, width, depth] for dy, dz, width, depth in [
            (-453, -119, 89, 46), (-390, -118, 104, 51), (-258, -117, 112, 55),
            (-227, -97, 114, 67), (-185, -62, 116, 94),
            (-122, -33, 122, 117), (-27, -19, 119, 128), (38, -15, 97, 132),
            (101, -20, 82, 112), (151, -48, 70, 79),
        ]
    ]
    part.loft("carpet", tunnel, Y, -X, power=3, count=112, label="Raised rear tunnel")
    return emit(part, "bench")


def build():
    half = {}
    for rear, key in ((False, "frontSeat"), (True, "rearSeat")):
        part = piece(key)
        cushion(part, rear)
        backrest(part, rear)
        half.update(emit(part, key))
    half.update(hardware())
    half.update(restraint())
    return {**paired(half, left=power()), **center_back()}
