"""Strict archive hits with complete, compiler-generated differences; only the synthetic ladder."""
from matrix_probe import *
def stimulus(r,seed,ty=None):
    name,kind,t,u,m,n,k,count,add,mode,coop=r
    lt,rt=ty or (t,t)
    # Exactly representable in half and BF16, including when the same input bytes
    # are reinterpreted by a different donor variant. No overflow or signed-zero oracle.
    values=[0x3e80,0x3f00,0x3f80,0x4000,0x4080,0x4100]
    state=seed+10819
    def choose(N,form):
        nonlocal state
        w=[];z=[]
        for i in range(N):
            state=(1664525*state+1013904223)&0xffffffff
            u=values[(state>>16)%len(values)]
            raw=struct.pack('<H',u)
            if form=='f':raw=b'\0\0'+raw
            val=struct.unpack('<f'if form in ('b','f')else '<e',b'\0\0'+raw if form=='b'else raw)[0]
            z.append(val);w.append(raw)
        return b''.join(w).ljust(4096,b'\x5a'),z
    x,a=choose(m*k,lt);y,b=choose(k*n,rt)
    init=[1+i%3 for i in range(m*n)]
    c=b''.join(pack(u,f)for f in init)
    block=lambda s:b'\xcc'*256+s.ljust(4352,b'\xcc')
    def product(i,j,z):
        if mode==1:return b[i*k+z]*a[z*n+j]
        if mode==2:return a[i*k+z]*a[z*n+j]
        return a[z*m+i if mode==3 else i*k+z]*b[j*k+z if mode==4 else z*n+j]
    output=b''.join(pack(u,count*sum(product(i,j,z)for z in range(k))+(init[i*n+j]if add else 0))for i in range(m)for j in range(n))
    return x+y+c.ljust(4096,b'\x5a')+block(c),block(output)
def pairs():
    for t in ('hh','hf','bf','ff'):
        for add in (0,1):yield 'swap',f's{t}1{add}0',f's{t}1{add}1'
    for suffix in ('100','110','200','210','410','810','104','105'):
        yield 'dtype','shf'+suffix,'sbf'+suffix
    for shape in ('8_16_16','16_16_16','16_16_32','32_32_32'):
        for suffix in ('000','010','100','014'):
            yield 'dtype',f'thf_{shape}_{suffix}',f'tbf_{shape}_{suffix}'
    for t in ('hh','hf','bf'):
        for shape in ('16_16_16','8_16_16'):
            yield 'transpose',f't{t}_{shape}_010',f't{t}_{shape}_014'
def main(task,tag,ladder,proposals,byname,types):
    d,l=dirs(task,tag);work=native/ladder
    if task=='run':held=view_combo.lock()
    groups=[];runs=[];seen=set()
    def dispatch(name,storage,raw,gold,stem):
        if stem in seen:return
        seen.add(stem)
        p=d/(stem+'.in');result=d/(stem+'.out')
        assign(task,p,raw)
        cmd=[work/'probe',work/'ladder.metallib',name,p,storage,'load']
        if task=='run'and not result.exists():
            with (l/(stem+'.gpu')).open('x')as f:
                r=sp.run(cmd,cwd=d,stdout=sp.PIPE,stderr=f,timeout=30,check=True)
            assign(task,result,r.stdout)
        b=result.read_bytes()
        assert (l/(stem+'.gpu')).read_text().startswith('Apple M5 Pro') and len(b)==4608
        size=byname[name][4]*byname[name][5]*(4 if byname[name][3]=='f'else 2)
        assert gold[:256]==b[:256] and gold[256+size:]==b[256+size:]
        err=sum(x!=y for x,y in zip(gold,b,strict=True))
        runs.append([stem,name,sha(storage),sha(p),sha(result),err])
    for reason,left,right in proposals:
        a,b=byname[left],byname[right]
        assert a[3:7]==b[3:7] and a[1]==b[1]
        old,new=[(work/(x+'.bin')).read_bytes()for x in [left,right]]
        diff=[i for i,(x,y)in enumerate(zip(old,new))if x!=y]
        if len(old)!=len(new) or not diff:
            groups.append([left,right,reason,len(old),len(new),-1,'',0,0]);continue
        # Only substitute if every changed byte lies inside one of the expected
        # matrix regions. No other changes or edits on previously modified files.
        n=14 if a[1]=='sg'else 10
        loc=[i for i in range(0,len(old)-n+1,2)if old[i]&7==7 and old[i+2]&7==5 and old[i+6]in (0xab,0xaf,0xa4,0xa0)]
        covered=all(any(i<=p<i+n for i in loc)for p in diff)
        delta=' '.join(f'{i:03x}/{old[i]:02x}/{new[i]:02x}'for i in diff)
        info=[left,right,reason,len(old),len(new),len(diff),delta,int(covered)]
        if not covered:groups.append([*info,0]);continue
        for source,target,original,donor in [(a,b,old,new),(b,a,new,old)]:
            name=source[0];other=target[0]
            src=work/(name+'.archive')
            blob=src.read_bytes()
            assert blob.count(original)==1
            write=d/(name+'-as-'+other+'.archive')
            assign(task,write,blob.replace(original,donor))
            for seed in [1,13]:
                raw,base=stimulus(source,seed,types.get(name))
                raw2,expected=stimulus(target,seed,types.get(other))
                assert raw==raw2 and base!=expected
                dispatch(name,src,raw,base,name+f'-{seed}')
                dispatch(name,write,raw,expected,name+'-as-'+other+f'-{seed}')
        groups.append([*info,4])
    save(l/'windows.csv','a b reason length_a length_b count deltas inside swaps',groups,task)
    save(l/'check.csv','run name archive input output wrong_bytes',runs,task)
    print('pairs',Counter((q[2],q[-1])for q in groups))
    print('checked',len(runs),'errors',sum(r[-1]for r in runs))
    for r in [r for r in runs if r[-1]][:3]:print(r[0],r[-1])
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task)
    main(task,tag,'ladder2',pairs(),{r[0]:r for r in programs0()},{})
