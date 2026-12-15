"""Independent pressure cases. Freeze the detector and expected counts first."""
from subword_template import *
from types import FunctionType
reserved=(205,226,231,232,234,235,237,238,241,243,244,267,270,271,275,276,277,278,283,286,290,292,299,305,307,
          318,322,331,339,355,360,371,373,379,380,381,398,410,418,430,458,478,497,509,513,517,544,575,639,700)
alternate=(224,240,248,249,250,251,252,254,255,256,257,264,272,279,288,296,302,313,320,345,368,374,376,380,416,448,479,512)
def tags(variant):
    return {'low':reserved,'high':alternate,'short':alternate}[variant]
def cases_for(variant):
    assert not set(reserved)&set(training)
    for (name,src,f),c in zip(pressure(False,{'uint':[],'ushort':tags(variant)}),tags(variant)):
        if variant=='low':yield c,name,src,f;continue
        assert src.count('ushort(x[')==c
        if variant=='high':
            src=src.replace('+i]);','+i]>>16);')
            assert src.count('>>16')==c
        else:
            src=src.replace('volatile uint *x','volatile ushort *x')
            assert 'volatile ushort *x' in src
        def oracle(i,c=c):
            q=i+12345
            for j in reversed(range(c)):
                ix=j*64+i
                u=val(ix)>>16 if variant=='high' else (val(ix//2)>>(16*(ix%2)))&65535
                q=((q^u)*16777619)&0xffffffff
            return q
        yield c,variant+'-'+name,src,oracle
def proof(mode):
    path=sub/'predictions.csv'
    obs=[]
    for group in ('low','high','short'):
        for c,name,src,oracle in cases_for(group):
            slots=max(c-248,0)
            obs.append([group,c,name,hashlib.sha256(src.encode()).hexdigest(),slots,16*((2*slots+15)//16),sha(sub/'contexts.csv')])
    if mode=='freeze':assert not path.exists()
    save(path,'group count key source slots frame model',obs,'run' if mode=='freeze' else 'audit')
    print(len(obs),'predictions',flush=True)
def batch(mode,group):
    proof('audit')
    out=[];results=[];relaxed=[]
    for c,name,s,f in cases_for(group):
        out.append(dispatch(mode,name,s,f))
        def lookup(_):return (m/(name+'.bin')).read_bytes()
        def meta(_):return fields(m/(name+'.obj'))
        run=FunctionType(evaluate.__code__,dict(vars(sys.modules[evaluate.__module__]),data=lookup,fields=meta))
        if not recurrence(lookup(c)):
            # Do not infer order when the recurrence marker does not transfer.
            print('missing alignment',group,c,flush=True)
            def absent(_):return [-1]
            run=FunctionType(evaluate.__code__,dict(run.__globals__,recurrence=absent))
        results.append(run(c,strict))
        relaxed.append(run(c,expanded))
        if mode=='run':print(name,*results[-1],flush=True)
    save(sub/(group+'-outputs.csv'),header,out,mode)
    for tag,records in [('exact',results),('broad',relaxed)]:
        save(sub/f'{tag}-{group}.csv','count slots frame expected multiplies w4 w8 r4 r8 individual missing excess overlap order valid',records,mode)
        print(group,tag,len(records),Counter((z[2]==z[3],z[-1]) for z in records),
              'total misses and excesses',sum(z[10] for z in records),sum(z[11] for z in records),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='freeze':proof('freeze')
    else:
        for group in sys.argv[2:]:batch(sys.argv[1],group)
