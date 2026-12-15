"""Require exact masks, addresses and visits before device work. Compare whole outputs."""
from sibling_case import *
def status(h,key,n,method):
    assert h in targets() and key.startswith(cohort(h))
    assert check(h,key,n,method)==0
    meta=available()[h]
    assert sha(home/(h+'.slots'))==meta['slots'] and sha(home/(h+'.ops'))==meta['bytecode']
    cfg,images,limit,mask,width,levels=scenario(key)
    local,direct=modes[method]
    d=folder(h,key,n,method)
    text=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
    # The earlier path bypasses the only selected loop on seven controls.
    active=(1<<32)-1 if mask=='common' else entered(mask)
    expected_bits=rules[mask]*4
    union=0
    for x in expected_bits:union|=x
    sites,query=info[h]
    early=key.removeprefix(cohort(h)).startswith('early-')
    live=len(sites)-1-int(early)
    if live<0:active=0;expected_bits=[0]*32
    seq=[tuple(map(int,v.split()[1:])) for v in text.splitlines() if v.startswith('dim ')]
    gates=cells(d)
    assert len(seq)==len(gates)==n*32
    order=list(dict.fromkeys(images[:limit]))
    visits={int(x['block']):int(x['hits']) for x in records(d/'cpu.csv')}
    assert len(visits)==int(meta['blocks'])
    total=0;wt=mt=0
    for i,(row,gate) in enumerate(zip(seq,gates)):
        group,lane=divmod(i,32)
        assert row[:2]==gate[:2]==(group,lane)
        assert gate[2]==(1<<live if active>>lane&1 else 0)
        assert gate[3]==expected_bits[lane]<<8
        assert gate[4]==(expected_bits[lane].bit_count() if local else union.bit_count()*int(bool(active&(1<<lane))))
        total+=gate[4]
        if lane>=limit:
            assert not any(row[2:]),(i,row)
            continue
        idx=images[lane];pos=order.index(idx)
        left=sum(1<<x for x in range(limit) if order.index(images[x])>=pos)
        bits=(left&-left).bit_length()-1
        w=(1,(1<<limit)-1,0) if direct else (pos+1,left,bits)
        assert row[2:6]==(3,w[0]+pos+1,320+idx,320+idx)
        assert row[6:9]==w and row[9:12]==(pos+1,left,bits),(i,row)
        assert row[12:15]==(width(idx)-256,)*3 and row[15:]==(width(idx),levels(idx),0,0),(i,row)
        wt+=w[0];mt+=pos+1
    assert visits[int(query[0]['block'][1:])]==wt and visits[int(query[1]['block'][1:])]==mt
    assert [visits[int(site['header'][1:])] for site in sites]==[total if i==live else 0 for i in range(len(sites))]
    handles=[z for z in text.splitlines() if z.startswith('handle ')]
    assert len(handles)==int(re.search(r'handles=(\d+)',text)[1])
    assert sum(z.endswith(f'range {320+min(order)} {320+max(order)}') for z in handles)==5
    assert (d/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    addrs={(i%128)*128+i//128 for i in range(n*32)}
    out=[d.name,n,len(order),limit,total,wt,mt,sum(v!=0 for v in visits.values()),len(handles)]
    for slot in [290,292]:
        p=d/f'ref-{slot}.bin'
        buf=struct.unpack('<32768I',p.read_bytes())
        assert {i for i,v in enumerate(buf) if v!=0xa3a3a3a3}==addrs
        out.extend([len({buf[i] for i in addrs}),sha(p)])
    return out,handles
def admit(h,key,n):
    assert key.startswith(cohort(h))
    results=[status(h,key,n,m) for m in modes]
    row,handles=results[0]
    assert all(v[9:]==row[9:] and s==handles for v,s in results)
    return row
def choose(which):
    if which=='all':return targets()
    return [resolve_code.identify(p) for p in which.split(',')]
def batch(way,which,kind,n):
    label=which if which=='all' else '-'.join(which.split(','))
    with (logs/f'admit-{label}-{kind}-{n}.csv').open('w',buffering=1) as f:
        wri=csv.writer(f);wri.writerow('hash path groups textures participants mask width mip blocks descriptors unique290 hash290 unique292 hash292'.split())
        for h in choose(which):
            key=cohort(h)+kind
            if way=='run':
                for m in modes:assert simulate(h,key,n,m)==0,(h,key,m)
            row=admit(h,key,n);wri.writerow([h,*row])
            print(h,key,n,*row[4:9],row[-1][:8],flush=True)
if __name__=='__main__':batch(*sys.argv[1:4],int(sys.argv[4]))
