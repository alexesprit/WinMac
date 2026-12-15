"""Fixture specialization using only constant definitions obtained by compiling MSL."""
from slot_lighting import *
source=root/'air/src/slot_states.metal'
def fixture(task):
    p=slots/'template.metallib'
    if task=='run' and not p.exists():
        sp.run(['metal','-fmodules-cache-path='+str(slots/'modules'),'-std=metal3.2','-mmacosx-version-min=15.0',
                '-fmetal-math-mode=safe',source,'-o',p],check=True)
    txt=p.with_suffix('.ll')
    if task=='run' and not txt.exists():txt.write_text(lp.typed(unwrap(p.read_bytes())))
    t=txt.read_text()
    state=re.findall(r'^(@__air_sampler_state[.\d]* = internal addrspace\(2\) constant \[2 x i64\] \[i64 (\d+), i64 0\], align 8)$',t,re.M)
    mapping=re.findall(r'call .*?@air\.(sample_\S+?)\(.*?(@__air_sampler_state[.\d]*) to %struct\._sampler_t',t)
    names=[q[0].split()[0] for q in state]
    assert len(state)==len(mapping)==4
    assert [v for _,v in mapping]==names[::-1]
    assert all(('compare_depth' in fn)==(i==1) for i,(fn,v) in enumerate(mapping))
    meta=re.findall(r'!\{!"air.sampler_state", \[2 x i64\] addrspace\(2\)\* (@__air_sampler_state[.\d]*)\}',t)
    assert names==meta
    write(log/'constants.csv','slot symbol bits src lib ir',[[i,n,hex(int(s[1])),sha(source),sha(p),sha(txt)] for i,(n,s) in enumerate(zip(names[::-1],state[::-1]))],task)
    return [v[0] for v in state[::-1]]
def inline(t,constants,bindings):
    assert '@__air_sampler_state' not in t and '!air.sampler_states =' not in t
    used=sorted(set(bindings.values()),reverse=True)
    ids=[];lines=[];metadata=[]
    first=1+max(map(int,re.findall(r'^!(\d+) =',t,re.M)))
    for i,k in enumerate(used):
        name=constants[k].split()[0]
        lines.append(constants[k]);ident='!'+str(first+i)
        ids.append(ident);metadata.append(ident+' = !{!"air.sampler_state", [2 x i64] addrspace(2)* '+name+'}')
    for raw,k in bindings.items():
        name=constants[k].split()[0]
        t=t.replace(sam+' '+raw+',',sam+' bitcast ([2 x i64] addrspace(2)* '+name+' to '+sam+'),')
    t=t.replace('define void @main','\n'.join(lines)+'\n\ndefine void @main')
    return t+'!air.sampler_states = !{'+', '.join(ids)+'}\n'+'\n'.join(metadata)+'\n'
def build(task):
    const=fixture(task)
    rec=[]
    for key in lighting:
        ref=library(key+'-msc');t=ref.with_suffix('.ll').read_text()
        fields,uses=base_of(t,4)
        p=library(key+'-static')
        u=convert(task,p,ref.read_bytes(),t,inline(t,const,fields))
        assert u.count('!"air.sampler_state"')==4 and u.count(' = load '+sam+',')==0
        assert u.count('bitcast ([2 x i64] addrspace(2)* @__air_sampler_state')==sum(uses.values())
        for mode,d in [('msc',ref),('static',p)]:
            rec.append([key,mode,sha(ref),sha(d),sha(d.with_suffix('.ll'))])
        print(key,sum(uses.values()),p.stat().st_size)
    write(log/'static.csv','program mode reference lib text',rec,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    build(task)
