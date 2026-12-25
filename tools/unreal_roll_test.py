"""Do the wheels really turn? Put an imported prop in a new Unreal level, switch physics on, and measure.

    UnrealEditor.exe Project.uproject -UseFixedTimeStep -FPS=60 -ExecCmds="py tools/unreal_roll_test.py exported_folder [defaults]"

rest    the whole prop on its own static part (the track) must stand still
roll    the moving parts alone on a gentle slope must roll without sliding
locked  the same with every axle locked must NOT roll, or the test itself is wrong
ball    a plain ball on the same slope must cover the distance school physics gives, or Unreal's settings are in the way

Unreal makes things under about 40 cm across harder to spin, so that tiny physics stays calm ("inertia conditioning"). A toy then
covers about a quarter of the distance it should. This test turns that off on the moving parts only; add "defaults" at the end
to see Unreal's own behaviour. In the editor it is the part's checkbox Physics > Advanced > Inertia Conditioning.
Writes roll_check.json (or roll_check_defaults.json) and pictures next to the exported files, then closes Unreal.
"""
import json, math, pathlib, sys, traceback
import unreal

folder = pathlib.Path(sys.argv[1]).resolve(); info = json.loads((folder / 'parts.json').read_text(encoding='utf-8')); name = info['name']; home = f'/Game/Everclay/{name}'
SLOPE, SECONDS, DENSITY, FRICTION = 4.0, 1.5, .7, .6                   # degrees, seconds, g/cm3 (beech), wood on wood
V, Q, lib = unreal.Vector, unreal.MathLibrary, unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
DEFAULTS = 'defaults' in sys.argv[2:]; tag_ = '_defaults' if DEFAULTS else ''
out = dict(engine=unreal.SystemLibrary.get_engine_version(), slope_deg=SLOPE, unreal_defaults=DEFAULTS, faults=[])


def place(cls, at, rot=unreal.Rotator(), tag=''):
    a = actors.spawn_actor_from_class(cls, at, rot); a.set_actor_label(tag or cls.__name__); a.set_editor_property('tags', [tag]); return a


def mesh_actor(mesh, at, rot, tag, scale=None, physics=None):
    a = place(unreal.StaticMeshActor, at, rot, tag); c = a.static_mesh_component; c.set_static_mesh(mesh); c.set_mobility(unreal.ComponentMobility.MOVABLE if physics else unreal.ComponentMobility.STATIC)
    if scale: a.set_actor_scale3d(scale)
    c.set_phys_material_override(wood)
    if physics:
        c.set_collision_profile_name('PhysicsActor'); c.set_simulate_physics(True)
        b = c.get_editor_property('body_instance'); b.set_editor_property('inertia_conditioning', DEFAULTS); c.set_editor_property('body_instance', b)      # only this part, not the whole project
    return a


def setup(kind, origin):
    """Build one copy of the prop. Everything is placed on the ground plane first, then tilted as a whole."""
    tilt = unreal.Rotator(roll=0, pitch=0 if kind == 'rest' else SLOPE, yaw=0); made = {}
    where = lambda p: origin + Q.greater_greater_vector_rotator(V(*p), tilt)
    turn = lambda yaw: Q.compose_rotators(unreal.Rotator(roll=0, pitch=0, yaw=yaw), tilt)
    if kind != 'rest': mesh_actor(cube, where((-60, 0, -1)), tilt, f'{kind}_slope', V(3, .25, .02))
    movers = {p['turns_on'] for p in info['parts'] if p['turns_on']}
    for p in info['parts']:
        moving = p['turns_on'] or p['name'] in movers
        if not moving and kind != 'rest': continue
        made[p['name']] = mesh_actor(lib.load_asset(f"{home}/{p['mesh']}"), where(p['at_cm']), turn(p['yaw']), f"{kind}_{p['name']}", physics=moving)
    for p in info['parts']:
        if p['turns_on']:                                             # an axle: everything locked except turning around the wheel's own y axis
            j = place(unreal.PhysicsConstraintActor, where(p['at_cm']), turn(90), f"{kind}_axle_{p['name']}"); c = j.get_editor_property('constraint_comp'); A, L = unreal.AngularConstraintMotion, unreal.LinearConstraintMotion
            c.set_editor_property('constraint_actor1', made[p['turns_on']]); c.set_editor_property('constraint_actor2', made[p['name']]); c.set_disable_collision(True)
            for f in (c.set_linear_x_limit, c.set_linear_y_limit, c.set_linear_z_limit): f(L.LCM_LOCKED, 0)
            c.set_angular_swing1_limit(A.ACM_LOCKED, 0); c.set_angular_swing2_limit(A.ACM_LOCKED, 0); c.set_angular_twist_limit(A.ACM_LOCKED if kind == 'locked' else A.ACM_FREE, 0)
    return made


def shoot(file, at, target, fov=28):
    cam = place(unreal.CameraActor, at, Q.find_look_at_rotation(at, target), 'cam'); cam.camera_component.set_field_of_view(fov); cam.camera_component.set_editor_property('constrain_aspect_ratio', False)
    task = unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, str(folder / file), cam); n = 0
    while not task.is_task_done() and n < 900: n += 1; yield
    for _ in range(20): yield
    actors.destroy_actor(cam)


def run():
    global wood, cube
    if lib.does_asset_exist(f'{home}/L_roll_test'): lib.delete_asset(f'{home}/L_roll_test')
    unreal.SystemLibrary.execute_console_command(None, 'r.TextureStreaming 0')      # full-size textures from the first picture on
    levels.new_level(f'{home}/L_roll_test'); tools = unreal.AssetToolsHelpers.get_asset_tools()
    wood = lib.load_asset(f'{home}/PM_wood') or tools.create_asset('PM_wood', home, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
    # no falling asleep: Unreal freezes slow things, and at the start of a gentle slope everything is slow
    for k, v in dict(density=DENSITY, friction=FRICTION, restitution=.2, sleep_linear_velocity_threshold=0., sleep_angular_velocity_threshold=0.).items(): wood.set_editor_property(k, v)
    lib.save_loaded_asset(wood); cube = lib.load_asset('/Engine/BasicShapes/Cube')
    sun = place(unreal.DirectionalLight, V(0, 0, 300), unreal.Rotator(roll=0, pitch=-48, yaw=60)); sun.light_component.set_intensity(4); sun.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    place(unreal.SkyAtmosphere, V()); sky = place(unreal.SkyLight, V(0, 0, 200)); sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); sky.light_component.set_editor_property('real_time_capture', True)
    places = dict(rest=V(0, 0, 100), roll=V(0, 80, 100), locked=V(0, 160, 100)); made = {k: setup(k, o) for k, o in places.items()}
    mesh_actor(cube, V(0, 80, 60), unreal.Rotator(), 'floor', V(12, 12, .02))
    ball_r = 1.35; made['ball'] = {'ball': mesh_actor(lib.load_asset('/Engine/BasicShapes/Sphere'), places['roll'] + Q.greater_greater_vector_rotator(V(20, 9.5, ball_r), unreal.Rotator(roll=0, pitch=SLOPE, yaw=0)), unreal.Rotator(), 'ball_ball', V(*[ball_r / 50] * 3), True)}
    for _ in range(240): yield                                        # shaders and textures
    yield from shoot(f'unreal_rest{tag_}.png', V(-38, -75, 135), V(15, 0, 102)); yield from shoot(f'unreal_close{tag_}.png', V(-20, -26, 112), V(3, 0, 103))
    wheel_of = {p['name']: p for p in info['parts'] if p['turns_on']}; start = {}; last = {}; turned = {}; log = []; t0 = None
    levels.editor_play_simulate()
    for _ in range(600):
        if editor.get_game_world(): break
        yield
    world = editor.get_game_world(); live = {(k, n): unreal.GameplayStatics.get_all_actors_with_tag(world, f'{k}_{n}')[0] for k, m in made.items() for n in m}
    mass = {n: round(a.static_mesh_component.get_mass() * 1000, 1) for (k, n), a in live.items() if k == 'rest' and a.static_mesh_component.is_simulating_physics()}
    trace = []
    while True:
        now = unreal.GameplayStatics.get_time_seconds(world); t0 = now if t0 is None else t0
        for (k, n), a in live.items():
            if (k, n) not in start: start[k, n] = a.get_actor_location()
            if n in wheel_of:                                         # add up how far each wheel has turned around the axle
                f = a.get_actor_forward_vector(); ang = math.atan2(f.z, f.x); d = ang - last.get((k, n), ang); last[k, n] = ang; turned[k, n] = turned.get((k, n), 0) + (d + math.pi) % (2 * math.pi) - math.pi
        if now > t0: trace.append([round(now - t0, 4)] + [round((live[k].get_actor_location() - start[k]).length(), 2) for k in live if k[0] in ('roll', 'ball') and k[1] not in wheel_of])
        if now - t0 >= SECONDS: break
        yield
    final = {key: a.get_actor_transform() for key, a in live.items()}
    out['seconds'] = round(now - t0, 3); out['mass_g'] = mass
    for k in places:
        moved = {n: (final[k, n].translation - start[k, n]).length() for (kk, n) in live if kk == k}; cars = [n for n in moved if n not in wheel_of and any(p['turns_on'] == n for p in wheel_of.values())]
        row = dict(cars_moved_cm={n: round(moved[n], 3) for n in cars}); ws = []
        for n, p in wheel_of.items():
            car = p['turns_on']; arc = abs(turned[k, n]) * p['radius_cm']; hub = final[k, car].inverse_transform_location(final[k, n].translation); cp = next(q for q in info['parts'] if q['name'] == car)
            want = V(p['at_cm'][0] - cp['at_cm'][0], p['at_cm'][1] - cp['at_cm'][1], p['at_cm'][2] - cp['at_cm'][2]); ws.append((n, math.degrees(turned[k, n]), arc / moved[car] if moved[car] > .5 else None, (hub - want).length()))
        row['wheel_turn_deg'] = {n: round(d, 1) for n, d, *_ in ws}; row['hub_off_axle_cm_max'] = round(max(h for *_, h in ws), 4)
        r = [x for _, _, x, _ in ws if x is not None]; row['rolled_over_travelled'] = [round(min(r), 3), round(max(r), 3)] if r else None; out[k] = row
    levels.editor_request_end_play()
    for _ in range(120):
        if not editor.get_game_world(): break
        yield
    # what school physics gives: a rolling thing speeds up by g sin(slope) / (1 + spin share), and a full disc's spin share is half its mass
    g = 980 * math.sin(math.radians(SLOPE)); free = .5 * g * out['seconds'] ** 2; share = {}
    for n in out['roll']['cars_moved_cm']:
        w = [mass[q['name']] for q in wheel_of.values() if q['turns_on'] == n]; share[n] = round(free / (1 + .5 * sum(w) / (mass[n] + sum(w))), 2)
    out['roll']['expected_cm'] = share; out['ball'] = dict(moved_cm=round((final['ball', 'ball'].translation - start['ball', 'ball']).length(), 2), expected_cm=round(free / 1.4, 2)); out['trace_cm'] = trace[::6]
    R, F, C = out['roll'], out['faults'], out['locked']
    if abs(out['ball']['moved_cm'] / out['ball']['expected_cm'] - 1) > .1: F.append('a plain ball does not roll as it should, so Unreal\'s physics settings are in the way')
    if max(out['rest']['cars_moved_cm'].values()) > .1: F.append('the prop does not stand still on its own track')
    out['roll']['share_of_expected'] = {n: round(R['cars_moved_cm'][n] / R['expected_cm'][n], 2) for n in share}      # a many-sided collision shape always loses some speed
    if min(R['cars_moved_cm'].values()) < .5 * free: F.append('a car hardly rolls down the slope')
    if not R['rolled_over_travelled'] or min(R['rolled_over_travelled']) < .95 or max(R['rolled_over_travelled']) > 1.05: F.append('wheels slide instead of rolling')
    if max(C['cars_moved_cm'].values()) > 1: F.append('CONTROL: the train moves with locked wheels, so this test proves nothing')
    if max(out[k]['hub_off_axle_cm_max'] for k in places) > .05: F.append('a wheel leaves its axle')
    for (k, n), t in final.items():                                   # show the end of the run, then take the picture
        if k in ('roll', 'locked'): made[k][n].set_actor_transform(t, False, False)
    for _ in range(60): yield
    yield from shoot(f'unreal_slope{tag_}.png', V(-150, -60, 190), V(-15, 125, 98), 36)
    levels.save_current_level()


state = run(); handle = None


def tick(dt):
    global handle
    try: next(state); return
    except StopIteration: pass
    except Exception: out['faults'].append(traceback.format_exc())
    out['pass'] = not out['faults']; (folder / f'roll_check{tag_}.json').write_text(json.dumps(out, indent=1)); unreal.log('EVERCLAY ROLL ' + json.dumps(out))
    unreal.unregister_slate_post_tick_callback(handle); unreal.SystemLibrary.quit_editor()


handle = unreal.register_slate_post_tick_callback(tick)
