"""Separate texture-directory evidence from sampler-directory evidence."""
from select_follow import *
target=lab/'tex128'
def build_tex(task):
    x=driver('sample',0).with_suffix('.m').read_text()
    x=x[:x.index('        id<MTLTexture> image=')]+x[x.index('        id<MTLBuffer> output='):]
    x=x[:x.index('            __fp16 data')]+x[x.index('            memset(output.contents'):]
    x=x.replace('            [encoder setTexture:image atIndex:0];',(root/'agx/src/selector_textures.inc').read_text())
    src=target.with_suffix('.m')
    if task=='run' and not target.exists():
        src.write_text(x)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',target],check=True)
    assert src.read_text()==x
    save(logs/'tex-host.csv','source exe',[[sha(src),sha(target)]],task)
def shader_tex(op,order,samplers=None,keep=None):
    if samplers is None:samplers=[0]*len(order)
    if keep is None:keep=sorted(set(order))
    x=msl(op,0,samplers,sorted(set(samplers)))
    x=x.replace('texture2d<float> im [[texture(0)]]',','.join(f'texture2d<float> im{j} [[texture({j})]]' for j in keep))
    assert x.count('=im.')==len(order)
    for k in order:x=x.replace('=im.',f'=im{k}.',1)
    ref=bytearray(model(op,samplers))
    for j,slot in enumerate(order):
        assert slot in keep and slot in range(128)
        for t in range(2):
            off=(18*t+j)*256
            vals=struct.unpack_from('<64f',ref,off)
            for i,r in enumerate(vals):
                raw0=i+bias[j]
                if (samplers[j]>>(2*t))&3==3 and not 0<=raw0<64:assert r==0
                else:struct.pack_into('<f',ref,off+i*4,r+slot*8)
    return x,bytes(ref)
def tex_cases():
    for op in ('sample','gather'):
        for k in [0,15,31,32,63,64,95,96,127]:
            yield op,'slot'+str(k),[k]
        for size in [4,16]:
            seq=list(range(size))
            yield op,'dense'+str(size),seq
            yield op,'back'+str(size),seq[::-1]
            yield op,'spread'+str(size),[j*127//(size-1) for j in seq]
        yield op,'upper',[64,65,66,67]
        yield op,'mix',[3,32,67,101]
def indirectories(b):
    root,=struct.unpack_from('<I',b)
    h,_=table(b,root)
    child=h[0]+struct.unpack_from('<I',b,h[0])[0]
    f,end=table(b,child)
    result={}
    for k,offset in f.items():
        to=min([p for p in f.values() if p>offset]+[end])
        result[k]=b[offset:to].hex()
    return result
def test_tex(task,jobs,group):
    data=[]
    for op,label,o in jobs:
        key='tex-'+op+'-'+label
        code,ref=shader_tex(op,o)
        r=run_case(task,key,code,ref,target)
        z=info(key);b=z['__GPU_LD_MD']
        fields=indirectories(b)
        hits=list(detect_more(z['main']))
        print(key,len(z['main']),{k:v for k,v in fields.items() if 8<=k<=15},[w for j,w,s in hits][:2],flush=True)
        data.append([op,label,json.dumps(o),*r,json.dumps(fields),json.dumps(hits)])
    save(logs/(group+'.csv'),'op label order '+heading+' fields windows',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    build_tex(task)
    test_tex(task,tex_cases(),'textures')
