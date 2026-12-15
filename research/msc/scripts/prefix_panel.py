"""Exercise the private Rust guard across all retained programs. Offline only."""
from prefix_build import *
from collections import Counter,defaultdict
from types import FunctionType
from prefix_routes import library,generate
panel=log/'panel'
panel.mkdir(exist_ok=True)
def table(path):
    with path.open() as f:return list(csv.DictReader(f))
def selected():
    r=table(panel/'screen.csv')
    assert len(r)==len(rows) and len(set(q['program'] for q in r))==len(rows)
    return [q['program']+'-all' for q in r if int(q['sites'])]
def record(mode,key,columns,lines):
    path=panel/(key+'.csv')
    if mode=='audit':
        assert [[q[k] for k in columns.split()] for q in table(path)]==[list(map(str,r)) for r in lines]
        return
    with path.open('w') as f:
        w=csv.writer(f);w.writerow(columns.split());w.writerows(lines)
def screen(mode):
    expected=defaultdict(list)
    for row in table(root/'rt/raw/coeff/sites.csv'):
        if row['stage']=='ssa':expected[row['program']].append((row['block'][1:],'eq' if row['first']=='2' else 'uge',row['loads']))
    totals=Counter();allrows=[];guards=[]
    for h,r in rows.items():
        out,op=names(h,'all',False)
        emit=mode=='run' and not (out.exists() and op.exists() and 'written ' in op.read_text())
        path,trace,same=invoke(h,'all',False,emit=emit)
        raw=trace.read_text()
        found=re.findall(r'^candidate (\d+) (eq|uge) ([01]) (\d+)$',raw,re.M)
        denied=re.findall(r'^decline (\d+) (.+)$',raw,re.M)
        changed=re.findall(r'^transform (\d+) (\d+)$',raw,re.M)
        actual=[z[:3] for z in found];ref=expected[h]
        assert same==(not changed) and changed==[(b,'6' if p=='eq' else '7') for b,p,_ in actual]
        for b,why in denied:
            totals['decline-'+why]+=1;guards.append([h,b,why])
        misses=list((Counter(ref)-Counter(actual)).elements());extra=list((Counter(actual)-Counter(ref)).elements())
        totals.update(dict(programs=1,touched=int(not same),sites=len(changed),expected=len(ref),miss=len(misses),extra=len(extra)))
        if extra or misses:print(h,extra,misses,flush=True)
        allrows.append([h,r['family'],len(ref),len(found),len(denied),len(misses),len(extra),int(same),
                        path.stat().st_size-file(h,'.dxil').stat().st_size,sha(path),sha(path.with_suffix('.ssa'))])
    record(mode,'guard','program block reason',guards)
    record(mode,'screen','program family signature sites declines missing extra same delta dxil ssa',allrows)
    print(totals)
def prove(mode):
    import prefix_proof
    t=[]
    for name in selected():
        line=prefix_proof.audit(name[:16],False,'all')
        print(*line,flush=True);t.append(line)
    record(mode,'proof','name expected sites blocks unchanged sha',t)
def route(stage):
    # Keep the focus PSOs and libraries from the timing study.
    keys=[q for q in selected() if q[:16]!=focus and not library(q,stage).exists()]
    for j in range(0,len(keys),10):generate(stage,keys[j:j+10])
def archive(stage):
    import water_archive as arc
    FunctionType(arc.gather.__code__,dict(vars(arc),b=art,l=panel,lib=library))(stage,selected())
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op in ('run','audit'):screen(op)
        elif op in ('msc','direct'):route(op)
        elif op=='archive':
            for stage in ('msc','direct'):archive(stage)
        elif op in ('prove','verify'):prove('audit' if op=='verify' else 'run')
        else:raise ValueError(op)
