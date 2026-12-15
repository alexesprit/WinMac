"""Control the observed single-use effect with compiler-emitted double-use reads.
Only retain a live initialized slot longer. Never mark a live operand dead earlier."""
from reuse import *
def read_pairs(size):
    path=m/(repeated(size,2)[0]+'.bin')
    raw=path.read_bytes();slots=collections.defaultdict(list)
    for j,k,v in samples(raw,'r'):slots[v].append((j,k,raw[j:j+8]))
    return {v:t for v,t in slots.items() if [k[8:10] for _,k,_ in t]==['22','26']}
def trial(mode,size,first,later,action):
    assert action in ('retain','repeat')
    base=f'live-uint-{size}';name=f'{action}-{size}-{first}-{later}'
    raw=body(size);p=m/(base+'.archive')
    by=valid_map(raw,'r');written=valid_map(raw,'w')
    i,pattern=by[first];j,other=by[later]
    assert i+8<=j and pattern==other=='248021002607ad02'
    assert max(written[t][0]+8 for t in (first,later))<i
    reads=read_pairs(size)
    (_,_,early),(_,_,late)=reads[first]
    assert late==raw[i:i+8] and int.from_bytes(late,'little')^int.from_bytes(early,'little')==1<<34
    shadow=bytearray(raw);shadow[i:i+8]=early
    perm={}
    if action=='repeat':
        shadow[j:j+8]=late
        perm={later:first}
    source=p.read_bytes()
    assert source.count(raw)==1 and not info(m/(base+'.obj'))['relocs']
    image=source.replace(raw,shadow)
    arc=m/(name+'.archive');stream=n/(name+'.out');log=n/(name+'.log')
    if mode=='run' and not stream.exists():
        arc.write_bytes(image)
        assert extract(arc)==shadow
        with log.open('w') as err,stream.open('wb') as out:
            sp.run([m/'host',m/(base+'.metal'),'test','0',arc,'load'],stdout=out,stderr=err,check=True,timeout=60)
    assert arc.read_bytes()==image and arc.with_suffix('.bin').read_bytes()==shadow
    got=struct.unpack('<512I',stream.read_bytes())
    assert all(x==0xcccccccc for j,x in enumerate(got) if j%8)
    before=model(size,{})
    expected=model(size,perm);zero=compute(size,1,'same',{(0,later):-1})
    return [size,first,later,action,i,j,sum(x!=y for x,y in zip(before,got)),
            sum(x!=y for x,y in zip(expected,got)),sum(x!=y for x,y in zip(zero,got)),sha(arc),sha(stream)]
def plan_keep(group):
    if group=='pilot':
        for act in ['retain','repeat']:yield 144,1,0,act
    if group=='more':
        for size in [144,160]:
            for first,later in [(2,0),(3,1),(4,0),(5,1),(6,4),(7,0),(7,5),(9,1),(10,5),(12,2)]:
                for act in ['retain','repeat']:yield size,first,later,act
def run_keep(mode,group):
    prev=struct.unpack('<512I',(n/'pressure-144-0-1-dup.out').read_bytes())
    assert prev==compute(144,1,'same',{(0,0):-1})
    data=[]
    for t in plan_keep(group):
        row=trial(mode,*t)
        if mode=='run':print(*row[:-2],flush=True)
        data.append(row)
    assert data
    save(n/('keep-'+group+'.csv'),'count first later action earlier_pc later_pc changed wrong zero_mismatch archive output',data,mode)
    if group=='pilot':
        before=(m/'pressure-144-0-1-dup.archive').read_bytes()
        after=(m/'repeat-144-1-0.archive').read_bytes()
        assert len(before)==len(after) and [x^y for x,y in zip(before,after) if x!=y]==[4]
    print(group,len(data),'total wrong',sum(t[7] for t in data))
if __name__=='__main__':run_keep(*sys.argv[1:])
