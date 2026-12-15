"""Six-path check of a complete synthetic GFX10 width-query kernel."""
from water_synth import *
from water_build import subst
from statistics import median
import resolve_observe as ir
types=('stock','post','width','stock-direct','width-direct','metal')
widths=[32,33,64,65,255,256,257,512,511,513,1023,1024,1025,2048,4095,4096,4097,8191,8192,8193,16383,16384,96,125,431,678,2709,9999,12433,5345,12567,10000]
def post():
    for n in counts:
        p=b/f'd{n}-stock'
        text=(b/f'd{n}-stock-typed.original.ll').read_text()
        text,edits=re.subn(r'call i32 @air\.simd_broadcast_first\.u\.i32\(i32 (%\d+|0)\)',r'or i32 \1, 0',text)
        assert edits==1
        blob,repacked=ir.optimize(p.with_suffix('.metallib').read_bytes(),'verify',text)
        (b/f'd{n}-post.ll').write_text(repacked)
        (b/f'd{n}-post.metallib').write_bytes(blob)
def metal():
    for n in counts:
        sp.run(['metal','-fmodules-cache-path='+str(b/'modules'),'-std=metal3.2','-mmacosx-version-min=15.0',
                '-DIMAGES='+str(n),rt/'water.metal','-o',b/f'd{n}-metal.metallib'],check=True)
def host(large=False):
    src=(root/'msc/artifacts/inner/run.m').read_text()
    i=src.index('static unsigned pixel(');j=src.index('int main(')
    src=src[:i]+'static const unsigned widths[32]={'+','.join(map(str,widths))+'};\n'+src[j:]
    src=subst(src,'width:8 height:8','width:32 height:1')
    i=src.index('        id<MTLTexture> t=');j=src.index('        heap[i].object',i)
    src=src[:i]+'''        td.width=widths[i];
        id<MTLTexture> t=[gpu newTextureWithDescriptor:td];check(t!=nil,@"texture");
        uint32_t *texels=calloc(td.width,4);
        for(unsigned x=0;x<td.width;x++)texels[x]=0x3f000000u|((i^x%32)<<16);
        [t replaceRegion:MTLRegionMake2D(0,0,td.width,1) mipmapLevel:0 withBytes:texels bytesPerRow:td.width*4];
        free(texels);
'''+src[j:]
    i=src.index('            unsigned tex=');j=src.index('        save([NSString',i)
    src=src[:i]+'''            unsigned tex=lane%images;
            want[i]=(0x3f000000u|((tex^lane)<<16))|(widths[tex]-1);
        }
'''+src[j:]
    src=src.replace(',samplerCount=atoi(getenv("SAMPLERS"))','')
    exe='large' if large else 'synth'
    if large:src=subst(src,'32:65536','32:1048576')
    p=b/(exe+'.m');p.write_text(src)
    sp.run(['xcrun','clang','-O2','-fobjc-arc','-Wall','-framework','Foundation','-framework','Metal','-I',root/'msc/src',p,'-o',b/exe],check=True)
def invoke(tag,n,paths,small=False):
    d=l/tag
    if not d.exists():d.mkdir()
    label=f'd{n}'
    libs=[d/f'{label}-{v}.metallib' for v in paths]
    for dst in libs:shutil.copyfile(b/dst.name,dst)
    args=[b/('large' if tag.startswith('large-') else 'synth'),*libs]
    env=dict(os.environ,DEST=str(d),FIXTURE=label,IMAGES=str(n))
    if small:env.update(SINGLE='1',SHORT='1')
    else:
        for k in ['SINGLE','SHORT']:env.pop(k,None)
    info=dict(paths=paths,inputs={str(p):sha(p) for p in args},small=small)
    (d/f'{label}.json').write_text(json.dumps(info,indent=1))
    with (d/f'{label}.csv').open('w') as log,(d/f'{label}.log').open('w') as err:
        sp.run(args,env=env,stdout=log,stderr=err,check=True)
    with (d/f'{label}.extract.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*[str(p)+'.archive' for p in libs]],stdout=f,stderr=f,check=True)
def audit(tag,n,paths,small=False):
    d=l/tag
    label=f'd{n}';meta=json.loads((d/f'{label}.json').read_text())
    assert meta['paths']==list(paths) and meta['small']==small and all(sha(Path(p))==v for p,v in meta['inputs'].items())
    size=32 if small else (1048576 if tag.startswith('large-') else 65536)
    expect=b''.join(struct.pack('<I',0x3f000000|(((i%n)^(i%32))<<16)|(widths[i%n]-1)) for i in range(32))*(size//32)
    assert expect==(d/f'{label}.expected').read_bytes()
    data=list(csv.DictReader((d/f'{label}.csv').open()))
    reps=3 if small else 16
    assert len(data)==len(paths)*reps
    for i,z in enumerate(data):
        trial,k=divmod(i,len(paths))
        assert z['case']==label and int(z['trial'])==trial and z['name']==label+'-'+paths[(trial+k)%len(paths)]
        assert z['errors']==z['guards']=='0' and int(z['active'])==size
    results=[]
    for k in paths:
        name=f'{label}-{k}'
        g=(d/f'{label}.{name}.out').read_bytes()
        assert g==expect+b'\xcc'*256
        lib=d/(name+'.metallib');main=d/(name+'.metallib.archive.bin')
        assert sha(lib)==sha(b/lib.name)
        samples=[float(z['us']) for z in data if z['name']==name]
        results.append([tag,n,k,size,reps,round(median(samples),4),min(samples),max(samples),main.stat().st_size,sha(main)])
    print(tag,n,*[r[2]+'='+str(r[5]) for r in results],flush=True)
    return results
def run(way,small,stem="synth"):
    rows=[]
    for tag,paths in ([('synth-pilot',types)] if small else [(stem+'-a',types),(stem+'-b',types[::-1])]):
        for n in ([32] if small else counts):
            if way=='run' and not (l/tag/f'd{n}.json').exists():invoke(tag,n,paths,small)
            rows.extend(audit(tag,n,paths,small))
    if not small:
        with (l/(stem+'.csv')).open('w') as f:
            w=csv.writer(f);w.writerow('panel choices path lanes trials median min max bytes native'.split());w.writerows(rows)
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='larger':host(True)
        if op in ('big','review'):run('run' if op=='big' else 'audit',False,'large')
        if op in ['post','metal','host']:globals()[op]()
        if op in ['run','audit','pilot','check']:run('run' if op in ('run','pilot') else 'audit',op in ('pilot','check'))
