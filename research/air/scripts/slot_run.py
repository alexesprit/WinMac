"""Reuse run.py and the earlier bytewise lighting auditor in a separate tree."""
from slot_host import *
import tempfile
sys.path.insert(0,str(root/'replay/scripts'))
import light_check as lc
panels={
 'pilot':['pilot hair-msc hair-slots 8 center multi'],
 'first':['standard hair-msc hair-slots 96 full multi scattered center corner edge',
          'two-slots two-msc two-slots 96 full multi scattered center corner edge',
          'empty nohair-msc nohair-slots 96 empty'],
 'second':['empty-rev nohair-slots nohair-msc 96 empty',
           'two-rev two-slots two-msc 96 edge corner center scattered multi full',
           'standard-rev hair-slots hair-msc 96 edge corner center scattered multi full']}
def original(name):
    base='ssalightN' if name=='empty' else 'ssalightA'
    return root/'replay/raw'/base/name/'original.bin'
def run_one(task,cmd):
    label,first,second,count,*samples=cmd.split()
    case=outdir/label
    runlog=log/(label+'.job')
    for key in [first,second]:
        p=library(key);f=libs/p.name
        if task=='run' and not f.exists():shutil.copyfile(p,f)
        assert sha(f)==sha(p)
    if task=='run' and not case.exists():
        env={k:v for k,v in os.environ.items() if not k.startswith('STUDY_')}
        with runlog.open('x') as f:
            r=sp.run([sys.executable,runner,*cmd.split()],env=env,stdout=f,stderr=sp.STDOUT)
        if r.returncode:print(runlog.read_text()[-431:])
        r.check_returncode()
    data=[]
    for sample in samples:
        d=case/sample
        ref=original(sample)
        assert ref.exists()
        if not (d/'report.json').exists():raise RuntimeError(label,sample,runlog.read_text()[-300:])
        report=json.loads((d/'report.json').read_text())
        gold=sha(ref)
        keys=['original','candidate']
        assert all(sha(d/(name+'.bin'))==gold for name in keys),(label,sample)
        values=[[x*1000 for x in report['runs'][k]['samples_ms']] for k in keys]
        assert all(len(v)==int(count) for v in values)
        a,b=map(median,values)
        paired=median(y/x for x,y in zip(*values))
        data.append([label,first,second,sample,count,gold,sha(d/'report.json'),a,b,b/a,paired])
        print(label,sample,round(a,3),round(b,3),round((b/a-1)*100,2),flush=True)
    return data
def run_panel(task,tag,suite=panels):
    host('audit');jobs=suite[tag]
    data=[]
    for cmd in jobs:data+=run_one(task,cmd)
    write(log/(tag+'-timings.csv'),'label first second case count pixels report a_us b_us ratio paired_ratio',data,task)
    with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
        output=Path(tmp)
        check=FunctionType(lc.audit.__code__,dict(vars(lc),raw=outdir,a=libs,r=output))
        check(jobs,tag)
        p=log/('checks-'+tag+'.csv')
        b=(output/(tag+'.csv')).read_bytes()
        if task=='run' and not p.exists():p.write_bytes(b)
        assert p.read_bytes()==b
def exclusive():
    f=(slots/'replay.lock').open('a')
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    busy=sp.run(['pgrep','-x','frame-replay'],capture_output=True)
    assert busy.returncode==1,busy.stdout
    return f
if __name__=='__main__':
    task,*sections=sys.argv[1:];assert task in ('run','audit')
    if task=='run':guard=exclusive()
    for tag in sections:run_panel(task,tag)
