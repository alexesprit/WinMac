"""Check the saved source, AIR, archive and replay evidence without a GPU."""
from pathlib import Path
import csv,sys,json,hashlib,collections,subprocess as sp
p=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(p/'msc/scripts'))
from lds_census import panel,sha,r,work
from lds_controls import test
from lds_device import compare
def rows(f):return list(csv.DictReader((r/(f+'.csv')).open()))
def main():
    assert __debug__
    compare()
    test()
    sp.run([p/'air/scripts/py',p/'air/scripts/lds_test.py','check'],check=True)
    baseline={x['hash']:x for x in rows('reader-census')}
    changed=set()
    records=rows('lds-census')
    assert len(baseline)==len(records)==770
    for x in records:
        h=x['hash']
        diff=baseline[h]['sha256']!=x['sha']
        assert int(diff)==int(x['different'])
        if diff:
            assert sha(panel/(h+'-off.dxil'))==baseline[h]['sha256']
            assert sha(panel/(h+'-on.dxil'))==x['sha']
            changed.add(h)
    assert len(changed)==81
    variants=rows('lds-final')
    assert len(variants)==162
    for rec in variants:
        h=rec['hash']
        path=panel/(h+'-'+rec['state']+'.metallib.archive.bin')
        assert h in changed and sha(path)==rec['sha'] and int(rec['bytes'])==path.stat().st_size
    impact=rows('lds-impact')
    assert {q['hash'] for q in impact}==changed
    assert sum(int(q['proved']) for q in impact)==3302
    assert all(q['last']==q['proved'] and q['tg']==q['barriers']=='0' for q in impact)
    stages=collections.Counter()
    for x in rows('lds-stage'):
        stages[tuple(map(int,[x[k] for k in ['same_main','same_ir','same_cfg','same_opt']]))]+=1
    assert stages=={(0,0,0,0):41,(1,1,1,1):18,(1,0,1,1):12,(1,0,0,0):10}
    reports=rows('lds-main')
    for row in reports:
        for tag,lib in [('air','air_name'),('src','name')]:
            assert sha(work/(row[lib]+'.metallib.archive.bin'))==row[tag+'_hash']
    assert sum(int(q['native_equal']) for q in reports)==4
    labels='ldssrc ldssrc-rev ldsstress ldspanel ldspanel-rev'.split()
    sp.run([sys.executable,p/'replay/scripts/shape_check.py',*labels],check=True,stdout=sp.DEVNULL)
    assert sum(json.loads((p/'replay/raw/shapes'/k/'checked.json').read_text())['buffers'] for k in labels)==2808
    print('770 corpus rows, 81 changed pairs, 162 archive hashes, 40 control runs and 2808 replay buffers checked')
if __name__=='__main__':main()
