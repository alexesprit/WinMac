"""Test the cost of a finite EarlyCSE search budget without adding memory annotations."""
from corpus_cap import *
from corpus_native import ac,capture
from statistics import median
extra=record/'budget';extra.mkdir(exist_ok=True)
scope=local/'budget';scope.mkdir(exist_ok=True)
modes=('baseline','0','500','65536')
def targets(label):
    if label=='pilot':return [(v,'stock') for v in special+[resolve,hair,gather]]+[(resolve,'prefix')]
    if label=='panel':return [(h,k) for h in lp.targets if h!=resolve for k in ('stock','prefix')]
    raise ValueError(label)
def cohort(label):return modes if label=='pilot' else ('baseline','500')
def source(h,arm):
    if arm=='stock':return file(h,'baseline')
    return lp.source(h,arm)
def candidate(h,arm,tag):
    if tag=='baseline' and h in lp.targets and h!=resolve:return lp.source(h,arm)
    if arm=='stock' and h in special+pilot and tag in ('baseline','500'):
        return file(h,'baseline' if tag=='baseline' else 'early')
    return scope/(h+'-'+arm)/(tag+'.metallib')
def create(task,h,arm,tag,t):
    p=candidate(h,arm,tag)
    src=source(h,arm);b=src.read_bytes()
    if tag=='baseline':
        if task=='run' and not p.exists():
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(b)
        assert p.read_bytes()==b
        return p,t
    pp=p.with_suffix('.ll')
    if task=='run' and not pp.exists():
        p.parent.mkdir(exist_ok=True)
        r=sp.check_output([lp.metal(),'-earlycse-mssa-optimization-cap='+tag,
                           '-passes=function(early-cse<memssa>)','-o','-','-'],input=t.encode())
        w=lp.word(r)
        pp.write_text(lp.typed(w))
        p.write_bytes(pack(b,w))
    x=pp.read_text()
    if task=='run':assert lp.typed(unwrap(p.read_bytes()))==x
    assert '!invariant.load' not in x
    assert x.count('store ')==t.count('store ')
    for a,v in lp.edges(t).items():
        if 'barrier' in a or 'write' in a or 'atomic' in a:assert lp.edges(x)[a]==v
    return p,x
def build(task,label):
    data=[]
    for h,arm in targets(label):
        if h in lp.targets:assert sha(file(h,'baseline'))==sha(lp.source(h,'stock'))
        path=scope/(h+'-'+arm)
        q=path/'input.ll'
        if task=='run' and not q.exists():
            path.mkdir(exist_ok=True)
            if arm=='stock':shutil.copyfile(local/(h+'.ll'),q)
            else:q.write_text(lp.typed(unwrap(source(h,arm).read_bytes())))
        t=q.read_text()
        for tag in cohort(label):
            p,x=create(task,h,arm,tag,t)
            if h in special+[hair] and tag!='baseline':assert x==(work/h/f'cap-{tag}.ll').read_text()
            n=Counter()
            for line in x.splitlines():
                if ' = load ' in line:
                    _,_,tp,space,kind,addr=unpack(line)
                    n[space]+=1
                    if kind=='ptr':n['ptr']+=1
            data.append([h,arm,tag,sha(source(h,arm)),sha(p),sha(x.encode()),sha(sanitize(x).encode()),
                         len(x),x.count(' = load '),n[1],n[2],n['ptr'],x.count(' = getelementptr '),x.count(' = phi ')])
        print(h[:5],arm,[r[8:12] for r in data[-len(cohort(label)):]],flush=True)
    write(extra/(label+'-build.csv'),'hash arm budget source library text body size loads device constant handle gep phi',data,task)
def native(task,label):
    limit={r['hash']:[r[x] for x in 'xyz'] for r in rows(reports/'selected.csv')}
    cap=FunctionType(ac.archive.__code__,dict(vars(ac),logs=extra))
    info0={(r['hash'],r['arm'],r['budget']):r for r in rows(extra/(label+'-build.csv'))}
    data=[]
    for h,arm in targets(label):
        for tag in cohort(label):
            p=candidate(h,arm,tag)
            assert sha(p)==info0[h,arm,tag]['library']
            # Reuse only an exact library in the same program and frontend.
            provider=next(value for value in ['baseline','500','0','65536']
                          if value in cohort(label) and info0[h,arm,value]['library']==info0[h,arm,tag]['library'])
            p=candidate(h,arm,provider)
            assert sha(p)==info0[h,arm,tag]['library']
            a=limit.get(h,['32','1','1'])
            if label=='panel' and provider=='baseline':
                path=ac.u.native_path(p).with_suffix('.obj')
                o=ac.u.info(path)
                src=Path(str(p)+'.archive')
                assert src.read_bytes().count(o['main'])==1 and ac.u.native_path(p).read_bytes()==o['main']
                prior,=[r for r in rows(lp.raw/'native.csv') if (r['hash'],r['arm'],r['mode'])==(h,arm,'closed')]
                assert prior['original_main']==sha(o['main'])
                z=[sha(src),'','',*ac.u.identify(p),len(o['prefix']),sha(o['prefix']),len(o['relocs']),sha(path)]
            elif p.parent.parent!=scope:z=capture('audit',p,a)
            else:z=cap(task,p,a)
            q=ac.u.info(ac.u.native_path(p).with_suffix('.obj'))
            if tag=='baseline':original=q
            same=[int(q[x]==original[x]) for x in ('main','prefix','__GPU_METADATA','relocs')]
            data.append([h,arm,tag,sha(p),*z,provider,*same])
        print(h,arm,[(v[8],v[9],v[10],v[-4]) for v in data[-len(cohort(label)):]],flush=True)
    write(extra/(label+'-native.csv'),'hash arm budget lib archive simd tg main bytes f0 f14 pre hashpre relocs obj provider same_main same_pre same_md same_reloc',data,task)
if __name__=='__main__':
    task,label,*steps=sys.argv[1:];assert task in ('run','audit')
    for step in steps:{'build':build,'native':native}[step](task,label)
