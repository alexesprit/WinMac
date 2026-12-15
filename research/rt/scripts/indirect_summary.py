"""Summarize panel medians and verify the counts underlying the report."""
from indirect_place import *
from collections import Counter
def ablation(task):
    data=[];stats=[];totals=[]
    for route in ('msc','direct'):
        for group in ('full','part'):
            z=[r for j in (0,1) for r in read(raw/f'{group}-{route}-{j}.csv')]
            assert len(z)==120
            for label in ['atomic','xmajor']:
                for name in ('same-original','same-heap','heap-change'):
                    rr=[q for q in z if q['order']==label and q['test']==name]
                    changes=[float(q['change']) for q in rr]
                    assert len(changes)==20
                    row=[group,route,label,name,ci.med(changes),ci.med(list(map(abs,changes))),
                         ci.med([float(q['main_change']) for q in rr]),sum(v<0 for v in changes),min(changes),max(changes)]
                    data.append(row)
                    if name=='heap-change':print(*row)
            entries=len(read(raw/f'{group}-check.csv'))
            total=sum(int(q['entries']) for q in read(raw/f'{group}-check.csv'))
            totals.append([group,route,entries*2,entries*2*8*9,2*8*9*total,entries*2*8*10])
        z=[r for j in [0,1] for r in read(raw/f'frozen-full-{route}-{j}.csv')]
        assert len(z)==80
        for label in ['atomic','copy','ymajor','xmajor']:
            rr=[q for q in z if q['order']==label]
            changes=[float(q['change']) for q in rr]
            assert len(changes)==20
            row=[route,label,ci.med(changes),sum(v<0 for v in changes),
                 *[ci.med([float(q[f]) for q in rr]) for f in ('main_change','orig_order','edit_order')]]
            stats.append(row);print('fixed',*row)
    save(raw/'summary.csv','group route order test change absolute main wins low high',data,task)
    save(raw/'frozen.csv','route order change wins gather orig_order edit_order',stats,task)
    save(raw/'coverage.csv','group route panels fresh entries images',totals,task)
def queues(task):
    rows=[]
    for route in ['msc','direct']:
        z=read(raw/('queue-'+route)/'paired.csv');assert len(z)==36
        cases=list(dict.fromkeys(q['case'] for q in z))
        controls=read(raw/('isolated-'+route+'.csv'));assert len(controls)==40
        for case in cases:
            for mode in ('stock','split','col','both'):
                row,=[q for q in z if q['case']==case and q['method']==mode]
                actions={q['option']:q['change'] for q in controls if q['case']==case and q['method']==mode}
                assert len(actions)=={'single':3,'four':7}.get(case,0)
                values=[route,case,mode,row['before'],row['after'],row['change'],row['consumer_change'],
                        *[actions.get(k,'') for k in ('same','idle','all','2','16','18','19')]]
                rows.append(values)
                if mode in ('stock','split') and actions:print('queue',*values)
    save(raw/'queues.csv','arm case method before after change gather same idle swapped c2 c16 c18 c19',rows,task)
if __name__=='__main__':
    task,*opts=sys.argv[1:]
    if 'panels' in opts:ablation(task)
    if 'queues' in opts:queues(task)
