"""Alternate original, edit, unmodified reserialization and the same edit."""
from upper_resolve import *
from math import sqrt
scenarios={focus:('uneven','first'),sibling:('lit-uneven','late-uneven')}
def submit_pair(mode,h,stage,tag,label,n,d,order,proof):
    libs={'original':lib(h,stage),'edit0':scene(h,stage,tag),
          'copy':scene(h,stage,'copy'),'edit1':scene(h,stage,tag)}
    assert identify(libs['original'])==identify(libs['copy'])
    env=dict(vars(api),atlas=Redirect(d),pool=lambda _:libs,ledger=d,admit_multi=lambda *_:[proof])
    res=FunctionType(api.submit.__code__,env)(mode,h,label,n,order)
    assert len(res)==4 and all(row[7]==sha(d/proof[0]/'ref-290.bin') and row[10]==sha(d/proof[0]/'ref-292.bin') for row in res)
    return res
def one(mode,h,stage,tag,label):
    d=screens/f'double-{h}-{stage}-{tag}'
    if mode=='run':d.mkdir(exist_ok=True)
    samples=[]
    for n,order in [(1,'check'),(256,'a'),(256,'b')]:
        proof=admission(mode,h,label,n,d)
        output=submit_pair(mode,h,stage,tag,label,n,d,order,proof)
        if n==1:continue
        folder=d/output[0][0]
        keys=json.loads((folder/'run.json').read_text())['libs']
        seq=rows(folder/'device.csv')
        vals={key:[float(q['us']) for q in seq if int(q['trial']) and keys[int(q['index'])]==key] for key in keys}
        assert all(len(v)==11 for v in vals.values())
        a,x,b,y=[vals[k] for k in ['original','edit0','copy','edit1']]
        rate=lambda z:round(median(100*(v-1) for v in z),4)
        q=[h,stage,label,tag,order,*[median(v) for v in (a,x,b,y)],
           rate(sqrt((j*l)/(i*k)) for i,j,k,l in zip(a,x,b,y)),rate(k/i for i,k in zip(a,b)),rate(l/j for j,l in zip(x,y)),
           sha(folder/'device.csv')]
        samples.append(q)
        print(h[:4],stage,label,tag,order,*q[9:12],flush=True)
    save(d/f'{label}-effects.csv','hash stage case tag order original edit0 copy edit1 pooled repacked duplicate digest',samples,mode)
def batch(mode,which):
    assert which in ('pilot','rest','all')
    for h in (focus,sibling):
        for label in scenarios[h]:
            for stage in ('msc','direct'):
                for tag in ('sole','all'):
                    pilot=h==focus and label=='uneven' and stage=='msc' and tag=='all'
                    if which=='all' or pilot==(which=='pilot'):one(mode,h,stage,tag,label)
if __name__=='__main__':batch(*sys.argv[1:])
