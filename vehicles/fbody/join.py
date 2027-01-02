"""Assemble the independent full-resolution studies without rebuilding geometry.

The original position, normal and index streams remain byte-identical. Only
references into GLB tables change. A new root per section enables isolation.
"""

import argparse
import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from vehicles.common.mesh import Mesh

from .archive import digest_file, pair
from .design import D, RECORD, assembly
from .export import read_container, verify_glb, write_container
from .study import DEPENDENCIES, SCOPE, metadata

FILENAME = "Camaro-2002-Z28-study-estimated.glb"
TABLES = ("nodes", "meshes", "accessors", "bufferViews", "materials")


def require(value, reason):
    if not value:
        raise ValueError(reason)


def checked(folder, name):
    """Recheck the saved section against the current body source and native arrays."""
    return read_pair(folder / name, name, metadata(name), SCOPE[name],
                     retain_faces="cabin" in DEPENDENCIES[name], instances=4 if name == "wheel" else 1)


def read_pair(path, name, record, scope, *, retain_faces=False, instances=1):
    """Review one immutable mesh pair without constructing a vehicle or changing coordinates."""
    files = pair(path)
    with np.load(path / "study.npz", allow_pickle=False) as archive:
        require(json.loads(archive["metadata"].item()) == record, f"{name} native metadata")
        keys = [k[:-2] for k in archive.files if k.endswith(".p")]
        expected = ["metadata"]
        for k in keys:
            expected.extend(k + ext for ext in (".p", ".n", ".t"))
            require(archive[k + ".p"].dtype == archive[k + ".n"].dtype == np.dtype("<f8"),
                    f"{k} reduced source resolution")
            if retain_faces:
                from .cabin import triangles

                require(k + ".faces" in archive.files and k + ".labels" in archive.files, f"{k} missing source faces")
                expected.extend((k + ".faces", k + ".labels"))
                faces = archive[k + ".faces"]
                labels = json.loads(archive[k + ".labels"].item())
                arity = 4 if ".quads." in k else 3 if ".triangles." in k else None
                require(faces.ndim == 2 and faces.shape[1] == arity, f"{k} native face layout")
                require(np.array_equal(archive[k + ".t"], triangles(faces)), f"{k} source faces")
                require(sum(f for _, _, f in labels) == len(faces), f"{k} source face count")
                require(sum(p for _, p, _ in labels) == len(archive[k + ".p"]), f"{k} source vertex count")
        require(keys and archive.files == expected, f"{name} named arrays")
        meshes = {k: Mesh(*(archive[k + ext] for ext in (".p", ".n", ".t"))) for k in keys}
    verify_glb(path / "study.glb", meshes, record)
    doc, raw = read_container(path / "study.glb")
    require(doc["asset"]["version"] == "2.0" and doc["scene"] == 0, f"{name} GLB version")
    require(len(doc["meshes"]) == len(keys), f"{name} GLB mesh count")
    require(files == pair(path), f"{name} files changed during native readback")
    return doc, raw, dict(
        section=name, scope=scope, streamSha256=sha256(raw).hexdigest(), bytes=len(raw),
        meshes=len(meshes), vertices=sum(len(m.p) for m in meshes.values()),
        triangles=sum(len(m.t) for m in meshes.values()), instances=instances,
        **files,
    )


def append(target, raw, name, source, stream):
    """Copy the source graph with integer references rebased into the new tables."""
    data = deepcopy(source)
    bases = {key: len(target[key]) for key in TABLES}
    for view in data["bufferViews"]:
        view["byteOffset"] += len(raw)
    for attr in data["accessors"]:
        attr["bufferView"] += bases["bufferViews"]
    # Keep a single definition per finish. A changed finish across sections
    # indicates mismatched sources, even if the geometry bytes still match.
    palette = {mat["name"]: i for i, mat in enumerate(target["materials"])}
    color = []
    for mat in data["materials"]:
        key = mat["name"]
        if key not in palette:
            palette[key] = len(target["materials"])
            target["materials"].append(mat)
        index = palette[key]
        require(target["materials"][index] == mat, f"{name} inconsistent finish {key}")
        color.append(index)
    for mesh in data["meshes"]:
        mesh["name"] = name + "." + mesh["name"]
        for tri in mesh["primitives"]:
            tri["material"] = color[tri["material"]]
            tri["indices"] += bases["accessors"]
            for key in tri["attributes"]:
                tri["attributes"][key] += bases["accessors"]
    for node in data["nodes"]:
        node["name"] = name + "." + node["name"]
        if "children" in node:
            node["children"] = [i + bases["nodes"] for i in node["children"]]
        if "mesh" in node:
            node["mesh"] += bases["meshes"]
    for key in ("nodes", "meshes", "bufferViews", "accessors"):
        target[key].extend(data[key])
    target["scenes"][0]["nodes"].append(len(target["nodes"]))
    roots = [i + bases["nodes"] for i in data["scenes"][0]["nodes"]]
    target["nodes"].append(dict(name=name, children=roots, extras={"scope": SCOPE[name]}))
    raw.extend(stream)


def verify_section(doc, stream, root, name, src, original):
    """Follow remapped links to the *actual* byte ranges for every instance."""
    group = doc["nodes"][root]
    roots = src["scenes"][0]["nodes"]
    require(group == dict(name=name, children=group["children"], extras={"scope": SCOPE[name]}),
            f"{name} root must not move geometry")
    seen, instances = set(), {}

    def placement(item):
        return {k: v for k, v in item.items() if k not in {"mesh", "children", "name"}}

    def compare(i, j):
        require(i not in seen, f"{name} repeated node")
        seen.add(i)
        a, b = doc["nodes"][i], src["nodes"][j]
        require(a["name"] == name + "." + b["name"], f"{name} node label")
        require(placement(a) == placement(b), f"{name} changed transform")
        if "children" in b:
            require("mesh" not in a, f"{name} unexpected mesh")
            for c, d in zip(a["children"], b["children"], strict=True):
                compare(c, d)
            return
        require("children" not in a, f"{name} unexpected children")
        ma, mb = a["mesh"], b["mesh"]
        if mb in instances:
            require(instances[mb] == ma, f"{name} duplicated shared mesh")
            return
        instances[mb] = ma
        left, right = doc["meshes"][ma], src["meshes"][mb]
        require(left["name"] == name + "." + right["name"], f"{name} mesh label")
        (fa,), (fb,) = left["primitives"], right["primitives"]
        require(fa.get("mode", 4) == fb.get("mode", 4) == 4, f"{name} triangle mode")
        require(doc["materials"][fa["material"]] == src["materials"][fb["material"]], f"{name} material")
        refs_a = dict(fa["attributes"], INDEX=fa["indices"])
        refs_b = dict(fb["attributes"], INDEX=fb["indices"])
        require(refs_a.keys() == refs_b.keys(), f"{name} attributes")
        for attr in refs_a:
            def read(file, binary, refs):
                item = file["accessors"][refs[attr]]
                view = file["bufferViews"][item["bufferView"]]
                start = view["byteOffset"]
                shape = {k: v for k, v in item.items() if k != "bufferView"}
                layout = {k: v for k, v in view.items() if k != "byteOffset"}
                return shape, layout, binary[start:start + view["byteLength"]]

            require(read(doc, stream, refs_a) == read(src, original, refs_b), f"{name} changed {attr}")

    for a, b in zip(group["children"], roots, strict=True):
        compare(a, b)
    require(len(seen) == len(src["nodes"]) and len(instances) == len(src["meshes"]), f"{name} coverage")
    return seen | {root}, set(instances.values())


def verify(path, folder):
    doc, raw = read_container(path)
    extras = doc["asset"]["extras"]
    require(extras["vehicle"] == RECORD["vehicle"] and extras["frame"] == RECORD["datum"], "Application or frame")
    require(extras["assessment"]["confidence"] == "Low" and extras["assessment"]["limits"] == RECORD["limitations"],
            "Missing study limitations")
    require(all(extras[k]["hostTransform"] is None for k in ("engine", "frontDisc", "rearDisc")),
            "A host transform has not been established")
    require(doc["scene"] == 0 and len(doc["scenes"]) == 1, "Scene count")
    nodes, meshes = set(), set()
    pos, hashes = 0, {}
    for root, name, stats in zip(doc["scenes"][0]["nodes"], DEPENDENCIES, extras["sections"], strict=True):
        src, stream = read_container(folder / name / "study.glb")
        require(all(stats.get(k) == v for k, v in pair(folder / name).items()), f"{name} source pair changed")
        require(src["asset"]["extras"] == metadata(name), f"{name} source changed")
        hashes.update(src["asset"]["extras"]["sourceSha256"])
        end = pos + len(stream)
        require(stats["scope"] == SCOPE[name] and stats["bytes"] == len(stream)
                and stats["meshes"] == len(src["meshes"]), f"{name} manifest entry")
        counts = [(src["accessors"][p["attributes"]["POSITION"]]["count"],
                   src["accessors"][p["indices"]]["count"] // 3)
                  for m in src["meshes"] for p in m["primitives"]]
        require(stats["vertices"] == sum(v for v, _ in counts)
                and stats["triangles"] == sum(f for _, f in counts)
                and stats["instances"] == (4 if name == "wheel" else 1), f"{name} geometry counts")
        require(stats["section"] == name and sha256(raw[pos:end]).hexdigest() == stats["streamSha256"]
                and raw[pos:end] == stream, f"{name} stream mismatch")
        used, unique = verify_section(doc, raw, root, name, src, stream)
        require(nodes.isdisjoint(used) and meshes.isdisjoint(unique), f"{name} duplicate graph")
        nodes.update(used)
        meshes.update(unique)
        pos = end
    require(nodes == set(range(len(doc["nodes"]))) and meshes == set(range(len(doc["meshes"]))), "Orphan data")
    require(pos == len(raw), "Unclaimed GLB bytes")
    require(hashes == extras["sourceSha256"], "Assembly source record")
    return extras


def build(folder, destination):
    if destination.exists():
        raise FileExistsError("Use a fresh review directory")
    extra = assembly()
    extra.update(
        frame=RECORD["datum"], roadZ_mm=-D["hubHeight"], sections=[], sourceSha256={},
        conversion="Original native float64 mm to GLB float32 metres [X,Z,-Y]. No decimation or display offsets.",
        assessment=dict(
            accuracy="Estimated geometry", confidence="Low",
            scope="US 2002 Chevrolet Camaro Z28 exterior, cabin and partial underbody.",
            limits=RECORD["limitations"],
        ),
    )
    doc = {key: [] for key in TABLES}
    doc.update(
        asset=dict(version="2.0", generator="REVision", extras=extra), scene=0,
        scenes=[dict(name="2002 Camaro Z28 • estimated exterior, cabin and partial underbody", nodes=[])],
    )
    binary = bytearray()
    for name in DEPENDENCIES:
        src, stream, stats = checked(folder, name)
        append(doc, binary, name, src, stream)
        extra["sections"].append(stats)
        for k, value in src["asset"]["extras"]["sourceSha256"].items():
            require(extra["sourceSha256"].setdefault(k, value) == value, f"{name} inconsistent revision")
    doc["buffers"] = [dict(byteLength=len(binary))]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        work = Path(temp) / "review"
        work.mkdir()
        target = work / FILENAME
        write_container(target, doc, binary)
        del binary
        require(extra == verify(target, folder), "Assembly record changed")
        stats = dict(
            file=FILENAME, sha256=digest_file(target),
            meshes=len(doc["meshes"]), definitions=sum(x["triangles"] for x in extra["sections"]),
            sceneTriangles=sum(x["triangles"] * x["instances"] for x in extra["sections"]),
            sections=extra["sections"], assessment=extra["assessment"],
        )
        (work / "review.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf8")
        work.rename(destination)
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.folder, args.destination), indent=2))
