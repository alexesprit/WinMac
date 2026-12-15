"""Small, bounds-checked view of observed AGX compute object tables.
Field numbers are positional observations. No general schema is implied."""
from cohort import *
from corpus import extract
m=a/'meta';n=r/'meta'
for path in m,n:path.mkdir(exist_ok=True)
def table(b,k=0):
    def get(t,pos):
        assert pos>=0 and pos+struct.calcsize(t)<=len(b)
        return struct.unpack_from('<'+t,b,pos)[0]
    start=k+get('I',k);vt=start-get('i',start)
    end=vt+get('H',vt);size=get('H',vt+2)
    assert vt>=0 and vt+4<=end<=len(b) and end%2==0 and start+size<=len(b)
    fields={}
    for index,p in enumerate(range(vt+4,end,2)):
        off=get('H',p)
        if off:
            assert 4<=off<size
            fields[index]=start+off
    assert len(fields)==len(set(fields.values()))
    return fields
def numeric(b,t,k):
    if k not in t:return 0
    p=t[k]
    assert p+4<=len(b) and not any(p<q<p+4 for q in t.values())
    return struct.unpack_from('<I',b,p)[0]
cols='f0 f1 f3 f14 f28 f31 f41 side2'
def decode(b):
    t=table(b);v=table(b,t[0]);s=table(b,t[3])
    return [numeric(b,v,k) for k in (0,1,3,14,28,31,41)]+[numeric(b,s,2)]
def fields(p):return decode(info(p)['__GPU_METADATA'])
def source_host():
    s=(a/'probe.m').read_text()
    s=s[:s.index('        float *values =')] + '''        uint32_t *values = input.contents;
        for (uint32_t j=0;j<65536;++j) {
            uint32_t u=(j+37u)*747796405u+2891336453u;
            u=((u>>((u>>28u)+4u))^u)*277803737u;
            values[j]=(u>>22u)^u;
        }
        fprintf(stderr,"limits,%lu,%lu,%lu\\n",state.threadExecutionWidth,
           state.maxTotalThreadsPerThreadgroup,state.staticThreadgroupMemoryLength);
''' +s[s.index('        memset(output.contents'):]
    return s.replace('64*3*sizeof(float)','65536*sizeof(uint32_t)')
def build():
    src=m/'host.m';src.write_text(source_host())
    sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',m/'host'],check=True)
def val(i):
    assert 0<=i<65536
    u=((i+37)*747796405+2891336453)&0xffffffff
    u=(((u>>((u>>28)+4))^u)*277803737)&0xffffffff
    return (u>>22)^u
def kernel(code,kind='uint',attribute=''):
    return '''#include <metal_stdlib>
using namespace metal;
kernel void test(device const '''+kind+''' *x [[buffer(0)]],device uint *out [[buffer(1)]],
                 uint i [[thread_position_in_grid]]''' + attribute + ''') {
''' +code+'''
}
'''
def dispatch(mode,stem,src,model):
    assert (m/'host.m').read_text()==source_host()
    q=m/(stem+'.metal');arc=m/(stem+'.archive');obj=m/(stem+'.obj')
    stream=n/(stem+'.out');log=n/(stem+'.log');manifest=n/(stem+'.json')
    if mode=='run' and not manifest.exists():
        q.write_text(src)
        paths=[m/'host',q,'test','0',arc,'write']
        with log.open('w') as err,stream.open('wb') as out:
            sp.run(paths,stdout=out,stderr=err,timeout=90,check=True)
        extract(arc)
        manifest.write_text(json.dumps(dict(cmd=list(map(str,paths)),files={str(x):sha(x) for x in
              [m/'host.m',q,arc,obj,obj.with_suffix('.bin'),stream,log]}),indent=2))
    rec=json.loads(manifest.read_text())
    assert q.read_text()==src and all(sha(Path(p))==v for p,v in rec['files'].items())
    lim,=[v.split(',') for v in log.read_text().splitlines() if v.startswith('limits,')]
    width,maxthreads,shared=map(int,lim[1:])
    assert width==32 and maxthreads>=64
    want=[0xcccccccc]*512
    for i in range(64):
        t=model(i);t=t if isinstance(t,list) else [t]
        assert 0<len(t)<=8
        want[8*i:8*i+len(t)]=[v&0xffffffff for v in t]
    got=struct.unpack('<512I',stream.read_bytes())
    assert tuple(want)==got,(stem,[(i,x,y) for i,(x,y) in enumerate(zip(want,got)) if x!=y][:4])
    return [stem,width,maxthreads,shared,obj.with_suffix('.bin').stat().st_size,*fields(obj),sha(obj.with_suffix('.bin')),sha(stream)]
header='key width maximum shared bytes '+cols+' body output'
if __name__=='__main__':
    assert sys.argv[1]=='build'
    build()
