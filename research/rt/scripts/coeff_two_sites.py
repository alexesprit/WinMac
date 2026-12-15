"""Factorial comparison for the earlier and later sites, with scalarized
nested ownership or the original traversal. All dispatches use existing hosts."""
from coeff_both import *
import coeff_pass as cp
import nested_device as nd
from contextlib import redirect_stdout
import io
from statistics import median
choices=['parent','eq','uge','joint']
def keyset(stage):
    libs={}
    for mode in ('stock','both'):
        for choice in choices:
            key=f'{stage}-{mode}-{choice}'
            libs[key]=nd.path(stage,mode) if choice=='parent' else directory/(key+'.metallib')
    return libs
def build(mode):
    for stage in nd.stages:
        original=nd.ir.code(stage);ref=list(cp.candidates(stage,original))
        assert len(ref)==5 and ref[0][2]==2 and ref[-1][2]==1
        for owner in ('stock','both'):
            source=original if owner=='stock' else nd.path(stage,owner).with_suffix('.ll').read_text()
            assert list(cp.candidates(stage,source))==ref
            g=cp.graph(source)
            eq=cp.Plan(g,ref[0],True);uge=cp.Plan(g,ref[-1])
            assert eq.equality and not eq.addr and not uge.equality
            for key in choices[1:]:
                tag=f'{stage}-{owner}-{key}'
                text=eq.apply(source,'pred') if key!='uge' else source
                if key!='eq':text=uge.apply(text,'pred')
                f=keyset(stage)[tag]
                if mode=='run':nd.ir.emit(stage,text,directory/tag)
                assert text==f.with_suffix('.ll').read_text()
                if key=='uge' and owner=='stock':assert sha(f)==sha(directory/(stage+'-pred.metallib'))
                print(tag,len(text),sha(f)[:10],flush=True)
def execute(mode,stage,label,n,order):
    table=keyset(stage)
    if order=='b':table=dict(list(table.items())[::-1])
    first=loc/f'{stage}-uneven-1-check'
    tag=f'{stage}-{label}-{n}-{order}';p=loc/tag
    time=order!='check'
    if p==first:exe=nd.b/'device'
    else:
        os.environ['SIBLING_ARCHIVES']=str(first)
        exe=nd.home/'warm-panel6' if time else nd.atlas/'reuse'
    env=nd.hostenv()
    for k in ('run7','check7'):env[k].__globals__['save']=loc
    with redirect_stdout(io.StringIO()):
        if mode=='gpu' and not p.exists():
            env['run7'](tag,label,n,reps=5 if time else 1,timer=time,admission=prepare,pool=table,exe=exe,strict=False)
        stats=env['check7'](tag,False)
    meta=json.loads((p/'run.json').read_text())
    assert meta['libs']==list(table) and meta['timer']==time and meta['proof']==prepare(label,n)
    assert meta['args'][0]==str(exe) and meta['args'][2]==str(nd.atlas/(focus+'.slots'))
    assert meta['key']==label and meta['n']==n
    samples=list(csv.DictReader((p/'device.csv').open()))
    def ts(k):return [float(q['us']) for q in samples if list(table)[int(q['index'])]==k and int(q['trial'])>0]
    rows=[]
    for i,q in enumerate(stats):
        k=q[1];base=k.split('-')[1]
        assert sha(p/(k+'.metallib'))==sha(table[k])
        assert sha(p/(k+'.metallib.archive'))==sha(first/(k+'.metallib.archive'))
        assert q[12]==sha(first/(k+'.metallib.archive.bin')) and q[13]==0
        fields=[label,n,order,k,q[5],q[8],q[11],q[12]]
        if time:
            assert q[14]==6 and q[15]>0 and len(ts(k))==5
            def ratio(parent):return round(median(100*(v/w-1) for v,w in zip(ts(k),ts(parent))),3)
            fields.extend([round(median(ts(k)),4),ratio(stage+'-stock-parent'),ratio(stage+'-'+base+'-parent')])
        else:fields+=['']*3
        rows.append(fields)
    print(tag,[(z[3][len(stage)+1:],z[4],z[5],z[-1]) for z in rows],flush=True)
    assert all(t[4]==t[5]==0 for t in rows)
    return rows
def sweep(mode,n,keys):
    for label in keys:
        out=[]
        for stage in nd.stages:
            for order in ['check'] if n==1 else ['a','b']:
                out+=execute(mode,stage,label,n,order)
        path=loc/f'summary-{label}-{n}.csv'
        data=['case groups order kernel err290 err292 bytes hash us vs_base vs_owner'.split(),*[list(map(str,z)) for z in out]]
        if mode=='gpu':
            with path.open('w') as f:csv.writer(f).writerows(data)
        assert data==list(csv.reader(path.open()))
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    else:sweep(sys.argv[1],int(sys.argv[2]),sys.argv[3:] or ['uneven',*[k for k in legal if k!='uneven']])
