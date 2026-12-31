"""Open the lossless study directly in Blender without an intermediate triangulation.

blender -b --factory-startup --python-exit-code 1 --python vehicles/reg97/blender.py -- DIRECTORY
"""

import gzip
import json
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import bpy
import numpy as np

STEM = "Regal-GS-1997-Study"


def source(directory):
    """Independent reader of the single-frame f64 format in this study."""
    info = json.loads((directory / (STEM + ".json")).read_text(encoding="utf-8"))
    if (
        info["revision"] not in ("reg97-gs-study-1", "reg97-gs-study-2", "reg97-gs-study-2.1")
        or info["units"] != "mm"
    ):
        raise ValueError("Unexpected study metadata")
    data = defaultdict(list)
    with gzip.open(directory / (STEM + ".gz"), "rb") as f:
        for row in info["rows"]:
            n, k = row["n"], row["corners"]
            if row["encoding"] != "native-f64-v1" or k not in (3, 4):
                raise ValueError("Unknown native row")
            octets = np.frombuffer(f.read(n * 24), np.uint8).reshape(24, n)
            words = octets.T.copy().view("<u4")
            p = words.cumsum(axis=0, dtype="<u4").view("<f8")
            count = row["t"] // (k - 2)
            indices = np.frombuffer(f.read(4 * count * k), "<u4").reshape(count, k)
            faces = indices.cumsum(axis=0, dtype="<u4")
            ao = f.read(n)
            f.read((-n) % 4)
            if [sha256(buf).hexdigest() for buf in (p, faces, ao)] != row["sha256"] or ao != b"\xff" * n:
                raise ValueError("Unmatched native data for " + row["part"])
            # Blender model coordinates in metres, front hub datum and +Z up.
            data[row["part"]].append(
                (row["material"], (p[:, [0, 2, 1]] * [1, -1, 1] / 1000).astype("<f4"), faces)
            )
        if f.read(1):
            raise ValueError("Trailing native geometry")
    return info, data


def material(name, recipe, opacity):
    m = bpy.data.materials.new(name)
    color, metal, rough = recipe

    def linear(value):
        value = value / 255
        return value / 12.92 if value < 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    m.diffuse_color = tuple(linear(v) for v in bytes.fromhex(color)) + (1.0,)
    m.roughness = rough
    m.metallic = metal
    m.use_nodes = True
    node = m.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = m.diffuse_color
    node.inputs["Metallic"].default_value = metal
    node.inputs["Roughness"].default_value = rough
    if name in ("pearl", "solar", "red", "ruby", "amber", "graphite", "alloy"):
        node.inputs["Coat Weight"].default_value = 0.55 if name != "graphite" else 0.22
        node.inputs["Coat Roughness"].default_value = 0.105
    if name in opacity:
        alpha = opacity[name]
        node.inputs["Alpha"].default_value = alpha
        m.diffuse_color = (*m.diffuse_color[:3], alpha)
        m.surface_render_method = "DITHERED"
    return m


def group(name):
    if "Tire" in name or "Alloy" in name or "Backing" in name:
        return "Wheels"
    if name.startswith(("headlamp", "tailLamp", "grille", "crest", "fog", "reverse", "intake")):
        return "Grille and lighting"
    if "Glass" in name or name.startswith(("backlight", "windscreen", "wipers", "divider", "bPillar")):
        return "Glazing"
    if name.endswith((".liner.L", ".liner.R", ".return.L", ".return.R")) or name.startswith(
        ("tail.return", "floor")
    ):
        return "Visual backing"
    if name.startswith(("mirror", "fuel", "GS", "tips", "key", "fenderScript", "trunkLetters", "trunkLock")):
        return "Exterior details"
    return "Body"


def geometry(pieces):
    verts, indices, sizes, materials = [], [], [], []
    offset = 0
    for i, (_, p, f) in enumerate(pieces):
        verts.append(p)
        indices.append(f.ravel() + offset)
        sizes.append(np.full(len(f), f.shape[1], dtype=np.int32))
        materials.append(np.full(len(f), i, dtype=np.int32))
        offset += len(p)
    pos = np.vstack(verts).ravel()
    polygons = np.concatenate(sizes)
    starts = polygons.cumsum(dtype=np.int32) - polygons
    return pos, np.concatenate(indices).astype(np.int32), starts, np.concatenate(materials)


def verify(parts):
    """Check Blender's saved loop and vertex buffers against every decoded row."""
    if {o.name for o in bpy.data.objects if o.type == "MESH"} != set(parts):
        raise ValueError("Unexpected part list")
    for name, pieces in parts.items():
        ob = bpy.data.objects[name]
        mesh = ob.data
        vertices, indices, starts, materials = geometry(pieces)
        if not ob.matrix_world.is_identity or len(mesh.loops) != len(indices):
            raise ValueError("Unexpected placement or topology for " + name)
        for seq, prop, v in (
            (mesh.vertices, "co", vertices),
            (mesh.loops, "vertex_index", indices),
            (mesh.polygons, "loop_start", starts),
            (mesh.polygons, "material_index", materials),
        ):
            result = np.empty_like(v)
            seq.foreach_get(prop, result)
            if not np.array_equal(v, result):
                raise ValueError(f"Blender changed {name} {prop}")


def build(directory):
    dest = directory / (STEM + ".blend")
    if dest.exists():
        raise FileExistsError(dest)
    info, parts = source(directory)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = (
        "Regal GS | Visual study | Low confidence" if "assessment" in info else "Regal GS | Exterior study"
    )
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    for key in ("scope", "vehicle", "application", "limitations", "revision", "evidence", "origin"):
        scene[key] = info[key]
    scene["axes"] = "X left, Y aft, Z up. Float32 metres, native topology."
    opacity = info.get("opacity", {"lens": 0.34, "rubyLens": 0.57})
    masters = {k: material(k, v, opacity) for k, v in info["palette"].items()}
    for k, v in info.get("assessment", {}).items():
        scene["assessment." + k] = v
    collections = {}
    for name, pieces in parts.items():
        category = group(name)
        if category not in collections:
            collections[category] = bpy.data.collections.new(category)
            scene.collection.children.link(collections[category])
        p, f, starts, materials = geometry(pieces)
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(len(p) // 3)
        mesh.loops.add(len(f))
        mesh.polygons.add(len(starts))
        mesh.vertices.foreach_set("co", p)
        mesh.loops.foreach_set("vertex_index", f)
        mesh.polygons.foreach_set("loop_start", starts)
        for label, _, _ in pieces:
            mesh.materials.append(masters[label])
        mesh.polygons.foreach_set("material_index", materials)
        mesh.polygons.foreach_set("use_smooth", np.ones(len(starts), bool))
        mesh.update(calc_edges=True)
        obj = bpy.data.objects.new(name, mesh)
        collections[category].objects.link(obj)
    # Keep the review file free of helper meshes, scripts, cameras and lighting.
    from mathutils import Vector

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.shading.cavity_type = "BOTH"
                space.clip_start = 0.005
                if space.region_3d is not None:
                    view = space.region_3d
                    view.view_location = (0.0, 1.404, 0.389)
                    view.view_rotation = Vector((-7, 5.5, -1.6)).to_track_quat("-Z", "Y")
                    view.view_distance = 6.25
    bpy.context.view_layer.update()
    verify(parts)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    verify(parts)
    print("Reopened", len(parts), "named parts with identical float32 positions and native polygon order.")


if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
