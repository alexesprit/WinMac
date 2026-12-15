"""Strict execution of the same masks on MSL or descriptor-heap ABI."""
from waves import *
sys.path.insert(0,str(root/'agx/scripts'))
import divergence as dv
from operands import datasets,packed,outputs,extract,out
import csv
def build():
    code=(out/'signed-probe.m').read_text()
    code=code[:code.index('        unsigned variant=') if 'unsigned variant=' in code else code.index('        unsigned variant =')] + '''
        BOOL heap=!strcmp(argv[3],"heap");
        id<MTLLibrary> library=[device newLibraryWithURL:[NSURL fileURLWithPath:@(argv[1])] error:&error];
        check(library!=nil,@"load library",error);
''' +code[code.index('        MTLComputePipelineDescriptor *pipeline'):]
    code=code[:code.index('        [encoder setBuffer:input')] + '''
        if(heap){
            uint64_t records[]={input.gpuAddress,0,input.length,output.gpuAddress,0,output.length};
            uint64_t zero[4]={0};
            [encoder setBytes:records length:sizeof records atIndex:0];
            [encoder setBytes:zero length:sizeof zero atIndex:1];
            [encoder setBytes:zero length:sizeof zero atIndex:2];
            [encoder useResource:input usage:MTLResourceUsageRead];
            [encoder useResource:output usage:MTLResourceUsageWrite];
        }else{
            [encoder setBuffer:input offset:0 atIndex:0];
            [encoder setBuffer:output offset:0 atIndex:1];
        }
''' +code[code.index('        [encoder dispatchThreadgroups:'):]
    (d/'run.m').write_text(code)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',d/'run.m','-o',d/'run'],check=True)
def execute(n,kind,abi='heap'):
    arc=d/(n+'.archive')
    fn='main' if abi=='heap' else 'test'
    for index,key in enumerate(dv.keys):
        got=sp.check_output([d/'run',d/(n+'.metallib'),fn,abi,arc,'write' if index==0 else 'load'],input=packed(key))
        (d/(n+'.'+key+'.out')).write_bytes(got)
        if index==0:main=extract(arc)
        def ref(i,a,b,c,full):
            if not int(a)&1:return [0xabad1dea]
            members=[j for j in range(i&32,(i&32)+32) if full or dv.patterns[index][j]&1]
            return [dv.value(kind,members,i,dv.patterns[index])]
        def count(full):
            want=outputs(lambda *args:ref(*args,full),datasets[key])
            assert len(got)==len(want)
            return sum(v!=w for v,w in zip(memoryview(got).cast('I'),memoryview(want).cast('I')))
        guards=sum(v!=0xcccccccc for i,v in enumerate(memoryview(got).cast('I')) if i%8)
        cmp=out/('d1_'+kind+'.'+key+'.out')
        yield [n,key,abi,len(main),count(False),count(True),guards,got==cmp.read_bytes(),hashlib.sha256(got).hexdigest()]
def run(names,label):
    build()
    with (root/'msc/raw'/(label+'.csv')).open('w',buffering=1) as f:
        w=csv.writer(f)
        w.writerow('name data abi main_B participant_miss full_miss guards matches_branch_msl hash'.split())
        for n,kind,abi in names:
            for row in execute(n,kind,abi):
                w.writerow(row)
                print(*row[:8],flush=True)
if __name__=='__main__':
    run([(n,n.split('_')[-1],'heap') for n,_ in bodies()],'waves')
