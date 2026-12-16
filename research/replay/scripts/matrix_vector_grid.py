"""Direct-order batching envelopes for vector workloads, no assumption of shared weights."""
from matrix_pattern import *
from itertools import groupby
@functools.cache
def pattern(ssa):
    g=Pattern(ssa.read_text())
    g.identify()
    return g

def batches(task):
    runs=[];cases=[];bounds=[];summary=[];sources=[]
    for size in ('lo','mid','hi'):
        path=scale/(size+'-grids.csv')
        sources.append([size,sha(path)])
        frames=defaultdict(list)
        for r in rows(path):frames[r['frame']].append(r)
        assert set(frames)==set(('42','43','44','45'))
        for frame,calls in frames.items():
            key=lambda x:(x['hash'],int(x['x']),x['kind'])
            start=0
            lens=Counter()
            for (h,x,kind),group in groupby(calls,key=key):
                bundle=list(group)
                left=start
                start+=len(bundle)
                if h not in vectors:continue
                i=vectors.index(h)
                ssa=data/'ssa'/(h+'.ssa')
                g=pattern(ssa)
                assert len(g.pairs)==4 and list(map(len,map(set,zip(*g.pairs.values()))))==[1,4]
                assert len(g.nodes('void','call','dx.op.barrier'))==[6,0,6][i]
                assert len(g.nodes('float','call','dx.op.waveActiveOp.f32'))==[0,4,0][i]
                for r in bundle:
                    assert (int(r['y']),int(r['z']))==(1,1)
                    assert tuple(int(r[k])for k in ('tx','ty','tz'))==g.header[:3]
                n=len(bundle)
                lens[i,x,n]+=1
                runs.append([size,frame,left,h,x,kind,n,calls[left-1]['hash'] if left else '',
                             calls[start]['hash'] if start<len(calls)else ''])
            assert start==len(calls)
            for i,h in enumerate(vectors):
                groups=sum(x*n*m for (a,x,n),m in lens.items() if a==i)
                num=sum(n*m for (a,x,n),m in lens.items() if a==i)
                assert groups==[1086,1029,122][i] and num==[74,14,1][i]
                summary.append([size,frame,h,groups,num])
            this=Counter()
            for width in [2,4,8,16,32]:
                # Two extremes: only full panels vs accepting a short final panel in every run.
                full=sum(n//width*width*m for (i,x,n),m in lens.items())
                capacity=sum(n//width*width*m*x for (i,x,n),m in lens.items())
                padded=sum(math.ceil(n/width)*width*m*x for (i,x,n),m in lens.items())
                actual=sum(n*m*x for (i,x,n),m in lens.items())
                assert full<=89 and capacity<=actual<=padded
                bounds.append([size,frame,width,full,capacity,actual,padded,
                               fraction(capacity,actual),fraction(actual,padded)])
            for (i,x,n),m in lens.items():this[i,x]+=n*m
            cases.append(this)
    assert all(x==cases[0]for x in cases)
    header='size frame '
    save(raw/'vector-runs.csv',header+'index hash groups command repeat preceding following',runs,task)
    save(raw/'vector-grids.csv',header+'hash groups calls',summary,task)
    save(raw/'vector-bounds.csv',header+'batch calls full_groups total_groups padded_groups full_share occupancy',bounds,task)
    save(raw/'vector-profile.csv','i hash groups calls',[[i,vectors[i],x,m]for (i,x),m in sorted(cases[0].items())],task)
    save(raw/'vector-source.csv','table sha',sources+[[h,sha(data/'ssa'/(h+'.ssa'))]for h in vectors],task)
    print(len(cases),'frames',len(cases[0]),'grid cases',len(runs),'runs')
    for q in sorted(set(tuple(r[2:]) for r in bounds)):print(*q)
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);batches(task)
