"""Summarize native equality, numerical controls and the two Resolve timing designs."""
from upper_pair import *
from collections import defaultdict
def rollup(mode):
    native=rows(screens/'native.csv')
    assert len(native)==32 and all(q['identity']=='1' and q['delta_regs']=='0' for q in native)
    assert sum(q['same']=='0' for q in native)==22
    for tag in ('all','sole'):
        photos=[q for rev in ('0','1') for q in rows(screens/f'hair-{tag}-{rev}.csv')]
        assert len(photos)==12
        print('hair',tag,median(float(q['change']) for q in photos))
    for stage in ('msc','direct'):
        g=[q for i in range(2,6) for q in rows(screens/f'gather-{i}.csv') if q['stage']==stage]
        assert len(g)==8
        print('gather',stage,'median',median(float(q['delta']) for q in g),'wins',sum(float(q['delta'])<0 for q in g))
    total=0;summary=[];controls=[]
    for h,keys in labels.items():
        for stage in ('msc','direct'):
            folder=screens/(h+'-'+stage)
            for lab in keys:
                for n in (1,256):
                    rawrows=rows(folder/f'{lab}-{n}-samples.csv')
                    assert len(rawrows)==(4 if n==1 else 8)
                    assert all(z['err290']==z['err292']==z['overlaps']=='0' for z in rawrows)
                    total+=len(rawrows)
            for arm in ('sole','split','all'):
                obs=[q for lab in keys for q in rows(folder/f'{lab}-effects.csv') if q['tag']==arm]
                assert len(obs)==len(keys)*2
                v=[float(q['delta']) for q in obs]
                summary.append([h,stage,arm,len(v),median(v),min(v),max(v),sum(x<0 for x in v)])
                if arm=='split':continue
                area=screens/f'double-{h}-{stage}-{arm}'
                data=[q for label in scenarios[h] for q in rows(area/f'{label}-effects.csv')]
                assert len(data)==4
                pool=[float(q['pooled']) for q in data]
                checks=[median(abs(float(q[k])) for q in data) for k in ('repacked','duplicate')]
                control=[h,stage,arm,median(pool),min(pool),max(pool),sum(x<0 for x in pool),*checks]
                print(h[:4],stage,arm,*[round(x,3) for x in control[3:]])
                controls.append(control)
    assert total==264
    save(screens/'resolve-summary.csv','hash stage variant panels median minimum maximum wins',summary,mode)
    save(screens/'double-summary.csv','hash stage variant median minimum maximum wins input_control edited_control',controls,mode)
if __name__=='__main__':rollup(sys.argv[1])
