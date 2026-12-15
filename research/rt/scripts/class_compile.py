"""Reuse the intact WinMac emitter, PR58 converter and direct AIR generator."""
from compute_more import *
import series
keys=read(cr/'graphs-all.csv')
classify,=[x['hash'] for x in keys if x['name'].startswith('CS_ClassifyRayTiles_')]
allclasses=sorted([x['hash'] for x in keys if is_gather(x['name'])],key=lambda h:int(next(x['name'] for x in keys if x['hash']==h).split('_')[3]))
assert len(allclasses)==32
fresh=[classify]+[h for h in allclasses if h not in family]
stage=cg/'compile'
stage.mkdir(exist_ok=True)
def libpath(h,route):
    if h in family:return lib(h,route)
    return stage/(h+('.metallib' if route=='msc' else '-rt.metallib'))
def textpath(h,route):
    if h in family:return file(h,'-typed.original.ll') if route=='msc' else direct/(h+'-rt-final.ll')
    return stage/(h+('-typed.original.ll' if route=='msc' else '-rt-final.ll'))
def msc_export():
    run=stage/'run'
    dest=run/'rt/artifacts';work=run/'work'
    for p in (work,dest):p.mkdir(parents=True,exist_ok=True)
    names=inventory()
    with (dest/'hot.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('hash name ms/frame slots/frame us/slot reflectionOptEligible'.split())
        for h in fresh:w.writerow([h,names[h],0,0,0,0])
    env={k:v for k,v in os.environ.items() if k not in ('MODE','GATHER','REFLECTION','RESOLVE')}
    todo=[h for h in fresh if not (stage/(h+'.dxil')).exists()]
    if todo:
        with (cr/'emit.log').open('a') as log:sp.run([series.opt,*todo],cwd=work,stdout=log,stderr=log,env=env,check=True)
    for h in fresh:
        if h in todo:
            for ext in ['.dxil','.root']:(dest/(h+ext)).replace(stage/(h+ext))
        for ext in ['.layout','.ssa','.root']:
            src=cg/(h+ext);dst=stage/src.name
            if not dst.exists():os.link(src,dst)
            assert sha(dst)==sha(src)
        assert (stage/(h+'.dxil')).read_bytes()[:4]==b'DXBC'
    print('emitted',len(todo),'matched',len(fresh),'roots')
def convert():
    script=stage/'convert.py'
    src=(root/'msc/scripts/convert.py').read_text()
    for t,v in [("Path(__file__).resolve().parents[2]","Path(__file__).resolve().parents[4]"),
               ("folder=base/'replay/artifacts'","folder=Path(__file__).resolve().parent"),
               ("work=base/'msc/artifacts'","work=Path(__file__).resolve().parent")]:
        assert src.count(t)==1
        src=src.replace(t,v)
    script.write_text(src)
    pending=[h for h in fresh if not textpath(h,'msc').exists()]
    if pending:
        with (cr/'convert.log').open('a') as log:sp.run([sys.executable,script,*pending],stdout=log,stderr=log,check=True)
def air(impl=None):
    import rt_air
    import traceback,contextlib
    fn=rt_air.generate
    generate=FunctionType(fn.__code__,dict(fn.__globals__,a=stage))
    with (cr/'direct.log').open('a') as log,contextlib.redirect_stdout(log):
        for h in fresh:
            if libpath(h,'direct').exists():continue
            print(h,'begin',file=log,flush=True)
            try:generate(h,True,impl or rt_air.RT,None)
            except Exception:traceback.print_exc(file=log)
    print('pending',[h for h in fresh if not libpath(h,'direct').exists()])
def crosscheck(mode):
    rec=[]
    for h in fresh:
        src=stage/(h+'.ssa');dx=stage/(h+'.dxil.dis');dll=stage/(h+'.dxil')
        assert sha(src)==sha(cg/src.name) and sha(stage/(h+'.root'))==sha(cg/(h+'.root'))
        tally=Counter(re.findall(r' call (dx\.op\.\S+) ',src.read_text()))
        assert tally==Counter(re.findall(r'\bcall [^@\n]+@(dx\.op\.[^(]+)\(',dx.read_text()))
        assert re.search(r'NumThreads=\(8,\s*4,\s*1\)',dx.read_text())
        for route in ['msc','direct']:
            ll=textpath(h,route);mt=libpath(h,route)
            if not mt.exists():print('missing',h,route);continue
            assert 'dx.op.' not in ll.read_text()
            rec.append([h,route,sha(src),sha(dll),sum(tally.values()),sha(ll),sha(mt),mt.stat().st_size])
    store_table(cr/'compile.csv','hash path graph dxil calls air library bytes',rec,mode)
    print('matched',len(rec),'libraries',Counter(q[1] for q in rec))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='emit':msc_export()
        elif arg=='convert':convert()
        elif arg=='air':air()
        else:crosscheck(arg)
