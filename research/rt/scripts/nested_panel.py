"""Run the nested-select controls on the seven programs with established ABIs."""
from nested_admit import *
import nested_guard as ng,nested_emit as ne
from functools import lru_cache
study=['lit-shift','lit-plus','shared']
def qualified():
    q=[h for h in ne.panel() if h in targets()]
    assert len(q)==7
    return q
def number(k):return int(k[1:])
@lru_cache(None)
def schedule(h):
    assert h in qualified()
    g=ng.GraphSSA(h);k=ne.panel()[h]['site']
    z,ind,pairs,_,_=ng.proof(g,k)
    low=g.body[z['header']][-6]
    block,={g.at[a] for a,v in pairs}
    head=z['header'];owner,skip=g.br[head][2:]
    join=g.br[skip][1]
    # Instrument the first shifted record base used in this body. Confirm its
    # value against (word * 32 + ctz - 8) * 512 in the saved dynamic trace.
    off=next(v for v in g.body[owner] if g.d[v][:3]==['i32','bin','Shl'] and g.d[v][3]!=ind)
    sites=tuple(number(a) for a,v in pairs)
    assert len(sites)==3
    one,dim=info[h]
    assert len(one)==1
    blocks=list(map(number,[head,join,owner,block,one[0]['header'],dim[0]['block'],dim[1]['block']]))
    custom=spec(h).split()[:5]+[z[j][1:] for j in ['duplicate','union','broadcast','guard']]+list(map(str,sites))+[v[1:] for v in [ind,low,off]]
    assert custom[4]=='1'
    return ' '.join(custom)+'\n',sites,blocks
def build_multi():
    for n in [6,8]:
        s=(atlas/'walk.cpp').read_text()
        s=subst(s,'static U nstat,','static U traceIds[6];\nstatic U nstat,')
        s=subst(s,'    fclose(f);\n}\nstatic bool is',r'''    for(auto &v:traceIds)assert(fscanf(f,"%u",&v)==1 && v<100000);
    fclose(f);
}
static bool is''')
        for j,num in enumerate([33783,33803,33807,32179,32290,32314]):
            assert str(num) in s
            s=s.replace(str(num),'traceIds['+str(j)+']')
        if n==8:
            s=subst(s,'((ins.op==OP_compare)!=(slot==109))','((ins.op==OP_compare)!=(slot==109 || slot==172))')
            s=subst(s,'(d[7] || d[6]!=1)','(d[7] || d[6]!=(slot==109?3u:0u))')
        s=subst(s,'assert(nstat<=8','assert(nstat=='+str(n))
        path=atlas/f'multi{n}.cpp';path.write_text(s)
        sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',dest,path,'-o',path.with_suffix('')],check=True)
def save_dir(h,label,n,mode):
    if h==focus:return where(label,n,mode)
    return ledger/f'{h[:4]}-{label}-{n}-{mode}'
def simulate_multi(h,label,n,mode,way):
    if h==focus:return validate(label,n,mode,'audit')
    cfg=fixture_early(label)
    base='early-'+('shared32' if label=='shared' else 'u32')
    original=scenario(base)[0]
    assert cfg[:len(original)]==original
    cfg=scenario(cohort(h)+base)[0]+cfg[len(original):]
    shape,sites,blocks=schedule(h)
    d=save_dir(h,label,n,mode)
    p=d/'input.cfg';ctrl=d/'control'
    args=[atlas/f'multi{layout(h)}',home/(h+'.ops'),home/(h+'.slots'),'7',str(n),d,'0',ctrl]
    meta=available()[h]
    assert sha(args[1])==meta['bytecode'] and sha(args[2])==meta['slots']
    assert sha(atlas/'typed_inputs.hpp')==sha(home/'typed_inputs.hpp')
    if way=='run' and not (d/'cpu.json').exists():
        d.mkdir(exist_ok=True)
        p.write_text(''.join(' '.join(map(str,z))+'\n' for z in cfg));ctrl.write_text(shape)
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
    assert [tuple(map(int,line.split())) for line in p.read_text().splitlines()]==cfg and ctrl.read_text()==shape
    assert (meta['mode'],meta['label'],meta['n'],meta['status'])==(mode,label,n,0)
    log=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in log and 'nonfinite_comparisons=0' in log
    handles=lambda t:{q for q in t.splitlines() if q.startswith('handle ')}
    ref=(folder(h,cohort(h)+'early-u32',1,'stock')/'cpu.log').read_text()
    assert handles(log)==handles(ref) and len(handles(log))==int(re.search(r'handles=(\d+)',log)[1])
    return check_visits(label,n,mode,d,sites,blocks)
def admit_multi(h,label,n,way='audit'):
    assert h in qualified() and label in study and n in [1,256]
    measures=[simulate_multi(h,label,n,k,way) for k in policies]
    assert len({r[-2] for r in measures})==1 and measures[0][-1]==measures[1][-1]==measures[3][-1]
    original=words(save_dir(h,label,n,'stock'),292)
    for m,r in zip(policies,measures):
        diff=sum(x!=y for x,y in zip(original,words(save_dir(h,label,n,m),292)))
        if m!='naive' or label=='shared':assert diff==0
        r.append(diff)
    return measures
def series(way,n):
    with (ledger/f'host-series-{n}.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('hash label mode path groups visits inner diff1 diff2 diff3 late width blocks h290 h292 delta'.split())
        for h in qualified():
            for label in study:
                rr=admit_multi(h,label,n,way)
                w.writerows([[h,label,m,*r] for m,r in zip(policies,rr)])
                print(h,label,n,rr[0][3],rr[2][-1],flush=True)
if __name__=='__main__':
    if 'build' in sys.argv:build_multi()
    else:series(sys.argv[1],int(sys.argv[2]))

