"""Read the local, ignored recovery set of reproducible offline outputs.

Use 'stats', 'verify' or 'restore path [path ...]' from research/. Prefixes
select whole subtrees or one file. Existing files are never overwritten.
"""
from contextlib import contextmanager, closing
from pathlib import Path
import os,sys,sqlite3,hashlib,stat
from compression import zstd

BASE=Path(__file__).resolve().parents[1]
STORE=BASE/'air/raw/storage'
PATH=STORE/'derived.sqlite'
def sha(data):return hashlib.sha256(data).hexdigest()
def local(name):
    p=Path(name)
    assert not p.is_absolute() and '..' not in p.parts and len(p.parts)>=3
    assert p.parts[0] in ('air','msc','direct','rt') and p.parts[1] in ('raw','artifacts')
    q=BASE/p
    assert q.resolve()==q and STORE not in q.parents
    return q
def opened():
    assert __debug__ and PATH.is_file() and PATH.resolve()==PATH
    return sqlite3.connect(PATH.as_uri()+'?mode=ro',uri=True)
def read(db,digest):
    raw,=db.execute('select data from blobs where hash=?',(digest,)).fetchone()
    b=zstd.decompress(raw)
    assert sha(b)==digest
    return b
def match(db,args):
    for r in db.execute('select name,hash,length,mode,mtime from paths order by name'):
        if any(a=='.' or r[0]==a or r[0].startswith(a+'/') for a in args):yield r
def restore(db,args,created=None):
    n=0;volume=0;known=0
    for name,digest,size,mode,stamp in match(db,args):
        p=local(name)
        if p.exists():
            assert p.is_file() and sha(p.read_bytes())==digest,f'Existing file differs, left unchanged {p}'
            known+=1
            continue
        assert stat.S_IMODE(mode)==mode and not mode&0o7111
        payload=read(db,digest)
        assert len(payload)==size
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(payload)
        os.chmod(p,mode);os.utime(p,ns=(stamp,stamp))
        assert sha(p.read_bytes())==digest
        if created is not None:created.append((p,p.stat().st_ino,digest,size,mode,stamp))
        n+=1;volume+=size
    assert n+known>0,'no bundled outputs at these paths'
    print('restored',n,'files',volume,'bytes','existing',known)
@contextmanager
def window(args):
    """Restore just one panel. Leave pre-existing or changed files alone."""
    created=[]
    try:
        with closing(opened()) as db:restore(db,[str(Path(x)) for x in args],created)
        yield
    finally:
        removed=0
        for p,ino,digest,size,mode,stamp in created:
            if p.resolve()!=p or not p.is_file():continue
            s=p.lstat()
            if (s.st_ino,s.st_size,stat.S_IMODE(s.st_mode),s.st_mtime_ns)!=(ino,size,mode,stamp):continue
            if s.st_nlink!=1 or sha(p.read_bytes())!=digest:continue
            p.unlink()
            removed+=1
        print('returned to compressed storage',removed,'kept changed or missing',len(created)-removed)
def verify(db):
    assert db.execute('pragma quick_check').fetchone()==('ok',)
    assert not db.execute('pragma foreign_key_check').fetchall()
    count=0
    for digest,n in db.execute('select hash,length from blobs'):
        assert len(read(db,digest))==n;count+=1
    assert not db.execute('select 1 from paths p join blobs b on p.hash=b.hash where p.length!=b.length limit 1').fetchone()
    print('verified',count,'payloads',db.execute('select count(*) from paths').fetchone()[0],'paths')
def stats(db):
    for row in db.execute('select kind,count(*),sum(length),count(distinct hash) from paths group by kind'):print(*row)
    print('packed bytes',PATH.stat().st_size)
if __name__=='__main__':
    assert __debug__
    op,*args=sys.argv[1:]
    db=opened()
    if op=='verify':verify(db)
    elif op=='stats':stats(db)
    elif op in ('restore','list') and args:
        args=[str(Path(x))for x in args]
        if op=='restore':restore(db,args)
        else:
            for p,h,n,*_ in match(db,args):print(n,h,p)
    else:raise SystemExit(__doc__)
