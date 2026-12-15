"""Measure fresh atomic classification and GPU-driven indirect consumer.
No CPU readback or known group count argument inside the timed command.
"""
from class_link import *
counters=cr/'indirect';counters.mkdir(exist_ok=True)
def dynamic():
    s=linked()
    s=model.replace(s,'    fresh();',r'''    fresh();
    ClassOutput byClass=predicted;
    for(U slot:{279,280}){
        auto &data=byClass.buf.at(slot);
        for(U n=0;n<32;n++){
            U num=predicted.buf.at(slot==280?281:278)[8*n];assert(num<=extent);
            std::sort(data.begin()+extent*n,data.begin()+extent*n+num);
        }
    }
    NSMutableData *history=[NSMutableData data];
    U args[256]={};
    for(U i=0;i<32;i++)args[i*8+1]=args[i*8+2]=1;
    auto initCounters=[dev newBufferWithBytes:args length:1024 options:0];check(initCounters!=nil,@"header");
    auto indirect=buffers.raw[@(which)];
    NSUInteger argument=ClassBuffers::guard+32*ordinal;''')
    s=model.replace(s,'const U runs=2;','const U runs=3;')
    needle='        auto cmd=[q commandBuffer];\n        if(split){'
    s=model.replace(s,needle,'        auto cmd=[q commandBuffer];\n'+(code/'class_indirect.inc').read_text()+'        if(split){')
    s=model.replace(s,'[pass setBytes:&groups length:sizeof(groups) atIndex:2];','[pass setBuffer:indirect offset:argument atIndex:2];')
    s=model.replace(s,'[e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];',
                '[e dispatchThreadgroupsWithIndirectBuffer:indirect indirectBufferOffset:argument threadsPerThreadgroup:shape];')
    s=model.replace(s,'NSMakeRange(0,taken)','NSMakeRange(0,6)')
    s=model.replace(s,'data.length==taken*sizeof','data.length==6*sizeof')
    s=model.replace(s,'        check(predicted.buf==after.buf,@"producer backing changed");','')
    s=model.replace(s,'        ClassOutput after(extent);buffers.read(classifier,after);',(code/'class_after.inc').read_text())
    return s
def analyze(job,mode):
    case,ordinal,slot,mask,priv,producer,route=job
    hh=allclasses[ordinal];assert hh in family
    tag=f'indirect-{case}-{ordinal}-{slot}-{mask}-{priv}-{producer}-{route}'
    env,extent=config(hh,case,ordinal,slot,producer)
    reference=list(c.lists(c.ca/case,extent,slot))[ordinal][1]
    n=len(reference)
    assert n>0 and len(set(x&65535 for x in reference))==n
    _,hostenv,old=sources(hh,mask);env.update(hostenv)
    dense=route+'-slot-voxel'
    kinds=['msc','direct',route+'-copy',route+'-xmajor',route+'-ymajor',dense]
    if priv:kinds.reverse()
    exe=fa/f'indirect{priv}';d=fa/tag;rec=fr/tag
    if mode=='run' and not rec.exists():
        start=using(invoke,prepare=setup)
        start(tag,hh,'short',kinds,exe,model.fm/(hh+'.slots'),n,1,12,priv,'input',copy_source,env)
    keys=payload(case,extent,slot,ordinal,d)
    low=[x&65535 for x in keys];seq=tuple(low+[0]*(1024-n))
    _,surface=lookup(seq)
    table,groups,vol,(_,_,meta,t,first,post)=surface(tag,hh,mask,mode)
    assert (meta['groups'],meta['private'],meta['exe'],meta['kinds'],meta['trials'])==(n,priv,sha(exe),kinds,12)
    assert all(meta['env'][k]==v for k,v in env.items())
    check_spans(d,dense,table,vol,'span6layers')
    log=(rec/'run.log').read_text()
    headers=re.findall(r'^appended (\d+) (\d+) (\d+) (\d+)$',log,re.M)
    times=read(rec/'times.csv');assert len(headers)==len(times)
    stream=(d/'stream.bin').read_bytes();assert len(stream)==n*4*len(times)
    metrics=[];results=[]
    for pos,(cl,b) in enumerate(zip(headers,times)):
        trial,i,lo,hi=map(int,cl);build=kinds[i];algo=build.split('-')[-1]
        assert trial==int(b['trial']) and i==int(b['index'])
        assert int(b['g0'])<=lo<hi<=int(b['g1'])
        assert lo<=int(b['first0']) and hi<=int(b['first1'])
        seq=struct.unpack_from(f'<{n}I',stream,pos*4*n)
        assert sorted(seq)==sorted(reference)
        short=[v&65535 for v in seq]
        digest=hashlib.sha256(stream[pos*n*4:(pos+1)*4*n]).hexdigest()
        metrics.append([trial,build,lo,hi,round((hi-lo)/1e3,4),*locality(short),*c.metrics(seq),digest])
        if trial==0 and algo in ['xmajor','ymajor','copy']:
            order=seq if algo=='copy' else sorted(seq,key=lambda v:priority(algo,v&65535))
            want=struct.pack(f'<{n}I',*order)
            prefix=256+4*extent*ordinal
            assert (d/(build+'.keys')).read_bytes()==b'\xa3'*prefix+want+b'\xa3'*(512+128*extent-prefix-4*n)
    store_table(rec/'classify.csv','trial build cbegin cend us blocks rows pairs distance row adjacent down sha',metrics,mode)
    for k in kinds:
        p=d/(k+'.metallib');algo=k.split('-')[-1]
        assert sha(p)==sha(copy_source(hh,k))
        archive=Path(str(p)+'.archive.bin')
        assert sha(archive)==sha(fa/'pso'/f'{hh}-{k.split("-")[0]}-{int(k==dense)}.metallib.archive.bin')
        helper='';short=[0];main=first[k]
        if algo in ['xmajor','ymajor','copy']:
            assert sha(d/(algo+'.metallib'))==sha(samples/(('' if algo=='copy' else 'order_')+algo+'.metallib'))
            helper=sha(d/(algo+'.metallib.archive.bin'))
            short=first[k];main=post[k]
        elif k==dense:helper=sha(postfile(d,k));short=post[k]
        used=[x for x in metrics if x[0]>0 and x[1]==k]
        results.append([tag,hh,case,ordinal,slot,mask,priv,producer,route,n,k,
                        med([x[5] for x in used]),med([x[6] for x in used]),med(t[k]),relative(t[k],t[route]),
                        med([x[4] for x in used]),med(main),med(short),sum(x<y for x,y in zip(t[k],t[route])),
                        len({x[-1] for x in used}),sha(archive),helper,hashlib.sha256(stream).hexdigest()])
    store_table(rec/'scores.csv',header,results,mode)
    print(tag,n,[(x[10],x[13],x[14],x[18]) for x in results],flush=True)
    return results
header='tag hash case ordinal slot mask private producer route groups build blocks rows us vs_stock classify_us main_us helper_us wins permutations native helper stream'
def all_jobs(mode,indices):
    assert (fa/'indirect.mm').read_text()==dynamic()
    data=[]
    for i in (list(map(int,indices)) or range(len(jobs))):data.extend(analyze(jobs[i],mode))
    if not indices:store_table(counters/'results.csv',header,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_host('indirect',dynamic())
    else:all_jobs(sys.argv[1],sys.argv[2:])
