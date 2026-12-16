"""Infer the affected M,N,K block by changing one compiler-emitted region at a time.
Synthetic dyadic products only. Every hypothesis covers the full output, including C.
"""
from matrix_round import *
def catalog(r,seed):
    name,kind,t,u,m,n,k,count,add,mode,coop=r
    assert mode in (0,4) and u=='f' and count==1
    src,original=stimulus(r,seed)
    h=lambda x:struct.unpack('<e',x)[0]
    b=lambda x:struct.unpack('<f',b'\0\0'+x)[0]
    def data(f,offset,size):
        return [f(src[i:i+2])for i in range(offset,offset+2*size,2)]
    dest=list(struct.unpack_from('<'+str(n*m)+'f',original,256))
    orig,new=[(data(fn,0,m*k),data(fn,4096,k*n))for fn in ((h,b)if t=='h'else(b,h))]
    def dot(a,b,i,j,z0):
        return sum(a[i*k+z]*b[j*k+z if mode==4 else z*n+j]for z in range(z0,z0+16))
    catalog={}
    for y in range(0,m,16):
        for x in range(0,n,16):
            for start in range(0,k,16):
                local=dest.copy()
                for i in range(y,y+16):
                    for j in range(x,x+16):
                        local[i*n+j]+=dot(*new,i,j,start)-dot(*orig,i,j,start)
                key=original[:256]+struct.pack('<'+str(m*n)+'f',*local)+original[256+4*m*n:]
                assert key!=original and key not in catalog
                catalog[key]=(y,x,start)
    return src,original,catalog
def switch(task,tag):
    d,l=dirs(task,tag);work=native/'ladder2'
    if task=='run':held=view_combo.lock()
    stored=[];matched=[]
    source={r[0]:r for r in programs0()}
    for key in ('16_16_32_000','32_32_32_000','32_32_32_100','32_32_32_014'):
        names=['t'+t+'f_'+key for t in 'hb']
        code=[(work/(n+'.bin')).read_bytes()for n in names]
        a,b=code
        idx=[i for i in range(0,len(a)-9,2)if a[i]&7==7 and a[i+2]&7==5 and a[i+6]==0xa4]
        assert len(a)==len(b)and len(idx)==(2 if key.startswith('16')else 8)
        assert {i for i in range(len(a))if a[i]!=b[i]}=={i+j for i in idx for j in (6,7)}
        inferred={}
        for direction,n in enumerate(names):
            r=source[n];c=code[direction];w=code[1-direction]
            archive=work/(n+'.archive');blob=archive.read_bytes();assert blob.count(c)==1
            for seed in ([31,89]if not direction else[53,107]):
                payload,base,mapping=catalog(r,seed)
                stem=n+f'-ctrl-{seed}'
                values,digests=strict(task,d,l,work,n,stem,payload,archive)
                assert values==base
                stored.append([stem,*digests])
                for pos in idx:
                    exchange=c[:pos]+w[pos:pos+10]+c[pos+10:]
                    path=d/(n+f'-at-{pos}.archive')
                    assign(task,path,blob.replace(c,exchange))
                    stem=f'{n}-{pos}-{seed}'
                    values,digests=strict(task,d,l,work,n,stem,payload,path)
                    stored.append([stem,*digests])
                    prediction=mapping.get(values,(-1,-1,-1))
                    first=seed==31
                    if first:inferred[pos]=prediction
                    changed=sum(base[i:i+4]!=values[i:i+4]for i in range(256,len(base),4))
                    match=prediction[0]>=0 and prediction==inferred[pos]
                    matched.append([stem,n,pos,c[pos:pos+10].hex(),seed,int(first),*prediction,changed,int(match)])
        print(key,'inferred',inferred,'errors',sum(1-r[-1]for r in matched if r[1] in names),flush=True)
    save(l/'runs.csv','trial archive input result',stored,task)
    save(l/'tiles.csv','trial name off pattern seed fit m n k changed consistent',matched,task)
    print(len(stored),len(matched),Counter((q[5],q[-1])for q in matched))
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);switch(task,tag)
