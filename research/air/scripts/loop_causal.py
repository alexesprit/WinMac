"""Bracket each induction cluster on the same four-library strict replay host."""
from loop_cuts import *
import loop_device as device
def run(task,label):
    source_proofs={n:device.proof(task,h,label,n) for n in [1,256]}
    results={1:[],256:[]};pairs=[]
    for j in range(3):
        group=selected[j*4:j*4+4]
        d=locus/f'panel{j}'
        base=section/f'panel{j}'
        if task=='run':
            for p in (d,base):p.mkdir(exist_ok=True)
        class Cache:
            def __truediv__(self,key):return base/key if key.startswith('libraries-') else pd.replay.atlas/key
        def tag(n):return 'full' if n<0 else 'limit'+str(n)
        def pool(k):
            assert k==h
            return {tag(n):library(n) for n in group}
        env=dict(vars(device),raw=d,work=base,Archives=Cache,pool=pool)
        launch=FunctionType(device.launch.__code__,env)
        for n,proof in source_proofs.items():
            prev=raw/proof[0];dest=d/proof[0]
            if task=='run':dest.mkdir(exist_ok=True)
            for kind in ['input.cfg','ref-290.bin','ref-292.bin','ref-294.bin']:
                if task=='run' and not (dest/kind).exists():shutil.copyfile(prev/kind,dest/kind)
                assert sha(prev/kind)==sha(dest/kind)
            for order in ['check'] if n==1 else ['a','b']:
                records=launch(task,h,label,n,order,proof)
                results[n].extend([[j,order,*r] for r in records])
                if n==1:continue
                folder=d/records[0][0]
                ids=json.loads((folder/'run.json').read_text())['libs']
                trace=rows(folder/'device.csv')
                def values(v):
                    return {int(x['trial']):float(x['us']) for x in trace
                            if int(x['trial']) and ids[int(x['index'])]==tag(v)}
                for x,y in zip(group,group[1:]):
                    a=values(x);b=values(y)
                    assert len(a)==11 and a.keys()==b.keys()
                    t=[100*(b[i]/a[i]-1) for i in a]
                    pairs.append([label,j,order,x,y,int(y in [3,9,14,16,28]),median(a.values()),median(b.values()),
                                  round(median(t),4),sum(q<0 for q in t),sha(folder/'device.csv')])
                print(label,j,order,[q[-3] for q in pairs[-3:]],flush=True)
    for n,items in results.items():
        columns=' '.join(pd.replay.typed_device.fields[:14 if n==1 else None])
        save(locus/f'{label}-{n}.csv','panel order '+columns,items,task)
    save(locus/f'{label}-pairs.csv','case panel order src dst cluster src_us dst_us change wins sha',pairs,task)
if __name__=='__main__':
    task,*labels=sys.argv[1:]
    assert task in ('run','audit') and labels
    for label in labels:run(task,label)
