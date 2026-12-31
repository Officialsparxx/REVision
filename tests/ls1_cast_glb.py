"""Validate converted extents, indices, winding and oriented mesh volumes."""

import argparse
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engines" / "ls1"))
from cad import require
from casting.exchange import NAME, digest, read_json, write_json
from casting.mesh import decode_access, parse


def vectors(doc, binary, index):
    stream = decode_access(doc, binary, index)
    return list(struct.iter_unpack("<3f", stream))


def ptx(m, p):
    x, y, z = p
    w = [m[i] * x + m[4 + i] * y + m[8 + i] * z + m[12 + i] for i in range(3)]
    return (w[0] * 1000, -w[2] * 1000, w[1] * 1000)


def placement_error(transform, matrix):
    """Compare four affine anchors in each frame, including orientation."""
    worst = 0.0
    for x, y, z in ((0, 0, 0), (100, 0, 0), (0, 100, 0), (0, 0, 100)):
        expected = [a * x + b * y + c * z + q for a, b, c, q in matrix[:3]]
        actual = ptx(transform, (x / 1000, z / 1000, -y / 1000))
        worst = max(worst, math.dist(expected, actual))
    require(worst < 1e-6, "Incorrect GLB pose or axis mapping")
    return worst


def evaluate(doc, binary, mesh):
    flat = bad = faces = 0
    total = area = lost = 0.0
    points = []
    for p in mesh["primitives"]:
        vertices = vectors(doc, binary, p["attributes"]["POSITION"])
        normals = vectors(doc, binary, p["attributes"]["NORMAL"])
        require(len(vertices) == len(normals) and vertices, "Vertex count")
        require(all(math.isfinite(i) for a in vertices for i in a), "Invalid vertex")
        require(all(abs(math.hypot(*q) - 1) < 1e-6 for q in normals), "Bad normal")
        points.extend(vertices)
        data = decode_access(doc, binary, p["indices"])
        for i, j, k in struct.iter_unpack("<3I", data):
            faces += 1
            a, b, c = vertices[i], vertices[j], vertices[k]
            x, y, z = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            u, v, w = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            l, m, n = y * w - z * v, z * u - x * w, x * v - y * u
            three = math.hypot(l, m, n)
            if three == 0:
                flat += 1
                continue
            normal = [normals[i][q] + normals[j][q] + normals[k][q] for q in range(3)]
            if normal[0] * l + normal[1] * m + normal[2] * n < 0:
                bad += 1
                lost += three
            total += a[0] * l + a[1] * m + a[2] * n
            area += three
    require(total > 0 and area > 0, "Empty or inverted mesh")
    require(flat == 0 and bad == 0, f"{flat} collapsed triangles and {bad} reversed normals")
    return points, {
        "vertices": len(points),
        "triangles": faces,
        "zeroArea": flat,
        "reversedNormals": bad,
        "disagreementFraction": lost / area,
        "orientedVolumeMM3": total * 1e9 / 6,
    }


def verify(base):
    step = read_json(base / "step-checks.json")
    meshlog = read_json(base / "glb-checks.json")
    model = base / (NAME + ".glb")
    require(digest(model) == meshlog["sha256"], "Changed GLB")
    require(meshlog["step"] == step["sha256"] == digest(base / (NAME + ".step")), "Changed STEP")
    doc, binary = parse(model.read_bytes())
    assessment = doc["asset"]["extras"]["assessment"]
    require(assessment["accuracy"] == "Estimated" and assessment["confidence"] == "Low", "Rating lost")
    require("2002 Camaro" in assessment["scope"] and "fit" in assessment["limits"], "Missing scope")
    require(doc["scenes"][0]["nodes"] == list(range(step["instances"])), "Unexpected scene tree")
    require({n["name"] for n in doc["nodes"]} == set(step["parts"]), "Wrong set of parts")
    pieces = {}
    for mesh in doc["meshes"]:
        name = mesh["name"]
        p, stats = evaluate(doc, binary, mesh)
        original = meshlog["masters"][name]
        require(
            stats["vertices"] == original["nodes"] and stats["triangles"] == original["triangles"],
            f"Changed tessellation {name}",
        )
        pieces[name] = (p, stats)
        print(name, stats, flush=True)
    require(len(pieces) == step["masters"], "Wrong master count")
    report = {}
    for node in doc["nodes"]:
        key = node["name"]
        target = step["parts"][key]
        name = doc["meshes"][node["mesh"]]["name"]
        require(target["master"] == name and node["extras"]["id"] == key, "Wrong model reference")
        require(
            node["extras"]["status"] == "estimated" and node["extras"]["group"] == target["group"],
            "Lost part metadata",
        )
        pose_delta = placement_error(node["matrix"], target["matrix"])
        points, stats = pieces[name]
        world = [ptx(node["matrix"], p) for p in points]
        bounds = [f(axis) for f in (min, max) for axis in zip(*world)]
        expected = target["native"]
        delta = max(abs(u - v) for u, v in zip(bounds, expected["boundsMM"], strict=True))
        size = abs(stats["orientedVolumeMM3"] / expected["volumeMM3"] - 1)
        # Independent targets for this faceting recipe, not service tolerances.
        require(delta <= 0.10, f"{key} mesh bounds differ by {delta:g} mm")
        require(size <= 0.002, f"{key} mesh volume differs by {size:.4%}")
        print(key, "bounds mm", round(delta, 5), "volume %", round(size * 100, 4))
        report[key] = {"maxBoundsErrorMM": delta, "relativeVolumeError": size, "placementErrorMM": pose_delta}
    return {
        "sha256": meshlog["sha256"],
        "assessment": assessment,
        "designs": {k: v for k, (p, v) in pieces.items()},
        "parts": report,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    summary = verify(args.folder)
    write_json(args.folder / "glb-readback.json", summary)
