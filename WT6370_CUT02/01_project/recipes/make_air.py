"""Build the wind study from R05. Blender -b --factory-startup -P make_air.py -- path/to/WT6370.blend NEW_OUTPUT 112 120 [--control]"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from simcommon import *
res=int(args[2]);N=int(args[3]);control='--control' in args
filename='B_Rotor_flow.blend'
check_empty(filename)
assert not (dest/'03_cache'/'air'/'data').exists()
# Record the source angle in advance so the supplement can be tested without opening R05.
orig=[]
for f in range(1,N+1):
    s.frame_set(552+f)
    orig.append([f,552+f,O['Rotor carrier'].rotation_euler.y])
prep('B',N)
s.name='B   /   Rotor and tracer   /   SIM01'
s['motion']='One-way coupling. R05 DRIVE moves the blades. Mantaflow solves the tracer. No wind-to-shaft or structural force calculation.'
s['cache']='//../03_cache/air/   |   Modular OpenVDB including the base simulation'
rig=O['RIG | Drive']
for fc in curves(rig):
    for k in fc.keyframe_points:
        left,right,pt=k.handle_left.copy(),k.handle_right.copy(),k.co.copy()
        k.co.x=pt.x-552
        k.handle_left.x=left.x-552;k.handle_right.x=right.x-552
    fc.update()
rig.pose.bones['DRIVE']['guide']='R05 frames 553 to 672, shifted by 552 for study B. Prescribed motor motion.'
s.frame_set(1)
# Remove any motion metadata from the original assembly that is not used in this view.
for o in list(s.objects):
    for k in ['fly_frames','first_frame','target_part','assembly_first','seated_at','timing','assembled_xyz','delta_BU','source_start','source_end','seat_frame','finish','mate','contact']:
        if k in o:del o[k]
    if o.name in ('Sky vault','Infinity floor'):o.display_type='WIRE'
for m in bpy.data.materials:
    if m.name.startswith('Twilight'):
        for node in m.node_tree.nodes:
            if node.type=='VALTORGB':
                for k in node.color_ramp.elements:
                    color=k.color[:]
                    k.color=(color[0]*.18,color[1]*.27,color[2]*.32,1)
cam=camera('Flow  /  traverse',[(1,43,10,8.8,0,-1.05,5.03),(25,57,9,8.5,0,-1.04,5.04),(58,78,7,8.20,0,-.91,5.04),(88,96,6,8.2,0,-.75,5.04),(120,119,11,8.75,0,-.74,5.03)],lens=54)
for f,m in [(1,'01 | Tracer on'),(25,'02 | Upstream'),(49,'03 | R05 steady speed'),(74,'04 | Rotor plane'),(101,'05 | Wake')]:
    if f<=N:s.timeline_markers.new(m,frame=f)
save(filename)
cc=coll('80   /   Gas experiment');cf=coll('81   /   Tracer inlet');ce=coll('82   /   Simplified solids')
def block(n,p,dim,col,round_axis=False):
    if round_axis:
        bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=1,depth=2,location=p)
        ob=bpy.context.object
        ob.scale=tuple(q/2 for q in dim)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1,location=p)
        ob=bpy.context.object
        ob.scale=dim
    ob.name=n
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    move(ob,col);return ob
def fluid(ob,typ):
    activate(ob)
    md=ob.modifiers.new(name=typ+'  /  Mantaflow',type='FLUID')
    md.fluid_type=typ
    bpy.context.view_layer.update()
    return md
def obstacle(o,thick,subs=0,moving=False):
    ef=fluid(o,'EFFECTOR').effector_settings
    ef.effector_type='COLLISION';ef.surface_distance=thick
    ef.subframes=subs;ef.velocity_factor=1
    o['gas_role']='prescribed moving blade' if moving else 'collision boundary'
    return o
if not control:
    for j in range(1,4):obstacle(O['Aerofoil '+str(j)],.82,1,True)
    obstacle(O['Spinner cowl'],.58,1,True)
# Keep mast, nose fairing and generator housing in both measurements.
for o in [block('Boundary  /  nacelle',(0,.06,H),(.814,1.83,.734),ce),block('Boundary  /  mast',(0,0,2.98),(.39,.39,3.54),ce,True)]:
    o.hide_render=True;o.display_type='WIRE'
    obstacle(o,.45)
# Visible rake hardware is a visual guide, wholly upstream of the virtual injection slots.
rack=coll('83   /   Tracer rake  [visual guide only]')
def metal(name,pos,size,material,edge=.012):
    obj=block(name,pos,size,rack)
    obj.data.materials.append(bpy.data.materials[material])
    b=obj.modifiers.new('Machined edges','BEVEL');b.width=edge;b.segments=3
    obj.modifiers.new('Satin normals','WEIGHTED_NORMAL')
    return obj
metal('Upstream manifold',(-.51,-4.36,H),(.091,.106,5.63),'05 / Gunmetal')
for i,dz in enumerate([-2.67,-1.78,-.89,0,.89,1.78,2.67]):
    metal('Inlet %02d  /  chamber'%(i+1),(0,-4.34,H+dz),(1.04,.214,.225),'05 / Gunmetal',.028)
    metal('Inlet %02d  /  ferrule'%(i+1),(0,-4.248,H+dz),(1.06,.058,.235),'03 / Satin stainless',.012)
    metal('Inlet %02d  /  outlet'%(i+1),(0,-4.203,H+dz),(1.008,.044,.18),'08 / Turquoise',.009)
    metal('Inlet %02d  /  index'%(i+1),(.524,-4.35,H+dz),(.008,.095,.032),'13 / Ice beacon',.002)
    if i in (0,6):
        metal('Bracket  /  '+str(i),(-.263,-4.46,H+dz),(.60,.068,.118),'04 / Bright nickel')

s.frame_set(1)
# A rake of seven slots upstream of the rotor. One mesh, seven disjoint solids.
verts=[];faces=[]
for dz in [-2.67,-1.78,-.89,0,.89,1.78,2.67]:
    off=len(verts)
    for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
        verts.append((a*.45,b*.105,dz+c*.061))
    faces.extend([tuple(off+i for i in face) for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
mesh=bpy.data.meshes.new('Seven slot rake');mesh.from_pydata(verts,[],faces);mesh.update()
source=new('Inlet  /  seven parallel tracers',mesh,cf);source.location=(0,-4.08,H);source.display_type='WIRE';source.hide_render=True
flow=fluid(source,'FLOW').flow_settings
flow.flow_type='SMOKE';flow.flow_behavior='INFLOW';flow.use_initial_velocity=True;flow.velocity_coord=(0,4.5,0)
flow.density=.85;flow.temperature=0;flow.surface_distance=.48
bpy.ops.object.effector_add(type='WIND',location=(0,-4.29,H),rotation=(-pi/2,0,0))
wind=move(bpy.context.object,cf);wind.name='Wind   /   +Y';wind.field.strength=1.2;wind.field.noise=0;wind.empty_display_size=.2
wind.field.flow=0
domain=block('AIR   /   gas domain',(0,-.66,H),(7.84,7.84,7.84),cc)
dm=fluid(domain,'DOMAIN')
ds=dm.domain_settings;ds.domain_type='GAS'
ds.resolution_max=res;ds.cache_type='MODULAR'
ds.cache_directory='//../03_cache/air'
ds.cache_frame_start=1;ds.cache_frame_end=N
ds.cache_data_format='OPENVDB'
ds.cache_resumable=False
ds.use_noise=False;ds.use_adaptive_domain=False
ds.timesteps_min=1;ds.timesteps_max=4;ds.use_adaptive_timesteps=True
ds.alpha=0;ds.beta=0;ds.vorticity=.12;ds.time_scale=1
ds.display_thickness=3.2;ds.effector_weights.gravity=0
for side in ['front','back','right','left','top','bottom']: setattr(ds,'use_collision_border_'+side,False)
# Color is position along Y, not a velocity measurement. Brightness uses the simulated density.
mat=bpy.data.materials.new('Tracer   /   cyan inlet to gold wake');mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
def node(t,x,y,label):
    ob=nt.nodes.new('ShaderNode'+t);ob.location=(x,y);ob.label=label;return ob
def wire(a,ao,b,bi):nt.links.new(a.outputs[ao],b.inputs[bi])
vi=node('VolumeInfo',-860,440,'Solved OpenVDB density')
power=node('Math',-599,436,'Tracer mapping');power.operation='POWER';power.inputs[1].default_value=1.08;wire(vi,'Density',power,0)
gain=node('Math',-366,438,'Luminous intensity');gain.operation='MULTIPLY';gain.inputs[1].default_value=2.18;wire(power,0,gain,0)
g=node('NewGeometry',-1070,90,'World position');xyz=node('SeparateXYZ',-840,60,'Flow direction');wire(g,'Position',xyz,'Vector')
mp=node('MapRange',-605,35,'Across rotor');mp.inputs[1].default_value=-1.68;mp.inputs[2].default_value=-.52;mp.interpolation_type='SMOOTHSTEP';wire(xyz,'Y',mp,0)
grad=node('ValToRGB',-345,75,'Location tint only');grad.color_ramp.elements[0].color=(.016,.78,1,1);grad.color_ramp.elements[1].color=(1,.45,.07,1);grad.color_ramp.elements.new(.48).color=(.75,.93,1,1);wire(mp,0,grad,'Fac')
v=node('VolumePrincipled',-5,423,'Cold, neutral tracer');v.inputs['Density'].default_value=.96;v.inputs['Density Attribute'].default_value='density';v.inputs['Color'].default_value=(.02,.05,.07,1);wire(gain,0,v,'Emission Strength');wire(grad,0,v,'Emission Color')
out=node('OutputMaterial',295,375,'Volume only');wire(v,'Volume',out,'Volume')
domain.data.materials.append(mat)
s.cycles.volume_step_rate=1.2;s.cycles.volume_max_steps=280
s.cycles.samples=10
s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.denoising_prefilter='ACCURATE'
if hasattr(s.cycles,'denoising_use_gpu'):s.cycles.denoising_use_gpu=False
guide('''B  |  WIND TUNNEL       BB1261 / SIM01
Frames 1 to 120 at 24 fps. Open from the unzipped tree. Use F12 to see the tracer color.
The blades are prescribed by DRIVE. This is a one-way obstacle and gas experiment.
OpenVDB stores the solved fluid field. Color indicates position, not pressure or speed.
Use the provided README and cache rebuild procedure before altering the scene.
The mast and nacelle use simplified collision hulls. Only the rotor obstruction varies in the control.''')
recenter(domain,1)
save(filename)
assert Path(bpy.path.abspath(ds.cache_directory)).resolve()==dest/'03_cache'/'air'
log('Begin',res,N,control,ds.cache_directory)
tab('02_assets/source_motion.csv',['frame','r05_frame','angle_rad'],orig)
t=time.perf_counter()
st=bpy.ops.fluid.bake_data()
secs=time.perf_counter()-t
paths=sorted((dest/'03_cache'/'air').rglob('*.vdb'))
log('Air status',st,ds.has_cache_baked_data,len(paths),secs)
assert 'FINISHED' in st and ds.has_cache_baked_data and len(paths)==N
recenter(domain,max(1,int(.65*N)));save(filename)
outjson('08_preview/checks/B_bake.json',dict(version=bpy.app.version_string,frames=N,resolution=res,comparison_control=control,baked=ds.has_cache_baked_data,vdb_count=len(paths),vdb_bytes=sum(x.stat().st_size for x in paths),elapsed_sec=secs,sha256_source=srcsha))

