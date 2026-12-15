"""Validate retained inputs, CPU error, program order, hashes and paired GPU deltas."""
from rows_model import *
import math,statistics
from statistics import median
from slice_check import names as modes,data
sys.path.extend(str(top/x) for x in ['agx/scripts','msc/scripts'])
from meta import info,fields,rows,save,sha
from live_ir import live_graph,sweep
def group(mode,tag,files,trials,refdir=dest,allow=1e-4,active=True):
    first=log/files[0];paths=[log/f for f in files]
    assert len(files)==1 or modes(first)==modes(paths[1])[::-1]
    summary=[];metrics=[];errors=[]
    for p in paths:
        names=modes(p)
        assert len(set(names))==len(names)
        assert (p/'table.bin').read_bytes()==(first/'table.bin').read_bytes()
        hashes={q['mode']:q for q in rows(p/'hashes.csv')}
        assert set(names)==set(hashes)
        cpu=rows(p/'cpu-calls.csv')
        assert len(cpu)==12 and (sum(int(q['nested']) for q in cpu)>0)==active
        for k in names:
            ar=p/(k+'.metallib.archive');obj=Path(str(ar)+'.obj')
            native=Path(str(ar)+'.bin');body=info(obj)['main']
            assert sha(ar)==hashes[k]['archive'] and sha(refdir/(k+'.metallib'))==hashes[k]['metallib']
            assert native.read_bytes()==body and sha(native)==hashes[k]['native']==sha(first/native.name)
            f=fields(obj)
            if p==first:
                vals,_=sweep(live_graph((refdir/(k+'.ll')).read_text()))
                metrics.append([k,len(body),f[0],f[3],max(x[5] for x in vals),sha(native)])
        for k in ['union','lane']:
            if k+'-vector' in names:
                assert hashes[k+'-scalar']['native']==hashes[k+'-vector']['native']
        times={}
        for q in rows(p/'times.csv'):
            key=(int(q['case']),names[int(q['mode'])],int(q['trial']))
            assert key not in times and float(q['us'])>0
            times[key]=float(q['us'])
        assert len(times)==12*len(names)*trials
        for c in range(12):
            src=f'input-{c}.bin'
            assert sha(p/src)==sha(first/src)
            def payload(folder,k):
                return data(folder/f'output-{c}-{modes(folder).index(k)}.bin')
            ref=payload(first,'union')
            count=len(ref)//4
            assert count==int(cpu[c]['lanes']) and (p/src).stat().st_size==32*count and int(cpu[c]['case'])==c
            host=memoryview((p/f'cpu-{c}.bin').read_bytes()).cast('I')
            assert len(ref)==len(host) and ref[3::4]==host[3::4]
            err=[]
            for j,(x,y) in enumerate(zip(ref.cast('B').cast('f'),host.cast('B').cast('f'))):
                if j%4==3:continue
                assert math.isfinite(x) and math.isfinite(y)
                err.append(abs(x-y)/max(1.,abs(y)))
            assert max(err)<=allow,(p,c,max(err))
            errors.append([p.name,c,cpu[c]['nested'],len(err),sum(x!=0 for x in err),max(err)])
            for k in names:
                out=payload(p,k)
                assert len(out)==len(ref) and out==payload(first,k)
                bad=sum(a!=b for a,b in zip(out,ref)) if ref!=out else 0
                assert k.endswith('-wrong') or not bad,(p,k,c,bad)
                base=k.split('-')[0]
                def seq(label):return [times[c,label,i] for i in range(1,trials+1)]
                ratio=median(100*(v/w-1) for v,w in zip(seq(k),seq(base)))
                summary.append([p.name,c,k,len(ref),bad,round(median(seq(k)),4),round(ratio,3)])
        for k in names:
            if k.endswith('-wrong'):assert any(q[4]>0 and q[2]==k for q in summary)
    save(log/(tag+'-times.csv'),'label case kernel words differing us paired_pct',summary,mode)
    save(log/(tag+'-native.csv'),'kernel bytes f0 f14 peak sha',metrics,mode)
    save(log/(tag+'-cpu.csv'),'label case iterations checked different maxscaled',errors,mode)
    print(tag,len(summary)*trials,'times,',sum(q[3] for q in summary if not q[2].endswith('-wrong')),
          'exact words, max scaled',max(q[-1] for q in errors))
    for k in modes(first):
        if '-' not in k or k.endswith(('-wrong','-vector')):continue
        vals=[q[-1] for q in summary if q[1]<9 and q[2]==k]
        print(k,round(median(vals),1),min(vals),max(vals),sum(t<0 for t in vals),'/',len(vals))
if __name__=='__main__':
    mode=sys.argv[1]
    group(mode,'probe',['probe16-probe'],1)
    for limit in (4,16,64):
        label='sweep'+str(limit)
        group(mode,label,[label+'-'+order for order in ['fwd','rev']],12)
