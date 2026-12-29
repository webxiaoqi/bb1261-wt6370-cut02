"""Render one scene into a new directory. No .blend is saved."""
import bpy,sys,os,json,time
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:]
folder=Path(a[0]).resolve()
mode=a[1]
assert mode in ['A','B']
out=Path(a[2]).resolve()
out.mkdir(exist_ok=True,parents=True)
lst=[]
for item in a[3].split(','):
    n=list(map(int,item.split('-')))
    if len(n)==1:lst.append(n[0])
    else:lst.extend(list(range(n[0],n[1]+1)))
source=folder/'01_project'/('A_Anchor_seating.blend' if mode=='A' else 'B_Rotor_flow.blend')
assert source.is_file()
bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False,load_ui=False)
s=bpy.context.scene
assert min(lst)>=1 and max(lst)<=s.frame_end
if len(a)>4:s.render.resolution_percentage=int(a[4])
if len(a)>5:s.cycles.samples=int(a[5])
if len(a)>6:s.render.threads=int(a[6])
s.render.use_persistent_data=True
t0=time.perf_counter()
for f in lst:
    dst=out/f'f_{f:04d}.png'
    if dst.is_file():continue
    t=time.perf_counter()
    s.frame_set(f)
    s.render.filepath=str(out/f'working_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    Path(s.render.filepath).rename(dst)
    print('RESULT',mode,f,'frame_sec',round(time.perf_counter()-t,3),'total',round(time.perf_counter()-t0,1),flush=True)

