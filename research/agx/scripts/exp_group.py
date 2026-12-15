"""Pair perturbation where a one-site edit disturbed code generation."""
from exp_one import *
from itertools import combinations
def grouped(prefix,stage):
    q=key(prefix);h=q['hash'];mode=original(q)
    lib,s,b=reference(q)
    ops=[p for p in matcher.finditer(s) if p[2]!='rsqrt']
    folder=files/h
    status,obs=classify(b,build(folder,q,lib,edits(s,ops,lambda _:True),'all',mode,stage))
    assert status=='ok'
    group=read(folder/'individual.csv')
    pending=[int(z['id']) for z in group if z['outcome']!='ok']
    mapped={int(i) for v in group if v['outcome']=='ok' for i in v['pcs'].split()}
    pairs=[]
    for i,j in combinations(pending,2):
        src=edits(s,ops,lambda k:k in (i,j))
        target=build(folder,q,lib,src,f'pair-{i}-{j}',mode,stage)
        status,diff=classify(b,target)
        def arg(n):return ops[n-1][0].split('(float ')[-1].split(')')[0]
        if status=='ok':
            assert diff.items()<=obs.items() and not mapped.intersection(diff)
            mapped.update(diff)
        row=[i,j,arg(i),arg(j),status,len(target)-len(b),' '.join(map(str,diff)),digest(target)]
        print(*row[:-1],flush=True)
        pairs.append(row)
    path=folder/'paired.csv'
    if stage=='audit':assert [list(t.values()) for t in read(path)]==[list(map(str,row)) for row in pairs]
    else:
        with path.open('w') as f:
            w=csv.writer(f);w.writerow('i j arg1 arg2 outcome length_delta pcs altered'.split());w.writerows(pairs)
    print('assignments',h,len(mapped),len(obs))
if __name__=='__main__':grouped(sys.argv[2],sys.argv[1])

