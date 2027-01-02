"""Local master for a visual study of interior mirror 10345906.

The dial, lenses and shell reference the service photographs. The stem and
windshield shoe depend on the installation. Supply the local face, product
length and width in millimetres. No car pose is embedded in this part.
"""

import numpy as np

from cabin.riviera97.surfaces import circle, rounded
from vehicles.gp97.assembly.craft import face_at


def contour(length, width):
    # Padded oblong with shallow arch. Keep the centerline extremes at the
    # specified size, including at the windscreen side of the bezel.
    a = np.arange(212) * (2 * np.pi / 212)
    x, y = np.cos(a), np.sin(a)
    k = (abs(x)**4.55 + abs(y)**4.55)**(-1 / 4.55)
    return np.c_[x * k * length / 2, y * k * (1 - 0.201 * (x * k)**2) * width / 2]


def reading_light(part, frame, hand, length, width):
    # Keep the plate and the pocket on the lower side of the housing.
    center = hand * 0.339 * length
    flat = face_at(frame.at(center, -width * 0.424, -17.9),
                   frame.right + hand * 0.067 * frame.up,
                   frame.normal * 0.931 - (frame.up - hand * 0.067 * frame.right) * 0.365)
    edge = rounded(0, 0, 53, 20, [4, 5, 5, 6], n=14)
    edge[:, 1] *= 1 - 0.012 * hand * edge[:, 0]
    edge[:, 0] += 0.17 * hand * edge[:, 1]
    flat.loft("Reading lamp frame", "trim", [(-7, edge * 1.04), (-0.55, edge * 1.08),
                                              (0, edge * 1.07), (0.39, edge)])
    flat.flat("Reflector", "alloy", edge, 0.28)
    flat.cap("Bulb crown", "bulb", 0, -1, 4.65, 0, 1.58, edge=0.77, n=40)
    flat.loft("Lamp lens", "outerlens", [(0.32, edge), (1.78, edge * 0.956), (2.3, edge * 0.927)])
    flat.flat("Lamp lens", "outerlens", edge * 0.927, 2.3)
    for s in (-1, 1):
        flat.cap("Retainer impression", "alloy", 12 * s, 6, 0.95, 1.89, 2.56, n=16)
    part.panel(flat)
    key = face_at(frame.at(hand * length * 0.164, -width * 0.502, -12),
                  frame.right, frame.normal)
    key.cap("Switch lip", "instrument", 0, 0, 7.14, -5.2, 0.82, n=56)
    key.cap("Switch", "trim", 0, 0, 5.67, 0.5, 3.1, 1.19, n=64)
    part.panel(key)


def housing(part, frame, length, width):
    shell = face_at(frame.origin, frame.right, frame.up)
    stations = [
        (-42.4, length * 0.36, width * 0.54), (-40, length * 0.63, width * 0.72),
        (-33.5, length - 29, width - 11.4), (-25, length - 8.1, width - 3.5),
        (-15, length - 1.4, width - 0.4), (-7, length, width),
        (-2.1, length, width), (0.2, length - 1.4, width - 0.94),
        (0.93, length - 3.2, width - 3.1), (1.01, length - 7.7, width - 7.6),
        (0.45, length - 8.8, width - 8.7), (-1.25, length - 9.4, width - 9.3),
    ]
    profiles = [(d, contour(w, h)) for d, w, h in stations]
    shell.loft("10345906 shell", "seal", profiles)
    shell.flat("Back", "seal", profiles[0][1], profiles[0][0], reverse=True)
    shell.flat("Planar mirror", "mirror", profiles[-1][1], -0.82)
    shell.revolve("Pivot collar", "trim", 0, 6.1, [(-47, 9.3), (-44, 12), (-42, 12.2)])
    shell.flat("Socket shadow", "instrument", circle(0, 6.1, 9.3, 54), -47, reverse=True)
    part.panel(shell)
    for side in (-1, 1):
        reading_light(part, frame, side, length, width)
    lever = face_at(frame.at(0, -width * 0.49, -15.5), frame.right, frame.normal)
    lever.key("Toggle recess", "instrument", 0, 0, 27, 28, 5, -8, 1.1, 2.1)
    lever.key("Day night lever", "trim", 0, 3.4, 20.6, 25.4, [9, 9, 2, 2], -2, 9.6, 4)
    for y in (-3, 0, 3, 6):
        lever.key("Toggle grip", "dash", 0, y, 14.7, 1.42, 0.69, 9, 10.3, 0.39)
    part.panel(lever)
