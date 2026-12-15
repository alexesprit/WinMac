"""Summarize paired GPU timestamps by program and case without pooling divergent run orders."""
from view_device import *
from collections import defaultdict

def timing(targets,tag,labels=labels0,home=stems):
    data=[];checks=[]
    for h in targets:
        shelf=home(h)[1]/tag
        refs={(r['case'],r['groups']):shelf/r['source'] for r in rows(stems(h)[1]/'commands.csv')}
        for label in labels:
            ck=rows(shelf/(label+'-device.csv'))
            assert len(ck)==12
            assert all(r['err290']==r['err292']==r['overlaps']=='0' for r in ck)
            assert Counter(r['order'] for r in ck)==dict(check=4,a=4,b=4)
            for r in ck:
                p=shelf/r['name']
                manifest=json.loads((p/'run.json').read_text())
                i=manifest['libs'].index(r['kind'])
                for slot in (290,292,294):
                    assert sha(p/f'gpu-{i}-{slot}.bin')==sha(refs[label,r['groups']]/f'ref-{slot}.bin'),(r['name'],slot)
            checks.extend(ck)
            data.extend(rows(shelf/(label+'-pairs.csv')))
    print(tag,'checks',len(checks),'planes',3*len(checks))
    return data

fields='cohort case contrast orders median ratio wins both opposite minimum maximum paired_wins paired_trials across_programs source_us dest_us'
def group(tag,data,labels=labels0):
    for which in ['total',*labels]:
        for name in dict.fromkeys(v['contrast'] for v in data):
            rs=[r for r in data if (which=='total' or r['case']==which) and r['contrast']==name]
            cells=defaultdict(dict);by=defaultdict(list)
            for row in rs:
                j=row['hash'],row['case']
                assert row['order'] not in cells[j]
                cells[j][row['order']]=float(row['paired'])
                by[row['hash']].append(float(row['paired']))
            assert all(set(v)=={'a','b'} for v in cells.values())
            v=[float(r['paired'])for r in rs]
            stats=[tag,which,name,len(v),median(v),median(float(r['ratio']) for r in rs),
                   sum(x<0 for x in v),sum(max(row.values())<0 for row in cells.values()),
                   sum(min(row.values())<0<=max(row.values()) for row in cells.values()),
                   min(v),max(v),sum(int(r['wins'])for r in rs),11*len(v),
                   sum(median(row)<0 for row in by.values()),
                   *[median(float(r[f])for r in rs) for f in ('src_us','dst_us')]]
            if which=='total':print(*[round(x,3)if isinstance(x,float)else x for x in stats])
            yield stats
def summary(task):
    agg=[]
    for tag in ('clean-all','orig-all','split-msc','split-direct'):
        targets=target_set('pilot' if tag.startswith('split')else'panel')
        data=timing(targets,tag)
        agg.extend(group(tag,data))
    write(log/'summary.csv',fields,agg,task)
    for s in compilers:
        rows0=[r for h in lp.targets for r in rows(stems(h)[1]/'native-clean-all.csv')if r['stage']==s]
        before=rows0[::2];after=rows0[1::2]
        assert all(x['mode']=='clean' and y['mode']=='all' for x,y in zip(before,after))
        print(s,'identical cleanup',sum(int(x['same_main'])for x in before))
        for field in ['bytes','f14','relocs']:
            diffs=[int(y[field])-int(x[field])for x,y in zip(before,after)]
            print(s,field,'deltas',min(diffs),median(diffs),max(diffs),'smaller',sum(x<0 for x in diffs))
if __name__=='__main__':
    task,=sys.argv[1:];assert task in ('run','audit')
    summary(task)
