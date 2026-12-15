"""Transfer checks on the original 20 Resolve programs, with and without prefix lowering."""
from corpus_budget import *
def join(task):
    summaries=[];timings=[];lookup={}
    for label in ('pilot','panel'):
        metrics=rows(extra/(label+'-build.csv'))
        native0=rows(extra/(label+'-native.csv'))
        pairs=defaultdict(dict)
        for info,s in zip(metrics,native0,strict=True):
            h,arm,budget=[s[x] for x in ('hash','arm','budget')]
            assert [info[x] for x in ('hash','arm','budget')]==[h,arm,budget] and info['library']==s['lib']
            if h not in lp.targets:continue
            pairs[h,arm][budget]=dict(info,**s)
        for (h,arm),data in pairs.items():
            b,e=data['baseline'],data['500']
            delta=[int(e[k])-int(b[k]) for k in ('loads','device','constant','bytes','f0','f14','pre')]
            lookup[h,arm]=delta
            summaries.append([h,arm,*delta,*[e[k] for k in ('same_main','same_pre','same_md','same_reloc')]])
        for mode in ['lit.fade.4','lit-uneven','late-uneven']:
            d=extra/label/'early'
            total=len(pairs)
            for n,copies in [(1,1),(256,2)]:
                cases=rows(d/f'{mode}-{n}.csv')
                assert len(cases)==2*copies*total
                assert all(r['err290']==r['err292']==r['overlaps']=='0' for r in cases)
            groups=defaultdict(dict)
            for row in rows(d/(mode+'-pairs.csv')):
                arm=row['contrast']
                if arm in ('stock','prefix'):
                    groups[row['hash'],arm][row['order']]=row
            assert groups.keys()==pairs.keys()
            for (h,arm),z in groups.items():
                a,b=z['a'],z['b']
                changes=[float(m['change']) for m in (a,b)]
                timings.append([h,mode,arm,*lookup[h,arm],*changes,median(changes),int(max(changes)<0),int(min(changes)>0),
                                int(a['wins'])+int(b['wins']),median(float(x['src_us']) for x in (a,b)),median(float(x['dst_us']) for x in (a,b))])
    assert len(summaries)==40 and len(timings)==120
    write(extra/'resolved.csv','hash arm loads device constant bytes f0 f14 pre same_main same_pre same_md same_reloc',summaries,task)
    write(extra/'times.csv','hash case arm loads device constant bytes f0 f14 pre forward reverse paired faster slower wins source dest',timings,task)
    data=[]
    for arm in ('stock','prefix'):
        arm0=[r for r in summaries if r[1]==arm]
        print(arm,sum(r[2] for r in arm0),sum(int(r[-4]) for r in arm0),'main equal',
              'median bytes',median(r[5] for r in arm0),'median f14',median(r[7] for r in arm0))
        for case in ('lit.fade.4','lit-uneven','late-uneven'):
            t=[r for r in timings if r[1:3]==[case,arm]]
            assert len(t)==20
            vals=[r[12] for r in t]
            x=[arm,case,median(vals),min(vals),max(vals),sum(r[13] for r in t),sum(r[14] for r in t),
               sum(r[15] for r in t),median(r[16] for r in t),median(r[17] for r in t)]
            print(*x);data.append(x)
    write(extra/'overall.csv','arm case paired min max faster slower wins source dest',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    join(task)
