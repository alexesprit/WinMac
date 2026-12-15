"""Controlled device and constant buffer forms. Compile and strictly replay the feasibility host."""
from corpus import a,base,extract
import sys,subprocess as sp,re,struct,itertools,os,random,csv,hashlib,json
from pathlib import Path
from collections import Counter,defaultdict
dest=a/'memory';logs=base/'raw/memory'
for d in (dest,logs):d.mkdir(exist_ok=True)
exe=dest/'probe'
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.read_bytes()).hexdigest()
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(p,cols,data,task):
    keys=cols.split()
    assert all(len(x)==len(keys) for x in data)
    if task=='run':
        with p.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(keys);w.writerows(data)
    assert read(p)==[dict(zip(keys,map(str,x))) for x in data]
def build(task):
    src=a/'probe.m';body=src.read_text()
    assert 'MTLPipelineOptionFailOnBinaryArchiveMiss' in body and '64*3*sizeof(float)' in body
    body=body.replace('64*3*sizeof(float)','65536').replace('64*8*sizeof(uint32_t)','65536')
    body=body[:body.index('        float *values =')]+'''        check(fread(input.contents, 1, input.length, stdin)==input.length, @"input", nil);
'''+body[body.index('        memset(output.contents'):]
    f=exe.with_suffix('.m')
    if task=='run':
        f.write_text(body)
        sp.run(['xcrun','clang','-O2','-fobjc-arc','-framework','Foundation','-framework','Metal',f,'-o',exe],check=True)
    assert body==f.read_text()
    raw=[b''.join(struct.pack('<I',(i*0x25a9f1d7+0x41987355)&0xffffffff) for i in range(16384)),
         random.Random(2081).randbytes(65536)]
    for i,b in enumerate(raw):
        p=dest/('input'+str(i))
        if task=='run':p.write_bytes(b)
        assert p.read_bytes()==b
    save(logs/'host.csv','base modified binary first second',[[sha(src),sha(f),sha(exe),*map(sha,raw)]],task)
def source(body,spelling='device const uint *x',output='device uint *out',extra=''):
    return f'''#include <metal_stdlib>
using namespace metal;
kernel void test({spelling} [[buffer(0)]], {output} [[buffer(1)]],
                 uint i [[thread_position_in_grid]], ushort lane [[thread_index_in_simdgroup]]{extra}) {{
    {body}
}}
'''
class Example:
    def __init__(self,name,text,readout):
        self.name=name;self.text=text;self.readout=readout
    def path(self,suffix):return dest/(self.name+'.'+suffix)
    def oracle(self,data):
        buf=bytearray(b'\xcc'*65536)
        touched=set()
        for i in range(64):
            for offset,b in self.readout(i,data):
                assert 0<=offset<=len(buf)-len(b)
                for k in range(offset,offset+len(b)):
                    assert k not in touched
                    touched.add(k)
                buf[offset:offset+len(b)]=b
        assert touched
        return bytes(buf)
def inputs(j):return (dest/('input'+str(j))).read_bytes()
def execute(ex,archive,mode,j,output):
    data=inputs(j)
    r=sp.run([exe,ex.path('metal'),'test','0',archive,mode],input=data,capture_output=True,timeout=25)
    if r.returncode:
        output.with_suffix('.error').write_bytes(r.stderr)
        raise RuntimeError((ex.name,r.returncode,r.stderr.decode()[-600:]))
    output.write_bytes(r.stdout)
def exact(output,ex,j):
    ref=ex.oracle(inputs(j));out=output.read_bytes()
    if out!=ref:raise ValueError((ex.name,j,len(out),[(i,x,y) for i,(x,y) in enumerate(zip(ref,out)) if x!=y][:12]))
    return sha(out)
def generate(task,key,examples):
    record=[]
    for ex in examples:
        m=ex.path('metal');arc=ex.path('archive')
        if task=='run':
            if m.exists():assert m.read_text()==ex.text
            else:m.write_text(ex.text)
        assert m.read_text()==ex.text
        hashes=[]
        for j in (0,1):
            o=ex.path(str(j)+'.out')
            if task=='run' and not o.exists():execute(ex,arc,'write' if not j else 'load',j,o)
            hashes.append(exact(o,ex,j))
        if task=='run' and not ex.path('bin').exists():extract(arc)
        body=ex.path('bin').read_bytes()
        obj=ex.path('obj')
        assert body and obj.read_bytes().count(body)==1 and arc.read_bytes().count(body)==1
        record.append([ex.name,len(body),sha(m),sha(arc),sha(obj),sha(body),*hashes])
        print(ex.name,len(body),sha(body)[:10],flush=True)
    save(logs/(key+'.csv'),'name size source archive object main one two',record,task)
def gather(n,step,bias,kind='device',style='scalar'):
    # A scalar pointer, scalar access pattern. The output layout is deliberately fixed.
    s='uint4 v=uint4(0);'
    if style=='scalar':
        for j in range(n):s+=f'v[{j}]=x[i*{step}+{bias+j}];'
    elif style=='vector':
        assert n==4 and step%4==bias%4==0
        s+=f'v=x[i*{step//4}+{bias//4}];'
    s+='out[i]=v;'
    t=source(s,kind+' const '+('uint4' if style=='vector' else 'uint')+' *x','device uint4 *out')
    def cpu(i,b):
        m=4*(step*i+bias)
        assert 0<=m<=len(b)-4*n
        yield (16*i,b[m:m+4*n]+bytes(16-4*n))
    return Example(f'{kind[0]}{style[0]}{n}-{step}-{bias}',t,cpu)
def panel():
    for n in [1,2,3,4]:
        for step in (0,1,4,5):yield gather(n,step,0)
    for step in (0,1,4,5):
        for n in (1,4):yield gather(n,step,397)
    for n in (1,2,3,4):
        for step in (0,4):yield gather(n,step,0,'constant')
    for step,bias in ((0,0),(0,460),(4,0),(4,400)):
        yield gather(4,step,bias,'device','vector')
    yield gather(4,4,400);yield gather(1,0,460)
if __name__=='__main__':
    task,*steps=sys.argv[1:]
    for action in steps:
        if action=='build':build(task)
        elif action=='panel':generate(task,'panel',panel())
        else:raise ValueError(action)
