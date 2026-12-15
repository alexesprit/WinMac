"""Report matched medians and same-code controls, retaining per-input signs."""
from place_grid import *
def summarize(task):
    output=[];recipes=[]
    def add(group,data,arm,mode,field):
        assert len(data)==20
        def values(u):return [float(q[field]) for q in u]
        changes=values(data)
        wins=sum(x<0 for x in changes)
        both=0
        for h,case,mask,_ in fd.panels():
            u=[q for q in data if q['hash']==h and int(q['mask'])==mask]
            x=values(u)
            assert len(x)==2
            both+=int(max(x)<0)
            recipes.append([group,arm,mode,field,h,mask,*x])
        row=[group,arm,mode,field,len(changes),round(median(changes),4),round(median(map(abs,changes)),4),
             min(changes),max(changes),wins,both]
        output.append(row)
        print(*row)
    for copies in [1,8]:
        ds=rows(ledger/('pairs.csv' if copies==1 else 'pairs-x8.csv'))
        for arm in arms:
            for k in modes[1:]:
                part=[q for q in ds if q['arm']==arm and q['before']=='base' and q['after']==k]
                add(f'intact{copies}',part,arm,k,'change')
        for tag,d in [('inline',ledger),('bridge',out/'bridge')]:
            dup=rows(d/f'controls-msc-heap-{copies}.csv')
            for a,b,name in [('stock','base','stock-control'),('heap','copy','heap-control'),('original','changed','heap')]:
                add(tag+str(copies),[q for q in dup if q['before']==a and q['after']==b],'msc',name,'change')
    split=rows(out/'split/pairs-x1.csv')
    for arm in arms:
        for k in modes[1:]:
            part=[q for q in split if q['arm']==arm and q['mode']==k]
            for col in ['change','producer_change','writer_change']:add('split1',part,arm,k,col)
    save(out/'summary.csv','group arm option metric n median median_absolute low high wins win_both',output,task)
    save(out/'recipes.csv','group arm option metric hash mask forward reverse',recipes,task)
    for k in ['primary','other']:
        tests=rows(out/f'depth/{k}-validation.csv')
        assert len(tests)==200 and {int(r['slot']) for r in tests if int(r['large'])}=={287}
        assert max(float(r['scaled']) for r in tests if r['slot'] in ('283','284'))<2e-7
    native=[r for k in ('pilot','family') for r in rows(out/(k+'-native.csv'))]
    assert len(native)==80
    for r in native:
        if r['tag']=='base':assert all(int(r[s]) for s in ('same_main','same_prefix','same_md','same_reloc'))
        elif series[r['hash']]['family']=='Gather' and r['tag'] in ('root','both'):
            assert (r['prefix'],r['f1'])==('64','48')
if __name__=='__main__':summarize(sys.argv[1])
