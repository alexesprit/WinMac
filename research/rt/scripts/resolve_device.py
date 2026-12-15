"""Adapt the checked whole Gather archive harness to the 9a6e CPU fixture."""
from resolve_build import *
import shutil
paths={'msc':file(focus,'.metallib'),
       'early':root/'air/artifacts/rtcv'/(focus+'-early.metallib'),
       'direct':direct/(focus+'-rt.metallib')}
def host():
    src=(rt/'whole_device.mm').read_text()
    src=src.replace('whole_data.hpp','resolve_inputs.hpp').replace('Gather fixture','Resolve fixture')
    src=src.replace('MTLSizeMake(8,4,1)','MTLSizeMake(32,1,1)').replace('groups<=1024','groups<=256')
    src=src.replace('if(j==7)','if(j==1)').replace('    Entry h[320]={},s[8]={};','    Entry h[320]={},s[8]={},dynamic[128]={};')
    src=src.replace('    id<MTLBuffer> stat=', '    for(auto &sampler:dynamic)sampler=s[0];\n    id<MTLBuffer> stat=')
    src=src.replace('setBytes:s length:sizeof(s)','setBytes:dynamic length:sizeof(dynamic)')
    i=src.index('    auto cb=[dev newBufferWithBytes:in.classes')
    j=src.index('    auto heap=',i)
    src=src[:i]+'''    for(auto &[idx,words]:in.views){
        auto cb=[dev newBufferWithBytes:words.data() length:words.size()*4 options:0];
        auto td=[MTLTextureDescriptor textureBufferDescriptorWithPixelFormat:MTLPixelFormatR32Uint width:words.size() resourceOptions:0 usage:MTLTextureUsageShaderRead];
        auto view=[cb newTextureWithDescriptor:td offset:0 bytesPerRow:cb.length];
        check(view!=nil,@"typed view");[keep addObject:cb];[keep addObject:view];
        h[idx]={cb.gpuAddress,view.gpuResourceID._impl,cb.length};
    }
'''+src[j:]
    mm=dest/'device.mm';mm.write_text(src)
    sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-I',rt,'-I',dest,'-framework','Foundation','-framework','Metal',mm,'-o',dest/'device'],check=True)
def check_layout():
    p=Resolve(focus);initial=p.slots();base[6:]=[0,4];updated=p.slots()
    for k,v in updated.items():
        if p.at[k]=='b0':
            assert initial[k]==v
            m,i,kind,ty,expr=v
            if m=='sampler':assert 0<=i<128
            if m=='heap':assert 0<=i<320
    assert paths['msc'].is_file() and sha(paths['msc'])==rows[focus]['libhash']
def reference(n,mode=0):
    if mode:
        data=[struct.pack('<4f',2,3,4,5)]*8192
        for i in range(32*n):
            if mode in [1,4] and i>=8179:continue
            if mode in [2,4] and i%5<2:continue
            j=(i*73+11)%8192
            if mode in [3,4] and j%128%3==0:continue
            data[j]=struct.pack('<4f',0,0,0,1)
        return b''.join(data)
    return struct.pack('<4f',0,0,0,1)*(32*n)+struct.pack('<4f',2,3,4,5)*(8192-32*n)
def run(tag,n=1,reps=1,mode=0):
    check_layout()
    assert 0<=mode<=4 and 1<=n<=256 and 1<=reps<=32
    x=out/tag;y=dest/tag
    assert not x.exists() and not y.exists()
    z=cpu(tag,mode,n,0,True);assert z.returncode==0 and 'bad=0 nonuniform=0' in z.stderr
    assert (y/'ref-294.bin').read_bytes()==reference(n,mode)
    x.mkdir()
    args=[dest/'device',x,dest/(focus+'.slots'),str(mode),str(n),str(reps)]
    for k,v in paths.items():
        new=y/(k+'.metallib')
        shutil.copyfile(v,new);args.append(new)
    info=dict(args=list(map(str,args)),count=n,reps=reps,mode=mode,inputs=sha(rt/'resolve_inputs.hpp'),libs={k:sha(f) for k,f in paths.items()})
    (x/'run.json').write_text(json.dumps(info))
    with (x/'device.csv').open('w') as log,(x/'device.log').open('w') as err:
        sp.run(args,stdout=log,stderr=err,check=True,timeout=90)
    with (x/'extract.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*[str(f)+'.archive' for f in args[6:]]],check=True,stdout=log,stderr=log)
    audit(tag)
def audit(tag):
    x=out/tag;y=dest/tag
    info=json.loads((x/'run.json').read_text())
    n=info['count'];expected=reference(n,info.get("mode",0))
    assert expected==(y/'ref-294.bin').read_bytes()
    for i,(k,v) in enumerate(paths.items()):
        lib=y/(k+'.metallib')
        assert info['libs'][k]==sha(lib)==sha(v)
        archived=Path(str(lib)+'.archive.bin')
        same=archived.read_bytes()==Path(str(v)+'.archive.bin').read_bytes()
        actual=(x/f'gpu-{i}-294.bin').read_bytes()
        assert len(actual)==len(expected)
        err=sum(actual[j:j+16]!=expected[j:j+16] for j in range(0,len(expected),16))
        print(tag,k,n,'archived',same,'pixel errors',err,'first',actual[:16].hex())
        assert err==0 and same
    assert len(list(csv.DictReader((x/'device.csv').open())))==len(paths)*(info['reps']+1)
if __name__=='__main__':
    if sys.argv[1]=='build':host();check_layout()
    if sys.argv[1]=='run':run(sys.argv[2],*map(int,sys.argv[3:]))
    if sys.argv[1]=='audit':
        for tag in sys.argv[2:]:audit(tag)
