"""Exercise slot 65 with the prior divergent-count lighting resources."""
from loop_panel import *
import prefix_transfer as pt
from functools import lru_cache
folder=raw/'reach'
folder.mkdir(exist_ok=True)
first=targets[0]
def f(x):return struct.unpack('<I',struct.pack('<f',float(x)))[0]
def configure(h,label):
    route,key,limit=label.split('.')
    cfg,*rest=pt.scenario(h,route+'-uneven')
    n=int(limit)
    assert 1<=n<=6
    # The vector rows begin at word 397. A separate scalar table begins at 420.
    # Six rows would overlap it by one word, which is zero in both tables.
    cfg=cfg+[(0,65,460,n,1)]
    for i in range(n):
        value=2.0 if i+1<n or key=='count' else .25
        cfg+= [(0,65,397+4*i,f(value),1)]
    if key=='tag':
        assert n<=4
        for i in range(n):
            for offset,x in zip((398,399,400,420),(-1/32,1/64,-1/128,1/256)):
                cfg.append((0,65,offset+4*i,f((1+i)*x),1))
    else:
        # Preserve the zero fixtures. This clears contiguous words, the other
        # strided scalar entries already have zero backing.
        assert key in ('count','fade')
        cfg+=[(0,65,420,0,n)]
    return cfg,*rest
def sample(task,h,label,n,variant='stock'):
    fn=FunctionType(pt.source.__code__,dict(vars(pt),scenario=configure,
                    location=lambda h,label,n,v:folder/f'{h[:4]}-{label}-{n}-{v}'),argdefs=pt.source.__defaults__)
    return fn(task,h,label,n,variant,pd.View)
def probe(task):
    results=[]
    for lab in ['lit.fade.1','lit.fade.2','lit.fade.4','lit.fade.6','lit.count.4','early.fade.4','late.fade.4']:
        p,rc=sample(task,first,lab,1)
        t=(p/'cpu.log').read_text()
        times=pt.visits(p)
        results.append([lab,rc,int('bad=0 nonuniform=0' in t),*[times.get(i,-1) for i in [551,555,1187,1361,1363]],
                        sha(p/'input.cfg'),sha(p/'cpu.log')])
        print(*results[-1][:-2],flush=True)
    save(folder/'initial.csv','label status checks b551 b555 b1187 b1361 b1363 cfg log',results,task)
if __name__=='__main__':probe(sys.argv[1])
