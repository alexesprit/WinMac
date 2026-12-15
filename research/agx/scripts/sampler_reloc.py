"""Isolate the two relocation choices while both compiler-emitted sampler states stay live."""
from sampler_pair import *
def coordinates(z):
    o=z['obj'];p=32
    n,=struct.unpack_from('<I',o,16)
    rel=None
    for _ in range(n):
        k,s=struct.unpack_from('<II',o,p)
        if k==25 and o[p+72:p+79]==b'__text\0':
            assert rel is None
            rel=struct.unpack_from('<II',o,p+72+56)
        if k==2:table,num,strings,size=struct.unpack_from('<4I',o,p+8)
        p+=s
    pos,n=rel
    assert n==len(z['relocs'])
    names=[];loc=[]
    for j,(target,control,name) in enumerate(z['relocs']):
        pc,idx=struct.unpack_from('<II',o,pos+8*j)
        assert pc==target and idx>>24==control==204 and name.startswith(b'_agc.const_sampler_heap_index_')
        index=idx&0xffffff
        assert index<num
        offset,=struct.unpack_from('<I',o,table+16*index)
        assert offset<size and o[strings+offset:strings+offset+len(name)+1]==name+b'\0'
        names.append((index,name))
        loc.append((pc,index,pos+8*j+4))
    return pos,n,loc,sorted(names)
def order(x,y):
    assert x['__TEXT']==y['__TEXT'] and x['__GPU_METADATA']==y['__GPU_METADATA']
    start,n,u,xnames=coordinates(x)
    pos,m,v,ynames=coordinates(y)
    assert n==m==2 and xnames==ynames and len(set(xnames))==2
    assert [q[0] for q in u]==[q[0] for q in v] and [q[1] for q in u]==[q[1] for q in v[::-1]]
    data=x['obj'][start:start+8*n];other=y['obj'][pos:pos+8*m]
    assert [j for j,(a,b) in enumerate(zip(data,other)) if a!=b]==[4,12]
    assert x['obj'].count(x['__GPU_LD_MD'])==y['obj'].count(y['__GPU_LD_MD'])==1
    assert len(x['__GPU_LD_MD'])==len(y['__GPU_LD_MD'])
    return start,data,other
def restore(task,key,tag,original,want,codepath,exe):
    p=samples/(key+'.archive')
    assert len(original)==len(want) and original!=want
    if task=='run' and not p.exists():p.write_bytes(want)
    assert p.read_bytes()==want
    status,b,log=execute(task,key,[codepath,'test','0',p,'load'],results,exe)
    assert not status,log[:290]
    return [tag,sha(p),sum(a!=b for a,b in zip(original,want)),digest(b)],b
def transfer(task,layout,way,a,b,src,dst,which):
    x,y=[pp.info(samples/(q+'.obj')) for q in (src,dst)]
    offset,old,new=order(x,y)
    if which=='reloc':
        obj=x['obj'][:offset]+new+x['obj'][offset+len(new):]
    elif which=='loader':
        obj=x['obj'].replace(x['__GPU_LD_MD'],y['__GPU_LD_MD'])
    elif which=='both':
        obj=x['obj'][:offset]+new+x['obj'][offset+len(new):]
        obj=obj.replace(x['__GPU_LD_MD'],y['__GPU_LD_MD'])
    else:raise ValueError(which)
    assert obj.count(x['__TEXT'])==1
    original=(samples/(src+'.archive')).read_bytes()
    assert original.count(x['obj'])==1
    want=original.replace(x['obj'],obj)
    key=which+'-'+src
    summary,out=restore(task,key,which,original,want,samples/(src+'.metal'),mixed_host(layout,way))
    u=prog(layout,way,a)[1]
    v=prog(layout,way,b)[1]
    assert u!=v
    outcome='source' if out==u else 'donor' if out==v else 'other'
    return [key,layout,way,src,dst,*summary,outcome,offset,digest(x['__TEXT'])]
def tests(task):
    data=[]
    jobs=list(pairs())
    for j in range(0,len(jobs),4):
        for offset in [0,1]:
            l,w,x,a=jobs[j+offset];k,u,y,b=jobs[j+1-offset]
            assert l==k and w==u and x==y[::-1]
            for mode in ['reloc','loader','both']:
                r=transfer(task,l,w,x,y,a,b,mode)
                data.append(r)
            print(a,*[x[9] for x in data[-3:]],flush=True)
    save(results/'relocations.csv','key layout sampler source donor mode archive changes output choice position text',data,task)
    print(Counter((r[5],r[9]) for r in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit');host_setup('audit')
    tests(task)
