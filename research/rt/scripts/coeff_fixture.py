"""Run two ownership models on the intact program before admitting any GPU test."""
from coeff_cases import *
from collections import Counter
short=(0,1,2,3,4,5,7,8)
uneven=(2,3,5,6,8,11,16,24)
profiles={
  'off':('all',8,False,.5,3),
  'short':('all',short,True,.5,3),
  'single':('all',2,True,.5,1),
  'eight':('all',8,True,.5,3),
  'five':('all',5,True,.5,3),
  'uneven':('all',uneven,True,.5,3),
  'mixed':('variable',uneven,True,.5,3),
  'spread':('triple',8,True,.5,3),
  'sparse':('fan8',short,True,.5,3),
  'repeat':('all',9,True,.5,0),
  'fallback':('all',8,True,.5,0),
  'positive':('all',8,True,1.,3),
  'long':('all',28,True,.5,3),
}
def path_for(key,n,own):return results/f'host-{key}-{n}-{int(own)}'
def verify(key,n,own):
    p=path_for(key,n,own);k,count,flag,scale,row=profiles[key]
    j=json.loads((p/'cpu.json').read_text())
    assert j['status']==0 and j['args'][3:5]==['7',str(n)] and j['own']==own
    assert j['config']==sha(p/'input.cfg') and j['hashes']==[sha(Path(x)) for x in j['args'][:3]]
    assert [tuple(map(int,x.split())) for x in (p/'input.cfg').read_text().splitlines()]==config(*profiles[key])
    lines=(p/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in lines and 'nonfinite_comparisons=0' in lines
    # The host counts partially active *blocks*, including normal ownership
    # and count divergence. Nonuniform first-lane use has its own error flag.
    if k=='all':assert 'partial_masks=0 ' in lines
    expect={x for x in (save/'checked-one-1/cpu.log').read_text().splitlines() if x.startswith('handle ')}
    assert len(expect)==131 and expect=={x for x in lines.splitlines() if x.startswith('handle ')}
    assert 'handle v32326 range 73 73' in expect
    active=rules[k];union=0
    for w in active:union|=w
    width=union.bit_count()
    observed=cells(p);assert len(observed)==32*n
    for j,(group,lane,idx,bits,visits) in enumerate(observed):
        mask=active[lane%8]
        assert (group,lane,idx,bits)==(j//32,j%32,ids[j%8],mask<<8)
        assert visits==(mask.bit_count() if own else width)
    stats={int(x['block']):int(x['hits']) for x in csv.DictReader((p/'cpu.csv').open())}
    seq=[(count if isinstance(count,int) else count[j%len(count)]) if flag else 0 for m in active for j in range(24) if m>>j&1]
    scale_lanes=4*n
    wanted=len(seq)*scale_lanes
    pairs=[(1122,n*32*8),(1124,wanted if own else n*32*width),(1125,stats[1124]-wanted),(1126,wanted),
           (1130,wanted),(1131,wanted*int(flag)),(1132,scale_lanes*sum(t>0 for t in seq)),
           (1134,scale_lanes*sum(max(t-1,0) for t in seq)),(1154,wanted)]
    for b,expected in pairs:assert stats[b]==expected,(key,n,own,b,stats[b],expected)
    assert all(stats[b]==0 for b in (498,772,794,811))
    assert (p/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    addrs={((i%128)<<7)+(i//128) for i in range(32*n)}
    summary=[p.name,n,width,stats[1124],wanted,stats[1134],scale_lanes*sum(max(t-8,0) for t in seq)]
    for slot in (290,292):
        file=p/f'ref-{slot}.bin'
        data=struct.unpack('<32768I',file.read_bytes())
        assert {i for i,x in enumerate(data) if x!=0xa3a3a3a3}==addrs
        summary.extend([len(set(data[x] for x in addrs)),sha(file)])
    return summary
def both(key,n):
    a,b=[verify(key,n,own) for own in [False,True]]
    assert a[4:]==b[4:]
    return a
def prepare(mode,n,keys):
    for key in keys:
        for own in (False,True):
            p=path_for(key,n,own)
            if mode=='run' and not p.exists():
                status=trial(p,config(*profiles[key]),n,own)
                assert status==0,(key,status)
        a=both(key,n)
        print(key,*a[1:8],a[9],a[10][:10],flush=True)
    if set(keys)>=set(profiles):
        digests={k:sha(path_for(k,n,False)/'ref-292.bin') for k in keys}
        assert digests['repeat']!=digests['fallback']
        assert digests['positive']!=digests['eight']
if __name__=='__main__':prepare(sys.argv[1],int(sys.argv[2]),sys.argv[3:] or list(profiles))
