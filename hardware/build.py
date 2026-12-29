"""Generate STEP and app previews from one catalog, then read every STEP back."""

import argparse
import csv
import gzip
import hashlib
import json
import re
import struct
from datetime import UTC, datetime
from pathlib import Path

from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from parts import CATALOG, parts
from solid import BUILD
from verify import elements, one_solid, require, verify_export


def write_step(body, path, *, personal=False):
    w = STEPControl_Writer()
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    require(w.Transfer(one_solid(body), STEPControl_AsIs) == IFSelect_RetDone, "Transfer failed")
    require(w.Write(str(path)) == IFSelect_RetDone, "Write failed")
    # Avoid leaking paths or user names. The date records the catalog edition.
    raw = path.read_bytes()
    header = raw.partition(b"DATA;")[0]
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if personal else "2026-12-28T00:00:00"
    author = "Local design" if personal else "Chassis Atlas"
    new, replaced = re.subn(
        rb"FILE_NAME\(.*?\);",
        (
            f"FILE_NAME('{path.name}', '{stamp}',('{author}'),('{author}'),'OCCT','Chassis Atlas CAD','');"
        ).encode("ascii"),
        header,
        flags=re.S,
    )
    require(replaced == 1, "Unexpected STEP header")
    path.write_bytes(new + raw[len(header) :])


def view_mesh(body, stream):
    # Reuse the imported B-rep, never a separate display-only design.
    mesh = BRepMesh_IncrementalMesh(body, 0.026, False, 0.14, False)
    require(mesh.IsDone(), "Preview tessellation failed")
    offset = stream.tell()
    pts = bytearray()
    idx = bytearray()
    total = 0
    for t in elements(body, TopAbs_FACE):
        face = TopoDS.Face_s(t)
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        require(tri is not None, "Face absent from preview")
        trans = loc.Transformation()
        for i in range(1, tri.NbNodes() + 1):
            node = tri.Node(i).Transformed(trans)
            pts.extend(struct.pack("<3f", *node.Coord()))
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(i).Get()
            if face.Orientation() == TopAbs_REVERSED:
                b, c = c, b
            idx.extend(struct.pack("<3I", a + total - 1, b + total - 1, c + total - 1))
        total += tri.NbNodes()
    require(0 < total and len(idx) > 0, "Empty preview")
    stream.write(pts)
    stream.write(idx)
    return dict(offset=offset, vertices=total, triangles=len(idx) // 12)


def build(folder):
    data = json.loads(CATALOG.read_text(encoding="utf8"))
    output = folder / "STEP"
    output.mkdir(exist_ok=True, parents=True)
    rows = list(parts(data))
    require(len({r["id"] for r in rows}) == len(rows), "Duplicate part")
    tests = {}
    with (
        (folder / "hardware.bin.gz").open("wb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as out,
    ):
        for r in rows:
            key = r["id"]
            require(re.fullmatch("[a-zA-Z0-9-]+", key), "Unsafe part ID")
            require(all(x in data["sources"] for x in r["sources"]), "Unknown source")
            for k, (lo, hi) in r["limits"].items():
                require(lo <= r[k] <= hi, "Design value outside stated limits")
            dst = output / (key + ".step")
            part = BUILD[r["kind"]](r)
            write_step(part, dst)
            exported, tests[key] = verify_export(part, dst, r)
            r.update(
                mesh=view_mesh(exported, out),
                file="STEP/" + dst.name,
                sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),
            )
        length = out.tell()
    catalog = dict(
        units="mm",
        revision=data["version"],
        bytes=length,
        parts=rows,
        notes=data["notes"],
        sources=data["sources"],
    )
    for name, value in [("parts.json", catalog), ("CAD-checks.json", tests)]:
        (folder / name).write_text(
            json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8"
        )
    cols = [
        "id",
        "status",
        "family",
        "kind",
        "thread",
        "diameter",
        "pitch",
        "length",
        "flats",
        "head",
        "height",
        "bore",
        "outside",
        "headDiameter",
        "knurl",
        "seatIncluded",
        "reference",
        "limitations",
        "file",
        "sha256",
    ]
    with (folder / "parts.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(
        "STEP round trips",
        len(tests),
        "max absolute dimensional deviation in mm",
        max(v["maxErrorMm"] for v in tests.values()),
    )
    print("Preview bytes", length)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination.resolve())
