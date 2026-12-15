"""Reuse prior ABI-specific hosts and CPU proofs for the four compiler products."""
from writer_suite import *
import upper_gather as g, upper_resolve as r
from types import FunctionType
from statistics import median
def bind(fn, env):
    return FunctionType(fn.__code__,env,argdefs=fn.__defaults__)
arms = ['msc','msc-llvm','direct','direct-llvm']
def library(h,arm):
    if writer=='from-ssa' and arm in ('raw14','raw23'):
        names={g.wd.g:'gather',r.focus:'resolve',r.sibling:'sibling'}
        return out/writer/(names[h]+('-old' if arm=='raw14' else '')+'.metallib')
    s=arm.split('-')[0]
    return dest(h,s,writer)/'output.metallib' if arm.endswith('-llvm') else u.lib(h,s)
def pair(samples):
    pairs=[(s,'raw23') for s in ('msc','direct','raw14')] if writer=='from-ssa' else [(s,s+'-llvm') for s in ('msc','direct')]
    for s,alt in pairs:
        x=samples[s];y=samples[alt]
        assert len(x)==len(y)==11 and min(x)>0 and min(y)>0
        d=[100*(b/a-1) for a,b in zip(x,y)]
        yield [s,median(x),median(y),round(median(d),4),sum(v<0 for v in d)]
def gather(task,profile,order):
    wd=g.wd
    h=wd.g;k=f'writer-{profile}-{order}'
    work=out/writer;screens=raw/writer
    if task=='run':screens.mkdir(exist_ok=True)
    prepare=bind(g.prepare,dict(vars(g),screens=screens,work=work,arms=arms,library=library))
    env=dict(vars(wd),r=screens,a=work,lib=library,prepare=prepare,kinds=arms)
    for fn in (wd.audit,wd.run):env[fn.__name__]=bind(fn,env)
    order_names=arms[::1-2*order]
    argv=(h,k,profile,1024,11,order_names)
    d=screens/k
    if task=='run' and not d.exists():env['run'](*argv)
    else:
        assert (d/'meta.json').is_file()
        prepare(*argv)
        env['audit'](k)
    assert 'copies 8' in (d/'run.log').read_text()
    before=wd.r/f'serial-776d-{profile}-0'
    j=json.loads((before/'meta.json').read_text())['order'].index('msc')
    for i,arm in enumerate(order_names):
        assert u.identify(work/k/(arm+'.metallib'))==u.identify(library(h,arm))
        for a in range(281,291):
            assert sha(d/f'gpu-{i}-{a}.bin')==sha(before/f'gpu-{j}-{a}.bin')
    log=u.rows(d/'times.csv')
    assert all(int(x['end'])<=int(y['begin']) for x,y in zip(log,log[1:]))
    samples={arm:[float(x['us']) for x in log if int(x['trial']) and order_names[int(x['index'])]==arm] for arm in arms}
    return [[h,profile,order,*q,sha(d/'times.csv')] for q in pair(samples)]
def resolve(task,h,label):
    dst=raw/writer/h
    if task=='run':dst.mkdir(parents=True,exist_ok=True)
    fn=bind(r.submit,dict(vars(r),scene=lambda h,stage,tag:library(h,tag),plans=lambda _:arms))
    data=[]
    for n in [1,256]:
        proof=r.admission(task,h,label,n,dst)
        recs=[]
        for order in (['check'] if n==1 else ['a','b']):
            result=fn(task,h,'all',label,n,dst,order,proof)
            assert len(result)==4
            recs.extend([[order,*v] for v in result])
            if n==1:continue
            d=dst/result[0][0]
            names=json.loads((d/'run.json').read_text())['libs']
            log=u.rows(d/'device.csv')
            samples={a:[float(q['us']) for q in log if int(q['trial']) and names[int(q['index'])]==a] for a in arms}
            data.extend([[h,label,order,*v,sha(d/'device.csv')] for v in pair(samples)])
        u.save(dst/f'{label}-{n}.csv',' '.join(['order']+r.api.typed_device.fields[:14 if n==1 else None]),recs,task)
    return data
if __name__=='__main__':
    task,writer,group,*cases=sys.argv[1:]
    if writer=='from-ssa':arms=['msc','raw14','direct','raw23']
    assert task in ('run','audit') and group in ('resolve','gather','sibling')
    h=r.sibling if group=='sibling' else r.focus
    if not cases:cases=range(2,6) if group=='gather' else r.labels[h]
    for k in cases:
        data=(gather(task,int(k),0)+gather(task,int(k),1) if group=='gather' else resolve(task,h,k))
        u.save(raw/writer/(group+'-'+str(k)+'.csv'),'hash profile order stage original_us writer_us change wins timehash',data,task)
        print(group,k,[row[-3] for row in data],flush=True)
