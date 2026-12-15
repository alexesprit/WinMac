"""Use the same admitted CPU references, four-program host, strict archives and both orders."""
from expand_native import *
def fetch(task,h,label,n,ledger):
    active=label=='lit.fade.4'
    fn=loop_live.proof if active else loop_device.proof
    refs=fn('audit',h,label,n)
    source=(folder if active else raw)/refs[0]
    d=ledger/refs[0]
    if task=='run':d.mkdir(exist_ok=True)
    for k in ['input.cfg','ref-290.bin','ref-292.bin','ref-294.bin']:
        if task=='run' and not (d/k).exists():shutil.copyfile(source/k,d/k)
        assert sha(d/k)==sha(source/k)
    assert [sha(d/f'ref-{z}.bin') for z in [290,292]]==refs[8:10]
    return refs
def submit(task,h,label,n,order,arm_pool,refs,base,ledger):
    class ArchiveMap:
        def __truediv__(self,key):
            return base/key if key.startswith('libraries-') else pd.replay.atlas/key
    p=ledger/f'series-{h[:4]}-{label}-{n}-{order}'
    mode='audit' if (p/'run.json').exists() else task
    env=dict(vars(pd),Archives=ArchiveMap,base=base,dest=ledger,pool=lambda h:arm_pool)
    data=FunctionType(pd.submit.__code__,env)(mode,h,label,n,order,refs)
    assert len(data)==4
    for q in data:
        assert q[5]==q[8]==q[13]==0 and q[7]==refs[8] and q[10]==refs[9]
    return data
def compare(h,label,order,d,refs,mode):
    libs=json.loads((d/'run.json').read_text())['libs']
    times=rows(d/'device.csv')
    points={k:{int(v['trial']):float(v['us']) for v in times if int(v['trial']) and libs[int(v['index'])]==k} for k in libs}
    a='stock-orig';b='stock-'+mode;c='prefix-orig';e='prefix-'+mode
    for key,l,r in [('stock',a,b),('prefix',c,e),('guard',a,c),('guard-hint',b,e),('combined',a,e)]:
        x,y=points[l],points[r];assert len(x)==11 and x.keys()==y.keys()
        changes=[100*(y[i]/x[i]-1) for i in x]
        u,v=map(median,[x.values(),y.values()])
        yield [h,label,key,order,l,r,refs[2],refs[3],refs[7],u,v,round(median(changes),5),round(100*(v/u-1),5),
               sum(z<0 for z in changes),min(changes),max(changes),sha(d/'device.csv')]
def panel(task,mode,label):
    assert label in ('lit.fade.4','lit-uneven','late-uneven')
    base=area/mode;ledger=log/mode
    for p in (base,ledger):
        if task=='run':p.mkdir(exist_ok=True)
    data={1:[],256:[]};effects=[]
    for h in targets:
        arm_pool={arm+'-'+s:file(h,arm,s) for arm in routes for s in ('orig',mode)}
        for n in (1,256):
            refs=fetch(task,h,label,n,ledger)
            for order in (['check'] if n==1 else ['a','b']):
                result=submit(task,h,label,n,order,arm_pool,refs,base,ledger)
                data[n].extend([[h,order,*v] for v in result])
                if n==256:effects.extend(compare(h,label,order,ledger/result[0][0],refs,mode))
        print(h[:4],label,mode,*[round(z[11],2) for z in effects[-10:] if z[2] in routes],flush=True)
    for n,items in data.items():
        fields=' '.join(pd.replay.typed_device.fields[:14 if n==1 else None])
        save(ledger/f'{label}-{n}.csv','hash order '+fields,items,task)
    save(ledger/f'{label}-pairs.csv','hash case contrast order src dst active visits saved src_us dst_us change ratio wins min max sha',effects,task)
    for key in ['stock','prefix','guard','guard-hint','combined']:
        z=[r[11] for r in effects if r[2]==key]
        print(label,mode,key,round(median(z),4),sum(k<0 for k in z),round(median(map(abs,z)),4))
if __name__=='__main__':
    task,mode,*cases=sys.argv[1:]
    for case in cases:panel(task,mode,case)
