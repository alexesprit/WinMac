"""Report weighted sums and paired shape effects. Timing is distinct from readback."""
from residual_shapes import *
from math import fsum
def assess(task,phases,base=repout,families=arms,keys=labels):
    counts=shapes()
    records=[];gains=[];totals=[]
    for phase in phases:
        cells=defaultdict(dict)
        conf=json.loads((base/phase/'manifest.json').read_text())
        trials=conf['trials']
        assert conf['variants']==keys
        for row in rows(base/phase/'measure.csv'):
            q=tuple(map(int,(row[k] for k in 'shader m k n slice'.split())))
            k=row['kernel'];t=int(row['trial'])
            if t<0:continue
            assert int(row['mode'])==0 and int(row['reps'])==conf['reps'] and q in counts
            assert t not in cells[q,k]
            cells[q,k][t]=float(row['us'])
        med={}
        for q in counts:
            for k in keys:
                assert sorted(cells[q,k])==list(range(trials))
                med[q,k]=median(cells[q,k].values())
        def ratio(q,tag,start,end):
            a,b=[cells[q,tag+'_'+k]for k in [start,end]]
            return median(100*(b[t]/a[t]-1)for t in a)
        for q,num in counts.items():
            for fam in families:
                r=[ratio(q,fam,a,b) for a,b in [('orig','copy'),('copy','bare'),('orig','bare')]]
                records.append([phase,*q,num,fam,*[med[q,fam+'_'+s] for s in masks],*r])
        for h in [0,1,2,'all']:
            selected=[q for q in counts if h=='all'or q[0]==h]
            total={v:fsum(med[q,v]*counts[q]for q in selected)/1000 for v in keys}
            totals.append([phase,h,sum(counts[q]for q in selected),*total.values()])
            for tag in families:
                x,y,z=[total[tag+'_'+s]for s in masks]
                paired=[ratio(q,tag,'copy','bare')for q in selected]
                wins=sum(v<0 for v in paired)
                gains.append([phase,h,tag,x,y,z,100*(y/x-1),100*(z/y-1),100*(z/x-1),median(paired),wins,len(selected)])
                print(phase,h,tag,'%.3f -> %.3f'% (y,z),'delta %.2f%% identity %+.2f%%'%(100*(z/y-1),100*(y/x-1)),wins,'/',len(selected))
    name='-'.join(phases)
    save(base/(name+'-paired.csv'),'phase h m k n slice calls group orig copy bare identity paired against_orig',records,task)
    save(base/(name+'-effects.csv'),'phase h group original_ms copy_ms edited_ms identity_delta edit_delta total_delta paired_pct wins sizes',gains,task)
    save(base/(name+'-serial.csv'),'phase h calls '+' '.join(keys),totals,task)
if __name__=='__main__':
    task,*phases=sys.argv[1:]
    assert task in ('run','audit')and phases
    assess(task,phases)
