"""Check triangle seams without changing coordinates, normals, indices or files."""

import argparse
import struct
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engines" / "ls1"))
from cad import require
from casting.exchange import NAME, digest, read_json, write_json
from casting.mesh import decode_access, parse


def audit(document, binary, shape):
    ids = {}
    sides = Counter()
    count = 0
    for primitive in shape["primitives"]:
        stream = decode_access(document, binary, primitive["attributes"]["POSITION"])
        # CAD faces have distinct normal fields and material splits. Check
        # geometric coincidence at the actual precision of the delivered GLB.
        index = [ids.setdefault(p, len(ids)) for p in struct.iter_unpack("<3f", stream)]
        for a, b, c in struct.iter_unpack("<3I", decode_access(document, binary, primitive["indices"])):
            i, j, k = index[a], index[b], index[c]
            require(i != j and j != k and k != i, "Collapsed facet")
            sides[i, j] += 1
            sides[j, k] += 1
            sides[k, i] += 1
            count += 1
    boundary = sum((b, a) not in sides for a, b in sides)
    repeated = sum(n - 1 for n in sides.values())
    return {
        "uniquePositions": len(ids),
        "triangles": count,
        "unpairedDirections": boundary,
        "extraDirections": repeated,
    }


def verify(folder):
    file = folder / (NAME + ".glb")
    checksum = digest(file)
    require(read_json(folder / "glb-readback.json")["sha256"] == checksum, "Stale input")
    doc, binary = parse(file.read_bytes())
    report = {}
    for mesh in doc["meshes"]:
        row = audit(doc, binary, mesh)
        print(mesh["name"], row["unpairedDirections"], "unpaired,", row["extraDirections"], "repeated")
        require(
            row["unpairedDirections"] == 0 and row["extraDirections"] == 0,
            f"Non-paired triangle edges on {mesh['name']}",
        )
        require(mesh["name"] not in report, "Duplicate mesh")
        report[mesh["name"]] = row
    return {
        "sha256": checksum,
        "comparison": "exact float32 positions per master, across materials",
        "designs": report,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    summary = verify(folder)
    write_json(folder / "seams.json", summary)
