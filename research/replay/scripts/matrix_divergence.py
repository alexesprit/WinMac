"""Independent binary64 replay of normal-input cells where the two models differ."""
from matrix_inputs import *
import struct
def rounded(value,fmt='e'):
    return struct.unpack('<'+fmt,struct.pack('<'+fmt,value))[0]
def bits(value):
    return int.from_bytes(struct.pack('<e',value),'little')
def regenerate():
    # Mode 12 of matrix_normals.inc. The products are multiples of 2^-34,
    # well inside binary64 for the intermediate ranges used here.
    seed=137+12;out=[[],[]]
    for i in range(65536):
        for stream in out:
            seed=(1664525*seed+1013904223)&0xffffffff
            x=seed^(seed>>17)
            sign=-1 if x>>31 else 1
            v=sign*(1024+(x&1023))*2**(-17+((x>>10)%7))
            assert rounded(v)==v and 1/128<=abs(v)<=1
            stream.append(v)
    return out
def one(A,B,m,k,n,index,reps,ordinal,trace):
    i,j=divmod(index,n);val=A[32000+index]
    stock=fused=0;where=[]
    for t in range(0,k,4):
        us=[];fs=[]
        for x in [t,t+2]:
            a,b=A[64+i*k+x],B[96+x*n+j]
            c,d=A[64+i*k+x+1],B[96+(x+1)*n+j]
            odd=rounded(c*d)
            y=a*b+odd
            u=rounded(rounded(y,'f'));f=rounded(y)
            us.append(u);fs.append(f)
            if u!=f:where.append(x)
            trace.append([ordinal,'pair',x,a,b,c,d,odd,y,rounded(y,'f'),u,f])
        stock=rounded(stock+rounded(sum(us)))
        fused=rounded(fused+rounded(sum(fs)))
        trace.append([ordinal,'acc',t,'','','','','','','',stock,fused])
    s=f=val
    for t in range(reps):
        s=rounded(s+stock);f=rounded(f+fused)
        trace.append([ordinal,'out',t,'','','','','','','',s,f])
    return [i,j,*where,val,stock,fused,s,f]
def compare(task,tag):
    checks=[]
    for prefix,x,y in [('normal','IBase','FAlt'),('special','IAlt','SAlt')]:
        p,q=[raw/(prefix+tag+s)/'outputs.bin'for s in [x,y]]
        assert sha(p)==sha(q)
        checks.append([p.parent.name,q.parent.name,p.stat().st_size,sha(p)])
    panel=raw/('normal'+tag+'IBase')
    output=raw/(tag+'Oracle')
    A,B=regenerate()
    assert 'special=0 ' in (output/(panel.name+'.counts')).read_text()
    table=[];trace=[];d=defaultdict(Counter)
    with (panel/'outputs.bin').open('rb')as f:
        for r in rows(panel/'measure.csv'):
            key=r['kernel']
            h,m,k,n,mode,reps=map(int,(r[t]for t in ['shader','m','k','n','mode','reps']))
            s=f.read(2*m*n);expected=f.read(2*m*n)
            assert len(s)==len(expected)==2*m*n and r['guard']=='0'
            if key=='current':base=s
            if key in ['current','fp16','mxo08','sgo08','mpw16','mpe16']:
                assert s==expected==base
            d[mode,key].update(words=m*n,changed=int(r['vs_capture']))
            if key=='sgn08' and mode>=12:
                for p,(a,b) in enumerate(zip(memoryview(base).cast('H'),memoryview(s).cast('H'),strict=True)):
                    if a==b:continue
                    assert mode==12
                    row=one(A,B,m,k,n,p,reps,len(table),trace)
                    i,j,t,v,u,z,stock,fused=row
                    assert bits(stock)==a and bits(fused)==b and (a^b)<32768
                    table.append([len(table),h,m,k,n,reps,i,j,t,v,u,z,stock,fused,abs(a-b)])
        assert not f.read(1)
    assert len(table)==7
    save(output/'observed.csv','id h m k n reps i j t c stock_acc fused_acc stock fused ulp',table,task)
    save(output/'rounding.csv','id step k a b c d odd pair float stock fused',trace,task)
    save(output/'equal_views.csv','left right bytes sha',checks,task)
    for v in ['fp16','sg16','sg32','mp16','mp32','sgo08','sgn08','mpe16']:
        print(v,sum(d[i,v]['changed']for i in range(12,16)),sum(d[i,v]['words']for i in range(12,16)))
    print((output/'observed.csv').read_text().strip())
if __name__=='__main__':compare(*sys.argv[1:])
