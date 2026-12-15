"""Late check in an isolated copy of the full-grid and trace hosts."""
from mix_compile import *
def driver(trace):
    text=ft.replay() if trace else (pg.space/'grid.mm').read_text()
    if trace:
        assert text==(fd.fa/'typed_probe.mm').read_text()
        text=replace(text,'nbytes=32*1024*16','nbytes=2*32*1024*16')
    text=replace(text,'typed/stamped.hpp' if trace else 'model/wide.hpp','stamped.hpp')
    text=replace(text,'#include "../../replay/src/archive.h"','#include "archive.h"')
    text=replace(text,'using namespace Fixture;',r'''using namespace Fixture;
extern "C" bool study_view_admit(const int32_t*,size_t,const uint32_t*,size_t,const uint32_t*,size_t);''')
    text=replace(text,'    NSString *dest=@(argv[1]);',r'''    NSString *dest=@(argv[1]);
    std::vector<std::array<int32_t,6>> keys;
    for(int arg=6;arg<argc;arg++){
        std::array<int32_t,6> key={};
        if((arg-6)%5){
            NSData *raw=[NSData dataWithContentsOfFile:[@(argv[arg]) stringByAppendingString:@".gate"]];
            assert(raw && raw.length==sizeof(key));memcpy(key.data(),raw.bytes,sizeof(key));
        }
        keys.push_back(key);
    }''')
    text=replace(text,'    uint64_t root[6]',r'''    id<MTLBuffer> viewWords=nil;
    id<MTLTexture> auxView=nil;
    uint64_t root[6]''')
    text=replace(text,'if(idx==999)root[4]=b.gpuAddress;','if(idx==999){root[4]=b.gpuAddress;viewWords=b;}')
    text=replace(text,'h[21]={bits.gpuAddress','auxView=view;h[21]={bits.gpuAddress')
    for slot,channels in [(21,'RGBA'),(273,'R')]:
        before='MTLPixelFormat'+channels+'32Uint'
        after='MTLPixelFormat'+channels+'32Float'
        text=replace(text,before,f'((in.buf.at(999)[{slot}]>>31)?{before}:{after})')
    return replace(text,'        [e setComputePipelineState:states[i]];',(src/'view_encode.inc').read_text().rstrip())
def host(task,h):
    build_cpu('audit')
    private=fd.family.index(h)%2
    rust=src/'view_live.rs';archive=mix/'libkeys.a'
    if task=='run' and not archive.exists():
        sp.run(['rustc','--edition','2024','-O','-C','panic=abort','--crate-type=staticlib',rust,'-o',archive],check=True)
    assert sha(src/'view_key.rs')==sha(tree/pb.relative/'bitcode/view_key.rs')
    data=[]
    for trace,label in enumerate(['plain','trace']):
        p=mix/(label+'.mm');exe=mix/(label+str(private))
        files(task,{p:driver(trace)})
        if task=='run' and not exe.exists():
            sp.run(['xcrun','clang++','-std=c++17','-fobjc-arc','-O2',f'-DSTUDY_PRIVATE={private}',
                    '-I',root/'replay/src',p,archive,'-framework','Metal','-framework','Foundation',
                    '-framework','Security','-liconv','-o',exe],check=True)
        data.append([trace,private,sha(rust),sha(src/'view_key.rs'),sha(archive),sha(p),sha(exe),sha(mix/'stamped.hpp')])
    write(rawmix/f'host-{private}.csv','trace private rust definition archive source exe inputs',data,task)
    print('guarded host',private,flush=True)
def arguments(h,kinds):
    def setup(dest,names):
        assert names==kinds
        for i,name in enumerate(names):
            if i%5:
                (dest/(name+'.metallib.gate')).write_bytes(gate(h,i%5-1))
    return setup
def gate(h,b):return b''.join(struct.pack('<3i',*item)for item in contract(h,b))
def execute(task,h,label,live):
    trace=label=='trace'
    assert label in ('plain','trace')
    _,env=valid(h)
    env=dict(env,MIX_BITS=str(live))
    private=fd.family.index(h)%2
    tag=f'mix-{h[:4]}-{line(live)}-{label}'
    kinds=[stage+'-'+('base' if b==-1 else line(b))for stage in compilers for b in range(-1,4)]
    pipeline=diagnostic if trace else member
    def path(h,k):
        i=kinds.index(k)
        return pipeline(h,compilers[i//5],i%5-1)
    submit=bind(fd.invoke,fa=mix,fr=rawmix,prepare=arguments(h,kinds))
    checked=bind(fd.provenance,fa=mix,fr=rawmix)
    exe=mix/(label+str(private))
    layout=fm/(h+'.slots')
    if task=='run' and not (rawmix/tag).exists():
        submit(tag,h,'short',kinds,exe,layout,1024,1,1,private,stagefn=path,env_add=env)
    folder,rec,meta,*_=checked(tag)
    assert meta['kinds']==kinds and meta['hash']==h and meta['trials']==meta['sets']==1 and meta['groups']==1024
    assert meta['private']==private and meta['layout']==sha(layout) and meta['exe']==sha(exe)
    baseline=pg.identity(h,'short',1,private)
    prior=fd.fa/baseline
    inputs=json.loads((fd.fr/baseline/'meta.json').read_text())
    assert meta['env']==dict(inputs['env'],**env)
    content=struct.unpack('<1024I',(folder/'msc.list').read_bytes())
    assert content==tuple((0x3f800000|j%32|((j//32)<<8))for j in range(1024))
    expected_cpu=mix/(h+'-'+line(live)+'.bin')
    assert len(expected_cpu.read_bytes())==1048576
    base=inputs['kinds'].index('msc')
    message=(rec/'run.log').read_text()
    picks=re.findall(r'^view selected (\d+) (\d+) (\d+) (\d+) (\d+)$',message,re.M)
    assert len(picks)==20
    ordered=rows(rec/'times.csv')
    checks=[]
    for event,row in zip(picks,ordered,strict=True):
        trial,i,index,list_key,extra_key=map(int,event)
        assert trial==int(row['trial']) and i==int(row['index'])
        assert list_key==live&1 and extra_key==live>>1
        requested=i%5-1
        selected=i if requested==live else i//5*5
        assert selected==index
        if not trial:continue
        name=kinds[i]
        lib=folder/(name+'.metallib')
        q=path(h,name)
        assert sha(lib)==sha(q)
        if requested!=-1:assert (folder/(name+'.metallib.gate')).read_bytes()==gate(h,requested)
        d,r=pg.sections(lib),pg.sections(q)
        assert all(d[k]==r[k] for k in ('main','prefix','relocs','__GPU_METADATA'))
        surfaces=[sha(folder/f'gpu-{i}-{slot}.bin')for slot in range(281,291)]
        expected=[sha(prior/f'gpu-{base}-{slot}.bin')for slot in range(281,291)]
        differences=[281+i for i,(x,y) in enumerate(zip(surfaces,expected,strict=True))if x!=y]
        assert not differences,(tag,name,differences)
        digest=''
        if trace:
            actual=folder/(name+'.records')
            digest=sha(actual)
            if digest!=sha(expected_cpu):
                cpu=list(struct.iter_unpack('<4I',expected_cpu.read_bytes()))
                gpu=list(struct.iter_unpack('<4I',actual.read_bytes()))
                diff=[(i,a,b)for i,(a,b)in enumerate(zip(cpu,gpu,strict=True))if a!=b]
                raise ValueError((tag,name,len(diff),diff[:3]))
        checks.append([h,label,live,i,name,index,kinds[index],sha(lib),sha(path(h,kinds[index])),digest,*surfaces])
    assert sorted(q[3]for q in checks)==list(range(10))
    print(tag,'admitted',sum(q[5]%5!=0 for q in checks),'miss',sum(q[3]!=q[5]for q in checks),
          'equal surfaces',10*len(checks),'trace',trace,flush=True)
    write(rec/'verification.csv',format_fields,checks,task)
    return checks
format_fields='hash mode live request name selected executed requested_lib executed_lib trace '+' '.join(f's{n}'for n in range(281,291))
def panel(task,h,action):
    host('audit',h)
    emission('audit',h)
    diagnostics('audit',h)
    capture_all('audit',h)
    if action=='pilot':execute(task,h,'trace',0);return
    assert action in ('plain','trace')
    data=[]
    for live in range(4):data+=execute(task,h,action,live)
    assert len(data)==40
    write(rawmix/(h+'-'+action+'-verify.csv'),format_fields,data,task)
if __name__=='__main__':
    task,action,*ids=sys.argv[1:]
    assert task in ('run','audit')
    if task=='run' and action!='build':held=combo.lock()
    for h in subset(ids):
        if action=='build':host(task,h)
        else:panel(task,h,action)
