"""Neutral CC1 liner, visors and installed reading mirror.

The opaque perimeter follows the actual upper-body grids. No adhesive,
latch mechanism, tolerance, adjustment or safety function is defined.
"""

import numpy as np

from cabin.riviera97.surfaces import rounded
from vehicles.common.mesh import unit
from vehicles.gp97.assembly.craft import X, Y, Z, face_at, oval

from .cabin import C, emit, piece
from .canopy import sections
from .panels import paired
from .reading_mirror import housing


def mirror_frame(top):
    """Estimate pose from the windshield centerline and visible clearance.

    The product depth has no specified swivel position. Keep it separate
    from the offset used in this installation.
    """
    row = 106
    along = unit(top[row + 1, 0] - top[row - 1, 0])
    below = np.cross(along, X)
    shoe = face_at(top[row, 0] + 5.1 * below, -X, along)
    yaw, tilt = np.radians([8, -4])
    right = -np.cos(yaw) * X + np.sin(yaw) * Y
    horizontal = np.cross(right, Z)
    up = Z * np.cos(tilt) - horizontal * np.sin(tilt)
    center = shoe.origin + 113 * Y - 86 * Z
    return face_at(center, right, up), shoe


def mirror(top):
    frame, shoe = mirror_frame(top)
    part = piece("10345906 two-lamp manual rearview mirror")
    housing(part, frame, C["insideLength"], C["insideWidth"])
    parts = emit(part, "insideMirror")
    fitting = piece("Estimated Camaro reading mirror pose")
    shoe.key("Mount outline", "trim", 0, 0, 27, 42, [6, 6, 4, 4], 0, 9, 3)
    shoe.key("Shoe", "seal", 0, 0, 24.1, 32, 6.5, 6, 14.6, 4)
    fitting.panel(shoe)
    p, q = shoe.at(0, 0, 10), frame.at(0, 6.1, -43.6)
    stations = np.array([0, 0.05, 0.12, 0.16, 0.18, 0.23, 0.7, 0.76, 0.78, 0.86, 0.93, 1])
    radius = [7, 8.9, 8.5, 6.5, 9.2, 10.3, 10.3, 9.7, 7, 7, 9.9, 7.3]
    fitting.pipe("trim", p + stations[:, None] * (q - p), radius, 56, label="Pivot arm")
    return {**parts, **emit(fitting, "mirrorArm")}


def visor(top):
    part = piece("Stowed visor")
    anchor = top[155, 83]
    # Inboard edge high, sloped across the arch. Planes face the occupants below.
    right = unit(-X - 0.08 * Y + 0.105 * Z)
    forward = unit(np.cross(right, Z))
    up = unit(forward + 0.15 * np.cross(right, forward))
    if up[1] > 0:
        up *= -1
    # The long edge is transverse. Orient the normal downward for both sides.
    f = face_at(anchor - 56 * Z + 46 * Y, -right, up)
    f.key("Padded visor", "sand", 0, 0, 412, 150, [33, 22, 12, 18], -10, 9.3, 6.7)
    part.bead("welt", f.at(*rounded(0, 0, 410, 148, [32, 21, 11, 17], 24).T), 1.12,
              count=12, label="Visor binding")
    f.key("Folded strap", "welt", 82, 0, 37, 149, 4, 9.12, 10.71, 0.71)
    f.key("Strap face", "sand", 82, 0, 34.4, 147.2, 3, 10.39, 11.22, 0.29)
    # Label area only, with no invented safety language.
    f.flat("Label footprint only", "ivory", rounded(-74, -5, 145, 32, 2.3), 9.65)
    f.flat("Label stripe", "caution", rounded(-6, -5, 8, 31.8, 1.8), 9.88)
    f.cap("Outer pivot trim", "trim", 184, 51, 13, -29, -9, edge=1.85)
    f.key("Inner clip", "dash", -169, 63, 23, 20, 5, -31, -3, 3)
    part.panel(f)
    return emit(part, "visor")


def roof_liner(top):
    part = piece("CC1 52I headliner")
    depth = C["headSkin"]
    under = top - depth * Z
    for start, end, a, b, label in [
        (148, 170, 0, 136, "Windshield header"), (170, 314, 0, 14, "Center spine"),
        (314, 484, 0, 136, "Broad rear band"), (170, 314, 123, 136, "Outer latch rail"),
    ]:
        finish = "trim" if label == "Outer latch rail" else "sand"
        part.patch(finish, under[start:end + 1, a:b + 1], -Z, label=label)
    # Each open edge turns back to its own pane without bridging the glass.
    for path, normal, label in [
        (top[148], -Y, "Forward return"), (top[170, 14:124], Y, "Glass front"),
        (top[170:315, 14], X, "Spine edge"), (top[314, 14:124], -Y, "Glass rear"),
        (top[170:315, 123], -X, "Outer band"), (top[484], Y, "Hatch return"),
        (top[148:315, -1], X, "Side cap"),
    ]:
        dark = label in ("Outer band", "Side cap")
        part.patch("trim" if dark else "sand", [path - depth * Z, path - (depth - 2.1) * Z + 3.21 * normal,
                   path - 10 * Z + 3.48 * normal, path - 3.02 * Z], normal, label=label)
        part.pipe("seal", path - 6 * Z, 3.01, 14, label="Lift-off gasket")
    for row in (187, 296):
        part.turn("trim", top[row, 18] - 3 * Z, Z, [(-4, 6), (-1, 7), (0, 7)], count=48, label="Shade button")
    # Inward-facing pull and lock on the outer frame.
    rail = under[255, 130]
    across = unit(under[255, 134] - under[255, 126])
    along = unit(under[261, 130] - under[249, 130])
    axis = unit(across - along * (across @ along))
    f = face_at(rail + 2 * X, -along, -axis)
    f.key("Latch pocket", "instrument", 0, 0, 126, 48, 7, -3, 4, 2.3)
    f.key("Latch handle", "dash", 0, 2, 99, 26, [9, 5, 5, 9], 4, 15, 4.8)
    f.cap("Lock surround", "trim", 92, 0, 11, -4, 3)
    f.cap("Lock cylinder", "steel", 92, 0, 7, 2, 3.5)
    f.stroke("Key slot", "instrument", [(88, 0), (96, 0)], 3.81, 1.62)
    part.panel(f)
    return emit(part, "liner")


def pillars(top, side):
    part = piece("Front and rear pillar trim")
    path = top[1:165, -1]
    t = np.linspace(0, 1, len(path))[:, None]
    # Sweep a padded section coplanar with the roof edge, never a structural A-pillar.
    radial = unit(np.cross(np.gradient(path, axis=0), X))
    u, v = oval(76, 3.3).T
    q = (path[:, None] + (25 - 9 * t)[:, :, None] * (u[None, :, None] - 1.12) * X
         + (31 - 10 * t)[:, :, None] * (v[None, :, None] + 1.08) * radial[:, None])
    part.skin("dash", q, label="A pillar")
    part.pipe("seal", q[:, 36], 3.12, 14, label="Pillar seal")
    # Below the rear band follow the same sloping opening definitions as canopy.py.
    rows = []
    for section in side.transpose(1, 0, 2):
        def crossing(index, slope):
            value = section[:, 1] - top[index, -1, 1] - slope * (top[index, -1, 2] - section[:, 2])
            i = np.flatnonzero(value >= 0)[0]
            return section[i - 1] + (section[i] - section[i - 1]) * (-value[i - 1]) / (value[i] - value[i - 1])

        lead, trail = crossing(320, 0.51), crossing(480, 1.34)
        stations = np.linspace(lead[1], trail[1], 82)
        cap = np.column_stack([np.interp(stations, section[:, 1], f) for f in section.T])
        rows.append(cap)
    outer = np.array(rows)
    t = np.linspace(0, 1, len(rows))[:, None, None]
    inner = outer - (1 - t) ** 2 * C["headSkin"] * Z - (55 * t + 19 * np.sin(np.pi * t)) * X
    part.patch("sand", inner, -X, label="Sail lining")
    for col, normal in [(0, -Y), (-1, Y)]:
        a, b = inner[:, col], outer[:, col]
        part.patch("trim", [a, (a + b) / 2 + normal * 3, b], normal, label="Pillar return")
        part.pipe("seal", a, 5.2, 15, label="Sail gasket")
    return emit(part, "pillars")


def dome(top):
    part = piece("Center trim and dome lamp")
    pos = top[411, 0] - C["headSkin"] * Z
    f = face_at(pos, X, -Y)
    f.key("Dome bezel", "sand", 0, 0, 124, 64, 23, -7, 6, 4.9)
    f.key("Reflector", "alloy", 0, 0, 106, 48, 18, 5, 6.21)
    f.key("Lens", "outerlens", 0, 0, 109, 51, 18, 6, 12.6, 2.45)
    for x in np.linspace(-42, 42, 29):
        f.key("Lens prism", "outerlens", x, 0, 1.36, 36 - 10 * (x / 42)**6, 0.55, 12, 13.3)
    part.panel(f)
    part.turn("sand", top[269, 0] - C["headSkin"] * Z, -Z, [(-2, 10), (1, 11), (3, 9.8)], label="Spine cap")
    return emit(part, "ceiling")


def build():
    top, side = sections()
    half = {**roof_liner(top), **visor(top), **pillars(top, side)}
    return {**paired(half), **mirror(top), **dome(top)}
