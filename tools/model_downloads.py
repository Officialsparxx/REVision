"""Bind reviewed downloads to catalog records. Never look for adjacent packs."""

import hashlib
import json
import re
import zipfile


RELEASE_URL = re.compile(
    r"https://github\.com/[a-zA-Z0-9][a-zA-Z0-9-]*/[a-zA-Z0-9_][a-zA-Z0-9_.-]*/"
    r"releases/download/[a-zA-Z0-9][a-zA-Z0-9_.-]*/[a-zA-Z0-9][a-zA-Z0-9_.-]*\.zip"
)


def release_downloads(catalog, fleet):
    """Only explicit, versioned GitHub release assets can leave the offline app."""
    ids = set()
    for car in fleet["cars"]:
        for variant in car["variants"]:
            if "modelDownloads" not in variant:
                continue
            bodies = variant.get("exterior", {}).get("bodies") or {variant["body"]: None}
            if not isinstance(variant["modelDownloads"], dict):
                raise ValueError("Expected model download IDs by body")
            for body, key in variant["modelDownloads"].items():
                if body not in bodies or not isinstance(key, str) or not re.fullmatch("[a-z0-9][a-z0-9-]*", key):
                    raise ValueError("Invalid model download assignment")
                ids.add(key)
    if not isinstance(catalog, dict) or catalog.keys() - ids:
        raise ValueError("Unassigned model download")
    for key, item in catalog.items():
        if (
            not isinstance(item, dict)
            or item.keys() != {"label", "bytes", "url", "sha256"}
            or not isinstance(item["label"], str)
            or not 1 <= len(item["label"].strip()) <= 120
            or not item["label"].isprintable()
            or type(item["bytes"]) is not int
            or not 0 < item["bytes"] < 2**31
            or not isinstance(item["url"], str)
            or not RELEASE_URL.fullmatch(item["url"])
            or not isinstance(item["sha256"], str)
            or not re.fullmatch("[a-f0-9]{64}", item["sha256"])
        ):
            raise ValueError("Invalid GitHub model download at " + key)
    return catalog


def stock_download(path, models, tables, assets, check_private):
    """Reuse the two embedded gzip files when saving an existing, checked stock ZIP.

    The archive writer stores each .gz immediately before the next ZIP header.
    Keep only the three intervening regions and verify that reassembly reproduces
    the entire file, including its metadata, checksums and central directory.
    """
    inputs = {}
    for key in ("stock", "series"):
        model = models.get(key, {})
        if not model.get("entries") or (model.get("nativeSurfaces") or {}).get("rows") != len(model["entries"]):
            raise ValueError("Full-size downloads require a matched, entirely native stock and Series II pair")
        inputs[f"geometry/{key}.json"] = tables[key]
        inputs[f"geometry/{key}.gz"] = assets[key]

    size = path.stat().st_size
    overhead = size - len(assets["stock"]) - len(assets["series"])
    if not 0 < overhead <= len(tables["stock"]) + len(tables["series"]) + 65536:
        raise ValueError("Unexpected stock archive size")
    parts = {}
    digest = hashlib.sha256()
    with path.open("rb") as stream, zipfile.ZipFile(stream) as archive:
        if archive.namelist() != [*inputs, "integrity.json", "README.txt"] or archive.comment:
            raise ValueError("Expected only stock, Series II, integrity and README in model ZIP")
        for entry in archive.infolist():
            name = entry.filename
            if entry.extra or entry.comment or entry.flag_bits or entry.is_dir() or name != entry.orig_filename:
                raise ValueError("Unexpected stock ZIP metadata")
            if name in inputs:
                if entry.file_size != len(inputs[name]):
                    raise ValueError("Wrong stock input size at " + name)
                if name.endswith(".gz"):
                    if entry.compress_type != zipfile.ZIP_STORED:
                        raise ValueError("Store gzip inputs without recompression")
                elif archive.read(name) != inputs[name]:
                    raise ValueError("Wrong stock table at " + name)
            elif entry.file_size > 32768:
                raise ValueError("Unexpected stock ZIP documentation size")
        check_private(archive.read("README.txt").decode("utf8"))
        proof = archive.read("integrity.json").decode("utf8")
        check_private(proof)
        if json.loads(proof).get("sha256") != {k: hashlib.sha256(v).hexdigest() for k, v in inputs.items()}:
            raise ValueError("Wrong stock input hashes")
        if archive.testzip() is not None:
            raise ValueError("Damaged stock ZIP entry")

        stream.seek(0)
        for key, following in (("stock", "geometry/series.json"), ("series", "integrity.json")):
            end = archive.getinfo(following).header_offset
            length = end - len(assets[key]) - stream.tell()
            if not 0 < length <= overhead:
                raise ValueError("Unexpected stock ZIP layout")
            prefix = parts["zip-" + key] = stream.read(length)
            digest.update(prefix)
            digest.update(assets[key])
            stream.seek(end)
        parts["zip-end"] = stream.read()
        digest.update(parts["zip-end"])
        stream.seek(0)
        if digest.digest() != hashlib.file_digest(stream, "sha256").digest():
            raise ValueError("ZIP does not contain the installed stock geometry")
    assets.update(parts)
    return dict(
        filename="Riviera-1997-Full.zip",
        label="1997 Buick Riviera · Stock with L67 and L36",
        bytes=size,
        sha256=digest.hexdigest(),
    )
