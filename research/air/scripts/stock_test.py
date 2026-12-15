"""Matcher perturbations, unsupported modes and untouched real-program census."""
from stock_demand import *
import csv,contextlib,io
r=Path(__file__).resolve().parents[2]
d=r/'replay/artifacts'
def test():
    s=(d/'current-typed.original.ll').read_text()
    out,t=prepare(s)
    assert (d/'stock-exact.canonical.ll').read_text()==out
    assert t=={'low':136,'high':72}
    g=Graph(s)
    name=next(k for k,v in g.node.items() if v.startswith('select i1 ') and prove(g,k))
    b=prove(g,name)
    for key,_,_ in rules:
        v=b[key];saved=g.node[v]
        g.node[v]=saved+' changed'
        assert not prove(g,name),key
        g.node[v]=saved
    for key,prev,new in [('abs','2147483647','2147483646'),('payload','511','255'),('nan','ugt','uge'),('bias','-939520001','-939520002'),('lsb',b['shift'],b['abs']),('abs',b['raw'],b['payloadshift']),('sticky','zext','sext')]:
        v=b[key];saved=g.node[v]
        g.node[v]=saved.replace(prev,new)
        assert not prove(g,name,True),key
        g.node[v]=saved
    assert len(rules)==37
    full=r/'direct/artifacts/full'
    for n,counts in [('rne',(0,4)),('round',(0,4)),('split',(0,4)),('rtz',(0,0)),('mixed',(0,2)),('arithmetic',(6,6))]:
        ll=(full/(n+'-typed.original.ll')).read_text()
        assert tuple(sum(prepare(ll,m)[1].values()) for m in [False,True])==counts,n
    for definition,expected in [('shl i32 %p, 16',1),('or i32 %p, 4',0),('shl i32 %p, 15',0),('shl nuw i32 %p, 16',0)]:
        graph=StockGraph(f'define void @test() {{\n  %q = {definition}\n  %r = lshr exact i32 %q, 16\n}}\n')
        assert graph.exact==expected
    print(len(rules),'node perturbations, 7 targeted mutations, 6 input controls and 4 exact-shift cases passed')
def scan():
    a=r/'msc/artifacts'
    files=sorted((a/'panel').glob('*-a-typed.original.ll'))+sorted((a/'inner/panel').glob('*-base-typed.original.ll'))
    with (r/'air/raw/stock-census.csv').open('w',buffering=1) as log:
        w=csv.writer(log);w.writerow('hash orig_32256 graph raw_graph removable'.split())
        for p in files:
            text=p.read_text()
            orig=sum(prepare(text)[1].values())
            ll,t=prepare(text,True)
            removed=0
            if t:
                g=StockGraph(ll)
                with contextlib.redirect_stdout(io.StringIO()):s,changes=g.transform('packed')
                removed=sum(z['replace'] for z in changes)
            w.writerow([p.name.split('-')[0],text.count(', 32256'),orig,sum(t.values()),removed])
if __name__=='__main__':
    test()
    if '--scan' in sys.argv:scan()
