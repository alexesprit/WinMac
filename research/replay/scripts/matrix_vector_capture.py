"""Compare earlier rooted dumps and expose segment and wave boundaries."""
from matrix_fixtures import library,cc,FunctionType
from matrix_vectors import *
def chunks(path):
    z=path.read_bytes()
    assert z[:4]==b'DXBC'
    at=lambda i:int.from_bytes(z[i:i+4],'little')
    out={}
    for i in range(at(28)):
        p=at(32+i*4)
        out[z[p:p+4]]=z[p+8:p+8+at(p+4)]
    return out

def setup_capture(task,tag):
    out=data/tag;logs=raw/tag
    if task=='run':
        for p in (out,logs):p.mkdir(exist_ok=True)
    items=[];lookup={};summary=[]
    for i,h in enumerate(vectors):
        p=out/(h+'-capture.dxil')
        assign(task,p,(reports/'dumps'/(h+'.compute.dxil')).read_bytes())
        items.append([p.stem,'',len(p.read_bytes()),sha(p)])
        lookup[i,'capture']=p.with_suffix('.metallib')
    save(logs/'programs.csv','hash input length dxil',items,task)
    FunctionType(cc.build.__code__,dict(cc.build.__globals__,local=out,record=logs))(task)
    library(task,out,logs,items)
    for i,h in enumerate(vectors):
        refs=[]
        for key in ('capture','current','fp16'):
            path=(out if key=='capture'else data/'cases1')/(h+'-'+key+'.dxil')
            d=chunks(path);refs.append(d[b'RTS0'])
            s=path.with_suffix('.dxil.dis').read_text()
            t=path.with_suffix('.ll').read_text()
            summary.append([h,key,path.stat().st_size,hashlib.sha256(refs[-1]).hexdigest(),
                       s.count('call float @dx.op.waveActiveOp.f32('),
                       sum('@air.simd_sum.f32' in x and 'call 'in x for x in t.splitlines()),
                       t.count('call void @air.wg.barrier('),t.count('call void @air.fence_texture_buffer'),
                       t.count(', -8192')])
        assert len(set(refs))==1
    save(logs/'layout.csv','hash name bytes root waves sums barriers tex trim',summary,task)
    return lookup
def plan():
    case=[]
    for h in range(3):
        ks=[4,32,64,96,124,128,132,192,256,384,388,512]if h==1 else [256,512]
        for k in ks:
            s=(k-1)//256
            for mode in [0,1,2,3,4,5,6,7,8,10]:
                for flag in (0,1):
                    case.append([h,k,32,s,mode,[7,73][flag],flag,0,1])
    return case
if __name__=='__main__':
    task,tag,label,*extra=sys.argv[1:];locations(task)
    lookup=setup_capture(task,tag)
    if label!='build':
        run_fixtures(task,label,plan(),['current','fp16','capture'],lookup,build=bool(extra))
