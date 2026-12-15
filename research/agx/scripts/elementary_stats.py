"""Score held-out exp/log tags against complete single- and joint swap evidence."""
from elementary_panel import *
def run():
    data={}
    for key in ('fit','held','local'):
        for z in csv.DictReader((r/('panel-'+key+'.csv')).open()):
            pair=z['hash'],z['path']
            assert key!='local' or data[pair]['status']=='baseline'
            data[pair]=z
    assert len(data)==262 and all(z['status']=='ok' for z in data.values())
    tagged=Counter();miss=Counter();swaps=Counter()
    for (h,path),z in data.items():
        if h in train:continue
        assert z['set']=='held'
        for row in csv.DictReader((work/(h+'-'+path)/'holdout.csv').open()):
            op=row['op']
            assert row['differential']=='1'
            tagged[op,int(row['predicted'])]+=1
            if row['predicted']=='0':miss[row['context']]+=1
        if path=='msc':
            peer=data[h,'direct']
            swaps[(int(z['log'])-int(peer['log']),int(z['exp'])-int(peer['exp']))]+=1
    print('held',tagged,'missed layouts',len(miss),'count deltas MSC-direct',swaps)
    print('misses',miss.most_common(8))
    with (r/'unmatched.csv').open('w') as f:
        w=csv.writer(f);w.writerow('signature occurrences'.split());w.writerows(miss.most_common())
    values=[]
    for z in csv.DictReader((r/'panel-local.csv').open()):
        h,path=z['hash'],z['path']
        d=work/(h+'-'+path)
        before=(d/'baseline.bin').read_bytes()
        after=(d/'baseline.metallib.bin').read_bytes()
        assert digest(after)==data[h,path]['baseline']
        ds=[i for i,l,m in changes(before,after)]
        lo,hi=ds[0],ds[-1]
        same=sorted(before)==sorted(after)
        values.append([h,path,len(after)-len(before),len(ds),lo,hi,hi-lo+1,int(same),int(sorted(scan(before))==sorted(scan(after))),digest(before),digest(after)])
    print('mismatched controls',len(values),'size deltas',Counter(x[2] for x in values),'common spans',Counter(x[6] for x in values).most_common(5),'byte multiset preserved',sum(x[7] for x in values),'selector sites equal',sum(x[8] for x in values))
    with (r/'offline-deltas.csv').open('w') as out:
        w=csv.writer(out);w.writerow('hash path length changes first last span same_bytes same_sites offline runtime'.split());w.writerows(values)
if __name__=='__main__':run()
