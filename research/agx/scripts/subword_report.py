"""Assert the numerical and negative findings after checking archived files."""
from subword_check import *
def report():
    h=rows(sub/'holding.csv')
    assert len(h)==106
    assert len(rows(sub/'forecast.csv'))==320
    assert len(rows(sub/'swaps.csv'))==206
    for q in h:
        high=q['source']=='high'
        assert q['frame']==q['fit32' if high else 'fit16']
        assert (int(q['paired32'])>0)==high
        assert int(q['hits16'])==(0 if high else max(0,int(q['count'])-248)*2)
        assert q['early' if high else 'late']==q['count']
    across=Counter()
    for suffix,expected in [('pilot-pairs',12),('cross-pilot',6),('cross-extended',72),('upper-pilot',6),('upper-rest',78)]:
        checks=rows(sub/(suffix+'.csv'))
        assert len(checks)==expected
        for q in checks:
            assert int(q['changed'])==(0 if q['op']=='wr' else 64) and q['errors']=='0'
            across[q['op']]+=1
    controls=rows(sub/'transfer-controls.csv')
    assert {q['key'] for q in controls if int(q['hits'])}=={q['key'] for q in controls
        if q['key'].startswith('live-ushort-') and int(q['frame'])>0}
    assert sum(int(q['paired'])>0 for q in controls)==20
    for group,total,unique,single,negative in [('originals',262,258,61,4),('retained',4703,1905,358,16)]:
        recs=rows(sub/('transfer-'+group+'.csv'))
        entries={q['main']:q for q in recs}
        assert len(recs)==total and len(entries)==unique
        assert all(int(q['paired'])==0 for q in recs)
        assert sum(int(q['hits'])>0 for q in entries.values())==single
        assert sum(int(q['hits'])>0 and not int(q['frame']) for q in entries.values())==negative
    print('checked 106 pressure probes and 206 array changes, live permutations',across,'no pairs in 1905 retained bodies')
if __name__=='__main__':report()
