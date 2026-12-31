"""Lossless plane intersections on the installed GTP assembly for offline inspection.

One row at a time. Keep both endpoints in binary64 plus the zero-based source
row, polygon and first-diagonal triangle number. No rendering or simplification.
"""

import argparse
import base64
import gzip
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools.grand_prix import verify_table

from ..review.source_check import require
from . import codec, pose
from .source import digest, report


def split(faces):
    if faces.shape[1] == 3:
        return faces
    require(faces.shape[1] == 4, "Expected a triangle or a quadrilateral")
    return faces[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)


# L/R sections are vertical in the corresponding spindle frame. Zero
# passes through the hub and top stud. The other two distances are aft
# along the same local normal. X, Y and Z use the vehicle frame.
PLANES = {
    "X": {
        -782: "Right wheels",
        -688: "Right rail",
        -521: "Right struts",
        -378: "Passenger seat",
        -362: "Accessory drive",
        -267.645: "Right output seal",
        -95: "Intake",
        0: "Centerline",
        95: "Supercharger",
        306: "Left axle",
        379: "Driver seat",
        521: "Pedal box",
        686: "Left rail",
        784: "Left wheels",
    },
    "Y": {
        -1085.9: "Nose lettering",
        -1000: "Emblem",
        -952: "Grilles",
        -825: "Fog lights",
        -705: "Front lamps",
        -620: "Cooling pack",
        -430: "Front bank",
        -235: "Block and blower",
        -60: "Rear bank",
        0: "Front axle",
        118: "Calipers",
        310: "Cowl",
        520: "A-pillars",
        720: "Instrument panel",
        876: "Mirrors",
        1040: "Windshield header",
        1225: "Front seats",
        1630: "Center pillars",
        1880: "Rear doors",
        2120: "Roof seams",
        2400: "Quarter glass",
        2685: "Rear brakes",
        2807: "Rear axle",
        2980: "Stop lamp",
        3155: "Fuel door",
        3410: "Luggage well",
        3645: "Rear lamps",
        3751.5: "Deck lettering",
        3790: "Exhaust outlets",
        3860: "Lower valance",
    },
    "Z": {
        -165: "Low services",
        -120: "Cradle",
        -64: "Floor and rails",
        0: "Hub centers",
        112: "Cylinders",
        228: "Heads and seats",
        397: "Intake case",
        578: "Cockpit",
        711: "Beltline",
        820: "Glazing",
        957: "Roof edge",
    },
    "L": {0: "Left hub and stud", 2: "Left lower ball joint", 153: "Left outer tie rod"},
    "R": {0: "Right hub and stud", 2: "Right lower ball joint", 153: "Right outer tie rod"},
}
GROUPS = tuple(PLANES)
UNIT = np.eye(3)


def frame(code):
    x, y, z = UNIT
    if code in ("L", "R"):
        hand = 1 if code == "L" else -1
        u, w, v = pose.rotation(0, hand).T
        return pose.origin(0, hand), np.array([u * hand, w, v])
    # Column 1 is always the section normal for intersect(). The other
    # columns give the plotted horizontal and vertical coordinates.
    return np.zeros(3), np.array({"X": [y, x, z], "Y": [x, y, z], "Z": [y, z, -x]}[code])


def surfaces(source, table, proof, keys=None):
    """Recover native coordinates and indices, with the single explicit donor placement."""
    study = table["assembly"]
    with gzip.open(source / "gp97.gz", "rb") as g, gzip.open(source / "gp97Normals.gz", "rb") as n:
        for i, (entry, record) in enumerate(zip(table["entries"], proof["rows"], strict=True)):
            row = codec.decode(g, n if i < study["authoredRows"] else None, entry)
            require(codec.hashes(row) == record["digests"], f"Surface {i}")
            if keys is not None and row.part not in keys:
                continue
            p = codec.installed(row, study["series"]["translationMM"])
            t = split(row.mesh.t)
            ids = np.arange(len(t), dtype="<u4")
            if record["check"]["flat"]:
                a, b, c = p[t].transpose(1, 0, 2)
                keep = np.any(np.cross(b - a, c - a) != 0, axis=1)
                require(np.sum(~keep) == record["check"]["flat"], "Check first-diagonal halves")
                ids, t = ids[keep], t[keep]
            yield i, row.part, p, t, ids
        require(not g.read(1) and not n.read(1), "Trailing surface data")


def intersect(xyz, faces, at):
    """Use a half-open plane. Keep true crossings even if their plotted
    endpoints round to the same binary64 pair. Ignore lone touch points.
    """
    value = xyz[:, 1]
    above = value > at
    sides = above[faces]
    face_ids = np.flatnonzero(sides.any(1) & ~sides.all(1))
    t = faces[face_ids]
    # With exactly two vertices above, if the third lies on the plane
    # it is a single point. With one above we also keep an edge on it.
    point = (sides[face_ids].sum(1) == 2) & (value[t] == at).any(1)
    kept = face_ids[~point]
    u = faces[kept]
    v = u[:, [1, 2, 0]]
    mask = above[u] != above[v]
    a, b = u[mask], v[mask]
    # Start from the nearer vertex for precision. Break ties by vertex ID
    # for identical interpolation on shared edges in either winding.
    da, db = abs(value[a] - at), abs(value[b] - at)
    swap = (da > db) | ((da == db) & (a > b))
    p, q = xyz[np.where(swap, b, a)], xyz[np.where(swap, a, b)]
    alpha = (at - p[:, 1]) / (q[:, 1] - p[:, 1])
    points = p + alpha[:, None] * (q - p)
    return points[:, [0, 2]].reshape(-1, 2, 2), kept


def hits(xyz, t, station, piece_only=False):
    # Never clip the returned segments. On the aligned hub planes the
    # viewport covers the steering corner from the inboard joint outward.
    lines, face = intersect(xyz, t, station)
    if piece_only:
        u, v = lines.transpose(2, 0, 1)
        keep = (u.max(1) >= -520) & (u.min(1) <= 245) & (v.min(1) <= 615)
        return lines[keep], face[keep]
    return lines, face


RECORD = np.dtype([("edge", "<f8", (2, 2)), ("triangle", "<u4")])


def store(target, row, key, lines, ids):
    if len(lines) == 0:
        return
    data = np.empty(len(ids), dtype=RECORD)
    data["edge"] = lines
    data["triangle"] = ids
    target[key].append((row, len(ids), data.tobytes()))


def packet(code, distance, title, target):
    require(bool(target), f"No sections at {code} {distance:g}")
    traces = {}
    output = bytearray()
    for key, blocks in sorted(target.items()):
        traces[key] = []
        for row, count, blob in blocks:
            traces[key].append([row, len(output) // RECORD.itemsize, count])
            output.extend(blob)
    origin, axes = frame(code)
    return dict(
        axis=code,
        distance=distance,
        title=title,
        origin=(origin + axes[1] * distance).tolist(),
        right=axes[0].tolist(),
        up=axes[2].tolist(),
        traces=traces,
        count=len(output) // RECORD.itemsize,
        digest=sha256(output).hexdigest(),
        data=base64.b64encode(gzip.compress(output, compresslevel=5, mtime=0)).decode("ascii"),
    )


def cast(source, table, proof, layout):
    plans = {k: (frame(k), {y: defaultdict(list) for y in stations}) for k, stations in layout.items()}
    for i, key, p, t, ids in surfaces(source, table, proof):
        for code, ((origin, axes), slices) in plans.items():
            xyz = (p - origin) @ axes.T
            lo, hi = xyz[:, 1].min(), xyz[:, 1].max()
            for station, dest in slices.items():
                if lo <= station < hi:
                    lines, faces = hits(xyz, t, station, code in ("L", "R"))
                    store(dest, i, key, lines, ids[faces])
    for code, (_, slices) in plans.items():
        for station, dest in slices.items():
            yield packet(code, station, layout[code][station], dest)


def extra(source, table, proof, missing):
    """Choose real intersecting planes for any small part missed by the regular cuts."""
    best = {}
    for i, key, p, t, ids in surfaces(source, table, proof, missing):
        # A plane at the midpoint of a non-flat triangle's widest span
        # necessarily intersects that triangle, even on a disconnected part.
        a, b, c = p[t].transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        j = area.argmax()
        if key in best and area[j] <= best[key][0]:
            continue
        cloud = p[t[j]]
        axis = np.argmax(np.ptp(cloud, axis=0))
        distance = float((cloud[:, axis].min() + cloud[:, axis].max()) / 2)
        best[key] = (area[j], "XYZ"[axis], distance)
    result = defaultdict(dict)
    for key, (_, code, distance) in sorted(best.items()):
        result[code].setdefault(distance, key)
    return dict(result)


def inputs(source):
    table = json.loads((source / "gp97.json").read_bytes())
    verify_table(table)
    proof = json.loads((source / "proof.json").read_bytes())
    require(proof["tableSha256"] == table["tableSha256"], "Use the same study")
    for k, field in [("gp97.gz", "geometrySha256"), ("gp97Normals.gz", "normalSha256")]:
        require(digest(source / k) == table[field], "Unexpected study contents")
    return table, proof


def create(source, output):
    table, proof = inputs(source)
    sections = list(cast(source, table, proof, PLANES))
    required = set(table["partBounds"])

    def covered():
        return {key for cut in sections for key in cut["traces"]}

    missing = required - covered()
    print("Stations", len(sections), "Additional parts", len(missing), sorted(missing))
    if missing:
        layout = extra(source, table, proof, missing)
        sections.extend(cast(source, table, proof, layout))
    require(covered() == required, "Incomplete station set")
    # Keep old reading and section links stable. The four joint planes are
    # parallel to their own hub cuts and follow the original two hub planes.
    sections.sort(
        key=lambda x: (
            x["axis"] in ("L", "R") and x["distance"] != 0,
            GROUPS.index(x["axis"]),
            x["distance"],
        )
    )
    report(output, dict(schema=1, tableSha256=table["tableSha256"], sections=sections))
    print(
        len(sections),
        "sections;",
        sum(x["count"] for x in sections),
        "segments;",
        output.stat().st_size,
        "bytes",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    create(args.source, args.output)
