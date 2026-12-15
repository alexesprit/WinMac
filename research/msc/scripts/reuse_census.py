"""Compare same-block exact ballot reuse in the previous 770-input reader cohort."""
from reuse_build import *
import collections
panel=a/'reuse-panel'
out=r/'reuse-census.csv'
def run():
    panel.mkdir(exist_ok=True)
    saved={x['hash'] for x in csv.DictReader(out.open())} if out.is_file() else set()
    tmp=panel/'test.dxil'
    with out.open('a',buffering=1) as f:
        w=csv.writer(f)
        if not f.tell():w.writerow('hash touch attempts different private lock sha'.split())
        for row in csv.DictReader((r/'reader-census.csv').open()):
            key=row['hash']
            if key in saved:continue
            log=emit(key,tmp,readers=True)
            (panel/(key+'.txt')).write_text(log)
            after=sha(tmp);changed=after!=row['sha256']
            hits=re.findall(r'^repeat .* (private|lock)$',log,re.M)
            if changed:
                assert hits,key
                shutil.copyfile(tmp,panel/f'{key}-on.dxil')
                emit(key,tmp,'off',readers=True)
                assert sha(tmp)==row['sha256'],key
                shutil.copyfile(tmp,panel/f'{key}-off.dxil')
            w.writerow([key,row['touch'],log.count('written f16'),int(changed),hits.count('private'),hits.count('lock'),after])
            saved.add(key)
            if len(saved)%100==0:print(len(saved),flush=True)
def report():
    rows=list(csv.DictReader(out.open()))
    hot={x['hash']:x['name'] for x in csv.DictReader((root/'rt/artifacts/hot.csv').open())}
    assert len(rows)==len(set(x['hash'] for x in rows))==770
    for group in ['all','Resolve','Gather']:
        seq=[x for x in rows if group=='all' or group in hot.get(x['hash'],'')]
        diff=[x for x in seq if x['different']=='1']
        print(group,len(seq),'changed',len(diff),'private',sum(int(x['private']) for x in diff),'lock',sum(int(x['lock']) for x in diff))
        print('Modules counted across attempts',collections.Counter(x['attempts'] for x in diff))
        for x in sorted(diff,key=lambda x:-int(x['private'])-int(x['lock']))[:6]:
            print(x['hash'],x['private'],x['lock'],x['touch'],hot.get(x['hash'],''))
if __name__=='__main__':
    if 'scan' in sys.argv:run()
    report()
