"""Monsoon CD face. Calibrate visible positions to the reported stock bezel opening.

Only the neighboring control centers are reconstructed. The case dimensions
in cabin.json are independent references with unknown screw and bracket offsets.
"""

import numpy as np

from cabin.riviera97.surfaces import rounded

from .cabin import C, INCH, emit, piece
from .planar import homography, mapped

WIDTH = C["radioW"] * INCH
HEIGHT = C["radioH"] * INCH
# Estimated upper left, upper right, lower right, lower left in M4907 p25,
# original 640 x 427, pixels from upper left. These are not mounting points.
CORNERS = np.array([[208, 83], [523, 106], [528, 240], [206, 246]], float)
FRAME = np.array([[-1, 1], [1, 1], [1, -1], [-1, -1]]) * [WIDTH / 2, HEIGHT / 2]


TRANSFORM = homography(CORNERS, FRAME)


def xy(x, y):
    """Estimate dial positions in the bezel plane, ignoring their actual relief."""
    return tuple(mapped(TRANSFORM, (x, y)))


def well(face, x, y, width, height, radius, label):
    outlines = [(d, rounded(x, y, width + 2 * extra, height + 2 * extra, radius + extra))
                for d, extra in [(0.06, 1.15), (0.42, 0.74), (0.62, 0.34), (0.67, 0)]]
    face.loft(label, "trim", outlines)
    face.flat(label, "instrument", outlines[-1][1], 0.67)


def dial(face, label, x, y, radius, height):
    face.cap(label + " recess", "instrument", x, y, radius + 0.85, 0, 1, n=64)
    face.cap(label + " skirt", "trim", x, y, radius, 0.7, height * 0.58, edge=0.75, n=64)
    face.cap(label + " crown", "darkLeather", x, y, radius * 0.94, height * 0.51, height,
             edge=height * 0.22, n=80)


def preset(face, x, y, number, text):
    f = face.offset(*xy(x, y))
    name = "Memory " + str(number)
    f.key(name, "darkLeather", 0, 0, 19.6, 16.2, 3.3, 0.5, 4.7, 1.6)
    if text:
        offset = 3.15 if number < 4 else -3.15
        f.print(str(number), 0, offset, 4.88, 3.65, width=0.75)
        f.print(text, 0, -offset, 4.88, 3.0)
    else:
        f.print(str(number), 0, -3.15, 4.88, 3.65, width=0.75)


def small_button(face, x, y, w, h, texts, size=2.75):
    f = face.offset(*xy(x, y))
    f.key(" ".join(texts), "darkLeather", 0, 0, w, h, min(w, h) * 0.44, 0.5, 4, 1.15)
    for i, text in enumerate(texts):
        f.print(text, 0, (len(texts) - 1 - 2 * i) * h / 5, 4.22, size)


def deck(face):
    well(face, *xy(328, 106), 130, 6.8, 3.25, "CD slot")
    u, v = xy(486, 150)
    face.key("Dark display", "gloss", u, v, 46.2, 54.6, 3.7, 0, 1.15, 0.65)
    face.print("THEFTLOCK", *xy(482, 110), 1.36, 2.11, finish="silver")
    face.print("MONSOON", *xy(471, 186), 1.34, 2.26, finish="silver")
    face.print("CD", *xy(511, 188), 1.36, 2.41, finish="silver")
    well(face, *xy(366, 160), 94, 39.2, 5, "Preset surround")
    for number, text in enumerate(["PREV", "RDM", "NEXT", "REV", "", "FWD"], 1):
        column = (number - 1) % 3
        x = (309, 347, 383)[column]
        y = (139 if number <= 3 else 175) + column
        preset(face, x, y, number, text)
    small_button(face, 425, 142, 28, 13.4, ["EJECT"], 2.95)
    small_button(face, 414, 174, 13.5, 20, ["AM", "FM"])
    small_button(face, 439, 175, 13.5, 20, ["CD", "AUX"])
    # Keep the separate SCV skirt visible behind the main power knob.
    x, y = xy(254, 154)
    face.cap("SCV skirt", "trim", x, y, 13.4, 0, 3, 0.95)
    dial(face, "Volume", x, y, 11.3, 14.3)
    face.print("PWR", *xy(224, 125), 0.32, 3.25, finish="signal")
    face.print("VOL", *xy(266, 125), 0.32, 2.78)
    face.print("SCV", *xy(218, 181), 0.32, 2.59)
    for angle in range(133, 231, 24):
        f = face.offset(x, y, degrees=angle)
        f.cap("SCV dot", "ivory", 15.5, 0, 0.91, 0, 0.27, n=18)
    face.print("TUNE", *xy(218, 195), 0.32, 2.55)
    dial(face, "Tuning", *xy(254, 217), 10.35, 11.8)


def lower(face):
    x, y = xy(321, 216)
    face.key("Seek", "darkLeather", x, y, 42, 19.8, 8.3, 0, 6, 2.25)
    face.print("SEEK", x, y, 6.23, 3.5, width=0.58)
    for sign in (-1, 1):
        f = face.offset(x + sign * 13, y)
        f.stroke("Seek arrow", "ivory", [(-3 * sign, -5), (3 * sign, 0), (-3 * sign, 5)],
                 6.25, 0.59, True)
    small_button(face, 385, 206, 20.75, 8.9, ["RECALL"], 2.44)
    small_button(face, 385, 226, 20.75, 8.9, ["P.SCAN"], 2.42)
    x, y = xy(451, 206)
    face.key("EQ label", "dash", x, y, 62, 6.65, 2.8, 0, 1.6, 0.5)
    for label, px in zip(("FADE", "BAL", "BASS", "TREB"), [418, 440, 465, 486], strict=True):
        face.print(label, *xy(px, 206), 1.83, 2.16, width=0.55)
        dial(face, label, *xy(px, 225), 4.64, 7.01)
    small_button(face, 511, 211, 13.2, 11.5, ["AUTO", "TONE"], 2.26)
    for text, px in [("HR", 504), ("MN", 517)]:
        small_button(face, px, 230, 7.6, 5.1, [text], 1.59)


def build(plane):
    part = piece("Monsoon CD head unit face")
    # Isolated as an insert. Do not include the other panels' shared surfaces here.
    face = plane.offset(0, 0)
    face.surfaces = []
    face.key("Receiver face", "dash", 0, 0, WIDTH + 2, HEIGHT + 2, 4.8, -5, 0, edge=0.82)
    deck(face)
    lower(face)
    part.panel(face)
    return emit(part, "monsoon")
