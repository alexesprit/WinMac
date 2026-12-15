"""Bind the store only after checking its actual slot on the control."""
from prefix_watch import *
import prefix_host as host
import prefix_routes as routes
from types import SimpleNamespace
from functools import lru_cache
def subject(policy):
    assert policy in ['word','fold']
    return programs() if policy=='word' else hashes()
def chosen(h,policy):return targets(h) if policy=='word' else list(sites(h))
def stem(h,policy,edit):return h+'-'+policy+('-watchall' if edit else '-watch')
def filepair(h,policy,edit):
    k=stem(h,policy,edit)
    return art/(k+'.dxil'),watch/(k+'.log')
def parent(h,policy):
    return reference('audit',h,'match-7',1,'stock') if policy=='word' else split('audit',h,'lit-uneven',1,'stock')
def stores(g):
    return {k:q for k,q in g.d.items() if q[1]=='call' and 'Store.' in q[2]}
@lru_cache(None)
def sink(h,policy):
    g=GraphSSA(h);d=parent(h,policy)
    actual={k:(int(a),int(b)) for k,a,b in re.findall(r'^handle (v\d+) range (\d+) (\d+)$',(d/'cpu.log').read_text(),re.M)}
    v,=[v for v,q in stores(g).items() if q[2]=='dx.op.bufferStore.i32' and actual[q[4]]==(290,290)]
    assert visits(d)[int(g.at[v][1:])]==32 and g.lit(g.d[v][-1])==15
    return v
def emit(mode,h,policy,edit):
    v=sink(h,policy)
    edges=chosen(h,policy)
    def setup(*args):
        return dict(pb.environment(*args),TRACE_POLICY=policy,TRACE_OUTPUT_ID=v[1:],TRACE_SITES=','.join(map(str,edges)))
    paths=filepair(h,policy,edit)
    env=dict(vars(pb),names=lambda *_:paths,tree=private,binary=exe,environment=setup)
    f,diag,same=FunctionType(pb.invoke.__code__,env)(h,'watchall' if edit else 'watch',False,mode=='run',None)
    assert not same
    events=re.findall(r'^observe (\d+) ',diag.read_text(),re.M)
    assert list(map(int,events))==edges
    assert 'trace sink '+v[1:]+' ' in diag.read_text()
    g=GraphSSA(code=f.with_suffix('.ssa').read_text())
    a=stores(GraphSSA(h));b=stores(g)
    assert a.keys()==b.keys()
    for k,q in a.items():
        if k!=v:assert b[k]==q
        else:
            assert b[k][:7]==q[:7] and b[k][-1]==q[-1] and b[k]!=q
            assert len(set(b[k][7:11]))==1 and g.d[b[k][7]][0]=='i32'
    if mode=='run':
        previous=SimpleNamespace(early=SimpleNamespace(atlas=cpu.home))
        FunctionType(host.compile_ops.__code__,dict(vars(host),focus=h,old=previous))(f.stem)
    assert sha(f.with_suffix('.slots'))==sha(cpu.home/(h+'.slots'))
    return [h,policy,int(edit),v,len(edges),len(g.br),*[sha(f.with_suffix(e)) for e in ['.dxil','.ssa','.ops','.slots','.root','.layout']]]
def ids(policy,prefixes):
    return [h for h in subject(policy) if not prefixes or h[:4] in prefixes]
def batch(mode,op,policy,prefixes):
    selection=ids(policy,prefixes);assert selection
    if op=='emit':
        for h in selection:
            destfile=watch/(h+'-'+policy+'.csv')
            action='run' if mode=='run' and not destfile.exists() else 'audit'
            out=[emit(action,h,policy,edit) for edit in (False,True)]
            summary(action,'watch/'+destfile.stem,'hash policy edit sink count blocks dxil ssa ops slots root layout',out)
            print('verified',h[:4],policy,out[0][3],out[0][5],out[1][5],flush=True)
    else:
        keys=[stem(h,policy,e) for h in selection for e in (False,True)]
        assert all((watch/(h+'-'+policy+'.csv')).exists() for h in selection)
        if op in ('msc','direct'):
            todo=[k for k in keys if not routes.library(k,op).exists()]
            assert mode=='run'
            for j in range(0,len(todo),8):routes.generate(op,todo[j:j+8])
        elif op=='archive':
            import water_archive as arc
            harvest=FunctionType(arc.gather.__code__,dict(vars(arc),b=art,l=watch,lib=routes.library))
            for stage in ['msc','direct']:harvest(stage,keys)
        else:raise ValueError(op)
if __name__=='__main__':batch(*sys.argv[1:4],sys.argv[4:])
