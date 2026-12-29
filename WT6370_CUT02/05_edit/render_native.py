"""Render native CUT02 source PNGs. Use Blender in background mode, load with factory settings and disable automatic scripts.
Arguments after -- are PROJECT FOLDER, OUTPUT FOLDER, mode. Mode is main, extra, all, or selected rows e.g. A:58,B:60,shaft:333,R:11.
Only generates new files and resumes matching images previously recorded by this script. Does not save changes into .blend. 
"""
from pathlib import Path
import sys,os,bpy,struct,zlib,hashlib,time,datetime,json,shutil,ctypes
args=sys.argv[sys.argv.index('--')+1:]
p,d=[Path(v).resolve() for v in args[:2]]
kind=args[2]
first={'A':[58]+[i for i in range(4,115,2) if i!=58],'B':[60]+[i for i in range(1,85) if i!=60],'shaft':[333]+[i for i in range(317,350) if i!=333]}
other={k:[i for i in range(1,121) if i not in first[k]] for k in ('A','B')}
main=[(k,[first[k][0]]) for k in ('A','B','shaft')]+[(k,first[k][1:]) for k in ('A','B','shaft')]
extras=[(k,other[k]) for k in ('A','B')]
def select():
    if kind=='main':return main
    if kind=='extra':return extras
    if kind=='all':return main+extras
    which={}
    for it in kind.split(','):
        k,no=it.split(':')
        which.setdefault(k,[]).append(int(no))
    return list(which.items())
modes={'A':'A_Anchor_seating','B':'B_Rotor_flow','shaft':'C_Shaft_detail','R':'WT6370'}
def digest(q):return hashlib.sha256(q.read_bytes()).hexdigest()
def check(q):
    b=q.read_bytes()
    assert b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',b[16:26])==(1920,1080,16,2),(q,b[16:26])
    i=8;hh=hashlib.sha256()
    while i<len(b):
        n=int.from_bytes(b[i:i+4],'big')
        tag=b[i+4:i+8];val=b[i+8:i+8+n]
        assert (zlib.crc32(tag+val)&0xffffffff)==int.from_bytes(b[i+n+8:i+n+12],'big')
        if tag==b'IDAT':hh.update(val)
        if tag in (b'tEXt',b'iTXt',b'zTXt'):assert not any(t in val for t in [b'D:\\',b'C:\\',b'D:/',b'C:/',b'/Users/'])
        i+=n+12
    assert i==len(b) and tag==b'IEND'
    return hh.hexdigest()
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
d.mkdir(parents=True,exist_ok=True)
journal=Path(args[3]).resolve() if len(args)>3 else d/'render_log.jsonl'
prior={}
if journal.exists():
    for row in journal.read_text(encoding='utf-8-sig').splitlines():
        if row.strip():
            data=json.loads(row);prior[(data['mode'],data['frame'])]=data
steps=select()
start=time.monotonic()
total=sum(len(fr) for k,fr in steps)
done=0
def source(k,seq):
    global done
    path=p/'01_project'/(modes[k]+'.blend')
    hash0=digest(path)
    dst=d/('shot_01' if k=='R' else k);dst.mkdir(exist_ok=True,parents=True)
    pending=[]
    for f in seq:
        image=dst/f'f_{f:04d}.png'
        if image.exists():
            hist=prior.get((k,f))
            assert hist and hist['project_sha']==hash0 and hist['sha256']==digest(image) and hist['stream_id']==check(image),('existing file',image)
            done+=1
        else:pending.append(f)
    if not pending:return
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
    s=bpy.context.scene
    assert s.render.fps==24 and s.render.fps_base==1 and s.render.engine=='CYCLES'
    assert min(pending)>=s.frame_start and max(pending)<=s.frame_end
    if k=='A':assert s.rigidbody_world.point_cache.is_baked
    if k=='B':
        dom=next(m.domain_settings for ob in s.objects for m in ob.modifiers if m.type=='FLUID' and m.fluid_type=='DOMAIN')
        assert dom.has_cache_baked_data and dom.resolution_max==112
        assert Path(bpy.path.abspath(dom.cache_directory)).resolve()==p/'03_cache/air'
    if k=='shaft':assert s.render.use_border and s.render.use_crop_to_border
    s.render.threads_mode='FIXED';s.render.threads=8
    s.render.use_persistent_data=True
    s.render.use_stamp_filename=False;s.render.use_stamp_date=False;s.render.use_stamp_render_time=False
    for f in pending:
        assert shutil.disk_usage(dst).free>=4_000_000_000
        before=time.monotonic()
        image=dst/f'f_{f:04d}.png'
        temp=dst/('frame_%d_temp_%s.png'%(f,os.getpid()))
        assert not image.exists() and not temp.exists()
        print('BEGIN',now(),k,f,flush=True)
        s.frame_set(f);s.render.filepath=str(temp)
        bpy.ops.render.render(write_still=True)
        stream=check(temp)
        if temp.resolve().parent!=dst or image.parent!=dst:raise ValueError('invalid frame path')
        temp.rename(image)
        dt=round(time.monotonic()-before,3)
        row=dict(time=now(),mode=k,frame=f,seconds=dt,scene=s.name,project_sha=hash0,samples=s.cycles.samples,engine='CYCLES',bytes=image.stat().st_size,sha256=digest(image),stream_id=stream)
        with journal.open('a',encoding='utf-8') as log:log.write(json.dumps(row,ensure_ascii=False)+'\n')
        done+=1
        print('OK',k,f,dt,'count',done,'of',total,'elapsed',round(time.monotonic()-start,1),flush=True)
    assert digest(path)==hash0
system_required=None
try:
    if os.name=='nt':
        system_required=ctypes.windll.kernel32.SetThreadExecutionState
        print('POWER_ACTIVE',int(bool(system_required(0x80000001))),now(),flush=True)
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    for mode,nums in steps:source(mode,nums)
    assert done==total
    print('RENDER_ALL_OK',done,now(),flush=True)
finally:
    if system_required:print('POWER_RELEASED',int(bool(system_required(0x80000000))),now(),flush=True)
