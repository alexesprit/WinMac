from corpus import *
groups=['rsum rmin rmax rand ror rxor rinclusive rexclusive','gsum gmin gmax gand gor gxor ginclusive gexclusive','floatsum floatmin floatmax','fadd fsub fmul','hadd hsub hmul','ffma ffms fneg','hfma hfms hneg','iand ior ixor iadd isub imul','tg1 tg2 tg8 tg32 tg33','load0 load1 load2','store0 store1 store2','loop1 loop2 loop3','mem_none mem_threadgroup mem_device ftou']
for prefix in ['rxor','gxor','rsh','gsh','rvote','gvote','shift']:
    groups.append(' '.join(k for k in cases if k.startswith(prefix) and k[len(prefix):].isdigit()))
def raw(name):return (dest/(name+'.bin')).read_bytes()
def diff(x,y):return [i for i,(u,v) in enumerate(zip(x,y)) if u!=v]
if __name__=='__main__':
    for g in groups:
        first,*rest=g.split()
        x=raw(first)
        print(first,len(x),end=' ')
        for name in rest:
            y=raw(name)
            print(name+':'+(str(len(y))+'B' if len(x)!=len(y) else ','.join(f'{i}:{x[i]:02x}>{y[i]:02x}' for i in diff(x,y)[:6])),end=' ')
        print()
