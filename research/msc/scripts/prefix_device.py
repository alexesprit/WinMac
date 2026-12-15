"""Route only the paths and input proof in the existing four-library host."""
from prefix_admit import *
import nested_replay as replay
import sibling_series as ss
from statistics import median
class Archives:
    def __truediv__(self,k):
        if k.startswith('libraries-'):return base/k
        return replay.atlas/k
def pool(h):
    return {stage+'-'+arm:ss.paths(h,stage,'stock') if arm=='stock' else library(h+'-all',stage)
            for stage in ('msc','direct') for arm in ('stock','all')}
def submit(mode,h,key,n,order,proof):
    def reference(h2,k2,n2):
        assert (h2,k2,n2)==(h,key,n)
        return [proof]
    env=dict(vars(replay),atlas=Archives(),pool=pool,ledger=dest,admit_multi=reference)
    return FunctionType(replay.submit.__code__,env)(mode,h,key,n,order)
def sample(mode,label,task):
    n=1 if task=='check' else 256
    proof_table=table(dest/f'host-{label}-{n}.csv')
    assert [r['hash'] for r in proof_table]==hashes()
    allrows=[];pairs=[]
    for j,h in enumerate(hashes()):
        proof=admit(h,label,n)
        assert list(proof_table[j].values())==[h,*map(str,proof)]
        # Interleave both orders per program. Use the existing host's starting
        # index rotation within each panel. Drop trial zero for comparisons.
        for order in ['check'] if n==1 else ['a','b']:
            runs=submit(mode,h,label,n,order,proof)
            assert len(runs)==4
            allrows.extend([[h,order,*r] for r in runs])
            if n==1:print(h[:4],label,proof[2],order,len(runs),flush=True);continue
            folder=dest/runs[0][0]
            meta=json.loads((folder/'run.json').read_text())
            raw=table(folder/'device.csv')
            def samples(tag):
                return {int(q['trial']):float(q['us']) for q in raw if int(q['trial']) and meta['libs'][int(q['index'])]==tag}
            for stage in ['msc','direct']:
                a=samples(stage+'-stock');b=samples(stage+'-all')
                assert len(a)==11 and a.keys()==b.keys()
                ratios=[100*(b[i]/a[i]-1) for i in a]
                v=[h,label,stage,order,proof[2],proof[3],proof[4],proof[7],median(a.values()),median(b.values()),
                   round(median(ratios),4),sum(delta<0 for delta in ratios),round(min(ratios),4),round(max(ratios),4)]
                pairs.append(v)
                print(h[:4],stage,order,v[4],*v[8:12],flush=True)
    header=' '.join(replay.typed_device.fields[:14 if n==1 else None])
    summary(mode,f'device-{label}-{task}','hash order '+header,allrows)
    if n>1:summary(mode,f'paired-{label}','hash case stage order active visits tail saved parent new paired wins min max',pairs)
if __name__=='__main__':
    mode,task=sys.argv[1:3]
    assert mode in ('run','audit') and task in ('check','time')
    for label in sys.argv[3:]:sample(mode,label,task)
