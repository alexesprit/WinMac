"""Strict eight-group readback and comparison with every recorded exit."""
from prefix_ordinals import *
import inspect

def check8(mode,h,label,proof,libs):
    api=wd.host_api
    env=dict(vars(api),atlas=wd.Cache(),pool=lambda _:libs,ledger=seqdir,admit_multi=lambda *_:[proof])
    # The driver accepts up to 256 groups. Only relax the Python wrapper for
    # these prevalidated fixtures. Do not enable the benchmark branch.
    code=sibling.subst(inspect.getsource(api.submit),"n==(1 if order=='check' else 256)","n==8 and order=='check'")
    exec(compile(code,'<ordinal>','exec'),env)
    data=env['submit'](mode,h,'ordinal-'+label,replicas,'check')
    assert len(data)==len(libs)==4 and set(q[1] for q in data)==set(libs)
    seq=collect(monitor.cross/(h[:4]+'-'+label+'-stock-edges'),1)
    counts=Counter()
    for lane in range(32):
        for site,_ in seq[0,lane]:counts[site]+=1
    assert sum(counts.values())==proof[2] and json.dumps(counts,sort_keys=True)==proof[3]
    for q in data:
        assert q[7]==proof[5] and q[10]==proof[6] and q[5]==q[8]==q[13]==0
        i=json.loads((seqdir/q[0]/'run.json').read_text())['libs'].index(q[1])
        got=struct.unpack('<32768I',(seqdir/q[0]/f'gpu-{i}-290.bin').read_bytes())
        for lane in range(32):
            ref=seq[0,lane]
            for g in range(replicas):
                word=ref[g][1] if g<len(ref) else seed
                assert got[address(g,lane)]==word,(h,label,q[1],lane,g,word)
    return [[h,label,*q] for q in data],counts

def device8(mode,selected):
    log=[];sites=set();builds=set()
    for h in selected:
        libs=wd.inputs(h,'ordinal')
        manifest=table(seqdir/(h+'-host.csv'))
        assert len(manifest)==len(cases)
        rows=[]
        for i,label in enumerate(cases):
            proof=verify('audit',h,label)
            assert list(manifest[i].values())==[h,label,*map(str,proof)]
            out,counts=check8(mode,h,label,proof,libs)
            sites.update((h,k) for k in counts)
            builds.update((h,k[3],k[14]) for k in out)
            rows.extend(out)
            log.append([h,label,proof[2],replicas*32-proof[2],len(counts),proof[5],proof[6]])
        summary(mode,'sequence/'+h+'-device','hash label '+' '.join(wd.host_api.typed_device.fields[:14]),rows)
        print(h[:4],len(rows),sum(q[2] for q in log if q[0]==h),flush=True)
    totals=(len(selected),len(sites),len(builds),4*len(log),sum(q[2] for q in log),sum(q[3] for q in log))
    print('programs, sites, builds, comparisons, words, inactive',*totals)
    if selected==candidates():
        assert totals==(16,26,64,320,10080,10400)
        summary(mode,'sequence/checked-ordinal','hash label words inactive sites sha290 sha292',log)
if __name__=='__main__':
    group=[h for h in candidates() if not sys.argv[2:] or h[:4] in sys.argv[2:]]
    assert group
    device8(sys.argv[1],group)
