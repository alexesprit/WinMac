"""Strict private-array replays using one local field from a known donor."""
from subword_fields import *
def reload_variant(mode,base,name,image,main):
    target=m/(name+'.archive')
    data=n/(name+'.out')
    err=n/(name+'.log')
    if mode=='run' and not data.exists():
        target.write_bytes(image)
        assert extract(target)==main
        with data.open('wb') as f,err.open('w') as log:
            sp.run([m/'host',m/(base+'.metal'),'test','0',target,'load'],stdout=f,stderr=log,check=True,timeout=60)
    assert target.read_bytes()==image and target.with_suffix('.bin').read_bytes()==main
    assert 'limits,32,' in err.read_text()
    got=struct.unpack('<512I',data.read_bytes())
    assert all(x==0xcccccccc for i,x in enumerate(got) if i%8)
    return got,sha(target),sha(data)
def swap(mode):
    stage('audit')
    out=[]
    for k,st,size,t in cases('held'):
        key,s,oracle=access(k,st,size,t)
        base,pc,window,x=predict16(k,st,size,t)
        spec=fixed(k,st,t)[0],st,size,t
        y=predict16(*spec)[3]
        assert (m/(key+'.metal')).read_text()==s and (m/(base+'.metal')).read_text()==access(*spec)[1]
        assert y==(m/(base+'.bin')).read_bytes() and x==(m/(key+'.bin')).read_bytes()
        assert len(y)==len(x) and x==y[:pc]+window+y[pc+len(window):]
        o1,o2=(info(m/(q+'.obj')) for q in (base,key))
        assert not o1['relocs']
        for f in ('prefix','__GPU_METADATA','relocs'):assert o1[f]==o2[f]
        archive=(m/(base+'.archive')).read_bytes()
        assert archive.count(y)==1
        got,sha1,sha2=reload_variant(mode,base,key+'-swap',archive.replace(y,x),x)
        before=struct.unpack('<512I',(n/(base+'.out')).read_bytes())
        assert got[::8]==tuple(oracle(i) for i in range(64)) and sha2==sha(n/(key+'.out'))
        changed=sum(u!=v for u,v in zip(before,got))
        assert changed>0
        out.append([key,base,pc,len(window),sum(u!=v for u,v in zip(y,x)),changed,sha1,sha2])
        if mode=='run':print(*out[-1][:6],flush=True)
    save(sub/'swaps.csv','donor base at width delta changed archive output',out,mode)
    print(len(out),'correct',Counter(q[5] for q in out))
if __name__=='__main__':swap(sys.argv[1])
