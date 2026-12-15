"""Exercise existing sibling interpreters on the fixed, matched coefficient paths."""
from prefix_panel import *
import prefix_host as ph
import sibling_cpu as cpu
import sibling_case as sibling
import nested_panel as np
import coeff_early as fixtures
from functools import lru_cache
from types import SimpleNamespace
from collections import defaultdict
base=art/'transfer';dest=log/'transfer'
for q in base,dest:q.mkdir(exist_ok=True)
@lru_cache(None)
def hashes():
    eligible={k[:16] for k in selected()}
    src=[k for k in cpu.targets() if k in eligible and k!=focus]
    assert len(src)==20 and len(set(k[:4] for k in src))==len(src)
    return src
@lru_cache(None)
def sites(h):
    return {int(q['block'][1:]):int(q['first']) for q in table(root/'rt/raw/coeff/sites.csv')
            if q['stage']=='ssa' and q['program']==h}
@lru_cache(None)
def profile(h):return sibling.cohort(h)
def location(h,label,n,version):
    return dest/f'{h[:4]}-{label}-{n}-{version}'
def scenario(h,label):
    path,label=label.split('-')
    assert path in ('early','lit','late') and label in fixtures.targets
    s=('early-' if path!='late' else '')+'u32'
    cfg,*rest=cpu.scenario(profile(h)+s)
    count,row,bypass=fixtures.targets[label]
    if path=='lit':
        base=cpu.scenario(s)[0];control=fixtures.inputs(label)
    else:
        base=fixtures.parts('fan1')
        control=fixtures.config('fan1',count,not bypass,.5,row)
    assert control[:len(base)]==base
    return cfg+control[len(base):],*rest
def source(mode,h,label,n,version,observer=None):
    d=location(h,label,n,version if observer is None else 'split-'+version)
    key=profile(h)+label
    assert h in hashes() and n in (1,256)
    stock=version=='stock'
    home=cpu.home if stock else base
    if observer is not None:home=observer(home)
    if not stock:assert version=='all'
    info=cpu.available()[h].copy()
    ops=home/(h+'.ops');slots=home/(h+'.slots')
    assert sha(slots)==info['slots']
    if not stock:info['bytecode']=sha(art/(h+'-all.ops'))
    assert sha(ops)==info['bytecode']
    def conf(k):
        assert k==key
        return scenario(h,label)
    env=dict(vars(cpu),home=home,scenario=conf,folder=lambda *_:d,available=lambda:{h:info})
    for fn in (cpu.simulate,cpu.check):env[fn.__name__]=FunctionType(fn.__code__,env)
    if mode=='run' and not (d/'cpu.json').exists():
        env['simulate'](h,key,n,'stock')
    rc=env['check'](h,key,n,'stock')
    meta=json.loads((d/'cpu.json').read_text())
    assert meta['inputs'][str(ops)]==info['bytecode'] and meta['inputs'][str(slots)]==info['slots']
    return d,rc
def visits(d):
    return {int(v['block']):int(v['hits']) for v in table(d/'cpu.csv')}
def summary(mode,name,cols,data):
    path=dest/(name+'.csv')
    if mode=='run':
        with path.open('w') as f:
            w=csv.writer(f);w.writerow(cols.split());w.writerows(data)
    with path.open() as f:
        assert list(csv.reader(f))==[cols.split(),*[list(map(str,q)) for q in data]]
def probe(mode,label):
    data=[]
    for h in hashes():
        d,rc=source(mode,h,label,1,'stock')
        log=(d/'cpu.log').read_text()
        if rc:
            print(h[:4],rc,log.splitlines()[-1][:100],flush=True)
            data.append([h,label,rc,'','','','']);continue
        stats=visits(d)
        hit={k:stats[k] for k in sites(h) if stats[k]}
        print(h[:4],label,hit,sha(d/'ref-292.bin')[:12],flush=True)
        data.append([h,label,rc,len(hit),sum(hit.values()),json.dumps(hit),sha(d/'ref-292.bin')])
    summary(mode,'probe-'+label,'hash case status sites visits blocks hash292',data)
def build(mode):
    manifest=[]
    for exe in ['walk','walk8','typed_inputs.hpp']:
        src=cpu.home/exe;target=base/exe
        if mode=='run' and not target.exists():shutil.copy2(src,target)
        assert sha(src)==sha(target)
    for h in hashes():
        name=h+'-all'
        if mode=='run':
            # Reuse the same assembler. Check the slots against the sibling,
            # including declarations that the focus shader does not use.
            old=SimpleNamespace(early=SimpleNamespace(atlas=cpu.home))
            FunctionType(ph.compile_ops.__code__,dict(vars(ph),focus=h,old=old))(name)
        for suffix in ['.ops','.slots']:
            src=art/(name+suffix);target=base/(h+suffix)
            if mode=='run' and not target.exists():shutil.copy2(src,target)
            assert sha(src)==sha(target)
        assert sha(base/(h+'.slots'))==sha(cpu.home/(h+'.slots'))
        manifest.append([h,sha(art/(name+'.ssa')),sha(base/(h+'.ops')),sha(base/(h+'.slots'))])
    summary(mode,'ops','hash ssa bytecode slots',manifest)
if __name__=='__main__':
    mode=sys.argv[1];assert mode in ('run','audit')
    for label in sys.argv[2:]:
        if label=='build':build(mode)
        else:probe(mode,label)
