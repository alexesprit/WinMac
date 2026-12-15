"""Measure reach by checking final DXIL against the previous off-profile hashes."""
from readers import *
from collections import Counter
panel=a/'reader-panel';panel.mkdir(exist_ok=True)
out=r/'reader-census.csv'
def scan():
    prev=list(csv.DictReader((r/'scope-census.csv').open()))
    done={x['hash'] for x in csv.DictReader(out.open())} if out.exists() else set()
    with out.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('hash touch reason selected different sha256'.split())
        for item in prev:
            h=item['hash']
            if h in done:continue
            off=(sha(a/f'scope-panel/{h}-off.dxil') if item['different']=='1' else item['sha256'])
            tmp=panel/'temp.dxil'
            log=compile_input(h,tmp)
            (panel/(h+'.txt')).write_text(log)
            calls=[v.split() for v in log.splitlines() if v.startswith('readviews ')]
            why=sorted({s for _,n,s in calls})
            count=max((int(n) for _,n,s in calls),default=0)
            value=sha(tmp)
            if value!=off:
                assert count>0,h
                shutil.copyfile(tmp,panel/(h+'-srv.dxil'))
                compile_input(h,tmp,False)
                assert sha(tmp)==off,h
                shutil.copyfile(tmp,panel/(h+'-ref.dxil'))
            w.writerow([h,item['touch'],'|'.join(why) or 'no-program',count,int(off!=value),value])
            done.add(h)
            if len(done)%100==0:print(len(done),flush=True)
    rows=list(csv.DictReader(out.open()))
    assert len(rows)==len(done)==770
    hot={x['hash']:x['name'] for x in csv.DictReader((root/'rt/artifacts/hot.csv').open())}
    for g in ['all','Resolve','Gather']:
        group=[x for x in rows if g=='all' or g in hot.get(x['hash'],'')]
        print(g,len(group),Counter(x['reason'] for x in group),Counter(x['different'] for x in group))
    print('changed',[(x['hash'],x['touch']) for x in rows if x['different']=='1'][:20])
if __name__=='__main__':scan()
