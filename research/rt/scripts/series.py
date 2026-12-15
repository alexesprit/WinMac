"""Extend the saved four anchors to the same profile's 131 local containers.
No dispatch. Uses the original hot emitter and PR58 conversion build."""
from pathlib import Path
import csv,json,hashlib,re,subprocess as sp,os,sys,shutil
root=Path(__file__).resolve().parents[2]
a=root/'rt/artifacts'
r=root/'rt/raw'
series=a/'series';series.mkdir(exist_ok=True)
opt=root/'direct/artifacts/cargo/debug/hot'
hot={row['hash']:row for row in csv.DictReader((a/'hot.csv').open())}
anchors={p.name.split('-')[0] for p in a.glob('????????????????-typed.original.ll')}
def folder(h):return a if h in anchors else series
def file(h,ext):return folder(h)/(h+ext)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def emit():
    assert len(anchors)==4 and len(hot)==131
    space=series/'run'
    dest=space/'rt/artifacts'
    work=space/'work'
    for p in [dest,work]:p.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(a/'hot.csv',dest/'hot.csv')
    env={k:v for k,v in os.environ.items() if k not in ['MODE','GATHER','REFLECTION','RESOLVE']}
    missing=[h for h in hot if not file(h,'.dxil').exists()]
    for i in range(0,len(missing),12):
        batch=missing[i:i+12]
        run=sp.run([opt,*batch],env=env,cwd=work,capture_output=True,text=True)
        print(run.stdout,run.stderr,flush=True)
        for h in batch:
            if not (dest/(h+'.dxil')).is_file():continue
            for ext in ['.root','.dxil']:(dest/(h+ext)).replace(file(h,ext))
        run.check_returncode()
    assert all(file(h,'.dxil').read_bytes()[:4]==b'DXBC' for h in hot)
def convert():
    src=(root/'msc/scripts/convert.py').read_text()
    needle="folder=base/'replay/artifacts'"
    assert src.count(needle)==1
    tool=a/'convert-series.py'
    tool.write_text(src.replace(needle,"folder=base/'rt/artifacts/series'").replace("work=base/'msc/artifacts'","work=base/'rt/artifacts/series'"))
    missing=[h for h in hot if not file(h,'-typed.original.ll').exists()]
    for i in range(0,len(missing),16):
        batch=missing[i:i+16]
        print('converting',i,len(batch),flush=True)
        sp.run([sys.executable,tool,*batch],check=True)
def archive():
    table=r/'series.csv'
    done={row['hash'] for row in csv.DictReader(table.open())} if table.is_file() else set()
    with table.open('a',buffering=1) as fp:
        w=csv.writer(fp)
        if not fp.tell():w.writerow('hash family mode profile_ms geometry dxil mtlb agx width tg dxhash libhash nativehash'.split())
        for h,meta in hot.items():
            if h in done:continue
            dx,dis,lib,arch,main=[file(h,e) for e in ['.dxil','.dxil.dis','.metallib','.metallib.archive','.metallib.archive.bin']]
            dims=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dis.read_text()).groups()
            if not arch.exists():
                width,tg=sp.check_output([root/'msc/artifacts/archive-panel',*dims,lib],text=True).strip().split(',')
            else:width=tg=''
            if not main.exists():sp.run([root/'agx/scripts/extract',arch],check=True,stdout=sp.DEVNULL)
            mode=127 if h in ('776d835da5ffa646','8bbcbda6008eaa37') else 0
            w.writerow([h,'Gather' if 'Gather' in meta['name'] else 'Resolve',mode,meta['ms/frame'],'x'.join(dims),
                        *[p.stat().st_size for p in [dx,lib,main]],width,tg,*map(sha,[dx,lib,main])])
            done.add(h)
            print('archived',len(done),h,main.stat().st_size,flush=True)
if __name__=='__main__':
    for op in sys.argv[1:]:{'emit':emit,'convert':convert,'archive':archive}[op]()
