"""Check the combined build against both the positive and fallback archives."""
from writer_suite import *
from statistics import median
def jobs():
    for q in u.rows(raw/'abi-native-131.csv'):
        h,s=q['hash'],q['route']
        p=dest(h,s,'abi')
        assert sha(p/'output.metallib')==q['library']
        yield h+'-'+s,p/'input.bc',p/'output.metallib'
    for q in json.loads((raw/'from-ssa.json').read_text()):
        p=out/'from-ssa'/(q['key']+'.ll')
        yield q['key'],p.relative_to(lab),p.with_suffix('.metallib')
    for q in u.rows(raw/'sync/compile.csv'):
        name=q['shader']+'-'+q['mode']
        p=out/(name+'-sync2')
        yield name,p/'input.bc',p/'output.metallib'
    for name in ('hair-formal2','hair-direct-formal2','mat-formal2'):
        yield name,out/name/'input.bc',out/name/'output.metallib'

def verify(task):
    engine=out/'unified/llc';finger=sha(engine)
    wd=engine.parent/'check'
    wd.mkdir(exist_ok=True)
    rows=[]
    for i,(name,path,expected) in enumerate(jobs()):
        dst=wd/(name+'.metallib')
        note=raw/'unified'/name
        if task=='run' and not dst.exists():
            note.parent.mkdir(exist_ok=True)
            with note.open('w') as log:
                print(finger,sha(lab/path),file=log,flush=True)
                subprocess.run([engine,'-march=air','-O2','-filetype=obj',path,'-o',dst],
                               cwd=lab,stdout=log,stderr=subprocess.STDOUT,check=True)
        assert note.read_text().splitlines()[0].split()==[finger,sha(lab/path)]
        rows.append([name,sha(lab/path),finger,sha(expected),sha(dst),int(sha(expected)==sha(dst))])
        if not rows[-1][-1]:print('different',name,flush=True)
        if i%64==63:print(i+1,flush=True)
    u.save(raw/'unified.csv','case input compiler reference rebuilt equal',rows,task)
    print(len(rows),sum(r[-1] for r in rows))
    assert len(rows)==sum(r[-1] for r in rows)==282

def heap(task):
    d=out/'unified/heap';logs=u.rows(raw/'unified-heap.csv')
    assert len(logs)==70 and all(int(q['errors'])==0 for q in logs)
    result=[]
    for name,tag in [('heap2','heap'),('heap-dual2','heap-dual'),('two','two'),('explicit','explicit'),('c',None)]:
        p=d/(name+'.metallib')
        src=out/('check-'+tag+'-unified2')/'output.metallib' if tag else base/'c.metallib'
        assert sha(src)==sha(p) and sha(u.native_path(p))==sha(u.native_path(out/'c.metallib'))
        ts=[float(q['us']) for q in logs if q['path']==p.name and int(q['trial'])>=2]
        assert len(ts)==12 and min(ts)>0
        result.append([name,median(ts),sha(p),*u.identify(p)])
    u.save(raw/'unified-heap-results.csv','name median_us library main bytes f0 f14',result,task)

if __name__=='__main__':
    task,=sys.argv[1:]
    heap(task);verify(task)
