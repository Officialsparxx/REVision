"""Package an offline browser viewer from the released stock ZIP and pinned front cradle."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from build_app import ROOT, SERIES_PAIR, check_community_model, deliver, edition_fleet, generate, model_pin, reviewed_cut
from package import archive
from release import embedded


def inspect(raw, pin, *, cut_review=None):
    token = b'<script type="application/json" id="content">'
    if raw.count(token) != 1 or raw.count(b"connect-src 'none'") != 1:
        raise ValueError("Missing offline content policy or manifest")
    info = json.loads(raw.split(token, 1)[1].split(b"</script>", 1)[0])
    expected = {"stock", "series", "chassis"}
    if cut_review is not None:
        table, blob = reviewed_cut(*cut_review)
        if info["geometry"].get("cut") != table or embedded(raw, "cut") != blob:
            raise ValueError("Cut contents changed in the offline viewer")
        expected.add("cut")
    if (set(info["geometry"]) != expected or info["hasArchive"]
            or "desktopModel" in info or info["fleet"] != edition_fleet(False, True)):
        raise ValueError("Unexpected stock viewer inputs")
    order = ("zip-stock", "stock", "zip-series", "series", "zip-end")
    allowed = {"hardware", "chassis", *order, *("step-" + row["id"] for row in info["hardware"]["parts"])}
    if cut_review is not None:
        allowed.add("cut")
    resources = re.findall(rb'id="data-([a-zA-Z0-9_.-]+)"', raw)
    if (len(resources) != len(allowed) or {name.decode("ascii") for name in resources} != allowed
            or raw.count(b'type="application/octet-stream"') != len(allowed)):
        raise ValueError("Unlisted offline resource")
    if info["modelDownloads"][SERIES_PAIR] != {k: v for k, v in pin.items() if k != "url"}:
        raise ValueError("Embedded model descriptor mismatch")
    digest = hashlib.sha256()
    for name in order:
        digest.update(embedded(raw, name))
    if digest.hexdigest() != pin["sha256"]:
        raise ValueError("Embedded stock package mismatch")
    cradle = embedded(raw, "chassis")
    meta = info["geometry"]["chassis"]
    check_community_model("chassis", meta, cradle)
    return {
        "models/chassis.json": json.dumps(meta, separators=(",", ":")).encode("utf8"),
        "models/chassis.gz": cradle,
        "Software credits.txt": info["license"].encode("utf8"),
    }


def build(assets, output, modules, stock, cradle):
    output.mkdir(parents=True, exist_ok=False)
    page = output / "REVision-Stock.html"
    raw, index = generate(assets, None, modules, offline_stock=(stock, cradle))
    files = inspect(raw, model_pin())
    deliver(page, raw, index)
    files[page.name] = page
    for name in ("CREDITS.md", "LICENSE", "NOTICE"):
        files[name] = ROOT / name
    files["START HERE.txt"] = (
        "REVision  /  Stock preview\n\n"
        "Extract this ZIP and open REVision-Stock.html in a current browser with WebGL 2.\n"
        "The car is already included. No installation or internet connection is required.\n"
        "Garage has the 1997 Buick Riviera with both trims and the provisional front cradle of the\n"
        "1997 Pontiac Grand Prix GTP. The cradle is a separate study. It does not include a car body.\n"
        "The original-resolution Riviera can require substantial graphics memory.\n"
        "Select Accuracy below the model name to review its confidence, checks and limits.\n"
        "Garage > Model library > Downloads lists the included models.\n"
        "Choose Download full sized version on the Riviera to save the exact ZIP for REVision on Windows.\n"
        "For a mesh of the visible layers, choose Body study and Use in Blender.\n"
        "Save your work separately. Geometry is for study and does not establish physical fit.\n"
        "The models folder supplies the cradle inputs for rebuilding the offline edition.\n"
        "Source and documentation at https://github.com/Officialsparxx/REVision\n"
    ).encode("utf8")
    archive(output / "REVision-Stock-Offline.zip", files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="Folder with checked hardware/ inputs")
    parser.add_argument("output", type=Path, help="New folder for the staged viewer and ZIP")
    parser.add_argument("stock", type=Path, help="The published Riviera-1997-Full.zip")
    parser.add_argument("cradle", type=Path, help="Folder containing chassis.json and chassis.gz")
    parser.add_argument("--modules", type=Path, default=ROOT / "node_modules")
    args = parser.parse_args()
    build(args.assets, args.output, args.modules, args.stock, args.cradle)
