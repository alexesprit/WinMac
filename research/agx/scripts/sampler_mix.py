"""Keep both a runtime-provided sampler and a read or constant sampler live."""
from sampler_versions import *
def mixed_host(layout,way,lib=False):
    return samples/('mixed-'+('flat' if layout=='direct' else 'table')+'-'+('slot' if way=='slot' else 'indirect')+('-lib' if lib else ''))
def host_setup(task):
    rows0=[]
    for layout in ['direct','constant']:
        for way in ['slot','heap']:
            text=(tool if layout=='direct' else indirect).with_suffix('.m').read_text()
            pos='        for(int t=0;t<2;t++){'
            assert text.count(pos)==1
            create='''        MTLSamplerDescriptor *sd=[MTLSamplerDescriptor new];
        sd.normalizedCoordinates=YES;
        sd.sAddressMode=sd.tAddressMode=sd.rAddressMode=MTLSamplerAddressModeRepeat;
        sd.minFilter=sd.magFilter=MTLSamplerMinMagFilterNearest;
        sd.supportArgumentBuffers=YES;
        id<MTLSamplerState> sm=[device newSamplerStateWithDescriptor:sd];
        check(sm!=nil,@"sampler",nil);
'''
            bind='            [encoder setSamplerState:sm atIndex:0];'
            if way!='slot':
                create+='''        id<MTLBuffer> samplerHeap=[device newBufferWithLength:4*24 options:MTLResourceStorageModeShared];
        uint64_t *ids=samplerHeap.contents;
        for(int k=0;k<4;k++){
            ids[k*3]=sm.gpuResourceID._impl;ids[k*3+1]=0;ids[k*3+2]=0;
        }
'''
                bind='            [encoder setBuffer:samplerHeap offset:0 atIndex:4];'
            text=text.replace(pos,create+pos)
            pos='            [encoder setBuffer:output offset:0 atIndex:1];'
            text=text.replace(pos,bind+'\n'+pos)
            for lib in (False,True):
                machine=mixed_host(layout,way,lib)
                src=machine.with_suffix('.m')
                if lib:text=FunctionType(air.host_src.__code__,dict(vars(air),multi=mixed_host(layout,way)))()
                if task=='run' and not machine.exists():
                    src.write_text(text)
                    sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',src,'-o',machine],check=True)
                assert src.read_text()==text
                rows0.append([machine.name,sha(src),sha(machine)])
    save(results/'mixed-host.csv','key source exe',rows0,task)
def mixed(layout,way,method):
    code,ref=body(layout,method)
    code=code.replace('texture2d<float,access::read>','texture2d<float,access::sample>')
    im=dict(direct='im',constant='t.resources[2].image',**{'const-index':'t.resources[(i&3u)].image'})[layout]
    if way=='slot':
        param='sampler other [[sampler(0)]]';address='other'
    else:
        pre='struct Sam {sampler sm; ulong data[2];}; struct STable {Sam v[4];};\n'
        code=code.replace('kernel void test',pre+'kernel void test')
        param='constant STable &state [[buffer(4)]]'
        address='state.v['+('1' if way=='heap' else '(i&3u)')+'].sm'
    code=code.replace('device float *out',param+',device float *out')
    assert code.endswith('}\n')
    code=code[:-2]+f'    out[i+64]={im}.sample({address},float2((float(i)-22.25f)/64.f,0.5f),level(0.0f)).x;\n'+'}\n'
    tag='rn' if method=='sample-read' else 'e'+method[-1] if method.startswith('pixel') else method
    return code,exact([tag,'rn'],[17,-23])
def selections():
    for layout in ['direct','constant','const-index']:
        for way in ['slot','heap','lane']:
            for method in ['sample-read','en','rl','pixel-n']:
                yield layout,way,method
def pilot(task):
    data=[]
    for layout,way,method in selections():
        code,ref=mixed(layout,way,method)
        key=f'mix-{layout}-{way}-{method}'
        r=datarow(task,key,code,ref,mixed_host(layout,way))
        data.append([layout,way,method,*r])
        print(key,r[7],r[8],r[9],r[10][:104],flush=True)
    save(results/'mixed.csv','layout sampler method '+heading,data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'host':host_setup,'pilot':pilot}[step](task)
