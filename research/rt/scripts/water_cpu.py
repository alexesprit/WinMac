"""Controlled late width and mip queries in a complete program, host only."""
from water_build import *
import typed_mix
from typed_balance import rules
# Use a separate region of the structured buffer. Low 14 bits select its record.
def config(mask='triple',n=4,shift=0,limit=None,textures=None,width=1024,levels=1,colors=0,adjust=()):
    assert 1<=n<=32
    limit=n if limit is None else limit
    textures=list(range(n)) if textures is None else list(textures)
    assert len(textures)==n and all(0<=i<32 for i in textures)
    width_fn=width if callable(width) else lambda i:width
    level_fn=levels if callable(levels) else lambda i:levels
    inputs=typed_mix.parts(mask)+[(7,275,shift,limit,n),(0,297,17,1<<31,1)]
    for j,image in enumerate(textures,1):
        for field,value in {0:65536,3:300,4:301,5:302,15:320+image}.items():
            inputs.append((0,52,j*29+field,value,1))
    for i in sorted(set(textures)):
        inputs.append((6,320+i,colors,width_fn(i),level_fn(i)))
    inputs.extend(adjust)
    return inputs
def trial(name,p,n=1,local=False,bylane=False,watch=0):
    d=l/name;d.mkdir()
    cfg=d/'input.cfg';cfg.write_text(''.join(' '.join(map(str,row))+'\n' for row in p))
    args=[b/'walk',b/(focus+'.ops'),b/(focus+'.slots'),'7',str(n),d,str(watch)]
    env=dict(os.environ,DEEP_CFG=str(cfg),WALK='1')
    for key,flag in [('MASK_OWN',local),('DIM_LANE',bylane)]:
        if flag:env[key]='1'
        else:env.pop(key,None)
    with (d/'cpu.csv').open('w') as log,(d/'cpu.log').open('w') as err:
        code=sp.run(args,env=env,stdout=log,stderr=err,timeout=120).returncode
    info=dict(inputs={str(x):sha(x) for x in [*args[:3],b/'typed_inputs.hpp',cfg]},args=list(map(str,args)),local=local,bylane=bylane,status=code)
    (d/'cpu.json').write_text(json.dumps(info,indent=1))
    return code
def trace(name):
    for line in (l/name/'cpu.log').read_text().splitlines():
        if line.startswith('dim '):yield tuple(map(int,line.split()[1:]))
def probe(name,**cfg):
    d=l/name
    inputs=config(**cfg)
    if not (d/'cpu.json').exists():trial(name,inputs)
    assert (d/'input.cfg').read_text()==''.join(' '.join(map(str,z))+'\n' for z in inputs)
    data=list(trace(name))
    print(name,json.loads((d/'cpu.json').read_text())['status'],len(data),flush=True)
    if not data:
        print((d/'cpu.log').read_text().splitlines()[-8:]);return
    print('inputs',[x[2] for x in data[:8]],'records',sorted(set(x[3] for x in data)),'picks',sorted(set(x[5] for x in data)))
    print('first,last',data[0],data[-1])
    print('heads',[(d/f'ref-{i}.bin').read_bytes()[:4].hex() for i in [290,292]] if (d/'ref-290.bin').exists() else 'failed')
if __name__=='__main__':
    for i in [0,7]:
        probe(f'test-{i}',n=8,shift=i,width=lambda j:512+256*j,levels=lambda j:1+j%4,colors=1)
