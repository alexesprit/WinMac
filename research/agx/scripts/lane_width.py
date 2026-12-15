"""Compare native records with controlled element stride and result width."""
from lane_field import *
def vector(axis,width,step,source_kind='v',bias=0):
    assert width<=4 and step>0 and bias>=0
    typ='uint'
    if source_kind=='v':
        assert width<=step and step in (1,2,4) and bias==0
        if step>1:typ+=str(step)
        loads=[f'x[g.{axis}]'+(f'[{j}]' if step>1 else '') for j in range(width)]
    else:
        assert source_kind=='s'
        loads=[f'x[{step}*g.{axis}+{bias+j}]' for j in range(width)]
    body='out[i+64]=uint4(g,i);threadgroup_barrier(mem_flags::mem_device);'
    body+='out[i]=uint4('+','.join(loads+['0']*(4-width))+');'
    t=shader(body,typ)
    def cpu(i,b):
        yield 16*(i+64),struct.pack('<4I',*coords(i),i)
        m=4*(coords(i)['xyz'.index(axis)]*step+bias)
        yield 16*i,b[m:m+4*width]+bytes(16-4*width)
    return Example(f'w-{source_kind}-{width}-{step}-{bias}-{axis}',t,cpu)
def training_set():
    for n in (1,2,4):
        for w in range(1,n+1):
            for c in 'xyz':yield vector(c,w,n)
    for st,bias in [(1,0),(2,0),(4,0),(4,397)]:
        for w in range(1,5):
            if st==1 and w==1:continue
            for c in 'xyz':yield vector(c,w,st,'s',bias)
def windows(b):
    return [(i,b[i:i+8]) for i in range(0,len(b)-7,2) if b[i]&15==15 and b[i+1:i+3]==b'\x00\x03']
def details(task,key,group):
    rows=[]
    for e in group:
        b=sections(e)['main']
        parts=windows(b)
        rows.append([e.name,len(b),b[:12].hex(),len(parts),' '.join(x.hex() for _,x in parts),json.dumps([i for i,_ in parts])])
    save(logs/f'{key}-windows.csv','name bytes head count words positions',rows,task)
    save(logs/f'{key}-pairs.csv','left right count differences fields',pairs(group),task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    builder(task,'grid-width',training_set())
    details(task,'grid-width',list(training_set()))
