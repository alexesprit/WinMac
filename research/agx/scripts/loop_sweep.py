"""Compare explicit loop metadata against the default for small Wave64 programs."""
from unroll import *
from sync_view import row
from collections import defaultdict
import csv,statistics
factors=[2,4,8,16]
def meta(text,count,which=None):
    labels={m[1]:m.start() for m in re.finditer(r'^(\d+):',text,re.M)}
    backs=[m for m in re.finditer(r'^  br i1 %[\w.]+, label %(\d+), label %(\d+)$',text,re.M)
           if min(labels[m[1]],labels[m[2]])<m.start()<max(labels[m[1]],labels[m[2]])]
    if which is not None:
        assert len(backs)==2 and which in [0,1]
        backs=backs[which:which+1]
    assert len(backs)==1 and '!llvm.loop' not in text,len(backs)
    i=backs[0].end()
    q=max(map(int,re.findall(r'^!(\d+) =',text,re.M)))+1
    return text[:i]+f', !llvm.loop !{q}'+text[i:]+f'\n!{q} = distinct !{{!{q}, !{q+1}}}\n!{q+1} = !{{!"llvm.loop.unroll.count", i32 {count}}}\n'
def create(path,text,nums=factors):
    for size in nums:write(path,path+f'_un{size}','verify',meta(text,size))
def waves(v):
    for n in names:
        src=str(d/f'large_{n}_{v}')
        create(src,Path(src+'-typed.original.ll').read_text())
def variants(v):
    return [v+'_loopref']+[v+'_un'+str(size) for size in factors]
def summarize(label,modes):
    w=csv.writer(sys.stdout)
    w.writerow('case variant bytes air tg raw_tg ratio median_us trial_delta_pct errors same_body'.split())
    for name in names:
        case=root/'msc/raw'/label/name
        samples=list(csv.DictReader((case/'samples.csv').open()))
        times=defaultdict(dict)
        for r in samples:
            if int(r['trial'])>1:times[Path(r['path']).stem][r['trial']]=float(r['us'])
        expect=(case/'1.out').read_bytes()
        for i,mode in enumerate(modes,1):
            p=f'large_{name}_{mode}'
            assert len(times[p])==16 and (case/f'{i}.out').read_bytes()==expect
            a=row(d,p)
            if i==1:base=a;ref=times[p]
            errors=sum(int(r['errors']) for r in samples if Path(r['path']).stem==p)
            delta=statistics.median(100*(t/ref[k]-1) for k,t in times[p].items())
            w.writerow([name,mode,a[1],a[2],a[6],a[5],round(a[6]/a[2],2),round(statistics.median(times[p].values()),3),round(delta,2),errors,base[-1]==a[-1]])
            assert errors==0
if __name__=='__main__':
    action,v=sys.argv[1:3]
    label='lock-count-'+v
    if action=='build':waves(v)
    if action=='run':execute(label,names,variants(v))
    if action=='report':summarize(label,variants(v))
    if action=='mat':
        f=str(root/'replay/artifacts'/v)
        for which,part in enumerate(['inner','outer']):
            for count in [2,4]:
                text=meta(Path(f+'.ll').read_text(),count,which)
                write(f,f+f'_{part}{count}','verify',text)
