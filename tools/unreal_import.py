"""Import a prop exported by export_unreal.py into the open Unreal project. Runs inside Unreal's own Python.

    UnrealEditor-Cmd.exe Project.uproject -run=pythonscript -script="tools/unreal_import.py exported_folder" -AllowCommandletRendering

Makes /Game/Everclay/<name>: textures with the right settings, one material, one static mesh per part.
Then it measures what Unreal really has and writes unreal_check.json next to the exported files.
"""
import json, pathlib, sys
import unreal

folder = pathlib.Path(sys.argv[1]).resolve(); info = json.loads((folder / 'parts.json').read_text(encoding='utf-8'))
name = info['name']; home = f'/Game/Everclay/{name}'; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()


def bring(file, label):
    task = unreal.AssetImportTask()
    for k, v in dict(filename=str(folder / file), destination_path=home, destination_name=label, automated=True, replace_existing=True, save=True).items():
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task]); return [str(p) for p in task.get_editor_property('imported_object_paths')]


# textures: only the base color is a picture for the eye, the rest are numbers
textures = {}
for kind, file in info['maps'].items():
    bring(file, f'T_{name}_{kind}'); t = lib.load_asset(f'{home}/T_{name}_{kind}'); textures[kind] = t
    t.set_editor_property('srgb', kind == 'basecolor')
    if kind == 'normal':
        t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property('flip_green_channel', True)
    elif kind != 'basecolor':
        t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
    lib.save_loaded_asset(t)

mat_path = f'{home}/M_{name}'
if lib.does_asset_exist(mat_path): lib.delete_asset(mat_path)
mat = tools.create_asset(f'M_{name}', home, unreal.Material, unreal.MaterialFactoryNew()); ed = unreal.MaterialEditingLibrary; P = unreal.MaterialProperty; S = unreal.MaterialSamplerType
for i, (kind, prop, out, sampler) in enumerate((('basecolor', P.MP_BASE_COLOR, 'RGB', S.SAMPLERTYPE_COLOR), ('metallic', P.MP_METALLIC, 'R', S.SAMPLERTYPE_MASKS), ('roughness', P.MP_ROUGHNESS, 'R', S.SAMPLERTYPE_MASKS),
                                                ('normal', P.MP_NORMAL, 'RGB', S.SAMPLERTYPE_NORMAL), ('ao', P.MP_AMBIENT_OCCLUSION, 'R', S.SAMPLERTYPE_MASKS))):
    n = ed.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -400, i * 260); n.set_editor_property('texture', textures[kind]); n.set_editor_property('sampler_type', sampler)
    assert ed.connect_material_property(n, out, prop), kind
ed.recompile_material(mat); lib.save_loaded_asset(mat)

check = dict(engine=unreal.SystemLibrary.get_engine_version(), parts=[], faults=[]); sm = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for f in info['files']:
    label = f['file'][:-4]; made = bring(f['file'], label)
    found = [p for p in lib.list_assets(home) if p.split('.')[-1] == label and isinstance(lib.load_asset(p), unreal.StaticMesh)]
    if not found: check['faults'].append(f'{label}: not imported, got {made}'); continue
    mesh = lib.load_asset(found[0])
    for i in range(len(mesh.get_editor_property('static_materials'))): mesh.set_material(i, mat)
    nanite = mesh.get_editor_property('nanite_settings'); nanite.set_editor_property('enabled', False); mesh.set_editor_property('nanite_settings', nanite)      # 5.9 switches it on by itself; low-poly parts don't need it, and it hides the real triangle count
    lib.save_loaded_asset(mesh)
    b = mesh.get_bounding_box(); size = [round(getattr(b.max, a) - getattr(b.min, a), 4) for a in 'xyz']; geo = mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    shapes = {k: len(geo.get_editor_property(k)) for k in ('convex_elems', 'box_elems', 'sphere_elems', 'sphyl_elems')}
    row = dict(part=label, size_cm=size, expected_cm=f['size_cm'], triangles=mesh.get_num_triangles(0), collision=shapes, expected_collision=f['collision_shapes'], materials=len(mesh.get_editor_property('static_materials')), uv_sets=sm.get_num_uv_channels(mesh, 0) if sm else 'not readable in this mode')
    check['parts'].append(row)
    if max(abs(a - c) for a, c in zip(size, f['size_cm'])) > .02: check['faults'].append(f'{label}: size {size}, expected {f["size_cm"]}')
    if row['triangles'] != f['triangles']: check['faults'].append(f"{label}: {row['triangles']} triangles, expected {f['triangles']}")
    if sum(shapes.values()) != f['collision_shapes']: check['faults'].append(f"{label}: collision {shapes}, expected {f['collision_shapes']} shapes")
check['textures'] = {k: dict(size=[t.blueprint_get_size_x(), t.blueprint_get_size_y()], srgb=t.get_editor_property('srgb'), flip_green=t.get_editor_property('flip_green_channel')) for k, t in textures.items()}
check['assets'] = [str(p) for p in lib.list_assets(home)]; check['pass'] = not check['faults']
(folder / 'unreal_check.json').write_text(json.dumps(check, indent=1)); unreal.log('EVERCLAY ' + json.dumps(check))
