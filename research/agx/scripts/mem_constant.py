"""Isolate the prefix from the identical archived main of constant-index reads."""
from mem_case import *
import program_pairs as pp
def sections(ex):return pp.info(ex.path('obj'))
def prefix(ex):return sections(ex)['prefix']
def diff(x,y):
    assert len(x)==len(y)
    return [[i,l,r] for i,(l,r) in enumerate(zip(x,y)) if l!=r]
basis=[1<<k for k in range(14)]
def training():
    for bias in basis:yield gather(1,0,bias)
def study(task):
    src=gather(1,0,0)
    initial=sections(src)
    data=[]
    for i,e in enumerate(training()):
        r=sections(e);a0=initial['prefix'];b=r['prefix']
        changes=diff(a0,b) if len(a0)==len(b) else []
        direct=int(initial['main']==r['main'])
        print(i,e.name,direct,len(b),changes[:6],flush=True)
        data.append([i,e.name,direct,len(b),json.dumps(changes),sha(b),sha(r['main'])])
    save(logs/'prefix-bits.csv','bit name same_main size changes prefix main',data,task)
if __name__=='__main__':
    task=sys.argv[1]
    generate(task,'basis',training())
    study(task)
