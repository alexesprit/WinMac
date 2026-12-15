"""Nonvolatile, no-alias immutable load controls. Either keep or remove the single device fence."""
import meta_ordered as o
from meta_ordered import *
from archive_ir import ir
from shutil import which
def panel_pure(size,name):
    if name in ('pure','free'):
        return [name+'-'+s for s in panel(size,'normal')]
    return panel(size,name)
def variants(size,name):
    if name[:5] not in ('pure-','free-'):return variant(size,name)
    kind,layout=name.split('-')
    key,s=variant(size,layout)
    assert s.count('volatile')==1
    s=s.replace('volatile ','')
    if kind=='free':
        assert s.count('threadgroup_barrier')==1
        s=s.replace('threadgroup_barrier(mem_flags::mem_device);\n','')
    return kind+'-'+key,s
def profile(mode):
    observations=[]
    for kind in ['normal','narrow','pure','free']:
        for size in sizes:
            for name in panel_pure(size,kind):
                key,_=variants(size,name)
                src=m/(key+'.archive')
                ll=src.with_suffix('.ll')
                if mode=='run' and not ll.exists():ir(src)
                text=ll.read_text()
                code=text[text.index('entry:'):text.index('ret void')]
                volatile=code.count('load volatile ')
                loads=code.count(' load ')
                fences=code.count('barrier')
                hashs=code.count(' xor ')
                begin=code.index(' xor ')
                before=code[:begin].count(' load ')
                assert hashs==size and fences==int(kind!='free') and (volatile==size if kind in ['normal','narrow'] else volatile==0)
                observations.append([kind,size,name,key,loads,volatile,hashs,before,fences,int('barrier' in code[:begin]),
                                     sha(ll),sha(src.with_suffix('.bin'))])
    save(c.raw/'schedule-ir.csv','panel size layout key loads volatile hashes before_xor barriers barrier_first ir main',observations,mode)
    print(len(observations),'AIR controls')
def setup():
    c.panel=panel_pure;c.variant=variants
if __name__=='__main__':
    setup()
    if sys.argv[1]=='profile':
        o.install();profile(sys.argv[2])
    else:o.run(sys.argv[1:])
