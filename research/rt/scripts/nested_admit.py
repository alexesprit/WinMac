"""Admit complete CPU paths, including a known wrong-output, bounded control."""
from nested_cpu import *
import math
labels=['plain','first','shared','shift','lit-shift','lit-plus','lit-all','lit-tilt']
def lines(d,key):return [tuple(map(int,t.split()[1:])) for t in (d/'cpu.log').read_text().splitlines() if t.startswith(key+' ')]
def words(d,j):return struct.unpack('<32768I',(d/f'ref-{j}.bin').read_bytes())
def validate(label,n,mode,way):
    assert label in labels and n in (1,256)
    assert run(label,n,mode,way)==0
    d=where(label,n,mode)
    log=(d/'cpu.log').read_text()
    assert 'bad=0 nonuniform=0' in log and 'nonfinite_comparisons=0' in log
    assert sha(atlas/'typed_inputs.hpp')==sha(b/'typed_inputs.hpp')
    assert sha(atlas/(focus+'.slots'))==sha(b/(focus+'.slots'))
    assert sha(atlas/(focus+'.ops'))==sha(b/(focus+'.ops'))
    handles=lambda t:{q for q in t.splitlines() if q.startswith('handle ')}
    assert handles(log)==handles((folder(focus,'early-u32',1,'stock')/'cpu.log').read_text()) and len(handles(log))==154
    return check_visits(label,n,mode,d,nested,[488,520,490,516,1124,1342,1344])
def check_visits(label,n,mode,d,sites,blocks):
    head,join,owner,body,late,width,mips=blocks
    stats=records(d/'cpu.csv')
    local,inner=policies[mode]
    shared=label=='shared'
    gates=lines(d,'cell');dims=lines(d,'dim')
    assert len(gates)==len(dims)==n*32
    parts=defaultdict(list)
    for j,(cell,t) in enumerate(zip(gates,dims)):
        group,lane=divmod(j,32)
        mask=7<<(0 if shared else 3*(lane%8))
        assert cell==(group,lane,1,mask<<8,3 if shared or local else 24)
        assert t[:3]==(group,lane,3) and t[4:6]==(320+lane,320+lane)
        assert t[3]==2*t[6] and t[6:9]==t[9:12] and t[8]==lane
        if t[6]==1:parts[group].append(t[7])
        w=512+256*(lane%12)
        assert t[12:15]==(w-256,)*3 and t[15:]==(w,1+lane%6,0,0)
    # At the late pair, admit disjoint partitions, with ascending descriptor
    # selection through each. Two different paths can reach this block.
    for i in range(n):
        assert sum(parts[i])==0xffffffff
        for lane in range(32):
            t=dims[i*32+lane]
            block,=[mask for mask in parts[i] if mask>>lane&1]
            assert t[6]==1+(block&((1<<lane)-1)).bit_count() and t[7]==(block>>lane)<<lane
    visits={int(v['block']):int(v['hits']) for v in stats}
    assert visits[head]==visits[join]==n*32*(3 if local or shared else 24)
    assert visits[owner]==n*96 and visits[width]==visits[mips]==sum(v[6] for v in dims)
    live={'plain':0,'first':1,'shared':3,'shift':255,'lit-shift':255,'lit-plus':252,'lit-all':3,'lit-tilt':3}[label]
    per=1 if label=='first' else 3
    assert visits[body]==n*4*live.bit_count()*per
    picks=lines(d,'pick');observed=lines(d,'observe')
    assert len(picks)*n==3*visits[body] and len(observed)==3
    for j,k in enumerate(sites):
        vals={(lane,bit):a for lane,i,m,first,word,bit,a,remote,off in picks if i==k}
        assert len(vals)*n==visits[body]
        for lane,i,m,first,word,bit,a,remote,off in picks:
            if i!=k:continue
            pos=bit-8-(0 if shared else 3*(lane%8))
            assert 0<=pos<per and word==0 and off==512*(bit-8)
            assert live>>(lane%8)&1 and m==(live if shared or local else 1<<(lane%8))*0x01010101
            assert first==(m&-m).bit_length()-1
            other=8+pos+(0 if shared else (first%8)*3)
            assert remote==vals[first,other] and math.isfinite(struct.unpack('<f',struct.pack('<I',a))[0])
            if not local:assert a==remote
        assert observed[j][:2]==(j,visits[body])
        if not local or shared:assert observed[j][2]==0
    addrs={(i%128)*128+i//128 for i in range(n*32)}
    for j in [290,292]:assert {i for i,v in enumerate(words(d,j)) if v!=0xa3a3a3a3}==addrs
    assert (d/'ref-294.bin').read_bytes()==struct.pack('<4f',2,3,4,5)*8192
    return [d.name,n,visits[head],visits[body],*(v[2] for v in observed),visits[late],visits[width],len([x for x in visits.values() if x]),sha(d/'ref-290.bin'),sha(d/'ref-292.bin')]
def proof(label,n,way='audit'):
    rows=[validate(label,n,m,way) for m in policies]
    assert len({r[-2] for r in rows})==1
    assert rows[0][-1]==rows[1][-1]==rows[3][-1]
    baseline=words(where(label,n,'stock'),292)
    for m,r in zip(policies,rows):
        delta=sum(x!=y for x,y in zip(baseline,words(where(label,n,m),292)))
        assert bool(delta)==(label.startswith('lit-') and m=='naive')
        r.append(delta)
    return rows
def admit(label,n):return proof(label,n)[0]
if __name__=='__main__':
    n=int(sys.argv[2])
    with (ledger/f'host-{n}.csv').open('w',buffering=1) as stream:
        w=csv.writer(stream);w.writerow('name groups visits inner diff1 diff2 diff3 late width blocks h290 h292 delta'.split())
        for label in labels:
            r=proof(label,n,sys.argv[1]);w.writerows(r)
            print(label,n,*r[2][2:9],r[2][-1],flush=True)
