"""Trace exact ballot commoning through DXIL, AIR and strict, undispatched archives."""
from reuse_census import *
from lds_build import work
import math
sys.path.insert(0,str(root/'agx/scripts'))
from sync_view import windows
table=r/'reuse-final.csv'
def inputs():
    return [(x['hash'],k) for x in csv.DictReader(out.open()) if x['different']=='1' for k in ('off','on')]
def prepare():
    cmd=panel/'convert.py'
    src=(work/'convert.py').read_text()
    token="folder=base/'replay/artifacts/shapes'"
    assert src.count(token)==1
    cmd.write_text(src.replace(token,"folder=base/'msc/artifacts/reuse-panel'"))
    jobs=[h+'-'+k for h,k in inputs() if not (panel/f'{h}-{k}-typed.original.ll').is_file()]
    for n in range(0,len(jobs),20):
        print('convert',n,len(jobs),flush=True)
        sp.run([sys.executable,cmd,*jobs[n:n+20]],check=True)
def fields(h,side,save=False):
    stem=f'{h}-{side}'
    dx=(panel/(stem+'.dxil.dis')).read_text()
    ll=(panel/(stem+'-typed.original.ll')).read_text()
    dims=re.search(r'NumThreads=\((\d+),\s*(\d+),\s*(\d+)\)',dx).groups()
    assert math.prod(map(int,dims))==64
    lib=panel/(stem+'.metallib')
    arch=str(lib)+'.archive'
    record=panel/(stem+'.pso.txt')
    if save:
        report=sp.check_output([a/'archive-panel',*dims,lib],text=True)
        record.write_text(report)
        sp.run([root/'agx/scripts/extract',arch],check=True,stdout=sp.DEVNULL)
    width,tg=record.read_text().strip().split(',')
    assert width=='32'
    main=Path(arch+'.bin')
    def count(t,op):return len(re.findall('call [^@\\n]+@'+re.escape(op)+'\\(',t))
    return list(map(str,[h,side,'x'.join(dims),width,tg,main.stat().st_size,sha(main),
        count(dx,'dx.op.waveActiveBallot'),count(ll,'air.simd_ballot.i32'),count(dx,'dx.op.barrier'),
        count(ll,'air.wg.barrier'),sum(op=='tg' for _,op,_ in windows(main.read_bytes())),sha(lib),sha(panel/(stem+'.dxil'))]))
headers='hash state group width tg bytes sha dx_vote air_vote dx_bar air_bar tg_anchors lib dx'.split()
def archive():
    have={(row['hash'],row['state']) for row in csv.DictReader(table.open())} if table.is_file() else set()
    with table.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow(headers)
        for pair in inputs():
            if pair in have:continue
            w.writerow(fields(*pair,save=True))
            have.add(pair)
            if len(have)%10==0:print('archive',len(have),flush=True)
def review():
    census={x['hash']:x for x in csv.DictReader(out.open())}
    stats=list(csv.DictReader(table.open()))
    assert inputs()==[(x['hash'],x['state']) for x in stats]
    for x in stats:
        assert [x[k] for k in headers]==fields(x['hash'],x['state'])
    diff=[]
    for l,z in zip(stats[::2],stats[1::2]):
        for k in ['hash','group','width']:assert l[k]==z[k],l
        def delta(k):return int(l[k])-int(z[k])
        row=census[l['hash']]
        assert z['dx']==row['sha']
        diff.append([l['hash'],l['group'],int(l['sha']==z['sha']),int(row['private'])+int(row['lock']),
          *[delta(k) for k in ['dx_vote','air_vote','dx_bar','air_bar','tg_anchors','tg','bytes']]])
    names='hash group same hits dx_ballots air_ballots dx_barriers air_barriers tg_windows storage bytes'.split()
    with (r/'reuse-impact.csv').open('w') as f:
        w=csv.writer(f);w.writerow(names);w.writerows(diff)
    print(len(diff),'pairs')
    for name,col in list(zip(names,zip(*diff)))[2:]:
        print(name,'sum',sum(col),'min',min(col),'max',max(col),'changed',sum(bool(x) for x in col))
if __name__=='__main__':
    for act in sys.argv[1:]:
        assert act in ('prepare','archive','review')
        globals()[act]()
