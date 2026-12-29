"""Render and inspect the Blender video edit without changing input files."""
from pathlib import Path
import bpy, sys, json, csv, os, time,hashlib
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
newdir=Path(args[1]).resolve()
newdir.mkdir(parents=True,exist_ok=True)
target=root/'05_edit/WT6370_CUT02.blend'
bpy.ops.wm.open_mainfile(filepath=str(target),use_scripts=False,load_ui=False)
s=bpy.context.scene;se=s.sequence_editor
assert len(se.strips)==7 and s.frame_start==1 and s.frame_end==672 and s.render.use_sequencer
assert s.render.fps==24 and s.render.fps_base==1 and s.render.resolution_percentage==100
assert s.render.resolution_x==1920 and s.render.resolution_y==1080 and int(s.render.image_settings.color_depth)==16
assert not bpy.data.libraries and len(bpy.data.texts)==0
with (root/'05_edit/frame_map.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
assert len(rows)==672
files=[]
for i,cue in enumerate(rows,1):
    active=[t for t in se.strips if t.left_handle<=i<t.right_handle and not t.mute]
    assert len(active)==1,(i,len(active))
    st=active[0];assert st.type=='IMAGE' and st.directory.startswith('//') and not st.use_proxy and st.channel==int(cue["channel"])
    p=(Path(bpy.path.abspath(st.directory))/st.elements[int(i-st.left_handle)].filename).resolve()
    assert st.transform.scale_x==st.transform.scale_y==1 and not st.transform.offset_x and not st.transform.offset_y
    expected=root/cue['path']
    assert p.is_file() and p==expected and p.is_relative_to(root),(i,p,expected)
    files.append(p)
assert len(set(files))==672
s.render.use_overwrite=False
bpy.context.preferences.system.memory_cache_limit=1024
s.render.threads_mode='FIXED';s.render.threads=6
s.render.image_settings.compression=18
s.render.use_stamp_filename=False;s.render.use_stamp_render_time=False;s.render.use_stamp_date=False
if args[2]=='all':
    s.frame_set(1)
    with (root/'shotlist.csv').open(encoding='utf-8-sig') as f:cuts=list(csv.DictReader(f))
    assert len(cuts)==7
    import ctypes
    guard=None
    try:
        if os.name=='nt':
            guard=ctypes.windll.kernel32.SetThreadExecutionState
            print('POWER_ACTIVE',int(bool(guard(0x80000001))),flush=True)
        for cut in cuts:
            a,b=int(cut['start']),int(cut['end'])
            shots=newdir/('S'+cut['shot'])
            shots.mkdir(exist_ok=True)
            s.frame_end=b;s.frame_start=a;s.frame_set(a)
            s.render.filepath=str(shots/'f_')
            bpy.ops.render.render(animation=True)
            assert all((shots/('f_%04d.png'%i)).stat().st_size>100000 for i in range(a,b+1))
            print('FINISH_CUT',cut['shot'],a,b,flush=True)
    finally:
        if guard:print('POWER_RELEASED',int(bool(guard(0x80000000))),flush=True)
    assert len(list(newdir.glob('S??/f_*.png')))==672
else:
    for f in [int(a) for a in args[2].split(',')]:
        s.frame_set(f)
        p=newdir/f'f_{f:04d}.png'
        s.render.filepath=str(p)
        if not p.is_file():bpy.ops.render.render(write_still=True)
        assert p.stat().st_size>100000,p
print('CUT_RENDERED',len(list(newdir.glob('S??/f_*.png' if args[2]=='all' else 'f_*.png'))),'matched 672 mapped sources, no missing frames, no overlap',flush=True)
