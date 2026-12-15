"""Summarize held-out tests without scoring unmatched controls or changing masks."""
from exp_score import *
def results():
    version()
    seq={q['hash']:q for q in candidates()}
    assert len(seq)==124 and not set(seq)&known()
    o={r['hash']:r for r in read(rawdir/'offline.csv')}
    r={v['hash']:v for v in read(rawdir/'runtime.csv')}
    assert set(o)=={h for h,q in seq.items() if int(q['logexp'])}
    assert set(r)=={h for h,q in o.items() if q['status']=='baseline'}
    windows={q['context'] for q in read(rawdir/'fit-windows.csv')}
    tallies=Counter();examples=[];novel=set();used=set()
    for h,q in seq.items():
        lib,s,b=reference(q)
        ops=[p for p in matcher.finditer(s) if p[2]!='rsqrt']
        assert len(ops)==int(q['logexp']) and int(q['modern'])==len(dict(new.scan(b)))
        assert int(q['prior'])==len(dict(scan(b)))
        if not ops:
            assert not int(q['modern'])
            tallies['negative_programs']+=1;tallies['negative_bytes']+=len(b)
            continue
        mode='runtime' if h in r else 'offline'
        z=r.get(h,o[h]);assert z['control']==q['code']
        if z['status']!='ok':
            tallies[z['status']]+=1;continue
        tallies['scored']+=1;tallies['positive_bytes']+=len(b)
        for k in ('calls','selectors','old','old_miss','old_extra','new','miss','extra'):tallies[k]+=int(z[k])
        for row in read(files/h/(mode+'-sites.csv')):
            op=row['op'];w=row['window']
            assert row['seen']=='1'
            used.add(w)
            if w not in windows:
                novel.add(w);tallies['novel_sites']+=1
                tallies['novel_recognized']+=int(row['now'])
            tallies[op]+=1;tallies[op+'_hits']+=int(row['now'])
            if row['now']=='0':examples.append([h,row['pc'],op,w])
    with (rawdir/'miss.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash pc op window'.split());w.writerows(examples)
    tallies['different_windows']=len(used);tallies['novel_windows']=len(novel)
    with (rawdir/'results.json').open('w') as f:json.dump(tallies,f,sort_keys=True,indent=2)
    print(tallies)
if __name__=='__main__':results()

