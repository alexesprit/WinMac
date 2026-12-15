"""Measure only distinct native bodies. Keep incorrect and equivalent pilots as controls."""
from water_device import *
def negative(way,n):
    tag=f'bad-{n}'
    cfg=fixture('u32')[0]
    p=[(6,k,j,512,depth) if o==6 else (o,k,j,i,depth) for o,k,j,i,depth in cfg]
    if way=='run' and not (l/tag).exists():assert trial(tag,p,n)==0
    d=l/tag
    meta=json.loads((d/'cpu.json').read_text())
    assert meta['status']==0 and all(sha(Path(x))==v for x,v in meta['inputs'].items())
    assert [tuple(map(int,x.split())) for x in (d/'input.cfg').read_text().splitlines()]==p
    assert all(x[14:17]==(256,256,256) for x in trace(tag))
    ref=l/name('u32',n,'stock')
    a,bv=[struct.unpack('<32768I',(path/'ref-292.bin').read_bytes()) for path in (d,ref)]
    assert sum(x!=y for x,y in zip(a,bv))==29*n
    return sha(d/'ref-292.bin')
def verify(way):
    expected=negative(way,1)
    rows=first(way);body={r[1]:r[12] for r in rows}
    for row in rows:
        if row[1].endswith('-wrong'):assert row[5]==0 and row[8]==29 and row[10]==expected
        else:assert row[5]==row[8]==0
    for route in routes:
        results={key.split('-')[1]:q for key,q in body.items() if key.startswith(route)}
        assert results['stock']==results['round']==results['mip']
        assert results['pair']==results['width']
        assert len(set(results.values()))==5
    return body
def full(way):
    expected=negative(way,256)
    ref=verify(way)
    rows=submission(way,'control','u32',256,sources(which=('stock','pair','mip','wrong')))
    for row in rows:
        assert row[12]==ref[row[1]]
        if row[1].endswith('-wrong'):assert row[5]==0 and row[8]==29*256 and row[10]==expected
        else:assert row[5]==row[8]==0
def run(way,subset):
    expected=verify('audit')
    controls=['u1','u4','u8','u16','u32','skew32','uneven32','masked32']
    order=['stock','width','local','combined']
    data=[]
    for reverse in (False,True):
        group=['u32','u1',*[k for k in choices if k not in ('u32','u1')]] if not reverse else controls[::-1]
        for key in group:
            if subset and key not in subset:continue
            for route in routes[::(-1 if reverse else 1)]:
                t=f'measure-{key}-{route}-'+('b' if reverse else 'a')
                pool=sources([route],order[::(-1 if reverse else 1)])
                with redirect_stdout(io.StringIO()):rows=submission(way,t,key,256,pool,True,8)
                print(t,*[f'{r[1]}={r[16]:.2f} ({r[5]},{r[8]})' for r in rows],flush=True)
                assert all(r[12]==expected[r[1]] and r[14]==9 for r in rows)
                assert all(r[5]==r[8]==0 for r in rows)
                data.extend(rows)
    if not subset:
        assert len(data)==176
        with (l/'time.csv').open('w') as f:
            w=csv.writer(f);w.writerow(typed_device.fields);w.writerows(data)
if __name__=='__main__':
    if sys.argv[1]=='control':full(sys.argv[2])
    else:run(sys.argv[1],sys.argv[2:])
