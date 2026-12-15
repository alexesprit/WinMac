"""Validate the diagnostic output against the independent, unmodified event stream."""
from prefix_wemit import *
import struct
seed=0x468f153e
def reference_path(h,policy,label,edit):
    mode='all' if edit else 'stock'
    if label in allcases:return reference('audit',h,label,1,mode)
    return split('audit',h,label,1,mode)
def expected(h,policy,label):
    original=reference_path(h,policy,label,False)
    monitor.result('audit',h,label,'stock',original)
    eventdir=monitor.cross/(h[:4]+'-'+label+'-stock-edges')
    seq=nad.lines(eventdir,'outgoing')
    expected=defaultdict(list)
    trace=chosen(h,policy)
    for grp,l,k,z in seq:
        if k in trace:expected[l].append((k,z))
    columns=[0xa3a3a3a3]*32768
    for l in range(32):
        z=seed
        for tag,v in expected[l]:
            if policy=='word':z=v
            else:z=((z*16777619)^tag^v)&0xffffffff
        columns[128*l]=z
    if policy=='word':
        one,_=active(h,label)
        assert all([k for k,_ in expected[l]]==([one] if l%8>=4 else []) for l in range(32))
        assert all(columns[128*l]!=seed for l in range(32) if l%8>=4)
    return struct.pack('<32768I',*columns),sum(map(len,expected.values()))
def host_run(mode,h,policy,label,edit):
    name=stem(h,policy,edit)
    p=watch/(name+'-'+label)
    src=reference_path(h,policy,label,edit)
    exe=base/('walk8-split' if sibling.layout(h)==8 else 'walk-split')
    cfg=src/'input.cfg'
    args=[exe,art/(name+'.ops'),art/(name+'.slots'),'7','1',p,'0',src/'control']
    ids={str(f):sha(f) for f in [*args[:3],cfg,args[-1],base/'typed_inputs.hpp',art/(name+'.ssa')]}
    if mode=='run' and not p.exists():
        p.mkdir()
        env=dict(os.environ,DEEP_CFG=str(cfg))
        for k in ('MASK_OWN','DIM_LANE','OWN_INNER','WALK'):env.pop(k,None)
        with (p/'cpu.log').open('w') as err,(p/'cpu.csv').open('w') as out:
            rc=sp.run(args,env=env,stdout=out,stderr=err,timeout=60).returncode
        (p/'cpu.json').write_text(json.dumps(dict(args=list(map(str,args)),rc=rc,inputs=ids),indent=1))
        shutil.copyfile(cfg,p/'input.cfg')
    assert json.loads((p/'cpu.json').read_text())==dict(args=list(map(str,args)),rc=0,inputs=ids)
    assert sha(cfg)==sha(p/'input.cfg')
    text=(p/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
    assert visits(p)==visits(src)
    assert ac.access(text)==ac.access((src/'cpu.log').read_text())
    for k in ('site','dim'):assert nad.lines(p,k)==nad.lines(src,k)
    for k in ('ref-292.bin','ref-294.bin'):assert sha(p/k)==sha(src/k)
    return p
def verify_word(mode,h,policy,label):
    buf,num=expected(h,policy,label)
    a,b=[host_run(mode,h,policy,label,edit) for edit in (False,True)]
    assert (a/'ref-290.bin').read_bytes()==(b/'ref-290.bin').read_bytes()==buf
    assert sha(a/'ref-292.bin')==sha(b/'ref-292.bin')
    assert sha(a/'input.cfg')==sha(b/'input.cfg')
    return [a.name,1,num,sha(a/'ref-290.bin'),sha(a/'ref-292.bin'),sha(a/'input.cfg')]
def choices(policy):
    return allcases if policy=='word' else ['lit-eight','lit-uniform','lit-uneven','lit-nine','lit-other']
def host_set(mode,policy,keys):
    for h in keys:
        out=[]
        for case in choices(policy):
            record=verify_word(mode,h,policy,case)
            out.append([h,case,*record])
        summary(mode,'watch/'+h+'-'+policy+'-host','hash case path groups words sha290 sha292 config',out)
        print(h[:4],policy,sum(r[4] for r in out),len(set(r[5] for r in out)),flush=True)
if __name__=='__main__':
    mode,policy=sys.argv[1:3]
    host_set(mode,policy,ids(policy,sys.argv[3:]))
