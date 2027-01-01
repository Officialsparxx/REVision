"""Deliver separate portable editions. The private edition requires explicit inputs."""

import argparse
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path

from build_app import (
    APP,
    COMMUNITY_MODELS,
    ROOT,
    check_community_model,
    data,
    edition_fleet,
    listed_sources,
    public_downloads,
    read,
    support_options,
)
from package import archive, hardware_files


def embedded(raw, key):
    token = b'id="data-' + key.encode("ascii") + b'">'
    return base64.b64decode(raw.split(token, 1)[1].split(b"</script>", 1)[0], validate=True)


def check_edition(page, private, community=False):
    if private and community:
        raise ValueError("Choose one edition")
    raw = page.read_bytes()
    if not raw.startswith(b"<!doctype html>"):
        raise ValueError("Not a portable app")
    geometry = set(COMMUNITY_MODELS) if private or community else set()
    if private:
        geometry.add("mod")
    extras = geometry | ({"archive", "bench"} if private else set())
    for key in ("archive", "bench", "stock", "mod", "chassis"):
        if raw.count(b'id="data-' + key.encode("ascii") + b'"') != int(key in extras):
            raise ValueError("Edition mismatch at " + key)
    if raw.count(b'id="content"') != 1:
        raise ValueError("Missing or duplicate manifest")
    opening = b'<script type="application/json" id="content">'
    info = json.loads(raw.split(opening, 1)[1].split(b"</script>", 1)[0])
    names = re.findall(rb'id="data-([a-zA-Z0-9_.-]+)"', raw)
    parts = info["hardware"]["parts"]
    expected = {"hardware"} | {"step-" + p["id"] for p in parts}
    expected.update(extras)
    if (
        len(names) != len(expected)
        or {s.decode("ascii") for s in names} != expected
        or raw.count(b'type="application/octet-stream"') != len(expected)
    ):
        raise ValueError("Unrecognized or missing embedded resources")
    files = dict(re.findall(rb'id="data-(step-[a-zA-Z0-9_.-]+)">([^<]+)</script>', raw))
    for part in parts:
        key = ("step-" + part["id"]).encode("ascii")
        if key not in files:
            raise ValueError("Missing embedded STEP")
        solid = gzip.decompress(base64.b64decode(files[key], validate=True))
        if hashlib.sha256(solid).hexdigest() != part["sha256"]:
            raise ValueError("Embedded CAD revision differs from catalog")
    if bool(info["hasArchive"]) != private or set(info["geometry"]) != geometry:
        raise ValueError("Private data gate failed")
    if community:
        for key in COMMUNITY_MODELS:
            check_community_model(key, info["geometry"][key], embedded(raw, key))
    if edition_fleet(private, community) != info["fleet"]:
        raise ValueError("Unexpected or stale vehicle data")
    if info.get("modelDownloads", {}) != public_downloads(info["fleet"]):
        raise ValueError("Unexpected or stale model downloads")
    if sum(bool(v.get("host")) for c in info["fleet"]["cars"] for v in c["variants"]) != 2 * int(private):
        raise ValueError("Unexpected study host")
    return info


def pack(hardware, output, private=False, community=False):
    stem = "REVision" if private else "REVision-Community" if community else "REVision-Core"
    page = output / (stem + ".html")
    info = check_edition(page, private, community)
    if info.get("support", []) != support_options(data(APP / "brand.json").get("support", {})):
        raise ValueError("Stale support links. Rebuild the HTML after editing app/brand.json.")
    doc = read(ROOT / "docs/start.txt")
    if private:
        extra = """This is the FULL local study. Open REVision.html.

Select the 1997 Buick Riviera Supercharged for Stock, Cut, GT Wide and the Swap Bench. Select the 1997 Pontiac Grand Prix GTP for its provisional front cradle. Use the transmission selector under Swap Bench for the original or donor case. The full edition includes a private reference index. Keep it local."""
    elif community:
        extra = """This is the COMMUNITY REVIEW build. Open REVision-Community.html.

Try Open hood and Open trunk on the stock 1997 Riviera. This local candidate also contains the provisional Grand Prix front cradle. Personal kits, the private research archive and Swap Bench are excluded. The Source folder contains the viewer, model inputs and tests. Read Source/README.md before rebuilding. See NOTICE for the code license scope. Model rights and kit publication remain under review."""
    else:
        extra = """This is the CORE edition. Open REVision-Core.html.

This edition starts with dimensions and includes optional emergency placeholders, comparisons, hardware and evidence tools. The detailed stock models are in the Community and full local builds."""
    doc = doc.replace("1. Extract", extra + "\n\n1. Extract")
    files = {
        stem + ".html": page,
        "START HERE.txt": doc.encode("utf8"),
        "Software credits.txt": info["license"].encode("utf8"),
    }
    for name in [
        "AGENTS.md",
        "CONTRIBUTING.md",
        "GOVERNANCE.md",
        "CREDITS.md",
        "LICENSE",
        "NOTICE",
        "docs/modeling.md",
        "docs/accuracy.md",
        "docs/desktop.md",
        "docs/library.md",
        "docs/model-downloads.md",
        "docs/grand-prix-viewer.md",
        "docs/native-geometry.md",
        "docs/project-decisions.md",
        "docs/riviera-cabin.md",
        "docs/riviera-driveline.md",
        "docs/community-build.md",
        "docs/series-ii.md",
        "docs/3800-combinations.md",
        "docs/fleet.md",
        "docs/side-checks.md",
        "docs/evidence.md",
        "docs/validation.md",
        "docs/parts-layout.md",
        "examples/riviera-wheel-nut.json",
        "templates/modeling-prompt.md",
        "templates/observation.md",
    ]:
        value = ROOT / name
        if name.endswith(".md"):
            value = read(value).replace("](../hardware/", "](../Hardware/").encode("utf8")
        files[name] = value
    files["Vehicle records.json"] = read(ROOT / "packs/gm-3800.json").encode("utf8")
    brakes = read(ROOT / "packs/brakes.json").encode("utf8")
    if hashlib.sha256(brakes).hexdigest() != info["brakeDigest"]:
        raise ValueError("Stale brake data")
    files["Brake references.json"] = brakes
    checks = read(ROOT / "packs/side-checks.json").encode("utf8")
    if json.loads(checks) != info["checks"]:
        raise ValueError("Stale side reference data")
    files["Side checks.json"] = checks
    profiles = {p.stem: read(p).encode("utf8") for _, p in listed_sources(profiles_only=True)}
    if {k: json.loads(p) for k, p in profiles.items()} != info["profiles"]:
        raise ValueError("Stale body profile")
    for key, path in profiles.items():
        files["Profiles/" + key + ".json"] = path
    files["Hub reference.json"] = ROOT / "packs/riviera-front-hub.json"
    if json.loads(files["Hub reference.json"].read_bytes()) != info["hub"]:
        raise ValueError("Stale hub record")
    hardware_files(files, hardware)
    if json.loads((hardware / "parts.json").read_bytes()) != info["hardware"]:
        raise ValueError("Stale embedded hardware")
    if json.loads(files["examples/riviera-wheel-nut.json"].read_bytes()) != info["example"]:
        raise ValueError("Stale evidence example")
    if any(k.endswith(".html") and k != stem + ".html" for k in files):
        raise ValueError("Unexpected extra app")
    name = "REVision-Private-Preview.zip" if private else "REVision-Contributor-Kit.zip"
    if community:
        add_review_source(files, page, info)
        name = "REVision-Community-Review.zip"
    archive(output / name, files)
    print(stem, hashlib.sha256(page.read_bytes()).hexdigest()[:12], info["brand"]["build"])


def add_review_source(files, page, info):
    # Include only named source files. Never walk the maintainer's workspace
    # or take a model from a neighbouring directory during packaging.
    for relative, source in listed_sources():
        files["Source/" + relative] = source
    raw = page.read_bytes()
    for key in COMMUNITY_MODELS:
        base = "Source/models/" + key
        blob = embedded(raw, key)
        table = info["geometry"][key]
        check_community_model(key, table, blob)
        files[base + ".gz"] = blob
        files[base + ".json"] = json.dumps(table, separators=(",", ":")).encode("utf8")
    files["Hardware/hardware.bin.gz"] = embedded(raw, "hardware")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("hardware", type=Path)
    parser.add_argument("output", type=Path)
    edition = parser.add_mutually_exclusive_group()
    edition.add_argument("--private", action="store_true")
    edition.add_argument("--community", action="store_true")
    args = parser.parse_args()
    pack(args.hardware, args.output, args.private, args.community)
