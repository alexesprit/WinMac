"""Pair timing within rotations and preserve an unedited control for every path."""
from residual_run import *
def score(task,phases=('forward','back'),families=cases,ids=runner.cases[:6],where=raw,name='comparisons'):
    panel=[]
    for case in ids:
        records=[json.loads((where/k/case/'output/report.json').read_text())['runs'] for k in phases]
        for group in families:
            for v,w in [('original','repacked'),('repacked','native'),('original','native')]:
                keys=[group+'_'+v,group+'_'+w]
                X=[];Y=[];total=[];med=[]
                for r in records:
                    x,y=([t*1000 for t in r[key]['samples_ms']]for key in keys)
                    X+=x;Y+=y
                    z=[100*(b/a-1)for a,b in zip(x,y,strict=True)]
                    total+=z;med.append(median(z))
                rec=[case,group,v,w,len(X),median(X),median(Y),*med,median(total),sum(j<0 for j in total)]
                panel.append(rec)
                if v=='repacked':
                    print(case,group,*['%.2f'%t for t in rec[5:-1]],rec[-1])
    save(where/(name+'.csv'),'case group left right pairs base_us alt_us forward back paired wins',panel,task)
    for group in families:
        print(group)
        for i in (0,1,2):
            results=[r for r in panel[i::3] if r[1]==group and not r[0].startswith('layout-8-')]
            if not results:continue
            print(*results[0][2:4],*[round(median(r[t]for r in results),2)for t in [7,8,9]],
                  'both',sum(max(r[7:9])<0 for r in results),'of',len(results))
if __name__=='__main__':
    task,=sys.argv[1:];assert task in ('run','audit')
    score(task)
