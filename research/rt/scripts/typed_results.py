"""Summarize each ordering separately; the dispatch is the timing unit."""
from typed_time import *
def stats():
    data=list(csv.DictReader((save/'timing.csv').open()))
    results=[]
    for key in targets:
        cpu=verify_both(key,256)
        for sign in ['a','b']:
            current=[r for r in data if r['name']==f'time-{key}-{sign}']
            assert [r['kind'] for r in current]==rotation[::(1 if sign=='a' else -1)]
            assert all(r['samples']=='9' and r['overlaps']=='0' and r['err292']=='0' and r['err290']=='0' for r in current)
            vals={r['kind']:float(r['med']) for r in current}
            imp=[(vals[a]-vals[b])/vals[a]*100 for a,b in [('msc','lane'),('direct','own')]]
            line=[key,sign,*cpu[2:6],*[vals[k] for k in rotation],*imp]
            results.append(line)
            print(*line[:6],*(round(x,2) for x in line[6:]))
    assert len(data)==len(results)*len(rotation)
    with (save/'ratio.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['case','order','union','checks','active','skips',*rotation,'msc_saved_pct','direct_saved_pct'])
        w.writerows(results)
if __name__=='__main__':stats()
