"""Four-way intact dispatch through the existing six- and eight-sampler drivers."""
from upper_native import *
from types import FunctionType
from statistics import median
import shutil
sys.path.insert(0,str(root/'msc/scripts'))
import prefix_device as pdev,coeff_both as both
api=pdev.replay
sibling=next(h for h in pdev.hashes() if h.startswith('2302'))
labels={focus:['uneven','off','first','eight','other','once'],sibling:['lit-uneven','lit-off','early-uneven','late-uneven','lit-eight']}
class Redirect:
    def __init__(self,d):self.d=d
    def __truediv__(self,name):
        if name.startswith('libraries-'):return self.d/name
        return api.atlas/name
def admission(mode,h,label,n,d):
    assert label in labels[h] and n in (1,256)
    if h==focus:
        for k in ('typed_inputs.hpp',h+'.slots',h+'.ops'):
            assert sha(api.home/k)==sha(api.atlas/k)
        proof=both.prepare(label,n);cpu=both.loc/proof[0]
    else:
        proof=pdev.admit(h,label,n)
        q,=[z for z in rows(pdev.dest/f'host-{label}-{n}.csv') if z['hash']==h]
        assert list(q.values())==[h,*map(str,proof)]
        cpu=pdev.dest/proof[0]
    assert proof[1]==n and api.resources(h)[1]==api.layout(h)
    copy=d/cpu.name
    if mode=='run':copy.mkdir(exist_ok=True)
    for k in ['input.cfg','ref-290.bin','ref-292.bin','ref-294.bin']:
        if mode=='run' and not (copy/k).exists():shutil.copyfile(cpu/k,copy/k)
        assert sha(copy/k)==sha(cpu/k)
    return proof
def submit(mode,h,stage,label,n,d,order,proof):
    libs={tag:scene(h,stage,tag) for tag in plans(h)}
    assert len(libs)==4
    env=dict(vars(api),atlas=Redirect(d),pool=lambda _:libs,ledger=d,admit_multi=lambda *_:[proof])
    result=FunctionType(api.submit.__code__,env)(mode,h,label,n,order)
    assert all(row[7]==sha(d/proof[0]/'ref-290.bin') and row[10]==sha(d/proof[0]/'ref-292.bin') for row in result)
    return result
def compare(mode,h,stage,label,n):
    dst=screens/(h+'-'+stage)
    if mode=='run':dst.mkdir(exist_ok=True)
    proof=admission(mode,h,label,n,dst)
    recs=[];effects=[]
    for order in (['check'] if n==1 else ['a','b']):
        result=submit(mode,h,stage,label,n,dst,order,proof)
        assert len(result)==4
        recs.extend([[order,*z] for z in result])
        if n==1:continue
        p=dst/result[0][0]
        names=json.loads((p/'run.json').read_text())['libs']
        rec=rows(p/'device.csv')
        buckets={k:[] for k in names}
        for q in rec:
            if int(q['trial']):buckets[names[int(q['index'])]].append(float(q['us']))
        assert all(len(y)==11 for y in buckets.values())
        ref=buckets['copy']
        for key in names:
            alt=buckets[key]
            change=[100*(a/b-1) for a,b in zip(alt,ref)]
            effects.append([h,stage,label,order,key,median(ref),median(alt),round(median(change),4),sum(v<0 for v in change)])
    header=['order']+api.typed_device.fields[:14 if n==1 else None]
    save(dst/f'{label}-{n}-samples.csv',' '.join(header),recs,mode)
    if effects:save(dst/f'{label}-effects.csv','hash stage label order tag reference_us time_us delta wins',effects,mode)
    print(h[:4],stage,label,n,len(recs),[q[-2] for q in effects if q[4]!='copy'],flush=True)
if __name__=='__main__':
    mode,action=sys.argv[1:3]
    for h,cases0 in labels.items():
        for label in cases0:
            if action=='pilot' and (h!=focus or label!='uneven'):continue
            if action=='rest' and h==focus and label=='uneven':continue
            for n in (1,256):
                for s in ('msc','direct'):compare(mode,h,s,label,n)
