"""Select the five raw words at each of the 8c99 back edges on a verified R32Uint sink."""
from loop_observer import *
from types import SimpleNamespace
def stem(h,role,edited):return h+'-rows-'+('prefix' if edited else 'stock')
def chosen(h):
    g=pe.GraphSSA(h)
    tags=[]
    for b,(_, *loads) in sites(h,'stock').items():
        ids=[]
        for v in loads:
            element,=[x for x in g.body['b'+str(b)] if g.d[x][1:]==['extract',v,'0']]
            iv,=[x for x in g.body['b'+str(b)] if g.d[x]==['i32','cast','Bitcast',element]]
            ids.append(int(iv[1:]))
        tags.append([b,*ids])
    return tags
def emit(task,h,edited):
    tags=chosen(h);sink=pe.sink(h,'fold')
    key=stem(h,'row',edited)
    out=product/(key+'.dxil');details=obs/(key+'.log')
    def setup(*args):
        return dict(pw.pb.environment(*args),TRACE_OUTPUT_ID=sink[1:],TRACE_ROWS=';'.join(','.join(map(str,q)) for q in tags))
    env=dict(vars(pw.pb),names=lambda *_:(out,details),environment=setup,tree=builddir,binary=binary)
    result=FunctionType(pw.pb.invoke.__code__,env)(h,'watchall' if edited else 'watch',False,task=='run' and not out.exists(),None)
    assert result==(out,details,False)
    assert list(map(int,re.findall(r'^observe-rows (\d+) ',details.read_text(),re.M)))==[t[0] for t in tags]
    assert 'trace sink '+sink[1:]+' ' in details.read_text()
    a=pe.stores(pe.GraphSSA(h));g=pe.GraphSSA(code=out.with_suffix('.ssa').read_text());b=pe.stores(g)
    assert a.keys()==b.keys()
    for x,t in a.items():
        if x==sink:
            assert b[x]!=t and b[x][:7]==t[:7] and b[x][-1]==t[-1]
            assert len(set(b[x][7:11]))==1 and g.d[b[x][7]][0]=='i32'
        else:assert b[x]==t
    old=SimpleNamespace(early=SimpleNamespace(atlas=pt.cpu.home))
    opts=dict(vars(pe.host),art=product,log=obs,old=old,focus=h)
    if task=='run' and not out.with_suffix('.ops').exists():
        FunctionType(pe.host.compile_ops.__code__,opts)(key)
    assert sha(out.with_suffix('.slots'))==sha(pt.cpu.home/(h+'.slots'))
    return [h,key,sink,json.dumps(tags),sha(binary),*[sha(out.with_suffix(x)) for x in ['.dxil','.ssa','.ops','.slots','.root','.layout']]]
def convert(task,h):
    tool=product/'convert.py'
    s=(root/'msc/scripts/convert.py').read_text()
    s=s.replace("work=base/'msc/artifacts'","work=base/'air/artifacts/loop/observed'")
    s=s.replace("folder=base/'replay/artifacts'","folder=work").replace('parents[2]','parents[4]')
    keys=[stem(h,'row',i) for i in (0,1)]
    if task=='run':
        tool.write_text(s)
        with (obs/'convert.log').open('w') as f:
            subprocess.run([sys.executable,tool,*keys],check=True,stdout=f,stderr=f)
    assert tool.read_text()==s
    return [sha(product/(k+'.metallib')) for k in keys]
if __name__=='__main__':
    task,mode=sys.argv[1:]
    if mode=='emit':save(obs/'emit.csv','hash tag sink watches compiler dxil ssa ops slots root layout',[emit(task,first,e) for e in (0,1)],task)
    if mode=='convert':save(obs/'convert.csv','hash original prefix',[[first,*convert(task,first)]],task)
