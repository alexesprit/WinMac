"""Record atomic effects in an isolated copy of the live-plan exporter.
No added lowering rules or changes to the original compiler.
"""
from class_graph import *
import shutil
tree=cg/'compiler'
exe=tree/graph.exe.relative_to(graph.tree)
log=cr/'atomic';control=cg/'control'
def build():
    log.mkdir(exist_ok=True);control.mkdir(exist_ok=True)
    if not tree.is_dir():
        shutil.copytree(graph.tree,tree,ignore=shutil.ignore_patterns('target','compiled','synthetic'))
    path=Path(graph.relative)/'bitcode/study_export.rs'
    source=(graph.tree/path).read_text()
    point='                    _ => panic!("unsupported effect {:?}", inst.op),'
    assert source.count(point)==1
    (tree/path).write_text(source.replace(point,'''                    Op::AtomicRmw(op, p, v) => format!("atomic {op:?} {} {}", val(*p), val(*v)),
                    Op::CmpXchg(p, c, n) => format!("cmpxchg {} {} {}", val(*p), val(*c), val(*n)),
'''+point))
    with (log/'build.log').open('w') as out:
        sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','vote_emit'],cwd=tree,stdout=out,stderr=out,check=True)
def one_graph(h,check,mode):
    before=json.loads((cr/(h+'.json')).read_text())
    if not check:assert before['code']==101 and 'unsupported effect AtomicRmw' in before['note']
    else:assert before['code']==0
    f=log/(h+'.json')
    p=(control/(h+'.ssa')) if check else original(h)
    cmd=[str(exe),*before['cmd'][1:]]
    env=dict(before['env'],STUDY_SSA=str(p))
    if mode=='run' and not f.exists():
        assert not p.exists()
        z=sp.run(cmd,capture_output=True,env=dict(os.environ,**env),timeout=45,text=True)
        f.write_text(json.dumps(dict(code=z.returncode,note=z.stdout+z.stderr,cmd=cmd,env=env,src=before['src'],exe=sha(exe)),indent=2))
    obj=json.loads(f.read_text())
    assert obj['src']==sha(Path(cmd[1])) and obj['exe']==sha(exe) and obj['env']==env and obj['cmd']==cmd
    if obj['code']:
        print(h,obj['note'][-250:])
        return [h,check,obj['code']]+['']*8
    code=p.read_text()
    cols=[sha(p.with_suffix('.'+ext)) for ext in ('ssa','root','layout')]
    if check:assert cols==[sha(original(h).with_suffix('.'+ext)) for ext in ('ssa','root','layout')]
    return [h,check,0,code.count(' atomic Add '),code.count(' atomic Or '),code.count(' cmpxchg '),
            code.count('dx.op.atomic'),code.count('dx.op.bufferStore'),*cols]
def all_graphs(mode):
    data=read(cr/'graphs.csv');failed=[q['hash'] for q in data if q['status']!='0']
    assert len(failed)==10
    controls=[g,next(q['hash'] for q in data if q['hash'].startswith('d508'))]
    results=[one_graph(h,h in controls,mode) for h in failed+controls]
    store_table(log/'graphs.csv','hash control status add or cas global stores ssa root layout',results,mode)
    print('graphs',len(results),'failures',sum(q[2]!=0 for q in results))
    if all(q[2]==0 for q in results):
        print('sum controls excluded',*[sum(q[i] for q in results if not q[1]) for i in range(3,8)])
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='build':build()
        else:all_graphs(arg)
