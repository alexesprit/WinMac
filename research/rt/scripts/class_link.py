"""Bind the producing texture directly at the consuming heap index.
Class offsets are enabled. Paired tests here freeze a single GPU permutation.
"""
from list_targets import *
import class_device as c
from class_compile import allclasses,cr,cg,classify
from class_relation import consumer,select,uses
code=root/'rt/src'
reportdir=cr/'link';reportdir.mkdir(exist_ok=True)
def linked():
    s=target_host()
    header=(code/'class_gpu.hpp').read_text()
    header=header.replace('#include "class_inputs.hpp"',(code/'class_inputs.hpp').read_text().replace('#include "whole_data.hpp"',''))
    s=model.replace(s,'using namespace Fixture;',header.replace('#pragma once','')+'\nusing namespace Fixture;')
    s=model.replace(s,'    for(auto &[idx,words]:in.buf) {',r'''    in.buf.at(117)[2416/4]=atoi(getenv("CL_W"));
    in.buf.at(117)[2420/4]=atoi(getenv("CL_H"));
    for(auto &[idx,words]:in.buf) {''')
    i=s.index('    auto cb=[dev');j=s.index('    auto heap=',i)
    s=s[:i]+(code/'class_link.inc').read_text()+s[j:]
    s=s.replace('cb.length+guard*2','length+guard*2').replace('bytesPerRow:cb.length','bytesPerRow:length')
    s=model.replace(s,'view.gpuResourceID._impl,cb.length','view.gpuResourceID._impl,length')
    s=model.replace(s,'@[@"ymajor",@"xmajor",@"morton",@"block"]','@[@"ymajor",@"xmajor",@"copy"]')
    i=s.index('        NSString *tag=@(getenv("STUDY_LIST"));')
    j=s.index('        auto prep=',i)
    s=s[:i]+'''        auto list=predicted.buf.at(slot).data()+start;
        std::vector<U> expected(list,list+groups);
        if([method isEqualToString:@"ymajor"])
            std::sort(expected.begin(),expected.end(),[](U a,U b){return (a&65535)<(b&65535);});
        if([method isEqualToString:@"xmajor"]){
            auto col=[](U a){return ((a&255)<<8)|((a>>8)&255);};
            std::sort(expected.begin(),expected.end(),[&](U a,U b){return col(a)<col(b);});
        }
        memset(keys.contents,0xa3,keys.length);
'''+s[j:]
    s=model.replace(s,'[pass setBuffer:cb offset:0','[pass setBuffer:cb offset:ClassBuffers::guard+start*4')
    s=model.replace(s,'[pass setBuffer:keys offset:guard','[pass setBuffer:keys offset:guard+start*4')
    s=model.replace(s,'check(!memcmp(cb.contents,list,cb.length),@"original list changed");',r'''ClassOutput after(extent);buffers.read(classifier,after);
        check(predicted.buf==after.buf,@"producer backing changed");''')
    s=model.replace(s,'memcmp(bytes+guard,expected.data()','memcmp(bytes+guard+start*4,expected.data()')
    s=model.replace(s,'j<guard || j>=guard+groups*4','j<guard+start*4 || j>=guard+(groups+start)*4')
    return s
def setup(d,kinds):
    prepare(d,kinds)
    for k in ['ymajor','xmajor','copy']:
        f=samples/(('' if k=='copy' else 'order_')+k+'.metallib')
        shutil.copyfile(f,d/(k+'.metallib'))
def config(hh,case,ordinal,slot,route):
    assert allclasses[ordinal]==hh
    p=Program(hh)
    _,_,idx,_=consumer(p,ordinal)
    # Between the folded plan and the declared loads each argument has
    # only one downstream path, and both have to terminate at the list index.
    binding=p.handles()
    traced=[]
    for k,q in select(p,'rawBufferLoad.f32'):
        if binding[q[4]][:2]!=('heap',117):continue
        off=p.addr(q[5]);fields=p.lit(q[7])
        for u in uses(p,k):
            a=p.d[u]
            assert a[1]=='extract'
            delta=int(a[3])*4
            if off+delta not in (2416,2420):continue
            assert (1<<(delta//4))&fields
            traced.append(off+delta)
            for step in range(6):
                if u==idx:break
                u,=uses(p,u)
            assert u==idx
    assert set(traced)==({2416,2420} if ordinal else set())
    env=dict(zip('CL_W CL_H CL_PATTERN CL_ENABLE CL_SECOND'.split(),map(str,c.cases[case])))
    env.update(CL_PSO=str(c.bindings()[c.modes.index(route)]),CL_INDEX=str(ordinal),CL_SLOT=str(slot))
    w,hgt=map(int,[env['CL_W'],env['CL_H']])
    return env,w*hgt
def payload(case,extent,slot,ordinal,d):
    for stream in [279,280]:
        orig=list(c.lists(c.ca/case,extent,stream))
        made=list(c.lists(d/'produced',extent,stream))
        for (k,a),(q,b) in zip(orig,made):assert k==q and sorted(a)==sorted(b)
    return list(c.lists(d/'produced',extent,slot))[ordinal][1]
def run_one(job,mode):
    case,ordinal,slot,mask,priv,producer,route=job
    hh=allclasses[ordinal]
    assert hh in family
    tag=f'link-{case}-{ordinal}-{slot}-{mask}-{priv}-{producer}-{route}'
    env,extent=config(hh,case,ordinal,slot,producer)
    reference=list(c.lists(c.ca/case,extent,slot))[ordinal][1]
    n=len(reference)
    assert n>0 and len(set(x&65535 for x in reference))==n
    _,hostenv,old=sources(hh,mask)
    env.update(hostenv)
    dense=route+'-slot-voxel'
    kinds=['msc','direct',route+'-copy',route+'-xmajor',route+'-ymajor',dense]
    if priv:kinds.reverse()
    exe=fa/f'linked{priv}';d=fa/tag
    if mode=='run' and not (fr/tag).exists():
        start=using(invoke,prepare=setup)
        start(tag,hh,'short',kinds,exe,model.fm/(hh+'.slots'),n,1,12,priv,'input',copy_source,env)
    keys=payload(case,extent,slot,ordinal,d)
    low=[x&65535 for x in keys];seq=tuple(low+[0]*(1024-n))
    _,surface=lookup(seq)
    table,groups,vol,(_,rec,meta,t,first,post)=surface(tag,hh,mask,mode)
    assert (meta['groups'],meta['private'],meta['exe'],meta['kinds'],meta['trials'])==(n,priv,sha(exe),kinds,12)
    assert all(meta['env'][k]==v for k,v in env.items())
    check_spans(d,dense,table,vol,'span6layers')
    results=[]
    for k in kinds:
        p=d/(k+'.metallib');algo=k.split('-')[-1]
        assert sha(p)==sha(copy_source(hh,k))
        archive=Path(str(p)+'.archive.bin')
        assert sha(archive)==sha(fa/'pso'/f'{hh}-{k.split("-")[0]}-{int(k==dense)}.metallib.archive.bin')
        start=keys;order=keys;helper='';short=[0];main=first[k]
        if algo in ('xmajor','ymajor','copy'):
            order=keys if algo=='copy' else sorted(keys,key=lambda v:priority(algo,v&65535))
            want=struct.pack(f'<{n}I',*order)
            prefix=256+4*extent*ordinal
            assert (d/(k+'.keys')).read_bytes()==b'\xa3'*prefix+want+b'\xa3'*(512+128*extent-prefix-4*n)
            assert sha(d/(algo+'.metallib'))==sha(samples/(('' if algo=='copy' else 'order_')+algo+'.metallib'))
            helper=sha(d/(algo+'.metallib.archive.bin'))
            short=first[k];main=post[k]
        elif k==dense:helper=sha(postfile(d,k));short=post[k]
        results.append([tag,hh,case,ordinal,slot,mask,priv,producer,route,n,k,*locality(low),
                        *locality([w&65535 for w in order]),med(t[k]),relative(t[k],t[route]),
                        med(main),med(short),sha(archive),helper,sha(d/f'produced-{slot}.bin')])
    store_table(rec/'scores.csv',head,results,mode)
    print(tag,n,[(x[10],x[15],x[16]) for x in results],flush=True)
    return results
head='tag hash case ordinal slot mask private producer route groups build source_blocks source_rows blocks rows us vs_stock main_us helper_us native helper list'
jobs=[
    ('only18',18,280,0,0,'msc','msc'),('only19',19,280,1,1,'direct','direct'),
    ('only2',2,280,0,1,'msc','direct'),('only16',16,280,0,1,'direct','msc'),
    ('mix',18,280,0,1,'msc','msc'),('mix',17,279,1,1,'direct','direct'),
    ('bands',19,280,1,0,'msc','msc'),('bands',2,280,0,1,'direct','direct'),
    ('mix',2,280,0,0,'msc','msc'),('mix',19,280,1,1,'direct','direct'),
    ('scatter',18,280,0,0,'msc','msc'),('areas',18,280,0,0,'msc','msc'),
    ('odd',18,280,0,0,'msc','msc'),('pair',18,280,0,1,'direct','direct')]
def batch(mode,indices):
    assert (fa/'linked.mm').read_text()==linked()
    data=[]
    for i in (list(map(int,indices)) or range(len(jobs))):data.extend(run_one(jobs[i],mode))
    if not indices:store_table(reportdir/'results.csv',head,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_host('linked',linked())
    else:batch(sys.argv[1],sys.argv[2:])
