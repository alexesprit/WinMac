"""Pair every identifier observation with actual pixel semantics and guarded output."""
from sampler_phases import *
def perturb(task,way,nums,syms):
    tags=['en','rl']
    stem=case(way,tags);base=samples/(stem+'.archive')
    z=pp.info(base.with_suffix('.obj'))
    _,n,loc,names=coordinates(z)
    assert n==2
    text=z['__TEXT'];before=z['obj'];new=bytearray(before)
    assert before.count(text)==1
    symbols=tagmap(stem,tags)
    matched=tags.copy()
    for j,(pc,idx,pos) in enumerate(loc):
        tag=symbols[dict(names)[idx]]
        assert tags.index(tag)==1-j
        word=readword(text,pc)
        assert decode(word)==j
        if nums&(1<<j):
            # Both alternate words must exist at actual relocation sites in known programs.
            known=rows(results/'many-sites.csv')
            other=pp.info(samples/'integer-heap-sample-read.obj')
            observed={int(q['bits'],16) for q in known}
            observed.update(readword(other['__TEXT'],i) for i,_,_ in other['relocs'])
            assert word^encode(1) in observed
            new[before.index(text)+pc+1]^=1
        if syms&(1<<j):
            other=loc[1-j][1]
            assert 0<=other<256 and idx<256
            new[pos]=other
            matched[1-j]=tags[j]
    blob=base.read_bytes();assert blob.count(before)==1
    b=blob.replace(before,new)
    assert sum(x!=y for x,y in zip(b,blob))==nums.bit_count()+syms.bit_count()
    label=f'codes-{way}-{nums}-{syms}'
    alt=samples/(label+'.archive') if nums or syms else base
    if task=='run' and not alt.exists():alt.write_bytes(b)
    assert alt.read_bytes()==b
    return label,base.with_suffix('.metallib'),alt,matched
def crossed(task):
    data=[];fields=[]
    for way in ['slot','heap']:
        for num,sym in [(0,0),(3,0),(0,1),(0,2),(0,3),(3,3)]:
            key,lib,arc,tags=perturb(task,way,num,sym)
            ref=exact([tags[0],'rn',tags[1]],[17,-23,-11])
            for n in [0,9,62,124,125,126,127,128]:
                row=staged_observe(task,key+'-'+str(n),way,n,'load-4',lib,arc,tags,ref)
                ids={'en':n+3,'rl':n+2}
                expected=[ids[tags[0]],n+4,ids[tags[1]]]
                got=json.loads(row[7])
                data.append([*row,num,sym,*tags,json.dumps(expected),int(got==expected)])
                if got!=expected:print(key,n,got,expected,flush=True)
                z=pp.info(lib.with_suffix('.obj'))
                for j,(pc,_,_) in enumerate(z['relocs']):
                    orig=readword(z['__TEXT'],pc)
                    model=(orig&~mask)|encode(got[2-2*j])
                    fields.append([way,num,sym,n,pc-len(z['prefix']),tags[1-j],got[2-2*j],hex(orig),model.to_bytes(8,'little').hex()])
            print(key,tags,Counter(r[-1] for r in data[-8:]),flush=True)
    save(results/'crossed.csv',columns+' numbers names left right predicted match',data,task)
    save(results/'field-model.csv','way numbers names n offset tag observed original predicted_bytes',fields,task)
    print('exact',sum(r[-1] for r in data),'of',len(data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    crossed(task)
