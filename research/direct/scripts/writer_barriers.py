"""Compare the two builds on pre-synchronized inputs only."""
from writer_pr import *
from sync_view import windows
from collections import Counter

def readback(path):
    s=path.read_text()
    stats=Counter(re.findall(r'^  (?:%\S+ = )?(\w+)\b',s,re.M))
    bars=Counter(re.findall(r'call void @air\.wg\.barrier\((.*?)\)',s))
    calls=Counter(re.findall(r'\bcall .*?@([^(]+)',s));del calls['air.wg.barrier']
    return stats,bars,calls
def inputs(name,stage='source',writer='explicit'):
    return [out/(stage+'-'+name+'-'+mode+'2')/'output.metallib' for mode in ('abi',writer)]
def run(task,name,stage='source',writer='explicit'):
    ab=inputs(name,stage,writer)
    def bc(lib):return lib.parent/'input.bc'
    assert sha(bc(ab[0]))==sha(bc(ab[1]))
    if stage=='source':
        assert sha(bc(ab[0]))==sha(out/'from-ssa'/(name+'.ll'))
    x,b,xc=readback(ab[0].parent/'typed.ll')
    y,c,yc=readback(ab[1].parent/'typed.ll')
    assert xc==yc and c
    if stage=='source':
        assert c==readback(out/'from-ssa'/(name+'.ll'))[1]
    print(name,x-y,y-x,b,c,flush=True)
    summary=[]
    for rev in (0,1):
        tag=writer+'-'+stage+'-'+name+'-'+str(rev)
        rows=submit(task,tag,name,rev,80 if name=='mat' else 128,ab.copy())
        for i,q in enumerate(('first','second')):
            p=out/tag/(q+'.metallib')
            if task=='run' and not u.native_path(p).exists():
                subprocess.run([lab/'agx/scripts/extract',Path(str(p)+'.archive')],check=True,stdout=subprocess.DEVNULL)
            assert sha(p)==sha(ab[i^rev])
            bin=u.native_path(p).read_bytes()
            native=Counter(k for _,k,_ in windows(bin))
            summary.append([name,stage,rev,q,i^rev,sha(p),*u.identify(p),native['tg'],native['rendezvous']])
    for arm in (0,1):
        assert len(set(tuple(r[5:]) for r in summary if r[4]==arm))==1
    u.save(raw/f'{writer}-{stage}-{name}-native.csv','case stage rev arm changed library main bytes f0 f14 tg wg',summary,task)

if __name__=='__main__':
    task,*names=sys.argv[1:]
    for name in names:run(task,name)
