"""Blender -b --factory-startup --python-exit-code 1 --python tests/malibu_import.py -- <export-directory>"""

import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vehicles" / "mal14"))
from native import STEM, finish, read


def verify(directory):
    table, rows = read(directory)
    for app in table["applications"]:
        code = app["code"]
        path = directory / "GLB" / (STEM + "-" + code + "-Visual-Study.glb")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if "FINISHED" not in bpy.ops.import_scene.gltf(
            filepath=str(path), merge_vertices=False, import_pack_images=False, loglevel=50
        ):
            raise ValueError("Import failed")
        bpy.context.view_layer.update()
        source = defaultdict(list)
        for r, p, f in rows:
            key = finish(r, app)
            if key:
                _, part, layer = r["group"].split("|")
                source[part].append((p, r["t"], key, table["layers"][layer]))
        count = 0
        for obj in bpy.context.scene.objects:
            if obj.type == "EMPTY":
                continue
            if obj.type != "MESH" or not obj.matrix_world.is_identity:
                raise ValueError(obj.name)
            mesh = obj.data
            pieces = source.pop(obj.name)
            original = np.vstack([p for p, _, _, _ in pieces])
            xyz = (original * 0.001).astype(np.float32)
            positions = np.empty((len(mesh.vertices), 3), dtype=np.float32)
            mesh.vertices.foreach_get("co", positions.ravel())
            if not np.array_equal(positions, xyz):
                # Importer may sort new vertices by their first indexed use.
                if not np.array_equal(positions[np.lexsort(positions.T)], xyz[np.lexsort(xyz.T)]):
                    raise ValueError("Changed coordinates " + obj.name)
            if (
                len(mesh.polygons) != sum(n for _, n, _, _ in pieces)
                or len(mesh.loops) != len(mesh.polygons) * 3
            ):
                raise ValueError("Changed triangle count on " + obj.name)
            if obj.parent.name != pieces[0][3] or set(m.name for m in mesh.materials) != {
                k for _, _, k, _ in pieces
            }:
                raise ValueError("Wrong layer or materials " + obj.name)
            count += len(mesh.polygons)
        if count != app["selectedFaces"] or source:
            raise ValueError("Incomplete import " + code)
        print(
            code,
            "imported with original metre positions,",
            count,
            "triangles, correct layers and materials",
            flush=True,
        )


if __name__ == "__main__":
    verify(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
