"""Check the guarded first term and live outputs for candidate contractions."""
from matrix_sharing import *
from itertools import combinations_with_replacement
def inputs(g,k):
    v=g.defs[k]
    assert v[:2]==('float','select')and g.defs[v[3]]==('float','float','0')
    test=g.defs[v[2]];p=g.defs[v[4]]
    assert test[:3]==('i1','bin','Or')and p[:3]==('float','bin','Mul')
    checks=[]
    for check in test[3:]:
        c=g.defs[check]
        assert c[:3]==('i1','cmp','32')and g.const(c[4])==0
        zero=g.defs[c[3]]
        assert zero[:3]==('i32','bin','And')and g.const(zero[4])==0x7f800000
        cast=g.defs[zero[3]]
        assert cast[:3]==('i32','cast','Bitcast')
        checks.append(cast[3])
    assert sorted(checks)==sorted(p[3:])
    return p[3:]
def ordered(g,k):
    data=[];v=g.defs[k]
    while v[:3]==('float','call','dx.op.tertiary.f32'):
        assert g.const(v[3])==46
        data.append(v[4:6]);k=v[-1];v=g.defs[k]
    data.append(inputs(g,k))
    return list(zip(*reversed(data)))
def ancestry(g,values):
    todo=list(values);seen=set(todo)
    while todo:
        v=g.defs[todo.pop()]
        for x in v[2:]:
            if x not in seen and x in g.defs:seen.add(x);todo.append(x)
    return seen
def read(task):
    candidates=rows(raw/'sharing.csv')
    chosen={r['hash']:r for r in candidates if r['stage']=='Cs'and r['k']=='8'}
    table=[];validation=[]
    for h,r in chosen.items():
        p=data/'outside'/(h+'.ssa')
        assert sha(p)==next(q['digest']for q in rows(raw/'geometry.csv')if q['hash']==h)
        g=scan.Graph(p.read_text())
        c=chains(g)
        thread,indexed=variation(g)
        if r['reuse']=='4':
            group={k:ordered(g,k)for k in c if len(c[k])==15}
            factors=sorted(set(z for pair in group.values()for z in pair))
            assert len(factors)==4 and all(len(a)==16 for a in factors)
            assert len({v for a in factors for v in a})==64
            expected=Counter(combinations_with_replacement(range(4),2))
            assert Counter(tuple(sorted(map(factors.index,pair)))for pair in group.values())==expected
            store=[k for k,v in g.defs.items()if v[1]=='call'and 'Store' in v[2]]
            assert set(group)<=ancestry(g,store)
            for k,(a,b)in group.items():
                validation.append([h,g.block[k],k,factors.index(a),factors.index(b),' '.join(a),' '.join(b)])
            name='gram';shared=set();uses=list(group);width=16
        else:
            uses=r['uses'].split()
            # The initial guarded coefficient can be a separate bitcast of the
            # same constant in each color component. Coalesce only that case.
            def same(v):
                t=g.defs[v]
                if t[:3]==('float','cast','Bitcast')and t[3].startswith('c'):return t[3]
                return v
            pairs=[[tuple(map(same,p))for p in ordered(g,k)]for k in uses]
            assert len(uses)==3 and all(len(a)==len(b)==9 for a,b in pairs)
            common=[set.intersection(*(set((a[q],b[q]))for a,b in pairs))for q in range(9)]
            assert all(len(values)==1 for values in common)
            shared=set.union(*common)
            factors=[a for pair in pairs for a in pair]
            assert len(shared)==9 and len(set(v for p0 in factors for v in p0))==36
            name='channel';width=9
        allterms=set(v for seq in factors for v in seq)
        table.append([h,r['program'],name,len(uses),width,len(allterms),len(shared),
            len(shared&thread.keys()),len((allterms-shared)&thread.keys()),len((allterms-shared)&indexed.keys()),sha(p)])
        print(r['program'],table[-1][2:-1])
    assert len(table)==6 and len(validation)==10
    save(raw/'contractions.csv','hash program pattern chains k factors common shared_lane varying_lane varying_indexed digest',table,task)
    save(raw/'symmetric.csv','hash block sink left right x y',validation,task)
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);read(task)
