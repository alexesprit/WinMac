"""Audit private mode 9 tests, including the guard's forced fallback controls."""
from verify import *
p=R/'replay/artifacts'
def main(n):return (p/(n+'.metallib.archive.bin')).read_bytes()
def dx(n):return [s for s in (p/(n+'.dxil.dis')).read_text().splitlines() if not s.startswith('; shader hash:')]
def verify_pair(x,y,k):
    a,b=dx(x),dx(y)
    left='@dx.op.barrier(i32 80, i32 11)'
    right='@dx.op.barrier(i32 80, i32 9)'
    assert sum(left in s for s in a)==k
    assert [s.replace(left,right) for s in a]==b
    assert len(main(x))-len(main(y))==18*k
    for name,atomic,local in [(x,k,0),(y,0,k)]:
        text=(p/(name+'-typed.original.ll')).read_text()
        assert text.count('call void @air.atomic.fence(i32 7, i32 4, i32 3)')==atomic
        assert text.count('call void @air.wg.barrier(i32 2, i32 1)')==local
def check():
    assert (p/'scope-off.dxil').read_bytes()==(p/'demand.dxil').read_bytes()
    assert main('scope-off')==main('demand')
    assert main('scope-dx')==main('scope-off-typed-local')
    verify_pair('scope-off','scope-dx',2)
    for h in ['7de0f9db96ddd295','3d65925d7cd4a39a']:
        verify_pair(f'scope-{h}-off',f'scope-{h}-on',6)
    rows1=rows('msc/raw/scope-census.csv')
    assert len(rows1)==770 and sum(int(x['different']) for x in rows1)==3
    checked=collections.Counter()
    for label in ['scopeEmit','scopeEmitEdge','scopeEmitterAir']+['scopeRefuse'+q for q in ['duplicate','overflow','zero','overlap','descriptor']]:
        folder=R/'replay/raw'/label
        data=json.loads((folder/'manifest.json').read_text())
        assert data['tool']==sha(p/'scope-tool/target/frame-replay')
        for case in data['argv'][5:]:
            expected='broad' if 'Refuse' in label else 'narrow'
            msg=[s for s in (folder/(case+'.log')).read_text().splitlines() if 'binding check' in s]
            assert len(msg)==1 and 'binding check '+expected+' ' in msg[0]
            assert len({sha(f) for f in (folder/case).glob('*.bin')})==1
            checked[expected]+=1
    assert checked==dict(narrow=14,broad=5)
    assert '2 passed; 0 failed' in (R/'msc/raw/scope-graph-tests.log').read_text()
    print('14 lowered barriers in 3 pairs, tagged AIR matches native, 14 guarded and 5 fallback cases')
if __name__=='__main__':check()
