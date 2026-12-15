"""CPU experiment only. Observe the three scalar selections inside b516."""
from sibling_case import *
from types import FunctionType
import ssa_guard
atlas=root/'rt/artifacts/nested'
ledger=root/'rt/raw/nested'
for p in atlas,ledger:p.mkdir(exist_ok=True)
idx='v32251'
nested=(33783,33803,33807)
def site():
    g=ssa_guard.GraphSSA(focus)
    assert ssa_guard.decision(g,idx)[0]=='effect dx.op.waveReadLaneFirst.i32'
    # Recover the other fields for instrumentation. Not an approval to compile.
    env=dict(vars(ssa_guard),pure={**ssa_guard.pure,'dx.op.waveReadLaneFirst.i32':{118}})
    for name in ['inspect_core','certify']:
        fn=env[name];env[name]=FunctionType(fn.__code__,env)
    target=env['certify'](g,idx)
    assert target['header']=='b488' and target['guard']=='v32297' and target['exit']=='b524'
    assert [k for k in g.body['b516'] if g.d[k][2:3]==['dx.op.waveReadLaneFirst.i32']]==['v'+str(i) for i in nested]
    return target
def build():
    z=site()
    for ext in ['.ops','.slots']:
        shutil.copyfile(home/(focus+ext),atlas/(focus+ext))
    for f in ['typed_inputs.hpp','ops.h']:shutil.copyfile(home/f,atlas/f)
    s=(home/'walk.cpp').read_text()
    s=subst(s,'static bool own=false,bylane=false;',r'''static bool own=false,bylane=false,inner=false;
static unsigned long observed[3]={},changed[3]={};''')
    s=subst(s,'        case OP_first32:',r'''        case OP_first32:
            if(k==33783 || k==33803 || k==33807){
                U z=k==33783?0:k==33803?1:2;
                U remote=regs[d[0]][first];
                observed[z]++;
                changed[z]+=a!=remote;
                if(grp==0)fprintf(stderr,"pick %u %u %u %u %u %u %u %u %u\n",
                    lane,k,mask,first,U(regs[32179][lane]),U(regs[32290][lane]),a,remote,U(regs[32314][lane]));
                out=inner?a:remote;break;
            }''')
    s=subst(s,'    bylane=getenv','    inner=getenv("OWN_INNER")!=nullptr;\n    bylane=getenv')
    s=subst(s,'    if(bad)return 2;',r'''    for(U z=0;z<3;z++)fprintf(stderr,"observe %u %lu %lu\n",z,observed[z],changed[z]);
    if(bad)return 2;''')
    (atlas/'walk.cpp').write_text(s)
    sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',dest,atlas/'walk.cpp','-o',atlas/'walk'],check=True)
    print(z)
def half(x):return int.from_bytes(struct.pack('<e',x),'little')
def h2(x,y):return half(x)|(half(y)<<16)
def fixture_early(label):
    base,*_rest=scenario('early-'+('shared32' if label=='shared' else 'u32'))
    if label=='plain':return base
    if label.startswith('lit-'):
        return fixture_early(label[4:])+[(0,73,i*128+j,v,1) for i in range(24)
            for j,v in ((3,h2(.0625,0)),(7,h2(0,1)),(10,h2(0,1)))]
    if label not in ('first','all','shared','unit','shift','plus','tilt'):raise KeyError(label)
    cfg=base.copy()
    for i in range(1 if label=='first' else 24):
        pos=1. if label!='shift' else -2.
        a=0.25+i/32 if label!='unit' else 1.
        axis=1 if label in ('shift','plus') else -1
        cfg+=[buf(73,i*512,pos)]
        # Unit vectors in packed halves. Top two bits of dword 6 select
        # the branch, dword 11 varies by record. Leave high selector bits clear elsewhere.
        for off,m in [(5,h2(axis,0)),(6,3<<30),(8,h2(0,1)),(9,0 if label!='tilt' else half(1)),(11,h2(a,0.5+i/64))]:
            cfg.append((0,73,i*128+off,m,1))
    return cfg
policies={'stock':(False,False),'inner':(False,True),'naive':(True,False),'both':(True,True)}
def where(label,n,mode):return ledger/f'{label}-{n}-{mode}'
def run(label,n,mode,way):
    d=where(label,n,mode);p=d/'input.cfg';ctrl=d/'control'
    cfg=fixture_early(label);c='6 88230 88269 88227 1 32249 32251 32289 32297\n'
    args=[atlas/'walk',atlas/(focus+'.ops'),atlas/(focus+'.slots'),'7',str(n),d,'0',ctrl]
    if way=='run' and not (d/'cpu.json').exists():
        d.mkdir(exist_ok=True)
        p.write_text(''.join(' '.join(map(str,z))+'\n' for z in cfg));ctrl.write_text(c)
        env=dict(os.environ,DEEP_CFG=str(p),WALK='1')
        for opt,val in zip(['MASK_OWN','OWN_INNER','DIM_LANE'],[*policies[mode],False]):
            if val:env[opt]='1'
            else:env.pop(opt,None)
        with (d/'cpu.csv').open('w') as log,(d/'cpu.log').open('w') as err:
            code=sp.run(args,env=env,stdout=log,stderr=err,timeout=90).returncode
        meta=dict(inputs={str(x):sha(x) for x in [*args[:3],atlas/'typed_inputs.hpp',p,ctrl]},mode=mode,label=label,n=n,status=code)
        (d/'cpu.json').write_text(json.dumps(meta,indent=1))
    meta=json.loads((d/'cpu.json').read_text())
    assert all(sha(Path(x))==v for x,v in meta['inputs'].items())
    assert [tuple(map(int,line.split())) for line in p.read_text().splitlines()]==cfg and ctrl.read_text()==c
    assert (meta['mode'],meta['label'],meta['n'])==(mode,label,n)
    return meta['status']
def summary(label,n,mode):
    d=where(label,n,mode)
    log=(d/'cpu.log').read_text().splitlines()
    stats=[v for v in log if v.startswith(('group','nonfinite_','observe','Assertion'))]
    print(label,n,mode,*stats[:5],sha(d/'ref-292.bin')[:8] if (d/'ref-292.bin').is_file() else 'failed',flush=True)
if __name__=='__main__':
    for label in sys.argv[1:]:
        if label=='build':build();continue
        for mode in policies:
            code=run(label,1,mode,'run')
            summary(label,1,mode)
            if code:break
