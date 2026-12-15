"""Predeclared full-shader comparisons. Use both library orderings."""
from deep_device import *
from contextlib import redirect_stdout

def grid(way):
    allrows=[]
    for n in (1,16,256):
        for m in range(1,6):
            name='probe01' if (m,n)==(1,1) else f'grid-{m}-{n}'
            if way=='run' and not (raw/name).exists():invoke(name,m,n,list(paths))
            with redirect_stdout(io.StringIO()):
                compare(tag(m,n),n)
                rows=inspect_run(name)
            assert [r[1] for r in rows]==list(paths) and len(set(r[6] for r in rows))==1
            assert set(r[4] for r in rows)=={1 if n==256 else 2}
            allrows+=rows
    print(len(allrows),'exact across',sum(r[2]*32 for r in allrows),'writes,',len({r[8] for r in allrows}),'unique archived mains')
    with (raw/'shade.csv').open('w') as f:
        w=csv.writer(f);w.writerow('label key groups errors unique first output size native overlaps'.split());w.writerows(allrows)
def panels():
    for m in (1,5):
        yield f'paths-{m}',m,['msc','early','direct']
        for s in ['msc','direct']:
            yield f'{s}-{m}',m,[s,s+'-first',s+'-ndelay',s+'-nloads']
def compare_panels(way,names):
    grid('audit')
    rows=[]
    for label,m,keys in panels():
        if names and label not in names:continue
        for side,runkeys in [('fwd',keys),('rev',keys[::-1])]:
            name=f'shade-{label}-{side}'
            if way=='run' and not (raw/name).exists():invoke(name,m,256,runkeys,48//len(keys)-1,True)
            with redirect_stdout(io.StringIO()):data=inspect_run(name)
            assert [x[1] for x in data]==runkeys
            assert len({x[6] for x in data})==1
            for row in data:
                k=row[1]
                if k=='early':assert row[8]==next(x[8] for x in data if x[1]=='msc')
                if '-' in k:
                    stage,kind=k.split('-')
                    alt='number-'+stage+'-0-fwd' if kind!='first' else 'time-0-fwd'
                    prior=out/'observe'/alt/(k+'.metallib.archive.bin')
                    assert row[8]==sha(prior)
            rows+=data
            print(name,[(z[1],round(z[12],2)) for z in data],flush=True)
    if not names:
        with (raw/'timing.csv').open('w') as f:
            w=csv.writer(f);w.writerow('label key groups errors unique first output size native overlaps samples min median max'.split());w.writerows(rows)
if __name__=='__main__':
    if sys.argv[1]=='grid':grid(sys.argv[2])
    else:compare_panels(sys.argv[1],sys.argv[2:])
