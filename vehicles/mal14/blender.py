"""Build the editable stock-appearance study in Blender 4.5.

blender -b --factory-startup --python-exit-code 1 --python vehicles/mal14/blender.py -- <directory> [--only 1LS]
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from native import STEM, finish, read  # noqa: E402

GUIDE = """REVision    /    US 2014 Chevrolet Malibu
Body and cabin study    ·    Low confidence

Start with the retail LS. Use the Scene menu for each included configuration.
In the Outliner, collections follow the Garage layers. L is driver side.
Use the eye icons to isolate panels. Select a wheel's axle empty to move its
tire, rim and trim together. X rolls the wheel and Z turns the entire group.
This is for posing. The loaded tire patch and the suspension do not animate.
The pivot is the nominal wheel center, with no scrub radius or alignment model.

Save a new working copy first. Object transforms and the body paint are local
to each scene. Other materials and mesh data are shared across scenes.
Before changing just one shape, make its object data single-user. Use the
object's custom properties to identify its original part and review limits.

One unit is a metre. The origin lies midway between the front wheel centers.
X is left, Y aft and Z up. Source coordinates are in millimetres. This file
stores float32 metres and preserves all source faces, including quads.
The Garage GLBs triangulate quads in place. Surface smoothing is for display.

Open estimated surfaces for visual experiments. Hidden structure, closure
motion, clearance and physical fit remain unknown. No engineering tolerances.
See docs/malibu.md and the selected Evidence JSON for provenance and limits.
"""


def paint(key, recipe, name=None):
    color, metal, rough, alpha = recipe
    mat = bpy.data.materials.new(name or key)
    mat["finish"] = key
    mat.diffuse_color = (*color, alpha)
    mat.metallic = metal
    mat.roughness = rough
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Metallic"].default_value = metal
    node.inputs["Roughness"].default_value = rough
    if alpha < 1:
        node.inputs["Alpha"].default_value = alpha
        mat.surface_render_method = "DITHERED"
    if key in ("review.pearl", "review.solar", "review.sun", "review.ruby", "review.black"):
        node.inputs["Coat Weight"].default_value = 0.52
        node.inputs["Coat Roughness"].default_value = 0.105
    return mat


def pivot(table, layer):
    if "Wheel" not in layer:
        return np.zeros(3)
    d = table["nominalMM"]
    front = layer.startswith("front")
    x = d["frontTrack" if front else "rearTrack"] / 2
    return np.array([x if layer.endswith("L") else -x, 0 if front else d["wheelbase"], 0.0])


def arrays(pieces, origin):
    """Store vertices relative to the wheel pivot only for wheel children."""
    positions, loops, corners, slots = [], [], [], []
    offset = 0
    for i, (_, p, f) in enumerate(pieces):
        positions.append((p - origin) * 0.001)
        loops.append(f.ravel() + offset)
        corners.append(np.full(len(f), f.shape[1], dtype=np.int32))
        slots.append(np.full(len(f), i, dtype=np.int32))
        offset += len(p)
    pos = np.vstack(positions).astype(np.float32).ravel()
    counts = np.concatenate(corners)
    return (
        pos,
        np.concatenate(loops).astype(np.int32),
        counts.cumsum(dtype=np.int32) - counts,
        np.concatenate(slots),
    )


def master(part, pieces, origin, palette):
    p, f, starts, slots = arrays(pieces, origin)
    mesh = bpy.data.meshes.new(part)
    if mesh.name != part:
        raise ValueError("Duplicate or shortened mesh name " + part)
    mesh.vertices.add(len(p) // 3)
    mesh.loops.add(len(f))
    mesh.polygons.add(len(starts))
    mesh.vertices.foreach_set("co", p)
    mesh.loops.foreach_set("vertex_index", f)
    mesh.polygons.foreach_set("loop_start", starts)
    for row, _, _ in pieces:
        mesh.materials.append(palette[row["mat"]])
    mesh.polygons.foreach_set("material_index", slots)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(starts), bool))
    mesh.update(calc_edges=True)
    if mesh.validate(verbose=False, clean_customdata=False):
        raise ValueError("Blender repaired " + part)
    return mesh


def scene_name(i, app):
    return f"{i + 1:02}  {app['target']['trim']}  |  Visual study"


def make_scene(i, app, table, parts, meshes, palette):
    scene = bpy.context.scene if not i else bpy.data.scenes.new(scene_name(i, app))
    scene.name = scene_name(i, app)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    for key in ("scope", "limitations", "revision", "origin", "evidence", "geometrySha256"):
        scene[key] = table[key]
    for key in ("code", "vehicle", "configuration", "wheelNote"):
        scene[key] = app[key]
    for k, v in app["assessment"].items():
        scene["assessment." + k] = v
    scene["axes"] = "X left, Y aft, Z up. Float32 metres."
    scene["help"] = "Text Editor > Start here. Shared mesh data. Save a copy before editing."
    scene.display.shading.color_type = "MATERIAL"
    code = app["code"]
    finish_map = dict(palette)
    finish_map["review.pearl"] = paint(
        "review.pearl", table["palette"]["review.pearl"], f"{code} | Body paint"
    )
    groups, controls = {}, {}
    for j, (key, title) in enumerate(table["layers"].items()):
        collection = bpy.data.collections.new(f"{code}  {j + 1:02}  {title}")
        collection["basis"] = app["layerNotes"][key]
        scene.collection.children.link(collection)
        groups[key] = collection
        if "Wheel" in key:
            axle = bpy.data.objects.new(code + " | " + title + " | Pivot", None)
            collection.objects.link(axle)
            axle.empty_display_type = "CIRCLE"
            axle.empty_display_size = 0.21
            axle.location = pivot(table, key) * 0.001
            axle["layer"] = key
            axle["use"] = "Pose only. Nominal center. No steering or suspension constraints."
            controls[key] = axle
    for label, pieces in parts.items():
        _, part, layer = label.split("|")
        finishes = [finish(row, app) for row, _, _ in pieces]
        if not any(finishes):
            continue
        if not all(finishes):
            raise ValueError("Component spans two choices " + label)
        if part not in meshes:
            meshes[part] = master(part, pieces, pivot(table, layer), palette)
        obj = bpy.data.objects.new(code + " | " + part, meshes[part])
        obj["part"] = part
        obj["layer"] = layer
        obj["basis"] = app["layerNotes"][layer]
        obj["option"] = app["equipment"][pieces[0][0]["slot"]]
        groups[layer].objects.link(obj)
        if layer in controls:
            obj.parent = controls[layer]
        for slot, key in zip(obj.material_slots, finishes, strict=True):
            if slot.material != finish_map[key]:
                slot.link = "OBJECT"
                slot.material = finish_map[key]


def set_views():
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "TEXT_EDITOR":
                area.spaces.active.text = bpy.data.texts["Start here"]
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = "MATERIAL"
            space.shading.show_cavity = True
            space.shading.cavity_type = "BOTH"
            space.shading.light = "STUDIO"
            space.clip_start = 0.005
            view = space.region_3d
            if view is not None:
                view.view_location = (0.0, 1.2, 0.41)
                view.view_rotation = Vector((-7.0, 6.2, -2.25)).to_track_quat("-Z", "Y")
                view.view_distance = 6.55


def verify(table, parts, apps):
    """Read back every mesh once. Check all instances, including finish overrides."""
    if len(bpy.data.scenes) != len(apps) or bpy.context.scene["code"] != apps[0]["code"]:
        raise ValueError("Incorrect initial configuration")
    checked = set()
    max_error = 0
    for i, app in enumerate(apps):
        scene = bpy.data.scenes[scene_name(i, app)]
        objects = {o["part"]: o for o in scene.objects if o.type == "MESH"}
        pivots = {o["layer"]: o for o in scene.objects if o.type == "EMPTY"}
        if len(pivots) != 4 or len(scene.objects) != len(objects) + 4 or scene["code"] != app["code"]:
            raise ValueError("Wrong part or control count")
        total = 0
        for label, pieces in parts.items():
            _, name, layer = label.split("|")
            expected = [finish(r, app) for r, _, _ in pieces]
            if not any(expected):
                continue
            obj = objects.pop(name)
            total += len(pieces)
            mesh = obj.data
            if (
                mesh.name != name
                or obj.parent != pivots.get(layer)
                or not obj.matrix_basis.is_identity
                or not obj.matrix_parent_inverse.is_identity
            ):
                raise ValueError("Unexpected placement of " + name)
            origin = pivot(table, layer)
            actual = np.asarray(obj.parent.location) if obj.parent else np.zeros(3)
            if not np.array_equal(actual, (origin * 0.001).astype(np.float32)) or (
                obj.parent and not obj.parent.matrix_basis.to_3x3().is_identity
            ):
                raise ValueError("Wheel placement changed")
            for key, slot in zip(expected, obj.material_slots, strict=True):
                if slot.material["finish"] != key or (
                    key == "review.pearl" and slot.material.name != app["code"] + " | Body paint"
                ):
                    raise ValueError("Wrong finish on " + name)
            if name in checked:
                continue
            checked.add(name)
            p, indices, starts, slots = arrays(pieces, origin)
            if (
                len(mesh.loops) != len(indices)
                or len(mesh.vertices) * 3 != len(p)
                or len(mesh.polygons) != len(slots)
            ):
                raise ValueError("Topology changed on " + name)
            for seq, prop, v in (
                (mesh.vertices, "co", p),
                (mesh.loops, "vertex_index", indices),
                (mesh.polygons, "loop_start", starts),
                (mesh.polygons, "material_index", slots),
            ):
                result = np.empty_like(v)
                seq.foreach_get(prop, result)
                if not np.array_equal(v, result):
                    raise ValueError(f"{name} changed {prop}")
            source = np.vstack([xyz for _, xyz, _ in pieces])
            max_error = max(max_error, float(np.max(np.abs((p.reshape(-1, 3) + actual) * 1000 - source))))
        if objects or total != app["selectedRows"]:
            raise ValueError("Scene selection mismatch " + app["code"])
    if len(checked) != len(bpy.data.meshes) or max_error >= 0.00025:
        raise ValueError("Surplus meshes or excessive coordinate error")
    print(
        f"Checked {len(apps)} scenes, {len(checked)} mesh masters. Max axis rounding {max_error:.8f} mm.",
        flush=True,
    )


def build(directory, only=None):
    dest = directory / (STEM + ("-" + only if only else "-All") + "-Visual-Study.blend")
    if dest.exists():
        raise FileExistsError(dest)
    table, rows = read(directory)
    apps = [a for a in table["applications"] if only is None or a["code"] == only]
    if not apps:
        raise ValueError("Unknown trim or package")
    parts = defaultdict(list)
    for row, p, f in rows:
        parts[row["group"]].append((row, p, f))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.data.texts.new("Start here").write(GUIDE)
    palette = {k: paint(k, v) for k, v in table["palette"].items()}
    meshes = {}
    for i, app in enumerate(apps):
        make_scene(i, app, table, parts, meshes, palette)
    set_views()
    bpy.context.view_layer.update()
    verify(table, parts, apps)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    verify(table, parts, apps)
    print("Reopened", dest.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--only")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    build(args.directory.resolve(), args.only)
