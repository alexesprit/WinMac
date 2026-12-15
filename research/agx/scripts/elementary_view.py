"""Only two observed 10-byte G17S layouts. No inferred stream framing.
Do not interpret a source slot without the entry load and liveness context.
"""
from dataclasses import dataclass
code={'exp':0xa5,'log':0xa4,'rsqrt':0xa3,'recip':0xa1}
@dataclass(frozen=True)
class Region:
    pc:int
    function:str
    component:int
    pattern:str
def emit(op,slot,layout):
    assert slot in range(4)
    exp=op in ('log','exp')
    source=(10 if exp else 24)+((16 if exp else 32)*(slot>>1))
    if layout=='saved':first,end=63,[18,16,0]
    elif layout=='vector':first,end=[47,55,39,55][slot],[2+8*(slot>>1),48,0]
    else:raise ValueError(layout)
    return bytes([first,(slot&1)*2,4,source,34,32,code[op],*end])
patterns={emit(op,i,m):(op,i,m) for op in code for i in range(4) for m in ('saved','vector')}
assert len(patterns)==32
def regions(body):
    for i in range(0,len(body)-9,2):
        if body[i+5]!=32 or body[i+2]!=4:continue
        row=patterns.get(body[i:i+10])
        if row:yield Region(i,*row)
def groups(body):
    hits={v.pc:v for v in regions(body)}
    for i,h in hits.items():
        if h.component or h.pattern!='vector':continue
        seq=[hits.get(i+10*k) for k in range(4)]
        if all(t and t.pattern=='vector' and t.component==j for j,t in enumerate(seq)):
            yield tuple(seq)
