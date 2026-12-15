"""Optional physical sharing of identical, private Gather test planes only, on APFS.

A byte-for-byte copy with a separate inode remains at each original path.
Use only after the study has finished and no replay is writing the outputs.
"""
import csv,ctypes,fcntl,hashlib,os,re,sys,uuid,stat
from pathlib import Path
base=Path(__file__).resolve().parents[1]
lib=ctypes.CDLL(None,use_errno=True)
def attributes(p):
    # These outputs were created by the study. Skip unusual filesystem metadata.
    buf=ctypes.create_string_buffer(4096)
    n=lib.listxattr(bytes(p),buf,len(buf),0)
    assert n>=0 and buf.raw[:n] in (b'',b'com.apple.provenance\0')
    if n==0:return b''
    z=lib.getxattr(bytes(p),b'com.apple.provenance',buf,len(buf),0,0)
    assert z>0
    return buf.raw[:z]
def meta(p):
    s=p.lstat()
    assert s.st_uid==os.getuid() and s.st_nlink==1 and stat.S_ISREG(s.st_mode)
    return s.st_mode,s.st_size,s.st_uid,s.st_gid,s.st_flags,attributes(p)
def unique(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
def copy_identical(first,p,old,data):
    assert first!=p and first.read_bytes()==data and meta(first)==meta(p)
    temp=p.with_name('.plane-'+str(uuid.uuid4()))
    assert lib.clonefile(bytes(first),bytes(temp),0)==0,ctypes.get_errno()
    assert meta(temp)==meta(p) and temp.read_bytes()==data and temp.stat().st_ino!=first.stat().st_ino
    os.utime(temp,ns=(old.st_atime_ns,old.st_mtime_ns))
    assert temp.stat().st_mtime_ns==old.st_mtime_ns
    assert p.read_bytes()==data and unique(p.lstat())==unique(old)
    os.replace(temp,p)
    assert p.read_bytes()==data and p.stat().st_ino!=first.stat().st_ino
def main(study,action):
    assert __debug__ and sys.platform=='darwin'
    assert study in ('family','placement') and action in ('scan','share','audit')
    d=base/'artifacts'/study
    assert d.resolve()==d
    ledger=base/'raw'/study/'plane-sha256.csv'
    lock=(base/'artifacts'/'plane.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    files=sorted(d.rglob('gpu-*.bin'))
    assert len(files)=={'placement':9600,'family':7050}[study]
    groups={};total=0;shared=0;count=0
    if action!='scan':
        with ledger.open() as f:expected=dict(csv.reader(f))
        assert len(expected)==len(files)
    out=[]
    for p in files:
        assert p.resolve()==p and re.fullmatch(r'gpu-\d+-\d+.bin',p.name)
        old=p.lstat();key=meta(p)
        assert old.st_size in (524288,4260096)
        data=p.read_bytes();digest=hashlib.sha256(data).hexdigest()
        name=str(p.relative_to(d))
        if action!='scan':assert expected[name]==digest
        out.append((name,digest))
        total+=len(data)
        first=groups.setdefault((digest,key),p)
        if first!=p:
            count+=1;shared+=len(data)
            if action=='share':copy_identical(first,p,old,data)
    if action=='scan' and not ledger.exists():
        with ledger.open('x') as f:csv.writer(f).writerows(out)
    with ledger.open() as f:assert dict(csv.reader(f))==dict(out)
    print(study,action,len(files),total,len(groups),count,shared,hashlib.sha256(ledger.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
