"""Publish a local, offline section inspector from three matched readbacks.

Only the active plane needs to be in memory. The linked native ZIP and GLB are
the files verified through the real viewer, never inputs to the line display.
"""

import argparse
import base64
import gzip
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from tools.grand_prix import verify_table

from ..review.source_check import require
from .readings import examples
from .source import digest


def loads(path):
    return json.loads(path.read_bytes())


def encode(data):
    # Never let a part label close the surrounding script.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )


def publish(home, checks, table, audit, output):
    parts = audit["extents"]["parts"] + audit["alternatives"]
    catalog = {p["key"]: p for p in parts}
    require(len(catalog) == len(parts) and set(catalog) == set(table["partBounds"]), "Incomplete study")
    for part in parts:
        require(part["min"] + part["max"] == table["partBounds"][part["key"]], "Mismatched measurements")
    study = table["assembly"]
    for key, part in study["parts"].items():
        require(part["note"] == catalog[key]["status"], f"Check {key}")
    chart = checks["sections"]
    readings = examples(table, chart)
    files = {}
    for i, cut in enumerate(chart):
        data = cut.pop("data")
        payload = gzip.decompress(base64.b64decode(data, validate=True))
        require(sha256(payload).hexdigest() == cut["digest"], "Stale plane")
        files[f"{i}.js"] = f"window.readPlane({i},{encode(data)});\n"
        cut["title"] = catalog.get(cut["title"], {}).get("name", cut["title"])

    view = dict(
        revision=audit["revision"],
        tableSha256=table["tableSha256"],
        parts=parts,
        visible=len(audit["extents"]["parts"]),
        extents=audit["extents"]["span"],
        examples=readings,
        layers=list(dict.fromkeys(p["layer"] for p in parts)),
        rows=[[r["mat"], r["corners"]] for r in table["entries"]],
        drawing=table["diagram"],
        camera=table["camera"],
        cuts=chart,
        alignment=study["alignment"],
        profile=audit["photo"]["profile"],
        native=table["nativeSurfaces"],
        sectionsChecked=sum(c["count"] for c in chart),
    )
    root = home / "Sections"
    root.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        (root / name).write_text(data, encoding="ascii", newline="\n")
    code = Path(__file__).parent
    page = (code / "workbook.html").read_text("utf8")
    for key, value in [
        ("STYLE", (code / "workbook.css").read_text("utf8")),
        ("MANIFEST", encode(view)),
        ("SCRIPT", (code / "workbook.mjs").read_text("utf8")),
    ]:
        marker = "/* " + key + " */"
        require(page.count(marker) == 1, key)
        page = page.replace(marker, value)
    with output.open("x", encoding="utf8", newline="\n") as out:
        out.write(page)
    print(output.name, output.stat().st_size, "bytes", len(files), "plane files", digest(output))


def make(root, audit_file, chart, proof, output):
    audit = loads(audit_file)
    checks = loads(proof)
    require(digest(chart) == checks["fileSha256"], "Unverified intersections")
    chart = loads(chart)
    # Source the exact public-facing table from the locally saved ZIP, including
    # the omitted alternatives. No author file paths belong in the inspector.
    with ZipFile(root / "Grand-Prix-1997-GTP-Assembly-Native.zip") as z:
        require(z.testzip() is None, "ZIP checksum")
        table = json.loads(z.read("geometry/gp97.json"))
        verify_table(table)
        for name, field in [("gp97.gz", "geometrySha256"), ("gp97Normals.gz", "normalSha256")]:
            require(sha256(z.read("geometry/" + name)).hexdigest() == table[field], "Model content")
    require(
        all(x["tableSha256"] == table["tableSha256"] for x in (audit, audit["extents"], chart, checks)),
        "Recheck assembly revision",
    )
    require(digest(root / "1997-Grand-Prix-GTP.glb") == audit["glb"]["sha256"], "GLB mismatch")
    require((root / "REVision-Grand-Prix.html").is_file(), "Offline viewer missing")
    require(not output.exists(), "Choose a fresh destination")
    publish(output.parent, chart, table, audit, output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "audit", "chart", "proof", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    make(args.root, args.audit, args.chart, args.proof, args.output)
