"""Check the isolated steering and lower joint change against the saved parent.

The old section can be read even after its generator changed. Require its
original signed index and stream hashes. Recheck the new section against
the active authoring sources.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from . import codec, package
from .source import PARENT, digest, report, require

PRIOR = "6fbdcec62e197b8f78379cf77aa735426dd1b334b97306248def3e9fbc910cec"
STUD = {"Joint seal", "Joint stem"}
BORE = {"Ball stud bore", "Lower ear", "Tie stud bore"}
ALLOWED = {"rack": STUD}
for side in "LR":
    ALLOWED["control." + side] = STUD
    ALLOWED["knuckle.front." + side] = BORE


def measure(prior, current, output):
    require(digest(prior / "index.json") == PRIOR, "Wrong pre-registration source")
    old = json.loads((prior / "index.json").read_bytes())
    for key in ("geometry.bin", "normals.bin"):
        require(digest(prior / key) == old["hashes"][key], "Prior stream changed")
    new = package.checked("suspension", current)
    require(old["parent"] == PARENT, "Older exterior")
    for key in ("parent", "group", "palette", "entries"):
        require(old[key] == new[key], "Changed suspension " + key)
    require(old["parts"].keys() == new["parts"].keys(), "Changed part identities")
    for key, meta in old["parts"].items():
        saved = new["parts"][key]
        if key in ALLOWED:
            saved = dict(saved, note=meta["note"])
        require(meta == saved, "Changed part placement or identity " + key)

    changed = {}
    movement = Counter()
    labels = {k: set() for k in ALLOWED}
    vertex_count = face_count = 0
    with (prior / "geometry.bin").open("rb") as first, (current / "geometry.bin").open("rb") as second:
        for i, entry in enumerate(new["entries"]):
            a, b = [codec.decode(stream, None, entry) for stream in (first, second)]
            name = a.part
            targets = (old["rows"][i], new["rows"][i])
            require(targets[0]["labels"] == targets[1]["labels"], "Relabeled surfaces")
            for v, ref in zip((a, b), targets, strict=True):
                require(codec.hashes(v) == ref["digests"], "Mismatched section bytes")
            require(np.array_equal(a.light, b.light), "Changed lighting")
            require(np.array_equal(a.mesh.t, b.mesh.t), "Changed native corners")
            vertex_count += len(a.mesh.p)
            face_count += len(a.mesh.t)
            delta = np.linalg.norm(a.mesh.p - b.mesh.p, axis=1)
            if not delta.any():
                continue
            changed[str(i)] = dict(key=name, moved=int(np.count_nonzero(delta)), maximumMM=float(delta.max()))
            j = 0
            for label, count, _ in targets[0]["labels"]:
                moves = int(np.count_nonzero(delta[j : j + count]))
                j += count
                if not moves:
                    continue
                require(label in ALLOWED.get(name, set()), f"Moved {name} / {label}")
                movement[name] += moves
                labels[name].add(label)
            require(j == len(delta), "Incomplete section")
        require(not first.read(1) and not second.read(1), "Undecoded section data")
    require(labels == ALLOWED, "Recheck actual joint scope")
    stats = dict(
        previous=PRIOR,
        suspension=digest(current / "index.json"),
        rows=len(new["entries"]),
        vertices=vertex_count,
        polygons=face_count,
        movedByPart=dict(movement),
        movedByRow=changed,
        moved=sum(movement.values()),
        maximumMM=max(row["maximumMM"] for row in changed.values()),
        sameFaceIndices=True,
        sameVisibilityBytes=True,
    )
    report(output, stats)
    print({k: v for k, v in stats.items() if k not in {"previous", "suspension", "movedByRow"}})
    print(len(changed), "changed rows")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("prior", "current", "output"):
        cli.add_argument(arg, type=Path)
    measure(**vars(cli.parse_args()))
