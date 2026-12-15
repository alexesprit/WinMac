"""Use the existing PR68/71 dual-library runner with isolated copies."""
from upper_native import *
from statistics import median
import shutil
fixtures=('full','center','scattered','multi','corner','edge')
def bench(mode,tag,rev):
    profile=f'hair-{tag}-{rev}'
    runner=root/'replay/scripts/run.py'
    dst=screens/profile;source=work/profile
    if mode=='run':source.mkdir(exist_ok=True)
    labels=['copy',tag][::1-2*rev]
    args=[str(runner),str(dst)]
    libs={}
    for k in labels:
        original=scene('A-hair','msc',k)
        target=source/(k+'.metallib')
        if mode=='run' and not target.exists():shutil.copyfile(original,target)
        stem=str(target.with_suffix(''))
        assert sha(target)==sha(original)
        args.append(stem);libs[stem]=sha(target)
    args+=['160',*(fixtures[::-1] if rev else fixtures)]
    if mode=='run' and not dst.exists():
        with (screens/(profile+'.log')).open('w') as log:
            sp.run([sys.executable,*args],stdout=log,stderr=log,check=True,timeout=240)
    desc=json.loads((dst/'manifest.json').read_text())
    assert desc['argv']==args and desc['libs']==libs and desc['direct'] is None
    assert desc['tool']==sha(root/'replay/artifacts/tool/target/frame-replay')
    for k in labels:
        target=source/(k+'.metallib')
        if mode=='run' and not native_path(target).exists():
            sp.run([root/'agx/scripts/extract',str(target)+'.archive'],stdout=sp.DEVNULL,check=True)
        assert identify(target)==identify(scene('A-hair','msc',k))
    out=[]
    for case in fixtures:
        p=dst/case
        ref=root/'replay/raw/scratch-back'/case/'candidate.bin'
        assert sha(p/'original.bin')==sha(p/'candidate.bin')==sha(ref)
        q=json.loads((p/'report.json').read_text())
        assert q['match'] and q['hair']
        times={k:[1000*u for u in q['runs'][lab]['samples_ms']] for k,lab in zip(labels,['original','candidate'])}
        assert all(len(t)==160 and min(t)>0 for t in times.values())
        a,b=(median(times[k]) for k in ('copy',tag))
        out.append([tag,rev,case,round(a,4),round(b,4),round((b/a-1)*100,3),sha(ref),sha(p/'report.json')])
    save(screens/f'{profile}.csv','arm reverse case copy_us cast_us change payload report',out,mode)
    print(tag,rev,[(q[2],q[5]) for q in out],flush=True)
if __name__=='__main__':
    for opt in sys.argv[2:]:
        tag,r=opt.split('-');bench(sys.argv[1],tag,int(r))
