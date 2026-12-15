"""Force one separate integer texture op alongside a runtime sample or gather."""
from sampler_mix import *
def atomic_host(way):
    return samples/('integer-'+('slot' if way=='slot' else 'table'))
def build(task):
    records=[]
    for way in ['slot','heap']:
        code=mixed_host('direct',way).with_suffix('.m').read_text()
        pos='        for(int t=0;t<2;t++){\n'
        assert code.count(pos)==1
        code=code.replace(pos,'''        MTLTextureDescriptor *item=[MTLTextureDescriptor
             texture2DDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:64 height:1 mipmapped:NO];
        item.storageMode=MTLStorageModeShared;
        item.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite|MTLTextureUsageShaderAtomic;
        id<MTLTexture> r=[device newTextureWithDescriptor:item];
        check(r!=nil,@"integer texture",nil);
        for(int t=0;t<2;t++){
            uint32_t initial[64];
            for(int i=0;i<64;i++)initial[i]=(t?((i*55+27)%64):i)+271;
            [r replaceRegion:MTLRegionMake2D(0,0,64,1) mipmapLevel:0 withBytes:initial bytesPerRow:sizeof(initial)];
''')
        pos='            [encoder setTexture:image atIndex:0];'
        assert code.count(pos)==1
        code=code.replace(pos,pos+'\n            [encoder setTexture:r atIndex:1];')
        pos='            fwrite(output.contents,1,output.length,stdout);'
        assert code.count(pos)==1
        code=code.replace(pos,'''            // Check destination guard before using this slice for independent readback.
            uint32_t *snapshot=(uint32_t *)output.contents+128;
            for(int j=0;j<64;j++)assert(snapshot[j]==0xcccccccc);
            [r getBytes:snapshot bytesPerRow:256 fromRegion:MTLRegionMake2D(0,0,64,1) mipmapLevel:0];
'''+pos)
        exe=atomic_host(way);src=exe.with_suffix('.m')
        if task=='run' and not exe.exists():
            src.write_text(code)
            sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
        assert code==src.read_text()
        records.append([way,sha(src),sha(exe)])
    save(results/'atomic-host.csv','way source exe',records,task)
def kernel(way,op,other):
    text,ref=mixed('direct',way,'sample-read')
    text=text.replace('device float *out','texture2d<uint,access::read_write> r [[texture(1)]],device float *out')
    choice={'write':'r.write(v,p);','read':'out[i]=float(r.read(p).x);',
            'store':'r.atomic_store(v,p);','load':'out[i]=float(r.atomic_load(p).x);',
            'none':''}
    stmt=choice.get(op,'out[i]=float(r.atomic_fetch_'+op+'(p,v).x);')
    text=text.replace('out[i]=im.read(uint2((i+17u)&63u,0u)).x;',
                      'uint2 p=uint2(i,0u); uint4 v=uint4(1024u+i);\n    '+stmt)
    if other=='gather':
        text=text.replace('im.sample(','im.gather(').replace(',level(0.0f)','')
    expected=bytearray(ref)
    for t in range(2):
        for i in range(64):
            old=((i*55+27)%64 if t else i)+271
            new=i+1024
            result={'write':new,'store':new,'add':old+new,'or':old|new,'max':max(old,new),'min':min(old,new)}.get(op,old)
            off=t*3072+i*4
            expected[off:off+4]=b'\xcc'*4 if op in ('none','write','store') else struct.pack('<f',old)
            struct.pack_into('<I',expected,off+512,result)
    return text,bytes(expected)
def variants(task):
    data=[]
    for other in ['sample','gather']:
        for way in ['slot','heap','lane']:
            for op in ['none','read','write','or','add','min','max','load','store']:
                code,expected=kernel(way,op,other)
                name=f'integer-{way}-{other}-{op}'
                r=datarow(task,name,code,expected,atomic_host(way))
                data.append([way,other,op,*r])
                print(name,r[9],r[10][:91],flush=True)
    save(results/'atomic.csv','way other op '+heading,data,task)
    print(Counter((r[0],r[12]) for r in data))
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for action in steps:{'build':build,'test':variants}[action](task)
