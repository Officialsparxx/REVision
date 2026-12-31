"""Apply a native-resolution window return correction to a checked body.

The clear, dark-band and surrounding paint samples remain fixed. A repair
is valid only when the same recipe replays from the original native ZIP.
"""

import argparse
import json
from dataclasses import replace
from io import BytesIO
from pathlib import Path

import numpy as np

from tools.grand_prix_systems import EXTERIOR_ROWS
from tools.native_geometry import row_bytes

from ..review.source_check import require
from . import align, archive, codec, glazing, reveal, stage, stations
from .source import PARENT, digest, read, report

FIXED = ("windshield", "backlight")
NAMES = set(FIXED) | {f"glass.{part}.{side}" for side in ("L", "R") for part in ("front", "rear", "quarter")}


def recipe():
    return {p.name: digest(p) for p in (Path(reveal.__file__), Path(__file__))}


def changes(base, shape):
    source = list(read(base, NAMES))
    revised, sections = {}, {}
    for part in FIXED:
        strips, sections[part] = reveal.reprofile(source, part, shape=shape)
        revised.update(strips)
    for row in source:
        if row.parent in reveal.PANE_ROWS:
            revised[row.parent] = align.move(reveal.side_return(row), shape)[0]
    require(len(revised) == len(reveal.PANE_ROWS) + 4, "Unexpected window layout")
    info = {}
    for row in source:
        i = row.parent
        if i not in revised:
            continue
        old = align.move(row, shape)[0]
        new = revised[i]
        require(new.part == old.part and new.material == old.material == "seal", "Only change seals")
        a, b = old.mesh, new.mesh
        require(a.p.shape == b.p.shape and a.n.shape == b.n.shape and a.t.shape == b.t.shape, "Native counts")
        require(np.array_equal(old.light, new.light), "Original shading samples")
        flips = np.flatnonzero(np.any(a.t != b.t, axis=1))
        require(np.array_equal(a.t[flips, ::-1], b.t[flips]), "Face order must be reversible")
        face = b.p[b.t]
        cross = np.cross(face[:, 1] - face[:, 0], face[:, 2] - face[:, 0])
        require(np.all((cross * b.n[b.t].sum(1)).sum(1) > 0), "Reversed glass seal face")
        info[str(i)] = dict(
            part=old.part,
            prior=codec.hashes(old),
            installed=codec.hashes(new),
            reversedFaces=flips.tolist(),
            changedPositions=int(np.any(a.p != b.p, axis=1).sum()),
            maxChangeMM=float(np.linalg.norm(a.p - b.p, axis=1).max()),
        )
    return revised, dict(recipe=recipe(), rows=info, beforeWarp=sections)


def reproduce(base, body):
    """Replay all corrected rows against the original 250 exterior batches."""
    _, expected = changes(base, align.Shape(**body["shape"]))
    record = body["reveal"]
    require(expected == record["correction"], "Check the seal repair recipe and original geometry")
    for i, row in expected["rows"].items():
        require(row["installed"] == body["rows"][int(i)]["digests"], "Installed seal row mismatch")


def check_faces(i, faces, record):
    """Apply the recorded inverse to a copy, preserving the source order."""
    info = record["correction"]["rows"].get(str(i)) if record else None
    if not info:
        return faces
    indices = info["reversedFaces"]
    require(indices == sorted(set(indices)) and all(0 <= f < len(faces) for f in indices), "Winding log")
    restored = faces.copy()
    restored[indices] = restored[indices, ::-1]
    return restored


def verify_installed(i, row, record):
    """Check the actual decoded winding log against each pre-repair batch."""
    info = record["correction"]["rows"].get(str(i))
    if not info:
        return
    require(info["part"] == row.part and row.material == "seal", "Unrelated seal row")
    require(codec.hashes(row) == info["installed"], "Unexpected seal revision")
    inverse = replace(row, mesh=replace(row.mesh, t=check_faces(i, row.mesh.t, record)))
    hashes = codec.hashes(inverse)
    for k in ("faces", "light"):
        require(hashes[k] == info["prior"][k], "Inconsistent seal winding or shading record")


def update_surveys(idx, rows, review):
    old = json.loads((review / "Inspection.json").read_bytes())
    require(old["extents"]["tableSha256"] == PARENT, "Wrong camera record")
    idx.update(stage.measure_rows(rows))
    # The common shape change and the wiper and mirror transforms remain
    # recorded independently. Re-evaluate the final installed surfaces.
    alignment = idx["align"]
    alignment.update(glazing.survey(rows))
    alignment.update(
        photo=align.projected(rows, old["photo"]["profile"]),
        archive=archive.check(rows),
        stations=stations.checks(rows),
    )


def prepare(review, source, target):
    from .package import checked

    old_hash = digest(source / "index.json")
    idx = checked("body", source)
    require("outlets" in idx and "reveal" not in idx, "Expected the reviewed body before seal correction")
    edits, correction = changes(review / "GTP-1997-native", align.Shape(**idx["shape"]))
    idx["reveal"] = dict(parentSection=old_hash, correction=correction)
    target.mkdir(parents=True, exist_ok=False)
    rows = []
    with (
        (source / "geometry.bin").open("rb") as g,
        (source / "normals.bin").open("rb") as n,
        (target / "geometry.bin").open("xb") as go,
        (target / "normals.bin").open("xb") as no,
    ):
        for i, entry in enumerate(idx["entries"]):
            prior = idx["rows"][i]
            geometry, normals = g.read(row_bytes(entry)), n.read(24 * entry["n"])
            if i in edits:
                row = edits[i]
                require(prior["digests"] == correction["rows"][str(i)]["prior"], "Unexpected starting seal")
                updated, geometry, normals, check = codec.encode(row, entry["section"], None, prior["labels"])
                require(updated == entry and not any(check["check"].values()), "Invalid replacement topology")
                require(check["digests"] == correction["rows"][str(i)]["installed"], "Installed correction")
                idx["rows"][i] = check
            go.write(geometry)
            no.write(normals)
            surface = codec.decode(BytesIO(geometry), BytesIO(normals), entry)
            require(codec.hashes(surface) == idx["rows"][i]["digests"], f"Body readback at {i}")
            if i < EXTERIOR_ROWS:
                rows.append(replace(surface, parent=i))
        require(not g.read(1) and not n.read(1), "Trailing body bytes")
    for name, checksum in idx["hashes"].items():
        require(digest(source / name) == checksum, "Source changed during repair")
        idx["hashes"][name] = digest(target / name)
    update_surveys(idx, rows, review)
    require(recipe() == correction["recipe"] and digest(source / "index.json") == old_hash, "Source changed")
    report(target / "index.json", idx)
    print("Checked", len(idx["entries"]), "native body rows. Seal rows", sorted(edits))
    for i, part in correction["rows"].items():
        print(
            i,
            part["part"],
            part["changedPositions"],
            round(part["maxChangeMM"], 4),
            len(part["reversedFaces"]),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    prepare(args.review, args.source, args.target)
