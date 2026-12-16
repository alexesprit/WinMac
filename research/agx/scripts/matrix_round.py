"""Use fresh data to distinguish intra-tile rounding from input rearrangement."""
from matrix_exchange import *
def strict(task,d,l,work,name,stem,payload,archive):
    p=d/(stem+'.in');o=d/(stem+'.out')
    assign(task,p,payload)
    if task=='run'and not o.exists():
        with (l/(stem+'.gpu')).open('x')as f:
            result=sp.run([work/'probe',work/'ladder.metallib',name,p,archive,'load'],
                          cwd=d,stdout=sp.PIPE,stderr=f,timeout=30,check=True)
        assign(task,o,result.stdout)
    b=o.read_bytes()
    assert (l/(stem+'.gpu')).read_text().startswith('Apple M5 Pro') and len(b)==4608
    return b,[sha(archive),sha(p),sha(o)]
def half(a):return struct.unpack('<e',struct.pack('<e',a))[0]
def single(a):return struct.unpack('<f',struct.pack('<f',a))[0]
def model(r,seed):
    name,kind,t,u,m,n,k,count,add,mode,coop=r
    assert mode==0 and count==1 and t=='h'
    state=seed+10441
    def ary(size):
        nonlocal state
        vals=[]
        # magnitude in [2^-4, 4), half. Products and the finite sums we
        # accumulate as Python doubles are exact dyadics, denominator <=2^28.
        for _ in range(size):
            state=(state*1664525+1013904223)&0xffffffff
            bits=((state>>16)&0x83ff) | ((11+((state>>7)%6))<<10)
            vals.append(struct.unpack('<e',struct.pack('<H',bits))[0])
        return vals
    a=ary(m*k);b=ary(k*n);c=ary(m*n)
    def enc(v,form):return b''.join(pack(form,x)for x in v)
    payload=b''.join(enc(xs,v).ljust(4096,b'\x5a')for xs,v in ((a,t),(b,t),(c,u)))
    payload+=b'\xcc'*256+enc(c,u).ljust(4352,b'\xcc')
    def each(i,j):
        x=[a[i*k+z]*b[z*n+j] for z in range(k)]
        c0=c[i*n+j]if add else 0.0
        def fold(g,w,rev=False,flip=False,op=None):
            y=c0
            t=x[::-1] if rev else x
            if flip:t=[t[z^1]for z in range(k)]
            for z in range(0,k,w):
                dot=sum(t[z:z+w])
                y=g(y+(op(dot) if op else dot))
            return y
        win=0
        for z in range(0,k,4):
            p,q=[half(single(x[e]+half(x[e+1])))for e in (z,z+2)]
            win=half(half(p+q)+win)
        return [sum(x)+c0,fold(half,1),fold(half,1,op=half),fold(half,2),fold(half,4),
                fold(half,1,rev=True),fold(half,1,flip=True),fold(lambda z:half(single(z)),1),
                fold(single,1),fold(single,2),fold(single,4),fold(single,8),fold(single,1,rev=True),
                fold(single,1,flip=True),half(win+c0)]
    return payload,zip(*(each(i,j)for i in range(m)for j in range(n)))
titles='wide h_fma h_muladd h2 h4 h_rev h_flip h_double_round f_fma f2 f4 f8 f_rev f_flip winmac'
def analyze(task,tag):
    d,l=dirs(task,tag);work=native/'ladder2'
    if task=='run':held=view_combo.lock()
    runs=[];totals=defaultdict(Counter)
    for r in programs0():
        name,kind,t,u,m,n,k,count,add,mode,coop=r
        if not(mode==0 and count==1 and t=='h' and coop==0 and m in (8,16) and k<=16):continue
        if kind=='mp'and m!=16:continue
        for seed in range(27,43):
            payload,pred=model(r,seed)
            got,hashes=strict(task,d,l,work,name,name+'-'+str(seed),payload,work/(name+'.archive'))
            unit=2 if u=='h'else 4
            end=256+m*n*unit
            assert got[:256]==payload[12288:12544]and got[end:]==payload[12288+end:]
            actual=struct.iter_unpack('<e' if unit==2 else '<f',got[256:end])
            observed=[v for (v,)in actual]
            err=[sum(pack(u,y)!=pack(u,z)for y,z in zip(observed,values,strict=True))for values in pred]
            runs.append([name,seed,m*n,*err,*hashes])
            totals[name].update(dict(zip(('words '+titles).split(),[m*n,*err],strict=True)))
    save(l/'runs.csv','name seed words '+titles+' archive input result',runs,task)
    table=[]
    for name,ct in totals.items():
        table.append([name,*ct.values()]);print(*table[-1])
    save(l/'models.csv','name words '+titles,table,task)
    original={r['run']:r for r in rows(record/'flip1/check.csv')}
    changed=[]
    for x,q in original.items():
        if '-as-' not in x:continue
        target=x.split('-as-')[1]
        assert q['input']==original[target]['input']and q['output']==original[target]['output']
        changed.append([x,target,q['wrong_bytes']])
    save(l/'donors.csv','exchange target wrong_vs_wide_bytes',changed,task)
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);analyze(task,tag)
