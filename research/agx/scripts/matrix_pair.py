"""Does reversing just one adjacent K pair recover a packed fused half?
Tests two distinct comparators. Others must independently validate the whole recurrence.
"""
from matrix_round import *
def compare(task,tag):
    d,l=dirs(task,tag);work=native/'ladder2'
    if task=='run':held=view_combo.lock()
    records=[];totals=defaultdict(Counter);first={}
    titles='words fused stock fused_vs_stock sign_fused sign_stock'
    for name,w in [('shh100',8),('thh_16_16_16_000',16)]:
        for seed in range(50):
            state=seed+14407
            def v():
                nonlocal state
                state=(1664525*state+1013904223)&0xffffffff
                bits=((state>>16)&0x83ff) | ((5+(state>>8)%16)<<10)
                return struct.unpack('<e',struct.pack('<H',bits))[0]
            if seed<2:
                # Both midpoint examples from WinMac emit/lower/host16.rs and sign controls.
                kind='tie' if seed==0 else 'zero'
                if kind=='tie':
                    a=[(x,y)for x in (1.5,-1.5) for y in (2**-24,2**-14,-2**-24,-2**-14)]
                    b=[(x,y)for x in (683/1024,4108,-683/1024,-4108)for y in (1,-1)]
                else:
                    a=[(x,y)for x in (0.,-0.,2**-24,-2**-24)for y in (0.,-0.)]
                    b=[(x,y)for x in (1,-1,0.25,-0.25)for y in (1,-1)]
                if w==16:a+=a;b+=b
            else:
                kind='random'
                a=[(v(),v())for _ in range(w)];b=[(v(),v())for _ in range(w)]
            refs=[]
            for x,y in a:
                for z,v0 in b:
                    p=x*z+half(y*v0)
                    refs.append((pack('h',p),pack('h',single(p))))
            # Send odd then even in two fixed slots. No fictitious row stride.
            for offset in [0,w-2]:
                def arr(u,v):return [0.]*offset+[v,u]+[0.]*(w-offset-2)
                def encode(xs):return b''.join(pack('h',t)for row in xs for t in row).ljust(4096,b'\x5a')
                payload=encode(arr(*row) for row in a)+encode(zip(*(arr(*col)for col in b)))
                payload+=b'\0'*4096+b'\xcc'*4608
                stem=f'{name}-{seed}-{offset}'
                got,hashes=strict(task,d,l,work,name,stem,payload,work/(name+'.archive'))
                assert got[:256]==b'\xcc'*256 and got[256+2*w*w:]==b'\xcc'*(4352-2*w*w)
                total=Counter()
                for i,(src,host)in enumerate(refs):
                    g=got[256+2*i:258+2*i]
                    def nz(q):return (int.from_bytes(q,'little')&0x7fff)!=0
                    flags=[True,g!=src,g!=host,src!=host,g!=src and not(nz(g)or nz(src)),g!=host and not(nz(g)or nz(host))]
                    for field,x in zip(titles.split(),flags,strict=True):
                        total[field]+=x
                        if field!='words'and x:
                            first.setdefault((name,kind,offset,field),[stem,i,*a[i//w],*b[i%w],g.hex(),src.hex(),host.hex()])
                totals[name,kind,offset].update(total)
                records.append([stem,*total.values(),*hashes])
    save(l/'results.csv','trial '+titles+' archive payload result',records,task)
    save(l/'summary.csv','name kind offset '+titles,[[*k,*v.values()]for k,v in totals.items()],task)
    save(l/'first.csv','name kind offset diff trial index ae ao be bo got_le fused_le stock_le',[[*k,*v]for k,v in first.items()],task)
    print((l/'summary.csv').read_text().strip())
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);compare(task,tag)
