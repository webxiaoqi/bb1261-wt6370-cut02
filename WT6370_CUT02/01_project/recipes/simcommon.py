"""WT6370 SIM01. Blender 5.3.1. R05 is read as a source only; deliverable .blends are self-contained apart from the included gas data."""
import bpy, sys, os, json, time, hashlib, math, csv
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
from math import pi, radians, cos, sin, tau, sqrt, acos
args = sys.argv[sys.argv.index('--')+1:]
src, dest = (Path(x).resolve() for x in args[:2])
srcsha='b7f060874245db5d82a71575a79813cb4bd42677a4bc837904115a2e85a8f957'
assert hashlib.sha256(src.read_bytes()).hexdigest()==srcsha, "Expected the unchanged WT6370 R05 source."
assert dest!=src.parent and dest!=src.parent.parent and src not in dest.parents
for name in ['01_project','02_assets','03_cache','04_render','08_preview/checks']:
    (dest/name).mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
O=bpy.data.objects
H=5.06
HY=-1.125
def log(*a): print('SIM01',*a,flush=True)
def outjson(p,d):
    (dest/p).write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
def tab(p,fields,rows):
    with (dest/p).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)
def coll(name):
    q=bpy.data.collections.new(name);s.collection.children.link(q)
    return q
def move(o,c):
    for z in list(o.users_collection):z.objects.unlink(o)
    c.objects.link(o)
    return o
def new(n,dat,c):
    o=O.new(n,dat);c.objects.link(o);return o
def activate(o):
    if bpy.context.active_object: bpy.context.active_object.select_set(False)
    o.hide_select=False;o.hide_set(False);o.select_set(True)
    bpy.context.view_layer.objects.active=o
def curves(o):
    ad=o.animation_data
    if ad and ad.action:
        for lay in ad.action.layers:
            for st in lay.strips:
                for bag in st.channelbags:
                    yield from bag.fcurves
def check_empty(filename):
    if (dest/'01_project'/filename).exists():raise ValueError('Use a fresh output directory.')
def clean():
    for a in list(bpy.data.actions):
        a.use_fake_user=False
    for c in list(bpy.data.collections):
        if not c.all_objects and not c.children:bpy.data.collections.remove(c)
    bpy.data.orphans_purge(do_recursive=True)
def prep(mode,frames):
    s.frame_set(672)
    for a in list(bpy.data.texts):bpy.data.texts.remove(a)
    for k in list(s.keys()): del s[k]
    s.timeline_markers.clear()
    keep=[]
    for o in list(s.objects):
        c=o.users_collection[0].name[:2] if o.users_collection else ''
        if c=='13' or (mode=='A' and c not in ('01','02')):continue
        keep.append(o)
    gone=[o for o in s.objects if o not in keep]
    bpy.data.batch_remove(gone)
    for o in keep:
        for key in ['seated_frame','start_frame','seat','assembly_contact','seated','approach_start','start','target','target_contact','motion','installed']:
            if key in o: del o[key]
        if o.animation_data and (mode=='A' or o.name not in ['RIG | Drive','Main drive','Rotor carrier']):
            p=o.matrix_basis.copy()
            o.animation_data_clear()
            o.matrix_basis=p
    s.frame_start=1;s.frame_end=frames;s.frame_set(1)
    s.render.fps=24;s.render.engine='CYCLES'
    s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
    s.render.use_motion_blur=False
    s.render.threads_mode='FIXED';s.render.threads=6
    s.render.use_persistent_data=False
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='16';s.render.use_stamp_filename=False
    s.render.use_stamp_date=False;s.render.use_stamp_render_time=False;s.render.use_stamp_time=True
    s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=25
    s.render.filepath='//../04_render/'+mode+'/f_'
    s.cycles.samples=12;s.cycles.use_denoising=False;s.cycles.volume_bounces=0
    s.cycles.use_adaptive_sampling=False
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.
    s['job']='BB-1261 / 6370  |  SIM01 '+mode+'  |  Independent study'
    s['source']='WT6370 R05. Geometry reused by the same creator. Not additional billed duration.'
    s['scale_note']='Demonstrator units. 1 BU = 1 m in this study. Not manufacturer dimensions or measured operating loads.'
    for scr in bpy.data.screens:
        for ar in scr.areas:
            if ar.type=='VIEW_3D':
                sp=ar.spaces.active;sp.overlay.show_overlays=False
                sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=8
                sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.clip_start=.01;sp.clip_end=500
    for m in bpy.data.materials:
        if m.name[:2].isdigit() and m.name[:2] in ('03','04','05','06','07','08','09','11','12','02','01'):
            m.diffuse_color=(*{'03':(.54,.62,.73),'04':(.73,.84,.91),'05':(.045,.082,.14),'06':(.02,.024,.034),'07':(.007,.23,.24),'08':(.008,.51,.63),'09':(.96,.42,.04),'11':(1,.044,.012),'12':(.028,.062,.11),'02':(.87,.87,.85),'01':(.8,.87,.94)}[m.name[:2]],1)
    clean()
    bpy.context.view_layer.update()
def guide(content):
    t=bpy.data.texts.new('START HERE  |  BB1261')
    t.write(content+'\n');t.use_fake_user=True
def camera(name,points,lens=57):
    c=coll('90   /   Camera path')
    cam=new(name,bpy.data.cameras.new(name),c);cam.data.lens=lens
    cam.data.sensor_width=36;cam.data.clip_start=.015;cam.data.clip_end=520
    cam.data.display_size=.28;cam.data.passepartout_alpha=1;s.camera=cam
    target=new(name+'  /  Gaze',None,c);target.empty_display_size=.15
    con=cam.constraints.new('TRACK_TO');con.target=target;con.track_axis='TRACK_NEGATIVE_Z';con.up_axis='UP_Y'
    for f,az,el,h,x,y,z in points:
        a=radians(az);e=radians(el);d=h*lens/20.25
        target.location=(x,y,z);target.keyframe_insert('location',frame=f)
        cam.location=target.location+Vector((cos(e)*sin(a),-cos(e)*cos(a),sin(e)))*d
        cam.keyframe_insert('location',frame=f)
    for o in [cam,target]:
        for fc in curves(o):
            for k in fc.keyframe_points:k.handle_left_type='AUTO_CLAMPED'; k.handle_right_type='AUTO_CLAMPED'
    for scr in bpy.data.screens:
        for ar in scr.areas:
            if ar.type=='VIEW_3D':ar.spaces.active.camera=cam
    return cam
def save(filename):
    path=dest/'01_project'/filename
    assert path.resolve()!=src
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False,compress=True)=={'FINISHED'}
def recenter(focus,frame):
    bpy.ops.object.select_all(action='DESELECT')
    activate(focus);s.frame_set(frame)
    bpy.context.view_layer.update()

