"""Three-way comparisons and exact scope of the two-loop measurements."""
from coeff_two_sites import *
from coeff_screen import write
sys.path.insert(0,str(root/'agx/scripts'))
from meta import fields,info
from spill_view import assess
def audit(mode):
    native={};observations=[];walks=[]
    for label in legal:
        ref=prepare(label,256)
        walks.append([label,ref[2],ref[3],*ref[-2:],*ref[-4:-2]])
        for groups in [1,256]:
            p=loc/f'summary-{label}-{groups}.csv'
            rows=list(csv.DictReader(p.open()))
            assert len(rows)==(16 if groups==1 else 32)
            for q in rows:
                assert q['err290']==q['err292']=='0'
                name=q['kernel'];stage,owner,policy=name.split('-')
                raw=loc/f"{stage}-{label}-{groups}-{q['order']}"
                f=raw/(name+'.metallib.archive')
                assert sha(Path(str(f)+'.bin'))==q['hash']
                assert sha(f)==sha(loc/f'{stage}-uneven-1-check'/f.name)
                if name not in native:
                    obj=Path(str(f)+'.obj')
                    body=info(obj)['main'];t=fields(obj)
                    assert body==Path(str(f)+'.bin').read_bytes()
                    native[name]=[name,len(body),t[0],t[3],*assess(body,t[3]),q['hash']]
                assert native[name][-1]==q['hash']
            if groups==256:
                for name in native:
                    chosen=[q for q in rows if q['kernel']==name]
                    assert [q['order'] for q in chosen]==['a','b']
                    observations.append([label,name,*[round(median(float(q[k]) for q in chosen),4)
                                                       for k in ['us','vs_base','vs_owner']],
                                         *[q['vs_owner'] for q in chosen]])
    write(mode,'early/visits.csv','case visits inner eq_hits uge_hits h290 h292',walks)
    write(mode,'early/native.csv','kernel bytes f0 f14 writes reads strictw strictr last shared slots over overlap sha',native.values())
    write(mode,'early/combined.csv','case kernel us vs_parent vs_owner order_a order_b',observations)
    assert len(observations)==13*16
    for label in ['off','two','five','eight','nine','uneven']:
        for stage in nd.stages:
            def val(s,k):return next(z[k] for z in observations if z[:2]==[label,stage+'-'+s])
            print(label,stage,*[round(val(s,2),2) for s in ['stock-parent','stock-eq','stock-uge','stock-joint','both-parent','both-joint']],
                  *[round(val(s,4),2) for s in ['stock-joint','both-joint']])
if __name__=='__main__':audit(sys.argv[1])
