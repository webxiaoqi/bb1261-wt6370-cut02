"""Read-only verification. Python 3.10+, no dependencies. Usage: python 05_edit/verify_files.py
Run after extracting the entire archive. Compare the printed ledger SHA-256 with ledger_sha256 in the public RELEASE.json.
"""
from pathlib import Path
import hashlib,sys,re,struct,json,csv
root=Path(__file__).resolve().parents[1]
def check(condition,msg):
    if not condition:raise ValueError(str(msg))
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):h.update(block)
    return h.hexdigest()
def readrows(path):
    with (root/path).open(encoding='utf-8-sig',newline='') as fh:return list(csv.DictReader(fh))
def run():
    ledger=root/'SHA256SUMS.txt'
    print('Manifest SHA-256:',digest(ledger),flush=True)
    names=set();size=0
    for number,row in enumerate(ledger.read_text(encoding='utf-8-sig').splitlines(),1):
        h,sep,rel=row.partition('  ')
        check(sep and re.fullmatch('[0-9a-f]{64}',h) and rel and rel not in names,('Bad ledger entry',number))
        p=root/rel
        check(p.resolve().is_relative_to(root) and not p.is_symlink() and p.is_file(),('Missing or invalid',rel))
        check(p.stat().st_size>0 and digest(p)==h,('File changed',rel))
        if rel.startswith('04_render/') and rel.endswith('.png'):
            with p.open('rb') as f:head=f.read(26)
            check(head.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>IIBB',head[16:26])==(1920,1080,16,2),('Expected full HD 16-bit RGB PNG',rel))
        names.add(rel);size+=p.stat().st_size
        if number%250==0:print('Checked',number,'files',flush=True)
    doc=json.loads((root/'manifest.json').read_text(encoding='utf-8-sig'))
    check(doc['version']=='CUT02' and doc['rate']==24 and doc['seconds']==28 and doc['master'] in names,'Unexpected version or master')
    cuts=readrows('shotlist.csv');frames=readrows('05_edit/frame_map.csv')
    check(len(cuts)==7 and len(frames)==672,'Unexpected frame or shot count')
    expected=1
    for cut in cuts:
        start,end=int(cut['start']),int(cut['end'])
        check(start==expected and end-start+1==int(cut['frames']),'Shot boundary mismatch')
        for k in ['source','contact','same_frame','preview']:check(cut[k] in names,cut[k])
        for i in range(start,end+1):
            row=frames[i-1]
            check(int(row['master'])==i and row['shot']==cut['shot'] and int(row['frame'])==int(cut['source_first'])+(i-start)*int(cut['step']),('Wrong source assignment',i))
            check(row['path'] in names and row['output'] in names and row['output']=='04_render/edit/S'+row['shot']+'/f_%04d.png'%i,('Frame not listed',i))
        expected=end+1
    check(expected==673,'Wrong end frame')
    check(sum(k.startswith('04_render/') and k.endswith('.png') for k in names)==1617,'Expected 1617 lossless frames')
    check(sum(k.endswith('.blend') for k in names)==5,'Expected 5 Blender files')
    for ending in ['.vdb','.uni']:check(sum(k.startswith('03_cache/air/') and k.endswith(ending) for k in names)==120,'Gas cache count')
    print('PASS',len(names),'files and',size,'bytes match the ledger. 7 shots, 672 timeline frames, 1617 PNGs, 5 Blender files. Extra local files are ignored.')
if __name__=='__main__':
    try:run()
    except (OSError,ValueError,KeyError,IndexError) as err:print('FAIL',err,file=sys.stderr);sys.exit(1)
