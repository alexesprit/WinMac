"""Constant samplers with exactly representable samples and independent address rules."""
from library_path import *
from library_reopen import program_pairs as pp
import itertools
samples=folder/'sampler';results=raw/'sampler'
for d in (samples,results):d.mkdir(exist_ok=True)
tool=samples/'sample'
modes=dict(e='clamp_to_edge',r='repeat',m='mirrored_repeat',z='clamp_to_zero')
filters=dict(n='nearest',l='linear')
codes=[x+y for x in modes for y in filters]
def sampler(code):
    addr,filt=code
    return f'coord::normalized, address::{modes[addr]}, filter::{filters[filt]}'
def shader(tags,offsets):
    assert len(tags)==len(offsets)<=10
    parts=['#include <metal_stdlib>','using namespace metal;',
            'kernel void test(texture2d<float> im [[texture(0)]],device float *out [[buffer(1)]],uint i [[thread_position_in_grid]]) {']
    for j,(tag,bias) in enumerate(zip(tags,offsets)):
        parts+=['    constexpr sampler s'+str(j)+'('+sampler(tag)+');',
                f'    out[i+{64*j}]=im.sample(s{j},float2((float(i)+({bias+.75}f))/64.0f,0.5f),level(0.0f)).x;']
    return '\n'.join(parts+['}',''])
def exact(tags,offsets):
    def value(k,x,t):
        if k=='e':x=max(0,min(x,63))
        if k=='z' and not 0<=x<64:return 0
        if k=='r':x%=64
        if k=='m':
            x%=128
            if x>=64:x=127-x
        assert 0<=x<64
        return (x if not t else (x*29+17)%64)+1
    expected=bytearray([204]*6144)
    for t in (0,1):
        for j,((addr,filt),bias) in enumerate(zip(tags,offsets)):
            for i in range(64):
                a=value(addr,i+bias,t)
                x=a if filt=='n' else .75*a+.25*value(addr,i+bias+1,t)
                struct.pack_into('<f',expected,3072*t+256*j+4*i,x)
    return bytes(expected)
def setup(task):
    b=(a/'probe.m').read_text()
    src=b[:b.index('        id<MTLBuffer> input')]+(root/'agx/src/library_sample.inc').read_text()
    p=tool.with_suffix('.m')
    if task=='run' and not tool.exists():
        p.write_text(src)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',p,'-o',tool],check=True)
    assert p.read_text()==src
    save(results/'host.csv','source executable',[[sha(p),sha(tool)]],task)
def check(data,expected,id0):
    assert len(data)==len(expected)
    if data!=expected:
        ix=next(i for i in range(0,len(data),4) if data[i:i+4]!=expected[i:i+4])
        raise ValueError(id0,ix,struct.unpack_from('<f',data,ix),struct.unpack_from('<f',expected,ix))
def run(task,name,tags,offsets):
    s=shader(tags,offsets)
    q=samples/(name+'.metal')
    if task=='run' and not q.exists():q.write_text(s)
    assert q.read_text()==s
    p=q.with_suffix('.archive');ref=exact(tags,offsets)
    for mode in ('write','load'):
        key=name+'-'+mode
        status,b,log=execute(task,key,[q,'test','0',p,mode],results,tool)
        assert not status,log[:510]
        check(b,ref,key)
    if task=='run' and not p.with_suffix('.obj').exists():extract(p)
    z=pp.info(p.with_suffix('.obj'))
    assert p.read_bytes().count(z['obj'])==1
    entries=[]
    for offset,bits,symbol in z['relocs']:
        entries.append([offset,bits,symbol.decode(),z['__TEXT'][offset:offset+12].hex()])
    return [name,'-'.join(tags),','.join(map(str,offsets)),sha(q),sha(p),digest(b),len(z['main']),len(z['prefix']),len(entries),
            json.dumps(entries),*[digest(z[k]) for k in ['main','prefix','__GPU_METADATA','obj']]]
def candidates(key):
    if key=='one':
        for tag in codes:yield 'one-'+tag,[tag],[17]
    if key=='two':
        for x,y in itertools.permutations(['en','rn','ml','zl'],2):
            yield f'two-{x}-{y}',[x,y],[17,-23]
def collect(task,key):
    data=[]
    for name,tags,offsets in candidates(key):
        data.append(run(task,name,tags,offsets))
        x=data[-1]
        print(name,x[6],x[7],x[8],x[10][:7],x[11][:7],x[12][:7],flush=True)
    save(results/(key+'.csv'),'key tags bias source archive output bytes pre count relocs main prefix md obj',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='build':setup(task)
        else:collect(task,step)
