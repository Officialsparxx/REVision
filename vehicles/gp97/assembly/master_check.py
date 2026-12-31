"""Recover each donor feature directly from the assembled package.

No use of the authoring batch assembler or of a display matrix. Source
offsets identify pieces even when names are identical on two parts.
"""

import argparse
import gzip
from collections import Counter
from pathlib import Path

from ..review.source_check import require
from . import codec, power
from .cuts import inputs
from .source import report


def test(folder, native, metadata):
    table, proof = inputs(folder)
    master = power.Master.open(native, metadata)
    applied = table["assembly"]["series"]["translationMM"]
    require(applied == list(power.TRANSLATION), "Different donor registration")
    ref = {}
    for i, batch in enumerate(master.table["entries"]):
        key = batch["group"].split("|")[2]
        if key in master.keys:
            for j, feature in enumerate(batch["pieces"]):
                ref[i, j] = key, feature
    totals = Counter()
    source_types = Counter()
    rows = set()
    with gzip.open(folder / "gp97.gz", "rb") as f:
        for entry, record in zip(table["entries"], proof["rows"], strict=True):
            part = codec.key(entry)
            row = codec.decode(f, None, entry)
            if not part.startswith("power."):
                require(entry["section"] != "series", "Missing donor name")
                continue
            totals["batches"] += 1
            require(entry["section"] == "series" and row.part == part, "Missing installation frame")
            a = b = 0
            for name, n, m, i, j, precision in record["labels"]:
                require((i, j) in ref, "Repeated or unexpected donor feature")
                key, piece = ref.pop((i, j))
                require(part == "power." + key, "Wrong occurrence")
                require(
                    (name, n, m, precision, entry["corners"])
                    == tuple(piece[k] for k in ("name", "n", "f", "dtype", "arity")),
                    "Wrong feature identity or topology",
                )
                rows.add(i)
                source_types[precision] += n
                # Undo the signed axis permutation. Compare little-endian bytes,
                # including the sign of zero, against the uncompressed master.
                xyz = row.mesh.p[a : a + n][:, [0, 2, 1]]
                xyz[:, 2] *= -1
                faces = row.mesh.t[b : b + m]
                require(faces.min() >= a and faces.max() < a + n, "Index escaped piece")
                for tag, values in [
                    ("xyz", xyz.astype("<f8", copy=False)),
                    ("face", (faces - a).astype("<u4", copy=False)),
                    ("ao", row.light[a : a + n]),
                ]:
                    start = piece[tag + "Offset"]
                    require(
                        values.tobytes() == master.data[start : start + values.nbytes].tobytes(),
                        f"{part} {name} {tag}",
                    )
                totals["features"] += 1
                totals["vertices"] += n
                totals["polygons"] += m
                totals["corners"] += faces.size
                a += n
                b += m
            require(a == len(row.mesh.p) and b == len(row.mesh.t), "Extra donor content")
        require(not f.read(1) and not ref, "Incomplete package comparison")
    return dict(
        tableSha256=table["tableSha256"],
        master=power.NATIVE,
        applicationParts=len(master.keys),
        originalBatches=len(rows),
        verticesByEarlierPrecision=dict(source_types),
        **totals,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "native", "metadata", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    result = test(args.folder, args.native, args.metadata)
    report(args.output, result)
    print(result)
