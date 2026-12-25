"""Build a prop from a blueprint: separate named parts, wheels that turn, baked PBR maps, and checks that must pass.

    blender -b --factory-startup -P tools/build_blueprint.py -- blueprints/wooden_train.json out_folder [texture size]

Writes checks.json first. If a check fails it stops there with exit code 1, before the slow baking.
Tested with Blender 4.5.14 on the wooden train only. Sizes in a blueprint are centimetres.
"""
import bpy, bmesh, json, math, sys, pathlib
from mathutils import Vector, Matrix
arg=sys.argv[sys.argv.index('--')+1:]; plan=json.loads(pathlib.Path(arg[0]).read_text(encoding='utf-8')); out=pathlib.Path(arg[1]).resolve(); out.mkdir(parents=True,exist_ok=True)
SIZE=int(arg[2]) if len(arg)>2 else 2048; CM=.01
bpy.ops.wm.read_factory_settings(use_empty=True); scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.device='CPU'
def lin(c): return (*[(v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in c],1)

# ---------- materials: procedural first, baked to pictures later ----------
WOOD=(214,172,120)
def material(name,m):
    mat=bpy.data.materials.new(name); mat.use_nodes=True; t=mat.node_tree; N,L=t.nodes,t.links; b=N['Principled BSDF']
    def n(k,**kw):
        x=N.new(k)
        for a,v in kw.items(): setattr(x,a,v)
        return x
    def link(a,b_): L.new(a,b_)
    co=n('ShaderNodeTexCoord').outputs['Object']
    def noise(scale,detail=6,stretch=(1,1,1),rough=.6):
        mp=n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; link(co,mp.inputs[0]); x=n('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=scale; x.inputs['Detail'].default_value=detail; x.inputs['Roughness'].default_value=rough; link(mp.outputs[0],x.inputs['Vector']); return x.outputs['Fac']
    def ramp(f,a,b_,va=0,vb=1):
        x=n('ShaderNodeMapRange'); x.inputs['From Min'].default_value=a; x.inputs['From Max'].default_value=b_; x.inputs['To Min'].default_value=va; x.inputs['To Max'].default_value=vb; link(f,x.inputs[0]); return x.outputs[0]
    def math_(op,a,b_):
        x=n('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b_)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: link(v,x.inputs[i])
        return x.outputs[0]
    def mix(f,a,b_):
        x=n('ShaderNodeMix',data_type='RGBA'); link(f,x.inputs[0])
        for i,v in ((6,a),(7,b_)):
            if isinstance(v,tuple): x.inputs[i].default_value=v
            else: link(v,x.inputs[i])
        return x.outputs[2]
    def shade(c,k): return tuple(min(1,v*k) for v in lin(c)[:3])+(1,)
    grain=noise(55,8,(.12,1,1)); fibre=noise(260,4,(.05,1,1)); wood_c=mix(ramp(grain,.35,.68),shade(m['color'] if m['kind']=='wood' else WOOD,.62),shade(m['color'] if m['kind']=='wood' else WOOD,1.12))
    geo=n('ShaderNodeNewGeometry'); bev=n('ShaderNodeBevel',samples=8); bev.inputs['Radius'].default_value=.0034; dot=n('ShaderNodeVectorMath',operation='DOT_PRODUCT'); link(bev.outputs[0],dot.inputs[0]); link(geo.outputs['Normal'],dot.inputs[1]); edge=ramp(dot.outputs['Value'],.995,.86)    # 1 on edges
    ao=n('ShaderNodeAmbientOcclusion',samples=8); ao.inputs['Distance'].default_value=.012; dirt=ramp(ao.outputs['AO'],.75,.25)
    if m['kind']=='worn_paint':
        wear=m.get('wear',.5); sep=n('ShaderNodeSeparateXYZ'); link(geo.outputs['Normal'],sep.inputs[0]); top=ramp(sep.outputs[2],.55,.95)      # tops get touched and knocked most
        chips=math_('ADD',noise(75,11,(.45,1,1),.72),math_('MULTIPLY',edge,.12+.24*wear)); chips=math_('ADD',chips,math_('MULTIPLY',math_('MULTIPLY',top,ramp(noise(26,5,(.6,1,1)),.40,.60)),.34*wear)); worn=ramp(chips,.665,.695)
        paint=mix(ramp(noise(30,6),.3,.7),shade(m['color'],.80),shade(m['color'],1.12)); col=mix(worn,paint,wood_c)
        rough=math_('ADD',math_('MULTIPLY',worn,.28),ramp(noise(70,8),.3,.72,.30,.58)); height=math_('ADD',math_('MULTIPLY',worn,-1.0),math_('MULTIPLY',fibre,.35)); metal=0
    elif m['kind']=='wood':
        col=wood_c; rough=ramp(noise(90,6,(.2,1,1)),.3,.7,.48,.72); height=math_('MULTIPLY',grain,.5); metal=0
    else:
        col=mix(ramp(noise(120,6),.35,.7),shade(m['color'],.8),shade(m['color'],1.05)); rough=ramp(noise(160,8),.3,.7,m['roughness']-.06,m['roughness']+.18); height=math_('MULTIPLY',noise(300,3),.15); metal=1
    col=mix(math_('MULTIPLY',dirt,.55),col,(.035,.026,.018,1))
    link(col,b.inputs['Base Color']); link(rough,b.inputs['Roughness']); b.inputs['Metallic'].default_value=metal
    bump=n('ShaderNodeBump'); bump.inputs['Strength'].default_value=.55; bump.inputs['Distance'].default_value=.0004; link(height,bump.inputs['Height']); link(bump.outputs[0],b.inputs['Normal'])
    mat['metal']=metal; return mat
MATS={k:material(k,v) for k,v in plan['materials'].items()}

# ---------- shapes ----------
def obj(name,bm,mats,closed=True):
    if closed: bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    d=bpy.data.meshes.new(name); bm.to_mesh(d); bm.free(); [d.materials.append(MATS[m]) for m in mats]; o=bpy.data.objects.new(name,d); scene.collection.objects.link(o); return o
def apply(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
def shape(p,mat):
    at=Vector(p['at'])*CM; bm=bmesh.new(); k=p['shape']
    if k in('box','wedge'):
        bmesh.ops.create_cube(bm,size=1); s=[v*CM for v in p['size']]
        for v in bm.verts:
            v.co=Vector((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2]))
            if k=='wedge' and v.co.x<0 and v.co.z>0: v.co.x+=p['slope']*CM
    elif k=='cylinder':
        bmesh.ops.create_cone(bm,cap_ends=True,segments=p.get('segments',28),radius1=p['r']*CM,radius2=p['r']*CM,depth=p['length']*CM)
        if p['axis']!='z': bmesh.ops.rotate(bm,verts=bm.verts,matrix=Matrix.Rotation(math.pi/2,3,{'x':'Y','y':'X'}[p['axis']]))
    elif k=='line_frame':                                             # one flat painted ring on both sides, just above the surface
        w,h=[v*CM/2 for v in p['size']]; t=p['line']*CM; y=p['half_depth']*CM+.00015
        for sy in(-1,1):
            R=[[bm.verts.new((x*(w-i*t),sy*y,z*(h-i*t))) for x,z in((-1,-1),(1,-1),(1,1),(-1,1))] for i in(0,1)]
            for i in range(4):
                f=bm.faces.new((R[0][i],R[0][(i+1)%4],R[1][(i+1)%4],R[1][i])); f.normal_update()
                if f.normal.y*sy<0: f.normal_flip()
    elif k=='roof':                                                   # a plank with a curved top
        l,w,h=[v*CM for v in p['size']]; n=8; edge=h*.42; prof=[(-w/2,0),(w/2,0)]+[(w/2*math.cos(math.pi*i/n),edge+(h-edge)*math.sin(math.pi*i/n)) for i in range(n+1)]
        A=[[bm.verts.new((x,y,z)) for y,z in prof] for x in(-l/2,l/2)]; q=len(prof)
        for i in range(q): bm.faces.new((A[0][i],A[0][(i+1)%q],A[1][(i+1)%q],A[1][i]))
        [bm.faces.new(a) for a in A]
    o=obj(k,bm,[mat],k!='line_frame'); o.location=at; bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world=Matrix()
    for i,hh in enumerate(p.get('holes',[])):
        b2=bmesh.new(); bmesh.ops.create_cube(b2,size=1)
        for v in b2.verts: v.co=Vector([v.co[j]*hh['size'][j]*CM+hh['at'][j]*CM for j in range(3)])
        c=obj('cut',b2,[mat]); m=o.modifiers.new('b','BOOLEAN'); m.object=c; m.operation='DIFFERENCE'; m.solver='EXACT'; apply(o); bpy.data.objects.remove(c)
    if p.get('bevel'):
        m=o.modifiers.new('v','BEVEL'); m.width=p['bevel']*CM; m.segments=2; m.limit_method='ANGLE'; m.angle_limit=math.radians(40); m.use_clamp_overlap=True; apply(o)
    return o
def shade(o):                                                         # soft edges only where the shape is round; big flat faces stay flat
    for q in o.data.polygons: q.use_smooth=True
    m=o.modifiers.new('t','TRIANGULATE'); m.min_vertices=5; m=o.modifiers.new('w','WEIGHTED_NORMAL'); m.keep_sharp=True; m.weight=100; m.mode='FACE_AREA'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(42)); apply(o)
def join(parts,name):
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in parts]; bpy.context.view_layer.objects.active=parts[0]
    if len(parts)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=o.data.name=name; shade(o); return o
WHEELS={}; wheels=[]; bodies=[]
def wheel(w):
    key=json.dumps(w,sort_keys=True)
    if key not in WHEELS:                                             # every equal wheel shares one mesh and one piece of texture
        a=shape(dict(shape='cylinder',axis='y',r=w['r'],length=w['width'],at=[0,0,0],bevel=.2,segments=26),w['material']); pin=shape(dict(shape='cylinder',axis='y',r=.3,length=.28,at=[0,-w['width']/2-.02,0],bevel=.1,segments=10),w['pin']); o=join([a,pin],f"WheelMesh_{len(WHEELS)}"); WHEELS[key]=o.data; bpy.data.objects.remove(o)
    return WHEELS[key]
for g in plan['groups']:
    for c in g.get('copies',[dict(name=g['name'],at=g.get('at',[0,0,0]))]):
        at=Vector(c['at'])*CM; o=join([shape(p,c.get(p['material'],p['material'])) for p in g['parts']],c['name']); o.location=at; o['does']=g['does']; bodies.append(o)
        if 'wheels' in g:
            w=g['wheels']
            for i,x in enumerate(w['axles']):
                for side,y in(('L',-1),('R',1)):
                    q=bpy.data.objects.new(f"{c['name']}_Wheel_{i+1}{side}",wheel({k:w[k] for k in('r','width','material','pin')})); scene.collection.objects.link(q); q.parent=o; q.location=Vector((x,y*w['half_track'],w['r']))*CM; q.rotation_euler=(0,0,0 if y<0 else math.pi); q['does']='turns around its own y axis'; wheels.append(q)
bpy.context.view_layer.update()

# ---------- checks ----------
def bounds(o): P=[o.matrix_world@v.co for v in o.data.vertices]; return [min(p[i] for p in P) for i in range(3)],[max(p[i] for p in P) for i in range(3)]
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)
need=plan['must_have']; everything=bodies+wheels; total=sum(tris(o) for o in everything); faults=[]
report={'parts':len(everything),'triangles':total,'unique_triangles':sum(tris(o) for o in bodies)+sum(len(d.loop_triangles) for d in WHEELS.values()),'counts':{}}
for word,n in need.get('count',{}).items():                            # how many parts have this word in their name
    report['counts'][word]=k=sum(word in o.name for o in everything)
    if k!=n: faults.append(f'{k} parts named {word}, the blueprint needs {n}')
if wheels:                                                            # z 0 is the ground the wheels stand on
    low=[bounds(w)[0][2]/CM for w in wheels]; report['wheel_gap_to_ground_cm']=[round(min(low),3),round(max(low),3)]
    if max(map(abs,low))>=.02: faults.append('a wheel floats or sinks')
B=[(o.name,bounds(o)) for o in bodies if o.name not in need.get('may_touch',[])]
report['bodies_overlap']=[(a,b) for i,(a,(l1,h1)) in enumerate(B) for b,(l2,h2) in B[i+1:] if all(l1[k]<h2[k]-1e-5 and l2[k]<h1[k]-1e-5 for k in range(3))]
if report['bodies_overlap']: faults.append('bodies overlap')
if total>need['max_triangles']: faults.append(f"{total} triangles, the limit is {need['max_triangles']}")
report['faults']=faults; report['pass']=not faults
print('CHECKS',json.dumps(report)); (out/'checks.json').write_text(json.dumps(report,indent=1))
if faults: sys.exit(1)

# ---------- UVs: one shared sheet, one copy of each equal wheel ----------
probe=[bpy.data.objects.new('probe',d) for d in WHEELS.values()]
for i,q in enumerate(probe): scene.collection.objects.link(q); q.location=(0,1+i*.2,0)
unique=bodies+probe; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in unique]; bpy.context.view_layer.objects.active=unique[0]
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0,rotate_method='AXIS_ALIGNED'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True,margin_method='FRACTION',margin=.0025); bpy.ops.object.mode_set(mode='OBJECT')

# ---------- bake ----------
hidden=[w for w in wheels]
def bake(kind,name,color):
    img=bpy.data.images.new(name,SIZE,SIZE,alpha=False,float_buffer=False); img.colorspace_settings.name='sRGB' if color else 'Non-Color'; undo=[]
    for m in MATS.values():
        t=m.node_tree; x=t.nodes.new('ShaderNodeTexImage'); x.image=img; t.nodes.active=x; x.select=True
        if kind in('Base Color','Roughness','Metallic'):
            b=t.nodes['Principled BSDF']; o=t.nodes['Material Output']; e=t.nodes.new('ShaderNodeEmission'); s=b.inputs[kind]
            if s.is_linked: t.links.new(s.links[0].from_socket,e.inputs[0])
            else: e.inputs[0].default_value=(s.default_value,)*3+(1,)
            t.links.new(e.outputs[0],o.inputs[0]); undo.append((t,b,o))
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in unique]; bpy.context.view_layer.objects.active=unique[0]; scene.render.bake.margin=8; scene.cycles.samples=48 if kind!='NORMAL' else 16
    bpy.ops.object.bake(type={'NORMAL':'NORMAL','AO':'AO'}.get(kind,'EMIT')); [t.links.new(b.outputs[0],o.inputs[0]) for t,b,o in undo]; img.filepath_raw=str(out/f"{plan['name']}_{name}.png"); img.file_format='PNG'; img.save(); return img
maps={k:bake(*v) for k,v in dict(c=('Base Color','basecolor',True),r=('Roughness','roughness',False),m=('Metallic','metallic',False),n=('NORMAL','normal',False),o=('AO','ao',False)).items()}
[bpy.data.objects.remove(q) for q in probe]
F=bpy.data.materials.new(plan['name']); F.use_nodes=True; t=F.node_tree; b=t.nodes['Principled BSDF']; T={}
for k,i in maps.items(): T[k]=t.nodes.new('ShaderNodeTexImage'); T[k].image=i
t.links.new(T['c'].outputs[0],b.inputs['Base Color']); t.links.new(T['r'].outputs[0],b.inputs['Roughness']); t.links.new(T['m'].outputs[0],b.inputs['Metallic']); nm=t.nodes.new('ShaderNodeNormalMap'); t.links.new(T['n'].outputs[0],nm.inputs[1]); t.links.new(nm.outputs[0],b.inputs['Normal'])
gr=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree'); gr.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat'); gn=t.nodes.new('ShaderNodeGroup'); gn.node_tree=gr; t.links.new(T['o'].outputs[0],gn.inputs[0])
for d in {o.data for o in bodies+wheels}:
    d.materials.clear(); d.materials.append(F)
    for q in d.polygons: q.material_index=0
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(out/f"{plan['name']}.glb"),export_format='GLB',export_extras=True); print('DONE')
