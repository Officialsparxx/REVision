"""Render an inspection view in Blender. Run in a disposable, unsaved scene.

Pass the destination PNG, camera angle, width in pixels and sample count after --.
Nothing added for the studio or the caption is saved into the model.
"""

import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

fs, *args = sys.argv[sys.argv.index("--") + 1 :]
angle = float(args[0]) if args else 49
zoom = int(args[1]) if len(args) > 1 else 1300
count = int(args[2]) if len(args) > 2 else 9
out = Path(fs).resolve()
if out.exists():
    raise FileExistsError(out)
sc = bpy.context.scene
if sc.get("revision") not in ("reg97-gs-study-2", "reg97-gs-study-2.1"):
    raise ValueError("Open the second exterior study in Blender first")
world = bpy.data.worlds.new("seamless")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.094, 0.114, 0.14, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.82
sc.render.engine = "CYCLES"
p = bpy.context.preferences.addons["cycles"].preferences
try:
    p.compute_device_type = "OPTIX"
    for item in p.get_devices_for_type("OPTIX"):
        item.use = item.type == "OPTIX"
    sc.cycles.device = "GPU"
except Exception as e:
    print(e)
sc.cycles.samples = count
sc.cycles.adaptive_threshold = 0.005
sc.cycles.adaptive_min_samples = min(count, 32)
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 5
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 3
sc.cycles.transparent_max_bounces = 8
sc.cycles.sample_clamp_indirect = 8
sc.render.resolution_x = zoom
sc.render.resolution_y = round(zoom * 0.55)
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.29
cent = Vector((0, 1.405, 0.36))


def look(ob, at=cent):
    ob.rotation_euler = (Vector(at) - ob.location).to_track_quat("-Z", "Y").to_euler()


def area(loc, size, s2, power, color=(1, 1, 1), target=cent):
    bpy.ops.object.light_add(type="AREA", location=loc)
    a = bpy.context.object
    a.data.shape = "RECTANGLE"
    a.data.size = size
    a.data.size_y = s2
    a.data.energy = power
    a.data.color = color
    look(a, target)
    return a


area((5.7, 1.7, 3.35), 8.8, 0.98, 450, (1, 0.964, 0.942))
area((-3.6, 1.1, 4), 7.5, 1.1, 570, (0.86, 0.93, 1))
area((0, -5, 3.1), 5.4, 0.88, 210)
area((0.3, 6, 4.5), 6, 1.8, 530)
area((0.1, 1, 6), 6, 5, 258)
a = math.radians(angle)
cameraLoc = cent + Vector((math.sin(a) * 10, -math.cos(a) * 10, 1.81))
bpy.ops.object.camera_add(location=cameraLoc)
cam = bpy.context.object
sc.camera = cam
cam.data.lens = 65
look(cam, (0.03, 1.20 if abs(angle) < 90 else 1.66, 0.385))
bpy.ops.mesh.primitive_plane_add(size=1000, location=(0, 1, -0.3301))
mat = bpy.data.materials.new("studio")
mat.use_nodes = True
nd = mat.node_tree.nodes["Principled BSDF"]
nd.inputs["Base Color"].default_value = (0.272, 0.292, 0.319, 1)
nd.inputs["Roughness"].default_value = 0.34
nd.inputs["Emission Color"].default_value = (0.665, 0.68, 0.72, 1)
nd.inputs["Emission Strength"].default_value = 0.041
bpy.context.object.data.materials.append(mat)


# Vector lettering in the camera plane stays out of reflections and shadows.
# Scale by measured line height so a fallback font can use the same layout.
def studio_font(bold):
    fonts = [
        Path(os.environ.get("WINDIR", "")) / "Fonts" / ("segoeuib.ttf" if bold else "segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
    ]
    for f in fonts:
        if f.is_file():
            return bpy.data.fonts.load(str(f))
    return None


fonts = [studio_font(False), studio_font(True)]


def caption(body, x, y, height, color, bold=False, right=False):
    lettering = bpy.data.curves.new("Inspection label", "FONT")
    lettering.body = body
    if fonts[bold]:
        lettering.font = fonts[bold]
    lettering.align_x = "RIGHT" if right else "LEFT"
    lettering.align_y = "TOP_BASELINE"
    label = bpy.data.objects.new("Caption", lettering)
    sc.collection.objects.link(label)
    bpy.context.view_layer.update()
    width = cam.data.sensor_width / cam.data.lens
    ratio = sc.render.resolution_y / sc.render.resolution_x
    scale = width * ratio * height / label.dimensions.y
    label.parent = cam
    label.scale = (scale,) * 3
    label.location = (width * (x - 0.5), width * ratio * (0.5 - y), -1)
    label.visible_glossy = label.visible_diffuse = label.visible_shadow = label.visible_transmission = False
    mat = bpy.data.materials.new("Caption")
    mat.use_nodes = True
    tree = mat.node_tree
    lighting = tree.nodes.new("ShaderNodeEmission")
    lighting.inputs["Color"].default_value = (*color, 1)
    tree.links.new(lighting.outputs[0], tree.nodes["Material Output"].inputs[0])
    lettering.materials.append(mat)


white = (3.8, 4.2, 4.7)
accent = (3.3, 0.73, 0.23)
version = sc["revision"].rsplit("-", 1)[-1]
caption("REVision    /    EXTERIOR STUDY    0" + version, 0.045, 0.075, 0.016, accent, True)
caption("1997½  Buick Regal GS", 0.044, 0.144, 0.048, white, True)
caption("Accuracy    " + sc["assessment.accuracy"], 0.954, 0.081, 0.022, white, True, True)
caption("Confidence    " + sc["assessment.confidence"], 0.954, 0.137, 0.023, accent, True, True)
sc.render.filepath = str(out)
bpy.ops.render.render(write_still=True)
