"""Turn a prop made by build_blueprint.py into Unreal files: one FBX per different part, with simple collision shapes.

    blender -b --factory-startup -P tools/export_unreal.py -- blueprints/wooden_train.json built_folder out_folder

Reads <name>.glb from built_folder. Writes SM_<name>_<part>.fbx files, copies the maps, and writes parts.json, which says
where each part goes, what it hangs on, and which parts turn. Lengths in parts.json are centimetres, as in Unreal.
Collision comes from the blueprint: one convex shape per listed part, or the boxes under "collision" if a group has them.
"""
import bpy, bmesh, json, math, pathlib, shutil, sys
from mathutils import Matrix, Vector

plan_path, built, out = [pathlib.Path(a).resolve() for a in sys.argv[sys.argv.index('--') + 1:][:3]]
plan = json.loads(plan_path.read_text(encoding='utf-8')); name = plan['name']; CM = .01
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(built / f'{name}.glb')); bpy.context.view_layer.update()
scene = bpy.context.scene


def circle(r, n=64):                                               # sides of a wheel's collision shape: 32 rolls clearly shorter, 128 creeps on a flat track
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def points(part):
    """Corner points of a blueprint part, without its bevel or holes, relative to the group's own origin."""
    kind = part['shape']; at = Vector(part['at'])
    if kind in ('box', 'wedge'):
        x, y, z = [v / 2 for v in part['size']]; slope = part.get('slope', 0) if kind == 'wedge' else 0
        P = [Vector((sx * x + (slope if sx < 0 and sz > 0 else 0), sy * y, sz * z)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    elif kind == 'cylinder':
        h = part['length'] / 2; order = {'x': lambda a, b, l: (l, a, b), 'y': lambda a, b, l: (a, l, b), 'z': lambda a, b, l: (a, b, l)}[part['axis']]
        P = [Vector(order(a, b, l)) for a, b in circle(part['r'], 16) for l in (-h, h)]
    elif kind == 'roof':
        l, w, h = part['size']; edge = h * .42
        P = [Vector((x, y, z)) for x in (-l / 2, l / 2) for y, z in [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(math.pi * i / 8), edge + (h - edge) * math.sin(math.pi * i / 8)) for i in range(9)]]
    else:
        return None                                                  # painted lines need no collision
    return [(p + at) * CM for p in P]


def hull(label, P):
    bm = bmesh.new(); [bm.verts.new(p) for p in P]
    res = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=list({g for g in res['geom_interior'] + res['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); d = bpy.data.meshes.new(label); bm.to_mesh(d); bm.free()
    o = bpy.data.objects.new(label, d); scene.collection.objects.link(o); return o


groups = {c['name']: g for g in plan['groups'] for c in g.get('copies', [dict(name=g['name'])])}
objects = [o for o in scene.objects if o.type == 'MESH']; files = {}; parts = []
for o in sorted(objects, key=lambda o: (o.parent is not None, o.name)):
    turning = o.parent is not None
    g = groups[o.parent.name if turning else o.name]
    key = o.data.name
    if key not in files:
        label = f"SM_{name}_" + (f"Wheel_{sum(f['turns'] for f in files.values()) + 1}" if turning else o.name)
        if turning:
            w = g['wheels']; hulls = [[Vector((a, l, b)) * CM for a, b in circle(w['r']) for l in (-w['width'] / 2, w['width'] / 2)]]
        elif 'collision' in g:
            hulls = [points(dict(shape='box', **c)) for c in g['collision']]
        else:
            hulls = [h for h in map(points, g['parts']) if h]
        copy = bpy.data.objects.new('x', o.data.copy()); scene.collection.objects.link(copy)      # sits at the scene origin: that becomes its turning point
        copy.name = copy.data.name = label; copy.matrix_world = Matrix()
        shapes = [hull(f'UCX_{label}_{i:02d}', h) for i, h in enumerate(hulls)]
        copy.data.calc_loop_triangles(); xs = [v.co.copy() for v in copy.data.vertices]
        bpy.ops.object.select_all(action='DESELECT'); [s.select_set(True) for s in [copy] + shapes]; bpy.context.view_layer.objects.active = copy
        bpy.ops.export_scene.fbx(filepath=str(out / f'{label}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_mesh_modifiers=False, path_mode='STRIP', embed_textures=False, bake_anim=False)
        files[key] = dict(file=f'{label}.fbx', turns=turning, collision_shapes=len(shapes), triangles=len(copy.data.loop_triangles),
                          size_cm=[round((max(p[i] for p in xs) - min(p[i] for p in xs)) / CM, 4) for i in range(3)])
        for s in [copy] + shapes: bpy.data.objects.remove(s)
    t = o.matrix_world.translation / CM; yaw = math.degrees(o.matrix_world.to_euler().z)
    parts.append(dict(name=o.name, mesh=files[key]['file'][:-4], at_cm=[round(t.x, 4), round(-t.y, 4), round(t.z, 4)], yaw=round(-yaw, 3) % 360,      # Unreal's y points the other way
                      turns_on=o.parent.name if turning else None, axle='y' if turning else None, does=o.get('does', '')))
    if turning: parts[-1]['radius_cm'] = g['wheels']['r']
maps = {}
for kind in ('basecolor', 'roughness', 'metallic', 'normal', 'ao'):
    f = f'{name}_{kind}.png'; shutil.copyfile(built / f, out / f); maps[kind] = f
(out / 'parts.json').write_text(json.dumps(dict(name=name, normal_map='OpenGL, flip green for Unreal', maps=maps, files=list(files.values()), parts=parts), indent=1))
print('EXPORTED', len(files), 'files for', len(parts), 'parts', json.dumps(list(files.values())))
