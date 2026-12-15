"""Independent assertions on selection and complete full-output comparisons."""
from sampler_probe import *
def all_rows(p,f,n):
    t=rows(p/(f+'.csv'));assert len(t)==n,(f,len(t))
    return t
def check_loads():
    for r in all_rows(raw,'first',60):
        ok=r['file'].startswith(('device','flat'))
        assert r['output']==('rsum' if ok else 'library')
        assert r['saved']==('rsum' if ok and r['option']=='save' else '')
    for key,n in [('controls',120),('pairs',72)]:
        for r in all_rows(raw,key,n):
            hits=[k.split('-')[1] for k in r['explicit'].split() if k!='wrong']
            assert r['output']==(hits[0] if hits else 'rsum' if r['option']=='plain' else 'pipeline')
    assert len({r['archive'] for r in all_rows(raw,'resaved',24)})==8
    all_rows(raw,'reopen',48)
    print('selection verified')
def check_samples():
    def get(f,n):return all_rows(results,f,n)
    for k,num in [('one',8),('two',12)]:
        g=get(k,num)
        assert all(r['count']=='0' for r in g)
        for f in ['main','prefix','md','obj','output']:
            assert len({r[f] for r in g})==(num if f in ['obj','output'] else 1)
    assert all(q['choice']=='donor' for q in get('loader',92))
    assert all(q['choice']=='source' for q in get('stats',19))
    assert all(q['count']=='0' for q in get('class',40))
    groups={}
    for q in get('versions',36):
        new=q['version']!='15'
        assert q['air']==('2.8.0' if new else '2.7.0')
        assert int(q['sampler'])==(new and q['method'].endswith('read'))
    for q in get('versions-native',36):
        assert q['count']=='0'
        groups.setdefault((q['layout'],q['method']),[]).append(q)
    assert len(groups)==12
    for group in groups.values():
        for f in ['main','prefix','md','ld','out','obj']:
            assert len({q[f] for q in group})==(3 if f=='obj' else 1)
    for q in get('mixed',36):
        assert int(q['count'])==int(q['sampler']!='slot')
        if int(q['count']):
            rec,=json.loads(q['records'])
            state=json.loads(q['state'])
            word=0x007bff0000002000 if not state else int(state[0],16)
            assert rec[1:3]==[204,f'_agc.const_sampler_heap_index_{(1<<63)|word:016x}_0000000000000000']
    assert all(q['count']=='2' for q in get('references',48))
    assert all(q['choice']==('source' if q['mode']=='loader' else 'donor') for q in get('relocations',72))
    assert Counter(int(q['reads']) for q in get('one-ref',96))=={1:72,2:24}
    print('sampler assertions verified')
if __name__=='__main__':
    check_loads()
    check_samples()
