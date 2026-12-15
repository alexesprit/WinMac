"""Use the same byte offsets in separate constant operands. Synthetic ABI control only."""
from bank_case import *
primary=[249,250,256,288]
methods=['base','device','tail','half','lead','tail-d','lead-d','spill']
def split(n,mode):
    if mode=='base':return example(n)
    if mode=='device':return example(n,region='device')
    initial=example(n)
    assert n>=224
    boundary={'tail':n-8,'lead':8,'half':n//2,'tail-d':n-8,'lead-d':8,'spill':224}.get(mode)
    if boundary is None:raise ValueError(mode)
    # Metal buffer 3 sees precisely the same bytes of the input beginning at +768.
    # The two buffer views are read-only. No data is copied or permuted.
    t=initial.text
    kind='device const' if mode.endswith('-d') else 'constant'
    t=t.replace('[[buffer(2)]])','[[buffer(2)]], '+kind+' uint *y [[buffer(3)]])')
    for i in range(n):
        if (i<boundary if mode.startswith('lead') else i>=boundary):
            old='x['+str(512+i)+']'
            assert t.count(old)==1
            t=t.replace(old,'y['+str(512+i-3*64)+']')
    assert t.count('16777619u')==n
    return Example(f'bank-split-{mode}-{n}',t,initial.readout)
def series(task,numbers,modes,key):
    examples={(n,k):split(n,k) for n in numbers for k in modes}
    builder(task,'split-'+key,list(examples.values()))
    data=[]
    for (n,mode),e in examples.items():
        orig=example(n)
        for i in [0,1]:assert sha(e.path(str(i)+'.out'))==sha(orig.path(str(i)+'.out'))
        t=sections(e);b=t['__GPU_METADATA']
        items=[entry(b,z) for z in records(b)]
        f0,f1,f3,f14,*_=meta.decode(b)
        words=[sum(q[2] for q in items if q[:2]==(5,k)) for k in (0,2,3)]
        data.append([n,mode,e.name,f0,f1,f3,f14,len(t['prefix']),len(t['main']),*words,json.dumps(items),sha(t['main']),sha(t['prefix'])])
        print(n,mode,*data[-1][3:12],flush=True)
    save(logs/('split-'+key+'-view.csv'),
         'count mode name f0 f1 f3 f14 prefix main primary root tail items mainhash prefixhash',data,task)
if __name__=='__main__':
    series(sys.argv[1],primary,methods,'pilot')
