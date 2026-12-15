"""Use a guard or shared synchronization point for live, distinguishable coordinates."""
from lane_case import *
orders=['vxyz','xvyz','xyvz','xyzv']
def live(axis,order,when,kind='device'):
    e=scalar(axis,order)
    marker='uint v='
    before=dict(guard='if(i<59){',bar='out[i+64]=uint4(g,i);threadgroup_barrier(mem_flags::mem_device);')
    text=e.text.replace('device const uint *x',kind+' const uint *x').replace(marker,before[when]+marker)
    if when=='guard':text+='}\n'
    def cpu(i,b):
        if when=='bar':
            yield 16*(i+64),struct.pack('<4I',*coords(i),i)
        elif i>=59:return
        yield from e.readout(i,b)
    return Example(f'{when}-{kind[0]}-{order}-{axis}',text,cpu)
def guarded():
    for when in ('guard','bar'):
        for order in orders:
            for c in 'xyz':yield live(c,order,when)
def pairs(family):
    rows=[]
    for l,r in itertools.combinations(family,2):
        if l.name[:-1]!=r.name[:-1]:continue
        x=sections(l);y=sections(r)
        a=x['main'];b=y['main']
        if len(a)!=len(b):continue
        changes=diff(a,b)
        areas=sorted(k for k in x if x[k]!=y[k])
        rows.append([l.name,r.name,len(changes),json.dumps(changes),json.dumps(areas)])
    return rows
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    builder(task,'grid-live',guarded())
    rows=pairs(guarded())
    save(logs/'grid-pairs.csv','left right count differences fields',rows,task)
    print(Counter(r[2] for r in rows))
