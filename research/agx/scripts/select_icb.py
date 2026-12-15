"""Distinguish descriptor opt-in from ordinary indirect dispatch. No ICB is executed."""
from select_psos import *
def alt_driver(task,op,icb,tab):
    base=driver_matrix(task,op,'icb') if icb else driver(op,1)
    if not tab:return base
    exe=lab/(base.name+'-argtable')
    x=base.with_suffix('.m').read_text()
    x=x.replace('            for(int j=0;j<16;j++){','''            id<MTLBuffer> indices=[device newBufferWithLength:16*8 options:MTLResourceStorageModeShared];
            [encoder setBuffer:indices offset:0 atIndex:4];
            for(int j=0;j<16;j++){''')
    x=x.replace('[encoder setSamplerState:sm atIndex:j];','''[encoder setSamplerState:sm atIndex:j];
                ((uint64_t*)indices.contents)[j]=sm.gpuResourceID._impl;''')
    assert '((uint64_t*)indices.contents)' in x and 'id<MTLBuffer> indices=' in x
    src=exe.with_suffix('.m')
    if task=='run' and not exe.exists():
        src.write_text(x)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
    assert src.read_text()==x
    return exe
def alt_text(op,mode):
    order=[0,1,2,3]
    x,ref=form(op,1,'attr',order)
    if mode=='slots':return x,ref
    parms=''.join(f',sampler s{i} [[sampler({i})]]' for i in order)
    assert x.count(parms)==1
    if mode=='const':
        add=',compare_func::less_equal' if op=='compare' else ''
        x=x.replace(parms,'').replace(') {\n',') {\n    constexpr sampler stable(coord::normalized,address::clamp_to_edge,filter::nearest'+add+');\n')
        ref=model(op,[0]*4)
        for k in order:x=x.replace(f'(s{k},','(stable,')
    elif mode=='arg':
        x=x.replace('struct Entry','struct Filter {sampler s;};\nstruct Entry')
        x=x.replace(parms,',constant Filter *lookup [[buffer(4)]]')
        for k in order:x=x.replace(f'(s{k},',f'(lookup[{k}].s,')
    else:raise ValueError(mode)
    return x,ref
def run_icb(task):
    data=[]
    for enabled,op,mode in itertools.product((0,1),types0,['slots','const','arg']):
        key=f'icb-{op}-{mode}-{enabled}'
        if mode=='slots':key=f'pso-{op}-'+('icb' if enabled else 'unused')
        if mode=='slots' and not enabled:key=ident(op,1,'mode-attr')
        exe=alt_driver(task,op,enabled,mode=='arg')
        x,ref=alt_text(op,mode)
        src=lab/(key+'.metal');path=src.with_suffix('.archive')
        if task=='run' and not src.exists():src.write_text(x)
        assert x==src.read_text()
        status,out,log=execute(task,key+'-write',[src,'test','0',path,'write'],logs,exe)
        if status:
            assert enabled and 'Compute function cannot be used with indirect command buffers' in log,log[:440]
            main='';hit=[]
        else:
            check(out,ref,key)
            status2,out2,log2=execute(task,key+'-load',[src,'test','0',path,'load'],logs,exe)
            assert not status2,log2[:268]
            check(out2,ref,key)
            if task=='run' and not path.with_suffix('.obj').exists():extract(path)
            z=pp.info(path.with_suffix('.obj'));main=digest(z['main']);hit=list(detect_more(z['main']))
        print(key,status,[w[2:4]for pc,w,r in hit],flush=True)
        data.append([enabled,op,mode,key,status,sha(exe),sha(src),main,digest(ref),json.dumps(hit)])
    save(logs/'icb.csv','icb op mode key error exe src main expected hits',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    run_icb(task)
