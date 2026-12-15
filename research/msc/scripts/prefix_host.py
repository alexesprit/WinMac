"""Interpret the actual edited graph, with all CPU simulation overrides disabled."""
from prefix_build import *
from prefix_routes import stems
import coeff_both as old
from ssa_masks import GraphSSA
import sibling_scan as scan
import io,struct
from contextlib import redirect_stdout
hostdir=log/'host';hostdir.mkdir(exist_ok=True)
def compile_ops(name):
    text=(scan.space/'compile.py').read_text()
    ops=[q.removeprefix('OP_') for q in (scan.space/'ops.h').read_text().split('{ ')[1].split(' }')[0].split(', ')]
    frame=dict(vars(scan.resolve_code),dest=art,ops=ops,focus=name)
    exec(compile(text,str(scan.space/'compile.py'),'exec'),frame)
    g=GraphSSA(code=(art/(name+'.ssa')).read_text());g.h=name
    with (log/(name+'-ops.log')).open('w') as f,redirect_stdout(f):frame['make'](g)
    op=art/(name+'.ops')
    z=op.read_bytes()
    blocks,instructions,initial=struct.unpack_from('<III',z)
    assert len(z)==4*(3+blocks+initial+70+20*instructions) and 0<instructions<104096 and len(g.br)==blocks<2048
    assert sha(art/(name+'.slots'))==sha(old.early.atlas/(focus+'.slots'))
    if name==focus+'-off':assert sha(op)==sha(old.early.atlas/(focus+'.ops'))
    print(name,blocks,instructions,sha(op)[:14],flush=True)
def exercise(mode,name,k,n):
    owner='both' if name.endswith('-own') else 'stock'
    src=old.where_early(k,n,owner)
    p=hostdir/f'{name}-{k}-{n}'
    exe=old.early.atlas/'walk'
    ops=art/(name+'.ops');slots=art/(name+'.slots')
    args=[exe,ops,slots,'7',str(n),p,'0',src/'control']
    cfg=src/'input.cfg'
    ids={str(x):sha(x) for x in (exe,ops,slots,src/'control',cfg,art/(name+'.ssa'))}
    if mode=='run' and not p.exists():
        p.mkdir()
        env=dict(os.environ,DEEP_CFG=str(cfg))
        for e in ['DIM_LANE','MASK_OWN','OWN_INNER','WALK']:env.pop(e,None)
        with (p/'cpu.csv').open('w') as out,(p/'cpu.log').open('w') as err:
            task=sp.run(args,env=env,stdout=out,stderr=err,timeout=90)
        (p/'run.json').write_text(json.dumps(dict(args=list(map(str,args)),files=ids,status=task.returncode),indent=1))
    rec=json.loads((p/'run.json').read_text())
    assert rec['args']==list(map(str,args)) and rec['files']==ids and rec['status']==0,p
    lines=(p/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in lines and 'nonfinite_comparisons=0' in lines,p
    def handles(d):return {x for x in (d/'cpu.log').read_text().splitlines() if x.startswith('handle ')}
    assert handles(p)==handles(src) and len(handles(p))==154
    for v in [290,292,294]:
        f=f'ref-{v}.bin'
        assert (p/f).read_bytes()==(src/f).read_bytes(),(name,k,v)
    return [name,k,n,sha(p/'ref-292.bin'),sha(p/'cpu.csv')]
def validate(mode,n,keys):
    for k in keys:
        old.prepare(k,n)
        group=[exercise(mode,name,k,n) for name in stems()]
        assert len(set(x[3] for x in group))==1
        print(k,n,len(group),group[0][3][:16],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':
        for name in stems():compile_ops(name)
    else:validate(sys.argv[1],int(sys.argv[2]),sys.argv[3:] or old.legal)
