"""Turn on the existing PR59 path in a disposable copy of the PR71 A/B runner."""
from pathlib import Path
import csv, hashlib, json, os, plistlib, shutil, statistics, subprocess as sp, sys, tempfile

root=Path(__file__).resolve().parents[2]
a=root/'replay/artifacts'
t=a/'pr59'
s=t/'tools/metal/frame-replay'
r=root/'replay/raw/guarded'
exe=t/'target/frame-replay'
libs=dict(dxil=a/'shapes/h0-current.metallib',candidate=a/'shapes/h0-srcsrv.metallib',
    air=a/'lds-view2.metallib',ssa=a/'shapes/h0-ssaBR.metallib',direct=root/'direct/artifacts/gemm.metallib')
cases=['layout-8-32-8','layout-64-128-128','layout-128-256-64','wide-64-520-128',
       'wide-80-264-72','wide-64-1536-128','layout-64-128-32','wide-56-256-120']
panel=['dxil','candidate','air','ssa','direct','reference','preset25','hybrid']
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def build():
    shutil.copytree(a/'scope-tool/tools',t/'tools',dirs_exist_ok=True)
    r.mkdir(parents=True,exist_ok=True)
    # Confirm alignment with 9d483d5. The only differing header switches
    # the environment variable when compiling into the bridge itself.
    orig=sp.check_output(['git','-C',root.parent,'ls-tree','8d32b8d:tools/metal/frame-replay'],text=True)
    heads={p.split()[3]:p.split()[2] for p in orig.splitlines() if 'matmul-' in p}
    native='matmul-native.h'
    assert heads[native]=='bd45c3ffb2e64fdea74e0de933dcab423633db8d'
    heads[native]='23258d1e3a50539b2cf7ef18649104585364641e'
    snapshot=r.parent/'pr59-tree.tsv'
    if snapshot.exists():
        remote=dict(csv.reader(snapshot.open(),delimiter='\t'))
        assert len(heads)==7 and all(remote[f]==h for f,h in heads.items())
    def patch(f,old,new):
        p=s/f
        text=p.read_text()
        assert text.count(old)==1,(p,old,text.count(old))
        p.write_text(text.replace(old,new))
    key='        const char *value=getenv("WINMAC_REPLAY_MIXED");'
    patch(native,key,'#ifdef WINMAC_METAL_BRIDGE\n        const char *value=getenv("WINMAC_MATMUL_25");\n#else\n'+key+'\n#endif')
    assert sp.check_output(['git','hash-object',s/native],text=True).strip()==heads[native]
    # Save a strict hit for the guarded shader, with upstream descriptor.
    d='matmul-dispatch.h'
    patch(d,'id<MTLComputePipelineState> state = [function.device','''BOOL guard=[function.name isEqual:@"guarded_matrix"];
        if (guard) studyArchive(function.device,descriptor,@(getenv("STUDY_PRESET")));
        id<MTLComputePipelineState> state = [function.device''')
    patch(d,'options:MTLPipelineOptionNone','options:(guard ? MTLPipelineOptionFailOnBinaryArchiveMiss : MTLPipelineOptionNone)')
    # Negative control damages only a comparison copy AFTER all CPU
    # validation and offset selection. GPU descriptors stay untouched.
    patch(native,'    [encoder setBytes:slots length:sizeof slots atIndex:4];','''    MM25Slot snapshot[4];
    memcpy(snapshot,slots,sizeof snapshot);
    if (getenv("STUDY_SNAPSHOT_MISS")) snapshot[0].view^=1;
    [encoder setBytes:snapshot length:sizeof snapshot atIndex:4];''')
    f='matmul-layout.h'
    patch('matmul-dxil.h','BOOL alternate)','NSString *path)')
    patch('matmul-dxil.h','    NSString *path=NSProcessInfo.processInfo.environment[alternate ? @"WINMAC_REPLAY_CANDIDATE" : @"WINMAC_REPLAY_METALLIB"];','')
    patch(f,'@[@"dxil",@"preset25",@"reference"]','[@(getenv("STUDY_PANEL")) componentsSeparatedByString:@","]')
    patch(f,'NSUInteger nativeCount=0, fallbackCount=0;','NSUInteger nativeCount[2]={}, fallbackCount[2]={}, cpuCount[2]={};')
    patch(f,'BOOL converted=[mode isEqual:@"candidate"] || [mode isEqual:@"dxil"] || [mode isEqual:@"preset25"];',
          'BOOL converted=![mode isEqual:@"reference"] && ![mode isEqual:@"direct"];')
    patch(f,'if (converted) state=originalPipeline(gpu,[mode isEqual:@"candidate"]);','''if (converted) {
            NSString *name=[mode isEqual:@"preset25"] ? @"dxil" : [mode isEqual:@"hybrid"] ? @"candidate" : mode;
            state=originalPipeline(gpu,NSProcessInfo.processInfo.environment[[@"GUARDED_" stringByAppendingString:name]]);
        }''')
    patch(f,'if ([mode isEqual:@"candidate"]) {','if (![mode isEqual:@"dxil"] && ![mode isEqual:@"preset25"]) {')
    patch(f,'BOOL preset=[mode isEqual:@"preset25"];','BOOL preset=[mode isEqual:@"preset25"] || [mode isEqual:@"hybrid"];\n            int which=[mode isEqual:@"hybrid"];')
    patch(f,'fallbackCount+=params.length/32-batch.used;', 'cpuCount[which]+=params.length/32-batch.used;')
    patch(f,'if (routes[index*4+3]) fallbackCount++; else nativeCount++;','''check(routes[index*4+3]==(getenv("STUDY_SNAPSHOT_MISS") ? 1 : 0),@"Unexpected fallback reason");
                    if (routes[index*4+3]) fallbackCount[which]++; else nativeCount[which]++;''')
    patch(f,'if ([mode isEqual:@"preset25"]) {','if ([mode isEqual:@"preset25"] || [mode isEqual:@"hybrid"]) {\n            int which=[mode isEqual:@"hybrid"];')
    patch(f,'@(nativeCount);','@(nativeCount[which]);')
    patch(f,'@(fallbackCount);','@(fallbackCount[which]);\n            stats[@"cpu_dispatches"]=@(cpuCount[which]);')
    patch(f,'nativeCount,fallbackCount);','nativeCount[which],fallbackCount[which]);')
    sp.run(['bash',t/'tools/macos/build-local.sh'],check=True)
    for key,p in libs.items():
        shutil.copyfile(p,t/(key+'.metallib'))
    print(sha(exe),heads[native])

def fixtures(case):
    path=a/(case+'.wmf2')
    if path.is_file(): return path
    path=t/(case+'.wmf2')
    if path.exists(): return path
    mode,*dims=case.split('-')
    with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
        tmp=Path(tmp)/'mat.wmf2'
        sp.run([exe,'matmul-'+mode,tmp,*dims],check=True)
        shutil.copyfile(tmp,path)
    return path

def run(label,inputs,n=40,order=panel,miss=False):
    out=r/label
    out.mkdir()
    env={k:v for k,v in os.environ.items() if not k.startswith(('MTL_','WINMAC_','STUDY_','GUARDED_'))}
    env.update(WINMAC_REPLAY_MIXED='1',STUDY_PANEL=','.join(order),
               STUDY_DIRECT=str(t/'direct.metallib'),STUDY_PRESET=str(t/'guard'))
    if miss: env.update(STUDY_SNAPSHOT_MISS='1')
    for k in libs: env['GUARDED_'+k]=str(t/(k+'.metallib'))
    paths={case:fixtures(case) for case in inputs}
    (out/'manifest.json').write_text(json.dumps(dict(tool=sha(exe),n=n,libs={k:sha(p) for k,p in libs.items()},
        cases={case:sha(p) for case,p in paths.items()},order=order,miss=miss),indent=2))
    for case,path in paths.items():
        with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp,(out/(case+'.log')).open('w') as log:
            d=Path(tmp)/'replay'
            p=sp.run([exe,'compare-dxil',path,str(n),d],env=env,stdout=log,stderr=log)
            if d.is_dir(): shutil.copytree(d,out/case)
        if not (out/case/'report.json').exists():
            raise RuntimeError((out/(case+'.log')).read_text()[-1200:])
        print(case,p.returncode,summary(out,case),flush=True)
    archives=[t/(v+'.archive') for v in ['dxil.metallib','candidate.metallib','air.metallib',
        'ssa.metallib','direct.metallib','direct.metallib.reference','guard']]
    with (out/'extract.log').open('w') as f:
        sp.run([root/'agx/scripts/extract',*archives],check=True,stdout=f,stderr=f)
    (out/'native.json').write_text(json.dumps({f.name:[f.stat().st_size,sha(f)] for archive in archives
        for f in (Path(str(archive)+'.bin'),)},indent=2))
    check(label)

def summary(out,case):
    v=json.loads((out/case/'report.json').read_text())
    return {k:(round(1000*statistics.median(rec['samples_ms']),2),rec['diff']['changed'])
            for k,rec in v['runs'].items()}

def check(label):
    out=r/label
    cfg=json.loads((out/'manifest.json').read_text())
    assert all(sha(libs[k])==v for k,v in cfg['libs'].items())
    native=json.loads((out/'native.json').read_text())
    assert len(native)==7
    for name,(length,digest) in native.items():
        assert (t/name).stat().st_size==length and sha(t/name)==digest
    n=cfg['n']
    with (out/'results.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow('case mode us gpu_native gpu_fallback cpu_fallback diff elements'.split())
        for k,h in cfg['cases'].items():
            d=out/k
            path=fixtures(k)
            assert sha(path)==h
            v=json.loads((d/'report.json').read_text())
            original=plistlib.loads(path.read_bytes())
            assert v['device']=='Apple M5 Pro' and v['synthetic'] and set(v['runs'])==set(cfg['order'])
            base=(d/'dxil.bin').read_bytes()
            m,inner,cols=v['M'],v['K'],v['N']
            expected=v['segments']*n
            eligible=m<=64 and cols<=128
            for name,info in v['runs'].items():
                times=info['samples_ms']
                assert len(times)==n and min(times)>0 and info['stable']
                actual=(d/(name+'.bin')).read_bytes()
                init=original['initial']
                assert len(actual)==len(init) and actual[:112]==init[:112] and actual[-16:]==init[-16:]
                assert info['diff']['guards_intact']
                diff=sum(a!=b for a,b in zip(memoryview(actual).cast('H'),memoryview(base).cast('H')))
                route=[info.get(i+'_dispatches',0) for i in ['native','fallback','cpu']]
                want=[0,0,0]
                if name in ('preset25','hybrid'): want[2 if not eligible else int(cfg['miss'])]=expected
                assert route==want,(k,name,route,want)
                w.writerow([k,name,round(statistics.median(times)*1000,4),*route,diff,m*cols])
                if not k.startswith('edge-'):
                    assert v['match'] and not diff and actual==original['expected'],(k,name,diff)
            if k.startswith('edge-'): assert all(base==(d/(mode+'.bin')).read_bytes() for mode in cfg['order'])
    print('checked',label,len(cfg['order'])*len(cfg['cases']),n)

if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='build':build()
        elif op=='pilot':run(op,[cases[1],cases[5],cases[4]],8)
        elif op=='forward':run(op,cases,48)
        elif op=='back':run(op,cases[::-1],48,panel[::-1])
        elif op=='miss':run(op,[c for c in cases if c not in [cases[2],cases[4]]],32,miss=True)
        else:check(op.removeprefix('check-'))
