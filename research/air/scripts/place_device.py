"""Original strict hosts for 776d Gather and the active Resolve cohort."""
from place_panel import *
import loop_device as ld
import writer_rt as wr
def paired(d,order,signal,col,alternatives):
    z=rows(d/signal)
    def samples(name):
        return {int(t['trial']):float(t['us']) for t in z if int(t['trial']) and order[int(t['index'])]==name}
    for a,b in alternatives:
        x,y=samples(a),samples(b)
        assert len(x)==11 and x.keys()==y.keys()
        v=[100*(y[i]/x[i]-1) for i in x]
        yield [*col,a,b,median(x.values()),median(y.values()),round(median(v),5),sum(j<0 for j in v),min(v),max(v),sha(d/signal)]
cols='hash input order a b us_a us_b change wins low high source'
def gather(task,profile,key):
    assert key in modes[1:]
    names=[r+t for r in arms for t in ['', '-'+key]]
    def file(h,arm):
        return library(h,arm.split('-')[0],key if '-' in arm else 'base')
    def pairs(samples):
        # writer_rt already validates sequence, archive body and all ten GPU products.
        assert set(samples)==set(names)
        return []
    label='gather-'+key
    if task=='run':
        (home/label).mkdir(exist_ok=True)
        (out/label).mkdir(exist_ok=True)
    env=dict(vars(wr),arms=names,library=file,out=home,raw=out,writer=label,pair=pairs)
    execute=wr.bind(wr.gather,env)
    stats=[]
    for rev in (0,1):
        execute(task,profile,rev)
        d=out/label/f'writer-{profile}-{rev}'
        order=json.loads((d/'meta.json').read_text())['order']
        assert names[::1-2*rev]==order
        slots=rows(d/'results.csv')
        assert len(slots)==80 and all(q['equal']=='True' for q in slots if q['ref']=='msc')
        stats.extend(paired(d,order,'times.csv',[wr.g.wd.g,profile,rev],[(s,s+'-'+key) for s in arms]))
        print('gather',profile,rev,key,[r[7] for r in stats[-2:]],flush=True)
    save(out/label/f'profile-{profile}.csv',cols,stats,task)
def resolve(task,h,arm,label):
    assert h in targets and arm in arms
    base=home/('resolve-'+arm)
    dest=out/('resolve-'+arm)
    if task=='run':
        base.mkdir(exist_ok=True)
        dest.mkdir(exist_ok=True)
    class Cache:
        def __truediv__(self,k):
            return base/k if k.startswith('libraries-') else pd.replay.atlas/k
    def load(key):
        assert key==h
        return {arm+'-'+mode:library(key,arm,mode) for mode in modes}
    check=FunctionType(ld.proof.__code__,dict(vars(ld),raw=dest))
    submit=FunctionType(pd.submit.__code__,dict(vars(pd),Archives=Cache,base=base,dest=dest,pool=load))
    stats=[]
    for n in (1,256):
        proof=check(task,h,label,n)
        table=[]
        for order in (['check'] if n==1 else ['a','b']):
            data=submit(task,h,label,n,order,proof)
            assert len(data)==4
            for r in data:
                assert r[5]==r[8]==r[13]==0 and r[7]==proof[8] and r[10]==proof[9]
                table.append([h,order,*r])
            if n==1:continue
            d=dest/data[0][0]
            tags=json.loads((d/'run.json').read_text())['libs']
            stats.extend(paired(d,tags,'device.csv',[h,label,order],[(arm+'-base',arm+'-'+t) for t in modes[1:]]))
            print('resolve',h[:4],arm,label,order,*[r[7] for r in stats[-3:]],flush=True)
        fields=' '.join(pd.replay.typed_device.fields[:14 if n==1 else None])
        save(dest/f'{h}-{label}-{n}.csv','hash order '+fields,table,task)
    save(dest/f'{h}-{label}-pairs.csv',cols,stats,task)
if __name__=='__main__':
    task,group,*cases=sys.argv[1:]
    assert task in ('run','audit') and cases
    if group=='gather':
        for profile in cases:
            for key in modes[1:]:gather(task,int(profile),key)
    else:
        h=gethash(group)
        for label in cases:
            for arm in arms:resolve(task,h,arm,label)
