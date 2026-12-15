"""Read identical live scalar values repeatedly after a single set of volatile loads."""
from meta_trials import pressure
from spills import *
def compute(size,reps,order,perm=None,small=False):
    if perm is None:perm={}
    out=[0xcccccccc]*512
    for i in range(64):
        q=i+12345
        data=[val(64*j+i)&(65535 if small else 0xffffffff) for j in range(size)]
        for p in range(reps):
            js=range(size) if order=='alternate' and p%2 else reversed(range(size))
            for j in js:
                t=perm.get((p,j),j)
                q=(q^(data[t] if t!=-1 else 0))*0x01000193&0xffffffff
        out[8*i]=q
    return tuple(out)
def repeated(size,reps,order='same',small=False):
    base='live-'+('ushort' if small else 'uint')+'-'+str(size)
    key=f'read{reps}-{order}-{base}'
    seed=(m/(base+'.metal')).read_text()
    start=seed.index('q=(q^');end=seed.index('out[8*i]')
    block=seed[start:end].splitlines()
    assert len(block)==size and block[0].startswith('q=(q^uint(v'+str(size-1)+')')
    if reps>1:
        extra=''.join('threadgroup_barrier(mem_flags::mem_device);\n'+'\n'.join(block[::-1] if order=='alternate' and j%2 else block)+'\n' for j in range(1,reps))
        seed=seed[:end]+extra+seed[end:]
    vals=compute(size,reps,order,small=small)
    return key,seed,lambda i:vals[i*8]
def suite(group):
    if group=='pilot':
        for z in [144,160,192,224]:
            for count,order in [(2,'same'),(3,'same'),(2,'alternate')]:
                yield z,count,order,False
def run(mode,group):
    data=[]
    for args in suite(group):
        key,src,fn=repeated(*args)
        row=dispatch(mode,key,src,fn)
        x=(m/(key+'.bin')).read_bytes()
        ext=list(samples(x,'r'));writes=list(samples(x,'w'))
        print(key,row[5],row[8],len(writes),len(ext),collections.Counter(k[8:10] for _,k,v in ext),flush=True)
        data.append(row)
    save(n/('reuse-'+group+'.csv'),header,data,mode)
if __name__=='__main__':run(*sys.argv[1:])
