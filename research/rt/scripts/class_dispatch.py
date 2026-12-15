"""Controls for GPU indirect dispatch and encoder transitions.
Identical PSO objects, bytes, tiles, heaps, atomic counters, and resource resets.
"""
from class_indirect import *
dispatch=cr/'dispatch';dispatch.mkdir(exist_ok=True)
modes=['fixed','preset','gpu','together-fixed','together-preset','together-gpu']
def source():
    s=dynamic()
    s=model.replace(s,'    auto initCounters=',r'''    U baked[3]={groups,1,1};
    auto known=[dev newBufferWithBytes:baked length:sizeof(baked) options:0];check(known!=nil,@"preset");
    auto initCounters=''')
    s=model.replace(s,'        NSString *path=@(argv[6+i]);',r'''        if(i){
            [states addObject:states.firstObject];
            fprintf(stderr,"state %u width=32 shared=0 same object\n",i);
            continue;
        }
        NSString *path=@(argv[6+i]);''')
    s=model.replace(s,'        bool two=ordering||split;',r'''        bool two=ordering||split;
        bool combined=[build containsString:@"together"];
        assert(!two && !replace && repeat==1);''')
    s=model.replace(s,'cm.startOfEncoderSampleIndex=4;cm.endOfEncoderSampleIndex=5;',
                    'cm.startOfEncoderSampleIndex=combined?0:4;cm.endOfEncoderSampleIndex=combined?1:5;')
    s=model.replace(s,'        [classifierEncoder endEncoding];',r'''        if(combined)[classifierEncoder memoryBarrierWithScope:MTLBarrierScopeBuffers|MTLBarrierScopeTextures];
        else [classifierEncoder endEncoding];''')
    s=model.replace(s,'auto e=[cmd computeCommandEncoderWithDescriptor:ed];','auto e=combined?classifierEncoder:[cmd computeCommandEncoderWithDescriptor:ed];')
    s=model.replace(s,'[e dispatchThreadgroupsWithIndirectBuffer:indirect indirectBufferOffset:argument threadsPerThreadgroup:shape];',r'''if([method isEqualToString:@"fixed"])[e dispatchThreadgroups:MTLSizeMake(groups,1,1) threadsPerThreadgroup:shape];
            else if([method isEqualToString:@"preset"])[e dispatchThreadgroupsWithIndirectBuffer:known indirectBufferOffset:0 threadsPerThreadgroup:shape];
            else {
                assert([method isEqualToString:@"gpu"]);
                [e dispatchThreadgroupsWithIndirectBuffer:indirect indirectBufferOffset:argument threadsPerThreadgroup:shape];
            }''')
    s=model.replace(s,'NSMakeRange(0,6)','NSMakeRange(0,combined?2:6)')
    s=model.replace(s,'data.length==6*sizeof','data.length==(combined?2:6)*sizeof')
    return model.replace(s,'v[4].timestamp,v[5].timestamp','combined?0ULL:v[4].timestamp,combined?0ULL:v[5].timestamp')
def check(job,mode,exe_label='dispatch',variants=modes):
    case,ordinal,slot,mask,priv,producer,route=job
    hh=allclasses[ordinal]
    tag=f'{exe_label}-{case}-{ordinal}-{slot}-{mask}-{priv}-{producer}-{route}'
    env,extent=config(hh,case,ordinal,slot,producer)
    reference=list(c.lists(c.ca/case,extent,slot))[ordinal][1]
    n=len(reference);assert n>0 and len(set(x&65535 for x in reference))==n
    _,hostenv,_=sources(hh,mask);env.update(hostenv)
    kinds=[route+'-'+x for x in variants]
    if priv:kinds.reverse()
    exe=fa/f'{exe_label}{priv}';d=fa/tag;rec=fr/tag
    if mode=='run' and not rec.exists():
        start=using(invoke,prepare=setup)
        start(tag,hh,'short',kinds,exe,model.fm/(hh+'.slots'),n,1,12,priv,'input',copy_source,env)
    keys=payload(case,extent,slot,ordinal,d)
    _,surface=lookup(tuple([x&65535 for x in keys]+[0]*(1024-n)))
    table,groups,vol,(_,_,meta,t,first,post)=surface(tag,hh,mask,mode)
    assert (meta['groups'],meta['private'],meta['exe'],meta['kinds'],meta['trials'])==(n,priv,sha(exe),kinds,12)
    assert all(meta['env'][k]==v for k,v in env.items())
    assert all(sha(d/(k+'.metallib'))==sha(lib(hh,route)) for k in kinds)
    native=sha(d/(kinds[0]+'.metallib.archive.bin'))
    assert native==sha(fa/'pso'/f'{hh}-{route}-0.metallib.archive.bin')
    stamps=re.findall(r'^appended (\d+) (\d+) (\d+) (\d+)$',(rec/'run.log').read_text(),re.M)
    times=read(rec/'times.csv');assert len(stamps)==len(times)
    blob=(d/'stream.bin').read_bytes();assert len(blob)==n*4*len(times)
    metrics=[];results=[]
    for pos,(cl,b) in enumerate(zip(stamps,times)):
        trial,i,lo,hi=map(int,cl);build=kinds[i]
        assert trial==int(b['trial']) and i==int(b['index'])
        if 'together' in build:assert lo==hi==0
        else:assert int(b['g0'])<=lo<hi<=int(b['g1']) and lo<=int(b['first0']) and hi<=int(b['first1'])
        seq=struct.unpack_from(f'<{n}I',blob,pos*4*n);assert sorted(seq)==sorted(reference)
        metrics.append([trial,build,lo,hi,round((hi-lo)/1e3,4),*locality([v&65535 for v in seq]),
                        *c.metrics(seq),hashlib.sha256(blob[pos*n*4:(pos+1)*4*n]).hexdigest()])
    store_table(rec/'classify.csv','trial build cbegin cend us blocks rows pairs distance row adjacent down sha',metrics,mode)
    for k in kinds:
        used=[x for x in metrics if x[0]>0 and x[1]==k]
        results.append([tag,hh,case,ordinal,route,n,k,med(t[k]),relative(t[k],t[route+'-fixed']),
                        relative(t[k],t[route+'-gpu']),med([x[4] for x in used]),med(first[k]),
                        med([x[5] for x in used]),len({x[-1] for x in used}),native,hashlib.sha256(blob).hexdigest()])
    store_table(rec/'scores.csv',fields,results,mode)
    print(tag,n,[(x[6],x[7],x[8]) for x in results],flush=True)
    return results
fields='tag hash case ordinal route groups build us vs_fixed vs_gpu classify_us main_or_combined_us blocks permutations native stream'
selection=[13,12,10,9,6,4,0,1]
def dispatches(mode,indices):
    assert (fa/'dispatch.mm').read_text()==source()
    data=[]
    for i in (list(map(int,indices)) or selection):data.extend(check(jobs[i],mode))
    if not indices:store_table(dispatch/'results.csv',fields,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':compile_host('dispatch',source())
    else:dispatches(sys.argv[1],sys.argv[2:])
