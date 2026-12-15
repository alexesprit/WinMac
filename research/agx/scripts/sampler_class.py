"""Which access and binding forms require constant sampler text relocations?"""
from sampler_probe import *
import bank_air as air,re
indirect=samples/'via'
layouts=('direct','constant','device','const-index','device-index')
methods=('read','sample-read','en','el','rn','rl','pixel-n','pixel-l')
def build_indirect(task):
    s=tool.with_suffix('.m').read_text()
    before='        for(int t=0;t<2;t++){'
    s=s.replace(before,'''        check(device.argumentBuffersSupport==MTLArgumentBuffersTier2,@"tier",nil);
        id<MTLBuffer> heap=[device newBufferWithLength:4*24 options:MTLResourceStorageModeShared];
        uint64_t *words=heap.contents;
        for(int k=0;k<4;k++){
            words[k*3]=0;words[k*3+1]=image.gpuResourceID._impl;words[k*3+2]=0;
        }
'''+before)
    s=s.replace('            [encoder setTexture:image atIndex:0];','''            [encoder setBuffer:heap offset:0 atIndex:3];
            [encoder useResource:image usage:MTLResourceUsageRead];''')
    p=indirect.with_suffix('.m')
    if task=='run' and not indirect.exists():
        p.write_text(s)
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',p,'-o',indirect],check=True)
    assert p.read_text()==s
    save(results/'via.csv','source executable',[[sha(p),sha(indirect)]],task)
def body(layout,method):
    text=['#include <metal_stdlib>','using namespace metal;']
    access='read' if method=='read' else 'sample'
    tex='texture2d<float,access::'+access+'>'
    if layout=='direct':
        param=tex+' im [[texture(0)]]';im='im'
    else:
        text+=['struct Entry {ulong unused; '+tex+' image; ulong end;};','struct Table {Entry resources[4];};']
        addr='device const' if layout.startswith('device') else 'constant'
        param=addr+' Table &t [[buffer(3)]]'
        index='(i&3u)' if layout.endswith('index') else '2'
        im=f't.resources[{index}].image'
    text+=['kernel void test('+param+',device float *out [[buffer(1)]],uint i [[thread_position_in_grid]]) {']
    if method in ('read','sample-read'):
        text+=['    out[i]='+im+'.read(uint2((i+17u)&63u,0u)).x;']
        tags=['rn'];offsets=[17]
    else:
        pixel=method.startswith('pixel-')
        tag='e'+method[-1] if pixel else method
        s=sampler(tag)
        if pixel:s=s.replace('normalized','pixel')
        text+=['    constexpr sampler sm('+s+');']
        factor='' if pixel else '/64.0f'
        text+=['    out[i]='+im+'.sample(sm,float2((float(i)+17.75f)'+factor+',0.5f),level(0.0f)).x;']
        tags=[tag];offsets=[17]
    return '\n'.join(text+['}','']),exact(tags,offsets)
def datarow(task,key,code,ref,exe):
    q=samples/(key+'.metal');p=q.with_suffix('.archive')
    if task=='run' and not q.exists():q.write_text(code)
    assert q.read_text()==code
    for mode in ('write','load'):
        label=key+'-'+mode
        status,out,log=execute(task,label,[q,'test','0',p,mode],results,exe)
        assert not status,log[:510]
        check(out,ref,label)
    if task=='run' and not p.with_suffix('.obj').exists():extract(p)
    z=pp.info(p.with_suffix('.obj'))
    b=p.read_bytes();assert b.count(z['obj'])==1
    _,_,i,n,_=struct.unpack_from('>5I',b,8)
    bc=air.unwrap(b[i:i+n]);ll=q.with_suffix('.ll')
    if task=='run' and not ll.exists():ll.write_text(air.render(bc))
    t=ll.read_text()
    words=[f'{int(x):016x}' for x in re.findall(r'^@__air_sampler_state\S* = .*?\[i64 (\d+),',t,re.M)]
    record=[(pos-len(z['prefix']),bits,symbol.decode(),z['__TEXT'][pos:pos+12].hex()) for pos,bits,symbol in z['relocs']]
    return [key,sha(q),sha(p),digest(ref),digest(bc),sha(ll),json.dumps(words),len(z['prefix']),len(z['main']),len(record),
            json.dumps(record),*[digest(z[k]) for k in ['main','prefix','__GPU_METADATA','__GPU_LD_MD','obj']]]
heading='key source archive output bc ir state pre bytes count records main prefix md ld obj'
def main(task):
    data=[]
    for layout in layouts:
        for method in methods:
            code,ref=body(layout,method)
            tag='test-'+layout+'-'+method
            x=datarow(task,tag,code,ref,tool if layout=='direct' else indirect)
            data.append([layout,method,*x])
            print(layout,method,*x[6:10],x[11][:6],x[10][:92],flush=True)
    save(results/'class.csv','layout method '+heading,data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    setup('audit');build_indirect(task)
    if 'test' in sys.argv[2:]:main(task)
