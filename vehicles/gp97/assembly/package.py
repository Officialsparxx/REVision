"""Join independently verified sections. No resampling or repacking of the earlier review."""

import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path
from shutil import copyfileobj

from tools import grand_prix_systems as index
from tools.grand_prix import table_digest, verify_table
from tools.native_geometry import native_summary, row_bytes

from ..review.source_check import require
from . import codec, outlets, power, seal_stage, stage
from .source import PARENT, digest, original, report


def checked(group, folder):
    item = json.loads((folder / "index.json").read_bytes())
    require(
        item["group"] == group and item["signature"] == stage.signature(group), f"Check source of {group}"
    )
    require(item["parent"] == PARENT and len(item["entries"]) == len(item["rows"]), group)
    if "reveal" in item:
        require(
            group == "body" and item["reveal"]["correction"]["recipe"] == seal_stage.recipe(),
            "Recheck the window returns",
        )
    if "outlets" in item:
        require(
            group == "body" and digest(Path(outlets.__file__)) == item["outlets"]["source"],
            "Recheck the outlet partition",
        )
    if group in stage.MASTER:
        require(item["translationMM"] == list(power.TRANSLATION), "Recheck shared installation")
    for name in ("geometry.bin", "normals.bin"):
        require(item["hashes"][name] == digest(folder / name), f"{group} payload {name}")
    require((folder / "geometry.bin").stat().st_size == sum(row_bytes(r) for r in item["entries"]), group)
    expected = 24 * sum(r["n"] for r in item["entries"]) if group == "body" else 0
    require((folder / "normals.bin").stat().st_size == expected, f"{group} authored normals")
    return item


def verify(folder):
    """Read back from compressed files in order and compare against the author-side arrays."""
    table = json.loads((folder / "gp97.json").read_bytes())
    verify_table(table)
    proof = json.loads((folder / "proof.json").read_bytes())
    require(table["tableSha256"] == proof["tableSha256"], "Assembly table")
    require(digest(folder / "gp97.gz") == table["geometrySha256"], "Geometry")
    require(digest(folder / "gp97Normals.gz") == table["normalSha256"], "Normals")
    study = table["assembly"]
    placement = study["series"]["translationMM"]
    bounds = {}
    recovered = {}
    with gzip.open(folder / "gp97.gz", "rb") as g, gzip.open(folder / "gp97Normals.gz", "rb") as n:
        for i, (entry, check) in enumerate(zip(table["entries"], proof["rows"], strict=True)):
            row = codec.decode(g, n if i < study["authoredRows"] else None, entry)
            require(codec.hashes(row) == check["digests"], f"Decoded values differ at {i}")
            if "reveal" in proof:
                seal_stage.verify_installed(i, row, proof["reveal"])
            if i in (outlets.TIP, outlets.BACK):
                recovered[i] = row
            box = codec.bounds(row, placement)
            require(box == check["bounds"], f"Decoded bounds differ at {i}")
            codec.extend(bounds, row.part, box)
        require(g.tell() == table["bytes"] and not g.read(1), "Unexpected model length")
        require(n.tell() == table["normalBytes"] and not n.read(1), "Unexpected normals length")
    outlets.restore(recovered, proof["outlets"]["original"])
    require(bounds == table["partBounds"], "Assembled measurements")
    print("All rows match", table["nativeSurfaces"], table["tableSha256"])


def sources(base, groups):
    """Reject a revision that changes the parent topology or any display alternative."""
    table = original(base)
    body = groups["body"]
    require(body["entries"][: index.EXTERIOR_ROWS] == outlets.layout(table["entries"]), "Exterior indices")
    require(
        body["outlets"]["original"] == outlets.original_hashes(base, body["shape"]),
        "Reproduce the aligned exhaust and backing",
    )
    if "reveal" in body:
        seal_stage.reproduce(base, body)
    require(body["shape"] == groups["trim"]["shape"], "Door or headliner revision does not match the body")
    for key, bundle in groups.items():
        # The donor uses REVision's existing first-diagonal display
        # convention. These defects are present in the frozen engine, not
        # an allowance on the new GTP panels. Do not change that master.
        if key == "power":
            require(
                bundle["hashes"]["geometry.bin"]
                == "5d9189636520c3a36e8e28f498df13369da7c4e6dba7750f918e87461c0e002e",
                "Changed shared engine batch. Review its native surfaces",
            )
            require(
                bundle["checks"] == dict(flat=73, reversedQuad=513, collapsedInGLB=73),
                "Unexpected shared engine face checks",
            )
        else:
            require(not any(bundle["checks"].values()), f"Review the {key} native surfaces")
    return table


def combine(base, paths, dest):
    groups = {key: checked(key, paths[key]) for key in stage.GROUPS}
    first = groups["body"]
    table = sources(base, groups)
    parts, palette, boxes, entries, proof, revisions = {}, {}, {}, [], [], {}
    for key, batch in groups.items():
        for name, record in batch["parts"].items():
            require(name not in parts, name)
            parts[name] = record
        for tag, finish in batch["palette"].items():
            require(tag not in palette or palette[tag] == finish, f"Conflicting finish for {tag}")
            palette[tag] = finish
        for row, check in zip(batch["entries"], batch["rows"], strict=True):
            entries.append(row)
            codec.extend(boxes, codec.key(row), check["bounds"])
            proof.append(check)
        revisions[key] = digest(paths[key] / "index.json")
    require(all(row["mat"] in palette for row in entries), "Missing assembly finish")
    manifest = dict(
        schema=1,
        parent=PARENT,
        layers=index.LAYERS,
        parts=parts,
        alignment=index.ALIGNMENT,
        authoredRows=index.AUTHORED_ROWS,
        series=dict(sha256=power.NATIVE, tableSha256=power.TABLE, translationMM=list(power.TRANSLATION)),
    )
    index.layer_catalog(manifest)
    dest.mkdir(parents=True, exist_ok=False)
    sizes = {}
    for output, source, size, checksum in (
        ("gp97.gz", "geometry.bin", "bytes", "geometrySha256"),
        ("gp97Normals.gz", "normals.bin", "normalBytes", "normalSha256"),
    ):
        out = dest / output
        with (
            out.open("xb") as raw,
            gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=6, mtime=0) as f,
        ):
            for key in groups:
                with (paths[key] / source).open("rb") as s:
                    copyfileobj(s, f, length=1024 * 1024)
            sizes[size] = f.tell()
        sizes[checksum] = digest(out)

    revision = sha256(json.dumps(revisions, sort_keys=True).encode()).hexdigest()
    table.update(
        schema=2,
        packId=index.PACK_ID,
        status=index.STATUS,
        revision=revision,
        assembly=manifest,
        inspection=first["inspection"],
        diagram=first["diagram"],
        entries=entries,
        partBounds=boxes,
        nativeSurfaces=native_summary(entries),
        palette=palette,
        **sizes,
    )
    table["tableSha256"] = table_digest(table)
    verify_table(table)
    report(dest / "gp97.json", table)
    report(
        dest / "proof.json",
        dict(
            rows=proof,
            tableSha256=table["tableSha256"],
            revision=revision,
            sources=revisions,
            parent=PARENT,
            shape=first["shape"],
            survey=first["survey"],
            alignment=first["align"],
            hubs=first["hubs"],
            shafts=groups["shafts"]["shafts"],
            bodyRows=first["bodyRows"],
            outlets=first["outlets"],
            **({"reveal": first["reveal"]} if "reveal" in first else {}),
        ),
    )
    verify(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("inputs", type=Path, help="JSON object mapping stage names to local directories")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    folders = json.loads(args.inputs.read_bytes())
    require(set(folders) == set(stage.GROUPS), "Select one reviewed folder per stage")
    combine(args.original, {k: args.inputs.parent / v for k, v in folders.items()}, args.destination)
