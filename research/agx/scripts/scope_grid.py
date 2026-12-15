"""Hold the entire synthetic source and ABI fixed, including a WG rendezvous.
Only vary the argument tuple of the AIR atomic fence. Values 4 and 3 are
taken directly from the measured MSC tuple, without naming their semantics."""
from sync import *
from ballot import flat
grid=out/'scope';grid.mkdir(exist_ok=True)
def variants():
    for mask,order,scope in itertools.product(range(1,8),[4,5],[1,2,3]):
        yield f'grid_{mask}_{order}_{scope}',mask,order,scope
def build_grid():
    stem=out/'sy_c7'
    ll=stem.with_suffix('.ll').read_text()
    pattern='@air.atomic.fence(i32 7, i32 5, i32 2)'
    assert ll.count(pattern)==1
    for name,mask,order,scope in variants():
        text=ll.replace(pattern,f'@air.atomic.fence(i32 {mask}, i32 {order}, i32 {scope})')
        flat(stem,grid/name,text)
def run():
    tool=base.parent/'msc/artifacts/waves/run'
    want=outputs(lambda i,a,b,c:[bits(a)],datasets['lanes'])
    with (base/'raw/scope-grid.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('name mask order scope bytes hash regions outcome'.split())
        for name,mask,order,scope in variants():
            lib=grid/(name+'.metallib');arc=lib.with_suffix('.archive')
            def check_one(action):
                proc=sp.run([tool,lib,'test','raw',arc,action],input=packed('lanes'),capture_output=True)
                if proc.returncode:
                    (grid/(name+'.err')).write_bytes(proc.stderr)
                    raise RuntimeError((name,proc.returncode,proc.stderr[:180]))
                return proc.stdout
            data=check_one('write')
            (grid/(name+'.out')).write_bytes(data)
            assert data==want and check_one('load')==want
            b=extract(arc)
            w.writerow([name,mask,order,scope,len(b),hashlib.sha256(b).hexdigest(),' '.join(signatures(b)),hashlib.sha256(data).hexdigest()])
            print(name,len(b),*signatures(b),flush=True)
if __name__=='__main__':(build_grid if sys.argv[1]=='build' else run)()
