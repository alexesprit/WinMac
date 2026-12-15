"""The four actual 16×16 shapes. Hold separate allocations fixed across orders."""
from loop_matrix import *
import json,types,statistics
sys.path.insert(0,str(root/'replay/scripts'))
import shape_bench as bench,shape_check as check
local=d/'shape';raw=r/'shape'
for folder in (local,raw):folder.mkdir(exist_ok=True)
variants=['current','tagged','tagged-hint','srv','srv-hint','srctag','srctag-hint','srcsrv','srcsrv-hint','direct','msl']
def remap(fn,**globals):
    return types.FunctionType(fn.__code__,dict(fn.__globals__,work=local,raw=raw,**globals),fn.__name__,fn.__defaults__)
def main(mode):
    files={k:work/k for k in ['bench-study','bench-study.m']}
    files['counts.csv']=bench.raw/'counts.csv'
    for v in variants:
        name='h0-'+v+'.metallib'
        files[name]=(d if v.endswith('-hint') else work)/name
    for name,path in files.items():
        target=(raw if name=='counts.csv' else local)/name
        if mode=='run' and not target.exists():shutil.copy2(path,target)
        assert sha(path)==sha(target)
    counts={tuple(map(int,list(x.values())[:5])):int(x['count']) for x in csv.DictReader((raw/'counts.csv').open()) if x['h']=='0'}
    assert len(counts)==4 and sum(counts.values())==480
    output=[]
    for rev,label in enumerate(['first','back']):
        dims=sorted(counts,reverse=bool(rev))
        dest=raw/label
        if mode=='run' and not dest.exists():
            remap(bench.run)(label,variants,dims,15,32,(0,1,5),True,bool(rev),(1,3))
        info=json.loads((dest/'manifest.json').read_text())
        assert info['source']==sha(local/'bench-study.m') and info['executable']==sha(local/'bench-study')
        assert info['split'] and info['variants']==variants and info['reverse']==bool(rev)
        remap(check.audit,report=remap(check.report))(label)
        times=list(csv.DictReader((dest/'measure.csv').open()))
        for name in variants[1:9:2]:
            h='h0-'+name
            for v in [name,name+'-hint']:
                main=local/('h0-'+v+'.metallib.archive.bin')
                ref=d/(h+'-dx')/(('dxil' if v==name else 'candidate')+'.metallib.archive.bin')
                assert sha(main)==sha(ref)
            for q in dims:
                by_trial={}
                for k in [name,name+'-hint']:
                    ts={int(z['trial']):float(z['us']) for z in times if z['kernel']==k and int(z['trial'])>=0
                        and (int(z['m']),int(z['n']))==(q[1],q[3])}
                    assert sorted(ts)==list(range(15))
                    by_trial[k]=ts
                a,b=by_trial.values()
                pct=[100*(b[j]/a[j]-1) for j in range(15)]
                output.append([label,name,*q[1:4],counts[q],statistics.median(a.values()),statistics.median(b.values()),
                               round(statistics.median(pct),2),sum(u<0 for u in pct)])
    report=raw/'pairs.csv'
    vals=['run profile m k n uses base hint pct wins'.split()]+[list(map(str,row)) for row in output]
    if mode=='run':
        with report.open('w') as f:csv.writer(f).writerows(vals)
    assert list(csv.reader(report.open()))==vals
if __name__=='__main__':main(sys.argv[1])
