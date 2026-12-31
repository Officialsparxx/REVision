"""Hand-shaped visual badges. No textures, typefaces or registration numbers."""

import numpy as np

from .geometry import rounded
from .openings import polygon


def emblem(m, layer, label, fn, size, *, paired=False):
    # The bowtie is defined in local face coordinates, right and up.
    # Bright border, a dark inner reveal and a shallow gold inlay.
    mark = polygon(
        rounded(
            np.array(
                [
                    (-0.5, -0.072),
                    (-0.424, 0.072),
                    (-0.152, 0.072),
                    (-0.152, 0.145),
                    (0.152, 0.145),
                    (0.152, 0.072),
                    (0.5, 0.072),
                    (0.425, -0.072),
                    (0.152, -0.072),
                    (0.152, -0.145),
                    (-0.152, -0.145),
                    (-0.152, -0.072),
                ]
            )
            * size,
            size * 0.008,
            4,
        )
    )
    for i, (shrink, depth, mat) in enumerate(
        ((0.0, 0.0, "gap"), (0.008, 0.012, "polish"), (0.025, 0.021, "honey"), (0.033, 0.024, "gold"))
    ):
        region = mark if i == 0 else mark.buffer(-size * shrink, join_style="mitre")
        m.sheet(
            layer,
            label + ".inlay",
            mat,
            region,
            lambda u, v: fn(u, v, size * (depth + 0.003 * (1 - (u / size) ** 2))),
            size / 37,
            paired=paired,
        )
        uv = np.array(region.exterior.coords[:-1])
        p = np.stack([fn(*uv.T, size * n) for n in (depth - 0.01, depth + 0.003)])
        m.grid(layer, label + ".rim", mat, p, paired=paired, loop=True)


# Small, purpose-drawn strokes for the right rear model legend.
# Drawn with open segments so no font data is placed in the asset.
LETTERS = {
    "M": "00 07 34 67 60",
    "A": "00 27 47 60|12 52",
    "L": "07 00 60",
    "I": "30 37",
    "B": "00 07 57 66 65 54 04|54 63 61 50 00",
    "U": "07 01 10 50 61 67",
    "S": "60 00|67 17 06 05 14 54 63 61 50",
    "T": "07 67|37 30",
    "Z": "07 67 00 60",
    "E": "67 07 00 60|04 54",
    "C": "66 57 17 06 01 10 50 61",
    "O": "10 50 61 66 57 17 06 01 10",
    "R": "00 07 57 66 65 54 04|34 60",
}


def text_mark(m, name, word, surface, scale, material="bright", layer="badges"):
    for i, letter in enumerate(word):
        if letter == " ":
            continue
        for segment in LETTERS[letter].split("|"):
            pts = np.array([[int(p[0]), int(p[1])] for p in segment.split()], float)
            u = scale * (i * 8.3 + pts[:, 0] + 0.15 * pts[:, 1])
            v = scale * 0.8 * pts[:, 1]
            m.bead(layer, name, material, surface(u, v), 0.69 * scale, paired=False, n=8)
