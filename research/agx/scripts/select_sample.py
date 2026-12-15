"""Differential direct sampler selection with a 16-way two-input oracle."""
from sampler_class import *
from types import FunctionType
import sampler_class
lab=a/'selector';logs=root/'agx/raw/selector'
for f in lab,logs:f.mkdir(exist_ok=True)
run_case=FunctionType(datarow.__code__,dict(vars(sampler_class),samples=lab,results=logs))
types0=('sample','gather','compare')
def host_for(what):return lab/('depth' if what=='compare' else 'color')
def setup0(task):
    records=[]
    for op in ['sample','compare']:
        text=tool.with_suffix('.m').read_text()
        m='            [encoder setTexture:image atIndex:0];'
        text=text.replace(m,m+'\n'+(root/'agx/src/selector.inc').read_text())
        text=text.replace('64*12*sizeof(float)','64*18*sizeof(float)')
        if op=='compare':
            text='#define WITH_DEPTH 1\n'+text
            text=text.replace('MTLPixelFormatRGBA16Float','MTLPixelFormatDepth32Float')
            text=text.replace('td.storageMode=MTLStorageModeShared','td.storageMode=MTLStorageModePrivate')
            text=text[:text.index('            __fp16 data')]+(root/'agx/src/selector_depth.inc').read_text()+text[text.index('            memset(output.contents'):]
        exe=host_for(op);src=exe.with_suffix('.m')
        if task=='run' and not exe.exists():
            src.write_text(text)
            sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
        assert src.read_text()==text
        records.append([op,sha(src),sha(exe)])
    save(logs/'hosts.csv','kind source exe',records,task)
bias=[17,-23,-11,28,35,-20,22,-40,53,-34,38,-29,42,50,-18,45]
def output(op,bindings):
    b=bytearray(b'\xcc'*(2*18*256))
    for t in range(2):
        for j,x in enumerate(bindings):
            mode=x>>(2*t)&3
            for i in range(64):
                raw0=i+bias[j];p=raw0%128
                q=[max(0,min(raw0,63)),raw0%64,p if p<64 else 127-p,raw0 if 0<=raw0<64 else None][mode]
                z=0 if q is None else ((q*29+17)%64 if t else (q*13+13)%64 if op=='compare' else q)+1
                v=int(z>=32) if op=='compare' else z
                struct.pack_into('<f',b,(18*t+j)*256+4*i,v)
    return bytes(b)
def pattern(op,slots,order=None,keep=None):
    if order is None:order=slots
    if keep is None:keep=sorted(slots)
    assert len(set(keep))==len(keep) and all(x in range(16) for x in keep)
    assert set(slots).issubset(set(keep)) and set(order).issubset(set(keep))
    tex='depth2d' if op=='compare' else 'texture2d'
    args=[f'{tex}<float> im [[texture(0)]]','device float *out [[buffer(1)]]','uint i [[thread_position_in_grid]]']
    args.extend(f'sampler s{k} [[sampler({k})]]' for k in keep)
    lines=['#include <metal_stdlib>','using namespace metal;','kernel void test('+','.join(args)+') {']
    for j,x in enumerate(order):
        uv=f'float2((float(i)+({bias[j]+.75}f))/64.0f,0.5f)'
        expr={'sample':f'im.sample(s{x},{uv},level(0.0f)).x',
              'gather':f'im.gather(s{x},{uv}).x','compare':f'im.sample_compare(s{x},{uv},0.5f,level(0.0f))'}[op]
        lines.append(f'    out[i+{j*64}u]={expr};')
    return '\n'.join(lines+['}',''])
def detect(main):
    # Calibration candidates only. Later edits require a specific controlled site.
    for j in range(0,len(main)-7,2):
        if main[j]&15==15 and main[j+1] in (12,13):
            yield j,main[j:j+8].hex(),main[j+5]&15
def test(task,op,name,order,keep):
    key=op+'-'+name
    text=pattern(op,order,order,keep)
    r=run_case(task,key,text,output(op,order),host_for(op))
    main=(lab/(key+'.bin')).read_bytes()
    hits=list(detect(main))
    print(key,len(order),len(main),[v[2] for v in hits],flush=True)
    return [op,name,json.dumps(order),json.dumps(keep),*r,json.dumps(hits)]
def pilot():
    for op in types0:
        for name,order in [('first',[0]),('last',[15]),('sparse',[1,4,10,15]),('dense',[0,1,2,3]),
                           ('switched',[3,2,1,0]),('eight',list(range(8))),('full',list(range(16)))]:
            yield op,name,order,sorted(order)
def compile_group(task,group,jobs):
    data=[]
    for params in jobs:data.append(test(task,*params))
    save(logs/(group+'.csv'),'op label order keep '+heading+' candidates',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:
        if step=='build':setup0(task)
        elif step=='pilot':compile_group(task,step,pilot())
        else:raise ValueError(step)
