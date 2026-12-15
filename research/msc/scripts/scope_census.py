"""Availability on the selected panel. Never dispatch an unguarded variant."""
from scope_build import *
import collections,tempfile
target=a/'scope-panel'
def survey():
    target.mkdir(exist_ok=True)
    saved=r/'scope-census.csv'
    completed={v['hash'] for v in csv.DictReader(saved.open())} if saved.is_file() else set()
    with tempfile.TemporaryDirectory(dir=target) as tmp,saved.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('hash touch events selected reason different sha256'.split())
        for v in csv.DictReader((r/'joined.csv').open()):
            h=v['hash']
            if h in completed:continue
            path=Path(tmp)/'scope.dxil'
            stderr=run(h,path,'disjoint')
            (target/(h+'.txt')).write_text(stderr)
            calls={tuple(s.split()[1:]) for s in stderr.splitlines() if s.startswith('specialize ')}
            written=path.read_bytes()
            delta=0
            if any(int(n)>0 for _,n,_ in calls):
                run(h,path,'off')
                delta=int(written!=path.read_bytes())
                (target/(h+'-on.dxil')).write_bytes(written)
                shutil.copy(path,target/(h+'-off.dxil'))
            if not calls:calls.add(('0','0','no-broad-source-sync'))
            counts,changes,reasons=zip(*sorted(calls))
            w.writerow([h,v['touch'],'|'.join(counts),'|'.join(changes),'|'.join(reasons),delta,hashlib.sha256(written).hexdigest()])
            completed.add(h)
            if len(completed)%100==0:print(len(completed),flush=True)
    rows=list(csv.DictReader(saved.open()))
    assert len({x['hash'] for x in rows})==len(rows)==770
    hot={x['hash']:x for x in csv.DictReader((root/'rt/artifacts/hot.csv').open())}
    for group in ['all','Resolve','Gather']:
        subset=[x for x in rows if group=='all' or group in hot.get(x['hash'],{}).get('name','')]
        print(group,len(subset),collections.Counter(x['reason'] for x in subset),'changed',sum(int(x['different']) for x in subset))
    print('changed',[(x['hash'],x['touch']) for x in rows if int(x['different'])][:10])
if __name__=='__main__':survey()
