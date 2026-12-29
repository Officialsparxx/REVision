"""Independent checks against an already built set, plus intentional failed recipes."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware"))
from parts import CATALOG, parts
from verify import inspect, load_step, require


def change_must_fail(shape, row, **changes):
    try:
        inspect(shape, {**row, **changes})
    except ValueError:
        return
    raise AssertionError(f"{row['id']}: accepted {changes}")


def mesh_report(data, row):
    mesh = row["mesh"]
    i, n, t = (mesh[k] for k in ("offset", "vertices", "triangles"))
    require(n >= 3 and t > 0, "Empty triangulation")
    raw = memoryview(data)
    vertices = raw[i : i + 12 * n].cast("f")
    faces = raw[i + 12 * n : i + 12 * n + 12 * t].cast("I")
    require(len(faces) == 3 * t and max(faces) < n, "Bad triangle index")
    require(all(math.isfinite(v) for v in vertices), "Invalid vertex")
    expected_min = -row.get("length", 0.0)
    expected_max = row.get("height", row.get("head"))
    zs = vertices[2::3]
    require(abs(min(zs) - expected_min) < 0.001 and abs(max(zs) - expected_max) < 0.001, "Mesh datum")
    # A hex face is planar. A sampled cylindrical diameter instead needs chordal allowance.
    if "flats" in row and row["kind"] != "wheelNut":
        x = vertices[0::3]
        require(abs(max(x) - min(x) - row["flats"]) < 0.001, "Incorrect rendered flats")
    # Sum signed tetrahedral volumes in the imported B-rep's native frame.
    total = 0.0
    for k in range(0, len(faces), 3):
        a, b, c = [3 * j for j in faces[k : k + 3]]
        x, y, z = vertices[a : a + 3]
        u, v, w = vertices[b : b + 3]
        s, t1, r = vertices[c : c + 3]
        total += x * (v * r - w * t1) + y * (w * s - u * r) + z * (u * t1 - v * s)
    return total / 6, i + 12 * (n + t)


def verify(folder):
    compiled = json.loads((folder / "parts.json").read_bytes())
    authored = json.loads(CATALOG.read_bytes())
    reports = json.loads((folder / "CAD-checks.json").read_bytes())
    raw = gzip.decompress((folder / "hardware.bin.gz").read_bytes())
    require(sys.byteorder == "little" and struct.calcsize("fI") == 8, "Unsupported platform")
    require(
        compiled["sources"] == authored["sources"] and compiled["notes"] == authored["notes"], "Stale sources"
    )
    require(compiled["units"] == "mm" and compiled["bytes"] == len(raw), "Buffer unit or length")
    require(len(compiled["parts"]) == len(reports), "Report count")
    worst, bad_tests, used = 0.0, 0, 0
    for recipe, row in zip(parts(authored), compiled["parts"], strict=True):
        name = recipe["id"]
        require(all(row[k] == v for k, v in recipe.items()), f"{name}: changed catalog")
        require(row["file"] == f"STEP/{name}.step", "Unexpected file")
        path = folder / row["file"]
        payload = path.read_bytes()
        require(hashlib.sha256(payload).hexdigest() == row["sha256"], "STEP bytes")
        require(b"SI_UNIT(.MILLI.,.METRE.)" in payload, "Expected STEP length unit")
        shape = load_step(path)
        measured = inspect(shape, recipe)
        require(measured == reports[name], name + ": inspection changed")
        require(row["mesh"]["offset"] == used, "Mesh offset mismatch")
        volume, used = mesh_report(raw, row)
        error = abs(volume - measured["volumeMm3"]) / measured["volumeMm3"]
        require(error < 0.006, f"{name}: tessellated volume or face ordering")
        worst = max(error, worst)
        if name == "hex-M8x30":
            for key, val in [
                ("flats", 13.05),
                ("root", 0.28),
                ("head", 5.31),
                ("length", 31),
                ("diameter", 8.1),
            ]:
                change_must_fail(shape, row, **{key: val})
                bad_tests += 1
        if name == "wheel-nut-611-964-1":
            for key, val in [("seatIncluded", 90), ("bore", 11.9), ("flats", 18)]:
                change_must_fail(shape, row, **{key: val})
                bad_tests += 1
        if name == "wheel-stud-610-254":
            change_must_fail(shape, row, knurl=12.7)
            bad_tests += 1
        if name == "washer-M8":
            change_must_fail(shape, row, outside=16.1)
            bad_tests += 1
    require(used == len(raw) and bad_tests == 10, "Missed bytes or controls")
    print(
        f"{len(reports)} STEP imports and preview volumes. Largest relative tessellation volume error {worst:.5%}. {bad_tests} deliberately incorrect recipes rejected."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    verify(parser.parse_args().folder)
