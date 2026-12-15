"""Keep the original Z3 expressions and exercise counterexamples.
Use Z3's own SMT parser and simplifier for stand-alone verification.
"""
from class_relation import *
fixtures=cr/'relation-full'
def test(case,prem,checks,counter,mode):
    s=z3.Solver();s.add(*prem);s.add(z3.Or(*[a!=b for a,b in checks]))
    f=fixtures/(case+'.smt2')
    query='(check-sat-using (then (using-params simplify :som true) smt))'
    raw=s.to_smt2().replace('(check-sat)',query)
    if mode=='run' and not f.exists():f.write_text(raw+('(get-model)\n' if counter else ''))
    # Re-check the relation built from the current SSA, independent of saved expressions.
    solve(None,prem,checks,counter)
    result=sp.check_output(['z3','-T:5',f],text=True,timeout=8)
    assert result.splitlines()[0]==('sat' if counter else 'unsat'),(case,result[:50])
    witness=f.with_suffix('.txt')
    if mode=='run':witness.write_text(result)
    assert witness.read_text().splitlines()[0]==result.splitlines()[0]
    return [case,len(checks),result.splitlines()[0],sha(f),sha(witness)]
def witness(mode):
    if mode=='run':fixtures.mkdir(exist_ok=True)
    out=[]
    for ordinal,hh in enumerate(allclasses):
        p=load(hh)
        prem,checks,idx,xy=consumer(p,ordinal)
        out.append(test(hh,prem,checks,False,mode))
        wrong=list(checks);wrong[0]=(wrong[0][0],j+w*h*((ordinal+1)%32))
        out.append(test(hh+'-next',prem+[w==32,h==32,j==1],wrong,True,mode))
        # Perturb a live operation, not the property.
        read=next(k for k,q in select(p,'waveReadLaneFirst.i32') if p.d[q[4]][1]=='phi')
        shift,=[k for k in uses(p,read) if p.d[k][1:3]==['bin','LShr']]
        p.d[shift][-1]=next(k for k,q in p.d.items() if q==['i32','int','16'])
        prem,checks,*_=consumer(p,ordinal)
        out.append(test(hh+'-shift',prem+[key==256],checks,True,mode))
        p=load(hh)
        gid=select(p,'groupId.i32')[0][0]
        p.br['b0'][1]=gid
        try:consumer(p,ordinal)
        except AssertionError:pass
        else:raise AssertionError('escaped gid')
    for slot in [281,278]:
        p=load(classify)
        prem,checks,idx,cls=package(p,slot)
        stem=classify+str(slot)
        out.append(test(stem,prem,checks,False,mode))
        # Permit a 257th X. Bit eight now aliases the first bit of Y.
        out.append(test(stem+'-overflow',prem[:2]+[x==256,y==0],[(checks[2][0]&255,x)],True,mode))
        b=p.handles()
        atomic=next(q for k,q in select(p,'atomicBinOp.i32') if b[q[4]][1]==slot)
        k=p.d[atomic[6]][4]
        assert p.d[k][1:3]==['bin','Shl']
        p.d[k][-1]=next(k for k,q in p.d.items() if q==['i32','int','4'])
        prem,checks,*_=package(p,slot)
        out.append(test(stem+'-stride',prem+[bucket_id==2],checks,True,mode))
    store_table(cr/'relation-full.csv','case checks solver query result',out,mode)
    print(Counter(q[2] for q in out),'plus',len(allclasses),'rejected extra uses')
if __name__=='__main__':witness(sys.argv[1])
