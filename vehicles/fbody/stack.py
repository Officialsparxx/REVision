"""Center bezel, separate CD face, louvers, C49 and three-knob climate panel.

The bezel boundaries are local styling dimensions scaled from the radio opening.
Louver count, panel depression and knob depths are inferred from M4907 p13/24/25.
"""

import numpy as np

from cabin.riviera97.surfaces import rounded
from vehicles.gp97.assembly.craft import X, Y, Z, face_at

from . import receiver
from .cabin import C, emit, piece


def frame():
    a = np.radians(C["stackAngle"])
    return face_at([0, C["stackY"], C["stackZ"]], -X, Z * np.cos(a) - Y * np.sin(a))


def outlet(face, pair=False):
    """Separate 10271310 and 10271263 outlines with the same blade construction."""
    w, h = (C["centerW"], 66) if pair else (109, 83)
    name = "Center outlets" if pair else "Outer outlet"
    throat = rounded(0, 0, w, h, 9, 16)
    face.key(name + " lip", "seal", 0, 0, w + 8.4, h + 8.4, 12, -27, 5.1, 2.6, [throat])
    face.loft(name + " inner wall", "trim", [(-22, throat), (5.1, throat)], reverse=True)
    face.flat(name + " shadow", "instrument", throat, -22)
    half = (w - 10) / 2 if pair else w - 5
    for offset in ([-w / 4, w / 4] if pair else [0]):
        vent = face.offset(offset, 0)
        # Vertical vanes behind the horizontal pivoting slats.
        for u in np.linspace(-half * 0.4, half * 0.4, 5):
            vent.key("Vertical vane", "trim", u, 0, 1.6, h - 9, 0.6, -18, 0.8, 0.49)
        for v in np.linspace(-h * 0.39, h * 0.39, 6 if pair else 7):
            wing = face_at(vent.at(0, v, 5.2), vent.right,
                           0.97 * vent.up + 0.245 * vent.normal)
            wing.key("Horizontal vane", "darkLeather", 0, 0, half - (4 if abs(v) > h * 0.38 else 0),
                     2.3, 1, -5, 6, 0.72)
            face.surfaces.extend(wing.surfaces)
        vent.key("Thumb pad", "trim", 0, 0, 23, 8.1, 3, 8.2, 19.2, 1.8)
        for x in np.linspace(-7.5, 7.5, 6):
            vent.key("Pad grip", "dash", x, 0, 1.1, 4.8, 0.47, 18.9, 19.8, 0.35)
    if pair:
        face.key("Divider", "trim", 0, 0, 4.8, h, 2, -22, 15.3, 1.45)


def sector(face, name, finish, start, end, inner, outer, depth):
    """Annulus sector from two radii, in degrees."""
    a = np.radians(np.linspace(start, end, max(8, int(abs(end - start) / 2) + 1)))
    xy = np.column_stack([np.cos(a), np.sin(a)])
    face.flat(name, finish, np.vstack((outer * xy, inner * xy[::-1])), depth)


def knob(face, title, angle):
    face.cap(title + " well", "instrument", 0, 0, 19.8, 0, 1.7, 0.6, n=96)
    face.cap(title + " dial", "darkLeather", 0, 0, 18.15, 1, 13.4, 3.6, n=96)
    handle = face.offset(0, 0, degrees=angle)
    handle.key(title + " grip", "trim", 0, 0, 36.9, 8.2, 4, 10.5, 22.25, 2.7)
    handle.key("Index line", "ivory", 9.9, 0, 13.8, 1.35, 0.66, 22.15, 22.53, 0.15)


def climate(face):
    face.key("Climate mask", "dash", 0, 0, 197, 65, 5, -6, 0, 1.2)
    fan = face.offset(-60, -2)
    knob(fan, "Fan", 139)
    for a, b in [(38, 77), (103, 142)]:
        sector(fan, "Blower scale", "ivory", a, b, 23, 25.8, 0.4)
    symbol = fan.offset(0, 24.2)
    for angle in np.arange(0, 360, 72):
        petal = symbol.offset(0, 0, degrees=angle)
        petal.flat("Fan blade", "ivory", rounded(2.15, 0.34, 3.3, 1.94, 0.93), 0.41)
    symbol.cap("Fan hub", "ivory", 0, 0, 0.76, 0.24, 0.47, n=16)
    fan.print("-", -25.5, 5, 0.43, 3.8)
    heater = fan.offset(-25, -11)
    heater.cap("Rear defogger", "trim", 0, 0, 8.1, 0, 5, 1.3)
    heater.stroke("Rear glass", "ivory", rounded(0, 0, 8.1, 5.4, 0.45), 5.25, 0.6, True)
    for x in (-2, 0, 2):
        heater.stroke("Heating lines", "ivory", [(x, -3.5), (x - 0.38, -1.1),
                                                  (x + 0.25, 0.6), (x, 1.73)], 5.33, 0.51)
    temp = face.offset(0, -2)
    knob(temp, "Temperature", -32)
    sector(temp, "Cold", "cold", 82, 202, 22.95, 26.05, 0.46)
    sector(temp, "Warm", "vermilion", -20, 110, 19.99, 22.75, 0.46)
    mode = face.offset(60, -2)
    knob(mode, "Air direction", 170)
    mode.print("OFF", -24, 1.5, 0.4, 3.05)
    mode.print("MAX", -21, 12.1, 0.4, 3.06)
    mode.print("A/C", -15.2, 20.5, 0.4, 3.1)
    for i, angle in enumerate([104, 81, 58, 35]):
        a = np.radians(angle)
        f = mode.offset(25.3 * np.cos(a), 25.3 * np.sin(a))
        f.cap("Head", "ivory", 2.1, 2.4, 0.94, 0.2, 0.41, n=20)
        f.stroke("Seated figure", "ivory", [(1.65, 0.94), (0.27, -1.41), (-1.7, -1.41),
                                               (-3.2, -3.63)], 0.43, 0.88)
        if i <= 1:
            f.print(">", -1.62, 1.62, 0.5, 2.5)
        if i != 1:
            f.offset(1.72, -2.14, degrees=-90).print(">", 0, 0, 0.51, 2.6)
    glass = mode.offset(24, 5)
    sector(glass.offset(0, -4), "Windscreen", "ivory", 51, 129, 6.4, 7.12, 0.42)
    for x in (-2.3, 0, 2.3):
        glass.offset(x, 0, degrees=90).print(">", 0, 0, 0.42, 1.89)


def switches(face):
    face.key("Switch strip", "instrument", 0, 0, 201, 26.5, 5.5, -5, 0, 1.6)
    face.key("Fog lamp switch", "trim", -71, 0, 38, 19.4, 6, -1, 6.6, 3)
    f = face.offset(-71, 0)
    f.stroke("Fog lamp", "ivory", [(0, 4.3), (1.99, 4), (3.78, 2.6), (4.55, 0),
                                    (3.78, -2.6), (1.99, -4), (0, -4.3)], 6.81, 0.66, True)
    for y in [-2.15, 0, 2.15]:
        f.stroke("Beam", "ivory", [(-6, y - 1.6), (-1.32, y)], 6.83, 0.65)
    f.stroke("Fog", "ivory", [(-3, -4.36), (-4.3, -1.1), (-3, 1.7), (-4, 4)], 6.87, 0.58)
    # The second slot is populated on M4907 only. Use an explicit blank here.
    face.key("Unconfirmed option blank", "dash", -19.5, 0, 40, 19.4, 4.6, -1, 1.8, 0.89)
    plate = face.offset(52, 0)
    plate.key("Anniversary badge", "gloss", 0, 0, 92, 21.5, 1.9, 0, 2.9, 1.1)
    plate.print("35", -31, 4.3, 3.14, 5.85, width=0.94, weight=0.22, finish="lampred")
    plate.print("TH", -21.1, 5.3, 3.14, 2.93, weight=0.18, finish="lampred")
    plate.print("ANNIVERSARY", 10.4, 4.3, 3.13, 5, width=0.83, weight=0.17)
    plate.print("CHEVROLET CAMARO", 0, -4.3, 3.13, 5.12, width=0.81, weight=0.17)


def bezel(face):
    boundary = rounded(0, 22, 268, 318, [46, 46, 27, 27], 20)
    boundary[:, 0] *= 1 + 0.00059 * boundary[:, 1]
    apertures = [
        rounded(0, 0, receiver.WIDTH, receiver.HEIGHT, 3.9),
        rounded(0, -84, 194, 62, 4.6),
        rounded(0, 64, 198, 24.5, 4.8),
        rounded(0, 126, C["centerW"] + 1.5, 67.4, 10.6),
    ]
    face.loft("Center stack molding", "dash", [
        (-115, boundary * [1.16, 1.08]), (-32, boundary * [1.1, 1.049]),
        (-9, boundary * [1.064, 1.036]), (4, boundary * [1.04, 1.023]),
        (8, boundary * [1.022, 1.013]), (9.5, boundary),
    ])
    for opening in apertures:
        center = (opening.max(0) + opening.min(0)) / 2
        mouth = opening - center
        face.loft("Control opening", "dash", [
            (-1.9, opening), (2, opening), (7, mouth * [1.024, 1.066] + center),
            (9.5, mouth * [1.046, 1.095] + center),
        ], reverse=True)
    holes = [s + (s - (s.max(0) + s.min(0)) / 2) * [0.046, 0.095] for s in apertures]
    face.flat("Center stack molding", "dash", boundary, 9.5, holes)
    for v in [-47.3, 47.8, 82.3]:
        face.key("Horizontal reveal", "dash", 0, v, 210, 4.2, 2, 8.25, 13.5, 1.65)


def build():
    parts = {}
    plane = frame()
    for name, fn, v in [("stack", bezel, 0), ("outlet", outlet, 126), ("plaque", switches, 64),
                        ("climate", climate, -84)]:
        part = piece(name)
        face = face_at(plane.at(0, v), plane.right, plane.up)
        if name == "outlet":
            fn(face, pair=True)
        else:
            fn(face)
        part.panel(face)
        parts.update(emit(part, name))
    return {**parts, **receiver.build(plane)}
