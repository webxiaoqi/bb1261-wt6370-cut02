"""Build and bake the guided drop study. Blender 5.3.1 -b --factory-startup -P make_rigid.py -- path/to/WT6370.blend NEW_OUTPUT"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from simcommon import *
filename='A_Anchor_seating.blend'
check_empty(filename)
N=120
prep('A',N)
s.name='A   /   Gravity seating   /   SIM01'
s['motion']='32 bodies released into gravity on vertical slider guides. No prescribed position after release. Not a screw thread, preload or torque analysis.'
s['scale_note']='Geometry expanded by 10 in Blender units to retain R05 linear dimensions in metres (R05 10 m/BU; A 1 m/BU). Test masses, not vendor load data.'
s['cache']='Embedded Rigid Body World point cache; 1 to 120 at 24 fps.'
s.gravity=(0,0,-9.81)
s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.denoising_prefilter='ACCURATE'
if hasattr(s.cycles,'denoising_use_gpu'):s.cycles.denoising_use_gpu=False
s.cycles.samples=12
for mat in bpy.data.materials:
    if not mat.node_tree:continue
    for node in mat.node_tree.nodes:
        if node.type=='AMBIENT_OCCLUSION':node.inputs['Distance'].default_value*=10
        if mat.name.startswith('Twilight') and node.type=='MATH' and node.operation=='MULTIPLY' and abs(node.inputs[1].default_value-.113)<.002:node.inputs[1].default_value=.0113
scale=Matrix.Scale(10.,4)
seen=set()
for o in list(s.objects):
    o.location*=10
    if o.type in ('MESH','CURVE') and o.data not in seen:
        if o.type=='MESH':o.data.transform(scale)
        else:
            for spline in o.data.splines:
                for p in spline.points:
                    for i in range(3):p.co[i]*=10
                for p in spline.bezier_points:
                    p.co*=10;p.handle_left*=10;p.handle_right*=10
            o.data.bevel_depth*=10
        seen.add(o.data)
    for m in o.modifiers:
        if m.type=='BEVEL':m.width*=10
    if o.name in ('Sky vault','Infinity floor'):o.display_type='WIRE'
bpy.context.view_layer.update()
cam=camera('Assembly  /  guided descent',[(1,-28,34,10.3,0,0,1.93),(21,-6,26,8.6,0,-.87,1.98),(42,34,18,7.15,1.45,-.88,2.46),(63,78,16,6.75,2.4,-.15,2.63),(85,115,24,8.05,1.2,.74,2.23),(107,142,39,9.4,0,.35,1.42),(120,152,46,9.65,0,0,1.19)],lens=53)
for f,t in [(1,'01 | Suspended'),(5,'02 | First washer'),(45,'03 | Last washer'),(47,'04 | First nut'),(87,'05 | Last nut'),(111,'06 | Closed stack')]:
    s.timeline_markers.new(t,frame=f)
cg=coll('80   /   Slider guides');ch=coll('81   /   Annular convex sectors')
plate=O['Anchor plate'];rods=[O['Anchor stud %02d'%k] for k in range(1,17)]
def detach(o):
    m=o.matrix_world.copy();o.parent=None;o.matrix_world=m
for o in [plate]+rods:detach(o)
bpy.context.view_layer.update()
parts=[]
sectors=[]
guides=[]
# A true open bore for the 16 stud axes. Six small pads make up each hollow proxy.
def wedge(rb,k,idx,ish):
    # Six rectangular bearing pads on each plane, no cap or convex hull across the bore.
    # The guide locks tilt and lateral motion. The only free axis is vertical.
    phi=tau/6
    a=idx*phi+pi/6
    ri=.181;ro=.392 if ish else .298
    mid=(ro+ri)/2
    h=.06 if ish else .24
    width=.092 if ish else .078
    points=[(u*(ro-ri)*.5,v*width,w*h) for u,v,w in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    d=bpy.data.meshes.new('Bearing face')
    d.from_pydata(points,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    d.update()
    q=new(('W' if ish else 'N')+'%02d   /   %02d'%(k,idx+1),d,ch)
    q.parent=rb;q.location=(mid*cos(a),mid*sin(a),0);q.rotation_euler.z=a
    q.display_type='WIRE';q.hide_render=True
    return q
for k,rod in enumerate(rods,1):
    rank=(k-13)%16
    for isw in (True,False):
        ob=O[('Keeper ' if isw else 'Torque nut ')+'%02d'%k]
        detach(ob)
        target=ob.location.copy()
        assert abs(target.z-(1.26 if isw else 1.56))<2e-5,(ob.name,list(target))
        ob.location.z=2.74 if isw else 4.13
        fr=(5 if isw else 47)+round(2.65*rank)
        ob['release_frame']=fr; ob['nominal_z_m']=target.z;ob['stud_index']=k
        ob['role']='washer' if isw else 'nut'
        parts.append((ob,rod,fr,isw,target))
        for idx in range(6):sectors.append(wedge(ob,k,idx,isw))
        j=new('Slide  /  '+ob.name,None,cg);j.empty_display_type='ARROWS';j.empty_display_size=.23
        j.location=ob.location.copy();j.rotation_euler.y=-pi/2
        guides.append(j)
bpy.context.view_layer.update()
def many(obs,kind):
    bpy.ops.object.select_all(action='DESELECT')
    for q in obs:q.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    assert bpy.ops.rigidbody.objects_add(type=kind)=={'FINISHED'}
save(filename)
many([plate]+rods,'PASSIVE')
many([o for o,*_ in parts],'ACTIVE')
for parent,*_ in parts:parent.rigid_body.collision_shape='COMPOUND'
many(sectors,'ACTIVE')
def setup(o,shape):
    obj=o.rigid_body
    obj.collision_shape=shape;obj.mesh_source='BASE'
    obj.use_margin=True;obj.collision_margin=.00002
    obj.friction=.43;obj.restitution=.012
    obj.linear_damping=.045;obj.angular_damping=.18
    obj.use_deactivation=False
    return obj
setup(plate,'MESH')
for q in rods:setup(q,'CYLINDER')
for q in sectors:setup(q,'BOX')
bpy.ops.object.select_all(action='DESELECT')
for (o,rod,fr,isw,tar),g in zip(parts,guides):
    rb=setup(o,'COMPOUND')
    rb.mass=446 if isw else 880
    rb.kinematic=True
    rb.keyframe_insert('kinematic',frame=1)
    rb.keyframe_insert('kinematic',frame=fr-1)
    rb.kinematic=False;rb.keyframe_insert('kinematic',frame=fr)
    for fc in curves(o):
        for kp in fc.keyframe_points:kp.interpolation='CONSTANT'
    activate(g)
    assert bpy.ops.rigidbody.constraint_add(type='SLIDER')=={'FINISHED'}
    c=g.rigid_body_constraint;c.object1=rod;c.object2=o;c.disable_collisions=False
    c.use_limit_lin_x=False;c.use_breaking=False;c.use_override_solver_iterations=True;c.solver_iterations=64
world=s.rigidbody_world
world.substeps_per_frame=32
world.solver_iterations=48
world.time_scale=1
world.use_split_impulse=False
cache=world.point_cache
cache.frame_start=1;cache.frame_end=N
assert not cache.use_disk_cache
guide('''A  |  GRAVITY SEATING        BB1261 / SIM01
32 active parent bodies, each with six planar pads around a through-hole.
16 passive studs align the sliders. The perforated plate is a passive triangle mesh.
The slider axis is world Z. No vertical limit, no motor. Each release is keyed on Animated.
After release, gravity and contact determine the vertical motion and seating height.
Test parameters demonstrate controlled assembly, not torque or fastener preload.
Cache embedded in this file. Rebuild in a copy. See README and 02_assets.''')
recenter(plate,1);save(filename)
log('Ready to bake',len(world.collection.all_objects),len(world.constraints.all_objects))
t0=time.perf_counter()
with bpy.context.temp_override(point_cache=cache):
    status=bpy.ops.ptcache.bake(bake=True)
elapsed=time.perf_counter()-t0
assert 'FINISHED' in status and cache.is_baked
log('Rigid cache complete',elapsed)
recenter(plate,N);save(filename)
rows=[]
for obj,rod,f,isw,target in parts:
    xyz=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation
    rows.append([obj.name,rod.name,f,obj['role'],*target,*xyz,float((xyz-target).length)])
tab('02_assets/seating.csv',['name','stud','release','role','x_target','y_target','z_target','x_final','y_final','z_final','delta_m'],rows)
outjson('08_preview/checks/A_bake.json',dict(version=bpy.app.version_string,frames=N,active=32,passive=17,compound_sectors=len(sectors),slider_count=len(guides),baked=cache.is_baked,elapsed_sec=elapsed,sha256_source=srcsha))
log('Max error',max(r[-1] for r in rows),rows[0],rows[1])

