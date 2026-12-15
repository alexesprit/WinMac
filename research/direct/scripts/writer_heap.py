"""Generate the heap ABI variants and a private runner from the existing oracle."""
from writer_build import *
import shutil
sys.path.insert(0,str(base.parents[1]/'air/scripts'))
from container_air import unwrap
def materialize():
    body = (base.parents[1]/'msc/src/run.m').read_text()
    body = edit(body, '    uint32_t zero[8]={};', '''    id<MTLBuffer> inner=[d newBufferWithBytes:heap length:sizeof heap options:0];
    check(inner!=nil,nil,"allocate heap");
    uint64_t pairheap[]={inner.gpuAddress, inner.gpuAddress+24};
    uint32_t zero[8]={};''')
    body = edit(body,'        else [e setBytes:heap', '''        else if ([@(argv[i]).lastPathComponent hasPrefix:@"heap"]) {
            [e useResource:inner usage:MTLResourceUsageRead];
            [e setBytes:pairheap length:[@(argv[i]).lastPathComponent hasPrefix:@"heap-dual"]?16:8 atIndex:0];
        }
        else [e setBytes:heap''')
    (out/'run.m').write_text(body)
    subprocess.run(['clang','-fobjc-arc','-O2','-framework','Metal','-framework','Foundation',out/'run.m','-o',out/'run'],check=True)
    for name in ('two','c','fork2'):
        shutil.copyfile(base/(name+'.metallib'),out/(name+'.metallib'))

def variants():
    source = (base/'generic.ll').read_text()
    dual = edit(source,'ptr addrspace(2) %heap) {','ptr addrspace(2) %heap, ptr addrspace(2) %other) {')
    dual = edit(dual,'ptr addrspace(2) %heap, i64 3','ptr addrspace(2) %other, i64 0')
    for name, body in [('heap',source),('heap-dual',dual)]:
        p = out / (name+'.ll')
        p.write_text(body)
        for opt in (0,2):
            lib = out/(name+str(opt)+'.metallib')
            subprocess.run([out/'nested/llc','-march=air','-O'+str(opt),'-filetype=obj',p,'-o',lib],check=True)
            bc = lib.with_suffix('.bc')
            bc.write_bytes(unwrap(lib.read_bytes()))
            ll = lib.with_suffix('.ll')
            subprocess.run(['metal-opt','-S',bc,'-o',ll],check=True)
            assert ('%argbuf.convert = type { '+', '.join(['i64 addrspace(2)*']*(1+(name=='heap-dual')))+' }') in ll.read_text()
            print(name,opt,sha(lib))

if __name__=='__main__':
    materialize()
    variants()
