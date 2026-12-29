"""Blender 5.3.1. Recompute in a NEW folder adjacent to, or outside, this package. Never reset the supplied cache.
    blender -b --factory-startup --disable-autoexec --python-exit-code 9 -P recipes/rebake.py -- FOLDER NEW_FOLDER A
    blender -b --factory-startup --disable-autoexec --python-exit-code 9 -P recipes/rebake.py -- FOLDER NEW_FOLDER B [--control]
FOLDER contains 01_project. --control turns off only the film's moving rotor flow obstacles. Geometry stays visible for reference.
"""
from pathlib import Path
import bpy,shutil,sys,time,json,hashlib,os
args=sys.argv[sys.argv.index('--')+1:]
src,output=[Path(x).resolve() for x in args[:2]]
mode=args[2];ctrl='--control' in args
if mode not in ('A','B') or (mode=='A' and ctrl):raise ValueError('Choose A, B, or B --control.')
if output.is_relative_to(src) or output.exists():raise ValueError('Specify a new directory outside the source package.')
name='A_Anchor_seating.blend' if mode=='A' else 'B_Rotor_flow.blend'
a=src/'01_project'/name; b=output/'01_project'/name
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
sha=digest(a)
b.parent.mkdir(parents=True,exist_ok=False)
shutil.copyfile(a,b)
for w in ('02_assets','03_cache/air','08_preview/checks'): (output/w).mkdir(parents=True,exist_ok=True)
if mode=='B':shutil.copyfile(src/'02_assets'/'source_motion.csv',output/'02_assets'/'source_motion.csv')
bpy.ops.wm.open_mainfile(filepath=str(b),use_scripts=False,load_ui=False)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene; s.frame_set(1)
t0=time.perf_counter()
suppressed=[]
if mode=='A':
    cc=s.rigidbody_world.point_cache
    assert not cc.use_disk_cache
    with bpy.context.temp_override(point_cache=cc):
        if cc.is_baked:assert 'FINISHED' in bpy.ops.ptcache.free_bake()
    s.frame_set(1)
    with bpy.context.temp_override(point_cache=cc):assert 'FINISHED' in bpy.ops.ptcache.bake(bake=True)
    assert cc.is_baked
else:
    domain=bpy.data.objects['AIR   /   gas domain']
    def ds():return next(m.domain_settings for m in domain.modifiers if m.type=='FLUID')
    dest=output/'03_cache'/'air'
    assert ds().cache_directory.startswith('//') and Path(bpy.path.abspath(ds().cache_directory)).resolve()==dest
    bpy.ops.object.select_all(action='DESELECT')
    domain.select_set(True);bpy.context.view_layer.objects.active=domain
    if ds().has_cache_baked_data:
        assert 'FINISHED' in bpy.ops.fluid.free_data()
    assert not ds().has_cache_baked_data
    if ctrl:
        for name0 in ('Aerofoil 1','Aerofoil 2','Aerofoil 3','Spinner cowl'):
            obj=bpy.data.objects[name0]
            mod=next(m for m in obj.modifiers if m.type=='FLUID' and m.fluid_type=='EFFECTOR')
            obj.modifiers.remove(mod)
            suppressed.append(name0)
        s.name='B    /    control   /   no rotor obstruction'
        s['motion']='Comparison control. Rotor meshes are reference geometry only and have no gas effector.'
    s.frame_set(1);bpy.context.view_layer.update()
    assert Path(bpy.path.abspath(ds().cache_directory)).resolve()==dest
    assert 'FINISHED' in bpy.ops.fluid.bake_data()
    assert ds().has_cache_baked_data and len(list((dest/'data').glob('*.vdb')))==s.frame_end
s.frame_set(s.frame_end if mode=='A' else int(s.frame_end*.65))
bpy.ops.wm.save_as_mainfile(filepath=str(b),relative_remap=False,compress=True)
assert digest(a)==sha
meta=dict(mode=mode,original_sha256=sha,rebaked_sha256=digest(b),seconds=time.perf_counter()-t0,frames=s.frame_end,disabled_control_obstacles=suppressed)
(output/'08_preview'/'checks'/(mode+'_rebake.json')).write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
print('REBAKE',meta,flush=True)

