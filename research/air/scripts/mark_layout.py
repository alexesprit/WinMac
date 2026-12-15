"""Compare exact archived bytes only within independently localized backward spans."""
from mark_shapes import *
ordinals=[0,6,11,13,25]
split={'f01234':[3,1,1],'g01234':[2,1,1,1],'d01234':[3,1],'j01234':[4]}
def inventory(task):
    spans0=[];diffs=[];stats=[]
    for which in ('intact','probe'):
        data={}
        for tag in ['control',*markers,*group]:
            o=program(which,tag)
            b=data[tag]=o['main'];v=spans(b)
            assert len(v)==31
            stats.append([which,tag,len(b),len(b)-len(data['control']),len(o['prefix']),len(o['relocs']),hashlib.sha256(b).hexdigest()])
            for j,i in enumerate(ordinals):
                start,pc=v[i];parts=sites(b,start,pc)
                widths=[1+((z[4]>>5)&3) for k,z in parts]
                assert widths==split.get(tag,[4,1])*hints.get(tag,4)
                assert all(z[1]&252==140 for k,z in parts)
                spans0.append([which,tag,j,blocks()[j],i,start,pc,pc-start,len(parts),json.dumps(widths),
                    ' '.join(f'{k-start}:{z.hex()}' for k,z in parts),hashlib.sha256(b[start:pc]).hexdigest()])
        for j,i in enumerate(ordinals):
            p,q=[data[arm+str(j)] for arm in 'pq']
            a=data['control'];start,pc=spans(p)[i]
            assert len(p)==len(q) and spans(p)==spans(q)
            assert p[:start]==q[:start] and p[pc:]==q[pc:]
            def changes(x,y):
                assert len(x)==len(y)
                return [(k,l,r) for k,(l,r) in enumerate(zip(x,y)) if l!=r]
            c=changes(p,q);assert c
            if j>=1 and which=='intact':
                assert [(l,r) for k,l,r in c]==[(196,180),(128,0),(4,5)]*4
                assert all((c[n+1][0]-c[n][0],c[n+2][0]-c[n][0])==(5,6) for n in range(0,12,3))
            vs=[changes(a,z) if len(z)==len(a) else None for z in (p,q)]
            if j>=2 and which=='intact':
                assert list(map(len,vs))==[4,8]
                assert sorted([k for seq in vs for k,l,r in seq])==[k for k,l,r in c]
            diffs.append([which,j,blocks()[j],i,start,pc,len(p)-len(a),len(c),json.dumps(c),*[json.dumps(v) for v in vs]])
    save(logmark/'correspondence.csv','which site block ordinal start end main_delta changed paired p_only q_only',diffs,task)
    save(logmark/'windows.csv','which tag site block ordinal start end length windows widths relative_records sha',spans0,task)
    save(logmark/'sizes.csv','which tag bytes delta prefix relocs main',stats,task)
    print('exact pairs',len(diffs),'spans',len(spans0),'windows',sum(r[8] for r in spans0))
if __name__=='__main__':inventory(sys.argv[1])
