"""Check textures, cameras, geometry, local paths, active drivers and settings. No file change."""
import sys, bpy, csv, math, json, hashlib
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root,out=[Path(x).resolve() for x in args[:2]]
mode=args[2]
out.mkdir(parents=True,exist_ok=True)
path=root/'01_project'/('A_Anchor_seating.blend' if mode=='A' else 'B_Rotor_flow.blend')
bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
s=bpy.context.scene
def savecsv(name,fields,rows):
    with (out/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)
def rel(p):
    if not p:return True
    fs=Path(bpy.path.abspath(p)).resolve()
    return p.startswith('//') and fs.is_relative_to(root)
assert rel(s.render.filepath)
d={'project':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'version':bpy.app.version_string,'scene':s.name,'objects':len(s.objects),'mesh_data':len(bpy.data.meshes),'materials':len(bpy.data.materials),'armatures':len(bpy.data.armatures),'lights':len(bpy.data.lights),'linked_libraries':len(bpy.data.libraries),'embedded_images':[i.name for i in bpy.data.images if i.packed_file],'unpacked_files':[i.name for i in bpy.data.images if i.source in ('FILE','SEQUENCE','MOVIE','TILED') and not i.packed_file and (not rel(i.filepath) or not Path(bpy.path.abspath(i.filepath)).is_file())],'fonts':[f.name for f in bpy.data.fonts if f.filepath not in ('','<builtin>') and not f.packed_file],'manual_script_required':False,'screen_code':[t.name for t in bpy.data.texts if t.use_module],'unresolved_modifiers':[],'broken_drivers':[],'geometry_repairs':[],'invalid_matrix_count':0,'paths_outside_project':0,'cache_files_missing':0,'zero_user_counts':{},'render':{'size':[s.render.resolution_x,s.render.resolution_y],'scale':s.render.resolution_percentage,'frames':[s.frame_start,s.frame_end],'fps':s.render.fps/s.render.fps_base,'engine':s.render.engine,'samples':s.cycles.samples,'denoising':s.cycles.use_denoising,'denoiser':s.cycles.denoiser,'format':s.render.image_settings.file_format,'depth':s.render.image_settings.color_depth,'color_mode':s.render.image_settings.color_mode,'view_transform':s.view_settings.view_transform,'look':s.view_settings.look,'exposure':s.view_settings.exposure,'gamma':s.view_settings.gamma,'path':s.render.filepath.replace(chr(92),'/')}}
for attr in ('objects','meshes','materials','cameras','actions','armatures','textures','curves','collections','node_groups','images'):
    c=getattr(bpy.data,attr);d['zero_user_counts'][attr]=sum(a.users==0 and a.name not in ('Render Result','Viewer Node') for a in c)
for mesh in list(bpy.data.meshes):
    clone=mesh.copy()
    if clone.validate(verbose=False,clean_customdata=False):d['geometry_repairs'].append(mesh.name)
    bpy.data.meshes.remove(clone)
assets=[]
for ob in sorted(s.objects,key=lambda a:a.name):
    for mod in ob.modifiers:
        if mod.type=='FLUID' and mod.fluid_type=='DOMAIN':
            cfg=mod.domain_settings
            if not rel(cfg.cache_directory):d['paths_outside_project']+=1
            cache=Path(bpy.path.abspath(cfg.cache_directory))
            for f in range(1,s.frame_end+1):
                if not (cache/'data'/f'fluid_data_{f:04d}.vdb').is_file() or not (cache/'config'/f'config_{f:04d}.uni').is_file():d['cache_files_missing']+=1
        if mod.type in ['ARMATURE','BOOLEAN','LATTICE','HOOK'] and getattr(mod,'object',None) is None:d['unresolved_modifiers'].append(ob.name)
    ad=ob.animation_data
    assets.append([ob.name,ob.type,ob.parent.name if ob.parent else '',ob.hide_render,' / '.join(x.name for x in ob.users_collection),' | '.join(sl.material.name for sl in ob.material_slots if sl.material),' | '.join(m.type for m in ob.modifiers),ad.action.name if ad and ad.action else '',len(ad.drivers) if ad else 0])
d['rigid_cached']=bool(s.rigidbody_world and s.rigidbody_world.point_cache.is_baked)
d['rigid_bodies']=sum(o.rigid_body is not None for o in s.objects)
d['fluid_modifiers']=sum(m.type=='FLUID' for o in s.objects for m in o.modifiers)
savecsv(mode+'_inventory.csv',['object','type','parent','hide_render','collection','materials','modifiers','action','drivers'],assets)
cam=s.camera
assert cam.animation_data and cam.animation_data.action and cam.constraints
rows=[]
drivers=[o for o in s.objects if o.animation_data and o.animation_data.drivers]
points=[]
# Verify the seating path and the actual blade-tip sweep stay visible in camera.
if mode=='A':
    watched=[o for o in s.objects if 'stud_index' in o]
else:
    watched=[bpy.data.objects['Aerofoil '+str(n)] for n in (1,2,3)]
    for ob in watched:
        pts=[p.co.copy() for p in ob.data.vertices]
        points.append([min(pts,key=lambda p:p.z),max(pts,key=lambda p:p.z),max(pts,key=lambda p:p.x),min(pts,key=lambda p:p.x)])
out_of_frame=[]
for f in range(1,s.frame_end+1):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    cx=cam.evaluated_get(dg)
    m=cx.matrix_world.copy()
    view=m.inverted()
    for obj in drivers:
        for drv in obj.animation_data.drivers:
            if not drv.driver.is_valid:d['broken_drivers'].append([obj.name,f])
    if not all(math.isfinite(v) for row in m for v in row):d['invalid_matrix_count']+=1
    xx=[];yy=[]
    for i,ob in enumerate(watched):
        mx=view@ob.evaluated_get(dg).matrix_world
        if mode=='A':
            rad=.43 if ob['role']=='washer' else .36
            ht=.06 if ob['role']=='washer' else .248
            vtx=[Vector((rad*math.cos(a*math.pi/8),rad*math.sin(a*math.pi/8),b*ht)) for a in range(16) for b in (-1,1)]
        else:vtx=points[i]
        for v in vtx:
            p=mx@v;assert p.z<0
            x=.5+cx.data.lens*p.x/(-36*p.z);y=.5+cx.data.lens*p.y/(-20.25*p.z)
            xx.append(x);yy.append(y)
        if not all(math.isfinite(v) for row in mx for v in row):d['invalid_matrix_count']+=1
    if min(xx)<0 or max(xx)>1 or min(yy)<0 or max(yy)>1:out_of_frame.append(f)
    rows.append([f,*m.translation,*tuple(m.to_quaternion()),cx.data.lens,min(xx),max(xx),min(yy),max(yy)])
savecsv(mode+'_camera.csv',['frame','x','y','z','qw','qx','qy','qz','lens_mm','xmin','xmax','ymin','ymax'],rows)
d['distinct_camera_positions']=len(set(tuple(t[1:4]) for t in rows));d['watch_outside']=out_of_frame
d['camera']=cam.name
d['watch_bounds']=[min(t[-4] for t in rows),max(t[-3] for t in rows),min(t[-2] for t in rows),max(t[-1] for t in rows)]
(out/(mode+'_scene.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('SCENE',json.dumps(d,ensure_ascii=False),flush=True)
assert not any(d[k] for k in ['linked_libraries','geometry_repairs','unpacked_files','fonts','screen_code','unresolved_modifiers','broken_drivers','invalid_matrix_count','cache_files_missing','paths_outside_project'])
assert d['distinct_camera_positions']==120 and d['render']['depth']=='16' and d['render']['frames']==[1,120] and d['render']['fps']==24

