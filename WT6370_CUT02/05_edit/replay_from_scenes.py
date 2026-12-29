"""Native-to-edit playback check. Run only on new scratch location.
Copy five .blend projects and the gas solver cache. Read no pre-rendered PNGs from the original.
Blender 5.3.1 -b --factory-startup --disable-autoexec --python-exit-code 9 -t 8 -P replay_from_scenes.py -- PROJECT NEW_TEMP_DIR
"""
from pathlib import Path
import bpy,sys,time,hashlib,shutil,os,json
from datetime import datetime
inp,dst=[Path(t).resolve() for t in sys.argv[sys.argv.index('--')+1:][:2]]
assert not dst.is_relative_to(inp) and not dst.exists()
dst.mkdir(parents=True)
pieces={'01_project/A_Anchor_seating.blend':('A',[58]),'01_project/B_Rotor_flow.blend':('B',[42]),'01_project/WT6370.blend':('shot_01',[11,197,451,654]),'01_project/C_Shaft_detail.blend':('shaft',[333]),'05_edit/WT6370_CUT02.blend':('edit',[11,50,197,333,451,594,654])}
start=time.monotonic()
for file in pieces:
    f=dst/file;f.parent.mkdir(exist_ok=True)
    shutil.copyfile(inp/file,f)
shutil.copytree(inp/'03_cache/air',dst/'03_cache/air')
assert not list(dst.rglob('*.png')) and len(list(dst.rglob('*.blend')))==5 and len(list(dst.rglob('*.vdb')))==120
result=[]
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for file,(mode,frames) in pieces.items():
    path=dst/file
    assert h(path)==h(inp/file)
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
    s=bpy.context.scene
    assert not bpy.data.libraries
    if mode=='B':
        dom=next(m.domain_settings for o in s.objects for m in o.modifiers if m.type=='FLUID' and m.fluid_type=='DOMAIN')
        assert Path(bpy.path.abspath(dom.cache_directory)).resolve()==dst/'03_cache/air'
    if mode=='A':assert s.rigidbody_world.point_cache.is_baked
    if mode=='edit':
        for strip in s.sequence_editor.strips:
            assert strip.directory.startswith('//') and Path(bpy.path.abspath(strip.directory)).resolve().is_relative_to(dst)
            for ix in frames:
                if strip.left_handle<=ix<strip.right_handle:
                    img=Path(bpy.path.abspath(strip.directory))/strip.elements[ix-int(strip.left_handle)].filename
                    assert img.is_file(),img
        assert len(list(dst.rglob('*.png')))==7
    s.render.threads_mode='FIXED';s.render.threads=8
    s.render.use_persistent_data=True
    s.render.use_stamp_filename=False;s.render.use_stamp_date=False;s.render.use_stamp_render_time=False
    out=dst/'04_render'/mode
    out.mkdir(parents=True,exist_ok=False)
    for n in frames:
        to=out/f'f_{n:04d}.png'
        s.frame_set(n);s.render.filepath=str(to)
        t=time.monotonic()
        bpy.ops.render.render(write_still=True)
        assert to.stat().st_size>100000,(mode,n,to.stat().st_size)
        log=dict(scene=mode,frame=n,elapsed_seconds=round(time.monotonic()-t,2),bytes=to.stat().st_size)
        result.append(log)
        print('NEW_FRAME',mode,n,log['elapsed_seconds'],flush=True)
    assert h(path)==h(inp/file)
doc=dict(Blender=bpy.app.version_string,initial_images=0,blends=5,gas_vdb=120,gas_uni=120,physical_host='same Windows machine, new folder, factory startup, disabled autoexec',time=datetime.now().astimezone().isoformat(timespec='seconds'),elapsed_sec=time.monotonic()-start,records=result)
(dst/'rerender.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf8')
print('CLEAN_PATH_COMPLETE',len(result),flush=True)
