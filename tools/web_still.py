"""Render one tight, see-through still of a prop for docs/generations.

blender -b --factory-startup -P tools/web_still.py -- model.glb docs/generations/props/<prop>-gen<number>-still.webp <turn>
<turn> is the starting angle in degrees, the same number the page uses for that prop.
"""
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

src, out, turn = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(Path(src).resolve()))
bpy.context.view_layer.update()
sc = bpy.context.scene


def points():
    return [o.matrix_world @ v.co for o in sc.objects if o.type == "MESH" for v in o.data.vertices]


# Center the prop and make its longest side 2 units.
pts = points()
lo, hi = [Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max)]
fit = Matrix.Scale(2 / max(hi - lo), 4) @ Matrix.Translation(-(lo + hi) / 2)
for o in [o for o in sc.objects if o.parent is None]:
    o.matrix_world = fit @ o.matrix_world

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = .75

a, e = math.radians(float(turn)), math.radians(18)
view = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
cam.data.angle = math.radians(30)
cam.location = view * (hi - lo).length / max(hi - lo) / math.sin(math.radians(15))
cam.rotation_euler = view.to_track_quat("Z", "Y").to_euler()
sc.collection.objects.link(cam)
sc.camera = cam
bpy.context.view_layer.update()
for offset, watts, size in [((-2.5, 2.5, 1), 260, 2.5), ((3, .5, 0), 90, 3)]:
    data = bpy.data.lights.new("l", "AREA")
    data.energy, data.size = watts, size
    lamp = bpy.data.objects.new("l", data)
    sc.collection.objects.link(lamp)
    lamp.location = cam.matrix_world.to_3x3() @ Vector(offset) + view * 3.2
    lamp.rotation_euler = lamp.location.to_track_quat("Z", "Y").to_euler()

r = sc.render
r.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = 32, True
r.film_transparent = True
sc.view_settings.view_transform = "Standard"
r.resolution_x = r.resolution_y = 1000
# Keep only the part of the frame the prop covers, and make its longest side about 560 pixels.
seen = [world_to_camera_view(sc, cam, p) for p in points()]
x0, x1, y0, y1 = (f(q[i] for q in seen) for i in (0, 1) for f in (min, max))
r.use_border = r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 - .004, x1 + .004, y0 - .004, y1 + .004
r.resolution_percentage = max(1, round(56 / max(x1 - x0, y1 - y0)))
r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.quality = "WEBP", "RGBA", 86
r.filepath = str(Path(out).resolve())
bpy.ops.render.render(write_still=True)
