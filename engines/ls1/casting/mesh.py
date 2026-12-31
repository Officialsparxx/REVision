"""glTF 2.0 from full Open CASCADE triangulations with analytic face normals."""

import json
import math
import struct
import sys
from array import array
from collections import defaultdict
from hashlib import sha256

from cad import elements, require
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

from . import datums as d
from .exchange import NAME, WARNING, digest, load_parts, read_json, write_json
from .kernel import Y, Z
from .layout import INSTANCES
from .measure import dot

LINEAR_MM = 0.075
ANGULAR_RAD = 0.135
# Hex colour, metalness, roughness. Interpret hex as sRGB.
FINISHES = {
    "Aluminum casting": ("a6a39b", 0.54, 0.69),
    "Machined aluminum": ("dbdbd4", 0.72, 0.32),
    "Cut bore": ("8c908f", 0.68, 0.4),
    "Bell casting": ("9d9e99", 0.48, 0.69),
    "Sump casting": ("aeaca3", 0.49, 0.65),
    "Iron liner": ("747473", 0.65, 0.35),
    "Bearing cap": ("666762", 0.60, 0.51),
    "Steel stamping": ("292a2b", 0.5, 0.35),
    "Elastomer": ("292928", 0.02, 0.93),
    "Mount sleeve": ("aba492", 0.72, 0.36),
    "Oil baffle": ("b2a88f", 0.6, 0.42),
    "Filter union": ("ae9c76", 0.72, 0.40),
}


def material(label):
    color, metal, rough = FINISHES[label]

    def linear(channel):
        f = channel / 255
        return f / 12.92 if f <= 0.04045 else ((f + 0.055) / 1.055) ** 2.4

    rgb = [linear(v) for v in bytes.fromhex(color)]
    return {
        "name": label,
        "pbrMetallicRoughness": {
            "baseColorFactor": [*rgb, 1],
            "metallicFactor": metal,
            "roughnessFactor": rough,
        },
    }


def finish(key, face):
    if key.startswith("cap-"):
        return "Bearing cap"
    fixed = {
        "liner": "Iron liner",
        "rubber": "Elastomer",
        "sleeve": "Mount sleeve",
        "pressing": "Steel stamping",
        "shell": "Steel stamping",
        "union": "Filter union",
        "baffle": "Oil baffle",
    }
    if key in fixed:
        return fixed[key]
    surface = BRepAdaptor_Surface(face)
    if surface.GetType() == GeomAbs_Cylinder and face.Orientation() == TopAbs_REVERSED:
        if surface.Cylinder().Radius() < 55:
            return "Cut bore"
    if surface.GetType() == GeomAbs_Plane:
        plane = surface.Plane()
        n = plane.Axis().Direction().Coord()

        def at(p, normal):
            return abs(dot(n, normal)) > 1 - 1e-10 and plane.Distance(gp_Pnt(*p)) < 1e-5

        if at((0, d.REAR, 0), Y) or at((0, 0, d.RAIL), Z):
            return "Machined aluminum"
        if key == "block":
            if at((0, d.FRONT, 0), Y) or at((0, 0, 0), Z):
                return "Machined aluminum"
            for s in d.SIDES:
                if at(d.deck_point(s, 0, 0), d.bank(s)) or at(d.pad_point(s), d.pad_normal(s)):
                    return "Machined aluminum"
        if key == "housing" and at((0, d.REAR + d.BELL_DEPTH, 0), Y):
            return "Machined aluminum"
        if key == "pan":
            from .pan import FILTER_FACE

            if at((0, 0, FILTER_FACE), Z):
                return "Machined aluminum"
    return {"block": "Aluminum casting", "pan": "Sump casting", "housing": "Bell casting"}[key]


def position(point):
    x, y, z = point
    return x / 1000, z / 1000, -y / 1000


def gltf_pose(matrix):
    """C M C^-1 in column-major order for (X,Y,Z) ↦ (X,Z,-Y) metres."""
    (a, b, c, x), (d0, e, f, y), (g, h, i, z), _ = matrix
    return [a, g, -d0, 0, c, i, -f, 0, -b, -h, e, 0, x / 1000, z / 1000, -y / 1000, 1]


class Primitive:
    def __init__(self):
        self.positions = array("f")
        self.normals = array("f")
        self.indices = array("I")
        self.error = 0.0

    def add(self, tri, tr, reverse):
        base = len(self.positions) // 3
        sign = -1 if reverse else 1
        for n in range(1, tri.NbNodes() + 1):
            pt = position(tri.Node(n).Transformed(tr).Coord())
            self.positions.extend(pt)
            self.error = max(self.error, math.dist(pt, self.positions[-3:]) * 1000)
            x, y, z = tri.Normal(n).Transformed(tr).Coord()
            self.normals.extend((sign * x, sign * z, -sign * y))
        for k in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(k).Get()
            if reverse:
                b, c = c, b
            self.indices.extend((base + a - 1, base + b - 1, base + c - 1))


def tessellate(name, shape):
    mesh = BRepMesh_IncrementalMesh(shape, LINEAR_MM, False, ANGULAR_RAD, False)
    require(mesh.IsDone(), "Tessellation failed for " + name)
    batches = defaultdict(Primitive)
    for f in elements(shape, TopAbs_FACE):
        face = TopoDS.Face_s(f)
        where = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, where)
        require(tri is not None and tri.NbTriangles() > 0, "Empty triangulation on " + name)
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(face, tri)
        require(tri.HasNormals(), "No normals for " + name)
        batch = batches[finish(name, face)]
        batch.add(tri, where.Transformation(), face.Orientation() == TopAbs_REVERSED)
    return batches


def padded(data, byte=b"\0"):
    return data + byte * ((-len(data)) % 4)


def little_endian(values):
    require(values.itemsize == 4, "Expected 32-bit values")
    if sys.byteorder != "little":
        values = values[:]
        values.byteswap()
    return values.tobytes()


class Model:
    def __init__(self):
        self.document = {
            "asset": {
                "version": "2.0",
                "generator": "REVision LS1 / Open CASCADE",
                "extras": {
                    "notice": WARNING,
                    "assessment": {
                        "accuracy": "Estimated",
                        "confidence": "Low",
                        "scope": "2002 Camaro Z28 LS1 casting, MM6 housing, unloaded mounts and service pan",
                        "limits": "Photo-based shapes and provisional hard points. No donor or swap fit verified.",
                    },
                    "linearDeflectionMM": LINEAR_MM,
                    "angularDeflectionRad": ANGULAR_RAD,
                    "basis": "metres, X left, Y up, Z forward",
                },
            },
            "scene": 0,
            "scenes": [{"name": NAME + " - estimated geometry", "nodes": list(range(len(INSTANCES)))}],
            "nodes": [],
            "meshes": [],
            "buffers": [],
            "bufferViews": [],
            "accessors": [],
            "materials": [material(k) for k in FINISHES],
        }
        self.payload = bytearray()
        self.expected = {}
        self.checks = {}

    def accessor(self, data, *, index=False, extents=False):
        views, accessors = self.document["bufferViews"], self.document["accessors"]
        chunk = little_endian(data)
        view = {
            "buffer": 0,
            "byteOffset": len(self.payload),
            "byteLength": len(chunk),
            "target": 34963 if index else 34962,
        }
        row = {
            "bufferView": len(views),
            "componentType": 5125 if index else 5126,
            "count": len(data) if index else len(data) // 3,
            "type": "SCALAR" if index else "VEC3",
        }
        if extents:
            row["min"] = [min(data[i::3]) for i in range(3)]
            row["max"] = [max(data[i::3]) for i in range(3)]
        self.expected[len(accessors)] = sha256(chunk).hexdigest()
        self.payload.extend(chunk)
        views.append(view)
        accessors.append(row)
        return len(accessors) - 1

    def geometry(self, key, shape):
        batches = tessellate(key, shape)
        primitives = []
        count = nodes = 0
        error = 0.0
        for label, part in batches.items():
            require(len(part.positions) == len(part.normals), "Normal count differs")
            count += len(part.indices) // 3
            nodes += len(part.positions) // 3
            error = max(error, part.error)
            primitives.append(
                {
                    "attributes": {
                        "POSITION": self.accessor(part.positions, extents=True),
                        "NORMAL": self.accessor(part.normals),
                    },
                    "indices": self.accessor(part.indices, index=True),
                    "material": list(FINISHES).index(label),
                }
            )
        require(error < 0.0001 and count, "Incorrect metre conversion")
        self.document["meshes"].append({"name": key, "primitives": primitives})
        self.checks[key] = {"nodes": nodes, "triangles": count, "floatErrorMM": error}
        print(f"{key}   {nodes} vertices   {count} triangles", flush=True)

    def save(self, path):
        doc = self.document
        for inst in INSTANCES:
            doc["nodes"].append(
                {
                    "name": inst.key,
                    "mesh": list(self.checks).index(inst.master),
                    "matrix": gltf_pose(inst.matrix),
                    "extras": {
                        "id": inst.key,
                        "group": inst.group,
                        "label": inst.label,
                        "status": "estimated",
                    },
                }
            )
        doc["buffers"] = [{"byteLength": len(self.payload)}]
        raw = padded(json.dumps(doc, separators=(",", ":"), allow_nan=False).encode("utf-8"), b" ")
        data = self.payload
        with path.open("xb") as f:
            f.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(raw) + len(data), len(raw), 0x4E4F534A))
            f.write(raw)
            f.write(struct.pack("<I4s", len(data), b"BIN\0"))
            f.write(data)
        reopened, binary = parse(path.read_bytes())
        require(reopened == doc, "glTF scene metadata changed")
        for n, reference in self.expected.items():
            require(
                sha256(decode_access(reopened, binary, n)).hexdigest() == reference,
                f"Changed vertex stream or triangle list, accessor {n}",
            )
        return self.checks


def parse(blob):
    magic, version, total, length, chunk = struct.unpack_from("<4sIII4s", blob)
    require(
        magic == b"glTF" and version == 2 and total == len(blob) and chunk == b"JSON",
        "Unexpected glTF header",
    )
    document = json.loads(blob[20 : 20 + length])
    size, fmt = struct.unpack_from("<I4s", blob, length + 20)
    binary = memoryview(blob)[28 + length :]
    require(
        fmt == b"BIN\0" and size == len(binary) == document["buffers"][0]["byteLength"],
        "Unexpected binary section",
    )
    return document, binary


def decode_access(doc, binary, index):
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    require(view["buffer"] == 0 and not view.get("byteStride"), "Unexpected layout")
    start = view["byteOffset"] + acc.get("byteOffset", 0)
    bytes_each = {("SCALAR", 5125): 4, ("VEC3", 5126): 12}
    size = bytes_each[(acc["type"], acc["componentType"])] * acc["count"]
    require(
        size == view["byteLength"]
        and start % 4 == 0
        and 0 <= start < len(binary)
        and start + size <= len(binary),
        "Invalid buffer bounds",
    )
    return binary[start : start + size]


def export(base):
    parts, _ = load_parts(base)
    step = read_json(base / "step-checks.json")
    require(step["sha256"] == digest(base / (NAME + ".step")), "STEP changed")
    assembly = Model()
    for key, solid in parts.items():
        assembly.geometry(key, solid)
    out = base / (NAME + ".glb")
    figures = assembly.save(out)
    triangles = sum(figures[k.master]["triangles"] for k in INSTANCES)
    write_json(
        base / "glb-checks.json",
        {
            "notice": WARNING,
            "sha256": digest(out),
            "step": step["sha256"],
            "float32Positions": True,
            "angularRad": ANGULAR_RAD,
            "linearMM": LINEAR_MM,
            "byteMatchedAccessors": len(assembly.expected),
            "masters": figures,
            "assembledTriangles": triangles,
        },
    )
    print(f"Verified {len(INSTANCES)} nodes, {triangles} triangles")
