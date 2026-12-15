"""Independent read and write controls with an aliasing MTLBuffer or texture view, one view bound."""
from sampler_atomic import *
def view_host(way,view):
    return samples/('view-'+('slot' if way=='slot' else 'table')+'-'+view)
def make_view(task):
    records=[]
    for way in ['slot','heap']:
        parent=atomic_host(way).with_suffix('.m').read_text()
        for view in ['raw','texture']:
            rawmem='''        id<MTLBuffer> bytes=[device newBufferWithLength:256 options:MTLResourceStorageModeShared];
        check(bytes!=nil,@"integer data",nil);
'''
            if view=='texture':
                rawmem+='''        MTLTextureDescriptor *item=[MTLTextureDescriptor
            textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:64
            resourceOptions:MTLResourceStorageModeShared usage:MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite];
        id<MTLTexture> r=[bytes newTextureWithDescriptor:item offset:0 bytesPerRow:256];
        check(r!=nil,@"view",nil);
'''
            code=parent[:parent.index('        MTLTextureDescriptor *item')]+rawmem+parent[parent.index('        for(int t=0;t<2;t++){'):]
            code=re.sub(r'\[r replaceRegion:.*?;','memcpy(bytes.contents,initial,sizeof(initial));',code)
            code=re.sub(r'\[r getBytes:.*?;','memcpy(snapshot,bytes.contents,256);',code)
            if view=='raw':
                code=code.replace('[encoder setTexture:r atIndex:1];','[encoder setBuffer:bytes offset:0 atIndex:2];')
            exe=view_host(way,view);src=exe.with_suffix('.m')
            if task=='run' and not exe.exists():
                src.write_text(code)
                sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
            assert code==src.read_text()
            records.append([way,view,sha(src),sha(exe)])
    save(results/'buffer-host.csv','way view source exe',records,task)
def compare(task):
    data=[]
    for view in ['texture','raw']:
        for other in ['sample','gather']:
            for way in ['slot','heap','lane']:
                for op in ['read','write']:
                    code,ref=kernel(way,op,other)
                    if view=='texture':
                        code=code.replace('texture2d<uint,access::read_write>','texture_buffer<uint,access::'+op+'>')
                        code=code.replace('r.read(p)','r.read(i)').replace('r.write(v,p)','r.write(v,i)')
                    else:
                        code=code.replace('texture2d<uint,access::read_write> r [[texture(1)]]','device uint *r [[buffer(2)]]')
                        code=code.replace('r.read(p).x','r[i]').replace('r.write(v,p)','r[i]=v.x')
                    key=f'view-{view}-{other}-{way}-{op}'
                    r=datarow(task,key,code,ref,view_host(way,view))
                    data.append([view,way,other,op,*r])
                    print(key,r[9],r[10][:79],flush=True)
    save(results/'buffer.csv','view way other op '+heading,data,task)
    print(Counter((r[0],r[1],r[3],r[13]) for r in data))
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'build':make_view,'test':compare}[step](task)
