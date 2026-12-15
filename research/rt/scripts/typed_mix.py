"""Keep positions fixed and vary record ownership in one physical wave."""
from typed_lane import *
positions=[.125,.375,1.625,1.875,2.25,2.75,3.5,4.5]
ids=[36,100,420,484,932,996,1444,1508]
rules={}
for i in range(8):rules[f'control{i}']=[1<<i]*8
for i in [1,2,4,8]:rules[f'fan{i}']=[1<<(j%i) for j in range(8)]
rules['triple']=[7<<(j*3) for j in range(8)]
rules['even']=[sum(1<<(j+8*r) for r in range(3)) for j in range(8)]
rules['variable']=[(1<<(i+1))-1 for i in range(8)]
rules['all']=[255]*8
rules['fan8rev']=rules['fan8'][::-1]
targets=[k for k in rules if not k.startswith('control')]
def parts(k):return items7(positions,dict(zip(ids,rules[k])),24)
def world(k,n,own=False):return f"mixed-{k}-{n}-{'local' if own else 'union'}"
def verify_world(k,n,own):
    t=world(k,n,own);d=save/t
    info=json.loads((d/'cpu.json').read_text())
    assert info['status']==0 and info['own']==own and info['args'][3:5]==['7',str(n)]
    assert info['hashes']==[sha(Path(x)) for x in info['args'][:3]]
    assert info['config']==sha(d/'input.cfg')
    assert [tuple(map(int,l.split())) for l in (d/'input.cfg').read_text().splitlines()]==parts(k)
    lines=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in lines and 'nonfinite_comparisons=0' in lines
    expect={x for x in (save/'checked-one-1/cpu.log').read_text().splitlines() if x.startswith('handle ')}
    assert expect=={x for x in lines.splitlines() if x.startswith('handle ')}
    assert len(expect)==131
    active=rules[k];union=0
    for q in active:union|=q
    nbits=union.bit_count()
    observed=cells(d);assert len(observed)==n*32
    for j,(group,lane,idx,bits,visits) in enumerate(observed):
        assert (group,lane)==divmod(j,32)
        assert idx==ids[lane%8] and bits==active[lane%8]<<8,(j,lane,idx,bits)
        assert visits==(bits.bit_count() if own else nbits)
    stats={int(z['block']):int(z['hits']) for z in csv.DictReader((d/'cpu.csv').open())}
    wanted=n*4*sum(j.bit_count() for j in active)
    assert stats[1124]==(wanted if own else n*32*nbits)
    assert stats[1126]==stats[1154]==wanted
    assert stats[1125]==stats[1124]-wanted
    assert stats[1122]==n*32*8
    assert (d/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    addrs={((i%128)<<7)+(i//128) for i in range(32*n)}
    row=[t,n,nbits,stats[1124],stats[1154],stats[1125],sum(z>0 for z in stats.values())]
    for slot in [290,292]:
        file=d/f'ref-{slot}.bin'
        data=struct.unpack('<32768I',file.read_bytes())
        assert {i for i,x in enumerate(data) if x!=0xa3a3a3a3}==addrs
        row.extend([len(set(data[x] for x in addrs)),sha(file)])
    return row
def verify_both(key,n):
    a,b=[verify_world(key,n,own) for own in [False,True]]
    assert a[7:]==b[7:]
    return a
def assemble(k,n):
    """Compose the heterogeneous result from eight independent coherent masks."""
    for slot in [290,292]:
        panels=[(save/world(f'control{i}',n)/f'ref-{slot}.bin').read_bytes() for i in range(8)]
        data=(save/world(k,n)/f'ref-{slot}.bin').read_bytes()
        for j in range(n*32):
            x,y=j%128,j//128
            pos=(x*128+y)*4
            choice=rules[k][x%8].bit_length()-1
            assert data[pos:pos+4]==panels[choice][pos:pos+4],(k,slot,j,choice)
def run_mixed(way,n,keys):
    panel=save/('mixed-'+str(n)+('-some' if keys else '')+'.csv')
    with panel.open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name n bits union_lanes owned_lanes skips blocks unique290 hash290 unique292 hash292'.split())
        for k in keys or rules:
            if way=='cpu':
                for own in (False,True):
                    name=world(k,n,own)
                    if not (save/name/'cpu.json').exists():
                        assert trial(name,parts(k),n,own)==0,name
            row=verify_both(k,n)
            w.writerow(row)
            if k.startswith('fan'):assemble(k,n)
            print(*row[:8],row[-2],flush=True)
if __name__=='__main__':run_mixed(sys.argv[1],int(sys.argv[2]),sys.argv[3:])
