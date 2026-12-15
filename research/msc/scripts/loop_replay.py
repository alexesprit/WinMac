"""Paired PR71 comparisons. Same candidate requested in DXIL, then in AIR with reversed arms."""
from loop_matrix import *
import json,statistics,plistlib
replay=root/'replay';a=replay/'artifacts'
tool=a/'scope-tool/target/frame-replay'
jobs=replay/'raw/loop-matrix';jobs.mkdir(exist_ok=True)
samples=48
cases=['layout-64-128-128','wide-64-520-128','wide-64-1536-128','layout-128-256-64','layout-8-32-8','wide-80-264-72']
def sources(s,reverse):
    return [d/(s+'-air.metallib'),work/(s+'.metallib')] if reverse else [work/(s+'.metallib'),d/(s+'-hint.metallib')]
def run(label,libs,reverse):
    folder=d/label;folder.mkdir(exist_ok=True)
    for name,p in zip(['dxil','candidate','direct'],libs+[root/'direct/artifacts/gemm.metallib']):
        shutil.copyfile(p,folder/(name+'.metallib'))
    argv=[sys.executable,a/'run_scoped.py','loop-matrix/'+label,folder/'dxil',folder/'candidate',str(samples)]
    argv+=cases[::-1] if reverse else cases
    env={k:v for k,v in os.environ.items() if not k.startswith(('MTL_','WINMAC_','STUDY_'))}
    with (r/(label+'.log')).open('w') as log:
        sp.run(argv,env=dict(env,STUDY_DIRECT=str(folder/'direct.metallib')),stdout=log,stderr=log,check=True)
    with (r/(label+'-archive.log')).open('w') as log:
        sp.run([root/'agx/scripts/extract',*sorted(folder.glob('*.archive'))],stdout=log,stderr=log,check=True)
def main(mode):
    out=[];refs={};natives={};checks=[]
    for reverse in [False,True]:
        seq=list(stems())
        for s in (seq[::-1] if reverse else seq):
            label=s+('-air' if reverse else '-dx')
            libs=sources(s,reverse);path=jobs/label;folder=d/label
            if mode=='run' and not path.exists():run(label,libs,reverse)
            info=json.loads((path/'manifest.json').read_text())
            assert info['tool']==sha(tool) and info['direct']==sha(root/'direct/artifacts/gemm.metallib')
            assert info['libs']=={str(folder/k):sha(p) for k,p in zip(('dxil','candidate'),libs)}
            keys=['dxil','candidate']
            if reverse:keys.reverse()
            for i,k in enumerate(keys):
                obj=folder/(k+'.metallib')
                assert sha(obj)==sha(libs[int(reverse)^i])
                body=Path(str(obj)+'.archive.bin')
                if i==0:assert sha(body)==sha(work/(s+'.metallib.archive.bin'))
                assert natives.setdefault((s,i),sha(body))==sha(body)
                checks.append([label,s,k,i,sha(obj),body.stat().st_size,sha(body)])
            for case in cases:
                rec=path/case
                text=(path/(case+'.log')).read_text()
                assert 'binding check narrow' in text and 'binding check broad' not in text
                obj=json.loads((rec/'report.json').read_text())
                assert obj['synthetic'] and obj['device']=='Apple M5 Pro' and obj['match']
                assert [obj[t] for t in 'MKN']==list(map(int,case.split('-')[1:]))
                initial=plistlib.loads((a/(case+'.wmf2')).read_bytes())['initial']
                scores=[]
                for k in keys+['direct','reference']:
                    run_info=obj['runs'][k]
                    times=run_info['samples_ms']
                    assert len(times)==samples and min(times)>0 and run_info['stable']
                    assert run_info['diff']['guards_intact'] and run_info['diff']['changed']==0
                    blob=rec/(k+'.bin');answer=blob.read_bytes()
                    assert answer[:112]==initial[:112] and answer[-16:]==initial[-16:] and len(answer)==len(initial)
                    assert refs.setdefault(case,sha(blob))==sha(blob)
                    scores.append(round(1000*statistics.median(times),3))
                out.append([label,s,case,int(reverse),*scores,round(100*(scores[1]/scores[0]-1),2),refs[case]])
            print(label,[(v[2],v[-2]) for v in out[-len(cases):] if '1536' in v[2] or '520' in v[2]],flush=True)
    for path,header,rows in [(r/'replay.csv','label build input reverse base hint direct reference pct output',out),
                            (r/'native.csv','label profile build hint lib bytes sha',checks)]:
        values=[header.split()]+[list(map(str,u)) for u in rows]
        if mode=='run':
            with path.open('w') as f:csv.writer(f).writerows(values)
        assert values==list(csv.reader(path.open()))
if __name__=='__main__':main(sys.argv[1])
