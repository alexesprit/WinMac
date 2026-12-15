"""Forward count words with an existing dominating read. Only valid on these stable inputs."""
from row_singles import *
def dominates(g,a,b):
 if b==a:return True
 q=[b];seen={b}
 while q:
  x=q.pop()
  if x=='entry':return False
  assert g.pred[x]
  for y in g.pred[x]:
   if y!=a and y not in seen:seen.add(y);q.append(y)
 return True
def counts(plan):
 g=plan.g
 return [(g.block[x],g.lines[g.block[x]][g.lines[g.block[x]].index(x)+2]) for x,t in g.s.items() if t==g.s[plan.plans[0]['v'][0]]]
def certified(plan):
    sites0=counts(plan);g=plan.g
    pairs={}
    assert len(sites0)==10
    for b,ld in sites0:
        lines=g.lines[b]
        j=lines.index(ld)
        gep,cast=lines[j-2:j]
        assert g.s[cast]==f'bitcast i8 addrspace(1)* {gep} to i32 addrspace(1)*'
        assert g.s[ld]==f'load i32, i32 addrspace(1)* {cast}, align 4'
        assert g.users[cast]=={ld} and g.users[gep]=={cast}
        donors=[z for a,z in sites0 if a!=b and dominates(g,a,b)]
        if donors:pairs[ld]=donors
    final={x:next(y for y in ys if y not in pairs) for x,ys in pairs.items()}
    assert len(pairs)==6 and len(set(final.values()))==2
    return final
class Forward:
    def __init__(self,text):
        self.p=Plan(text)
        self.replace=certified(self.p)
    def __call__(self,key):
        p=self.p;g=p.g;offset=p.offset
        lines=p.src.copy()
        replace=self.replace.copy()
        if key=='reuse-inner':
            inside={q['v'][2] for q in p.plans}
            replace={x:y for x,y in replace.items() if x in inside}
            assert len(replace)==3
        if key=='reuse-move':
            incoming={0:1,2:3}
            for i,j in incoming.items():
                a=p.plans[i];donor=p.plans[j]['v'][2]
                dst=replace[donor]
                assert dominates(g,a['head'],g.block[dst])
                assert g.pred[g.block[dst]]=={a['out']}
                x=a['v'][2]
                here=offset[g.lines[a['pre']][-1]]
                lines[here]='\n'.join(lines[offset[x]-2:offset[x]+1]+[lines[here]])
                for pos in range(offset[x]-2,offset[x]+1):lines[pos]=''
                for name,value in list(replace.items()):
                    if value==dst:replace[name]=x
                replace[dst]=x
            assert len(replace)==8
        for x in replace:
            pos=offset[x]
            for j in range(pos-2,pos+1):lines[j]=''
        return renumber(names.sub(lambda m:replace.get(m[0],m[0]),'\n'.join(lines)+'\n'))
cases=['reuse-inner','reuse-all','reuse-move']
def verify(task):
    details=[];diffs=[];proof=[]
    for name,p in sources.items():
        app=Forward(p.with_suffix('.ll').read_text())
        for i,a in enumerate(app.p.plans):
            ld=a['v'][2];dom=app.replace.get(ld,'')
            proof.append([name,i,ld,a['head'],dom,app.p.g.block.get(dom,'')])
        actual,base=[ac.u.native_path(destination(name,key)).read_bytes() for key in ('reuse-inner','control')]
        assert actual==ac.u.native_path(destination(name,'reuse-all')).read_bytes()
        if name=='intact':
            combined=bytearray(base)
            for tag in ['h1','h3','h4']:
                isolated=ac.u.native_path(destination(name,tag)).read_bytes()
                for i,(v,w) in enumerate(zip(base,isolated)):
                    if v!=w:
                        assert combined[i]==v
                        combined[i]=w
            assert combined==actual
        keys=['control','hoist',*cases]+(variants if name=='intact' else [])
        for key in keys:
            if key in ['control','hoist']:continue
            pair='control' if key!='reuse-move' else 'hoist'
            a,b=[ac.u.info(ac.u.native_path(destination(name,k)).with_suffix('.obj')) for k in [pair,key]]
            x,y=a['main'],b['main']
            delta=[i for i,(u,v) in enumerate(zip(x,y)) if u!=v] if len(x)==len(y) else []
            eq=[k for k in a if k!='obj' and a[k]!=b[k]]
            if len(x)==len(y):
                for i in delta:diffs.append([name,key,pair,i,x[i],y[i]])
            if name=='intact' and key in ['h1','h3','h4']:
                i=delta[0]
                assert delta==list(range(i,i+8,2))
                assert x[i:i+8:2]==bytes([y[i+2],y[i],y[i+6],y[i+4]])
            details.append([name,key,pair,len(y)-len(x),len(delta) if len(x)==len(y) else '',','.join(eq),int(x==y)])
            print(*details[-1],flush=True)
    save(notes/'dom.csv','which site ld header donor donor_block',proof,task)
    save(notes/'diffs.csv','which tag base pos from_byte into_byte',diffs,task)
    save(notes/'forward.csv','which tag base change differing sections same_main',details,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for generation in steps:
        if generation=='check':verify(task)
        else:table(task,generation,cases,Forward,'forward')
