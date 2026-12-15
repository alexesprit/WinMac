"""Offline reconstruction of controls and output comparisons."""
import csv,collections,json
import gather_samples,gather_formats,gather_layout,gather_host
from gather_run import r,folder,verify,original,sha
def audit():
    assert __debug__
    assert original()[1] in (folder/'original.ll').read_text()
    bodies={}
    outputs=0
    for name in ['gather0','gather1','gather2','order','order-rev','gviews','gviews-rev','glayout','glayout-rev']:
        if name.startswith('glayout'):gather_layout.check(name)
        else:verify(name)
        d=r/name
        for row in csv.DictReader((d/'bodies.csv').open()):
            k=row['name'];expected=bodies.setdefault(k,row['sha'])
            assert row['sha']==expected and sha(d/(k+'.metallib.archive.bin'))==expected
        for row in csv.DictReader((d/'scores.csv').open()):
            if row['source']=='cpu':continue
            outputs+=1
            expected={('mag','5'):985,('drop','5'):1463,('point','6'):360377}.get((row['name'],row['case']),0)
            assert int(row['words_different'])==expected,(name,row)
            assert int(row['words'])==32768*16
    assert bodies['original']==bodies['shift'] and bodies['original']!=bodies['ftz']
    gather_host.compare('gather0')
    rows=list(csv.DictReader((r/'gather0/ftz.csv').open()))
    assert len(rows)==7 and sum(int(v['nan_bits']) for v in rows)==39067
    for x in rows:assert x['flags']==x['nonfinite_error']==x['large_error']=='0' and float(x['max_error'])<1.7e-8
    gather_layout.layout()
    for k,digest in json.loads((r/'gsamples/manifest.json').read_text())['inputs'].items():assert sha(folder/k)==digest
    gather_samples.compare('gsamples')
    gather_formats.check()
    samples=list(csv.DictReader((r/'gsamples/samples.csv').open()))
    assert [int(x['fp_vs_rne']) for x in samples]==[0,85324]
    for x in samples:assert x['half_vs_fp']==x['point_vs_nearest']=='0'
    formats=list(csv.DictReader((r/'gather-formats.csv').open()))
    assert [int(x['half_not_float']) for x in formats]==[0,0,491673,0,0,520192,509967]
    assert all(x['sign_reversal_error']=='0' for x in formats if x['format']=='negative')
    print(outputs,'GPU arrays from nine runs with known negative controls,',len(bodies),'unique implementations')
if __name__=='__main__':audit()
