"""Independent reader for the native, single-frame double-precision study."""

import gzip
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

STEM = "Malibu-2014"


def read(directory):
    directory = Path(directory)
    table = json.loads((directory / (STEM + ".json")).read_text(encoding="utf-8"))
    path = directory / (STEM + ".gz")
    if (
        table["axes"] != "X left, Y up, Z forward"
        or table["units"] != "mm"
        or table["origin"] != "Midpoint of the front hubs"
        or table["quality"] != "visual study"
        or table["geometrySha256"] != sha256(path.read_bytes()).hexdigest()
    ):
        raise ValueError("Study identity or payload mismatch")
    rows = []
    with gzip.open(path, "rb") as stream:
        for entry in table["entries"]:
            n, k = entry["n"], entry["corners"]
            if entry["encoding"] != "native-f64-v1" or k not in (3, 4) or entry.get("positionFrames", 1) != 1:
                raise ValueError("Unexpected surface encoding")
            # Invert byte lanes and modular bit-pattern deltas independently
            # of the JavaScript reader. Keep hash checks before conversion.
            lanes = np.frombuffer(stream.read(n * 24), "u1").reshape(24, n)
            p = lanes.T.copy().view("<u4").cumsum(axis=0, dtype="<u4").view("<f8")
            nf = entry["t"] // (k - 2)
            idx = np.frombuffer(stream.read(nf * k * 4), "<u4").reshape(nf, k).cumsum(axis=0, dtype="<u4")
            if (
                sha256(p).hexdigest() != entry["pointsSha256"]
                or sha256(idx).hexdigest() != entry["polygonsSha256"]
                or stream.read(n) != bytes([255]) * n
                or stream.read((-n) % 4) != bytes((-n) % 4)
            ):
                raise ValueError("Coordinate, topology or visibility mismatch for " + entry["group"])
            # Return X left, Y aft, Z up at the front hub datum in mm.
            rows.append((entry, p[:, [0, 2, 1]] * [1, -1, 1], idx))
        if stream.tell() != table["bytes"] or stream.read(1):
            raise ValueError("Incorrect native payload length")
    return table, rows


def finish(row, application):
    value = application["equipment"].get(row["slot"])
    return row.get("finishes", {row["choice"]: row["mat"]}).get(value)
