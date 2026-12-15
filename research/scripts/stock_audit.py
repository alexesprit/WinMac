"""Audit stock-library RNE lowering, MatMul ablations and synthetic view controls."""
from pathlib import Path
import csv, contextlib, io, json, sys
R=Path(__file__).resolve().parents[1]

def audit():
    sys.path.insert(0,str(R/'air/scripts'))
    import texels,stock_test
    stock_test.test()
    a=R/'replay/artifacts'
    def main(name):return (a/(name+'.metallib.archive.bin')).read_bytes()
    for n,removed,size in [('stock-demand',128,16852),('stock-exact',192,11962)]:
        log=json.loads((a/(n+'.decisions.json')).read_text())
        assert len(log)==208 and sum(r['replace'] for r in log)==removed
        assert len(main(n))==size
    assert main('stock-exact')==main('fmt-clean')
    assert main('fmt-combined')==main('view-half')
    assert main('fmt-combined-read')==main('view-half-relaxed')
    assert main('packed2')==main('demand')
    assert sum(x!=y for x,y in zip(main('stock-exact'),main('demand')))==2561
    for n in ['fmt-tags','fmt-clean','fmt-half','fmt-combined','view-half','view-bounded',
              'view-half-relaxed','view-bounded-relaxed','fmt-combined-read']:
        ll=(a/(n+'.ll')).read_text()
        assert ll.count('call void @air.fence_texture_buffer_1d(')==(4 if n.endswith(('-read','-relaxed')) else 12)
        assert ll.count('call void @air.wg.barrier(')==2
    for mode in ['fast','safe']:
        with contextlib.redirect_stdout(io.StringIO()):t=texels.analyze(R/f'air/raw/texels-{mode}.bin')
        for k in 'float half_widen raw_widen rtz narrow store'.split():
            assert t[k]==dict(sNaN=4088,qNaN=4092),(k,t)
        assert t['half']==t['raw']=={}
        assert t['float_half_widen']==t['float_raw_widen']==t['rtz_narrow']==t['rtz_store']==0
        assert t['rtz_half']==t['rtz_raw']==8180
    def rows(p):return list(csv.DictReader(p.read_text().splitlines()))
    census=rows(R/'air/raw/stock-census.csv')
    panel=rows(R/'air/raw/stock-panel.csv')
    assert len(census)==25 and len(panel)==11
    orig=[r for r in panel if r['mode']=='base']
    assert len(orig)==9 and sum(int(r['sites']) for r in orig)==329
    assert sum(int(r['removed']) for r in orig)==100
    for r in panel:
        f=R/'air/artifacts/stock-panel'/(r['hash']+'-'+r['mode'])
        assert f.with_suffix('.metallib.archive.bin').stat().st_size==int(r['after_B'])>0
        d=json.loads(f.with_suffix('.decisions.json').read_text())
        assert len(d)==int(r['sites']) and sum(x['replace'] for x in d)==int(r['removed'])
    for label,suffix,count in [('stock-graph','stock',9),('stock-integer','intstock',8)]:
        files=list((R/'direct/raw'/label).glob('*/samples.csv'))
        assert len(files)==count
        for path in files:
            data=rows(path)
            trials=[r for r in data if r['path'].endswith('.'+suffix+'.metallib')]
            assert len(trials)==14 and all(int(r['errors'])==0 and float(r['us'])>0 for r in trials),path
            outputs=sorted(path.parent.glob('*.out'))
            assert len(outputs)==len(set(r['path'] for r in data))
            assert data[len(outputs)-1]['path']==trials[0]['path']
            assert outputs[0].stat().st_size==4<<20 and outputs[0].read_bytes()==outputs[-1].read_bytes()
    print('Stock AIR, 17 GFX10 comparisons, 11 archive builds and two exhaustive view controls checked')

if __name__=='__main__':audit()
