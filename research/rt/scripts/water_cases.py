"""Admission using independent per-lane addresses and expected waterfall order."""
from water_cpu import *
from collections import Counter
from ssa_holes import entered
choices=['u1','u2','u4','u8','u16','u32','odd32','half32','single32','plain32','wide32','uneven32','masked32','skew32']
# Hold all 32 structured input records constant. Vary only their descriptor field
# for the first six cases. All 32 descriptors are allocated on every run.
def fixture(k):
    assert k in choices
    cnt=int(k[1:]) if k.startswith('u') and k[1:].isdigit() else 32
    images=[i%cnt for i in range(32)]
    if k=='odd32':images=[(13*i+7)%32 for i in range(32)]
    if k=='skew32':images=[0]*19+list(range(1,14))
    mask='triple' if k!='uneven32' else 'max16'
    if k=='masked32':mask='skewzero'
    limit=16 if k=='half32' else 1 if k=='single32' else 32
    def width(i):return 3328 if k=='wide32' else 512+256*(i%12)
    def levels(i):return 1 if k=='plain32' else 1+i%6
    # Record zero is unused in the selected path. Keep a valid texture there too.
    cfg=config(mask=mask,n=32,shift=7,limit=limit,textures=images,width=width,levels=levels,colors=1,
               adjust=[buf(84,0,12.),(0,52,15,179,1)])
    cfg=[x for x in cfg if x[0]!=6]+[(6,320+i,1,width(i),levels(i)) for i in range(32)]
    return cfg,images,limit,mask,width,levels
modes={'stock':(False,False),'local':(True,False),'direct':(False,True),'both':(True,True)}
def name(k,n,mode):return f'host-{k}-{n}-{mode}'
def validate(k,n,mode):
    cfg,images,limit,mask,width,levels=fixture(k)
    local,direct=modes[mode]
    t=name(k,n,mode);d=l/t
    meta=json.loads((d/'cpu.json').read_text())
    assert meta['status']==0 and meta['local']==local and meta['bylane']==direct
    assert all(sha(Path(x))==v for x,v in meta['inputs'].items())
    assert [tuple(map(int,v.split())) for v in (d/'input.cfg').read_text().splitlines()]==cfg
    text=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
    assert sha(space/(focus+'.slots'))==sha(b/(focus+'.slots'))
    # Compare exact predicate, logical invocation and descriptor traversal.
    active=entered(mask)
    expected_bits=rules[mask]*4
    union=0
    for x in expected_bits:union|=x
    sim=list(trace(t));gated=cells(d)
    assert len(sim)==len(gated)==n*32
    order=list(dict.fromkeys(images[:limit]))
    total=0
    for i,(row,gate) in enumerate(zip(sim,gated)):
        group,lane=divmod(i,32)
        assert gate[:3]==(group,lane,typed_mix.ids[lane%8])
        assert gate[3]==expected_bits[lane]<<8
        assert gate[4]==(expected_bits[lane].bit_count() if local else union.bit_count()*int(bool(active&(1<<lane))))
        assert row[:3]==(group,lane,(i%128)*128+i//128),(i,row[:3])
        if lane>=limit:
            assert not any(row[3:]),(i,row)
            continue
        idx=images[lane];pos=order.index(idx)
        assert row[3:6]==(lane+1,lane+1,320+idx),(i,row)
        left=sum(1<<x for x in range(limit) if direct or order.index(images[x])>=pos)
        visited=1 if direct else pos+1
        total+=visited
        assert row[6:9]==row[9:12]==(visited,left,(left&-left).bit_length()-1),(i,row,left)
        assert row[12:14]==(width(idx),0)
        assert row[14:17]==(width(idx)-256,)*3 and row[17:]==(width(idx),levels(idx)),(i,row)
    visits={int(x['block']):int(x['hits']) for x in csv.DictReader((d/'cpu.csv').open())}
    assert visits[1342]==visits[1344]==total
    assert visits[1191]==visits[1204]==visits[1341]==visits[1345]==visits[1351]==n*limit
    assert visits[1355]==visits[1366]==visits[1369]==32*n
    assert visits[1126]==n*sum(x.bit_count() for x in expected_bits)
    # Original fixture plus exactly the pre-reviewed late extra handles.
    def handles(s):
        return {int(z[1][1:]):(int(z[3]),int(z[4])) for line in s.splitlines() if line.startswith('handle ') for z in [line.split()]}
    expected=handles((save/'checked-one-1/cpu.log').read_text())
    assert len(expected)==131
    for slot,ids in {300:[84844,84881,84912,84958,85002,85046],
                     301:[87369,87442,87469,87638,87665,87843,87870,88094,88132,88169,88206],
                     0:[88030]}.items():
        for x in ids:expected[x]=(slot,slot)
    for x in (88238,88277,88348,88391,88446):expected[x]=(320+min(order),320+max(order))
    actual=handles(text)
    assert actual==expected,sorted(set(actual.items())^set(expected.items()))[:16]
    addresses={(i%128)*128+i//128 for i in range(n*32)}
    assert (d/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    result=[t,n,len(order),limit,visits[1124],total,sum(v!=0 for v in visits.values())]
    for slot in (290,292):
        f=d/f'ref-{slot}.bin';values=struct.unpack('<32768I',f.read_bytes())
        assert {i for i,v in enumerate(values) if v!=0xa3a3a3a3}==addresses
        result.extend([len({values[i] for i in addresses}),sha(f)])
    return result
def proof(k,n):
    results=[validate(k,n,mode) for mode in modes]
    assert len({tuple(r[7:]) for r in results})==1
    return results[0]
def cpu(k,n,way):
    for mode,(local,bylane) in modes.items():
        t=name(k,n,mode)
        if way=='run' and not (l/t/'cpu.json').exists():
            assert trial(t,fixture(k)[0],n,local,bylane)==0,t
        v=validate(k,n,mode)
        print(*v[:7],v[-2],flush=True)
    return proof(k,n)
if __name__=='__main__':
    n=int(sys.argv[2])
    cases=sys.argv[3:] or choices
    with (l/('admit-'+str(n)+('-some' if sys.argv[3:] else '')+'.csv')).open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name groups textures active mask_visits width_visits blocks unique290 hash290 unique292 hash292'.split())
        for k in cases:w.writerow(cpu(k,n,sys.argv[1]))
