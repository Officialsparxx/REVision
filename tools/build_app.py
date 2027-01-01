"""Assemble an offline release from named, reviewed inputs."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import os
import re
import subprocess
import tempfile
import zipfile
from hashlib import sha256
from html import escape
from pathlib import Path

from grand_prix import read_grand_prix, select_variant
from model_downloads import release_downloads, stock_download
from native_geometry import native_summary, row_bytes
from package import hardware_files

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"


def read(path):
    return path.read_text(encoding="utf8")


def data(path):
    return json.loads(read(path))


def gzip_bytes(raw):
    return gzip.compress(raw, compresslevel=7, mtime=0)


def compile_script(modules):
    modules = modules.resolve()
    for module, version in [("three", "0.188.0"), ("esbuild", "0.28.2")]:
        if data(modules / module / "package.json")["version"] != version:
            raise ValueError("Unexpected " + module + " version")
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "viewer.js"
        subprocess.run(
            ["node", str(ROOT / "tools" / "bundle.cjs"), str(dest)],
            cwd=ROOT,
            env={**os.environ, "NODE_PATH": str(modules)},
            check=True,
        )
        subprocess.run(["node", "--check", str(dest)], check=True)
        script = read(dest)
        if "</script" in script.lower():
            raise ValueError("Unsafe raw inline script terminator")
        return script


COMMUNITY_MODELS = ("stock", "chassis")


def listed_sources(root=ROOT, *, profiles_only=False):
    """Use the same explicit profile list for the viewer and every ZIP."""
    for name in read(root / "tools/community-files.txt").splitlines():
        if profiles_only and not re.fullmatch(r"packs/profiles/[a-zA-Z0-9_-]+\.json", name):
            continue
        source = (root / name).resolve(strict=True)
        if not source.is_relative_to(root) or source != root / name or not source.is_file():
            raise ValueError("Invalid source path")
        yield name, source


def check_community_model(key, table, blob):
    """Pin both halves of the candidate. Renaming a local kit cannot include it."""
    revisions = data(ROOT / "packs/community-models.json")
    if key not in COMMUNITY_MODELS or set(revisions) != set(COMMUNITY_MODELS):
        raise ValueError("Unexpected Community model")
    revision = revisions[key]
    encoded = json.dumps(table, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf8")
    if (
        sha256(blob).hexdigest() != revision["dataSha256"]
        or sha256(encoded).hexdigest() != revision["metadataSha256"]
    ):
        raise ValueError(f"Community model revision mismatch at {key}. Review both inputs before updating.")


SERIES_PAIR = "riviera-1997-series-ii-r1"


def check_series_pair(stock, engine, stock_table, assets):
    """Check the exact car, its coordinate system and both payloads before embedding."""
    if (
        stock.get("packId") != SERIES_PAIR
        or stock.get("requires") != ["series"]
        or engine.get("schema") != 1
        or engine.get("packId") != SERIES_PAIR
        or engine.get("referenceFrame") != "riviera-1997-xyz-mm"
        or engine.get("stockTableSha256") != sha256(stock_table).hexdigest()
        or engine.get("stockSha256") != sha256(assets["stock"]).hexdigest()
        or engine.get("geometrySha256") != sha256(assets["series"]).hexdigest()
    ):
        raise ValueError("Mismatched Riviera body and Series II geometry. Restore the matched pair.")
    if any(e["group"].split("|")[2] in {"engine", "cover"} for e in stock["entries"]):
        raise ValueError("The body already contains an engine")
    groups = {e["group"] for e in engine["entries"]}
    components = engine["components"]
    if not components or groups != {
        f"s2.{part['engine']}|{part['use']}|{name}" for name, part in components.items()
    }:
        raise ValueError("Series II component index does not match geometry")


def check_engine_study(meta, tables, assets):
    """Bind a local comparison to both files of the exact engine it references."""
    base, study = meta["series"], meta["study"]
    if (
        study.get("schema") != 1
        or study.get("packId") != "3800-combinations-r1"
        or study.get("referenceFrame") != base["referenceFrame"]
        or study.get("basePack") != base["packId"]
        or study.get("seriesSha256") != base["geometrySha256"]
        or study.get("seriesTableSha256") != sha256(tables["series"]).hexdigest()
        or study.get("geometrySha256") != sha256(assets["study"]).hexdigest()
    ):
        raise ValueError("Mismatched 3800 study. Restore the selected engine and comparison files.")
    for name in ("components", "sources", "palette"):
        records = study.get(name)
        if not isinstance(records, dict) or not records or any(
            records.keys() & model.get(name, {}).keys() for key, model in meta.items() if key != "study"
        ):
            raise ValueError("Missing or conflicting 3800 study " + name)
    sources = study["sources"].keys() | base.get("sources", {}).keys()
    for key, part in study["components"].items():
        if (
            not key.isascii() or not key.isalnum() or not key[0].isalpha()
            or not isinstance(part, dict)
            or part.get("engine") != "study" or part.get("use") != "engine"
            or part.get("layer") != "engine" or part.get("scope") != "concept"
            or not isinstance(part.get("refs"), list) or not part["refs"]
            or not all(isinstance(k, str) and k in sources for k in part["refs"])
        ):
            raise ValueError("Invalid 3800 comparison part " + key)
    if {e["group"] for e in study["entries"]} != {
        f"s2.study|engine|{key}" for key in study["components"]
    }:
        raise ValueError("3800 component index does not match geometry")


def read_geometry(folder, community=False, engine_study=None):
    meta = {}
    assets = {}
    tables = {}
    # A private body can explicitly request one known dependency. Never scan a folder
    # or use filenames from the pack. Community remains pinned to two approved pairs.
    tables["stock"] = (folder / "stock.json").read_bytes()
    stock = json.loads(tables["stock"])
    paired = not community and stock.get("requires") == ["series"]
    if engine_study is not None and not paired:
        raise ValueError("3800 comparisons need a private, matched Series II assembly")
    if not paired and stock.get("packId") == SERIES_PAIR:
        raise ValueError("This Riviera body requires its matched Series II engine")
    keys = COMMUNITY_MODELS if community else ("stock", "mod", "chassis")
    for key in keys + (("series",) if paired else ()) + (("study",) if engine_study is not None else ()):
        root = engine_study if key == "study" else folder
        if key not in tables:
            tables[key] = (root / (key + ".json")).read_bytes()
        table = meta[key] = stock if key == "stock" else json.loads(tables[key])
        blob = assets[key] = (root / (key + ".gz")).read_bytes()
        if community:
            check_community_model(key, table, blob)
        if table.get("requires") and not (paired and key == "stock"):
            raise ValueError(f"Unsupported geometry dependency at {key}")
        raw = gzip.decompress(blob)
        expected = 0
        if table["bytes"] != len(raw):
            raise ValueError(key + " geometry byte count")
        for e in table["entries"]:
            if e["mat"] not in table["palette"] or len(e["group"].split("|")) != 3:
                raise ValueError(key + " bad group")
            expected += row_bytes(e)
            if (e.get("positionFrames", 1) > 1) != (key == "stock" and e["group"] == "all|01Y|other"):
                raise ValueError(key + " unexpected animated surface")
        if expected != len(raw) or sum(e["t"] for e in table["entries"]) != table["faces"]:
            raise ValueError(key + " geometry layout")
        if table.get("nativeSurfaces") != native_summary(table["entries"]):
            raise ValueError(key + " native surface counts")
    if paired:
        check_series_pair(stock, meta["series"], tables["stock"], assets)
    if engine_study is not None:
        check_engine_study(meta, tables, assets)
    return meta, assets, tables


def package_geometry(folder, community=False, engine_study=None):
    return read_geometry(folder, community, engine_study)[:2]


def package_hardware(folder):
    files = hardware_files({}, folder)
    catalog = data(folder / "parts.json")
    assets = {"hardware": (folder / "hardware.bin.gz").read_bytes()}
    expected = 0
    for row in catalog["parts"]:
        shape = row["mesh"]
        if shape["offset"] != expected:
            raise ValueError("Invalid offsets at " + row["id"])
        expected += 12 * (shape["vertices"] + shape["triangles"])
        assets["step-" + row["id"]] = gzip_bytes(files["Hardware/" + row["file"]])
    if expected != len(gzip.decompress(assets["hardware"])) or expected != catalog["bytes"]:
        raise ValueError("Mismatched hardware buffer")
    return catalog, data(folder / "CAD-checks.json"), assets


def check_private(text):
    low = text.lower()
    terms = [
        "file://",
        "data:image/jpeg",
        "data:image/png",
        "-clipboard-",
        "-remote-attachments",
        "/mnt/data/",
        "localhost:",
        "127.0.0.1:",
    ]
    # Use patterns common to all machines. Never commit personal blocklists.
    path_text = low.replace("\\", "/")
    if any(t in low for t in terms) or re.search(r"(?:\b[a-z]:/+(?!/)|/(?:users|home)/[^/]+/)", path_text):
        raise ValueError("Unexpected private or image marker in release text")
    if re.search(r'<(?:img|script|iframe)\s[^>]*\bsrc\s*=\s*["\x27]https?', low):
        raise ValueError("Remote resources are not allowed")


def support_options(settings):
    """Build public links only from the maintainer's settings, never from a project or draft."""
    fields = {"stripePaymentLink", "paypalMe", "paypalQrUrl", "cashApp", "venmo"}
    if not isinstance(settings, dict) or settings.keys() - fields:
        raise ValueError("Check the support fields in app/brand.json")
    if any(not isinstance(value, str) for value in settings.values()):
        raise ValueError("Support settings must be strings. Leave unused values empty.")

    options = []
    stripe = settings.get("stripePaymentLink", "").strip()
    if stripe:
        if not re.fullmatch(r"https://buy\.stripe\.com/[a-zA-Z0-9]+", stripe):
            raise ValueError("Use the public live https://buy.stripe.com/ link for stripePaymentLink")
        options.append(dict(label="Debit or credit card", account="Stripe Checkout", url=stripe))

    paypal_qr = settings.get("paypalQrUrl", "").strip()
    if paypal_qr:
        if settings.get("paypalMe", "").strip():
            raise ValueError("Choose one PayPal destination in app/brand.json (paypalMe or paypalQrUrl).")
        if not re.fullmatch(r"https://www\.paypal\.com/qrcodes/p2pqrc/[A-Z0-9]{13}", paypal_qr):
            raise ValueError("Use the public PayPal QR link in support.paypalQrUrl.")
        options.append(dict(label="PayPal", account="PayPal app", url=paypal_qr))

    for key, label, prefix, pattern, base in [
        ("paypalMe", "PayPal", "", r"[a-zA-Z0-9]{1,20}", "https://paypal.me/"),
        ("cashApp", "Cash App", "$", r"(?=.*[a-zA-Z])[a-zA-Z0-9]{1,20}", "https://cash.app/$"),
        ("venmo", "Venmo", "@", r"[a-zA-Z0-9_-]{5,30}", "https://venmo.com/u/"),
    ]:
        value = settings.get(key, "").strip()
        if not value:
            continue
        handle = value.removeprefix(prefix)
        if not re.fullmatch(pattern, handle):
            raise ValueError(f"Check support.{key} in app/brand.json. Use the public handle only.")
        options.append(dict(label=label, account=prefix + handle, url=base + handle))
    return options


def edition_fleet(private, community=False):
    if private and community:
        raise ValueError("Community and private models cannot be combined")
    fleet = data(ROOT / "packs/gm-3800.json")
    if not private:
        for car in fleet["cars"]:
            for variant in car["variants"]:
                if variant.pop("host", None):
                    if not community:
                        variant.pop("asset", None)
                        variant["note"] = "Core includes the record and dimensions only."
                    elif variant["asset"] == "riviera":
                        variant["note"] = "Detailed stock reconstruction. Attachment geometry is unverified."
    return fleet


def public_downloads(fleet):
    return release_downloads(data(ROOT / "packs/model-downloads.json"), fleet)


def model_pin():
    descriptor = data(ROOT / "packs/desktop-model.json")
    if (
        set(descriptor) != {"id", "label", "filename", "bytes", "sha256"}
        or descriptor.pop("id") != SERIES_PAIR
        or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*\.zip", descriptor["filename"])
        or not re.fullmatch(r"[0-9a-f]{64}", descriptor["sha256"])
        or type(descriptor["bytes"]) is not int or not 0 < descriptor["bytes"] < 2**31
        or not descriptor["label"].strip() or not descriptor["label"].isprintable()
    ):
        raise ValueError("Invalid desktop model pin")
    hosted = public_downloads(edition_fleet(False)).get(SERIES_PAIR)
    if hosted:
        if any(hosted[k] != descriptor[k] for k in ("bytes", "sha256", "label")):
            raise ValueError("Hosted and desktop model revisions differ")
        if not hosted["url"].endswith("/" + descriptor["filename"]):
            raise ValueError("Hosted and desktop model names differ")
        descriptor["url"] = hosted["url"]
    return descriptor


def reviewed_stock(path):
    """Only read the exact public stock ZIP. No other sibling model is consulted."""
    pin = model_pin()
    if path.name != pin["filename"] or path.stat().st_size != pin["bytes"]:
        raise ValueError("Unexpected stock file")
    tables, models, blobs = {}, {}, {}
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != pin["sha256"]:
            raise ValueError("The selected ZIP differs from the reviewed stock archive")
        file.seek(0)
        with zipfile.ZipFile(file) as archive:
            for name in ("stock", "series"):
                tables[name] = archive.read("geometry/" + name + ".json")
                check_private(tables[name].decode("utf8"))
                meta = models[name] = json.loads(tables[name])
                blobs[name] = archive.read("geometry/" + name + ".gz")
                if native_summary(meta["entries"]) != meta["nativeSurfaces"]:
                    raise ValueError("Wrong native surface summary")
                if sum(row_bytes(row) for row in meta["entries"]) != meta["bytes"]:
                    raise ValueError("Wrong native geometry layout")
    allowed = {"all", "frontbar", "rearbar", "originalLiner", "stock.clean", "stock.nose",
               "stock.rolling", "stock.signals", "stock.tail", "trim.cut", "trim.original"}
    if {e["group"].split("|")[0] for e in models["stock"]["entries"]} - allowed:
        raise ValueError("Unexpected kit or unsupported stock group")
    check_series_pair(models["stock"], models["series"], tables["stock"], blobs)
    result = stock_download(path, models, tables, blobs, check_private)
    if any(pin[k] != v for k, v in result.items()):
        raise ValueError("UI, package and model pin differ")
    return models, blobs, tables, result


def bind_review(fleet, table):
    """Bind each authored alternative to exactly one non-stock selection."""
    target = table["target"]
    matches = [
        (c, v) for c in fleet["cars"] for v in c["variants"]
        if all(c[k] == target[k] for k in ("year", "make", "model", "origin"))
        and all(v[k] == target[k] for k in ("trim", "engine", "transmission", "body"))
        and v.get("exterior", {}).get("bodies", {}).get(target["body"]) == target["profile"]
        and v["exterior"]["wheel"]["code"] == target["tire"]
    ]
    if (len(matches) != 1 or matches[0][1].get("asset") or matches[0][1].get("exteriorStudy")
            or table.get("requires")):
        raise ValueError("Expected one exact exterior review application without a stock model")
    report = table.get("assessment", {})
    if not all(report.get(k) for k in ("scope", "accuracy", "confidence", "basis", "limits")):
        raise ValueError("Missing exterior study accuracy and confidence assessment")
    if (table["layers"].keys() != table.get("separation", {}).keys()
            or table["layers"].keys() != table.get("layerNotes", {}).keys()):
        raise ValueError("The review layers, offsets and evidence notes must agree")
    spec = table["reference"]
    if spec["trims"] != [target["trim"]] or spec["source"] not in fleet["sources"]:
        raise ValueError("Check the visual study dimension source")
    if any(key not in fleet["sources"] for _, key in table["sources"]):
        raise ValueError("Missing exterior study reference")
    car, variant = matches[0]
    car["dimensionSets"].insert(0, spec)
    return variant


def bind_shared_review(fleet, table):
    """One body for several cars that are already in the catalog. Each application names exactly one."""
    apps = table["applications"]
    if len(apps) < 2 or table.get("target") or table.get("equipment"):
        raise ValueError("A shared exterior needs at least two applications and no target of its own")
    for app in apps:
        if (table.keys() & app.keys()) - {"vehicle"}:
            raise ValueError("An application cannot override shared study data")
    if len({id(bind_review(fleet, table | app)) for app in apps}) != len(apps):
        raise ValueError("Every application of a shared exterior needs its own catalog selection")


def bind_review_family(fleet, profiles, table, catalog):
    """An explicit local diagram and its applications cannot replace a catalog car."""
    car, profile, key = catalog["car"], catalog["profile"], catalog["id"]
    apps = table["applications"]
    if (not apps or key in profiles or not profile.get("diagramOnly") or profile.get("detailFrom")
            or profile.get("reuse") or car.get("record") or table.get("target")
            or any(all(c[k] == car[k] for k in ("year", "make", "model", "origin")) for c in fleet["cars"])):
        raise ValueError("Expected a new local exterior with an independent diagram")
    # Copy the local dimension list. A second build must see the same input.
    fleet["cars"].append(dict(car, dimensionSets=list(car["dimensionSets"])))
    profiles[key] = profile
    variants = car["variants"]
    if (len(apps) != len(variants) or len({a["code"] for a in apps}) != len(apps)
            or len({a["target"]["trim"] for a in apps}) != len(apps)):
        raise ValueError("Every exterior alternative needs a unique catalog selection")
    owners, covered = {}, set()
    for entry in table["entries"]:
        group = entry["group"]
        finishes = entry.get("finishes", {entry["choice"]: entry["mat"]})
        if (finishes.get(entry["choice"]) != entry["mat"]
                or any(v not in table["palette"] or not v.startswith("review.") for v in finishes.values())):
            raise ValueError("Check the exterior finish alternatives")
        assignment = (entry["slot"], frozenset(finishes))
        if not all(assignment) or owners.setdefault(group, assignment) != assignment:
            raise ValueError("Ambiguous ownership of an exterior component")
    for app in apps:
        if (table.keys() & app.keys()) - {"vehicle"}:
            raise ValueError("An application cannot override shared study data")
        variant = bind_review(fleet, table | app)
        exterior = variant["exterior"]
        t, choices, wheel = app["target"], app["equipment"], exterior["wheel"]
        if (variant not in variants or t["profile"] != key or variant.get("host")
                or t["face"] != wheel["face"] or t["pcd"] != wheel["pcd"]
                or choices != exterior["equipment"] or t["face"] != choices.get("wheels")):
            raise ValueError("Check exterior equipment against the local catalog")
        rows = [e for e in table["entries"] if choices.get(e["slot"]) in owners[e["group"]][1]]
        if (len(rows) != app["selectedRows"] or sum(e["t"] for e in rows) != app["selectedFaces"]
                or {e["slot"] for e in rows} != choices.keys()
                or {e["group"].split("|")[2] for e in rows} != table["layers"].keys()):
            raise ValueError("Incomplete exterior selection")
        covered.update(e["group"] for e in rows)
    if covered != owners.keys():
        raise ValueError("Unassigned exterior surfaces")


def add_exterior_review(fleet, table, payload, *, profiles=None, catalog=None):
    """Check the complete native package once, including inactive rows."""
    entries = table["entries"]
    if (not entries or table["units"] != "mm" or table["quality"] != "visual study"
            or table["axes"] != "X left, Y up, Z forward" or table["origin"] != "Midpoint of the front hubs"
            or table["nativeSurfaces"] != native_summary(entries)
            or table["faces"] != sum(e["t"] for e in entries)):
        raise ValueError("Unexpected visual study layout")
    for e in entries:
        zone, part, layer = e["group"].split("|")
        if (zone != "review" or not part or layer not in table["layers"]
                or not e["mat"].startswith("review.") or e["mat"] not in table["palette"]
                or e.get("encoding") not in ("native-f32-v1", "native-f64-v1") or e.get("positionFrames", 1) != 1):
            raise ValueError("Unexpected visual study surface")
    if (table["bytes"] != sum(row_bytes(e) for e in entries) or len(gzip.decompress(payload)) != table["bytes"]
            or sha256(payload).hexdigest() != table["geometrySha256"]):
        raise ValueError("Exterior study geometry and metadata differ")
    for key, source in table.get("extraSources", {}).items():
        if key in fleet["sources"] or len(source) != 3 or not source[1].startswith("https://"):
            raise ValueError("Duplicate or invalid local review source")
        fleet["sources"][key] = source
    if catalog is not None:
        if profiles is None or not table.get("applications"):
            raise ValueError("A review family requires explicit local catalog data")
        bind_review_family(fleet, profiles, table, catalog)
    elif "applications" in table:
        bind_shared_review(fleet, table)
    else:
        bind_review(fleet, table)


def reviewed_cut(table, blob):
    """Identify the separate visual study. The combined kit never enters this build."""
    if (sha256(table).hexdigest() != "962fc1d83fb3e101325c69491b2f0c52bc453d1c8a9a3b820a7d5de7cb9fcf2e"
            or sha256(blob).hexdigest() != "13bdf8a032dcf4579cae9a67c2d7a8fb2b0492cd0ec80625a29a44fa9d51e609"):
        raise ValueError("Expected the separate 1997 Cut geometry and matching table")
    meta = json.loads(table)
    groups = {"custom.clean|deck|lid", "custom.nose|body|frontskin", "custom.nose|body|tabs",
              "custom.signals|body|other", "custom.tail|body|marker", "custom.tail|body|outlets",
              "custom.tail|body|rearskin"}
    rows = meta["entries"]
    if (meta["basePackId"] != SERIES_PAIR or meta["packId"] != "riviera-1997-cut-r1"
            or {row["group"] for row in rows} != groups
            or {row["mat"] for row in rows} != set(meta["palette"])
            or native_summary(rows) != meta["nativeSurfaces"] or meta["nativeSurfaces"]["rows"] != len(rows)
            or sum(map(row_bytes, rows)) != meta["bytes"]):
        raise ValueError("Unexpected Cut components or native geometry")
    return meta, blob


def generate(edition, bench, modules, archive=None, community_models=None, engine_study=None, stock_zip=None,
             *, desktop=None, offline_stock=None, grand_prix=None, grand_prix_cradle=None,
             exterior_review=None, cut_review=None):
    community = community_models is not None
    if grand_prix is not None and (community or desktop is not None or offline_stock is not None):
        raise ValueError("The Grand Prix model is a local study only")
    if grand_prix_cradle is not None and (grand_prix is None or bench):
        raise ValueError("Use the separate cradle input only with a standalone Grand Prix study")
    if exterior_review is not None and (
        desktop is not None or bench or archive or community or engine_study or stock_zip or grand_prix is not None
    ):
        raise ValueError("An exterior review needs a local Core or stock review build")
    if cut_review is not None and (offline_stock is None or exterior_review is not None):
        raise ValueError("Cut review requires only the verified offline stock inputs")
    if offline_stock is not None and (desktop is not None or bench or archive or community or engine_study or stock_zip):
        raise ValueError("The offline stock viewer requires only its two public inputs")
    if desktop is not None and (bench or archive or community or engine_study or stock_zip):
        raise ValueError("The desktop viewer starts from Core only")
    if stock_zip is not None and (community or not bench):
        raise ValueError("A local model download requires a private build")
    if engine_study is not None and (community or not bench):
        raise ValueError("Optional engine comparisons require a private build")
    if archive and not bench:
        raise ValueError("The research archive needs a private build")
    prompt = "\n".join(
        t[1:].lstrip() for t in read(ROOT / "templates/modeling-prompt.md").splitlines() if t.startswith(">")
    )
    gear, cad, assets = package_hardware(edition / "hardware")
    brand = data(APP / "brand.json")
    support = support_options(brand.pop("support", {}))
    fleet = edition_fleet(bool(bench), community or offline_stock is not None)
    downloads = public_downloads(fleet)
    profiles = {p.stem: data(p) for _, p in listed_sources(profiles_only=True)}
    if offline_stock is not None:
        path, cradle = offline_stock
        bodies, more, _, downloads[SERIES_PAIR] = reviewed_stock(path)
        bodies["chassis"] = data(cradle / "chassis.json")
        more["chassis"] = (cradle / "chassis.gz").read_bytes()
        check_community_model("chassis", bodies["chassis"], more["chassis"])
        if cut_review is not None:
            bodies["cut"], more["cut"] = reviewed_cut(*cut_review)
        assets.update(more)
    elif community:
        bodies, more = package_geometry(community_models, community=True)
        assets.update(more)
    elif bench:
        bodies, more, tables = read_geometry(edition / "geometry", engine_study=engine_study)
        if stock_zip is not None:
            downloads[SERIES_PAIR] = stock_download(stock_zip, bodies, tables, more, check_private)
        assets.update(more)
        source = bench.read_bytes()
        if b'<html lang="en" data-edition="portable">' not in source or b"dataset.launch" not in source:
            raise ValueError("Incompatible 3800 module")
        check_private(source.decode("utf8"))
        assets["bench"] = gzip_bytes(source)
    else:
        bodies = {}
    if grand_prix is not None:
        variant = select_variant(fleet)
        bodies["gp97"], more, package = read_grand_prix(grand_prix, check_private)
        assets.update(more)
        variant["exteriorStudy"] = bodies["gp97"]["packId"]
        key = variant["exteriorStudy"]
        assignments = variant.setdefault("modelDownloads", {})
        if key in downloads or "Sedan" in assignments:
            raise ValueError("Review the existing Grand Prix download assignment before using the local study")
        downloads[key] = package
        assignments["Sedan"] = key
        if grand_prix_cradle is not None:
            bodies["chassis"] = data(grand_prix_cradle / "chassis.json")
            assets["chassis"] = (grand_prix_cradle / "chassis.gz").read_bytes()
            check_community_model("chassis", bodies["chassis"], assets["chassis"])
            variant["asset"] = "w97"
        if not bench:
            study = bodies["gp97"]["status"].lower()
            variant["note"] = f"B4S package on a GT. The {study} covers only the US sedan."
            if "chassis" in bodies:
                variant["note"] += " The provisional cradle is displayed separately. Clearance remains unresolved."
    if exterior_review is not None:
        table, assets["review"] = exterior_review
        bodies["review"] = dict(table)
        catalog = bodies["review"].pop("localCatalog", None)
        add_exterior_review(fleet, bodies["review"], assets["review"], profiles=profiles, catalog=catalog)
    if archive:
        registry = read(archive)
        check_private(registry)
        if not isinstance(json.loads(registry), list):
            raise ValueError("Invalid archive")
        assets["archive"] = gzip_bytes(registry.encode("utf8"))
    info = dict(
        brand=brand,
        support=support,
        hasArchive=bool(archive),
        hardware=gear,
        cad=cad,
        fleet=fleet,
        modelDownloads=downloads,
        profiles=profiles,
        checks=data(ROOT / "packs/side-checks.json"),
        brakeDigest=sha256((ROOT / "packs/brakes.json").read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        geometry=bodies,
        hub=data(ROOT / "packs/riviera-front-hub.json"),
        prompt=prompt,
        guide=read(ROOT / "docs/modeling.md"),
        example=data(ROOT / "examples/riviera-wheel-nut.json"),
        license="\n\n".join([
            read(ROOT / "NOTICE"),
            "Three.js " + data(modules / "three/package.json")["version"],
            read(modules / "three/LICENSE"),
            read(ROOT / "LICENSE"),
        ]),
    )
    if desktop is not None:
        info["desktopModel"] = SERIES_PAIR
        downloads[SERIES_PAIR] = desktop
    obj = json.dumps(info, separators=(",", ":"), ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    if json.loads(obj) != info:
        raise ValueError("Content did not round trip through JSON")
    script = compile_script(modules)
    name = "Desktop" if desktop is not None else "Community" if community else "Private" if bench else "Core"
    if exterior_review is not None:
        name = bodies["review"]["vehicle"] + " · Exterior study"
    elif offline_stock is not None:
        name = "Stock and Cut review" if cut_review is not None else "Stock"
    if grand_prix is not None:
        name = "Local Grand Prix study" if not bench else "Private with Grand Prix study"
    page = (
        read(APP / "index.html")
        .replace("@@LOGO@@", read(APP / "revision.svg"))
        .replace("@@NAME@@", escape(brand["name"]))
        .replace("@@TITLE@@", escape(f"{brand['name']} · {name} · {brand['tagline']}"))
    )
    if desktop is not None:
        if page.count("connect-src 'none'") != 1:
            raise ValueError("Unexpected offline content policy")
        page = page.replace("connect-src 'none'", "connect-src 'self'")
    page = page.replace("@@STYLE@@", read(APP / "theme.css")).replace("@@SCRIPT@@", script)
    check_private(page + obj)
    elements = ['<script type="application/json" id="content">' + obj + "</script>"]
    index = {}
    for key, blob in sorted(assets.items()):
        if not re.fullmatch("[A-Za-z0-9_.-]+", key):
            raise ValueError("Invalid resource name")
        elements.append(
            '<script type="application/octet-stream" id="data-'
            + key
            + '">'
            + base64.b64encode(blob).decode("ascii")
            + "</script>"
        )
        index[key] = sha256(blob).hexdigest()
    if page.count("@@DATA@@") != 1:
        raise ValueError("Template missing insertion point")
    return page.replace("@@DATA@@", "\n".join(elements)).encode("utf8"), index


def deliver(dest, raw, index):
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        path = Path(f.name)
        f.write(raw)
    try:
        check = path.read_bytes()
        if sha256(check).digest() != sha256(raw).digest():
            raise ValueError("Release content changed after write")
        for key, digest in index.items():
            token = b'id="data-' + key.encode("ascii") + b'">'
            begin = check.index(token) + len(token)
            end = check.index(b"</script>", begin)
            blob = base64.b64decode(check[begin:end], validate=True)
            if sha256(blob).hexdigest() != digest:
                raise ValueError("Embedded data mismatch at " + key)
        path.replace(dest)
    finally:
        path.unlink(missing_ok=True)
    print(dest.name, len(raw), "bytes", len(index), "verified embedded files", sha256(raw).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", type=Path, help="Directory containing hardware/ and optionally geometry/")
    parser.add_argument("output", type=Path)
    models = parser.add_mutually_exclusive_group()
    models.add_argument(
        "--bench", type=Path, help="Trusted, locally built 3800 study HTML for the private edition."
    )
    models.add_argument(
        "--community-models", type=Path, help="Directory containing the two pinned Community model pairs."
    )
    parser.add_argument("--modules", type=Path, default=ROOT / "node_modules")
    parser.add_argument("--private-index", type=Path, help="Optional private text-only research archive")
    parser.add_argument("--engine-study", type=Path, help="Explicit local 3800 comparison folder, private only")
    parser.add_argument("--stock-download", type=Path, help="Checked native Riviera model ZIP, private only")
    parser.add_argument("--grand-prix", type=Path, help="Explicit local US 1997 GTP sedan exterior or assembly directory")
    parser.add_argument("--grand-prix-cradle", type=Path, help="Separate pinned chassis directory for a standalone study")
    a = parser.parse_args()
    result = generate(a.assets, a.bench, a.modules, a.private_index, a.community_models, a.engine_study,
                      stock_zip=a.stock_download, grand_prix=a.grand_prix, grand_prix_cradle=a.grand_prix_cradle)
    deliver(a.output, *result)


if __name__ == "__main__":
    main()
