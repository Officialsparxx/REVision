"""Check the independent Regal GLB in Blender, using the built-in glTF importer."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

directory = Path(sys.argv[-1]).resolve()
stem = directory / "Regal-GS-1997-Study"
meta = json.loads(stem.with_suffix(".json").read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
result = bpy.ops.import_scene.gltf(
    filepath=str(stem.with_suffix(".glb")), merge_vertices=False, import_shading="NORMALS"
)
assert result == {"FINISHED"}
bpy.context.view_layer.update()
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
assert {o.name for o in meshes} == {row["part"] for row in meta["rows"]}
faces = sum(len(o.data.polygons) for o in meshes)
vertices = sum(len(o.data.vertices) for o in meshes)
assert faces == sum(row["t"] for row in meta["rows"])
assert vertices == meta["nativeSurfaces"]["vertices"]
low, high = np.full(3, np.inf), np.full(3, -np.inf)
pos = {}
for obj in meshes:
    if obj.name.startswith("mirror"):
        continue
    a = np.empty(3 * len(obj.data.vertices), dtype="f")
    obj.data.vertices.foreach_get("co", a)
    m = np.asarray(obj.matrix_world)
    p = (a.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) * 1000
    lo, hi = p.min(axis=0), p.max(axis=0)
    pos[obj.name] = (hi + lo) / 2
    low, high = np.minimum(low, lo), np.maximum(high, hi)
np.testing.assert_allclose(high - low, np.array([72.7, 196.2, 56.6]) * 25.4, atol=0.25, rtol=0)
for side in ("L", "R"):
    np.testing.assert_allclose(
        pos["rearAlloy." + side][1] - pos["frontAlloy." + side][1], 109 * 25.4, atol=0.03, rtol=0
    )
for axle, track in (("front", 62), ("rear", 61.3)):
    np.testing.assert_allclose(
        pos[axle + "Tire.L"][0] - pos[axle + "Tire.R"][0], track * 25.4, atol=0.03, rtol=0
    )
assert pos["fuel"][0] > 0 and pos["tips"][0] < 0
print("Imported", len(meshes), "parts,", vertices, "vertices and", faces, "triangles.")
print("Bounds excluding mirrors (mm)", high - low, "and both wheelbases and tracks checked.")


def surface(name, material=None):
    obj = bpy.data.objects[name]
    mesh = obj.data
    vertices = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    faces = [
        tuple(f.vertices)
        for f in mesh.polygons
        if material is None or mesh.materials[f.material_index].name == material
    ]
    assert faces, (name, material)
    return BVHTree.FromPolygons(vertices, faces)


def visible_intersections():
    # A narrow check for exposed reflections and clipping. The housing
    # surrounds, seals and seams deliberately intersect their parent skins.
    for suffix in (".L", ".R"):
        for cover, internals in [
            ("headlamp.cover", ("headlamp.corner", "headlamp.indicator", "headlamp.inner", "headlamp.outer")),
            ("mirrorGlass", ("mirrorCap", "mirrorFoot", "mirrorBezel")),
        ]:
            lens = surface(cover + suffix)
            for part in internals:
                assert not lens.overlap(surface(part + suffix)), (cover, part, suffix)
        fog = "fog" + suffix
        assert not surface(fog, "lens").overlap(surface(fog, "polished")), fog
        for door in ("frontDoor", "rearDoor"):
            assert not surface(door + suffix).overlap(surface(door + "Strip" + suffix)), (door, suffix)


visible_intersections()
bpy.ops.wm.open_mainfile(filepath=str(stem.with_suffix(".blend")))
visible_intersections()
print("Mirror glass, headlight and fog lamp internals, and side moldings passed on both sides in both files.")
