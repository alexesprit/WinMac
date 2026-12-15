"""Screen retained RT graphs without an input contract. Do not admit extra dispatches."""
from sign_matrix import *
def screen(task):
    table=[];detail=[]
    for h,info in pb.rows.items():
        if h in lp.targets:
            p,text,hits,summary,same=emit('audit',h,'inspect','off',tag='key-inspect')
        else:
            p,text,hits,summary,same=emit(task,h,'inspect','off',tag='reach')
        assert same and len(summary)==1
        raw,accepted,origins=summary[0]
        n=calls(p)
        ops=Counter(k for _,k,_,_ in hits)
        assert raw>=accepted==len(hits) and origins==len({(k,b)for _,_,k,b in hits})
        # Count the two overloads separately. They need not be paired elsewhere.
        assert ops['read']<=min(n[:2]) and ops['write']<=min(n[2:])
        table.append([h,info['family'],info['profile_ms'],int(h in lp.targets),*n,raw,accepted,origins,
                    ops['read'],ops['write'],sha(p),sha(p.with_suffix('.ssa'))])
        detail.extend([h,*row] for row in hits)
    write(logs/'reach.csv','hash family profile_ms tested fr ir fw iw recognized matched origins read write dxil ssa',table,task)
    write(logs/'keys.csv','hash block operation root bias',detail,task)
    for family in ('Resolve','Gather'):
        t=[r for r in table if r[1]==family]
        print(family,len(t),'with match',sum(r[9]>0 for r in t),'patterns',sum(r[8]for r in t),
             'reads',sum(r[11] for r in t),'writes',sum(r[12]for r in t),'keys range',
             min(r[10] for r in t),max(r[10] for r in t),'tested',sum(r[3] for r in t))
if __name__=='__main__':
    task,=sys.argv[1:];assert task in ('run','audit')
    screen(task)
