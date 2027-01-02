"""Editable DXA exterior. Local millimetres, +Y aft, +X vehicle left.

Only transmission.json identifies the published datums. Remaining widths,
heights, drafts, blends, runouts and connector shapes are visual estimates
from the listed removed assembly. No functional gear teeth or drilled pattern.
"""

from hashlib import sha256

import numpy as np
import shapely as sh

from cabin.riviera97.surfaces import circle, rounded
from vehicles.common.mesh import unit
from vehicles.gp97.assembly.craft import Piece, X, Y, Z, along, face_at, interpolate, oval

from . import plate, transmission
from .cabin import emit
from .design import HERE, LS1, ROOT
from .profiles import slab

ZERO = np.zeros(3)
D = transmission.dimensions()


def shell(name):
    return Piece(name, "transmission", "DXA visual estimate", (0, 0, 0), ("vehicles/fbody/transmission.json",))


def hexagon(part, at, axis, radius, height, mat="steel", label="Fastener appearance"):
    """Six flats and an edge break, without an inferred shank, thread or wrench size."""
    u, v, w = along(axis)
    angles = (np.arange(6)[:, None] + np.array([-0.033, 0.033])) * np.pi / 3
    path = np.cos(angles.ravel())[:, None] * u + np.sin(angles.ravel())[:, None] * v
    rings = [np.asarray(at) + s * w + k * radius * path for s, k in (
        (0, 0.95), (0.09 * height, 1), (0.88 * height, 1), (height, 0.91),
    )]
    part.skin(mat, rings, label=label)


def front_slab(part, section, y0, y1, label, finish="cast"):
    """A planar cast feature with its two section coordinates along X and Z."""
    m = slab(section, -y1, -y0)
    # (depth, u, v) -> (u, -depth, v) is a proper rotation.
    part.put(finish, m.p[:, [1, 0, 2]] * [1, -1, 1], m.t, label)


def line(part, a, b, y0, y1, width=5.4, name="Front reinforcing web"):
    web = sh.LineString([a, b]).buffer(width / 2, quad_segs=8)
    front_slab(part, web, y0, y1, name)


def spline(part, origin, count, major, length, label, *, root_depth=1.3):
    """Smooth tooth shoulders around a single indexed section. Flank geometry unknown."""
    u, v, _ = along(Y)
    step = np.array([0, 0.15, 0.189, 0.21, 0.25, 0.282, 0.313, 0.345, 0.44, 0.5])
    level = np.array([0, 0, 0.018, 0.064, 0.38, 0.71, 0.958, 0.995, 1, 1])
    theta = np.r_[step, 1 - step[-2:0:-1]]
    raised = np.r_[level, level[-2:0:-1]]
    a = ((np.arange(count)[:, None] + theta) * (2 * np.pi / count)).ravel()
    radial = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
    depth = np.tile(raised, count) * root_depth
    root = major - root_depth
    section = [
        (0, root - 0.6, 0), (0.5, root - 0.17, 0.06), (1.0, root, 0.34),
        (1.43, root, 0.74), (1.9, root, 1), (2.4, root, 1), (length - 5, root, 1),
        (length - 2.7, root, 0.78), (length - 0.9, root, 0.26), (length, root, 0),
    ]
    part.skin("steel", [origin + y * Y + radial * (base + f * depth)[:, None]
                        for y, base, f in section], label=label)


def input_shaft(layout):
    tip = layout["tip_mm"][1]
    start = tip + D["tipLength"]
    end = start + D["splined"]
    radius = D["pilotTip"] / 2
    part = shell("12453260 exposed input")
    # View 4: center recess, end bevel, straight pilot, relief and flared root.
    # Omit the two darker wear bands on the used unit.
    part.turn("alloy", Y * tip, Y, [
        (5.8, 2.4), (5.55, 2.62), (3.5, 2.62), (1.7, 3.9),
        (0.16, 4.86), (0, 5.12), (0, radius - 0.96), (0.28, radius - 0.65),
        (1.5, radius - 0.06), (1.78, radius), (2.1, radius), (D["tipLength"] - 4, radius),
        (D["tipLength"] - 3.4, radius), (D["tipLength"] - 2.99, radius - 0.35),
        (D["tipLength"] - 2.48, radius - 0.42), (D["tipLength"] - 1.71, radius - 0.13),
        (D["tipLength"] - 1.2, 8.33), (D["tipLength"] - 0.48, 9.62),
        (D["tipLength"], 11.65),
    ], count=156, label="Pilot and countersink")
    spline(part, Y * start, D["input"], D["spline"] / 2, D["splined"], "26 spline appearance")
    part.turn("steel", ZERO, Y, [
        (end, 12.82), (end + 0.4, 12.71), (end + 1.9, 12.6),
        (end + 3.4, 12.6), (layout["bell"]["depth_mm"] + 12, 12.6),
    ], count=128, label="Plain shank to seal")
    return emit(part, "dxainput")


def face_plate(layout, survey):
    """Use the existing LS1 gear-side boss pattern and visible webs in view 3."""
    part = shell("1386-672-008 front adapter")
    guide = layout["bell"]
    face, back = guide["depth_mm"], D["shoulder"]
    planes = survey["planes"]
    bolts, ribs, pads = (np.asarray(planes[k]["xz_mm"]) for k in ("bolts", "stays", "pads"))
    # A shoulder is visible behind the raised webs. Add a true opening around
    # the input axis. External boss locations do not define machined holes.
    extent = sh.MultiPoint([*guide["lugs_xz_mm"], *guide["pins_xz_mm"], *bolts, (-49, 131), (55, 126)])
    perimeter = extent.convex_hull.buffer(12.3, quad_segs=16)
    opening = sh.Point(0, 0).buffer(20, quad_segs=48)
    front_slab(part, perimeter - opening, face + 16, back, "Recessed adapter web")
    for j, coords in enumerate((guide["lugs_xz_mm"], guide["pins_xz_mm"])):
        for x, z in coords:
            port = [x, face, z]
            part.turn("cast", port, Y, [(0, 11.2), (0.74, 12), (16, 13.3), (27, 12.1)],
                      count=64, label="Transferred bell pad")
            part.turn("steel" if j else "liner", port, -Y, [(0, 4.5), (0.18, 4.46)],
                      count=56, label="Locating mark" if j else "Unbored attachment mark")
    for p, q in ribs.reshape(2, 2, 2):
        line(part, p, q, face + D["webBack"], face + 17, 6.7, "Diagonal stay")
        for weight in (0.18, 0.41, 0.68):
            x, z = (1 - weight) * p + weight * q
            part.turn("cast", [x, face + 4.5, z], Y, [(0, 4.6), (1, 5.0), (13, 5.0)],
                      count=40, label="Round tooling pad")
    ring = float(np.median(planes["ring"]["radii_mm"]))
    if not 43 < ring < 68 or len(bolts) != D["frontCount"]:
        raise ValueError("Check the DXA adapter registration")
    for i, (x, z) in enumerate(bolts):
        p = np.array([x, z])
        direction = unit(p)
        line(part, direction * (ring - 2), p, face + 9.3, face + 18.4, 5.45)
        if i in (2, 4, 8, 10):
            mid = (p + bolts[i - 1]) / 2
            line(part, unit(mid) * ring, mid, face + 10.5, face + 18, 5.5)
            line(part, mid, p, face + 10.5, face + 18, 5.5)
        port = [x, face + D["boltBack"], z]
        part.turn("cast", port, Y, [(5.4, 11), (7, 11.85), (12, 13.2)], count=56, label="Head pad")
        part.turn("instrument", port, Y, [(4.2, 9.2), (5.45, 9.4)], count=56, label="Cover flange")
        hexagon(part, port, Y, 8.56, 4.25, "trim", "Front cover head estimate")

    # Outer rim and inner register joined by short spokes. The face lips and
    # actuator marks have no certified bolt spacing or seal diameters.
    for outer, inner in ((ring, ring - 4.5), (34, 20)):
        part.turn("alloy", ZERO, Y, [
            (face, outer - 0.6), (face + 0.72, outer), (face + 17.8, outer),
            (face + 17.8, inner), (face + 0.6, inner), (face, inner + 0.6),
        ], closed=True, count=168, label="Machined annular guide")
    for v in oval(9):
        line(part, v * 32.8, v * (ring - 3), face + 3.9, face + 17.3, 4.3)
    for i, (x, z) in enumerate(pads):
        port = [x, face, z]
        r = (7.4, 7.4, 10.6, 11.3, 10.5)[i]
        part.turn("cast", port, Y, [(0, r), (0.7, r + 0.52), (17.8, r + 1.3)], label="Raised cover pad")
        if i in (0, 1, 4):
            part.turn("steel", port, -Y, [(0, r * 0.46), (0.28, r * 0.38)],
                      count=52, label="Actuator mark" if i < 2 else "Inspection plug")
    part.turn("seal", ZERO, Y, [
        (face + 1.1, 19.88), (face + 1.5, 20.05), (face + 8, 20.05),
        (face + 8, 13), (face + 3, 12.6), (face + 2.2, 13.2), (face + 1.1, 17),
    ], count=132, closed=True, label="15635337 seal appearance")
    return emit(part, "dxaplate")


def body_points(stations, angles, rise=0.0):
    """A rounded asymmetric section. Flatten the flanks near the countershaft."""
    y, x, z, rx, rz = np.asarray(stations).T
    c, s = np.cos(angles), np.sin(angles)
    norm = (np.abs(c) ** 2.6 + np.abs(s) ** 2.6) ** (1 / 2.6)
    a, b = c / norm, s / norm
    # Front plate wider at the shoulder. A slight driver-side swell drops
    # into the countershaft oil pocket. Additional castings sit on this skin.
    u = x[:, None] + rx[:, None] * a * (1 + 0.049 * b - 0.034 * b**2)
    v = z[:, None] + rz[:, None] * b - 4.3 * np.maximum(-b, 0) * a
    return np.stack([u + rise * c, np.broadcast_to(y[:, None], u.shape), v + rise * s], axis=2)


def blank(part, stations, name, *, close=True):
    rows = interpolate(stations, 7)
    t = np.arange(176) * (-2 * np.pi / 176)
    part.skin("cast", body_points(rows, t), caps=close, label=name)
    return rows


def slice_at(section, positions):
    return np.column_stack([positions, *(np.interp(positions, section[:, 0], v) for v in section[:, 1:].T)])


def hoop(part, section, y, width, height, name, material="cast"):
    # Crown is smoothly drafted at both edges. Interpenetration on the
    # hidden foot prevents light leaks between the estimated surfaces.
    along_rib = np.array([-0.5, -0.38, -0.24, -0.15, 0, 0.15, 0.24, 0.38, 0.5])
    q = slice_at(section, y + width * along_rib)
    rise = height * np.array([-0.11, 0.19, 0.81, 0.97, 1, 0.97, 0.81, 0.19, -0.11])
    part.skin(material, body_points(q, np.arange(192) * (-2 * np.pi / 192), rise[:, None]),
              caps=False, label=name)


def longitudinal(part, section, left, angle, start, end, height, name):
    positions = np.linspace(start, end, 61)
    fade = np.minimum(np.clip((positions - start) / 8, 0, 1), np.clip((end - positions) / 9, 0, 1))
    r = np.array([-0.12, 0.16, 0.75, 0.94, 1, 0.94, 0.75, 0.16, -0.12])
    high = height * r[None, :] * (fade[:, None] * 0.88 + 0.12)
    center = angle if left else np.pi - angle
    theta = center - np.array([-0.056, -0.033, -0.016, -0.011, 0, 0.011, 0.016, 0.033, 0.056])
    part.patch("cast", body_points(slice_at(section, positions), theta, high), label=name)


def main_case():
    """Rib layout from views 10 and 17. The rear cone is a different casting."""
    p = shell("Skip-shift main case")
    h, split = D["span"] / 2, D["split"]
    front = D["shoulder"]
    section = blank(p, [
        (front, -1, -17, h + 19, 150), (front + 12, -1, -17, h + 18, 149),
        (front + 21, 0, -16, h + 14, 143), (D["rib1"], 0, -18, h + 6, 137),
        (D["rib2"], 0, -18, h - 1, 132), (D["rib3"], 0, -16, h - 4, 129),
        (413, 0, -15, h - 5, 127), (453, -4, -17, h - 6, 128),
        (489, -5, -20, h - 7, 132), (split - 14, -5, -21, h - 8, 137),
        (split, -5, -21, h - 8, 137),
    ], "Main case with drafted flanks", close=False)
    hoop(p, section, front + 2.1, 4.2, 1.7, "Front gasket edge", "steel")
    hoop(p, section, front + 10, 15.4, 7.2, "Case flange")
    for y in (D["rib1"], D["rib2"], D["rib3"]):
        hoop(p, section, y, 11.8, 6.8, "Transverse stiffening rib")
    for left in (True, False):
        for i, a in enumerate((0.73, 0.34, 0.069, -0.19, -0.48, -0.81)):
            stop = [419, 420, 418 if left else 512, 465, 441, 479][i]
            longitudinal(p, section, left, a, front + 12, stop, 9.4 if i == 2 else 6.1, "Case lattice")
        longitudinal(p, section, left, -1.19, front + 12, split - 4, 8.4, "Sump web")
    # Offset oil pocket and the low ridge visible under the fill boss.
    p.loft("cast", [
        (386, 44, 105, 33, 20), (410, 49, 113, 45, 23),
        (485, 62, 112, 32, 34), (split, 60, 110, 34, 39),
    ], axis=Y, power=2.45, per_span=9, count=76, label="Lower oil pocket")
    p.pipe("cast", [[95, 389, -82], [102, 426, -89], [96, 488, -104], [91, split, -107]],
           [9, 12, 12, 9], 36, step=4, label="Lower gallery")
    p.pipe("cast", [[90, 406, -23], [105, 432, -25], [104, 507, -27], [94, split, -26]],
           [9, 15, 18, 16], 48, step=5, label="Selector passage")
    for y, x, z in ((232, -42, 121), (266, 41, 114), (326, -34, 111)):
        p.turn("brass", [x, y, z], Z, [(-5, 7.1), (0.65, 7.1), (2.3, 6.2), (3.2, 3.1)],
               count=52, label="Plug crown")
    hoop(p, section, split - 8.5, 15.8, 8.5, "Extension joint flange")
    hoop(p, section, split - 0.98, 1.95, 7.9, "Extension gasket", "steel")
    return emit(p, "dxacase")


def keel(p, path, a, b, name):
    """Rib in a side elevation, tapered into the extension casting."""
    shape = sh.Polygon(path)
    if not shape.is_valid:
        raise ValueError(f"Invalid rib {name}")
    wall = slab(shape, a, b)
    p.put("cast", wall.p, wall.t, name)


def extension():
    p = shell("13-86-066-904 style tail")
    s, end, y, z = D["split"], D["casting"], D["mount"], -D["drop"]
    # The lobe underneath the countershaft ends abruptly before the mainshaft
    # collar. There is a distinct break into the smaller rear tube.
    body = blank(p, [
        (s, -5, -21, 112, 137), (s + 15, -5, -21, 112, 136),
        (s + 24, -5, -22, 107, 130), (s + 61, -1, -22, 98, 121),
        (s + 75, 0, -23, 90, 114), (s + 83, 0, -23, 75, 97),
        (s + 87, 0, -8, 66, 71), (s + 102, 0, 0, 58, 57),
    ], "Fifth, sixth and reverse housing", close=False)
    hoop(p, body, s + 8.5, 16.5, 8, "Housing shoulder")
    p.turn("cast", ZERO, Y, [
        (s + 79, 65), (s + 104, 57.5), (s + 134, 49), (end - 31, 34.9),
        (end - 23, 34.85), (end - 22.5, 37.4), (end - 21.3, 38.15),
        (end - 1.9, 38.15), (end - 0.45, 37.45), (end, 36.43),
        (end, 30.2), (end - 1.8, 29.91), (end - 42, 29.91),
        (end - 43, 21.6), (s + 79, 21.6),
    ], count=164, closed=True, label="Conical rear housing and output rim")
    # Only the visible reinforcement and bosses are drawn. No threaded foot holes.
    p.block("cast", [0, y, z + 8], [117, 25, 16], 2.5, edge=0.85, label="Crossmember pad guide")
    for side in (-1, 1):
        p.pipe("cast", [[side * 84, s + 44, -28], [side * 79, s + 77, -25],
                        [side * 53, y, -17], [side * 36.5, end - 26, -7]],
               [12.3, 15, 5.3, 1.4], count=40, step=3, label="Cast side stay")
        for off in (34, 53):
            keel(p, [(y - 42, -26), (y + 16, -25), (y + 11, z + 9), (y - 12, z + 9)],
                 side * off - 1.75, side * off + 1.75, "Mount fork")
        # Blade running from the rim to the wide part of the tail, visibly
        # sweeping outwards on the passenger side in DXA views 11 and 13.
        paths = np.array([
            [44, s + 47, -6, 93, 32], [37, s + 98, -9, 73, 19],
            [29, y + 43, -10, 53, 13], [23, end - 18, -10, 37.5, 4],
        ])
        path = interpolate(paths[:, [1, 0, 2, 3, 4]], per_span=6)
        rib = []
        for yy, x0, z0, x1, z1 in path:
            rib.append([[side * x0, yy, z0 - 2.9], [side * x1, yy, z1 - 1.8],
                        [side * (x1 + 1.1), yy, z1], [side * x1, yy, z1 + 1.8],
                        [side * x0, yy, z0 + 3.5]])
        p.skin("cast", rib, label="Tapered extension gusset")
    p.pipe("cast", [[0, s, 95], [0, s + 24, 92], [0, 654, 76], [0, 705, 68]],
           [21, 22, 20, 16], count=48, step=4, label="Shift-rail tube")
    p.block("cast", [0, s + 2, 114], [81, 22, 23], 6, label="Upper stop support")
    p.block("trim", [0, s + 3, 128], [83, 21, 10], 3.1, label="Upper stop")
    for side in (-1, 1):
        p.block("trim", [side * 28, s + 3, 132], [24, 21, 9], 2.8, label="Stop pad")
    # Visible shoulder heads, no hidden underside bolt layout inferred.
    for x, zz in ((-27, 110), (27, 110), (-89, 66), (84, 71), (-114, 2), (106, 0),
                  (-104, -64), (99, -68)):
        base = [x, s, zz]
        p.turn("cast", base, Y, [(-3, 13), (3, 15.5), (15, 14.5), (24, 12.3)], label="Flange boss")
        p.turn("trim", base, Y, [(24, 10.1), (25.5, 10.25)], count=56, label="Shoulder screw flange")
        hexagon(p, [x, s + 25.5, zz], Y, 8.85, 5.8, "trim", "Extension head estimate")

    # Raised side web and pockets under the reverse lockout, not resolved mounts.
    holes = [(706, -61), (778, -61), (753, -25)]
    plate_shape = sh.Polygon([(674, -9), (728, 1), (789, -8), (787, -61), (701, -68)])
    web = slab(plate_shape, 4, 32)
    p.put("cast", web.p, web.t, "Lower left web")
    for yy, zz in holes:
        p.turn("cast", [0, yy, zz], X, [
            (-26, 11.4), (-24, 12.1), (36, 12.1), (39, 11.3), (39, 6.7),
            (38, 5.8), (-25, 5.8), (-26, 6.9),
        ], count=76, closed=True, label="Undrilled side boss relief")
        p.turn("steel", [30, yy, zz], X, [(0, 6), (3, 6)], count=48, label="Boss recess")
    p.pipe("cast", [[37, 681, -10], [37, 736, -17], [33, 780, -19]], 2.7, label="Lower rib")
    p.pipe("cast", [[34, 707, -61], [34, 741, -63], [34, 777, -61]], 2.4, label="Foot rib")
    return emit(p, "dxatail")


def output():
    p = shell("Output spline and double-lip boot appearance")
    end = D["casting"]
    h, bore = D["shaftSeal"], D["sealID"] / 2
    p.turn("seal", ZERO, Y, [
        (end - 3, 29.82), (end, 30.03), (end + 1.3, 30.1), (end + 2.8, 28.62),
        (end + 3, 27), (end + 4.5, 26.23), (end + h - 2, 23.71),
        (end + h, 22.9), (end + h, 21.86), (end + h - 0.94, 20.6),
        (end + 8.2, 19.15), (end + 6.9, bore), (end + 6.1, bore + 0.09),
        (end + 4.7, 19.92), (end + 2, 19.67), (end, bore), (end - 3, 20.9),
    ], count=148, closed=True, label="10117848 visual reference")
    span = 43
    spline(p, [0, end - D["tailRecess"] - span, 0], D["output"], D["yokeSpline"] / 2, span,
           "27 spline reference")
    return emit(p, "dxaoutput")


def access():
    """Selector cover with a four-point flange and the breather from views 7, 9, 10."""
    p = shell("Selector cover and breather")
    p.block("cast", [0, 465, 106], [103, 111, 33], 10, 2.7, "Selector casting")
    p.block("steel", [0, 465, 123], [99, 109, 1.2], 0.4, 0.2, "Selector cover seam")
    top = face_at([0, 465, 124], X, Y)
    top.key("1386-039-001 access lid", "alloy", 0, 0, 98, 109, 8.5, -0.49, 2.3, 0.8)
    p.panel(top)
    for side in (-1, 1):
        for sign in (-1, 1):
            loc = [side * 40, 465 + sign * 46, 126.3]
            p.turn("cast", loc, Z, [(0, 7.91), (1.2, 7.79)], count=56, label="Lid screw seat")
            hexagon(p, loc + 1.2 * Z, Z, 7.1, 4.8, label="Access lid screw estimate")
    p.turn("alloy", [-51, 506, 107], -X, [(-5, 7.7), (3, 7.7), (4, 6.65)], label="Vent seat")
    p.pipe("alloy", [[-54, 506, 107], [-62, 506, 107], [-67, 503, 107], [-69, 494, 107]],
           4, count=42, step=1.4, label="Vent elbow")
    hose = [[-69, 494, 107], [-71, 454, 111], [-72, 399, 115],
            [-74, 290, 123], [-74, 253, 120], [-79, 217, 105],
            [-86, 192, 101], [-91, 149, 110], [-92, 128, 120], [-95, 98, 151]]
    p.pipe("trim", hose, 5.22, count=52, step=3.3, label="Loose vent tube")
    p.block("trim", [-92, 150, 105], [9, 22, 30], 3.2, 0.8, "Vent clip")
    axis = unit(np.subtract(hose[-1], hose[-2]))
    p.turn("ivory", hose[-1], axis, [(0, 5.3), (1, 6.6), (5, 6.6), (6.7, 5.95)], label="Vent cap")
    p.turn("brass", hose[-1], axis, [(6.7, 2.08), (12, 2.08)], label="Vent tip")
    return emit(p, "dxaaccess")


def filler():
    p = shell("Case identification and square drive plug")
    # Frame facing vehicle left. No copied label image or serial number.
    text = face_at([116.7, 354, 4], Y, Z)
    text.key("Foundry recess", "cast", 0, 0, 52, 21, 2.1, -11, 0.76, 0.61)
    text.print("13-86-065-902", 0, -2.5, 1.04, 3.01, finish="alloy", name="Provisional mark")
    text.key("Maker's panel", "cast", 0, -34, 53, 19, 1.6, -9, 1.02, 0.4)
    text.print("TREMEC", 0, -34, 1.31, 6.17, width=0.78, finish="alloy", name="Maker")
    text.key("Fill pad", "cast", -10, -71, 35, 20, 2.1, -13, -0.24, 1)
    text.print("FILL", -10, -71, -0.06, 5.01, finish="alloy", name="Filler legend")
    p.panel(text)
    base = [112, 374, -79]
    p.turn("cast", base, X, [(-17, 16), (-3, 16), (0.67, 14.6)], label="Oil level boss")
    p.turn("heater", base, X, [(0.7, 12.1), (1.5, 12.2), (2.3, 12.1)], label="Plug seal appearance")
    plug = face_at(base, Y, Z)
    slot = rounded(0, 0, 9.1, 9.1, 0.42)
    plug.loft("Plug wall", "steel", [(2.3, circle(0, 0, 11.7)), (4.5, circle(0, 0, 11.7)),
                                     (5.66, circle(0, 0, 10.74))])
    plug.flat("Plug lip", "alloy", circle(0, 0, 10.74), 5.66, [slot])
    plug.loft("Drive opening", "steel", [(2.4, slot), (5.66, slot)], reverse=True)
    plug.flat("Drive floor", "instrument", slot, 2.4)
    p.panel(plug)
    return emit(p, "dxafill")


def solenoid(p, origin, axis, suffix, plug):
    """Two similar drawn cans with different ports and connector appearances."""
    base = np.asarray(origin)
    w = unit(axis)
    p.turn("cast", base, w, [(-11, 19), (-3, 19), (-1, 18.1), (0, 17.8)], label=suffix + " seat")
    hexagon(p, base, w, 17.64, 22, "brass", suffix + " body estimate")
    p.turn("brass", base, w, [(21, 14.9), (23, 15.43), (38, 15.4), (40, 14.89), (40.75, 13.7)],
           count=80, label=suffix + " can")
    p.turn(plug, base, w, [
        (40.75, 13.6), (41.66, 10.4), (43.1, 7.3), (51.3, 7.25),
        (51.8, 8.1), (58, 8.1), (58, 6.01), (51, 6.01), (51, 4), (40.75, 4),
    ], closed=True, label=suffix + " plug")
    p.turn("liner", base, w, [(50, 5.87), (52.1, 5.87)], count=46, label=suffix + " cavity")


def electrical():
    """The left side has two solenoids and a speed sensor. The right switch is distinct."""
    p = shell("Electrical service details")
    solenoid(p, [92, 466, 66], [0.79, 0.18, 0.59], "12523292 skip-shift", "ivory")
    p.turn("cast", [25, 745, 47], X, [(0, 20), (16, 23), (31, 21), (49, 15), (50.5, 11.3)],
           label="Reverse lockout block")
    p.turn("cast", [61, 745, 47], -Y, [(-9, 11.4), (-4, 14.2), (16.3, 16.13), (36, 17.16)],
           label="Reverse lockout branch")
    solenoid(p, [61, 710, 47], -Y, "12523300 reverse", "trim")
    p.turn("cast", [35, 673, -5], X, [(-12, 18), (19, 17), (24, 15.3)], label="Speed port")
    p.turn("instrument", [59, 673, -5], X, [(0, 15.1), (2, 15.4), (4.3, 13), (13, 10.37)],
           label="12523306 speed sensor")
    p.block("trim", [72, 673, -18], [20, 20, 36], 6.2, 2.8, "Sensor connector")
    p.block("liner", [72, 673, -36.12], [14.8, 15.1, 0.44], 0.15, 0.07, "Socket face")
    p.turn("cast", [-117, 284, -10], -X, [(-9, 16.55), (3, 14.72), (7, 12.8)],
           label="Right switch seat")
    hexagon(p, [-124, 284, -10], -X, 11.7, 8.1, "brass", "Back-up switch base")
    p.turn("trim", [-132, 284, -10], -X, [
        (0, 9.72), (2, 9.47), (3, 7.84), (8, 7.84), (11, 8.91),
        (23, 8.96), (23, 6.89), (9.5, 6.89), (9.5, 4), (0, 4),
    ], closed=True, label="14069600 back-up switch")
    p.turn("liner", [-141, 284, -10], -X, [(0, 6.7), (2, 6.7)], label="Back-up switch recess")
    p.turn("cast", [-118, 284, 19], -X, [(-13, 17), (1, 14), (4.2, 12), (4.9, 11)],
           label="Adjacent upper pad")
    p.turn("steel", [-123, 284, 19], -X, [(0, 6.7), (0.15, 5.87)], label="Upper pad recess")
    return emit(p, "dxaswitches")


def stud(p, base, axis):
    """Display the M16 pitch on an editable polar surface. No gauging profile."""
    u, v, w = along(axis)
    radius, pitch, length = D["stud"] / 2, D["studPitch"], D["studLength"]
    a = np.arange(104) * (2 * np.pi / 104)
    radial = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
    s = np.linspace(0, length, int(np.ceil(length / pitch * 22)) + 1)[:, None]
    phase = np.abs((s / pitch - a / (2 * np.pi) + 0.5) % 1 - 0.5)
    core = radius - 0.74
    crest = np.clip((0.42 - phase) / 0.31, 0, 1)
    reach = np.clip(np.minimum(s, length - s) / 1.25, 0, 1)
    r = core + (radius - core) * crest * reach
    p.skin("alloy", base + s[:, :, None] * w + radial * r[:, :, None], label="Knob thread appearance")


def base_pattern():
    center = D["shifter"] - D["baseOffset"]
    return np.array([[side * D["plateX"] / 2, center + dy * D["plateY"] / 2, D["shifterZ"]]
                     for side in (-1, 1) for dy in (-1, 1)])


def hurst():
    """DXA-specific shifter. Preserve the cabin knob separately in console.py."""
    p = shell("BBS Hurst lower tower and removed stick")
    y, z = D["shifter"], D["shifterZ"]
    center = y - D["baseOffset"]
    w, l = D["plateX"] + 22, D["plateY"] + 20
    p.loft("cast", [
        (15, 0, center - 6, 32, 72), (39, 0, center - 3, w / 2 - 2, l / 2),
        (74, 0, center, w / 2 - 2, l / 2), (z - 9, 0, center, w / 2, l / 2),
        (z, 0, center, w / 2, l / 2),
    ], power=6, count=120, per_span=7, label="Tail selector casting")
    flange = face_at([0, center, z], X, Y)
    flange.key("Shifter base gasket", "seal", 0, 0, w - 1, l - 0.69, 9, 0, 0.91, 0.17)
    flange.key("Four-corner plate", "brass", 0, 0, w, l, 10, 0.91, 6.6, 1.15)
    p.panel(flange)
    for base in base_pattern():
        p.turn("steel", base, Z, [(6.6, 8.29), (8, 8.29)], count=52, label="Base seat guide")
        hexagon(p, base + Z * 8, Z, 7.93, 5.3, "steel", "Shifter attachment estimate")
    top = face_at([0, y, z], X, Y)
    top.key("Pivot housing", "alloy", 0, 0, 71, 56, 14, 6.6, 34, 2.94)
    throat = rounded(0, 0, 29, 29, 4.4)
    top.key("Pivot trim", "steel", 0, 0, 74, 60, 16, 34, 37.1, 0.8, [throat])
    top.flat("Stick recess", "liner", throat, 34.01)
    for side in (-1, 1):
        for sign in (-1, 1):
            top.cap("Retainer", "cast", side * 25, sign * 18.7, 4, 37.1, 38.6, 0.86)
    p.panel(top)
    # Estimate of the photographed loose lever attitude. Do not treat as neutral.
    p.block("brass", [3, y + 5, z + 52], [17, 19, 41], 2.16, 1.5, "Lower stub")
    p.loft("trim", [
        (z + 59, 6, y + 5, 16, 12), (z + 64, 6, y + 6, 22, 17),
        (z + 102, 11, y + 21, 21, 16), (z + 112, 12, y + 24, 16, 16),
    ], power=3.4, count=68, label="Black stick damper")
    for i in (0, 1):
        base = np.array([-14 + 3 * i, y + 9 + i * 8, z + 75 + 19 * i])
        p.turn("alloy", base, -X, [(-1, 9.5), (1.2, 9.31)], count=52, label="Damper washer")
        hexagon(p, base - X, -X, 7.61, 4.74, "alloy", "Stick clamp")
    dx = D["bootOffset"]
    points = np.array([
        (11, y + 20, z + 97), (12, y + 24, z + 112), (14, y + 34, z + 137),
        (21, y + 43, z + 163), (dx, y + 59, z + 182), (dx, y + 78, z + 200),
        (dx, y + 92, z + 231), (dx, y + 97, z + 247),
    ])
    p.pipe("gloss", points, [8, 8, 7.86, 7.73, 7.5, 7.44, 7.44, 7.44],
           count=64, step=1.7, label="Dogleg in removed position")
    stud(p, points[-1], points[-1] - points[-2])
    return emit(p, "dxahurst")


def metadata():
    files = [
        HERE / name for name in (
            "gearbox.py", "plate.py", "transmission.py", "transmission.json", "export.py",
            "design.py", "camaro.json", "cabin.py", "profiles.py",
        )
    ]
    files += [LS1 / name for name in (
        "study.py", "casting/datums.py", "casting/bell.py", "core.json", "casting/housing.json",
        "clutch-facing.json", "front-seal.json", "rear-seal.json", "interfaces.json", "applications.json",
    )]
    files += [ROOT / name for name in (
        "cabin/riviera97/surfaces.py", "cabin/riviera97/typeface.py",
        "vehicles/common/cameras.py", "vehicles/common/mesh.py", "vehicles/common/kit.py",
        "vehicles/gp97/mesh.py", "vehicles/gp97/assembly/craft.py", "vehicles/gp97/assembly/source.py",
    )]
    return dict(
        group="gearbox", vehicle=transmission.EVIDENCE["vehicle"], reference=transmission.ASSEMBLY,
        frame=transmission.EVIDENCE["datum"], assessment=transmission.EVIDENCE["limitations"],
        comparison=transmission.comparisons(), plate=plate.reference(), basePattern_mm=base_pattern().tolist(),
        hostTransform=None, crankPose=None, shiftPosition="Unknown. Removed assembly appearance.",
        conversion="Native mm with original source quads. GLB triangles split 0–2, float32 m [X,Z,-Y].",
        sourceSha256={f.relative_to(ROOT).as_posix(): sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                      for f in files},
    )


def build():
    meta = metadata()
    layout = meta["comparison"]
    parts = {}
    for batch in (
        input_shaft(layout), face_plate(layout, meta["plate"]), main_case(), access(),
        extension(), output(), filler(), electrical(), hurst(),
    ):
        if parts.keys() & batch.keys():
            raise ValueError("Repeated DXA surface")
        parts.update(batch)
    if meta != metadata():
        raise ValueError("Reference changed during the DXA build")
    return parts, meta
