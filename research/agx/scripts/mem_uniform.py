"""Read the same four uniform words in a permuted order, through each preload path."""
from mem_far import *
def perm(n,base,kind,delta=1):
    indices=[base+delta*int(q) for q in n]
    s='out[i]=uint4('+','.join('x['+str(j)+']' for j in indices)+');'
    def readout(i,b):yield 16*i,b''.join(b[4*j:4*j+4] for j in indices)
    t=source(s,kind+' const uint *x','device uint4 *out')
    return Example(f'perm-{kind[0]}-{base}-{delta}-{n}',t,readout)
def jobs():
    for kind in ['constant','device']:
        for v in itertools.permutations('0123'):yield perm(''.join(v),4,kind)
        for base in [5,6,397,460]:
            for n in ('0123','2103'):yield perm(n,base,kind)
        for delta in (2,3,4,8,15,16,31,32,63,64,65,81,127):
            for n in ('0123','2103'):yield perm(n,4,kind,delta)
def inspect(task):
    data=[]
    for e in jobs():
        d=sections(e);p=d['prefix'];q=d['main'];b=d['__GPU_METADATA']
        z=[(i,q[i]>>4,q[i+1]) for i in range(0,len(q)-3,2) if q[i]&15==11 and q[i+2:i+4]==b'\1\x08']
        data.append([e.name,sha(p),sha(q),sha(b),len(p),len(q),json.dumps(z),json.dumps([entry(b,t) for t in records(b)])])
    save(logs/'uniform-moves.csv','name prefix main metadata plen mlen moves records',data,task)
    for route in 'cd':
        group=[v for v in data if v[0][5]==route]
        print(route,Counter((s[4],s[5],len(json.loads(s[6]))) for s in group))
if __name__=='__main__':
    task=sys.argv[1]
    generate(task,'uniform',jobs())
    inspect(task)
