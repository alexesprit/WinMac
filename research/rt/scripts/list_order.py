"""Time an optional GPU sort ahead of the stock pipeline. Keep the input
immutable. Preserve replay validation, including per-encoder timestamps.
"""
from sparse_grid import *
from family_more import using
sortdir=fa/'order';sortlog=fr/'order'
for q in sortdir,sortlog:q.mkdir(exist_ok=True)
names=['rank','network','copy']
def metal():
    for m,name in enumerate(names):
        src=samples/(name+'.metal')
        src.write_text(f'#define METHOD {m}\n'+(root/'rt/src/list_order.metal').read_text())
        compile_msl(src,name)
        print(name,sha(src.with_suffix('.metallib')),flush=True)
def prepare_inputs(dest,kinds):
    prepare(dest,kinds)
    for name in names:shutil.copyfile(samples/(name+'.metallib'),dest/(name+'.metallib'))
def order_host():
    s='#include <algorithm>\n'+driver()
    marker='    NSMutableDictionary *stage='
    s=model.replace(s,marker,(root/'rt/src/list_order.inc').read_text()+'\n'+marker)
    s=model.replace(s,'bool split=![build isEqualToString:@"msc"] && ![build isEqualToString:@"direct"];',r'''NSString *method=[build componentsSeparatedByString:@"-"].lastObject;
        auto ordering=methods[method];
        bool ready=[method isEqualToString:@"ready"];
        bool replace=ready||ordering;
        bool split=[method isEqualToString:@"voxel"];
        bool two=ordering||split;''')
    s=model.replace(s,'        auto prep=',r'''        std::vector<U> expected(list,list+groups);
        if(![method isEqualToString:@"copy"])std::sort(expected.begin(),expected.end());
        memset(keys.contents,0xa3,keys.length);
        if(ready)memcpy((char*)keys.contents+guard,expected.data(),groups*4);
        auto prep=''')
    before='        auto ed=[MTLComputePassDescriptor computePassDescriptor];'
    s=model.replace(s,before,r'''        if(ordering){
            auto pd=[MTLComputePassDescriptor computePassDescriptor];
            auto m=pd.sampleBufferAttachments[0];m.sampleBuffer=counters;
            m.startOfEncoderSampleIndex=0;m.endOfEncoderSampleIndex=1;
            auto pass=[cmd computeCommandEncoderWithDescriptor:pd];
            [pass setComputePipelineState:ordering];
            [pass setBuffer:cb offset:0 atIndex:0];
            [pass setBuffer:keys offset:guard atIndex:1];
            [pass setBytes:&groups length:sizeof(groups) atIndex:2];
            [pass dispatchThreadgroups:MTLSizeMake(1,1,1) threadsPerThreadgroup:MTLSizeMake(256,1,1)];
            [pass endEncoding];
        }
'''+before)
    s=model.replace(s,'em.startOfEncoderSampleIndex=0;em.endOfEncoderSampleIndex=1;',
                    'em.startOfEncoderSampleIndex=ordering?2:0;em.endOfEncoderSampleIndex=ordering?3:1;')
    s=model.replace(s,'[e setBuffer:heaps[l] offset:0 atIndex:0];',r'''[e setBuffer:(replace?ordered:heaps[l]) offset:0 atIndex:0];
            if(replace){
                [e useResource:view usage:MTLResourceUsageRead];
                [e useResource:keys usage:MTLResourceUsageRead];
            }''')
    s=s.replace('split?','two?')
    s=model.replace(s,'        if(trial!=reps)continue;',r'''        check(!memcmp(cb.contents,list,cb.length),@"original list changed");
        if(replace){
            auto bytes=(const unsigned char*)keys.contents;
            check(!memcmp(bytes+guard,expected.data(),groups*4),@"permutation");
            for(U j=0;j<keys.length;j++)if(j<guard || j>=guard+groups*4)assert(bytes[j]==0xa3);
            if(!trial){
                NSString *p=[dest stringByAppendingPathComponent:[build stringByAppendingString:@".keys"]];
                check([[NSData dataWithBytes:bytes length:keys.length] writeToFile:p atomically:YES],p);
            }
        }
        if(trial!=reps)continue;''')
    return s
def source_for(h,k):
    route=k.split('-')[0]
    if k.endswith('-voxel'):return stage(h,k)
    assert k==route or k.split('-')[-1] in names+['ready']
    return lib(h,route)
def sorted_case(h,mask,n,name,priv,route,mode,rounds=12):
    key='msc' if name=='row' else 'msc-'+name
    tag=f'order-{h[:4]}-{mask}-{n}-{name}-{priv}-{route}'
    dense=route+'-slot-voxel'
    kinds=['msc']+(['direct'] if route=='direct' else [])+[route+'-'+k for k in ['ready','rank','copy','network']]+[dense]
    if name!='row':kinds.reverse()
    exe=fa/f'order_main{priv}';sets=1
    _,_,env,_=subset(h,mask,n,key)
    if mode=='run' and not (fr/tag).exists():
        using(invoke,prepare=prepare_inputs)(tag,h,'short',kinds,exe,model.fm/(h+'.slots'),n,sets,rounds,priv,key,source_for,env)
    table,groups,vol,(d,rec,meta,t,first,post)=surfaces(tag,h,mask,mode)
    assert (meta['exe'],meta['groups'],meta['sets'],meta['private'],meta['kinds'],meta['trials'],meta['env']['STUDY_LIST'])==(sha(exe),n,1,priv,kinds,rounds,key)
    check_spans(d,dense,table,vol,'span6layers')
    inp=permutation(key)[:n]
    data=[]
    for k in kinds:
        algo=k.split('-')[-1]
        p=d/(k+'.metallib')
        assert sha(p)==sha(source_for(h,k))
        body=Path(str(p)+'.archive.bin')
        assert sha(body)==sha(fa/'pso'/f'{h}-{k.split("-")[0]}-{int(k==dense)}.metallib.archive.bin')
        main=first[k];stage_times=[0];helper=''
        if algo in names+['ready']:
            want=inp if algo=='copy' else sorted(inp)
            assert len(set(inp))==n
            assert (d/(k+'.keys')).read_bytes()==b'\xa3'*256+struct.pack(f'<{n}I',*want)+b'\xa3'*(256+4096-4*n)
            if algo!='ready':
                main=post[k];stage_times=first[k]
                assert sha(d/(algo+'.metallib'))==sha(samples/(algo+'.metallib'))
                helper=sha(d/(algo+'.metallib.archive.bin'))
        elif k==dense:stage_times=post[k];helper=sha(postfile(d,k))
        data.append([tag,h,mask,n,name,priv,route,k,med(t[k]),relative(t[k],t[route]),relative(t[k],t[dense]),med(main),med(stage_times),sha(body),helper])
    print(tag,[(v[7],*v[8:13]) for v in data],flush=True)
    return data
header_order='tag hash mask groups order private route build gpu_us vs_stock vs_dense main_us helper_us native helper'
def run(key,mode):
    h,mask,priv,route=key.split('-')
    assert (fa/'order_main.mm').read_text()==order_host()
    main=next(x for x in family if x.startswith(h))
    data=[]
    for n in [64,256,1024]:
        for name in (['row','random','morton'] if n==1024 else ['row','random']):
            data+=sorted_case(main,int(mask),n,name,int(priv),route,mode)
    store_table(sortlog/f'{key}.csv',header_order,data,mode)
if __name__=='__main__':
    if sys.argv[1]=='build':metal();compile_host('order_main',order_host())
    else:
        for key in sys.argv[2:]:run(key,sys.argv[1])
