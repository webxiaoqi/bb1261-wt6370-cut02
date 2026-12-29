"""Check every frame against the mapped 3D original (no scaling). Python 3.10+, NumPy and FFmpeg. Output in a separate new directory.
Python compare_edit.py PROJECT EMPTY_OUTPUT [--sample]
"""
from pathlib import Path
import json,csv,subprocess,sys,hashlib,struct,math,datetime,os
import numpy as np
r=Path(sys.argv[1]).resolve();dest=Path(sys.argv[2]).resolve()
dest.mkdir(exist_ok=True,parents=True)
q=r/'04_render/edit'
with (r/'05_edit/frame_map.csv').open(encoding='utf-8-sig') as f:table=list(csv.DictReader(f))
if '--sample' not in sys.argv:assert len(table)==672
selection=dest/'inputs.ffconcat'
assert not selection.exists()
# Windows concat uses forward slashes and UTF8.
def esc(p):return p.resolve().as_posix().replace("'","'\\''")
def describe(file):
    with file.open('rb') as f:h=f.read(26)
    assert h[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',h[16:26])==(1920,1080,16,2),file
lines=['ffconcat version 1.0'];ref=lines.copy()
selection2=dest/'edits.ffconcat';assert not selection2.exists()
for i,it in enumerate(table,1):
    assert int(it['master'])==i
    path=(r/it['path']).resolve();assert path.is_relative_to(r)
    ep=q/('S'+it['shot'])/f'f_{i:04d}.png'
    assert ep.resolve().is_relative_to(r)
    describe(path);describe(ep)
    ref.append("file '"+esc(ep)+"'")
    lines.append("file '"+esc(path)+"'")
selection.write_text('\n'.join(lines)+'\n',encoding='utf8')
selection2.write_text('\n'.join(ref)+'\n',encoding='utf8')
def proc(args):
    return subprocess.Popen(['ffmpeg','-v','error','-xerror','-nostdin','-threads','2','-filter_threads','1']+args+['-map','0:v:0','-an','-vf','settb=expr=1/24,setpts=N','-fps_mode','passthrough','-pix_fmt','rgb48le','-f','rawvideo','-'],stdout=subprocess.PIPE,bufsize=1048576)
a=proc(['-f','concat','-safe','0','-i',str(selection)])
b=proc(['-f','concat','-safe','0','-i',str(selection2)])
proof=[]
N=1920*1080*3*2
try:
    for i,it in enumerate(table,1):
        x=a.stdout.read(N);y=b.stdout.read(N)
        assert len(x)==len(y)==N,(i,len(x),len(y))
        if x==y:peak=0;frac=0.;mae=0.
        else:
            diff=np.abs(np.frombuffer(x,dtype='<u2').astype('i4')-np.frombuffer(y,dtype='<u2').astype('i4'))
            peak=int(diff.max());mae=round(float(diff.mean()),8);frac=float(np.count_nonzero(diff>3))/diff.size
        proof.append([i,it['shot'],it['source'],it['frame'],mae,peak,frac,hashlib.sha256(x).hexdigest(),hashlib.sha256(y).hexdigest()])
        if i%48==0:print('checked',i,'worst',max(z[5] for z in proof),flush=True)
    assert not a.stdout.read(1) and not b.stdout.read(1)
    assert a.wait()==0 and b.wait()==0
finally:
    for child in (a,b):
        if child.poll() is None:child.terminate();child.wait()
with (dest/'edit_match.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['master','segment','source','input_frame','mean_abs_delta_16bit','max_delta_16bit','fraction_of_channels_over_3','input_RGB48_sha256','edit_RGB48_sha256']);w.writerows(proof)
report=dict(time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),compared=len(proof),rgb48_byte_identical=sum(item[7]==item[8] for item in proof),worst_abs_step=max(item[5] for item in proof),worst_frame_mean_absolute_step=max(item[4] for item in proof),mean_step=sum(item[4] for item in proof)/len(proof),channel_samples_over_3_fraction=max(item[6] for item in proof),wh='1920x1080',method='Match all RGB16 channel values to native source pixels without resizing. Blender VSE uses float colour conversion. Error units are code values out of 65535.')
(dest/'edit_match.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print(report)
assert report['worst_abs_step']<=3 and report['worst_frame_mean_absolute_step']<1

