"""Bracket allocation of the values observed by the typed sampler output."""
import sampler_ids as original
from sampler_ids import *
def staged(w):return samples/('phase-'+('slot' if w=='slot' else 'indirect'))
def build_staged(task):
    data=[]
    for w in ['heap','slot']:
        text=machine(w).with_suffix('.m').read_text()
        start=text.index('        for (unsigned k=0;k<variant;k++)')
        end=text.index('        id<MTLBuffer> report=',start)
        pad=text[start:end]
        step='''        assert(strlen(argv[5])==6 && !strncmp(argv[5],"load-",5));
        unsigned stage=atoi(argv[5]+5);
        assert(stage<=6);
        void (^reserve)(void)=^{
'''+pad+'        };\n'
        text=text[:start]+step+text[end:]
        text=text.replace('BOOL load = !strcmp(argv[5], "load");','BOOL load = YES;')
        points=['id<MTLLibrary> library=','MTLComputePipelineDescriptor *pipeline =','BOOL load =',
                'pipeline.binaryArchives =','id<MTLComputePipelineState> state =','assert(state.threadExecutionWidth',
                'fprintf(stderr,"dynamic ']
        for i,expr in enumerate(points):
            loc='        '+expr
            assert text.count(loc)==1,loc
            text=text.replace(loc,f'        if(stage=={i})reserve();\n'+loc)
        exe=staged(w);src=exe.with_suffix('.m')
        if task=='run' and not exe.exists():
            src.write_text(text)
            sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
        assert src.read_text()==text
        data.append([w,sha(src),sha(exe)])
    save(results/'phase-host.csv','way source exe',data,task)
staged_observe=FunctionType(observe.__code__,dict(vars(original),machine=staged))
def timing(task):
    data=[];tags=['en','rl']
    for way in ['heap','slot']:
        name=case(way,tags);lib=samples/(name+'.metallib');arc=lib.with_suffix('.archive')
        _,ref=shader_values(way,tags)
        for n in [9,126]:
            for phase in range(7):
                key=f'phase-{way}-{n}-{phase}'
                r=staged_observe(task,key,way,n,'load-'+str(phase),lib,arc,tags,ref)
                data.append([*r,phase])
                print(key,r[7],r[10],r[11],flush=True)
    save(results/'phase.csv',columns+' phase',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for action in steps:{'build':build_staged,'test':timing}[action](task)
