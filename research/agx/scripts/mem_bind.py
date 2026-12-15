"""Test item fields with independent bound offsets. Inputs are never GPU addresses."""
from mem_swap import *
import mem_case,mem_swap
from types import FunctionType
multi=dest/'bind-probe'
slots=(0,2,3,5,12,21,29)
def prepare(task):
    body=exe.with_suffix('.m').read_text()
    marker='        [encoder setBuffer:output offset:0 atIndex:1];'
    assert body.count(marker)==1
    lines=[f'        [encoder setBuffer:input offset:{256*k} atIndex:{k}];' for k in slots if k>0]
    s=body.replace(marker,marker+'\n'+'\n'.join(lines))
    src=multi.with_suffix('.m')
    if task=='run':
        src.write_text(s)
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',src,'-o',multi],check=True)
    assert src.read_text()==s
    save(logs/'bind-host.csv','base source exe',[[sha(exe.with_suffix('.m')),sha(src),sha(multi)]],task)
def record(k,pos,n):
    base0=gather(n,0,pos,'constant')
    t=base0.text.replace('buffer(0)',f'buffer({k})')
    def reference(i,b):yield from base0.readout(i,b[256*k:])
    return Example(f'bind-{k}-{pos}-{n}',t,reference)
def configs():
    for k in slots:
        for pos,n in [(8,2),(9,2),(398,1),(460,2),(460,4)]:yield record(k,pos,n)
caller=FunctionType(execute.__code__,dict(vars(mem_case),exe=multi))
builder=FunctionType(generate.__code__,dict(vars(mem_case),execute=caller))
substitute=FunctionType(exchange.__code__,dict(vars(mem_swap),execute=caller),argdefs=exchange.__defaults__)
def analyze(task):
    data=[]
    for ex in configs():
        _,k,p,n=ex.name.split('-')
        a0=sections(ex)
        b=a0['__GPU_METADATA']
        q,r=literal(b)
        src=sections(record(2,int(p),int(n)))
        changed=[f for f in src if src[f]!=a0[f]]
        x=src['__GPU_METADATA']
        changes=diff(x,b) if len(x)==len(b) else []
        data.append([ex.name,k,p,n,*r,sha(a0['main']),sha(a0['prefix']),len(b),json.dumps(changed),json.dumps(changes)])
        if p=='8':print(ex.name,r,changed,changes[:4])
    save(logs/'bindings.csv','name binding word count type a b c d main prefix size changed bytes',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for action in steps:
        if action=='build':prepare(task)
        if action=='compile':builder(task,'bind',configs())
        if action=='analyze':analyze(task)
