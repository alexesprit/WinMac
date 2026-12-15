"""Strict PSO and independent CPU comparisons for the typed Resolve outputs."""
from typed_cases import *
from resolve_device import paths,check_layout
import statistics
panel=root/'rt/artifacts/mask-panel'
libraries=dict(paths,**{k:panel/(focus+'-'+k+'.metallib') for k in ('broadcast','lane')})
def hostsrc():
    s=(deep/'device.mm').read_text().replace('deep_inputs.hpp','typed_inputs.hpp')
    s=s.replace('mode<=5','mode==7')
    i=s.index('    in.views[292].resize')
    j=s.index('    for(auto &[idx,words]:in.views)',i)
    s=s[:i]+'''    NSMutableDictionary<NSNumber*,id<MTLBuffer>> *written=[NSMutableDictionary dictionary];
    NSMutableSet *writes=[NSMutableSet set];
'''+s[j:]
    s=s.replace('idx==292?', '(idx==292||idx==290)?')
    s=s.replace('if(idx==292){guard=cb;dormant=view;}', '''if(idx==290||idx==292){written[@(idx)]=cb;[writes addObject:view];[writes addObject:cb];}''')
    s=s.replace('(b==guard||b==dormant)?', '[writes containsObject:b]?')
    s=s.replace('        auto cmd=[q commandBuffer];\n        auto e=[cmd computeCommandEncoder];','''        for(NSNumber *slot in written){
            auto &v=in.views.at(slot.unsignedIntValue);
            memcpy(written[slot].contents,v.data(),written[slot].length);
        }
        auto cmd=[q commandBuffer];
        auto e=[cmd computeCommandEncoder];''')
    s=s.replace('        for(auto &[idx,im]:out)if(im.kind>=4096){','''        for(NSNumber *slot in written){
            NSString *path=[dest stringByAppendingPathComponent:[NSString stringWithFormat:@"gpu-%u-%@.bin",i,slot]];
            auto data=[NSData dataWithBytes:written[slot].contents length:written[slot].length];
            if(!trial)check([data writeToFile:path atomically:YES],path);
            else check([data isEqualToData:[NSData dataWithContentsOfFile:path options:NSDataReadingMappedIfSafe error:nil]],path);
        }
        for(auto &[idx,im]:out)if(im.kind>=4096){''')
    s=s[:s.index('    check(guard &&')] + '''    check(written.count==2,@"typed outputs");
    fprintf(stderr,"two typed views\\\\n");
}}
'''
    assert 'memcpy(written' in s and 'guard' not in s
    return s.replace('two typed views\\\\n','two typed views\\n')
def buildhost(text,target='device',extra=()):
    mm=space/(target+'.mm')
    mm.write_text(text)
    sp.run(['xcrun','clang++','-std=c++17','-O2','-fobjc-arc','-I',rt,'-I',dest,'-framework','Foundation','-framework','Metal',*extra,mm,'-o',space/target],check=True)
def admit(key,n):
    assert n in (1,256)
    check_layout()
    return audit7(key,n)
def run7(t,key,n,libs=None,reps=1,timer=False,admission=admit,pool=libraries,exe=None,strict=True):
    proof=admission(key,n);cpu=save/proof[0]
    if libs==None:libs=list(pool)
    assert len(set(libs))==len(libs)
    d=save/t;d.mkdir()
    exe=exe or space/('timer' if timer else 'device')
    args=[exe,d,space/(focus+'.slots'),'7',str(n),str(reps)]
    cfg=cpu/'input.cfg'
    inputs=[exe,args[2],cfg,space/'typed_inputs.hpp',*[cpu/f'ref-{i}.bin' for i in (290,292,294)]]
    for k in libs:
        f=d/(k+'.metallib')
        shutil.copyfile(pool[k],f);args.append(f);inputs.append(f)
    info=dict(args=list(map(str,args)),inputs={str(f):sha(f) for f in inputs},libs=libs,cpu=cpu.name,proof=proof,key=key,n=n,reps=reps,timer=timer)
    (d/'run.json').write_text(json.dumps(info,indent=1))
    with (d/'device.csv').open('w') as log,(d/'device.log').open('w') as err:
        sp.run(args,stdout=log,stderr=err,env=dict(os.environ,DEEP_CFG=str(cfg)),check=True,timeout=120)
    with (d/'extract.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*[str(f)+'.archive' for f in args[6:]]],stdout=log,stderr=log,check=True,timeout=90)
    return check7(t,strict)
def check7(t,strict=True):
    d=save/t;info=json.loads((d/'run.json').read_text())
    for path,digest in info['inputs'].items():assert sha(Path(path))==digest,path
    h=save/info['cpu'];logs=(d/'device.log').read_text()
    assert 'two typed views' in logs
    samples=list(csv.DictReader((d/'device.csv').open()))
    libs=info['libs'];overlap=0
    assert len(samples)==len(libs)*(info['reps']+1)
    for j,row in enumerate(samples):
        r,c=divmod(j,len(libs))
        assert (int(row['trial']),int(row['position']),int(row['index']))==(r,c,(r+c)%len(libs))
        if info['timer']:
            assert 'copies 8' in logs and float(row['us'])>0 and 0<int(row['begin'])<int(row['end'])
            if j and int(row['begin'])<int(samples[j-1]['end']):overlap+=1
    table=[];matches={}
    for i,k in enumerate(libs):
        lib=d/(k+'.metallib');archive=Path(str(lib)+'.archive.bin')
        if k in libraries:
            assert sha(libraries[k])==sha(lib) and sha(Path(str(libraries[k])+'.archive.bin'))==sha(archive)
        base=[t,k,info['key'],info['n'],info['proof'][2]]
        for slot in [290,292,294]:
            a=(h/f'ref-{slot}.bin').read_bytes()
            file=d/f'gpu-{i}-{slot}.bin'
            b=file.read_bytes();assert len(a)==len(b)==131072
            if slot==294:assert a==b
            else:
                orig=struct.unpack('<32768I',a)
                out=struct.unpack('<32768I',b)
                assert all((x==0xa3a3a3a3)==(y==0xa3a3a3a3) for x,y in zip(orig,out))
                nerr=sum(x!=y for x,y in zip(orig,out))
                base.extend([nerr,f'{out[0]:08x}',sha(file)])
                matches.setdefault(slot,set()).add(sha(file))
        ts=[float(z['us']) for z in samples if int(z['index'])==i]
        base.extend([archive.stat().st_size,sha(archive),overlap])
        if info['timer']:base.extend([len(ts),min(ts),statistics.median(ts),max(ts)])
        print(t,k,base[5:7],base[8:10],base[13:],flush=True)
        table.append(base)
    with (d/'results.csv').open('w') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(table)
    if strict:assert all(len(v)==1 for v in matches.values()) and all(r[5]==r[8]==r[13]==0 for r in table)
    return table
fields='name kind case groups bits err290 first290 sha290 err292 first292 sha292 bytes native overlaps samples min med max'.split()
if __name__=='__main__':
    if sys.argv[1]=='build':buildhost(hostsrc())
    if sys.argv[1]=='run':run7(sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5:] or None)
    if sys.argv[1] in ('audit','inspect'):
        for t in sys.argv[2:]:check7(t,sys.argv[1]=='audit')
