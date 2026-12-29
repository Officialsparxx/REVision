"""Original stroke lettering and chamfered seven-segment display geometry."""

from functools import lru_cache

import numpy as np
import shapely as sh

from .surfaces import triangles

# A nine by nine pen grid. Polylines are joined before triangulating the ink.
GLYPH = {
    "A": "004880 2262",
    "B": "00086887856404 6483816000",
    "C": "8778280701206071",
    "D": "00085887726100",
    "E": "80000888 0464",
    "F": "000888 0464",
    "G": "87682807012060818454",
    "H": "0008 0484 8088",
    "I": "0888 4840 0080",
    "J": "0888 888160200102",
    "K": "0008 0288 3580",
    "L": "080080",
    "M": "0008438880",
    "N": "00088088",
    "O": "206081876828070120",
    "P": "00086887856404",
    "Q": "206081876828070120 4380",
    "R": "00086887856404 4480",
    "S": "876828070514748381602001",
    "T": "0888 4840",
    "U": "080120608188",
    "V": "084088",
    "W": "0820456088",
    "X": "0880 0088",
    "Y": "084488 4440",
    "Z": "08880080",
    "0": "206081876828070120",
    "1": "164840 1070",
    "2": "061868878574010080",
    "3": "06186887856434 648381602001",
    "4": "6068 680383",
    "5": "880804648381602001",
    "6": "776828070120608183641403",
    "7": "08888630",
    "8": "246485876828070524 246483816020010324",
    "9": "112060818768280705246485",
    "/": "0088",
    "&": "80521427283857460401105084",
    "-": "0484",
    "+": "0484 4741",
    ".": "4041",
    ":": "4142 4647",
    "!": "4843 4140",
    ">": "078401",
    "<": "870481",
    "k": "0800 0176 3470",
    "m": "0006153440 34658680",
    "h": "0800 0415657480",
}


@lru_cache(maxsize=256)
def lettering(text, height, aspect, weight):
    pitch = aspect + 0.13 + weight * 0.8
    cursor = 0.0
    lines = []
    for char in text:
        if char == " ":
            cursor += pitch * 0.54
            continue
        w = aspect * {"I": 0.49, "/": 0.71, "M": 1.2, "W": 1.18, "m": 1.25, ".": 0.22, ":": 0.22}.get(
            char, 1.0
        )
        for stroke in GLYPH[char].split():
            p = np.array(list(map(int, stroke))).reshape(-1, 2) * [w / 8, 1 / 8] + [cursor, 0]
            lines.append(sh.LineString(p))
        cursor += w + pitch - aspect
    shell = sh.union_all(
        sh.buffer(lines, weight * 0.5, cap_style="square", join_style="mitre", mitre_limit=1.5)
    )
    pos, faces = triangles(shell)
    return (pos - (pos.max(axis=0) + pos.min(axis=0)) * 0.5) * height, faces


SEGMENTS = ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgecd", "abc", "abcdefg", "abcdfg")


def numeric(face, text, x, y, depth, h, aspect=0.52, finish="phosphor", ghost=True, name="VFD", addressable=False):
    """Digits lie on their own plane under the glass. Display values are illustrative."""
    w = h * aspect
    step = 1.32 * w
    advances = [step if c.isdigit() else 0.46 * step for c in text]
    x -= sum(advances) * 0.5
    cell = 0
    for c, advance in zip(text, advances, strict=True):
        cx = x + advance / 2
        x += advance
        if not c.isdigit():
            for dy in [0.19, -0.19] if c == ":" else [-0.46]:
                face.cap(name, "clockOnly" if addressable and c == ":" else finish, cx, y + dy * h, h * 0.058, depth - 0.16, depth, 0.03, 12)
            continue
        for label, (u, v, turn) in zip(
            "abcdefg",
            [(0, 1, 0), (1, 0.5, 1), (1, -0.5, 1), (0, -1, 0), (-1, -0.5, 1), (-1, 0.5, 1), (0, 0, 0)],
        ):
            length = (0.5 * h if turn else w) * 0.5 - h * 0.021
            b = 0.058 * h
            shape = np.array(
                [
                    [-length, 0],
                    [b - length, -b],
                    [length - b, -b],
                    [length, 0],
                    [length - b, b],
                    [b - length, b],
                ]
            )
            if turn:
                shape = shape[:, ::-1]
            ink = finish if label in SEGMENTS[int(c)] else "ghost"
            path = shape + [cx + u * 0.5 * w, y + v * 0.5 * h]
            if addressable:
                electrode = f"{cell}{label}"
                with face.channel("display." + electrode):
                    face.flat(name + " " + electrode, ink, path, depth)
            elif ghost or ink == finish:
                face.flat(name, ink, path, depth)
        cell += 1
