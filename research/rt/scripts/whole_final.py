"""Audit the full synthetic Gather stress set including the exponential substitution."""
from whole_exp_check import *
def active():
    for material,name in [([f'active-{h[:4]}-{m}' for h in (g,other) for m in range(2,6)],'stress'),
              ([f'serial-{h[:4]}-{m}-{rev}' for h,m in [(g,2),(g,3),(g,4),(g,5),(other,3)] for rev in (0,1)],'stress-serial')]:
        out=save(material,name)
        for row in out:
            tag,h,mode,host,k,words,eq,bad,maxrel,devdiff,*_=row
            assert not devdiff and words==3178624
            ref=f'active-776d-{mode}'
            seq=json.loads((r/tag/'meta.json').read_text())['order']
            for i in range(281,291):
                assert sha(a/tag/f'ref-{i}.bin')==sha(a/ref/f'ref-{i}.bin')
                assert sha(r/tag/f'gpu-{seq.index(k)}-{i}.bin')==sha(r/ref/f'gpu-0-{i}.bin')
    union=set()
    for h in [g,other]:
        visited=set()
        for m in range(6):
            tag=f'active-{h[:4]}-{m}' if m>=2 else f'whole-{h[:4]}-p{m}-0'
            hits=read(r/(tag+'.csv'))
            visited.update(x['block'] for x in hits if int(x['hits']))
        print(h,len(visited))
        if union:assert union==visited
        union=visited
    assert len(union)==162
def counterfactual():
    table()
    def num(label):
        stats=read(r/(label+'.csv'))
        assert all(x['nonfinite']=='0' for x in stats)
        return sum(int(x['over_1e4']) for x in stats if x['slot']=='287')
    targets=0
    for m in (2,3,4,5):
        items=read(r/f'active-776d-{m}'/'results.csv')
        rows_=[q for q in items if q['build']=='msc' and q['ref']=='cpu']
        assert len(rows_)==10
        for q in rows_:
            if int(q['over_1e4']):assert q['slot']=='287'
            targets+=int(q['over_1e4'])
    for k in ('traced','observed'):compare(k)
    assert targets==30679 and num('observed')==1
    calls=[x for x in read(r/'observed.csv') if x['slot']=='287']
    assert all(x['calls']==x['hits'] for x in calls)
    print('total calls, changed',*[sum(int(q[k]) for q in calls) for k in ('calls','changes')])
    print('slot 287 above tolerance',targets,num('traced'),num('observed'))
if __name__=='__main__':
    if 'active' in sys.argv:active()
    if 'audit' in sys.argv:counterfactual()
