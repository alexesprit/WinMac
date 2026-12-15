"""Strict host admission for cells with no active bits or an explicit second word."""
from ssa_participation import *
def parts(k):
    cells=typed_mix.parts(k)
    if k in absent:return cells
    for i,v in zip(typed_mix.ids,rules[k]):
        if v==0:
            cells.extend([(1,89,8*i,1,1),(1,89,8*i+1,0,1)])
    return cells
def one(key,n,own):
    d=save/typed_mix.world(key,n,own)
    run=json.loads((d/'cpu.json').read_text())
    assert run['status']==0 and run['own']==own and run['args'][3:5]==['7',str(n)]
    assert [sha(Path(v)) for v in run['args'][:3]]==run['hashes'] and run['config']==sha(d/'input.cfg')
    assert [tuple(map(int,v.split())) for v in (d/'input.cfg').read_text().splitlines()]==parts(key)
    text=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
    def handles(t):return {l for l in t.splitlines() if l.startswith('handle ')}
    allowed=handles((save/'checked-one-1/cpu.log').read_text())
    assert len(allowed)==131 and handles(text)==allowed
    lanes=typed_mix.cells(d)
    assert len(lanes)==32*n
    active=entered(key)
    union=0
    for v in rules[key]:union|=v
    count=union.bit_count()
    for j,(group,lane,idx,bits,visits) in enumerate(lanes):
        assert (group,lane)==divmod(j,32)
        assert idx==typed_mix.ids[lane%8] and bits==rules[key][lane%8]<<8
        assert visits==(bits.bit_count() if own else count*int(bool(active&(1<<lane))))
    stats={int(z['block']):int(z['hits']) for z in csv.DictReader((d/'cpu.csv').open())}
    total=n*4*sum(x.bit_count() for x in rules[key])
    assert stats[1112]==stats[1161]==n*active.bit_count()
    assert stats[1122]==stats[1160]==8*n*active.bit_count()
    assert stats[1124]==(total if own else n*active.bit_count()*count)
    assert stats[1126]==stats[1154]==total and stats[1125]==stats[1124]-total
    assert stats[1116]==(0 if key in absent else n*4*rules[key].count(0))
    assert (d/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    addresses={(j%128)*128+j//128 for j in range(32*n)}
    row=[d.name,n,count,stats[1124],total,stats[1125],sum(v>0 for v in stats.values())]
    for slot in [290,292]:
        path=d/f'ref-{slot}.bin'
        values=struct.unpack('<32768I',path.read_bytes())
        assert {i for i,x in enumerate(values) if x!=0xa3a3a3a3}==addresses
        row.extend([len({values[i] for i in addresses}),sha(path)])
    return row
def proof(key,n):
    a,b=[one(key,n,own) for own in (False,True)]
    assert a[7:]==b[7:]
    if key not in absent:
        base=one(key.removeprefix('present-'),n,False)
        assert base[7:]==a[7:]
    return a
