"""Measure repeated accesses to one field of a fixed table. No inter-thread data flow."""
from table_launch import *
class Instance(Example):
    def path(self,suffix):return out/(self.name+'.'+suffix)
construct=FunctionType(generate.__code__,dict(vars(mem_case),execute=bh.heap_exec,logs=notes))
amounts=[2,8,24]
scopes=['none','tg','dev','simd']
arms=['device','constant','flag','cached']
def sequence(n,m,tag):
    assert tag in ['device','constant','cached']
    src='device' if tag=='cached' else tag
    expr='ptr' if tag=='cached' else 't.ref'
    fence={'none':'threadgroup_barrier(mem_flags::mem_none);','tg':'threadgroup_barrier(mem_flags::mem_threadgroup);',
           'dev':'threadgroup_barrier(mem_flags::mem_device);','simd':'simdgroup_barrier(mem_flags::mem_device);','plain':''}[m]
    t='device const uint *ptr=t.ref;\n    ' if tag=='cached' else ''
    t+='uint h=i+17u;\n    '
    t+=('\n    '+fence+'\n    ').join(f'h=h*16777619u^{expr}[(i+{320*j}u)&8191u];' for j in range(n))
    code=source(t+'\n    out[i]=h;',src+' const Table &t').replace('kernel void','struct Table {uint words[1024];device const uint *ref;};\nkernel void')
    def cpu(i,b):
        v=i+17
        for j in range(n):
            off=128+((i+320*j)&8191)
            v=(v*16777619 & 0xffffffff)^struct.unpack_from('<I',b,4*off)[0]
        yield 4*i,struct.pack('<I',v)
    return Instance(f'walk-{m}-{n}-{tag}',code,cpu)
def case(n,m,k):
    if k=='flag':return result(sequence(n,m,'device'),'annotated')
    return sequence(n,m,k)
def fixtures(task,levels=amounts,modes=scopes):
    construct(task,'repeat',[sequence(n,m,k) for n in levels for m in modes for k in ['device','constant','cached']])
def annotation(t):
    ld=pointer(t)
    assert len(ld)>=2 and len({q.split(' = ')[1] for q in ld})==1 and '!invariant.load' not in t
    i=max(map(int,re.findall(r'^!(\d+) =',t,re.M)))+1
    for row in ld:t=t.replace(row+'\n',row+f', !invariant.load !{i}\n')
    return t+f'!{i} = !{{}}\n'
def build_repeat(task,levels=amounts,modes=scopes):
    data=[]
    for n in levels:
        for m in modes:
            src=case(n,m,'device');r=case(n,m,'flag')
            for tag in ['device','constant','cached']:
                e=case(n,m,tag);b,t=ba.original(task,e)
                assert len(pointer(t))==(n if tag=='device' else 1),(e.name,len(pointer(t)))
                assert t.count('tail call void @air.')==n-1
                for i in (0,1):assert sha(e.path(f'{i}.out'))==sha(src.path(f'{i}.out'))
                data.append([n,m,tag,len(pointer(t)),t.count('!invariant.load'),sha(b),sha(e.path('ll'))])
            t=annotation(src.path('ll').read_text())
            if task=='run' and not r.path('metallib').exists():
                ba.ballot.flat(out/src.name,out/r.name,t)
            actual=r.path('ll').read_text()
            assert actual==ba.render(ba.unwrap(r.path('metallib').read_bytes()))==opt(t,'function(dce)')
            assert len(pointer(actual))==actual.count('!invariant.load')==n
            assert blocks(r.path('metallib'))==blocks(src.path('metallib'))
            data.append([n,m,'flag',len(pointer(actual)),actual.count('!invariant.load'),sha(r.path('metallib')),sha(r.path('ll'))])
    save(notes/'repeat-ir.csv','count scope variant loads flags lib ir',data,task)
def check_repeat(task,levels=amounts,modes=scopes):
    data=[]
    for n in levels:
        for m in modes:
            r=case(n,m,'flag');h=play(task,r)
            for k in arms:
                e=case(n,m,k);z=sections(e);b=z['main'];md=z['__GPU_METADATA']
                ptrs=b.count(bytes.fromhex('0f000300380c10a0010000000010'))
                with_bit=sum(bool(x[4]&128) for _,x in observed(b))
                for i in (0,1):assert exact(e.path(f'{i}.out'),e,i)==h[i+2]
                data.append([n,m,k,sha(e.path('archive')),len(b),len(z['prefix']),*meta.decode(md)[:4],ptrs,with_bit,
                            sha(b),sha(z['prefix']),sha(md),*h[2:]])
            print(n,m,[(v[2],v[4],v[10],v[11],v[12][:6]) for v in data[-4:]],flush=True)
    save(notes/'repeat-native.csv','count scope variant archive main_size prefix_size f0 f1 f3 f14 pointer_candidate indirect_candidate main prefix md first second',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'source':fixtures,'ir':build_repeat,'load':check_repeat}[step](task)
