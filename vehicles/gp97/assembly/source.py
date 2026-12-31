"""Read selected original batches in author coordinates, with their original order.

A study may replace a particular row and can introduce independent parts.
Never select a body by year alone, discard a stored normal, or trim its faces.
"""

import gzip
import json
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path

import numpy as np

from tools.grand_prix import verify_table

from ..mesh import Mesh, join
from ..review.reference import TABLE as PARENT
from ..review.source_check import decode, require

PROOF = "d9e2b45dee3b596bd4c66e1c8eaa8d784a99df00f01956880003e22989883fbb"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True)
class Surface:
    part: str
    material: str
    mesh: Mesh
    light: np.ndarray
    parent: int | None = None


def original(folder):
    table = json.loads((folder / "gp97.json").read_bytes())
    verify_table(table)
    require(table["tableSha256"] == PARENT, "expected the first GTP original-resolution export")
    for filename, expected in (
        ("gp97.gz", table["geometrySha256"]),
        ("gp97Normals.gz", table["normalSha256"]),
        ("proof.json", PROOF),
    ):
        require(digest(folder / filename) == expected, filename)
    return table


def read(folder: Path, names=None):
    """Stream from the untouched reversible export. Row indices are stable only for PARENT."""
    table = original(folder)
    found = set()
    with gzip.open(folder / "gp97.gz", "rb") as g, gzip.open(folder / "gp97Normals.gz", "rb") as n:
        for index, row in enumerate(table["entries"]):
            part = row["group"].split("|")[-1]
            if names is not None and part not in names:
                g.seek(row["n"] * 25 + row["t"] * 12 + (-row["n"] % 4), 1)
                n.seek(row["n"] * 24, 1)
                continue
            found.add(part)
            p, normal, t, shade = decode(g, n, row)
            for array in (p, normal, t, shade):
                array.flags.writeable = False
            yield Surface(part, row["mat"], Mesh(p, normal, t), shade, index)
        require(not g.read(1) and not n.read(1), "original stream end")
    if names is not None:
        require(set(names) == found, f"missing original parts {set(names) - found}")


def collect(rows, part, materials=()):
    """Union of batches for measurement only. Never use this to renumber a source part."""
    mesh = join([r.mesh for r in rows if r.part == part and (not materials or r.material in materials)])
    require(len(mesh.t), f"no faces for {part} {materials}")
    return mesh


def report(path, results):
    """Write only to a fresh destination. Exclude NaN and Infinity from all proof records."""
    data = json.dumps(results, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(data)
