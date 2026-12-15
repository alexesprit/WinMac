"""Reference WinMac compute outputs for the existing census. Conversion only."""
from pathlib import Path
import csv,os,sys,subprocess as sp,hashlib,shutil,fcntl
from container_air import unwrap
root=Path(__file__).resolve().parents[2]
local=root/'air/artifacts/corpus'
record=root/'air/raw/corpus'
for folder in (local,record):folder.mkdir(exist_ok=True)
cache=Path.home()/'WinMac/reports/compiler-next/containers'
d3d=Path.home()/'WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources'
conv=d3d/'libmetalirconverter.dylib'
tree=root/'msc/artifacts/vote'
emit=tree/'target/release/examples/vote_emit'
def sha(p):return hashlib.sha256(p.read_bytes() if isinstance(p,Path) else p).hexdigest()
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def lock():
    f=(local/'active.lock').open('a')
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return f
def census():
    by=rows(root/'msc/raw/joined.csv')
    assert len(by)==len({r['hash'] for r in by})==770
    return by
def write(p,header,items,task):
    import io
    s=io.StringIO()
    w=csv.writer(s);w.writerow(header.split());w.writerows(items)
    b=s.getvalue().encode()
    if task=='run' and not p.exists():p.write_bytes(b)
    assert p.read_bytes()==b,p
def drive(task):
    src=tree/'crates/winmac-shader/examples/vote_emit.rs'
    assert sha(src)==sha(root/'msc/src/vote_emit.rs')
    write(record/'emit.csv','exe source layout',[[sha(emit),sha(src),sha(src.with_name('study_layout.rs'))]],task)
    env={k:v for k,v in os.environ.items() if not k.startswith('STUDY_')}
    path=record/'programs.csv'
    have={r['hash']:r for r in rows(path)} if path.exists() else {}
    with (path.open('a',buffering=1) if task=='run' else open(os.devnull,'w')) as f:
        w=csv.writer(f)
        if not have:w.writerow('hash touch input length dxil'.split())
        for i,row in enumerate(census()):
            h=row['hash'];p=local/(h+'.dxil');src=cache/(h+'.cdxil')
            if task=='run' and not p.exists():
                proc=sp.run([emit,src,p],env=env,cwd=local,capture_output=True,timeout=180)
                (record/(h+'.emit')).write_bytes(proc.stderr)
                proc.check_returncode()
            data=p.read_bytes()
            assert data[:4]==b'DXBC' and len(data)==int.from_bytes(data[24:28],'little')
            rec=[h,row['touch'],sha(src),str(len(data)),sha(data)]
            if h in have:assert rec==list(have[h].values())
            else:assert task=='run';w.writerow(rec)
            if (i+1)%50==0:print(i+1,h,flush=True)
    seq=rows(path);assert len(seq)==770
    print('all',len(seq),'distinct',len({r['dxil'] for r in seq}),'bytes',sum(int(r['length']) for r in seq))
if __name__=='__main__':
    guard=lock()
    task=sys.argv[1];assert task in ('run','audit')
    drive(task)
