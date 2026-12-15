"""Identify ambiguous anchor losses and verify relocation records independent of disassembly."""
from nt_align import *
import itertools
def skip_one(key,x,y):
    X=edge(x);Y=edge(y)
    assert len(X)==len(Y)+1
    ends=[i for i,_ in Y]+[len(y)]
    for k in range(len(X)):
        seq=X[:k]+X[k+1:]
        if any(not match(x[i:i+10],y[j:j+10]) for (i,t),(j,u) in zip(seq,Y)):continue
        lhs=[i for i,_ in seq]+[len(x)]
        pairs=[(bisect_left(lhs,t),bisect_left(ends,u),t,u) for (_,t),(_,u) in zip(seq,Y)]
        yield [key,k,*X[k],sum(i!=j for i,j,t,u in pairs),sum(lhs[i]-t!=ends[j]-u for i,j,t,u in pairs),
               sum(x[t:t+8]!=y[u:u+8] for i,j,t,u in pairs),sum(x[t:t+16]!=y[u:u+16] for i,j,t,u in pairs)]
def audit(mode):
    missed=[];rel=[];changed=[];metadata=[]
    for key,p in itertools.chain(cases(),direct()):
        rt=info(Path(str(p)+'.archive.obj'))
        nt=info(base(key)/(key+'-g17s.obj'))
        if len(edge(rt['main']))!=len(edge(nt['main'])):
            options=list(skip_one(key,rt['main'],nt['main']))
            winner=min(options,key=lambda r:r[4:7])
            print(key,len(options),'in order, zero landmark errors',sum(x[4]==0 for x in options),'lexicographic',winner[1:])
            missed+=options
        a0,a1=rt['relocs'],nt['relocs']
        assert len(a0)==len(a1)
        for j,((u,op,name),(v,r1,n1)) in enumerate(zip(a0,a1)):
            assert op==r1 and name==n1
            b=rt['__TEXT'][u:u+8];c=nt['__TEXT'][v:v+8]
            rel.append([key,j,u,v,v-u,op,int(b==c),int(b'_agc.const_sampler_heap_index_' in name) if isinstance(name,bytes) else 0])
            if u!=v:changed.append(rel[-1])
        lhs,rhs=rt['__GPU_METADATA'],nt['__GPU_METADATA']
        assert len(lhs)==len(rhs)
        for k,(i,j) in enumerate(zip(lhs,rhs)):
            if i!=j:metadata.append([key,k,i,j,len(lhs)])
    save(w/'candidates.csv','hash skipped pc_rt target_rt target_index_delta target_distance_delta target8_delta target16_delta',missed,mode)
    save(w/'relocs.csv','hash index rt nt difference type identical_next8 constant_sampler',rel,mode)
    save(w/'metadata.csv','hash index rt nt length',metadata,mode)
    print('relocs',len(rel),'offset changes',len(changed),'programs',len(set(q[0] for q in changed)),
          'same next8',sum(q[6] for q in rel),'of changed',sum(q[6] for q in changed),'constant sampler',sum(q[7] for q in rel))
    print('metadata',metadata[:6])
if __name__=='__main__':audit(sys.argv[1])
