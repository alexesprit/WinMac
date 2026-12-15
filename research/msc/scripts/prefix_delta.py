"""Separate static code and ABI observations from timing."""
from prefix_panel import *
import coeff_scan as scan
from ssa_compare import counts
from statistics import median
sys.path.insert(0,str(root/'agx/scripts'))
from meta import fields,info
def summary(stage,k,numbers):
    print(stage,k,len(numbers),min(numbers),median(numbers),max(numbers),
          'down',sum(i<0 for i in numbers),'up',sum(i>0 for i in numbers),flush=True)
def ir(mode):
    out=[];totals=defaultdict(list);changes=defaultdict(Counter)
    expected=Counter(q['program'] for q in table(root/'rt/raw/coeff/sites.csv') if q['stage']=='ssa')
    for name in selected():
        h=name[:16]
        for stage,suffix in [('ssa','.ssa'),('dxil','.dxil.dis'),('msc','-typed.original.ll'),('direct','-rt-final.ll')]:
            x=scan.paths(h)[stage];y=art/(name+suffix)
            def measure(p):
                text=p.read_text()
                return [len(list(scan.candidates(stage,text))),text.count(' i32 select ' if stage=='ssa' else ' = select i1 ')]
            a,b=measure(x);c,d=measure(y)
            assert a==expected[h] and c==0,(h,stage,a,c)
            diff=counts(y,stage=='ssa');diff.subtract(counts(x,stage=='ssa'))
            z={op.decode():v for op,v in diff.items() if v}
            changes[stage].update(z)
            out.append([name,stage,a,c,b,d,d-b,json.dumps(z,sort_keys=True),sha(x),sha(y)])
            totals[stage].append(d-b)
    record(mode,'ir','name stage old_chains new_chains old_selects new_selects delta delta_calls ref sha',out)
    for stage,v in totals.items():
        summary(stage,'selects',v);print(stage,changes[stage])
def object_data(lib):
    arc=Path(str(lib)+'.archive')
    obj=Path(str(arc)+'.obj')
    body=Path(str(arc)+'.bin')
    assert body.read_bytes()==info(obj)['main']
    data=fields(obj);assert data[3]==data[6] and data[4]==0
    return [body.stat().st_size,data[0],data[3],sha(body),sha(arc),sha(obj)]
def native(mode):
    out=[];device={q['kernel']:q for q in table(log/'native.csv')}
    for stage in ('msc','direct'):
        raw=table(panel/(stage+'-arch.csv'))
        assert [z['name'] for z in raw]==selected()
        delta=[];private=[];regs=[]
        for q in raw:
            name=q['name'];h=name[:16]
            before=file(h,'.metallib') if stage=='msc' else direct/(h+'-rt.metallib')
            now=library(name,stage)
            x=object_data(before);y=object_data(now)
            assert q['route']==stage and q['groups']=='32' and q['tg']=='0'
            assert q['library']==sha(now) and q['native']==y[3] and int(q['bytes'])==y[0]
            assert int(q['old'])==x[0] and int(q['delta'])==y[0]-x[0]
            if h==focus:
                assert x[3]==device[stage+'-stock-parent']['sha'] and y[3]==device[stage+'-stock-joint']['sha']
            delta.append(y[0]-x[0]);regs.append(y[1]-x[1]);private.append(y[2]-x[2])
            out.append([name,stage,delta[-1],regs[-1],private[-1],sha(before),sha(now),*x,*y])
        print(stage,'same main',sum(q['same']=='True' for q in raw))
        for k,v in [('bytes',delta),('register_proxy',regs),('private',private)]:summary(stage,k,v)
    cols='bytes f0 f14 main archive object'.split()
    record(mode,'native','name stage dbytes df0 df14 oldlib library '+' '.join(['old_'+q for q in cols]+cols),out)
if __name__=='__main__':
    for cmd in sys.argv[2:] or ['ir','native']:{'ir':ir,'native':native}[cmd](sys.argv[1])
