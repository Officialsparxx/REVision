"""US V8 instruments and four-spoke remote steering wheel.

See cabin.json, especially M4907 views 22 and 23. The dial graphics use a
local picture frame with one common estimated scale. All needles are parked
illustrations, with no personal mileage, live reading or operating limit.
"""

import numpy as np
from shapely import affinity

from cabin.riviera97.surfaces import rounded
from vehicles.gp97.assembly.craft import Y, Z, face_at, interpolate, oval

from .cabin import C, emit, piece, steering
from .emblem import bowtie


def polar(r, degrees):
    t = np.radians(degrees)
    return np.stack([r * np.cos(t), r * np.sin(t)], axis=-1)


def tick(face, angle, start, end, width, color="ivory", depth=0.36):
    arm = face.offset(0, 0, degrees=angle)
    a = width / 2
    arm.flat("Radial graduations", color, [(start, -a), (end, -a), (end, a), (start, a)], depth)


def needle(face, angle, reach, scale=1):
    arm = face.offset(0, 0, degrees=angle)
    profile = np.array([[-3, -1.8], [reach, -0.35], [reach, 0.35], [-3, 1.8]]) * [1, scale]
    arm.loft("Pointer", "vermilion", [(1.4, profile), (2.2, profile * [0.994, 0.78])])
    arm.flat("Pointer", "vermilion", profile * [0.994, 0.78], 2.2)
    arm.cap("Needle hub", "instrument", 0, 0, scale * 8, 0.6, 4.0, 1, 64)
    arm.cap("Needle hub crown", "darkLeather", 0, 0, scale * 6.8, 3.6, 5.6, 0.9, 64)


def tachometer(face):
    def angle(rpm):
        return 198 - 0.021 * rpm

    for rpm in range(0, 7001, 100):
        red = rpm >= 5500
        long = rpm % 1000 == 0
        tick(
            face, angle(rpm), 49 if long else 51 if red or rpm % 500 == 0 else 53, 56,
            1.55 if long else 1.25 if red else 0.55, "vermilion" if red else "ivory"
        )
        if long and rpm:
            face.print(str(rpm // 1000), *polar(44.7, angle(rpm)), 0.48, 5.15, width=0.83)
    face.print("RPM", 0, 27.4, 0.48, 3.6, width=0.81)
    face.print("X 1000", 0, 20, 0.48, 3.5)
    needle(face, angle(0), 55)


def speedometer(face):
    def angle(mph):
        return 194 - 1.30 * mph

    for mph in range(0, 156):
        major = mph % 10 == 0
        tick(face, angle(mph), 49 if major else 51.8 if mph % 5 == 0 else 53, 56, 1.18 if major else 0.32)
        if major and mph:
            face.print(str(mph), *polar(44.6, angle(mph)), 0.48, 4.62, width=0.76)
    for kph in range(20, 241, 20):
        a = angle(kph / 1.609344)
        tick(face, a, 35.2, 36.6, 0.53, "thread")
        face.print(str(kph), *polar(31.8, a), 0.48, 2.38, width=0.77, finish="thread")
    face.print("MPH", 0, 21.2, 0.48, 3.95, width=0.8)
    face.print("km/h", 0, 15, 0.48, 2.94, finish="thread")
    needle(face, angle(0), 54.6)


def auxiliary(face, numbers, warning, low=False):
    for i, a in enumerate(np.linspace(134, 46, 17)):
        red = i < 4 if low else i > 12
        if red or i % 4 == 0:
            tick(face, a, 24.8 if i % 8 == 0 else 26.6, 30, 1.4 if i % 8 == 0 or red else 0.65,
                 "vermilion" if red else "ivory")
    for text, a in zip(numbers, (134, 90, 46), strict=True):
        face.print(text, *polar(20.9, a), 0.48, 2.67, width=0.78)
    symbol = face.offset(22 if warning == "fuel" else -22, 28)
    if warning == "battery":
        symbol.stroke("Battery case", "ivory", rounded(0, 0, 8.1, 4.6, 0.6), 0.4, 0.47, True)
        symbol.print("- +", 0, 0, 0.42, 1.8)
        for x in (-2.15, 2.15):
            symbol.stroke("Terminal", "ivory", [(x - 0.55, 2.9), (x + 0.55, 2.9)], 0.4, 0.72)
    elif warning == "oil":
        symbol.stroke("Oil can", "ivory", [
            (-1, -1.7), (-3, 0.2), (-3.8, 0.3), (-4.6, 1.4), (-3.2, 1.5),
            (-2.1, 0.6), (0.7, 0.6), (1.1, 0.1), (3.7, 0.8), (1, -1.7)
        ], 0.4, 0.48, True)
        symbol.stroke("Oil cap", "ivory", [(-1.9, 1.8), (-0.1, 1.8)], 0.4, 0.65)
        symbol.cap("Drop", "ivory", 4, -0.6, 0.51, 0.25, 0.43, n=16)
    elif warning == "fuel":
        symbol.stroke("Pump", "ivory", rounded(-1, 0, 4, 6, 0.3), 0.4, 0.59, True)
        symbol.stroke("Pump base", "ivory", [(-4, -3.2), (2, -3.2)], 0.43, 0.5)
        symbol.stroke("Nozzle", "ivory", [(1, -0.2), (2, -0.2), (2.7, -2), (4, -2),
                                           (4, 1), (2.8, 2.4)], 0.42, 0.48)
        symbol.flat("Pump window", "ivory", rounded(-1, 1.35, 2.6, 1.8, 0.25), 0.42)
    else:
        symbol.stroke("Thermometer", "ivory", [(0, -0.7), (0, 4)], 0.4, 0.75)
        symbol.cap("Bulb", "ivory", 0, -0.3, 1.1, 0.25, 0.44, n=24)
        for y in [1.25, 2.52, 3.85]:
            symbol.stroke("Scale", "ivory", [(0, y), (1.7, y)], 0.46, 0.46)
        for y in [-2, -3.4]:
            symbol.stroke("Water", "ivory", [(i, y + 0.25 * (-1) ** i) for i in range(-4, 5)], 0.41, 0.4)
    needle(face, 134, 29, scale=0.72)


def cluster():
    part = piece("US V8 dial pack")
    center, right, _, _, _, _ = steering()
    lean = np.deg2rad(9)
    face = face_at([center[0], 821, 454], right, np.cos(lean) * Z - np.sin(lean) * Y)
    # Upper corners roll down to the small gauges and lower column scallop.
    ring = rounded(0, -4, C["clusterW"], 154, [74, 74, 37, 37], n=32)
    # Each lower corner terminates on a straight edge. Insert a raised arch
    # over the steering column as part of this edge on all bezel profiles.
    x = np.linspace(-89, 89, 81)
    arch = np.c_[x, -81 + 61 * np.maximum(0, 1 - (x / 80) ** 2) ** 1.46]
    ring = np.vstack((ring[:96], arch, ring[96:]))
    # Use two separate raised surrounds at different depths. Leave the center open.
    inside = ring * [0.952, 0.925]
    face.flat("Printed mask", "instrument", inside, 0)
    face.loft("Bezel inside", "seal", [(0, inside), (8, inside * [1.008, 1.02]),
                                      (19, inside * [1.011, 1.022])], reverse=True)
    face.loft("Surround", "dash", [(-28, ring * 0.967), (10, ring * 1.02), (16, ring * 1.014),
                                    (19, ring), (19.5, inside * [1.011, 1.022])])
    tachometer(face.offset(-39, 0))
    speedometer(face.offset(40, -2))
    for x, label, numbers, low in [
        (-131, "temperature", ("100", "210", "260"), False),
        (-82, "oil", ("0", "40", "80"), True),
        (86, "battery", ("8", "13", "18"), True),
        (135, "fuel", ("E", "1/2", "F"), True),
    ]:
        auxiliary(face.offset(x, -54), numbers, label, low)
    face.key("Trip window frame", "trim", 126, -2, 38, 23, 2.2, 0, 0.72)
    face.flat("Unlit mileage window", "gloss", rounded(126, -2, 35, 19.5, 1.8), 0.8)
    face.print("TRIP/OD RESET", 126, 13, 0.44, 1.94, finish="welt")
    face.flat("Clear instrument lens", "outerlens", inside, 9.2)
    face.cap("Reset pin", "trim", 153, -1, 3.6, 0, 27.5, 0.9)
    face.cap("Reset pad", "dash", 153, -1, 4.6, 27, 33, 1.1)
    part.panel(face)
    return emit(part, "instruments")


def remote(face, sign):
    left = sign < 0
    name = "Left audio rocker" if left else "Right audio rocker"
    pad = face.offset(119 * sign, -10, degrees=-5 * sign)
    corners = [23, 6, 8, 12] if sign > 0 else [6, 23, 12, 8]
    pad.key(name, "dash", 0, 0, 47, 57, corners, -29, 0, 3.2)
    pad.key("Switch pocket", "instrument", 0, 0, 40.2, 49.5, np.array(corners) * 0.85, -3, 1.6, 1.5)
    pad.key(name, "darkLeather", 0, 8, 33.5, 28, np.array(corners) * [0.8, 0.8, 0.3, 0.3], 1, 5.4, 1.9)
    pad.print("SEEK" if left else "VOLUME", -2 * sign, 7.5, 5.65, 2.9)
    for v, step in [(15, 1), (0, -1)]:
        u = -2 * sign
        pad.flat("Selector", "ivory", [(u, v + 1.8 * step), (u - 1.5, v - step),
                                       (u + 1.5, v - step)], 5.65)
    names = ("PRESET", "AM FM") if left else ("PLAY", "MUTE")
    for x, text in zip((-8.9, 8.9), names, strict=True):
        pad.key(text, "darkLeather", x, -14.8, 16.5, 13.3, 3, 1, 5, 1.4)
        pad.print(text, x, -14.8, 5.25, 2.28)


def horn(part, face):
    cover = face.offset(0, -11)
    cover.key("Center shroud", "dash", 0, -4, 212, 148, [40, 40, 32, 32], -54, -7, 11)
    # Carry the curvature through the interior of the pad, not just its boundary.
    perimeter = oval(160, 5)
    rings = [(d, perimeter * [w, h]) for d, w, h in [
        (-13, 98, 69), (-2, 100, 72.5), (5, 99, 72), (9, 96, 70), (11, 93, 67),
    ]]
    rings.extend((12, perimeter * [89, 62] * s) for s in np.linspace(1, 0.038, 29))
    start = len(cover.surfaces)
    cover.loft("Soft center", "darkLeather", rings)
    cover.flat("Soft center", "darkLeather", rings[-1][1], 12)

    def curve(p):
        local = p - cover.origin
        u, v, d = local @ cover.right, local @ cover.up, local @ cover.normal
        bend = 1 - (u / 103) ** 2 - 0.54 * (v / 75) ** 2
        p += (8 * bend * np.clip((d + 18) / 29, 0, 1))[:, None] * cover.normal
        p += ((v / 75) * u * 0.035)[:, None] * cover.right
        return p

    x = np.linspace(-74, 74, 73)
    part.pipe("instrument", curve(cover.at(0, np.linspace(-59, 55, 65), 11.9)), 0.94,
              count=16, label="Center score")
    part.pipe("trim", curve(cover.at(x, 55 - 7 * (x / 74) ** 2, 11.85)), 1.1,
              count=16, label="Pad reveal")
    for sign in (-1, 1):
        symbol = cover.offset(75 * sign, 35)
        symbol.stroke("Horn", "instrument", [(-4, 2), (-3, 0.9), (0, 0.5), (4, 1), (4, -0.4),
                                              (-1, -1), (-4, -2)], 12.14, 0.67, True)
        symbol.stroke("Horn bulb", "instrument", [(-2, -1.7), (-1, -2.5), (0.9, -2.3),
                                                    (2, -1.2)], 12.14, 0.53)
    emblem = cover.offset(36, -28)
    emblem.flat("Embossed bowtie", "trim", affinity.scale(bowtie(), 0.42, 0.42), 12.35)
    emblem.print("AIR BAG", 0, -12, 12.18, 3.4, finish="trim")
    # Curve the pad and the marks printed on it in the same wheel frame.
    for surface in cover.surfaces[start:]:
        curve(surface.points)


def leather_rim(part, face, major, grip):
    part.torus("darkLeather", face.origin, face.normal, major, grip, 256, 48, "Leather grip")
    for t in (53, 127, 234, 306):
        radial = polar(1, t)
        tangent = face.up * radial[0] - face.right * radial[1]
        part.torus("instrument", face.at(*(major * radial)), tangent, grip - 0.12, 0.49, 64, 10, "Cover joint")
    for d in (-2, 2):
        part.torus("trim", face.at(0, 0, d), face.normal, major - grip + 0.34, 0.59, 224, 10, "Inside welt")
    for i, t in enumerate(np.arange(0.0, 360, 2.0)):
        if min(abs(t - stop) for stop in (0, 180, 240, 300, 360)) < 10:
            continue
        u, v = polar(major - grip - 0.05, t + np.linspace(-0.71, 0.71, 5)).T
        z = np.linspace(-2.12, 2.12, 5) * (-1) ** i
        part.pipe("dash", face.at(u, v, z), 0.31, 8, label="Cross lace")


def column(part, face):
    part.turn("seal", face.origin, face.normal,
              [(-113, 57), (-98, 58), (-94, 55), (-82, 54), (-78, 50), (-49, 51)], label="Hub shroud")
    part.turn("dash", face.origin, face.normal,
              [(-267, 66), (-198, 68), (-131, 65), (-121, 63), (-111, 58)], label="Column cover")
    start = face.at(-48, -4, -132)
    axis = -face.right * 0.98 + face.up * 0.15 + face.normal * 0.06
    axis /= np.linalg.norm(axis)
    part.turn("trim", start, axis, [(0, 9), (30, 8), (85, 6), (90, 6.7)], label="Multifunction stalk")
    part.turn("instrument", start, axis, [(82, 9), (86, 14), (121, 15), (150, 14), (153, 11)], label="Switch")
    for station in [95, 98, 129, 132, 135, 138, 141]:
        part.torus("dash", start + axis * station, axis, 14.5, 0.73, 48, 8, "Stalk knurl")
    part.turn("dash", start, axis, [(152, 7), (155, 7.7), (157, 6.8)], label="Stalk end")


def wheel():
    part = piece("Four-spoke leather wheel")
    center, right, up, _, major, grip = steering()
    face = face_at(center, right, up)
    horn(part, face)
    leather_rim(part, face, major, grip)
    column(part, face)
    for sign in (-1, 1):
        for angle, profile in [
            (-4, [(71, -3, -24, 55, 23), (105, 1, -20, 36, 19), (141, -1, -13, 25, 16),
                  (161, 0, -6, 24, 14), (173, 0, 0, 17, 10)]),
            (-58, [(62, -6, -28, 42, 21), (103, -1, -22, 28, 21), (139, -1, -13, 20, 16),
                   (159, 0, -4, 18, 13), (173, 0, 0, 16, 11)]),
        ]:
            s, v, d, w, h = interpolate(profile, 8).T[..., None]
            a, b = oval(64, 3.2).T
            t = np.radians(angle)
            j = v + a * w
            p = face.at(sign * (s * np.cos(t) - j * np.sin(t)), s * np.sin(t) + j * np.cos(t), d + b * h)
            part.skin("darkLeather", p, label="Remote spoke" if angle == -4 else "Lower spoke")
        remote(face, sign)
    part.panel(face)
    return emit(part, "steering")


def build():
    return {**wheel(), **cluster()}
