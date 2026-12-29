"""Restore and check the Blender project. Python 3.10+, no dependencies."""
from pathlib import Path,PurePosixPath
import json,hashlib,zipfile,time,shutil,sys,os,re,urllib.request,subprocess,argparse
base=Path(__file__).resolve().parent
index=json.loads((base/'RELEASE.json').read_text('utf-8'))
repo='webxiaoqi/bb1261-wt6370-cut02'
release='cut02-public.1'
rootname='WT6370_CUT02'
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(path):
    d=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):d.update(block)
    return d.hexdigest()
def fetch(item,cache):
    name=item['name']
    check(re.fullmatch(r'WT6370-[0-9]{2}-[a-z]+-[0-9]{3}\.zip',name),name)
    p=cache/name
    check(not p.is_symlink(),name)
    if not args.local and not p.exists():
        url=f'https://github.com/{repo}/releases/download/{release}/{name}'
        t=p.with_suffix('.zip.partial')
        check(not t.is_symlink(),name)
        for k in range(5):
            try:
                pos=t.stat().st_size if t.exists() else 0
                if pos==item['bytes'] and digest(t)==item['sha256']:t.replace(p);break
                if pos>=item['bytes']:pos=0
                h={'User-Agent':'WT6370-public-restorer/1.0'}
                if pos:h['Range']=f'bytes={pos}-'
                with urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=120) as r:
                    check(r.url.startswith('https://'),'HTTPS required')
                    if r.status==206:check(r.headers.get('Content-Range','').startswith(f'bytes {pos}-'),'bad range')
                    else:check(r.status==200,'download failed');pos=0
                    with t.open('ab' if pos else 'wb') as dest:
                        for block in iter(lambda:r.read(1024*256),b''):
                            dest.write(block)
                            check(dest.tell()<=item['bytes'],'response too large')
                check(t.stat().st_size==item['bytes'] and digest(t)==item['sha256'],'download checksum mismatch')
                t.replace(p);break
            except (OSError,ValueError) as e:
                if k==4:raise
                print('Retrying',name,'after',type(e).__name__,flush=True);time.sleep(2**k)
    check(p.is_file() and p.stat().st_size==item['bytes'] and digest(p)==item['sha256'],'Missing or changed ZIP: '+name)
    return p
def validate_name(s):
    parts=PurePosixPath(s).parts
    check(not any(c in s for c in ('\\',':','\x00')) and len(parts)>1 and parts[0]==rootname and '..' not in parts and '/'.join(parts)==s,s)
    return parts
def restore():
    check((index['repository'],index['tag'],index['directory'])==(repo,release,rootname),'Wrong release index')
    target=args.dest.resolve();root=target/rootname
    check(not root.is_symlink(),'Use an ordinary folder')
    target.mkdir(parents=True,exist_ok=True)
    cache=args.local.resolve() if args.local else target/'.public-downloads'
    if not args.local:cache.mkdir(exist_ok=True)
    seen=set();ledger=None
    local_ledger=root/'SHA256SUMS.txt'
    if local_ledger.is_file() and digest(local_ledger)==index['ledger_sha256']:
        ledger={r[66:]:r[:64] for r in local_ledger.read_text('utf8').splitlines()}
        ledger['SHA256SUMS.txt']=index['ledger_sha256']
    for num,item in enumerate(index['assets'],1):
        print('%d/%d'%(num,len(index['assets'])),item['name'],flush=True)
        if ledger and not args.local and not args.keep and item.get('paths'):
            group=item['paths']
            check(len(set(group))==item['count'] and not seen.intersection(group),item['name'])
            for rel in group:
                validate_name(rootname+'/'+rel)
                check(rel in ledger and (root/rel).resolve().is_relative_to(root) and not (root/rel).is_symlink(),rel)
            if all((root/rel).is_file() and digest(root/rel)==ledger[rel] for rel in group):
                seen.update(group)
                print('Already verified',len(group),'files',flush=True)
                continue
        p=fetch(item,cache)
        with zipfile.ZipFile(p) as z:
            if num==1:
                raw=z.read(rootname+'/SHA256SUMS.txt')
                check(hashlib.sha256(raw).hexdigest()==index['ledger_sha256'],'Wrong ledger')
                ledger={r[66:]:r[:64] for r in raw.decode('utf-8').splitlines()}
                ledger['SHA256SUMS.txt']=index['ledger_sha256']
                check(len(ledger)==index['files_including_ledger'],'Wrong manifest size')
            check(len(z.infolist())==item['count'],'ZIP entry count')
            for info in z.infolist():
                parts=validate_name(info.filename);rel='/'.join(parts[1:]);out=target.joinpath(*parts)
                check(rel in ledger and rel not in seen and out.resolve().is_relative_to(root) and not out.is_symlink(),rel)
                seen.add(rel)
                if out.exists():
                    check(out.is_file() and digest(out)==ledger[rel],'Local file differs, use a fresh --dest: '+rel)
                    continue
                out.parent.mkdir(parents=True,exist_ok=True)
                tmp=out.with_name(out.name+'.wt6370.new')
                check(not tmp.is_symlink(),rel)
                with z.open(info) as rd,tmp.open('wb') as wr:shutil.copyfileobj(rd,wr,1024*1024)
                check(digest(tmp)==ledger[rel],'Bad file: '+rel)
                tmp.replace(out)
        if not args.local and not args.keep:p.unlink()
    check(set(ledger)==seen,'Missing files')
    print('Restored and verified',len(seen),'files in',root,flush=True)
    if not args.no_check:subprocess.run([sys.executable,str(root/'05_edit'/'verify_files.py')],cwd=root,check=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local',type=Path,help='Offline folder containing the numbered ZIP files')
    parser.add_argument('--dest',type=Path,default=base,help='Parent folder (default: next to this script)')
    parser.add_argument('--keep',action='store_true',help='Retain verified downloaded ZIP files')
    parser.add_argument('--no-check',action='store_true',help='Skip the second, independent full-frame inventory pass')
    args=parser.parse_args()
    try:restore()
    except (KeyError,ValueError,OSError,zipfile.BadZipFile,subprocess.CalledProcessError) as e:
        print('FAILED:',str(e),file=sys.stderr);sys.exit(1)
