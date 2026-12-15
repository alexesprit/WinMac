"""Independent store displacements after fixing the recognizer."""
from fpview import regions
from fma_fields import *
def hold(extra=False):
    for n,body,f in itertools.chain(cases(),cases(True)):
        if n[0]=='f' and n not in ('f0122','fs0121','fs1013','fs2222'):continue
        if n[0]=='h' and n not in ('h0210','hs0123','hs0000','hs1102','hs2221','hs1200','hs2020','hs2121','hs2213','hs2100','h2010','hs0100'):continue
        new=(2,3) if n[1]=='s' else (2,3,5,6,7)
        for k in (new if extra else (1,4)):
            def check(i,*args,f=f,k=k):return [0xcccccccc]*k+f(i,*args)
            yield f'hold{k}'+n,body.replace('8*i',f'8*i+{k}'),check
def audit(extra=False,displaced=False):
    tag='extra' if extra else 'adjusted' if displaced else 'hold'
    with (base/'raw'/f'fpview-{tag}.csv').open('w') as fp:
        w=csv.writer(fp)
        w.writerow('program status offset length'.split())
        for name,*_ in hold(extra):
            result=list(regions(raw(name),displaced))
            if not result:
                w.writerow([name,'unrecognized',0,0]);continue
            if len(result)!=1 or result[0].expr()!=truth(name):
                w.writerow([name,'wrong',result[0].offset,result[0].length]);continue
            end=result[0].offset+result[0].length
            b=raw(name)
            assert b[end+1]+((b[end+3]&32)>>3)==int(name[4])
            assert b[:end]==raw(name[5:])[:end] and b[end+6:]==raw(name[5:])[end+6:]
            w.writerow([name,'ok',result[0].offset,result[0].length])
if __name__=='__main__':
    if '--run' in sys.argv:generate(hold(),label='fma-displaced')
    audit()
    audit(displaced=True)
    if '--extra' in sys.argv:generate(hold(True),label='fma-extra')
    if '--extra' in sys.argv or (out/'hold2f0122.bin').exists():audit(True,True)
