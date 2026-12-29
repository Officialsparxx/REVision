"""Visible pedal rubbers and driver's mat, 1997 Riviera visual reference.

Carrier positions and rotations come from the parent study. See the evidence
ledger for the difference between the service cover and the photographed car.
No connections, pivots, travel or clearances are specified by these surfaces.
"""

import numpy as np

from .surfaces import Face, rounded


def pad(position, incline=0.375):
    front = np.array([0.0, np.cos(incline), np.sin(incline)])
    right = np.array([-1.0, 0.0, 0.0])
    return Face(np.array(position), right, np.cross(front, right), front)


def brake(position):
    """Estimate the older ribbed face from a 1997 oblique view."""
    p = pad(position)
    # Scale cue only. Later service pad 15210659 has a different tread.
    width, height, depth = 135.48, 2.01 * 25.4, 13.71
    front = -0.8 + depth
    p.key("Brake carrier", "cast", 0, 0, 126, 44, 5, -12.84, -0.62, 1.8)
    p.key("Brake cover", "rubber", 0, 0, width, height, 6, -0.8, front - 2.14, 2.64)
    # The bottom left corner of the frontal stack photograph resolves the
    # recessed lettering and horizontal lower tread on the installed cover.
    p.key("ABS tablet", "tireedge", 0, 10.57, 125.9, 18.5, 2.09, front-2.52, front, 0.92)
    p.print("ANTI-LOCK BRAKE SYSTEM",0,10.57,front+.19,6.29,.708,"rubber",.194)
    for y in [-2.92,-8.83,-14.74,-20.65]:
        p.key("Brake tread", "tireedge", 0, y, 126.6 - (abs(y) / 10)**2, 3.59,
              1.22, front - 2.4, front, 1.06)
    return p.surfaces


def parking(position):
    """Pad, raised border and white lettering shown in Buick's manual, p. 2-27."""
    p = pad(position)
    p.key("Parking brake pad", "rubber", 0, 0, 50.4, 66.8, 6.5, -12.8, 10.9, 2.3)
    for sign in (-1, 1):
        for i in range(2):
            p.key("Parking tread", "tireedge", 0, sign*(23.18+5.8*i), 46.7-i*2.4,
                  3.61, 1.62, 10.66, 13.11, 0.96)
    p.key("Release pad", "tireedge", 0, 0, 46.8, 38.8, 2.72, 10.7, 12.19, 0.86)
    p.stroke("Release pad edge", "rubber", rounded(0, 0, 42.3, 34.6, 2.01), 12.41, 1.03, True)
    for word,y in [("PUSH",8.3),("TO",0),("RELEASE",-8.3)]:
        p.print(word, 0, y, 12.44, 5.48, 0.726, "ivory", 0.17)
    return p.surfaces


def heel_mat(footpan):
    """Driver carpet tread from the burgundy car, draped over the existing pan."""
    p = Face(np.array([417., -628., 0.]), *np.eye(3))
    p.key("Heel mat", "rubber", 0, 0, 297., 194., 9.4, 5.9, 9.1, 1.4)
    for x in np.linspace(-136.,136.,17):
        p.key("Heel mat longitudinal ribs", "tireedge", x, 0, 3.12, 179., 1.53, 8.83, 10.68, 0.73)
    p.stroke("Heel mat binding", "tireedge", rounded(0, 0, 289., 186., 7.5), 9.32, 2.7, True)
    for part in p.surfaces:
        x,y=part.points[:,:2].T
        part.points[:,2]+=footpan(x,y)
    return p.surfaces
