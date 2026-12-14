"""Drive the isolated PR58/68/71 runner. Keep original report and validated payloads locally."""
from pathlib import Path
import subprocess as sp,statistics as st,os,json,sys,tempfile,shutil,hashlib
root=Path(__file__).resolve().parents[1]
a=root/'artifacts'
tool=a/'tool/target/frame-replay'
env={k:v for k,v in os.environ.items() if not k.startswith(('MTL_','WINMAC_'))}
label,first,other,n,*cases=sys.argv[1:]
if 'STUDY_DIRECT' in env:env['STUDY_DIRECT']=str(Path(env['STUDY_DIRECT']).resolve(strict=True))
dest=root/'raw'/label;dest.mkdir()
def lib(v):return a/(v+'.metallib')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
env.update(WINMAC_REPLAY_METALLIB=str(lib(first)),WINMAC_REPLAY_CANDIDATE=str(lib(other)))
(dest/'manifest.json').write_text(json.dumps(dict(argv=sys.argv,libs={v:sha(lib(v)) for v in (first,other)},tool=sha(tool),direct=sha(Path(env["STUDY_DIRECT"])) if "STUDY_DIRECT" in env else None),indent=2))
for case in cases:
    with tempfile.TemporaryDirectory(dir='/private/tmp') as work:
        out=Path(work)/'result'
        mat=case.startswith(('wide','layout'))
        fixture=a/(('center' if case=='multi' else case)+'.wmf2')
        with (dest/(case+'.log')).open('w') as log:
            if mat:
                mode,*shape=case.split('-')
                if not fixture.exists():
                    f=Path(work)/fixture.name
                    sp.run([tool,'matmul-'+mode,f,*shape],check=True,env=env,stdout=log,stderr=log)
                    shutil.copy(f,fixture)
                cmd=['compare-dxil']
            else:
                if not fixture.exists():
                    f=Path(work)/fixture.name
                    sp.run([tool,'masks',f,case],check=True,env=env,stdout=log,stderr=log)
                    shutil.copy(f,fixture)
                cmd=['compare-multi' if case=='multi' else 'compare-mask-lighting','nohair' if case=='empty' else 'hair']
            run=sp.run([tool,*cmd,fixture,n,out],env=env,stdout=log,stderr=log)
        folder=dest/case
        if out.is_dir():shutil.copytree(out,folder)
        if not (folder/'report.json').exists():
            print(case,run.returncode,(dest/(case+'.log')).read_text()[:600]);sys.exit(1)
        report=json.loads((folder/'report.json').read_text())
        orig='dxil' if mat else 'original'
        equal=(folder/(orig+'.bin')).read_bytes()==(folder/'candidate.bin').read_bytes()
        stats=report['runs']
        times={k:[t*1000 for t in v['samples_ms']] for k,v in stats.items()}
        assert all(len(x)==int(n) and min(x)>0 for x in times.values())
        med={k:round(st.median(v),3) for k,v in times.items()}
        print(case,'exit',run.returncode,'match',report['match'],'equal',equal,'us',med,flush=True)
        if not equal or not report['match'] or run.returncode:print((dest/(case+'.log')).read_text()[-750:])
