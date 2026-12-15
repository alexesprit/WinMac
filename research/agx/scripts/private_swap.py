"""Substitute only a validated constant private-access window from the same MSL template."""
from private_fields import *
def substitute(mode):
    forecast('audit')
    trials=[]
    for key,source,model in sets('test'):
        k,st,count=split(key)
        ref=0 if st or k<63 else 63
        base,base_source,base_model=access(ref,st,count)
        p=m/(base+'.archive');q=m/(base+'.metal')
        assert base_source==q.read_text() and source==(m/(key+'.metal')).read_text()
        code,start,new=predict(key)
        old,addr,orig=predict(base)
        assert addr==start and len(old)==len(code) and len(orig)==len(new)
        assert old[:start]+new+old[start+len(new):]==code
        assert code==program(k,st,count) and old==program(ref,st,count)
        objects=[info(m/(a+'.obj')) for a in [key,base]]
        for f in ['prefix','relocs','__GPU_METADATA']:
            assert objects[0][f]==objects[1][f]
        assert not objects[0]['relocs']
        image=p.read_bytes()
        assert image.count(old)==1
        expected=image.replace(old,code)
        name=key+'-swap'
        arc=m/(name+'.archive');out=n/(name+'.out');log=n/(name+'.log')
        if mode=='run' and not out.exists():
            arc.write_bytes(expected)
            assert extract(arc)==code
            with out.open('wb') as buf,log.open('w') as err:
                sp.run([m/'host',q,'test','0',arc,'load'],stdout=buf,stderr=err,timeout=60,check=True)
        assert arc.read_bytes()==expected and arc.with_suffix('.bin').read_bytes()==code
        got=struct.unpack('<512I',out.read_bytes())
        want=[0xcccccccc]*512
        want[::8]=[model(i) for i in range(64)]
        assert tuple(want)==got and sha(out)==sha(n/(key+'.out'))
        before=struct.unpack('<512I',(n/(base+'.out')).read_bytes())
        changes=sum(x!=y for x,y in zip(before,got))
        assert changes>0
        trials.append([key,base,start,len(new),sum(x!=y for x,y in zip(new,orig)),changes,sha(arc),sha(out)])
        if mode=='run':print(key,changes,flush=True)
    save(n/'idx-swaps.csv','donor base begin length delta_bytes changed_words archive output',trials,mode)
    print(len(trials),collections.Counter(q[5] for q in trials))
if __name__=='__main__':substitute(sys.argv[1])
