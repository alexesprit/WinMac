"""Change one sampler reference at a time using another live symbol in the same test."""
from sampler_reloc import *

def tagmap(key,tags):
    t=(samples/(key+'.ll')).read_text()
    names=dict(re.findall(r'^@(__air_sampler_state\S*) = .*?\[i64 (\d+), i64 0\]',t,re.M))
    ids=re.findall(r'call .* @air.sample_texture.*?@(__air_sampler_state\S*) to ',t)
    assert len(ids)==len(tags) and len(names)==len(set(tags))
    mapping={}
    for tag,s in zip(tags,ids):
        word=int(names[s])
        assert 0<=word<1<<63
        symbol=f'_agc.const_sampler_heap_index_{word | (1<<63):016x}_0000000000000000'.encode()
        assert mapping.setdefault(symbol,tag)==tag
    assert set(mapping.values())==set(tags)
    return mapping

def single(task,layout,way,tags,key,j):
    x=pp.info(samples/(key+'.obj'))
    names=tagmap(key,tags)
    start,n,loc,symbols=coordinates(x)
    assert n==2 and set(dict(symbols).values())==set(names)
    pc,idx,off=loc[j]
    other=loc[1-j][1]
    assert idx!=other and max(idx,other)<256 and x['obj'][off]==idx
    old=names[dict(symbols)[idx]]
    new=names[dict(symbols)[other]]
    _,ref=prog(layout,way,[new]*len(tags))
    source=prog(layout,way,tags)[1]
    assert source!=ref
    changed=[]
    for i in range(12):
        if any(ref[p:p+256]!=source[p:p+256] for p in [i*256,i*256+3072]):changed.append(i)
    assert changed==[i+(i>0) for i,v in enumerate(tags) if v==old]
    obj=x['obj'][:off]+bytes([other])+x['obj'][off+1:]
    assert obj.count(x['__TEXT'])==1
    original=(samples/(key+'.archive')).read_bytes()
    assert original.count(x['obj'])==1
    name=f'one-ref-{j}-'+key
    summary,out=restore(task,name,str(j),original,original.replace(x['obj'],obj),samples/(key+'.metal'),mixed_host(layout,way))
    check(out,ref,name)
    assert summary[2]==1
    return [name,key,*summary,pc-len(x['prefix']),x['__TEXT'][pc:pc+8].hex(),idx,other,old,new,','.join(map(str,changed)),len(changed)]

def panel1(task):
    data=[]
    for job in pairs():
        for j in (0,1):
            r=single(task,*job,j)
            print(r[0],*r[6:],flush=True)
            data.append(r)
    save(results/'one-ref.csv','key src rec hash changes output offset bytes index alternate old new groups reads',data,task)
    print(Counter((x[7],x[-1]) for x in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    host_setup('audit');panel1(task)
