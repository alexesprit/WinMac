"""Compare whole text for synthetic MSL controls on the three compile routes."""
from image_pressure import *
from image_hold import groups
from image_index import new
from image_uniform import cases as uniforms
from image_layout import suite
from image_mips import groups as mips
from image_view import stores
def catalog():
    tests=[*pilot(),*perms(),*itertools.chain.from_iterable(groups()),*first(),
           *itertools.chain.from_iterable(new()),*uniforms(),*suite(),*itertools.chain.from_iterable(mips())]
    assert len(set(t.key() for t in tests))==len(tests)==472
    return tests
def whole(obj,subtype):
    blob=obj.read_bytes()
    cpu,target,kind,sec=sections(blob)
    assert (cpu,target,kind)==(GPU_CPU,subtype,1)
    k,n,r=sec['__TEXT','__text'];assert r==0
    return blob[k:k+n]
def run(tests,label='cross'):
    from elementary_cross import driver
    job=driver(d/'targets')
    path=r/(label+'.csv')
    done={p['name'] for p in csv.DictReader(path.open())} if path.is_file() else set()
    with path.open('a',buffering=1) as stream:
        job.w=csv.writer(stream)
        if not stream.tell():job.w.writerow('name input runtime g17g g17s same_arch same_runtime'.split())
        for i,t in enumerate(tests):
            if t.key() in done:continue
            ar=t.stem('archive').read_bytes()
            _,_,p,size,_=struct.unpack_from('>5I',ar,8)
            lib=job.out/(t.key()+'.metallib')
            assert ar[p:p+4]==b'MTLB' and struct.unpack_from('<Q',ar,p+16)[0]==size
            lib.write_bytes(ar[p:p+size])
            job.compile_one(t.key(),lib,'test',t.body())
            if i%50==0:print(i,flush=True)
def audit(tests,label='cross'):
    c=Counter()
    path=d/'targets'
    files={p['name']:p for p in csv.DictReader((r/(label+'.csv')).open())}
    with (r/(label+'-programs.csv')).open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('name writes public detected match_arch match_local runtime g17g g17s'.split())
        for i,t in enumerate(tests):
            key=t.key()
            b=t.body()
            old=sum(public(x) for _,x in matches(b))
            wins=list(stores(b))
            n=len(t.textures) if t.kind=='w' else 0
            assert n==len(wins),(t,n,len(wins))
            expected=(t.shape[0] if t.shape[0] in '3a' else 'other','i' if t.shape[1]=='u' else t.shape[1])
            assert all((x.dim,x.dtype)==expected for x in wins)
            for x,y in zip(wins,wins[1:]):assert x.pc+18<=y.pc
            hashes=[sha(text(t))]
            src=files[key]
            assert sha((path/(key+'.metallib')).read_bytes())==src['input']
            assert sha(b)==src['runtime']
            for arch,sub in [('g17g',339),('g17s',355)]:
                obj=path/(key+'-'+arch+'.obj')
                main=obj.with_suffix('.bin').read_bytes()
                data=whole(obj,sub)
                assert data.endswith(main) and sha(main)==src[arch]
                hashes.append(sha(data))
            x,y=hashes[1]==hashes[2],hashes[0]==hashes[2]
            c.update(tests=1,public=old,writes=n,matched=len(wins),targets=x,local=y)
            w.writerow([key,n,old,len(wins),x,y,*hashes])
    print(c)
if __name__=='__main__':
    tests=catalog()
    if sys.argv[1]=='run':run(tests)
    audit(tests)
