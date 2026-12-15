"""Score the expanded training fold while keeping the original evaluation frozen."""
from elementary_panel import *
import exp_window as new,elementary_view as synthetic
rawdir=base/'raw/elementary2'
files=a/'elementary2'
for p in (rawdir,files):p.mkdir(exist_ok=True)
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def known():
    return {q['hash'] for q in read(base.parent/'direct/raw/rt/build.csv')}
def version(lock=False):
    sha=digest(Path(new.__file__).read_bytes())
    dest=rawdir/'freeze.sha'
    if lock and not dest.exists():dest.write_text(sha+'\n')
    assert dest.read_text().strip()==sha
    return sha
def fit():
    trials={};levels=Counter()
    for series in ('fit','held','local'):
        for q in read(r/('panel-'+series+'.csv')):trials[q['hash'],q['path']]=q
    assert len(trials)==262 and len(known())==131
    cnt=Counter()
    with (rawdir/'fit.csv').open('w') as f:
        w=csv.writer(f);w.writerow('hash route sites previous current extras missing'.split())
        for (h,route),q in trials.items():
            assert q['status']=='ok'
            body=load(h,route)[2]
            assert digest(body)==q['baseline']
            actual={}
            for row in read(work/(h+'-'+route)/'holdout.csv'):
                if row['differential']!='1':continue
                j=int(row['selector'])
                assert row['context']==body[j-6:j+4].hex()
                actual[j]=row['op'];levels[row['context']]+=1
            assert len(actual)==int(q['actual_common'])+int(q['misses'])
            before=dict(scan(body));after=dict(new.scan(body))
            assert len(before)==int(q['predicted']) and not before.items()-actual.items()
            extra=after.items()-actual.items();miss=actual.items()-after.items()
            row=(len(actual),len(before),len(after),len(extra),len(miss))
            w.writerow([h,route,*row]);cnt.update(dict(zip(('sites','prior','new','extra','miss'),row)))
    with (rawdir/'fit-windows.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['context','count']);w.writerows(levels.most_common())
    print(cnt,len(levels))
    assert cnt['sites']==24214 and cnt['prior']==23300 and not cnt['extra']+cnt['miss']
    for (name,ix,layout),window in [(q,w) for w,q in synthetic.patterns.items()]:
        z=list(new.scan(window))
        assert z==([(6,'exp2' if name=='exp' else 'log2')] if name in ('exp','log') else [])
    print('freeze',version(True))
if __name__=='__main__':fit()

