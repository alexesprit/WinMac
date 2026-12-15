"""Device-specific predictions in the report. Only run after recording all measurements."""
from residual_shapes import *
rejected=rows(root/'msc/raw/residual/rejections.csv')
assert len(set(q['program']for q in rejected))==126
assert Counter(r['category']for r in rejected if r['program']=='f8425d3c03df62a0')=={'Bin.AShr':16}
for prefix,n in [('4-01234',4),('1024-012',1024)]:
    tests=rows(out/('summary-'+prefix+'.csv'))
    assert [r['op']for r in tests]==modes[:5 if n==4 else 3]
    for r in tests:
        assert int(r['words'])==n<<22 and r['repair_bad']==r['float_bad']==r['guard']=='0'
        expected={'neg':4587136,'raw':4194304}.get(r['op'],0)
        for k in ['native_bad','different','noncanon','any_bad']:assert int(r[k])==expected
        if n==1024:assert int(r['nans'])==(263987204 if r['op']=='mul' else 263987198)
for phase,count in [('smoke',39),('edge',195),('forward',78),('back',78)]:
    entries=rows(raw/phase/'words.csv')
    assert len(entries)==count and all(int(r['diff'])==0 for r in entries)
    if phase=='edge':continue
    native,=(raw/phase).glob('*/native.csv')
    regions=rows(native)
    assert len(regions)==13
    for r in regions:
        if r['name'].endswith('_native'):assert int(r['same_main'])==0
        else:assert all(v=='1'for k,v in r.items()if k.startswith('same_'))
for phase in ['diag','forward','back','one','oneback']:
    results=json.loads((repout/phase/'checked.json').read_text())
    diag=phase=='diag'
    assert results['halves']==(2306220 if diag else 1370950)
    assert results['buffers']==(252 if diag else 952)
    assert results.get('cpu_nan_bits',0)==(577080 if diag else 0)
    assert results['stock_errors']==results['guard_errors']==0
    groups=rows(repout/phase/'native.csv')
    assert len(groups)==36
    for r in groups:
        if r['mode']=='bare':assert int(r['same_main'])==0
        else:assert all(v=='1'for k,v in r.items()if k.startswith('same_'))
print('confirmed producer sweeps, negative controls, native identities and 4,450 replay arrays')
