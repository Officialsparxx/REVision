"""Ebony fascia and upper trim for the left-hand-drive 2002 Camaro.

The upper roll begins at the cowl of this body. Keep the common upper trim
separate from the Camaro-only visible bezel and outlets. All depths estimated.
"""

import numpy as np
from scipy.interpolate import PchipInterpolator

from cabin.riviera97.surfaces import rounded
from vehicles.gp97.assembly.craft import X, Y, Z, face_at, oval

from .cabin import C, emit, piece, steering
from .shape import glass
from .stack import outlet


def upper(x, t, relief=0):
    """Evaluate the rolled dash and defroster inset from the same header line."""
    _, cowl, _, _ = glass()
    x, t = np.broadcast_arrays(x, t)
    y0 = np.interp(abs(x), cowl[:, 0], cowl[:, 1])
    z0 = np.interp(abs(x), cowl[:, 0], cowl[:, 2]) - 17
    s = abs(x) / 733
    y1 = 781 + 21 * s**1.6
    z1 = 477 - 19 * s**2
    blend = np.exp(-((x - 352) / 221) ** 4)
    y = y0 + 6 + (y1 - y0 - 6) * (1 - (1 - t) ** 1.41) + 71 * blend * t**4
    z = z0 * (1 - t) + z1 * t + 142 * t * (1 - t) + 89 * blend * t**2
    return np.stack([x, y, z + relief], axis=-1)


def pad():
    part = piece("10410583 upper trim reference")
    q = upper(np.linspace(-733, 733, 317), np.linspace(0, 1, 105)[:, None])
    part.patch("dash", q, Z, label="Upper pad")
    part.pipe("trim", q[0], 4.9, 18, label="Screen seal")
    lip = q[-1]
    part.patch("dash", [lip, lip + [0, 3, -7], lip + [0, 1, -21], lip + [0, -8, -42]], Y,
               label="Rolled front edge")
    for end in (0, -1):
        edge = q[:, end]
        sign = -1 if end == 0 else 1
        part.patch("dash", [edge, edge + [sign * 6, 0, -6], edge + [sign * 8, 0, -19],
                            edge + [sign * 6, 0, -101]], sign * X, label="Outer roll")
    # Wide horizontal defroster grille centered below the screen.
    for w, t, d, material, radius in [(175, 0.133, 1.1, "trim", 2.0), (168, 0.122, 1.7, "instrument", 1.2)]:
        a, b = oval(156, 3).T
        r = np.linspace(1, 0.02, 32)[:, None]
        rows = upper(w * a * r, 0.361 + t * b * r, d)
        part.patch(material, rows, Z, ring=True, label="Demister frame")
        part.fan(material, rows[-1], False, "Demister center", 213)
        part.bead(material, rows[0], radius, count=12, label="Rolled surround")
    for x in np.linspace(-164, 164, 41):
        half = 0.118 * (1 - abs(x / 168)**3) ** (1 / 3)
        part.pipe("trim", upper(x, np.linspace(0.361 - half, 0.361 + half, 15), 2.4),
                  1.32, 10, label="Demister blade")
    for t in (0.332, 0.39):
        part.pipe("trim", upper(np.linspace(-165, 165, 81), t, 2.58), 1.13, 10, label="Bridge")
    # The position of the automatic light sensor is only approximate.
    sensor = upper(-207, 0.22, 1)
    part.turn("trim", sensor, Z, [(-5, 9), (1, 10), (2.2, 9), (2.4, 6)], label="Sensor base")
    part.turn("gloss", sensor, Z, [(2.4, 5.7), (4, 5.3), (5.8, 4.4), (6.9, 2.6), (7.1, 1.1)],
              label="Light sensor dome")
    return emit(part, "dashPad")


def case():
    part = piece("Lower fascia")
    part.loft("dash", [
        (142, 0, 628, 648, 67), (153, 0, 638, 694, 103), (216, 0, 648, 720, 125),
        (345, 0, 642, 735, 146), (408, 0, 631, 735, 157), (459, 0, 618, 729, 161),
        (480, 0, 609, 713, 149), (492, 0, 625, 629, 116),
    ], power=7.6, count=216, per_span=8, label="Dash shell")
    x = np.linspace(-709, 709, 215)
    lip = upper(x, 1)
    # Stop behind the brow and the sloping bolsters rather than closing across the gauges.
    part.patch("dash", [
        lip + [0, -8, -42], np.c_[x, 750 + np.zeros_like(x), lip[:, 2] - 64],
        np.c_[x, 700 + np.zeros_like(x), np.full_like(x, 372)],
    ], Y, label="Upper return")
    part.block("dash", [352, 771, 246], [423, 83, 221], 36, label="Bolster")
    part.block("trim", [352, 808, 250], [377, 21, 174], 28, label="Bolster reveal")
    part.block("dash", [352, 815, 251], [371, 29, 168], 28, label="Knee panel")
    return emit(part, "lowerDash")


def glove():
    part = piece("Glove compartment and passenger cover")
    angle = np.radians(12)
    f = face_at([-395, 796, 244], -X, Z * np.cos(angle) + Y * np.sin(angle))
    f.key("Compartment shadow", "instrument", 0, 0, 427, 161, [16, 17, 35, 32], -70, 4.7, 4)
    f.key("Closed compartment", "dash", 0, 0, 420, 154, [14, 16, 32, 31], 2, 14, 5)
    # A mild lower-edge taper also moves the latch in the same frame.
    for surface in f.surfaces:
        p = surface.points - f.origin
        u, v = p @ f.right, p @ f.up
        surface.points += (u * (v - 78) * 0.00063)[:, None] * f.right
    latch = f.offset(-122, 37)
    latch.key("Finger well", "instrument", 0, 0, 68, 32, 10, 13, 15.1, 1)
    latch.key("Latch plate", "trim", 0, 3, 62, 22, 6, 14, 18.7, 2)
    latch.key("Latch pull", "dash", -5, 6, 40, 13, 4, 17, 23, 1.52)
    latch.cap("Lock cylinder", "darkLeather", 22, 2, 7.4, 17, 20)
    latch.stroke("Keyway", "instrument", [(18, 2), (26, 2)], 20.21, 1.4)
    part.panel(f)
    # Passenger airbag cover only. No cushion, fastener, tear seam or deployment path.
    angle = np.radians(35)
    face = face_at([-379, 770, 442], -X, Z * np.cos(angle) - Y * np.sin(angle))
    profile = rounded(0, 0, 361, 201, [19, 17, 40, 44], n=16)
    profile[:, 0] *= 1 + 0.00082 * profile[:, 1]
    face.loft("Cover shoulder", "trim", [(-47, profile * 1.043), (1, profile * 1.018), (6, profile)])
    face.flat("Panel gap", "instrument", profile, 6)
    face.key("Passenger cover", "dash", 0, 1, 349, 194, [14, 14, 36, 37], 5, 14.6, 4.5)
    for surface in face.surfaces[-3:]:
        p = surface.points - face.origin
        u, v = p @ face.right, p @ face.up
        surface.points += (0.00082 * v * u)[:, None] * face.right
    face.print("AIR BAG", 97, -53, 15.1, 8.32, width=0.84, finish="trim")
    part.panel(face)
    return emit(part, "passenger")


def binnacle():
    part = piece("Arched instrument hood")
    center, right, *_ = steering()
    x = center[0]
    # Raised semi-elliptic lip rolling into the pad. Progress around the
    # aperture from the driver's outboard corner to the center stack.
    angle = np.radians(np.linspace(183, -3, 175))
    span, rise = np.cos(angle), np.sin(angle)
    path = [
        (633, 384, 210, 167), (691, 382, 224, 188), (762, 374, 232, 209),
        (821, 367, 227, 214), (859, 360, 224, 213), (891, 352, 219, 212),
        (897, 351, 213, 204), (893, 351, 207, 196), (875, 353, 204, 193),
        (837, 360, 198, 181), (796, 376, 191, 160),
    ]
    s = np.linspace(0, len(path) - 1, 92)
    y0, z0, w, h = PchipInterpolator(np.arange(len(path)), path)(s).T[..., None]
    q = np.stack([x - w * span, y0 + 8 * rise, z0 + h * rise], axis=-1)
    part.patch("dash", q[:66], label="Brow", flip=True)
    part.patch("trim", q[65:], label="Instrument shadow", flip=True)
    for col in [0, -1]:
        edge = q[:, col]
        part.patch("dash", [edge, edge + [0, -11, -24], edge + [0, -52, -29]],
                   X if col == 0 else -X, label="Brow return")
    # Conceal the bottom of the unit behind a curved, open cutout for the shroud.
    f = face_at([x, 846, 357], right, Z)
    rim = rounded(0, -5, C["clusterW"] + 35, 49, 14)
    x = np.linspace(-145, 145, 101)
    boundary = np.vstack((rim[:8], np.c_[x[::-1], np.full_like(x, 19.5)], rim[8:24],
                          np.c_[x, np.full_like(x, -29.5)], rim[24:]))
    boundary[:, 1] += np.maximum(0, 1 - (boundary[:, 0] / 93) ** 2) ** 1.58 * 61
    f.loft("Binnacle sill", "dash", [(-55, boundary), (0, boundary), (6.5, boundary * 0.97)])
    f.flat("Binnacle sill", "dash", boundary * 0.97, 6.5)
    part.panel(f)
    return emit(part, "binnacle")


def wings(sign):
    part = piece("Outer vent with corner trim")
    angle = np.radians(sign * 15)
    direction = -np.cos(angle) * X - np.sin(angle) * Y
    f = face_at([638 * sign, 838, 371], direction, Z)
    f.key("Side molding", "dash", 0, 0, 148, 139, [27, 27, 21, 21], -112, -3, 10)
    outlet(f)
    if sign == 1:
        panel = f.offset(0, -83)
        panel.key("Lamp control housing", "dash", 0, 0, 146, 84, 14, -118, -6, 8)
        panel.key("Lighting switch surround", "trim", 0, 0, 112, 64, 8, -8, 0, 2)
        panel.cap("Lamp selector", "darkLeather", 14, -2, 19, 0, 18, 4)
        pointer = panel.offset(14, -2, degrees=42)
        pointer.key("Lamp pointer", "trim", 0, 0, 7.6, 35, 3, 12, 21, 2.4)
        pointer.stroke("Lamp indicator", "ivory", [(0, 7), (0, 15.5)], 21.28, 1.7)
        panel.print("OFF", -5, 17, 0.3, 3.54)
        # Headlamp and parking lamp symbols above the switch.
        for u, v in [(13, 24), (33, 17)]:
            panel.stroke("Lamp", "ivory", [(u, v - 3.5), (u + 2.5, v - 2.6),
                                            (u + 4, v), (u + 2.5, v + 2.6), (u, v + 3.5)], 0.32, 0.53, True)
            for offset in (-2.15, 0, 2.15):
                panel.stroke("Rays", "ivory", [(u - 4.9, v + offset), (u - 0.92, v + offset)], 0.32, 0.53)
        panel.key("Dimmer slot", "instrument", -32, 0, 17, 44, 4, -1, 0.74)
        for v in np.arange(-16, 17, 3.2):
            panel.key("Dimmer wheel", "dash", -32, v, 12.5, 2.65, 0.92, 0.61, 8 - 0.019 * v**2, 0.82)
    part.panel(f)
    return emit(part, "outboardL" if sign == 1 else "outboardR")


def build():
    return {**pad(), **case(), **glove(), **binnacle(), **wings(1), **wings(-1)}
