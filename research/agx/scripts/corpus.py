from pathlib import Path
import sys,subprocess as sp,struct,hashlib,os,operator,functools,json
base=Path(__file__).resolve().parents[1]
a=base/'artifacts'
dest=a/'corpus';dest.mkdir(exist_ok=True)
template=(base/'src/probe.metal').read_text()
cases={}
def add(name,expr,f,pre=''):
    cases[name]=(pre+'\n    out[8*i]='+expr+';', [int(f(i))&0xffffffff for i in range(64)])
def bits(f,half=False):return int.from_bytes(struct.pack('<e' if half else '<f',f),'little')
for source,prefix in [('u','r'),('(i+1u)','g')]:
    for op,fn in [('sum',operator.add),('min',min),('max',max),('xor',operator.xor),('or',operator.or_),('and',operator.and_)]:
        add(prefix+op,f'simd_{op}({source})',lambda i:functools.reduce(fn,range((i&32)+1,(i&32)+33)))
    for offset in [1,2,3,4,7,8,15,16,31]:
        add(prefix+'xor'+str(offset),f'simd_shuffle({source},ushort(lane^{offset}))',lambda i:(i^offset)+1)
    for offset in [0,1,2,7,15,31]:
        add(prefix+'sh'+str(offset),f'simd_shuffle({source},ushort({offset}))',lambda i:(i&32)+offset+1)
    for mask in [1,2,4,8,16]:
        add(prefix+'vote'+str(mask),f'uint(ulong(simd_ballot(({source}&{mask})!=0)))',lambda i:sum(1<<k for k in range(32) if (k+1)&mask))
    for scan in ['inclusive','exclusive']:
        add(prefix+scan,f'simd_prefix_{scan}_sum({source})',lambda i:sum(range((i&32)+1,i+1+(scan=='inclusive'))))
for op,fn in [('sum',sum),('min',min),('max',max)]:
    add('float'+op,f'as_type<uint>(simd_{op}(a))',lambda i:bits(fn(range((i&32)+1,(i&32)+33))))
for h in [False,True]:
    for name,expr,fun in [('add','a+b',lambda a:a+2),('sub','a-b',lambda a:a-2),('mul','a*b',lambda a:a*2),('fma','fma(a,b,c)',lambda a:a*2+3),('fms','fma(a,b,-c)',lambda a:a*2-3),('neg','fma(-a,b,c)',lambda a:-a*2+3)]:
        if h:expr=expr.replace('a,b','h,j').replace('c','k') if 'fma' in expr else expr.replace('a','h').replace('b','j')
        add(('h' if h else 'f')+name,'as_type<'+('ushort' if h else 'uint')+'>('+expr+')',lambda i:bits(fun(i+1),h))
for op,fn in [('&',operator.and_),('|',operator.or_),('^',operator.xor),('+',operator.add),('-',operator.sub),('*',operator.mul)]:
    add('i'+fn.__name__.strip('_'),'u'+op+'v',lambda i:fn(i+1,2))
for k in [1,2,3,7,16,31]:
    add('shift'+str(k),f'u<<{k}',lambda i:(i+1)<<k)
for k in [0,1,2]:
    add('load'+str(k),f'as_type<uint>(x[3*i+{k}])',lambda i:bits([i+1,2,3][k]))
    add('store'+str(k),'u',lambda i:i+1)
    body,values=cases['store'+str(k)]
    cases['store'+str(k)]=(body.replace('8*i',f'8*i+{k}'),values)
for k in [1,2,8,32,33]:
    add('tg'+str(k),f'tmp[(i+{k})&63]',lambda i:((i+k)&63)+1,'tmp[i]=u; threadgroup_barrier(mem_flags::mem_threadgroup);')
for flag in ['mem_none','mem_threadgroup','mem_device']:
    add(flag,'u',lambda i:i+1,f'threadgroup_barrier(mem_flags::{flag});')
for k in [1,2,3]:
    add('loop'+str(k),'u',lambda i:((i+1)^(2 if (i+1)%2 else 0)) if (i+1)&k else i+1,
        f'if(u&{k}){{for(uint n=0;n<uint(a);n++)u^=uint(x[3*n+1]);}}')
add('cvt','as_type<ushort>(h)',lambda i:bits(i+1,True))
add('ftou','u',lambda i:i+1)
add('utof','as_type<uint>(float(i))',lambda i:bits(i))
for count in [1,2,4,8]:
    # Disjoint scratch arrays. Each stage consumes the preceding cross-SIMD result.
    body=''.join(f'threadgroup uint buf{r}[64]; buf{r}[i]=u; threadgroup_barrier(mem_flags::mem_threadgroup); u=buf{r}[(i+33)&63];\n' for r in range(count))
    add('steps'+str(count),'u',lambda i:((i+33*count)&63)+1,body)
for n in [5,9,19,30]:
    add('lane'+str(n),f'simd_shuffle(u,ushort({n}))',lambda i:(i&32)+n+1)
    add('mask'+str(n),f'simd_shuffle(u,ushort(lane^{n}))',lambda i:(i^n)+1)
def run(name,archive,mode,expected):
    output=sp.check_output([a/'probe',dest/(name+'.metal'),'test','0',archive,mode])
    archive.with_suffix('.out').write_bytes(output)
    off=int(expected[-1]) if expected.startswith('store') else 0
    want=[0xcccccccc]*512;want[off::8]=cases[expected][1]
    got=struct.unpack('<512I',output)
    assert list(got)==want,(name,expected,[(k,x,y) for k,(x,y) in enumerate(zip(got,want)) if x!=y][:4])
def extract(arc):
    tool=a/'study/controlled/metal-archive-extractor'
    obj=arc.with_suffix('.obj');raw=arc.with_suffix('.bin')
    sp.run([tool,'--extract-compute',obj,arc],check=True)
    sp.run([tool,'--extract-main-shader',raw,obj],check=True)
    return raw.read_bytes()
if __name__=='__main__':
    for name,(body,values) in cases.items():
        if sys.argv[1:] and name not in sys.argv[1:]:continue
        src=dest/(name+'.metal');src.write_text(template.replace('// BODY',body))
        arc=dest/(name+'.archive')
        run(name,arc,'write',name)
        raw=extract(arc)
        print(name,len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
