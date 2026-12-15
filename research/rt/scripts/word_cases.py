"""Eight-word mask inputs. Model the original and paired traversal separately."""
from nested_panel import *
models=root/'rt/raw/words'
tools=root/'rt/artifacts/words'
for p in (models,tools):p.mkdir(exist_ok=True)
def build():
    for ns in [6,8]:
        s=(atlas/f'multi{ns}.cpp').read_text()
        s=subst(s,'static U selected[256][32],taken[256][32],probes[256][32];',
          'static U selected[256][32],taken[256][32][8],probes[256][32][8];')
        s=subst(s,'        probes[grp][lane]++;',r'''        U w=regs[traceIds[3]][lane];
        assert(w<8);
        probes[grp][lane][w]++;''')
        s=subst(s,'U &prior=taken[grp][lane];','U &prior=taken[grp][lane][w];')
        s=subst(s,'selected[grp][lane]|=1u<<t;','selected[grp][lane]|=1u<<w;')
        s=subst(s,r'''        fprintf(stderr,"cell %u %u %u %u %u\n",i,l,selected[i][l],taken[i][l],probes[i][l]);''',
            r'''        for(U w=0;w<8;w++)fprintf(stderr,"word %u %u %u %u %u %u\n",i,l,w,selected[i][l],taken[i][l][w],probes[i][l][w]);''')
        path=tools/f'words{ns}.cpp';path.write_text(s)
        sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',atlas,'-I',dest,path,'-o',path.with_suffix('')],check=True)
def bits(x):
    return [i for i in range(32) if x>>i&1]
def entries(label,j):
    if label=='last':return [(7,24+j)]
    if label=='low':return [(1,j)]
    if label=='gap':return [(0,8+j),(3,j),(7,24+j)]
    if label=='partial':return [(j,8+j),(7,31-j)]
    if label=='skew':return [(j,8+j)]+([(0,31),(4,31)] if j<3 else [])
    if label=='shared8':return [(w,31) for w in range(8)]
    if label=='eight':return [(w,24+((j+w)%8)) for w in range(8)]
    if label=='missing':return [] if j%3==1 else [(j,12+j),(7,31-j)]
    if label=='zero-flag':return [(0,8+j)]
    raise ValueError(label)
cases=['last','low','gap','partial','skew','shared8','eight','missing','zero-flag']
def masks(key):
    a=[[0]*8 for _ in range(8)]
    for j in range(8):
        coords=entries(key,j)
        for w,b in coords:
            assert 0<=w<8 and 0<=b<32 and 0<=32*w+b-8<248
            a[j][w]|=1<<b
        assert sum(len(bits(u)) for u in a[j])==len(coords)
    return a
def recipe(h,key):
    m=masks(key)
    # Reuse the exact lit-shift record encoding. Reserve unique attenuation
    # parameters for each record to make address errors easier to observe.
    data=fixture_early('lit-shift')
    base=scenario('early-u32')[0]
    assert data[:len(base)]==base
    data=scenario(cohort(h)+'early-u32')[0]+data[len(base):]
    proto=[(o,v,n) for op,i,o,v,n in data if op==0 and i==73 and o<128]
    assert all(n==1 for o,v,n in proto)
    assert all(n==1 and o<3072 for op,i,o,v,n in data if op==0 and i==73)
    out=[r for r in data if r[:2] not in ((0,73),(1,89))]
    use=set()
    for j,idx in enumerate(typed_mix.ids):
        row=m[j].copy()
        for w,field in enumerate(row):
            if w>0 and (field or key=='zero-flag'):row[0]|=1<<(w-1)
            use.update(w*32+b-8 for b in bits(field))
        out.extend((1,89,idx*8+z,x,1) for z,x in enumerate(row))
    for i in sorted(use):
        assert 0<=i<248
        out.extend((0,73,i*128+o,v,1) for o,v,n in proto)
        out.extend([buf(73,i*512+88,1+i/128.),(0,73,i*128+11,h2(.25+i/256,.5+i/512),1)])
    return out
def save(h,key,n,mode):return models/f'{h[:4]}-{key}-{n}-{mode}'
def evaluate(h,key,n,mode,way):
    assert h in qualified() and key in cases and n in (1,256) and mode in ('stock','both','naive')
    d=save(h,key,n,mode)
    cfg=recipe(h,key)
    p=d/'input.cfg';ctrl=d/'control';c,sites,blocks=schedule(h)
    args=[tools/f'words{layout(h)}',home/(h+'.ops'),home/(h+'.slots'),'7',str(n),d,'0',ctrl]
    meta=available()[h]
    assert sha(args[1])==meta['bytecode'] and sha(args[2])==meta['slots']
    assert sha(atlas/'typed_inputs.hpp')==sha(home/'typed_inputs.hpp')
    if way=='run' and not (d/'cpu.json').exists():
        d.mkdir(exist_ok=True)
        p.write_text(''.join(' '.join(map(str,z))+'\n' for z in cfg));ctrl.write_text(c)
        env=dict(os.environ,DEEP_CFG=str(p),WALK='1')
        for opt,val in zip(['MASK_OWN','OWN_INNER','DIM_LANE'],[*policies[mode],False]):
            if val:env[opt]='1'
            else:env.pop(opt,None)
        with (d/'cpu.csv').open('w') as log,(d/'cpu.log').open('w') as err:
            code=sp.run(args,env=env,stdout=log,stderr=err,timeout=90).returncode
        meta=dict(inputs={str(x):sha(x) for x in [*args[:3],atlas/'typed_inputs.hpp',p,ctrl]},mode=mode,key=key,n=n,h=h,status=code)
        (d/'cpu.json').write_text(json.dumps(meta,indent=1))
    meta=json.loads((d/'cpu.json').read_text())
    assert all(sha(Path(x))==v for x,v in meta['inputs'].items())
    assert [tuple(map(int,line.split())) for line in p.read_text().splitlines()]==cfg and ctrl.read_text()==c
    assert (meta['mode'],meta['key'],meta['n'],meta['h'])==(mode,key,n,h)
    return meta['status']
def pilot(h,key):
    for mode in ('stock','both','naive'):
        rc=evaluate(h,key,1,mode,'run')
        d=save(h,key,1,mode);log=(d/'cpu.log').read_text().splitlines()
        if rc:print(key,mode,rc,log[-2:]);break
        summary=[v for v in log if v.startswith(('groups=','observe','nonfinite_comp'))]
        print(key,mode,sha(d/'ref-292.bin')[:8],*summary)
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='build':build()
        elif k=='pilot':
            for t in cases:pilot(focus,t)
        else:pilot(focus,k)

