"""Unmask the old muffler opening while retaining its complete source.

The first review groups six disconnected closures with the two dark
outlet tubes in the same material batch. Move only the closures to the
existing optional backing part. Their original ordering is invertible.
"""

import argparse
from pathlib import Path

import numpy as np

from tools.native_geometry import native_summary, row_bytes

from ..mesh import Mesh
from ..review.source_check import require
from . import codec
from .source import Surface, digest, read, report

# Fixed indices on the pinned exterior only. Cap pair, outer screens and
# full-width notch baffles start after the last two 3 x 65 tube sleeves.
BACK, TIP = 147, 156
TUBES = 390, 512
SHEETS = 964, 1488
COUNT = 990, 1368


def cut(source, keep, names):
    m = source.mesh
    n, t = keep
    require(m.t[:t].max() < n <= m.t[t:].min(), "Outlet partition crosses a face")
    return (
        Surface(names[0], source.material, Mesh(m.p[:n], m.n[:n], m.t[:t]), source.light[:n]),
        Surface(names[1], source.material, Mesh(m.p[n:], m.n[n:], m.t[t:] - n), source.light[n:]),
    )


def attach(base, extra):
    a, b = base.mesh, extra.mesh
    require((base.part, base.material) == (extra.part, extra.material), "Finish mismatch")
    mesh = Mesh(np.vstack((a.p, b.p)), np.vstack((a.n, b.n)), np.vstack((a.t, b.t + len(a.p))))
    return Surface(base.part, base.material, mesh, np.r_[base.light, extra.light])


def restore(rows, expected):
    backing, screens = cut(rows[BACK], SHEETS, ("backing", "exhaust"))
    tips = attach(rows[TIP], screens)
    for original, i in ((backing, BACK), (tips, TIP)):
        require(codec.hashes(original) == expected[str(i)], "Outlet partition not reversible")


def relocate(rows):
    tubes, screens = cut(rows[TIP], TUBES, ("exhaust", "backing"))
    revised = {BACK: attach(rows[BACK], screens), TIP: tubes}
    restore(revised, {str(i): codec.hashes(row) for i, row in rows.items()})
    return revised


def layout(entries):
    result = entries.copy()
    for i, part, size, new_size in (
        (BACK, "backing", SHEETS, tuple(a + b - c for a, b, c in zip(SHEETS, COUNT, TUBES, strict=True))),
        (TIP, "exhaust", COUNT, TUBES),
    ):
        r = entries[i]
        require(
            (codec.key(r), r["section"], r["mat"], r["n"], r["t"]) == (part, 4, "liner", *size),
            "Unrecognized exterior at outlet partition",
        )
        result[i] = dict(r, n=new_size[0], t=new_size[1])
    return result


def original_hashes(base, shape):
    """The backing already follows the revised glass before this partition."""
    from .align import Shape, move

    params = Shape(**shape)
    return {
        str(row.parent): codec.hashes(move(row, params)[0])
        for row in read(base, {"backing", "exhaust"})
        if row.parent in (BACK, TIP)
    }


def prepare(source, dest):
    from .package import checked

    index = checked("body", source)
    require("outlets" not in index, "Already separated")
    entries = index["entries"]
    expected = layout(entries)
    original = {}
    with (source / "geometry.bin").open("rb") as g, (source / "normals.bin").open("rb") as n:
        for i in (BACK, TIP):
            g.seek(sum(row_bytes(e) for e in entries[:i]))
            n.seek(sum(24 * e["n"] for e in entries[:i]))
            original[i] = codec.decode(g, n, entries[i])
            require(codec.hashes(original[i]) == index["rows"][i]["digests"], "Review original outlets")
    revised = relocate(original)
    changes = {}
    for i, row in revised.items():
        labels = (
            [[row.part, *SHEETS], ["Outlet screens", COUNT[0] - TUBES[0], COUNT[1] - TUBES[1]]]
            if i == BACK
            else [[row.part, *TUBES]]
        )
        entry, geometry, normals, check = codec.encode(row, 4, None, labels)
        require(entry == expected[i] and not any(check["check"].values()), "Bad outlet reassembly")
        index["rows"][i] = check
        changes[i] = (geometry, normals)
    dest.mkdir(parents=True, exist_ok=False)
    for field, file in enumerate(("geometry.bin", "normals.bin")):
        with (source / file).open("rb") as src, (dest / file).open("xb") as out:
            for i, e in enumerate(entries):
                size = 24 * e["n"] if field else row_bytes(e)
                data = src.read(size)
                require(len(data) == size, "Truncated body source")
                out.write(changes[i][field] if i in changes else data)
            require(not src.read(1), "Trailing bytes in body source")
        require(digest(source / file) == index["hashes"][file], "Source changed during separation")
        index["hashes"][file] = digest(dest / file)
    require(native_summary(entries) == native_summary(expected), "Native counts differ")
    index["entries"] = expected
    index["outlets"] = dict(
        parentSection=digest(source / "index.json"),
        source=digest(Path(__file__)),
        original={str(i): codec.hashes(row) for i, row in original.items()},
        vertices=COUNT[0] - TUBES[0],
        triangles=COUNT[1] - TUBES[1],
    )
    report(dest / "index.json", index)
    print(
        "Recovered both parent batches. Moved",
        COUNT[0] - TUBES[0],
        "vertices and",
        COUNT[1] - TUBES[1],
        "faces to optional backing.",
        native_summary(expected),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.destination)
