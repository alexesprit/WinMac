"""Recalculate direct-vs-direct and MSC-vs-MSC deltas, also for the producers."""
from span_time import *
from queue_promote import qlog
from queue_overlap import check
def rel(left,right):
    return round(statistics.median(100*(x/y-1) for x,y in zip(left,right)),3)
def compare(line,mode):
    tag,h,case,plan,private,order,n,trial,*kinds=line.split()
    p=stats/tag
    if mode=='run' and not p.exists():job(line)
    summ=score(tag,'audit')
    meta=json.loads((p/'meta.json').read_text())
    assert kinds==meta['kinds'] and (meta['hash'][:4],meta['case'],meta['plan'])==(h,case,plan)
    assert [str(meta[key]) for key in ['private','order','sets','trials']]==[private,order,n,trial]
    assert not sum(q[12] for q in summ)
    if (p/'stages.csv').exists():stages(tag,'audit')
    ts=timing(meta,p)
    stage1=defaultdict(list)
    for row in read(p/'times.csv'):
        name=kinds[int(row['index'])]
        a,b,u,v=map(int,(row['c0'],row['c1'],row['g0'],row['g1']))
        # sampleTimestamps brackets just the submit/wait interval. The outer
        # wall timer may include CPU preemption outside those two calls.
        assert a==u and b==v and 0<b-a<=int(row['wall'])
        start,end,post,finish=[int(row[x]) for x in 'first0 first1 next0 next1'.split()]
        assert a<=start<end<=b
        if '-' in name:assert start<=post<finish<=b and end<=finish
        else:assert post==finish==0
        covered=end-start+finish-post-(max(0,end-post) if post else 0)
        assert covered<=float(row['us'])*int(n)*1010
        if not int(row['trial']):continue
        if b-a<0.95*int(row['wall']):print('outer wall gap',tag,row['trial'],name,int(row['wall'])-(b-a))
        stage1[name].append((end-start)*1e-3/int(n))
    source=samples/tag
    assert len(set(sha(f) for f in source.glob('*-voxel.records')))==1
    assert len(set(row[-1] for row in summ if row[8].endswith('-voxel')))==1
    assert all(row[11]==242760 for row in summ if row[8].endswith('-voxel'))
    med=statistics.median;data=[]
    for route in ('msc','direct'):
        prior=route+'-voxel' if tag.startswith('reg-') else route
        k=route+'-reg-voxel'
        data.append([tag,h,case,private,order,n,trial,route,prior,round(med(ts[prior]),4),
          round(med(ts[k]),4),rel(ts[k],ts[prior]),round(med(stage1[prior]),4),round(med(stage1[k]),4),
          rel(stage1[k],stage1[prior]),rel(ts['msc-clear'],ts['msc']) if 'msc-clear' in ts else ''])
    return data
def suite(mode):
    for n in [1,6]:check(n,'audit')
    rows=[]
    for line in Path(__file__).with_name('queue_cases.txt').read_text().splitlines():rows+=compare(line,mode)
    store_table(qlog/'comparisons.csv','tag hash case private order sets trials path prior prior_us promoted_us paired_pct prior_stage promoted_stage paired_stage_pct empty_pct',rows,mode)
    for k in rows:print(k[0],k[7],*k[9:])
if __name__=='__main__':suite(sys.argv[1])
