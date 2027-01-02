"""One local study section. Keep native mm and export its assembled triangles in glTF metres."""

import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from vehicles.common.kit import PALETTE as COMMON

# Local finishes only. Do not recolor the Regal or other consumers of the kit.
# Linear RGB chosen visually. Neither a spectrometer match nor a GM paint formula.
PALETTE = {
    **COMMON,
    "paint": [[0.56, 0.077, 0.024], 0.49, 0.24],
    "blue": [[0.016, 0.057, 0.32], 0.36, 0.24],
    "silver": [[0.56, 0.58, 0.60], 0.72, 0.19],
    "brass": [[0.47, 0.28, 0.08], 0.85, 0.31],
    "foam": [[0.84, 0.66, 0.28], 0.0, 0.7],
    "frit": [[0.008, 0.012, 0.016], 0.1, 0.24],
    "heater": [[0.22, 0.086, 0.033], 0.49, 0.34],
    "mirror": [[0.47, 0.54, 0.59], 0.97, 0.066],
    "bulb": [[0.86, 0.70, 0.42], 0.3, 0.16],
    "leather": [[0.54, 0.45, 0.34], 0.0, 0.53],
    "insert": [[0.59, 0.49, 0.37], 0.0, 0.56],
    "welt": [[0.36, 0.28, 0.19], 0.0, 0.59],
    "thread": [[0.68, 0.57, 0.43], 0.0, 0.63],
    "stitch": [[0.39, 0.31, 0.21], 0.0, 0.59],
    "belt": [[0.41, 0.34, 0.235], 0.0, 0.72],
    "carpet": [[0.255, 0.188, 0.129], 0.0, 0.91],
    "sand": [[0.46, 0.367, 0.244], 0.0, 0.48],
    "dash": [[0.036, 0.04, 0.042], 0.0, 0.53],
    "darkLeather": [[0.021, 0.022, 0.024], 0.0, 0.42],
    "instrument": [[0.006, 0.007, 0.008], 0.0, 0.52],
    "vermilion": [[0.76, 0.046, 0.016], 0.02, 0.37],
    "cold": [[0.045, 0.28, 0.84], 0.01, 0.32],
    "readout": [[0.088, 0.26, 0.19], 0.1, 0.35],
    "ivory": [[0.84, 0.82, 0.72], 0, 0.45],
    "primer": [[0.265, 0.223, 0.197], 0.18, 0.67],
    "overspray": [[0.39, 0.104, 0.07], 0.26, 0.58],
}


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _check_surface(name, p, n, t):
    _check(p.ndim == 2 and p.shape[1] == 3 and p.shape == n.shape, f"{name} vertex layout")
    _check(t.ndim == 2 and t.shape[1] == 3 and t.size and t.dtype.kind in "iu", f"{name} triangles")
    _check(t.min() >= 0 and t.max() < min(len(p), 0xFFFFFFFF), f"{name} index range")
    _check(np.isfinite(p).all(), f"{name} positions")
    _check(np.all(np.abs(np.linalg.norm(n, axis=1) - 1) < 1e-6), f"{name} unit normals")
    a, b, c = p[t].transpose(1, 0, 2)
    signed = np.einsum("ij,ij->i", np.cross(b - a, c - a), n[t].sum(axis=1))
    bad = np.flatnonzero(~(signed > 0))
    if len(bad):
        raise ValueError(f"{name} has {len(bad)} collapsed or reversed triangles, first at {bad[0]}")


def _material(name):
    rgb, metal, rough = PALETTE[name]
    alpha = {"solar": 0.57, "outerlens": 0.2, "candy": 0.48, "citrine": 0.58}.get(name, 1)
    return dict(
        name=name,
        doubleSided=True,
        alphaMode="BLEND" if alpha < 1 else "OPAQUE",
        pbrMetallicRoughness=dict(baseColorFactor=[*rgb, alpha], metallicFactor=metal, roughnessFactor=rough),
    )


def _instances(nodes, meta):
    """The four wheel groups share one set of mesh definitions, including the tread."""
    if "placements" not in meta:
        return nodes, list(range(len(nodes)))
    tree, roots = [], []
    for corner, (x, y, z) in meta["placements"].items():
        start = len(tree)
        roots.append(start)
        tree.append(dict(
            name=corner,
            translation=[x / 1000, z / 1000, -y / 1000],
            rotation=[0, 1, 0, 0] if corner.endswith("R") else [0, 0, 0, 1],
            children=list(range(start + 1, start + 1 + len(nodes))),
        ))
        tree.extend(dict(name=corner + "." + row["name"], mesh=row["mesh"]) for row in nodes)
    return tree, roots


def _glb(path, meshes, metadata):
    binary = bytearray()
    accessors, views, nodes, parts = [], [], [], []
    materials = list(dict.fromkeys(key.rsplit(".", 1)[1] for key in meshes))

    def stream(values, indices=False, bounds=False):
        array = np.asarray(values, dtype="<u4" if indices else "<f4")
        target = 34963 if indices else 34962
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=array.nbytes, target=target))
        binary.extend(array.tobytes())
        row = dict(
            bufferView=len(views) - 1,
            componentType=5125 if indices else 5126,
            count=array.size if indices else len(array),
            type="SCALAR" if indices else "VEC3",
        )
        if bounds:
            row.update(min=array.min(axis=0).tolist(), max=array.max(axis=0).tolist())
        accessors.append(row)
        return len(accessors) - 1

    for key, mesh in meshes.items():
        pos = mesh.p[:, [0, 2, 1]] * [1, 1, -1] / 1000
        normal = mesh.n[:, [0, 2, 1]] * [1, 1, -1]
        primitive = dict(
            attributes=dict(POSITION=stream(pos, bounds=True), NORMAL=stream(normal)),
            indices=stream(mesh.t, indices=True),
            material=materials.index(key.rsplit(".", 1)[1]),
        )
        nodes.append(dict(name=key, mesh=len(parts)))
        parts.append(dict(name=key, primitives=[primitive]))
    tree, roots = _instances(nodes, metadata)
    doc = dict(
        asset=dict(version="2.0", generator="REVision", extras=metadata),
        scene=0,
        scenes=[dict(nodes=roots)],
        nodes=tree,
        meshes=parts,
        materials=[_material(name) for name in materials],
        buffers=[dict(byteLength=len(binary))],
        bufferViews=views,
        accessors=accessors,
    )
    write_container(path, doc, binary)


def write_container(path, doc, binary):
    """One JSON chunk and one aligned, unmodified geometry chunk."""
    _check(len(binary) % 4 == 0 and doc["buffers"] == [{"byteLength": len(binary)}], "GLB binary range")
    header = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    header += b" " * (-len(header) % 4)
    with path.open("xb") as f:
        f.write(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(binary), len(header), b"JSON"))
        f.write(header)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0"))
        f.write(binary)


def read_container(path):
    """Validate framing before exposing either chunk."""
    data = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", data)
    _check((magic, version, size, kind) == (b"glTF", 2, len(data), b"JSON") and length % 4 == 0, "GLB header")
    doc = json.loads(data[20 : 20 + length])
    binary = memoryview(data)[28 + length :]
    _check(struct.unpack_from("<I4s", data, 20 + length) == (len(binary), b"BIN\0"), "GLB binary")
    _check(doc["buffers"] == [{"byteLength": len(binary)}], "GLB size")
    return doc, binary


def verify_glb(path, meshes, metadata):
    """Follow the file's scene and accessor references and reverse the axis conversion."""
    doc, binary = read_container(path)
    _check(doc["asset"]["extras"] == metadata, "GLB assessment or metadata changed")
    nodes = doc["nodes"]
    roots = doc["scenes"][doc["scene"]]["nodes"]
    if "placements" in metadata:
        _check(len(roots) == 4 and len(nodes) == 4 * (len(meshes) + 1), "GLB corner count")
        used = set(roots)
        for root, (name, center) in zip(roots, metadata["placements"].items(), strict=True):
            item = nodes[root]
            x, z, forward = item["translation"]
            _check(item["name"] == name and "matrix" not in item and "scale" not in item, name)
            _check(np.allclose([x, -forward, z], np.array(center) / 1000, rtol=0, atol=1e-9), name)
            target = [0, 1, 0, 0] if center[0] < 0 else [0, 0, 0, 1]
            _check(item["rotation"] == target, name)
            for i, (child, key) in enumerate(zip(item["children"], meshes, strict=True)):
                _check(child not in used and nodes[child] == dict(name=name + "." + key, mesh=i), name)
                used.add(child)
        _check(used == set(range(len(nodes))), "Unreferenced GLB nodes")
    else:
        _check(roots == list(range(len(meshes))), "GLB scene")
        _check(nodes == [dict(name=k, mesh=i) for i, k in enumerate(meshes)], "GLB placement")
    _check(len(doc["accessors"]) == len(doc["bufferViews"]) == 3 * len(meshes), "GLB stream count")

    cursor = 0

    def read(index, indices=False):
        nonlocal cursor
        row = doc["accessors"][index]
        view = doc["bufferViews"][row["bufferView"]]
        fmt = (5125, "SCALAR") if indices else (5126, "VEC3")
        _check((row["componentType"], row["type"]) == fmt and not row.get("byteOffset"), "GLB format")
        size = row["count"] * (4 if indices else 12)
        target = 34963 if indices else 34962
        expected = dict(buffer=0, byteOffset=cursor, byteLength=size, target=target)
        _check(view == expected and cursor + size <= len(binary), "GLB range")
        cursor += size
        return np.frombuffer(binary[cursor - size : cursor], "<u4" if indices else "<f4").reshape(-1, 3)

    for part, key in zip(doc["meshes"], meshes, strict=True):
        _check(part["name"] == key, f"{key} GLB part")
        (primitive,) = part["primitives"]
        _check(primitive.get("mode", 4) == 4, f"{key} GLB triangle primitive")
        material = _material(key.rsplit(".", 1)[1])
        _check(doc["materials"][primitive["material"]] == material, f"{key} GLB material")
        attrs = primitive["attributes"]
        p, n, t = read(attrs["POSITION"]), read(attrs["NORMAL"]), read(primitive["indices"], True)
        _check_surface(f"GLB {key}", p, n, t)
        bounds = doc["accessors"][attrs["POSITION"]]
        _check(bounds["min"] == p.min(0).tolist() and bounds["max"] == p.max(0).tolist(), f"{key} bounds")
        original = meshes[key]
        for array, source in ((p, original.p.astype(float, copy=False) / 1000), (n, original.n)):
            restored = np.column_stack((array[:, 0], -array[:, 2], array[:, 1]))
            _check(np.array_equal(restored, source.astype("<f4")), f"{key} GLB vector data")
        _check(np.array_equal(t, original.t), f"{key} GLB topology")
    _check(cursor == len(binary), "Unused bytes in GLB")


def write(out: Path, meshes, metadata):
    """Save only after both staged files match the supplied, undisplaced surfaces."""
    if out.exists():
        raise FileExistsError("Choose a new study folder")
    _check(meshes and metadata.get("assessment"), "Need a nonempty section and assessment")
    arrays = {"metadata": np.array(json.dumps(metadata, allow_nan=False))}
    for key, mesh in meshes.items():
        _check("." in key and not any(c in key for c in "/\\"), f"Invalid surface name {key}")
        _check_surface(key, mesh.p, mesh.n, mesh.t)
        arrays[key + ".p"] = np.asarray(mesh.p, dtype="<f8")
        arrays[key + ".n"] = np.asarray(mesh.n, dtype="<f8")
        arrays[key + ".t"] = mesh.t
        if hasattr(mesh, "faces"):
            from .cabin import triangles

            _check(np.array_equal(triangles(mesh.faces), mesh.t), f"{key} source face mismatch")
            _check(sum(p for _, p, _ in mesh.labels) == len(mesh.p), f"{key} patch vertex count")
            _check(sum(f for _, _, f in mesh.labels) == len(mesh.faces), f"{key} patch face count")
            arrays[key + ".faces"] = mesh.faces
            arrays[key + ".labels"] = np.array(json.dumps(mesh.labels, allow_nan=False))
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "section"
        stage.mkdir()
        np.savez_compressed(stage / "study.npz", **arrays)
        with np.load(stage / "study.npz", allow_pickle=False) as saved:
            _check(saved.files == list(arrays), "Native section order")
            for key, original in arrays.items():
                row = saved[key]
                _check(row.shape == original.shape and row.dtype == original.dtype, f"{key} native format")
                _check(row.tobytes() == original.tobytes(), f"{key} native bytes")
        _glb(stage / "study.glb", meshes, metadata)
        verify_glb(stage / "study.glb", meshes, json.loads(arrays["metadata"].item()))
        stage.rename(out)
    return dict(
        meshes=len(meshes),
        vertices=sum(len(m.p) for m in meshes.values()),
        triangles=sum(len(m.t) for m in meshes.values()),
    )
