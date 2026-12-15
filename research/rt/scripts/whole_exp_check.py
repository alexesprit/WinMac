"""Audit and test the measured exponential table. Inputs are binary32."""
from whole_exp_gfx import *
from decimal import Decimal,localcontext
from whole_trace import bits
def values(b):return list(memoryview(b).cast('I'))
def reference(x):
    # Select nearest binary32 explicitly from the closest three candidates.
    # A tie would require an exact rational midpoint. Also check the distance
    # to the next-closest float is far above arithmetic precision.
    with localcontext() as context:
        context.prec=70
        exact=Decimal(2)**Decimal.from_float(bits(x))
        guess=struct.unpack('<I',struct.pack('<f',float(exact)))[0]
        candidates=sorted((abs(exact-Decimal.from_float(bits(u))),u) for u in (guess-1,guess,guess+1))
        assert candidates[1][0]-candidates[0][0]>Decimal('1e-55')
        return candidates[0][1]
def readout(label):
    out=e/label
    meta=json.loads((out/'manifest.json').read_text())
    assert meta['input']==sha(d/'input.bin') and meta['runner']==sha(d/'measure')
    states=(out/'run.log').read_text()
    for k in paths:
        maximum=1024 if k.startswith('msl') else 64
        assert f'/{k}.metallib width=32 max={maximum} tg=0' in states
    table=read(out/'times.csv')
    assert len(table)==14*len(paths) and all(row['errors']=='0' for row in table)
    rows=[]
    for i,k in enumerate(meta['order']):
        p=out/(k+'.metallib');ar=Path(str(p)+'.archive');main=Path(str(ar)+'.bin')
        assert sha(p)==sha(d/p.name)
        data=out/f'{i+1}.out'
        assert data.stat().st_size==4194304 and sha(data)==sha(e/'e0/1.out')
        group=[x for x in table if Path(x['path'])==p]
        assert sorted(map(lambda x:int(x['trial']),group))==list(range(14))
        us=statistics.median(float(x['us']) for x in group if int(x['trial'])>=2)
        print(label,k,main.stat().st_size,sha(main)[:12],round(us,3))
        rows.append([label,k,meta['slot'],sha(p),sha(ar),sha(main),main.stat().st_size,sha(data),round(us,5)])
    return rows
def table():
    with (e/'device.csv').open('w') as out:
        w=csv.writer(out);w.writerow('run variant slot library archive native bytes output median_us'.split())
        w.writerows(readout('e0'));w.writerows(readout('e1'))
    inputs=values((d/'observed.bin').read_bytes());outputs=values((e/'e0/1.out').read_bytes()[:16*len(inputs)])
    obs={x:v for x,v in zip(inputs,outputs[::4])}
    assert all(obs[inputs[i//4]]==v for i,v in enumerate(outputs))
    assert len(obs)==5496
    measured=dict(struct.iter_unpack('<II',(a/'traced.bin').read_bytes()))
    assert len(measured)==54 and all(obs[x]==v for x,v in measured.items())
    delta=Counter();host=Counter()
    with (e/'exp.csv').open('w') as f:
        w=csv.writer(f);w.writerow('arg high_precision gpu delta input rne output'.split())
        for x,y in obs.items():
            ref=reference(x)
            assert 0<ref<0x7f800000
            delta[y-ref]+=1
            assert struct.unpack('<I',struct.pack('<f',math.exp2(bits(x))))[0]==ref
            w.writerow([x,ref,y,y-ref,bits(x),bits(ref),bits(y)])
    print('standalone and traced 54/54 agree. Delta from nearest',delta)
    (a/'observed.bin').write_bytes(b''.join(struct.pack('<II',k,v) for k,v in obs.items()))
if __name__=='__main__':
    if 'table' in sys.argv:table()
