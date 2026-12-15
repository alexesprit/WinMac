"""Observe one real exit per lane in each of eight groups, then check all words."""
from prefix_sequence import *
import prefix_wdevice as wd
import io
from contextlib import redirect_stdout
replicas=8
cases=choices('fold')
def host(mode,h,label,ver):
    assert ver in ('stock','all','before','after')
    observed=ver in ('before','after')
    edit=ver in ('all','after')
    home=art if observed else base if edit else cpu.home
    name=stem(h,'ordinal',edit) if observed else h
    q=seqdir/f'{h[:4]}-{label}-{ver}'
    src=split('audit',h,label,1,'all' if edit else 'stock')
    kind='walk8' if sibling.layout(h)==8 else 'walk'
    exe=base/(kind+('-split' if observed else '-edges'))
    cfg=src/'input.cfg';rules=monitor.locations(h,'all' if edit else 'stock')
    args=[exe,home/(name+'.ops'),home/(name+'.slots'),'7',str(replicas),q,'0',src/'control']
    inputs={str(f):sha(f) for f in [*args[:3],args[-1],cfg,rules,base/'typed_inputs.hpp']}
    assert sha(args[2])==sha(cpu.home/(h+'.slots'))
    if mode=='run' and not q.exists():
        q.mkdir()
        env=dict(os.environ,DEEP_CFG=str(cfg),TRACE_RULES=str(rules))
        for k in ('WALK','MASK_OWN','DIM_LANE','OWN_INNER'):env.pop(k,None)
        with (q/'cpu.csv').open('w') as out,(q/'cpu.log').open('w') as err:
            rc=sp.run(args,env=env,stdout=out,stderr=err,timeout=45).returncode
        (q/'cpu.json').write_text(json.dumps(dict(args=list(map(str,args)),inputs=inputs,rc=rc),indent=1))
        shutil.copyfile(cfg,q/'input.cfg')
    assert json.loads((q/'cpu.json').read_text())==dict(args=list(map(str,args)),inputs=inputs,rc=0)
    assert sha(cfg)==sha(q/'input.cfg')
    text=(q/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
    return q
def collect(d,g):
    z=defaultdict(list)
    for grp,l,k,v in nad.lines(d,'outgoing'):
        assert 0<=grp<g and 0<=l<32
        z[grp,l].append((k,v))
    return z
def address(g,l):
    index=g*32+l
    return (index%128)*128+index//128
def verify(mode,h,label):
    stages={v:host(mode,h,label,v) for v in ('stock','all','before','after')}
    lookup=lambda mode,h,case,n,ver:stages[ver]
    checked=FunctionType(ac.admit.__code__,dict(vars(ac),split=lookup))(h,label,replicas,mode)
    assert checked[0]==stages['stock'].name
    unrolled=collect(stages['stock'],replicas)
    assert unrolled==collect(stages['all'],replicas)
    earlier=collect(monitor.cross/(h[:4]+'-'+label+'-stock-edges'),1)
    golden=[0xa3a3a3a3]*32768
    identities=Counter();lengths=Counter()
    for l in range(32):
        ref=earlier[0,l]
        assert 0<len(ref)<replicas,(h,label,l,len(ref))
        lengths[len(ref)]+=1
        for g in range(replicas):
            assert unrolled[g,l]==ref,(h,label,l,g)
            if g<len(ref):
                site,word=ref[g]
                identities[site]+=1
                assert word!=seed and word!=0xa3a3a3a3
            else:word=seed
            golden[address(g,l)]=word
    for v,w in [('before','stock'),('after','all')]:
        q=stages[v];r=stages[w]
        assert visits(q)==visits(r) and ac.access((q/'cpu.log').read_text())==ac.access((r/'cpu.log').read_text())
        for tag in ('site','dim'):assert nad.lines(q,tag)==nad.lines(r,tag)
        for p in ('ref-292.bin','ref-294.bin'):assert sha(q/p)==sha(r/p)
        assert struct.pack('<32768I',*golden)==(q/'ref-290.bin').read_bytes()
    d=stages['before']
    return [d.name,replicas,sum(identities.values()),json.dumps(identities,sort_keys=True),json.dumps(lengths,sort_keys=True),
            sha(d/'ref-290.bin'),sha(d/'ref-292.bin'),sha(d/'input.cfg')]
def hostall(mode,selected):
    for h in selected:
        data=[[h,k,*verify(mode,h,k)] for k in cases]
        summary(mode,'sequence/'+h+'-host','hash case path groups words sites lengths sha290 sha292 cfg',data)
        print(h[:4],sum(q[4] for q in data),data[0][6],flush=True)
if __name__=='__main__':
    group=[h for h in candidates() if not sys.argv[2:] or h[:4] in sys.argv[2:]]
    hostall(sys.argv[1],group)
