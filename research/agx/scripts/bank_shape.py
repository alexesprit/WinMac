"""Change constant packing or usage without changing the count or buffer ABI."""
from bank_lib import *
def vary(n,key):
    if key in ('early','late','empty'):return example(n,position=key)
    if key=='spaced':return example(n,stride=4)
    if key=='odd':return example(n,bias=513)
    x=example(n)
    assert key in ['vec2','vec4','root2','preload']
    if key.startswith('vec'):
        w=int(key[-1])
        s=x.text.replace('constant const uint *x',f'constant const uint{w} *x')
        s=re.sub(r'x\[(\d+)\]',lambda m:f'x[{int(m[1])//w}][{int(m[1])%w}]',s)
    elif key=='root2':
        s=x.text.replace('constant uint *root','constant uint2 *root').replace('root[8]','root[4].x').replace('root[9]','root[4].y')
    else:
        # Reverse textual input definitions independently of the multiply/XOR fold.
        s=x.text
        for j in range(n):s=s.replace('x['+str(512+j)+']',f'z{j}')
        a=s.index('    uint v')
        s=s[:a]+''.join(f'    uint z{j}=x[{512+j}];\n' for j in reversed(range(n)))+s[a:]
    return Example(f'bank-{key}-{n}',s,x.readout)
sizes=[64,244,248,249,250,251,256]
shapes=['early','late','empty','spaced','odd','vec2','vec4','root2','preload']
def measure(task):
    programs={(n,key):vary(n,key) for n in sizes for key in shapes}
    builder(task,'packing',list(programs.values()))
    data=[]
    for (n,key),e in programs.items():
        z=sections(e);b=z['__GPU_METADATA'];d=sections(example(n))
        identical=all(sha(example(n).path(f'{i}.out'))==sha(e.path(f'{i}.out')) for i in [0,1])
        assert identical==(key in ['vec2','vec4','root2','preload'])
        _,s=original(task,e)
        m=[entry(b,t) for t in records(b)]
        row=[n,key,e.name,int(identical),*meta.decode(b)[:4],len(z['prefix']),len(z['main']),int(z['main']==d['main']),
             int(z['prefix']==d['prefix']),int(b==d['__GPU_METADATA']),
             *[sum(r[2] for r in m if r[:2]==(5,t)) for t in (0,2)],s.count(' load '),s.count(' load <'),sha(e.path('ll'))]
        data.append(row)
        print(n,key,*row[4:17],flush=True)
    save(logs/'bank-shape.csv','words layout name same_output f0 f1 f3 f14 prefix main same_m same_p same_md data root loads vectors air',data,task)
if __name__=='__main__':measure(sys.argv[1])
