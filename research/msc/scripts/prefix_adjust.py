"""Use each program as its own disabled control. Preserve every paired sample."""
from prefix_effects import *
labels=['lit-off','lit-two','lit-eight','lit-uneven','early-uneven','late-uneven']
def estimate(mode):
    by={};refs={};samplers={};seen=Counter()
    for label in labels:
        for n in (1,256):
            for q in table(dest/f'host-{label}-{n}.csv'):
                refs[label,q['hash'],n]=q
        for task in ('check','time'):
            result=table(dest/f'device-{label}-{task}.csv')
            assert len(result)==(80 if task=='check' else 160)
            for q in result:
                ref=refs[label,q['hash'],int(q['groups'])]
                assert q['err290']==q['err292']==q['overlaps']=='0' and all(q[k]==ref[k] for k in ['sha290','sha292'])
                samplers.setdefault((q['hash'],q['kind']),set()).add(q['native'])
                seen[task]+=1
        for q in table(dest/f'paired-{label}.csv'):
            tag=(label,q['hash'],q['stage'],q['order'])
            assert tag not in by;by[tag]=q
    assert len(by)==6*20*4 and len(samplers)==80 and all(len(v)==1 for v in samplers.values())
    print('comparisons',seen,'unique binaries',len(samplers))
    data=[];out=[];observe=[]
    for h in hashes():
        digests=[refs[label,h,256] for label in labels[:4]]
        actual=[int(q['active']) for q in digests]
        assert not actual[0] and len(set(actual[1:]))==1
        assert all(int(q['tail'])==0 for q in digests[:3])
        for label in labels:
            a=refs[label,h,1];b=refs[label,h,256]
            for k in ['visits','tail','reads0','reads1','saved']:assert int(b[k])==256*int(a[k])
        observe.append([h,actual[-1],*[len({q[k] for q in digests}) for k in ['sha290','sha292']],
                *[q['sha292'] for q in digests]])
    for stage in ('msc','direct'):
        for label in labels[1:4]:
            for h in hashes():
                a=[];delta=[];timed=[];baseline=[]
                for order in ('a','b'):
                    z=by['lit-off',h,stage,order];t=by[label,h,stage,order]
                    active=int(t['active'])
                    base=float(z['paired']);full=float(t['paired'])
                    a.append(100*((100+full)/(100+base)-1))
                    timed.append(full);baseline.append(base)
                    saved=lambda row:float(row['parent'])-float(row['new'])
                    delta.append(saved(t)-saved(z))
                data.append([h,stage,label,active,*[round(v,4) for v in (median(baseline),median(timed),*a,median(a),median(delta))]])
            for k in (0,1,2):
                group=[q for q in data if q[1:4]==[stage,label,k]]
                val=lambda j:round(median(q[j] for q in group),4)
                row=[stage,label,k,len(group),val(4),val(5),val(8),val(9),sum(q[8]<0 for q in group),sum(max(q[6:8])<0 for q in group)]
                print(*row);out.append(row)
    print('observable',Counter(tuple(q[1:4]) for q in observe))
    summary(mode,'adjusted','program stage label active off paired a b adjusted extra_us_saved',data)
    summary(mode,'control','stage label active programs off paired adjusted extra_us_saved wins both',out)
    summary(mode,'outputs','program active distinct290 distinct292 off two eight uneven',observe)
if __name__=='__main__':estimate(sys.argv[1])
