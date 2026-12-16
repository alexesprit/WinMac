"""Check historical dispatch forms separately from attributed timings and edits."""
from matrix_inputs import *
from itertools import groupby

def windows(task):
    abl=folder('MATRIX_ABLATION',study.parent/'ablate')
    ids=programs+vectors
    order={'tiled':[],'vector':[],'combined':[]}
    manifests=[];edits=[];launch=[];intervals=[];batches=[]
    active=[(abl,n)for n in ('orig3','sel','comp','glob','again')]+[(scale,n)for n in ('lo','mid','hi')]
    for path in [scale/'prepare.py',abl/'mix.py',abl/'digest.py',abl/'patch.py',abl/'controls.txt']:
        manifests.append([path,sha(path)])
    for d,name in active:
        grid=d/(name+'-grids.csv');timing=d/(name+'-times.csv')
        manifests.extend([[grid,sha(grid)],[timing,sha(timing)]])
        if d==abl:
            file=d/(name+'.expect');manifests.append([file,sha(file)])
            records={h:(n,arm)for h,s,n,arm,_ in json.loads(file.read_text()).values()if h in ids and s=='compute'}
            assert records.keys()==set(ids)
            for h in ids:edits.append([name,h,*records[h]])
        gridrows=rows(grid)
        t=[x for x in rows(timing)if 22<=int(x['frame'])<=41 and x['family']not in ('AS','render')]
        assert all((x['first'] in programs)==(x['family']in ('SmallMatMul','MatMul'))for x in t)
        total=math.fsum(float(x['us'])for x in t)
        by=[]
        for h,target in zip(programs,[15,33,33]):
            sel=[x for x in t if x['first']==h]
            assert all(x['switches']=='1'for x in sel)
            assert sum(int(x['calls'])for x in sel)==20*target
            cost=math.fsum(float(x['us'])for x in sel);by.append(cost)
            intervals.append([name,h,len(sel),target,cost/20,total/20,fraction(cost,total)])
        print(name,'tile share %.2f%%'% (100*sum(by)/total),'mean us',*[round(x/20,2)for x in by])
        for f in ('42','43','44','45'):
            co=[x for x in gridrows if x['frame']==f]
            a=[(x['hash'],x['kind'],*(int(x[k])for k in 'x y z tx ty tz'.split()))for x in co if x['hash']in ids]
            assert len(a)==170 and all(x[1]=='SCdirect'and min(x[2:])>0 for x in a)
            for k,sel in zip(order,[programs,vectors,ids]):
                q=tuple(x for x in a if x[0]in sel)
                if q not in order[k]:order[k].append(q)
                launch.append([name,f,k,order[k].index(q),len(q),sum(math.prod(x[2:5])for x in q)])
            # Runs in CPU direct stream only. Other encoders can intervene.
            lens=defaultdict(list)
            for h,ch in groupby((x for x in co if x['kind']=='SCdirect'),key=lambda x:x['hash']):
                if h in ids:lens[h].append(len(list(ch)))
            for h in ids:batches.append([name,f,h,len(lens[h]),sum(lens[h]),max(lens[h])])
    for k in order:print(k,len(order[k]),'patterns',len(order[k][0]),'calls')
    assert [len(q) for q in order.values()]==[1,1,4]
    assert all(sorted(v)==sorted(order['combined'][0])for v in order['combined'])
    for suffix,cols,table in [
        ('inputs','path sha',manifests),('fences','run hash sites variant',edits),
        ('launch','run frame class order calls groups',launch),('timing','run hash spans calls us attributed_us share',intervals),
        ('batches','run frame hash runs calls longest',batches)]:
        save(raw/('windows-'+suffix+'.csv'),cols,table,task)
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);windows(task)
