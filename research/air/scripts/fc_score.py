"""Order-matched direction checks and A/A comparison for the optional layout experiment."""
from fc_time import *
from collections import defaultdict
def score(task):
    values=rows(raw/'pairs.csv')
    assert len(values)==192
    output=[];buckets=[]
    for group in ['both','87df','8a7b']:
        for stage in mx.compilers:
            def choose(arm):
                recs=[v for v in values if (group=='both'or v['hash'].startswith(group)) and v['stage']==stage and v['arm']==arm]
                return {(v['hash'],int(v['live']),int(v['reverse'])):v for v in recs}
            control=choose('duplicate')
            for arm in ['duplicate','early','late','empty','inside','placement']:
                comp=choose(arm)
                assert comp.keys()==control.keys() and len(control)==(16 if group=='both' else 8)
                def nums(k):return [float(q[k])for q in comp.values()]
                changes=nums('encoder')
                together=strong=slower=0
                for h,b,r in comp:
                    if r:continue
                    keys=[(h,b,i)for i in [0,1]]
                    a,z=[float(comp[k]['encoder'])for k in keys]
                    c,d=[abs(float(control[k]['encoder']))for k in keys]
                    together+=max(a,z)<0
                    slower+=min(a,z)>0
                    strong+=a<-c and z<-d
                    if group=='both':
                        buckets.append([h,stage,arm,b,a,z,c,d,int(a<-c and z<-d),int(a>c and z>d)])
                result=[group,stage,arm,len(changes),median(changes),median(nums('command')),median(map(abs,changes)),
                        min(changes),max(changes),sum(v<0 for v in changes),together,slower,strong,
                        int(sum(nums('wins'))),median(nums('before')),median(nums('after'))]
                print(*result[:3],round(result[4],2),round(result[6],2),*result[9:13])
                output.append(result)
    save(raw/'summary.csv','group stage arm orders encoder command magnitude min max faster two_wins two_losses two_clear wins before after',output,task)
    save(raw/'directions.csv','hash stage arm live forward reverse dup_fwd dup_rev wins_beyond_control losses_beyond_control',buckets,task)
if __name__=='__main__':
    task,=sys.argv[1:]
    assert task in ('run','audit')
    score(task)
