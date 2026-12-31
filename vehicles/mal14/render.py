"""Optional unsaved studio for the Blender scenes. Never modifies the stock file.

blender -b --factory-startup --python-exit-code 1 --python vehicles/mal14/render.py -- <directory> <new.png> [--code 1LS] [--angle 43]
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

CENTER = Vector((0, 1.444, 0.385))


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Roughness"].default_value = roughness
    return mat


def light(location, power, width, height, color, at=CENTER):
    bpy.ops.object.light_add(type="AREA", location=location)
    panel = bpy.context.object
    panel.data.shape = "RECTANGLE"
    panel.data.size = width
    panel.data.size_y = height
    panel.data.energy = power
    panel.data.color = color
    panel.rotation_euler = (Vector(at) - panel.location).to_track_quat("-Z", "Y").to_euler()
    return panel


def studio(scene, road, samples):
    scene.render.engine = "CYCLES"
    settings = bpy.context.preferences.addons["cycles"].preferences
    try:
        settings.compute_device_type = "OPTIX"
        devices = settings.get_devices_for_type("OPTIX")
        if any(d.type == "OPTIX" for d in devices):
            for d in devices:
                d.use = d.type == "OPTIX"
            scene.cycles.device = "GPU"
    except (ValueError, TypeError, RuntimeError):
        scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.adaptive_min_samples = min(samples, 32)
    scene.cycles.adaptive_threshold = 0.009
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.use_denoising = True
    scene.cycles.sample_clamp_indirect = 6
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 28
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.32
    world = bpy.data.worlds.new("Twilight")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.105, 0.144, 0.205, 1)
    warm, neutral, cool = (1, 0.948, 0.855), (1, 1, 1), (0.74, 0.855, 1)
    light((5.5, 0.75, 3.65), 608, 7.8, 1.08, warm)
    light((-5, 2.45, 3.85), 669, 8.8, 1.32, cool)
    light((0, -5, 2.66), 236, 5.1, 0.65, neutral)
    light((0, 6.1, 4.28), 467, 6.9, 0.92, neutral)
    light((0.7, 1.45, 6.93), 372, 6.5, 4.5, neutral)
    light((-0.6, -0.2, 4.8), 85, 2.7, 0.27, cool, (-1, -1, 0))
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 1, road - 0.0002))
    floor = bpy.context.object
    floor.data.materials.append(material("Seamless", (0.246, 0.266, 0.291), 0.35))


def place_camera(scene, objects, options):
    a, e = map(math.radians, (options.angle, options.elevation))
    target = CENTER.copy()
    target.y -= 0.32 * math.cos(a)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    bpy.ops.object.camera_add(location=target + options.distance * direction)
    camera = bpy.context.object
    scene.camera = camera
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    # Frame actual vertices in the selected pose, including wheel pivots.
    projection = camera.matrix_world.inverted()
    low, high = np.full(2, np.inf), np.full(2, -np.inf)
    for obj in objects:
        m = np.array(projection @ obj.matrix_world)
        p = np.empty((len(obj.data.vertices), 3), np.float32)
        obj.data.vertices.foreach_get("co", p.ravel())
        q = p @ m[:3, :3].T + m[:3, 3]
        xy = q[:, :2] if options.ortho else q[:, :2] / -q[:, 2:3]
        low = np.minimum(low, xy.min(axis=0))
        high = np.maximum(high, xy.max(axis=0))
    height = scene.render.resolution_y / scene.render.resolution_x
    span = high - low
    width = max(span[0] / 0.846, span[1] / (height * 0.672))
    if options.ortho:
        camera.data.type = "ORTHO"
        camera.data.ortho_scale = width
    else:
        camera.data.lens = camera.data.sensor_width / width
    camera.data.shift_x = (low[0] + high[0]) / 2 / width
    camera.data.shift_y = (low[1] + high[1]) / 2 / width + 0.043 * height
    return camera


def font(bold=False):
    for candidate in (
        Path(os.environ.get("WINDIR", "")) / "Fonts" / ("segoeuib.ttf" if bold else "segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ):
        if candidate.is_file():
            return bpy.data.fonts.load(str(candidate))
    return None


def labels(scene, cam, app, shade):
    frame = np.array(cam.data.view_frame(scene=scene))
    if cam.data.type == "PERSP":
        frame = frame / -frame[:, 2:3]
    left, bottom, _ = frame.min(0)
    width, height, _ = np.ptp(frame, axis=0)
    fonts = [font(), font(True)]
    ivory = (3.82, 4.04, 4.68)
    orange = (4.12, 0.796, 0.23)
    ink = (0.007, 0.014, 0.022)

    def line(body, x, y, size, tint, bold=False, right=False):
        shape = bpy.data.curves.new("Label", "FONT")
        shape.body = body
        shape.align_x = "RIGHT" if right else "LEFT"
        shape.align_y = "TOP_BASELINE"
        if fonts[bold]:
            shape.font = fonts[bold]
        label = bpy.data.objects.new("Caption", shape)
        scene.collection.objects.link(label)
        bpy.context.view_layer.update()
        label.scale = (size * height / label.dimensions.y,) * 3
        label.parent = cam
        label.location = (left + x * width, bottom + (1 - y) * height, -1)
        for k in (
            "visible_diffuse",
            "visible_glossy",
            "visible_transmission",
            "visible_shadow",
            "visible_volume_scatter",
        ):
            setattr(label, k, False)
        mat = bpy.data.materials.new("Ink")
        mat.use_nodes = True
        tree = mat.node_tree
        emit = tree.nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = (*tint, 1)
        tree.links.new(emit.outputs[0], tree.nodes["Material Output"].inputs[0])
        shape.materials.append(mat)

    line("R E V I S I O N      /      U S    S E D A N", 0.041, 0.062, 0.0145, orange, True)
    line("2014 Chevrolet Malibu", 0.04, 0.124, 0.047, ivory, True)
    line(app["target"]["trim"], 0.96, 0.082, 0.029, ivory, True, True)
    line(shade, 0.96, 0.128, 0.018, ivory, False, True)
    line("BODY AND CABIN STUDY     /     LOW CONFIDENCE", 0.04, 0.953, 0.016, ink, True)
    line(
        "P" + app["target"]["tire"] + "     /     " + app["target"]["engine"],
        0.96,
        0.953,
        0.017,
        ink,
        True,
        True,
    )


def render(options):
    out = options.output.resolve()
    if out.exists():
        raise FileExistsError(out)
    folder = options.directory.resolve()
    info = json.loads((folder / "Malibu-2014.json").read_text(encoding="utf8"))
    app = next(a for a in info["applications"] if a["code"] == options.code)
    bpy.ops.wm.open_mainfile(filepath=str(folder / "Malibu-2014-All-Visual-Study.blend"), load_ui=False)
    scene = next(s for s in bpy.data.scenes if s["code"] == options.code)
    if scene["geometrySha256"] != info["geometrySha256"] or scene["revision"] != info["revision"]:
        raise ValueError("Wrong Blender file")
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    objects = [obj for obj in scene.objects if obj.type == "MESH"]
    shade, _, rgb, metal, rough = app["swatches"][options.paint]
    paint = bpy.data.materials[options.code + " | Body paint"]
    bsdf = paint.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    scene.render.resolution_x = options.width
    scene.render.resolution_y = round(options.width * options.ratio)
    studio(scene, -info["estimatedMM"]["hubHeight"] / 1000, options.samples)
    camera = place_camera(scene, objects, options)
    labels(scene, camera, app, shade)
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True, scene=scene.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--code", default="1LS")
    parser.add_argument("--angle", type=float, default=44)
    parser.add_argument("--elevation", type=float, default=10)
    parser.add_argument("--paint", type=int, default=0)
    parser.add_argument("--distance", type=float, default=10.5)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--ratio", type=float, default=0.565)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--ortho", action="store_true")
    render(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
