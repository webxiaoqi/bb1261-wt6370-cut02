"""Controlled re-bake of A. Never writes the original blend. Use a new, empty scratch folder as argument 2."""
import sys,bpy,math,os,csv,json,time,hashlib
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
root,out=[Path(x).resolve() for x in args[:2]]
src=root/'01_project'/'A_Anchor_seating.blend'
assert not out.is_relative_to(root) and not (out/'test.blend').exists()
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False,load_ui=False)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene; O=bpy.data.objects
cache=s.rigidbody_world.point_cache
assert cache.is_baked and not cache.use_disk_cache
def objects():
    return sorted([o for o in s.objects if 'role' in o and o['role'] in ('nut','washer')],key=lambda o:o.name)
def read():
    rows={}
    for f in range(1,121):
        s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
        rows[f]={o.name:tuple(o.evaluated_get(dg).matrix_world.translation) for o in objects()}
    return rows
obs=objects()
assert len(obs)==32
original=read()
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'test.blend'),compress=True,relative_remap=False)
def unbake():
    with bpy.context.temp_override(point_cache=cache):
        assert 'FINISHED' in bpy.ops.ptcache.free_bake()
    s.frame_set(1)
def bake():
    with bpy.context.temp_override(point_cache=cache):
        assert 'FINISHED' in bpy.ops.ptcache.bake(bake=True)
    assert cache.is_baked
unbake()
plate=bpy.data.objects['Anchor plate']
bpy.ops.object.select_all(action='DESELECT')
plate.select_set(True);bpy.context.view_layer.objects.active=plate
assert 'FINISHED' in bpy.ops.rigidbody.object_remove()
assert plate.rigid_body is None
s.frame_end=55;cache.frame_end=55
bake()
s.frame_set(1)
control=[]
obj=O['Keeper 13']
for f in range(1,56):
    s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    z=obj.evaluated_get(dg).matrix_world.translation.z
    control.append([f,original[f][obj.name][2],z])
with (out/'A_counterfactual.csv').open('w',encoding='utf-8-sig',newline='') as fd:
    w=csv.writer(fd);w.writerow(['frame','supported_z_m','no_plate_z_m']);w.writerows(control)
info=dict(part=obj.name,removed='Anchor plate collision only',test_frame=30,cache_frames=55,supported=control[29][1],without=control[29][2],before_release_abs_max=max(abs(a-b) for f,a,b in control if f<5),sha256_source=hashlib.sha256(src.read_bytes()).hexdigest())
assert info['without']<0 and abs(info['supported']-1.26)<.0001
(out/'A_counterfactual.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
print('CONTROL',info,flush=True)

