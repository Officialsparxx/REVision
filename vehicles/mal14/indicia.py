"""Purpose-drawn markings for static controls, without fonts or bitmaps."""

import numpy as np

from .marks import LETTERS

GLYPHS = {
    **LETTERS,
    "D": "00 07 47 65 62 40 00",
    "F": "00 07 67|04 44",
    "G": "66 57 17 06 01 10 50 61 63 33",
    "H": "00 07|60 67|04 64",
    "J": "07 67|47 41 30 10 01",
    "K": "00 07|02 67|23 60",
    "N": "00 07 60 67",
    "P": "00 07 57 66 64 53 03",
    "Q": "10 50 61 66 57 17 06 01 10|32 60",
    "V": "07 30 67",
    "W": "07 10 33 50 67",
    "X": "07 60|00 67",
    "Y": "07 34 67|34 30",
    "0": LETTERS["O"],
    "1": "16 37 30|10 50",
    "2": "06 17 57 66 65 02 00 60",
    "3": "07 57 66 65 54 24|54 63 61 50 00",
    "4": "50 57 47 03 63",
    "5": "67 07 04 54 63 61 50 00",
    "6": "66 57 17 06 01 10 50 61 63 54 04",
    "7": "07 67 30",
    "8": "14 05 06 17 57 66 65 54 14 03 01 10 50 61 63 54",
    "9": "14 05 06 17 57 66 61 50 10 01|14 64",
    "-": "03 63",
    "+": "03 63|30 36",
    "/": "00 67",
    "<": "56 13 50",
    ">": "16 53 10",
}


def legend(panel, name, s, x, y, d, h=3.1, mat="label", width=0.792):
    """Stroke paths on a control's own surface with centered baseline."""
    scale = h / 7
    for i, letter in enumerate(s):
        if letter == " ":
            continue
        for path in GLYPHS[letter].split("|"):
            pts = np.array([[int(t[0]), int(t[1])] for t in path.split()], float)
            pts -= np.array([3 - 8.9 * (i - (len(s) - 1) / 2), 3.5])
            pts = pts * [scale * width, scale] + [x, y]
            closed = np.array_equal(pts[0], pts[-1])
            panel.stroke(name, mat, pts[:-1] if closed else pts, d, 0.469 * scale, closed=closed, n=6)
