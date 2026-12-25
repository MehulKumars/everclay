"""Take matching pictures of a finished 3D model: front, left, back, right, top, bottom, and one normal photo angle.

    blender -b --factory-startup -P tools/six_sides.py -- model.glb out_folder [name] [picture size]

The six sides share one light, one distance and one lens, so they agree with each other. That is what tools that take
several pictures need, and what pictures from the web rarely offer. Writes the pictures, truth.glb and info.json.

"left" is the prop's OWN left, as if it were a person facing you, so in the front picture it is on your right-hand side.
Pixal3D means the same (its left camera sits at 90 degrees, on +X). Mixing the two up gives the tool a mirrored prop.
"""
import bpy, json, math, pathlib, sys
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
model, out = pathlib.Path(args[0]).resolve(), pathlib.Path(args[1]).resolve(); name = args[2] if len(args) > 2 else model.stem; SIZE = int(args[3]) if len(args) > 3 else 1024
LENS, FILL = 20, 1.1                                                   # degrees, and room around the prop: what Pixal3D's side views expect
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(model)); bpy.context.view_layer.update(); scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
assert meshes, 'no mesh in this file'

corners = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
low, high = [Vector([f(c[i] for c in corners) for i in range(3)]) for f in (min, max)]
mid = (low + high) / 2; size = high - low
for o in scene.objects:
    if o.parent is None: o.matrix_world = Matrix.Translation(-mid) @ o.matrix_world
bpy.context.view_layer.update()

world = bpy.data.worlds.new('even'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .8
def lamp(at, watts, side):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = watts * reach ** 2; d.size = side * reach; o = bpy.data.objects.new('l', d); scene.collection.objects.link(o)
    o.location = Vector(at) * reach; o.rotation_euler = (-o.location).to_track_quat('-Z', 'Y').to_euler()
reach = size.length; lamp((-1.2, -1.6, 1.7), 22, 1.2); lamp((1.6, 1.2, 1.0), 9, 1.6)

scene.render.engine = 'CYCLES'; scene.cycles.samples = 32; scene.cycles.use_denoising = True; scene.cycles.device = 'CPU'
scene.render.resolution_x = scene.render.resolution_y = SIZE; scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'; scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam


def aim(direction, lens, dist, up=(0, 0, 1)):
    back = Vector(direction).normalized(); right = Vector(up).cross(back).normalized(); cam.data.angle = math.radians(lens)
    cam.matrix_world = Matrix.Translation(back * dist) @ Matrix((right, back.cross(right), back)).transposed().to_4x4()
    cam.data.clip_start = dist / 100; cam.data.clip_end = dist * 10; bpy.context.view_layer.update()

def shoot(file, *how):
    aim(*how); scene.render.filepath = str(out / f'{file}.png'); bpy.ops.render.render(write_still=True)


SIDES = dict(front=((0, -1, 0),), left=((1, 0, 0),), back=((0, 1, 0),), right=((-1, 0, 0),), top=((0, 0, 1), (0, 1, 0)), bottom=((0, 0, -1), (0, 1, 0)))
far = max(size) / 2 * FILL / math.tan(math.radians(LENS) / 2)            # one distance for all six, so every side has the same scale
points = [c - mid for c in corners[::max(1, len(corners) // 20000)]]
def widest():
    worst = 0
    for d, *up in SIDES.values():
        aim(d, LENS, far, *up)
        for c in points: x, y, _ = world_to_camera_view(scene, cam, c); worst = max(worst, abs(x - .5), abs(y - .5))
    return worst
while widest() > .49: far *= 1.03                                        # a boxy prop would be cut off at the edges: step back, for all sides alike
for side, (d, *up) in SIDES.items(): shoot(side, d, LENS, far, *up)
a, e = math.radians(-35), math.radians(18); shoot('photo', (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)), 35, size.length / 2 / math.sin(math.radians(35) / 2) * 1.02)

bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in meshes]
bpy.ops.export_scene.gltf(filepath=str(out / 'truth.glb'), export_format='GLB', use_selection=True, export_yup=True)
tris = 0
for o in meshes: o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
(out / 'info.json').write_text(json.dumps(dict(name=name, size_cm=[round(v * 100, 2) for v in size], triangles=tris, separate_meshes=len(meshes), sides=[*SIDES], lens_deg=LENS, distance_in_prop_sizes=round(far / max(size), 3)), indent=1))
print('SIX_SIDES', name, [round(v * 100, 1) for v in size], tris)
