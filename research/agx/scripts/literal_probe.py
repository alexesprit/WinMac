"""Are the bytes at a sampler relocation compatible with a plain uint literal?"""
from sampler_probe import *
import corpus
cases=folder/'literal';reports=raw/'literal'
for f in (cases,reports):f.mkdir(exist_ok=True)
def program(op,k):
    constant=f'0x{k:08x}u'
    lhs={'mov':'X','xor':'u^X','add':'u+X','and':'u&X','select':'(u&1) ? X : v',
         'two':'X;out[8*i+1]=0x51bd2307u','pair':'X;out[8*i+1]=0x73f6db82u;out[8*i+2]=u'}
    source=corpus.template.replace('// BODY','out[8*i]='+lhs[op].replace('X',constant)+';')
    v=[0xcccccccc]*512
    for t in range(1,65):
        j=8*(t-1)
        v[j]={'mov':k,'xor':t^k,'add':t+k,'and':t&k,'select':k if t&1 else 2,'two':k,'pair':k}[op]&0xffffffff
        if op=='two':v[j+1]=0x51bd2307
        if op=='pair':v[j+1:j+3]=[0x73f6db82,t]
    return source,struct.pack('<512I',*v)
def label(op,k):return op+f'-{k:08x}'
def run_case(task,op,k):
    text,ref=program(op,k)
    key=label(op,k);src=cases/(key+'.metal');archive=cases/(key+'.archive')
    if task=='run' and not src.exists():src.write_text(text)
    assert src.read_text()==text
    for mode in ('write','load'):
        status,out,log=execute(task,key+'-'+mode,[src,'test','0',archive,mode],reports,a/'probe')
        assert not status,log[:342]
        check(out,ref,key)
    if task=='run' and not archive.with_suffix('.obj').exists():extract(archive)
    x=pp.info(archive.with_suffix('.obj'))
    assert archive.read_bytes().count(x['obj'])==1
    n=len(x['prefix'])
    data=x['__TEXT']
    where=data.find(struct.pack('<I',k))
    window=data[max(0,where-6):where+7].hex() if where>=0 else ''
    print(key,n,len(x['main']),where,window,flush=True)
    return [key,op,k,sha(src),sha(archive),digest(ref),n,len(x['main']),digest(x['prefix']),digest(x['main']),where,window]
def pilot():
    for op in ('mov','two','pair','xor','add','select'):
        for k in (0,32,0x24861357,0x7254bd08):yield op,k
def process(task,group,jobs):
    data=[]
    for o,k in jobs:data.append(run_case(task,o,k))
    save(reports/(group+'.csv'),'key op value source archive result pre bytes prefix main found window',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    process(task,'pilot',pilot())
