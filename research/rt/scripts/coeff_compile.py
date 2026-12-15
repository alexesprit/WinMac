"""Rebuild one CPU-reached loop on each frontend. Reuse the prior repack controls."""
from coeff_fixture import *
import coeff_pass as cp
import resolve_observe as host
policies=['middle','peel','pred','wrong']
def basename(stage,policy):return stage+'-'+policy
def sources(stage):
    text=host.code(stage)
    g=cp.graph(text)
    sites=list(cp.candidates(stage,text))
    b={'msc':'%53749','direct':'%b1134'}[stage]
    site,=[s for s in sites if s[0]==b]
    plan=cp.Plan(g,site)
    assert plan.ty=='i32' and bool(plan.addr)==(stage=='msc')
    yield 'copy',text
    if plan.addr:yield 'hoist',plan.apply(text,'hoist')
    for policy in policies:
        if policy=='wrong':
            # Experimental sensitivity check. Make the entry for step three
            # use the fallback. Only test on the coefficient-varying input.
            test,=[k for k,v in plan.tests.items() if v==3]
            plan.tests[test]=-1
            yield policy,plan.apply(text,'middle')
        else:yield policy,plan.apply(text,policy)
def build(mode,stages):
    for stage in stages:
        for policy,text in sources(stage):
            key=basename(stage,policy);base=directory/key
            if mode=='run':host.emit(stage,text,base)
            path=base.with_suffix('.metallib')
            assert text==base.with_suffix('.ll').read_text() and path.stat().st_size>0
            if policy=='copy':assert sha(path)==sha(host.ob/(stage+'-plain.metallib'))
            print(key,path.stat().st_size,sha(path)[:14],flush=True)
def pool():
    p={}
    for s in host.stages:
        p[s]=host.paths[s]
        for k in ['copy',*policies]+(['hoist'] if s=='msc' else []):
            name=basename(s,k)
            p[name]=directory/(name+'.metallib')
    return p
if __name__=='__main__':build(sys.argv[1],sys.argv[2:] or host.stages)
