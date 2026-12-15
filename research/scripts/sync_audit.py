"""Check the new raw data, donor equality, region counts, per-sample oracles and guards."""
from verify import *
sys.path.insert(0,str(R/'agx/scripts'))
from wide_decode import predict
from tg_decode import candidates,replace_word
from sync_view import row
o=R/'agx/artifacts/operands'
def main(n):
    return (o/(n+'.bin')).read_bytes()
def read(label):
    return rows('agx/raw/'+label+'.csv')
def controls():
    total=0
    for label,expected in [('sync',16),('atomic',15),('shared',48),('pressure',72),
            ('tgo',48),('tgo-held',48),('twide16',16),('twide16-held',18),('twide64',20),('twide64-held',26)]:
        members=read(label+'-corpus')
        assert len(members)==expected
        for item in members:
            n=item['name']
            assert len(main(n))==int(item['bytes']) and sha(o/(n+'.bin'))==item['hash']
            for key in set(item)-{'name','bytes','hash'}:assert sha(o/(n+'.'+key+'.out'))==item[key]
            if n.startswith('tm_'):
                _,tag,k=n.split('_')
                [(i,form,word)]=candidates(main(n))
                assert (form,word)==(tag,int(k))
                assert replace_word(main(f'tm_{tag}_0'),i,word)==main(n)
            if n.startswith('twide_'):
                _,tag,k=n.split('_')
                assert predict(main(f'twide_{tag}_0'),tag[0],int(k))==main(n)
        total+=expected
    grid=read('scope-grid')
    assert len(grid)==42
    for r in grid:
        n=r['name']
        assert sha(o/'scope'/(n+'.bin'))==r['hash'] and sha(o/'scope'/(n+'.out'))==r['outcome']
        assert sha(o/'scope'/('grid_'+r['mask']+'_5_'+r['scope']+'.bin'))==r['hash']
    for label,tag,expected in [('tgo','tg',72),('wide16','word',31),('wide64','word',43)]:
        used=0
        for r in read(label+'-swaps'):
            if not r['sha256']:continue
            x,y=r['source'],r['target']
            path=o/(x+'-via-'+tag+'-'+y)
            before=(o/(x+'.archive')).read_bytes()
            assert before.count(main(x))==1 and before.replace(main(x),main(y))==path.with_suffix('.archive').read_bytes()
            assert sha(path.with_suffix('.out'))==r['sha256']!=sha(o/(x+'.whole.out'))
            used+=1
        assert used==expected
    print(total,'MSL probes, 42 AIR scope controls, 146 address substitutions')
def loops():
    timed=0
    for label,variants in [('lock-unroll',4),('lock-count-v0',5),('lock-count-v2',5)]:
        folder=R/'msc/raw'/label
        for p in folder.glob('*/libraries.json'):
            libs=json.loads(p.read_text())
            assert len(libs)==variants
            ref=(p.parent/'expected.bin').read_bytes()+bytes([165])*256
            for i,(name,h) in enumerate(libs.items(),1):
                assert (p.parent/f'{i}.out').read_bytes()==ref
                assert sha(R/'msc/artifacts/waves'/name)==h
            samples=rows(p.parent/'samples.csv')
            assert len(samples)==variants*18
            pairs=set()
            for r in samples:
                assert int(r['errors'])==0 and 0<float(r['us'])<1e6
                assert Path(r['path']).name in libs
                pairs.add((r['path'],r['trial']))
            assert len(pairs)==len(samples)
            timed+=len(samples)
    assert timed==2016
    for n in [0,2]:
        rows2=read(f'unroll-count{n}')
        assert len(rows2)==40
        for r in rows2:
            if '_un' in r['variant']:assert float(r['ratio'])==int(r['variant'].split('_un')[1])
            assert r['errors']=='0'
    allrows=read('sync-parts-complete')
    for r in allrows:
        n=r['name']
        folder=R/('msc/artifacts/waves' if n.startswith('large_') else 'replay/artifacts')
        assert list(r.values())==list(map(str,row(folder,n))),n
        if n.endswith('nounroll'):assert r['wgAIR']==r['tg']
        if n.endswith('_loopref'):assert r['sha']==next(x['sha'] for x in allrows if x['name']==n[:-8])
    print(timed,'checked dispatches and',len(allrows),'region censuses')
def targets():
    pairs=read('sync-cross')
    assert len(pairs)==330
    for r in pairs:
        for target in ['g17g','g17s']:
            body=R/'agx/artifacts/cross-sync'/(r['name']+'-'+target+'.bin')
            assert sha(body)==r[target]==r['runtime']
    print('330 × 2 target bodies')
if __name__=='__main__':controls();loops();targets()
