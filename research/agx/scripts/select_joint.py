"""Predict the complete main from sampler and texture permutations independently."""
from select_texture import *
def jobs_joint():
    for op in ['sample','gather']:
        slots=list(range(16))
        for bit in [1,2,4,8]:
            yield op,'xor'+str(bit),[k^bit for k in slots],[0]*16
        yield op,'dual',slots,slots
        yield op,'bothrev',slots[::-1],slots[::-1]
        yield op,'affine',[(k*3+1)%16 for k in slots],[(k*13+3)%16 for k in slots]
        yield op,'gaps',[((k*9+7)%16)*8+2 for k in slots],[(k*7+11)%16 for k in slots]
        yield op,'reuse',[30,2,99,34]*4,[1,12,3,7,12,12,6,1]*2
        yield op,'repeat',[72]*16,slots[::-1]
def modify(base,images,states):
    text=bytearray(base)
    hits=list(detect_more(text))
    assert len(hits)==len(images)==len(states)==16
    for idx,(pc,w,k) in enumerate(hits):
        x=sorted(set(images)).index(images[idx]);s=sorted(set(states)).index(states[idx])
        assert k==0 and ((text[pc+5]>>3)&14 | (text[pc+6]>>3)&1)==idx
        text[pc+5]=(text[pc+5]&128)|(x>>1)<<4|s
        text[pc+6]=(text[pc+6]&247)|(x&1)<<3
    return bytes(text)
def forecast(task):
    data=[]
    for op,label,images,states in jobs_joint():
        key='joint-'+op+'-'+label
        if task=='run' and not (logs/'joint-plan.csv').exists():assert not (lab/(key+'.obj')).exists()
        z=info('tex-'+op+'-dense16')
        code,ref=shader_tex(op,images,states)
        result=modify(z['main'],images,states)
        data.append([key,json.dumps(images),json.dumps(states),digest(result),digest(z['prefix']),digest(ref),digest(code.encode())])
    save(logs/'joint-plan.csv','key images states main prefix output source',data,task)
def textures(b):
    f=indirectories(b)
    return sum(int.from_bytes(bytes.fromhex(f.get(i,'00'))[:8],'little')<<(64*(i-9)) for i in (9,10))
def measure(task):
    data=[]
    for (op,label,images,states),old in zip(jobs_joint(),rows(logs/'joint-plan.csv'),strict=True):
        key='joint-'+op+'-'+label
        code,ref=shader_tex(op,images,states)
        assert key==old['key'] and digest(ref)==old['output'] and digest(code.encode())==old['source']
        r=run_case(task,key,code,ref,target)
        z=info(key);b=z['__GPU_LD_MD']
        sm=directory(b)[2];tm=textures(b)
        assert tm==sum(1<<i for i in set(images)) and sm==sum(1<<i for i in set(states))
        ok=int(digest(z['main'])==old['main']);pre=int(digest(z['prefix'])==old['prefix'])
        print(key,len(z['main']),ok,pre,flush=True)
        data.append([op,label,tm,sm,ok,pre,*r])
    save(logs/'joint.csv','op label textures samplers same_main same_pre '+heading,data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='plan':forecast(task)
        elif step=='test':
            forecast('audit')
            measure(task)
        else:raise ValueError(step)
