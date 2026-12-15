"""Inspect the entire storage of four self-generated dispatch captures."""
from sampler_trace import *
import zlib
def stream(path,key,task):
    inventory=[];chunks=[]
    store=path/'store0'
    data=store.read_bytes()
    while data:
        z=zlib.decompressobj()
        payload=z.decompress(data,16<<20)
        assert z.eof and not z.unconsumed_tail
        end=len(data)-len(z.unused_data)
        assert end>0
        idx=len(chunks)
        inventory.append([idx,store.stat().st_size-len(data),end,len(payload),digest(payload),payload[:8].hex()])
        chunks.append(payload)
        data=z.unused_data
    assert sum(v[2] for v in inventory)==store.stat().st_size
    save(rtrace/(key+'-zlib.csv'),'index offset compressed uncompressed sha start',inventory,task)
    return chunks
def patterns(key):
    swap=key.startswith('swap-');n=int(key.split('-')[-1])
    _,lib,arc,tags=perturb('audit','heap',0,3*int(swap))
    z=pp.info(lib.with_suffix('.obj'))
    r,=rows(rtrace/(key+'-output.csv'))
    assert r['archive']==sha(arc) and r['lib']==sha(lib)
    values=json.loads(r['measured'])
    assert values==[n+(2 if swap else 3),n+4,n+(3 if swap else 2)]
    model=bytearray(z['main'])
    for j,(pc,_,_) in enumerate(z['relocs']):
        pos=pc-len(z['prefix'])
        word=readword(model,pos)
        model[pos:pos+8]=((word&~mask)|encode(values[2-2*j])).to_bytes(8,'little')
    assert z['main']!=model
    entries={'lib':lib.read_bytes(),'archive':arc.read_bytes(),'original':z['main'],'modeled':bytes(model),
             'after':z['main'][44:108],'tail':z['main'][-64:],'before':z['main'][:22],
             'table':struct.pack('<QQQ',values[1],0,0)*4}
    for t in [0,1]:
        entries['image'+str(t)]=b''.join(struct.pack('<e',((i*29+17)%64 if t else i)+1+c*64) for i in range(64) for c in range(4))
    return entries
def scan(task):
    data=[];counts=[];by={}
    for k in ['strict','swap']:
        for n in [0,126]:
            key=f'{k}-{n}';src=worktrace/(key+'.gputrace')
            chunks=stream(src,key,task)
            rawfiles=[p.read_bytes() for p in sorted(src.rglob('*')) if p.is_file()]
            assert len(rawfiles)==10
            allbytes=[*rawfiles,*chunks]
            pats=patterns(key)
            for label,payload in pats.items():
                hits=[i for i,block in enumerate(chunks) if payload in block]
                count=sum(t.count(payload) for t in rawfiles)
                data.append([key,label,len(payload),digest(payload),count,len(hits),json.dumps(hits)])
                if label in ['lib','table','image0','image1']:assert hits,(label,key)
            original=pats['original'];modeled=pats['modeled']
            def count_blocks(payload):
                return sum(any(payload[i:i+16] in v for v in allbytes) for i in range(0,len(payload)-15,2))
            a0=count_blocks(original);a1=count_blocks(modeled)
            summary=Counter(map(digest,chunks))
            prior=by.setdefault(n,summary)
            counts.append([key,len(rawfiles),sum(map(len,rawfiles)),len(chunks),sum(map(len,chunks)),a0,a1,sum((summary&prior).values())])
            print(*counts[-1],[(q[1],q[4],q[5]) for q in data[-len(pats):] if q[4] or q[5]],flush=True)
    save(rtrace/'hits.csv','capture pattern size sha raw zlib indices',data,task)
    save(rtrace/'blocks.csv','capture files bytes streams uncompressed original16 model16 identical_chunks',counts,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    scan(task)
