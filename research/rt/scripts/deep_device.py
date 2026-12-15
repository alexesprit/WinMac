"""Admit only fully checked deep fixtures, then compare strict archive paths."""
from deep_admit import *
from resolve_device import paths,check_layout
from resolve_observe import ob
import shutil,statistics

def build(timer=False):
    s=((ob/'timer.mm') if timer else (dest/'device.mm')).read_text()
    s=s.replace('resolve_inputs.hpp','deep_inputs.hpp').replace('observed.hpp','deep_inputs.hpp')
    s=s.replace('im.kind==7?im.d:1','(im.kind==7||im.kind==5)?im.d:1')
    s=s.replace('td.textureType=im.kind==7?', 'td.textureType=im.kind==5?MTLTextureTypeCube:im.kind==7?')
    s=s.replace('else td.depth=im.d;','else if(im.kind!=5)td.depth=im.d;')
    s=s.replace('bool depth=slot==36','bool depth=slot==109')
    s=s.replace('    for(auto &[idx,words]:in.buf)', '''    check(in.buf.at(302)==in.views.at(302),@"typed and raw views");
    in.buf.at(999).resize(1u<<21);
    for(auto &[idx,words]:in.buf)''')
    s=s.replace('    for(auto &[idx,words]:in.views){','''    in.views[292].resize(32768,0xa3a3a3a3);
    id<MTLBuffer> guard=nil;id<MTLTexture> dormant=nil;
    for(auto &[idx,words]:in.views){''')
    s=s.replace('usage:MTLTextureUsageShaderRead];','usage:MTLTextureUsageShaderRead|(idx==292?MTLTextureUsageShaderWrite:0)];')
    s=s.replace('        h[idx]={cb.gpuAddress','''        if(idx==292){guard=cb;dormant=view;}
        h[idx]={cb.gpuAddress''')
    s=s.replace('    auto heap=[dev newBufferWithBytes:h length:sizeof h options:0];check(heap!=nil,@"heap");','''    auto makeHeap=[&](){
        auto t=[dev newBufferWithLength:sizeof(Entry)*(1u<<21) options:0];
        check(t!=nil,@"heap");memcpy(t.contents,h,sizeof(h));return t;
    };
    auto heap=makeHeap();''')
    s=s.replace('        [heaps addObject:[dev newBufferWithBytes:h length:sizeof(h) options:0]];','        if(j<repeat)[heaps addObject:makeHeap()];')
    s=s.replace('        for(id<MTLResource> b in keep)[e useResource:b usage:MTLResourceUsageRead];','''        for(id<MTLResource> b in keep)[e useResource:b usage:(b==guard||b==dormant)?(MTLResourceUsageRead|MTLResourceUsageWrite):MTLResourceUsageRead];''')
    s=s.replace('#endif\n}}','''#endif
    check(guard && !memcmp(guard.contents,in.views.at(292).data(),guard.length),@"unexpected typed stores");
    fprintf(stderr,"verified untouched typed UAV\\n");
}}''')
    assert 'makeHeap()' in s and 'verified untouched' in s
    name='timer' if timer else 'device'
    mm=deep/(name+'.mm');mm.write_text(s)
    sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-I',rt,'-I',dest,'-framework','Foundation','-framework','Metal',*(['-DWHOLE_COUNTERS'] if timer else []),mm,'-o',deep/name],check=True)

def choices():
    z=dict(paths)
    for s in ('msc','direct'):
        for k in ['first','ndelay','nloads','nrename']:
            z[s+'-'+k]=ob/(s+'-'+k+'.metallib')
    return z

def invoke(name,case,n,keys,reps=1,timer=False):
    check_layout()
    t=tag(case,n)
    assert cfg(t)==recipe(case) and compare(t,n)
    assert 1<=n<=256 and len(keys)==len(set(keys))
    assert not timer or n==256 and len(keys)<=5 and (1+reps)*len(keys)<=48
    d=raw/name;d.mkdir()
    inputpath=raw/t/'input.cfg'
    exe=deep/('timer' if timer else 'device')
    args=[exe,d,deep/(focus+'.slots'),'2',str(n),str(reps)]
    inputs=[exe,args[2],inputpath,rt/'deep_inputs.hpp',raw/t/'ref-294.bin']
    sources=choices()
    for k in keys:
        f=d/(k+'.metallib')
        shutil.copyfile(sources[k],f);args.append(f);inputs.append(f)
    info=dict(args=list(map(str,args)),inputs={str(f):sha(f) for f in inputs},keys=keys,cpu=t,n=n,reps=reps,timer=timer)
    (d/'run.json').write_text(json.dumps(info,indent=1))
    with (d/'device.csv').open('w') as log,(d/'device.log').open('w') as err:
        sp.run(args,stdout=log,stderr=err,env=dict(os.environ,DEEP_CFG=str(inputpath)),check=True,timeout=90)
    with (d/'extract.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*[str(f)+'.archive' for f in args[6:]]],stdout=log,stderr=log,check=True,timeout=60)
    return inspect_run(name)

def inspect_run(name,strict=True):
    d=raw/name;info=json.loads((d/'run.json').read_text())
    for path,h in info['inputs'].items():assert sha(Path(path))==h,path
    t=info['cpu'];n=info['n']
    expected=(raw/t/'ref-294.bin').read_bytes()
    keys=info['keys'];logs=(d/'device.log').read_text()
    assert 'verified untouched typed UAV' in logs
    samples=list(csv.DictReader((d/'device.csv').open()))
    assert len(samples)==(info['reps']+1)*len(keys)
    overlaps=0
    for j,z in enumerate(samples):
        r,c=divmod(j,len(keys))
        assert (int(z['trial']),int(z['position']),int(z['index']))==(r,c,(r+c)%len(keys))
        if not info['timer']:continue
        assert 'copies 8' in logs and float(z['us'])>0 and 0<int(z['begin'])<int(z['end'])
        if j and int(z['begin'])<int(samples[j-1]['end']):overlaps+=1
    rows=[]
    for i,k in enumerate(keys):
        archive=d/(k+'.metallib.archive.bin')
        if k in paths:assert sha(archive)==sha(Path(str(paths[k])+'.archive.bin'))
        actual=(d/f'gpu-{i}-294.bin').read_bytes()
        assert len(actual)==len(expected)==8192*16
        pixels=list(struct.iter_unpack('<4f',actual))
        assert all(math.isfinite(u) for x in pixels for u in x)
        error=sum(actual[j:j+16]!=expected[j:j+16] for j in range(0,len(actual),16))
        values=[float(z['us']) for z in samples if int(z['index'])==i]
        row=[name,k,n,error,len(set(pixels)),str(pixels[0]),sha(d/f'gpu-{i}-294.bin'),archive.stat().st_size,sha(archive),overlaps]
        if info['timer']:row.extend([len(values),min(values),statistics.median(values),max(values)])
        print(*row[:6],row[7],row[9:],flush=True)
        rows.append(row)
    with (d/'summary.csv').open('w') as f:
        w=csv.writer(f);w.writerow('label key groups errors unique first output size native overlaps samples min median max'.split());w.writerows(rows)
    if strict:assert not any(x[3] for x in rows) and not overlaps
    return rows

if __name__=='__main__':
    if sys.argv[1]=='build':build();build(True)
    if sys.argv[1]=='run':invoke(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5:] or list(paths))
    if sys.argv[1] in ('audit','inspect'):
        for name in sys.argv[2:]:inspect_run(name,sys.argv[1]=='audit')
