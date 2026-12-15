"""Compare pressure, group sync, fast math, and narrow results under two binding orders."""
from select_layout import *
from select_apply import swap,head
def build_driver(task,op,variant):
    base=driver(op,0)
    if variant!='fast':return base
    dest=lab/(base.name+'-fast')
    src=dest.with_suffix('.m')
    text=base.with_suffix('.m').read_text().replace('MTLMathModeSafe','MTLMathModeFast')
    if task=='run' and not dest.exists():
        src.write_text(text)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',dest],check=True)
    assert src.read_text()==text
    return dest
def variant_code(op,variant,order):
    text=msl(op,0,order,sorted(order))
    if variant=='fast':return text
    if variant=='half':return text.replace('texture2d<float>','texture2d<half>')
    if variant=='barrier':
        return text.replace(') {\n',') {\n    threadgroup_barrier(mem_flags::mem_device);\n').replace('}\n','    threadgroup_barrier(mem_flags::mem_device);\n}\n')
    if variant=='private':
        return text.replace(') {\n',') {\n    threadgroup float q[64];\n    q[i]=float(i^1u);\n    threadgroup_barrier(mem_flags::mem_threadgroup);\n    i=uint(q[i^1u]);\n')
    if variant=='pressure':
        prefix,body=text.split(') {\n')
        samples=body.rstrip('}\n').splitlines()
        temp=''.join('    float f'+str(j)+'='+line.split('=')[1]+'\n' for j,line in enumerate(samples))
        temp+='    threadgroup_barrier(mem_flags::mem_device|mem_flags::mem_texture);\n'
        temp+=''.join('    out[i+'+str(j*64)+'u]=f'+str(j)+';\n' for j in range(len(order)))
        return prefix+') {\n'+temp+'}\n'
    raise ValueError(variant)
def trials():
    for op in types0:
        for var in ['pressure','fast','barrier','private','half']:
            if op=='compare' and var=='half':continue
            yield op,var
def contexts(task):
    data=[];entries=[]
    for op,var in trials():
        pair=[]
        exe=build_driver(task,op,var)
        for mask in [0,15]:
            key=f'ctx-{op}-{var}-{mask}';order=[i^mask for i in range(16)]
            text=variant_code(op,var,order)
            r=run_case(task,key,text,model(op,order),exe)
            data.append([op,var,mask,sha(exe),*r])
            pair.append(info(key)['main'])
        x,y=pair
        diff=[i for i,(a,b) in enumerate(zip(x,y)) if a!=b]
        print(op,var,len(x),len(y),len(diff),[x[p-5:p+3].hex() for p in diff[:2]],flush=True)
        for j,p in enumerate(diff):
            entries.append([op,var,j,p-5,x[p-5:p+3].hex(),y[p-5:p+3].hex(),x[p]^y[p]])
    save(logs/'contexts.csv','op variant mask exe '+heading,data,task)
    save(logs/'contexts-diff.csv','op variant site pc window donor xor',entries,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    contexts(task)
