"""Compare Metal function lifetimes against the exact file-opening sequence in tt_device."""
import tt_cache as parent
from tt_cache import *
from tt_device import f,refs,lib,host
from pathlib import Path
import types
def scoped():
    s=cache_driver().replace('        for(int j=4;',r'''        id<MTLLibrary> prior=nil;
        dispatch_data_t bytes=nil;
        __weak id<MTLFunction> weakFn=nil;
        __weak id<MTLLibrary> weakLib=nil;
        for(int j=4;''').replace('if(level==3)','if(level==3||level==12)')
    s=s.replace('if(level>=4) {','if(level>=4 && level!=12) {')
    s=s.replace('instance=[device newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];',r'''if(level==7 || level==8){
                    if(level==7 || !bytes){
                        NSData *file=[NSData dataWithContentsOfFile:path];
                        check(file!=nil,@"file",nil);
                        bytes=dispatch_data_create(file.bytes,file.length,dispatch_get_main_queue(),DISPATCH_DATA_DESTRUCTOR_DEFAULT);
                    }
                    instance=[device newLibraryWithData:bytes error:&error];
                }else if(level==9 && prior) instance=prior;
                else instance=[device newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
                if(level==9)prior=instance;''')
    s=s.replace('[libraries addObject:instance];','if(j==4)weakLib=instance; if(level<10)[libraries addObject:instance];')
    s=s.replace('[functions addObject:pipeline.computeFunction];','if(j==4)weakFn=pipeline.computeFunction; if(level<10)[functions addObject:pipeline.computeFunction];')
    s=s.replace('instance==libraries[0]','instance==weakLib').replace('pipeline.computeFunction==functions[0]','pipeline.computeFunction==weakFn')
    return s.replace('            [files addObject:archive];','            if(level<10)[files addObject:archive];').replace(
        'pipeline.computeFunction=(level>=2?[instance newFunctionWithName:@(argv[2])]:old);',
        'pipeline.computeFunction=[instance newFunctionWithName:instance.functionNames.firstObject];')
def lifetime(mode):
    tests=make('audit')
    for name,src in [('lifetime',scoped()),('check0',observed(0)),('check1',observed(1))]:
        p=e/(name+'.mm')
        if mode=='build':
            p.write_text(src)
            sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2','-I',f.rt,'-I',f.dest,
                    '-framework','Foundation','-framework','Metal',p,'-o',p.with_suffix('')],check=True)
        assert p.read_text()==src
    if mode=='build':return
    import inspect
    src=inspect.getsource(parent.invoke).replace("e/('cache' if level else 'identity')","e/'lifetime'")
    src=src.replace("f'copy-{i}.metallib'","f'copy-{i if level==11 else 0}.metallib'")
    env=dict(parent.__dict__)
    exec(src,env)
    rows=[]
    for n in range(6,13):
        for i,data in enumerate(orderings(tests)):
            rows+=env['invoke'](mode,f'set{n}-{i}',n,data)
        s=[v for v in rows if n==v[1]]
        print(n,len(s),sum(v[6] for v in s),'exact',sum(v[7] for v in s),'first',collections.Counter(tuple(v[8:12]) for v in s))
    save(l/'lifetime.csv','process mode dispatch origin donor actual exact first lib_eq fn_eq state_eq rid_eq archive library stream',rows,mode)
    check_deep(mode)
def observed(fixed):
    s=host(fixed).split('    Entry h[320]')[0]
    s=s.replace('    for(unsigned i=0;i<count;i++){',r'''    __weak id<MTLFunction> fn=nil;
    __weak id<MTLLibrary> library=nil;
    for(unsigned i=0;i<count;i++){''').replace('        [states addObject:ps];',r'''        if(!i){fn=d.computeFunction; library=lib;}
        printf("%d,%d,%d,%d,%d,%d\n",i,fn!=nil,library!=nil,fn==d.computeFunction,library==lib,states.count?ps==states[0]:1);
        [states addObject:ps];''')
    return s+'    return 0;\n}}\n'
def check_deep(mode):
    out=[]
    for fixed in [0,1]:
        for rev in [0,1]:
            import json
            folder=l/f'p{fixed}-1-{rev}'
            meta=json.loads((folder/'run.json').read_text())
            args=meta['args'];args[0]=e/f'check{fixed}'
            log=folder/'observe.log';stream=folder/'observe.csv'
            if mode=='run' and not stream.exists():
                with stream.open('w') as buf,log.open('w') as err:
                    sp.run(args,stdout=buf,stderr=err,check=True,timeout=60,env=dict(os.environ,DEEP_CFG=str(f.raw/meta['cpu']/'input.cfg')))
            vals=list(csv.reader(stream.open()))
            assert len(vals)==len(refs[fixed])
            out.extend([[fixed,rev]+v for v in vals])
    save(l/'observe.csv','fixed reverse index first_fn_alive first_lib_alive fn_eq lib_eq ps_eq',out,mode)
    print('Resolve',collections.Counter(tuple(x[3:]) for x in out))
if __name__=='__main__':lifetime(sys.argv[1])
