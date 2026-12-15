"""Compare each output with the precomputed reader profile. Never dispatch corpus shaders."""
from lds_build import *
import csv,collections
panel=a/'lds-panel'
out=r/'lds-census.csv'
def run():
    panel.mkdir(exist_ok=True)
    saved={x['hash'] for x in csv.DictReader(out.open())} if out.is_file() else set()
    tmp=panel/'tmp.dxil'
    with out.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('hash touch calls different proved unknown outside budget distinct sha'.split())
        for row in csv.DictReader((r/'reader-census.csv').open()):
            h=row['hash']
            if h in saved:continue
            log=emit(h,tmp);(panel/f'{h}.txt').write_text(log)
            calls=[tuple(map(int,l.split()[1:])) for l in log.splitlines() if l.startswith('lds ')]
            after=sha(tmp)
            changed=after!=row['sha256']
            if changed:
                assert any(c[0]>0 for c in calls),h
                shutil.copyfile(tmp,panel/f'{h}-on.dxil')
                emit(h,tmp,False)
                assert sha(tmp)==row['sha256'],h
                shutil.copyfile(tmp,panel/f'{h}-off.dxil')
            last=calls[-1] if calls else (0,)*8
            w.writerow([h,row['touch'],len(calls),int(changed),*last[:4],len(set(calls)),after])
            saved.add(h)
            if len(saved)%100==0:print(len(saved),flush=True)
def report():
    rows=list(csv.DictReader(out.open()))
    assert len(rows)==len(set(x['hash'] for x in rows))==770
    hot={x['hash']:x['name'] for x in csv.DictReader((root/'rt/artifacts/hot.csv').open())}
    for group in ['all','Resolve','Gather']:
        seq=[x for x in rows if group=='all' or group in hot.get(x['hash'],'')]
        print(group,len(seq),'tagged modules',sum(int(x['calls'])>0 for x in seq),'different',sum(int(x['different']) for x in seq),
          'multiple profiles',sum(int(x['distinct'])>1 for x in seq))
        for name in ['proved','unknown','outside','budget']:
            print(name,sum(int(x[name]) for x in seq),max(int(x[name]) for x in seq))
    print('unknown',collections.Counter(x['unknown'] for x in rows).most_common(10))
if __name__=='__main__':
    if 'scan' in sys.argv:run()
    report()
