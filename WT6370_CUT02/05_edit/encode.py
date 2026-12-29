"""Re-encode WT6370_CUT02 from the full 16-bit composite PNGs.
Python 3.10+, FFmpeg and ffprobe on PATH. No Blender plugins are needed.
    python 05_edit/encode.py NEW_DIRECTORY
This script will not overwrite existing media. All movie files are silent.
"""
from pathlib import Path
import json,csv,sys,hashlib,struct,subprocess,zlib,os
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
for folder in ['07_output','08_preview/shots','08_preview/checks']:(out/folder).mkdir(exist_ok=True,parents=True)
src=root/'04_render/edit'
import tempfile
files=sorted(src.glob('S??/f_*.png'))
assert len(files)==672 and [p.name for p in files]==[f'f_{n:04d}.png' for n in range(1,673)]
assert sorted(set(p.parent.name for p in files))==[f'S{n:02d}' for n in range(1,8)]
temp=tempfile.TemporaryDirectory(prefix='WT_CUT02_')
def concat(start,n):
    assert start>=1 and n<=672 and start+n<=673
    selected=files[start-1:start+n-1]
    assert len(selected)==n
    fc=Path(temp.name)/('list%d_%d.ffconcat'%(start,n))
    entries=['ffconcat version 1.0']
    for p in selected:
        assert p.resolve().is_relative_to(root)
        s=p.resolve().as_posix()
        assert '\n' not in s and '\r' not in s
        entries.append("file '"+s.replace("'","'\\''")+"'")
    fc.write_text('\n'.join(entries)+'\n',encoding='utf-8')
    return str(fc)
def inspect_png(p):
    data=p.read_bytes()
    assert data[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',data[16:26])==(1920,1080,16,2),p
    idx=8;h=hashlib.sha256()
    while idx<len(data):
        ln=struct.unpack('>I',data[idx:idx+4])[0]
        typ=data[idx+4:idx+8]
        val=data[idx+8:idx+8+ln]
        crc=struct.unpack('>I',data[idx+8+ln:idx+12+ln])[0]
        assert zlib.crc32(typ+val)&0xffffffff==crc,p
        if typ==b'IDAT':h.update(val)
        idx+=12+ln
    assert typ==b'IEND' and idx==len(data)
    return h.hexdigest()
assert len(set(map(inspect_png,files)))==672
print('PNG16 checked',flush=True)
def base(start,n):
    return ['ffmpeg','-nostdin','-n','-xerror','-v','error','-threads','4','-filter_threads','2','-f','concat','-safe','0','-r','24','-i',concat(start,n),'-map_metadata','-1','-an','-sn']
def code(movie,n,first=1,w=1920,h=1080,crf=14):
    print('encode',movie.name,n,flush=True)
    vf=f'scale={w}:{h}:in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p,setsar=1'
    keys=['-force_key_frames','expr:eq(n,0)+eq(n,22)+eq(n,78)+eq(n,316)+eq(n,349)+eq(n,552)+eq(n,636)'] if n==672 else []
    subprocess.run(base(first,n)+keys+['-vf',vf,'-frames:v',str(n),'-c:v','libx264','-preset','medium' if n==672 else 'fast','-threads','4','-crf',str(crf),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',str(movie)],check=True)
    d=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,duration,nb_read_frames,color_space,pix_fmt','-of','json',str(movie)]))['streams']
    assert len(d)==1
    v=d[0];assert v['codec_type']=='video' and v['codec_name']=='h264' and v['width']==w and v['height']==h
    assert v['color_space']=='bt709' and v['pix_fmt']=='yuv420p'
    assert v['r_frame_rate']==v['avg_frame_rate']=='24/1' and int(v['nb_read_frames'])==n and abs(float(v['duration'])-n/24)<1.e-6
    v['sha256']=hashlib.sha256(movie.read_bytes()).hexdigest();v['bytes']=movie.stat().st_size
    return v
def sheet(target,n,first=1):
    mid=(n-1)//2
    filt=f"select='eq(n,0)+eq(n,{mid})+eq(n,{n-1})',scale=480:270:flags=lanczos,format=rgb24,tile=3x1:padding=5:margin=5:color=0x112633"
    subprocess.run(base(first,n)+['-vf',filt,'-frames:v','1','-update','1',str(target)],check=True)
    assert struct.unpack('>II',target.read_bytes()[16:24])==(1460,280)
    return [first,first+mid,first+n-1]
master=out/'07_output/WT6370_CUT02_1080p24.mp4'
review=out/'08_preview/CUT02_review.mp4'
log={'master':code(master,672),'review':code(review,672,1,960,540,23),'sequencer_frames':672,'shots':{}}
with (root/'shotlist.csv').open('rt',encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        first=int(row['start']);n=int(row['frames'])
        t=code(out/row['preview'],n,first,640,360,24)
        t['contact_frames']=sheet(out/row['contact'],n,first)
        log['shots'][row['shot']]=t
(out/'08_preview/checks/encoding.json').write_text(json.dumps(log,indent=2)+'\n',encoding='utf-8')
temp.cleanup()
print('PASS master + review + 7 previews',log['master']['sha256'],flush=True)
