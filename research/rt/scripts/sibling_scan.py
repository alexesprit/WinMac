"""Host-only transfer screen. Build the typed interpreter bytecode when supported."""
from water_cases import *
import resolve_code,traceback
from contextlib import redirect_stdout
home=root/'rt/artifacts/siblings'
logs=root/'rt/raw/siblings'
for d in (home,logs):d.mkdir(exist_ok=True)
def records(p):
    with p.open() as f:return list(csv.DictReader(f))
def lookup(name,rows):return [r for r in rows if r['hash']==name]
def load_info():
    guards=records(root/'rt/raw/ssa-mask/guards.csv')
    visits=records(l/'shapes.csv')
    return {h:([z for z in lookup(h,guards) if z['result']=='eligible'],[v for v in lookup(h,visits) if v['form']=='single' and v['kind']=='1']) for h in resolve_code.resolves}
info=load_info()
def layout(h):
    sig,count=(direct/(h+'.layout')).read_text().splitlines()
    assert sig==(direct/(focus+'.layout')).read_text().splitlines()[0] and 0<int(count)<=32
    return int(count)
def runone(h,extended=False):
    text=(space/'compile.py').read_text()
    names=[q.removeprefix('OP_') for q in (space/'ops.h').read_text().split('{ ')[1].split(' }')[0].split(', ')]
    frame=dict(vars(resolve_code),dest=home,ops=names,focus=h)
    exec(compile(text,str(space/'compile.py'),'exec'),frame)
    log=logs/(h+'.log')
    if extended:log=logs/('more-'+h+'.log')
    with log.open('w') as log,redirect_stdout(log):
        try:
            if extended:layout(h)
            else:assert sha(direct/(h+'.layout'))==sha(direct/(focus+'.layout'))
            assert rows[h]['geometry']=='32x1x1' and rows[h]['mode']=='0'
            g=resolve_code.Resolve(h)
            frame['make'](g)
            slots=home/(h+'.slots')
            reference=set((space/(focus+'.slots')).read_text().splitlines())
            ss=set(slots.read_text().splitlines())
            a=(home/(h+'.ops')).read_bytes()
            nb,nop,ni=struct.unpack_from('<III',a)
            assert 0<nb<2048 and len(g.br)==nb and 0<nop<104096 and len(a)==(3+nb+ni+70+20*nop)*4
            if h==focus:assert sha(home/(h+'.ops'))==sha(space/(h+'.ops')) and not ss^reference
            for s in ss:
                i,k=map(int,s.split())
                assert 0<=i<300 or (i,k)==(999,11)
            return ['ok',nb,nop,' '.join(sorted(ss-reference)),' '.join(sorted(reference-ss)),sha(slots),sha(home/(h+'.ops'))]
        except Exception as ex:
            traceback.print_exc(file=log)
            at=traceback.extract_tb(ex.__traceback__)[-1]
            return [f'{type(ex).__name__} {at.name} {at.lineno} {str(ex)[:96]}',0,0,'','','','']
def build(hashes,kind):
    path=logs/(kind+'.csv')
    done={r['hash']:r for r in records(path)} if path.exists() else {}
    with path.open('a',buffering=1) as fp:
        wri=csv.writer(fp)
        if not fp.tell():wri.writerow('hash ms guards loads status blocks ops added lost slots bytecode'.split())
        for h in hashes:
            if h in done:continue
            z,g=info[h];assert [v['fields'] for v in g]==['0','3']
            out=runone(h,kind=='more')
            wri.writerow([h,rows[h]['profile_ms'],len(z),' '.join(r['loads'] for r in z),*out])
            print(h,out[:5],flush=True)
    print(kind,Counter(r['status'] for r in records(path)))
def select():
    return [h for h,(z,v) in info.items() if any(q['loads']=='70' for q in z)]
if __name__=='__main__':
    if sys.argv[1]=='first':build(select(),'initial')
    if sys.argv[1]=='all':build([h for h in info if h not in select()],'other')
    if sys.argv[1]=='more':build([r['hash'] for r in records(logs/'other.csv') if r['status'].startswith('AssertionError runone')],'more')
