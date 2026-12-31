"""Build one reversible native body and cabin package and the review evidence."""

import argparse
import gzip
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools.native_geometry import encode_surface, native_summary, row_bytes

from .applications import APPLICATIONS, HERE, ROOT
from .catalog import evidence, review
from .master import build
from .measure import compare
from .photos import analyze

STEM = "Malibu-2014"
OUTER_ROWS = 938
OUTER_BYTES = "98e9730ea51b3dfc7b00f227f7acc95ddc15891c756f7cde02ad2627b896c899"
OUTER_TABLE = "e5352ef79a3e7edec017b548fde316489920902d039b9dd1ab30cad278fc47a1"


def original_exterior(entries, geometry):
    """Check both native data and ownership against the preserved Exterior 1.2."""
    canonical = json.dumps(entries[:OUTER_ROWS], sort_keys=True, separators=(",", ":")).encode()
    if sha256(canonical).hexdigest() != OUTER_TABLE or geometry.hexdigest() != OUTER_BYTES:
        raise ValueError("Exterior 1.2 changed. Review the original surfaces and part ownership.")
    return dict(
        revision="Exterior 1.2",
        rows=OUTER_ROWS,
        entriesSha256=OUTER_TABLE,
        decodedSha256=OUTER_BYTES,
        materialChange="Solar and sunroof glass opacity",
    )


def write_json(path, item):
    path.write_text(json.dumps(item, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def encode(item, points, faces):
    xyz = np.ascontiguousarray(points[:, [0, 2, 1]], dtype="<f8")
    xyz[:, 2] *= -1
    visible = np.full(len(xyz), 255, dtype=np.uint8)
    row, raw = encode_surface(xyz, faces, visible)
    row.update(
        group=f"review|{item['part']}|{item['layer']}",
        mat="review." + item["material"],
        slot=item["slot"],
        choice=item["choice"],
        shading="corner",
        pointsSha256=sha256(xyz).hexdigest(),
        polygonsSha256=sha256(faces).hexdigest(),
    )
    if "finishes" in item:
        row["finishes"] = {k: "review." + v for k, v in item["finishes"].items()}
    return row, raw


def export(dest, glb=True):
    dest.mkdir(parents=True, exist_ok=False)
    sub = dest / "Evidence"
    sub.mkdir()
    for app in APPLICATIONS:
        write_json(sub / (app.code + ".json"), evidence(app))
    rows = build()
    entries = []
    exterior = sha256()
    path = dest / (STEM + ".gz")
    with (
        path.open("xb") as f,
        gzip.GzipFile(filename="", mode="wb", fileobj=f, compresslevel=6, mtime=0) as stream,
    ):
        for item, p, faces in rows:
            row, content = encode(item, p, faces)
            entries.append(row)
            if len(entries) <= OUTER_ROWS:
                exterior.update(content)
            stream.write(content)
    table = review(entries)
    table.update(
        preservedExterior=original_exterior(entries, exterior),
        nativeSurfaces=native_summary(entries),
        bytes=sum(row_bytes(e) for e in entries),
        faces=sum(e["t"] for e in entries),
        geometrySha256=sha256(path.read_bytes()).hexdigest(),
    )
    write_json(dest / (STEM + ".json"), table)
    write_json(sub / "Photo-comparisons.json", analyze(rows))
    write_json(sub / "Side-opening.json", compare(rows))
    print(
        f"{len(entries)} native rows, {table['nativeSurfaces']['vertices']:,} vertices, {path.stat().st_size:,} compressed bytes",
        flush=True,
    )
    if glb:
        subprocess.run(["node", str(HERE / "display.mjs"), str(dest.resolve())], cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path, help="New output directory, preserving previous builds")
    parser.add_argument("--native-only", action="store_true", help="Skip GLBs")
    args = parser.parse_args()
    export(args.dest, not args.native_only)
