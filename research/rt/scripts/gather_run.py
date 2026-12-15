from gather import *
import math,json,statistics as st
def setup(n=32768):
    build()
    sp.run(['clang++','-std=c++17','-O2','-ffp-contract=off',root/'rt/src/gather_cpu.cpp',folder/'host.ll','-o',folder/'cpu'],check=True)
    with (r/'gather-cpu.csv').open('w') as f:sp.run([folder/'cpu',folder,str(n)],stdout=f,check=True)
    sp.run(['clang','-O2','-Wall','-fobjc-arc','-framework','Foundation','-framework','Metal',root/'rt/src/gather.m','-o',folder/'run'],check=True)
def input_files(cases):
    return [folder/f for f in ['textures.bin','tables.bin',*[c+'.bin' for c in cases],*['ref-'+c+'.bin' for c in cases]]]
def run(label,cases,paths,trials=12,reps=8):
    assert cases and all(c in '0123456' for c in cases) and len(set(cases))==len(cases)
    assert 'original' in paths and len(paths)==len(set(paths))
    assert all(x.isalnum() for x in paths)
    dest=r/label;dest.mkdir()
    files=[folder/'run',*input_files(cases),*[folder/(s+'.metallib') for s in paths]]
    record=dict(trials=trials,reps=reps,cases=cases,paths=paths,inputs={f.name:sha(f) for f in files})
    (dest/'manifest.json').write_text(json.dumps(record,indent=2))
    with (dest/'times.csv').open('w') as f,(dest/'run.log').open('w') as log:
        sp.run([folder/'run',folder,dest,str(trials),str(reps),cases,*paths],stdout=f,stderr=log,check=True)
    with (dest/'extract.log').open('w') as log:
        sp.run([root/'agx/scripts/extract',*sorted(dest.glob('*.archive'))],stdout=log,stderr=log,check=True)
    verify(label)
def score(b,a):
    assert len(b)==len(a) and len(b)%64==0
    bf=memoryview(b).cast('f');af=memoryview(a).cast('f')
    pred=nonfinite=big=delta=nans=zero=0;worst=0.
    if a!=b:
        for i,(x,y) in enumerate(zip(memoryview(b).cast('I'),memoryview(a).cast('I'))):
            if x==y:continue
            delta+=1
            if i%16>=13:pred+=1;continue
            u,v=bf[i],af[i]
            if u==v:zero+=1;continue
            if math.isnan(u) and math.isnan(v):nans+=1;continue
            if not math.isfinite(u) or not math.isfinite(v):nonfinite+=1;continue
            d=abs(u-v)/max(1.,abs(v))
            big+=int(d>1e-4)
            worst=max(worst,d)
    return [delta,pred,zero,nans,nonfinite,big,worst]
def verify(label):
    dest=r/label
    rec=json.loads((dest/'manifest.json').read_text())
    paths=rec['paths'];cases=rec['cases'];trials=rec['trials']
    for name in rec['inputs']:
        assert sha(folder/name)==rec['inputs'][name],name
    seen=collections.defaultdict(dict)
    for x in csv.DictReader((dest/'times.csv').open()):
        assert x['repeat_changes']==x['guard_errors']=='0' and float(x['us'])>0
        t=int(x['trial'])
        p=x['name'];c=x['distribution']
        assert p in paths and c in cases and t not in seen[c,p]
        seen[c,p][t]=float(x['us'])
    header='words_different flags zero_sign nan_bits nonfinite_error large_error max_error'.split()
    with (dest/'medians.csv').open('w') as f,(dest/'scores.csv').open('w') as v:
        w=csv.writer(f);w.writerow(['case',*paths])
        scores=csv.writer(v);scores.writerow(['case','name','source','words',*header])
        for c in cases:
            med=[];ref=(dest/f'{c}-original.bin').read_bytes()
            host=(folder/f'ref-{c}.bin').read_bytes()
            cpu=score(ref,host)
            scores.writerow([c,'original','cpu',len(ref)//4,*cpu])
            print('case',c,'cpu',*cpu)
            for name in paths:
                data=seen[c,name]
                assert sorted(data)==list(range(-1,trials))
                b=(dest/f'{c}-{name}.bin').read_bytes()
                summary=score(b,ref)
                scores.writerow([c,name,'gpu',len(b)//4,*summary])
                if summary[0]:print(name,*summary)
                med.append(round(st.median(v for k,v in data.items() if k>=0),4))
            w.writerow([c,*med]);print('us',*med)
    with (dest/'bodies.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['name','bytes','sha'])
        for name in paths:
            main=dest/(name+'.metallib.archive.bin')
            w.writerow([name,main.stat().st_size,sha(main)])
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='build':setup()
    elif cmd=='run':run(args[0],args[1],args[2:])
    elif cmd=='check':
        for label in args:verify(label)
    else:raise ValueError(cmd)
