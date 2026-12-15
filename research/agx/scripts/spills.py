"""Transfer calibrated slot-bit locations to the synthetic scalar pressure panels."""
from private_fields import *
def without(word,write):
 mask=sum(1<<p for p in layout(write,len(word)))
 return (int.from_bytes(word,'little')&~mask).to_bytes(len(word),'little')
def samples(raw,kind='w'):
 length=4 if kind=='s' else 8
 for j in range(0,len(raw)+1-length,2):
    window=raw[j:j+length]
    if kind=='w' and window[0]&15 not in (3,11):continue
    if kind=='r' and window[0]&15!=4:continue
    if kind=='s' and window[0]&15!=12:continue
    key=without(window,kind=='w')
    if kind=='w' and (key[4]!=0x26 or key[6]&0xfc!=0xa4):continue
    if kind=='r' and (key[5]&0x3f!=7 or key[6]&0xf0!=0xa0):continue
    if kind=='s' and key[3]!=0xe7:continue
    yield j,key.hex(),decode_slot(window,kind=='w')

def body(s,t='uint'):return (m/f'live-{t}-{s}.bin').read_bytes()
def hash_row(size,lane,perm):
    q=lane+12345
    for j in reversed(range(size)):
        q=((q^val(64*perm.get(j,j)+lane))*0x01000193)&0xffffffff
    return q
def model(size,perm):
    result=[0xcccccccc]*512
    result[::8]=[hash_row(size,i,perm) for i in range(64)]
    return tuple(result)
def valid_map(x,tag):
    data=collections.defaultdict(list)
    for i,k,v in samples(x,tag):data[v].append((i,k))
    return {k:r[0] for k,r in data.items() if len(r)==1}
def trial(mode,size,a1,b1,action):
    assert action in ('r','w','wr','dup')
    stem=f'live-uint-{size}';name=f'pressure-{size}-{a1}-{b1}-{action}'
    x=body(size);p=m/(stem+'.archive');lib=m/(stem+'.metal')
    source=p.read_bytes()
    assert source.count(x)==1 and not info(m/(stem+'.obj'))['relocs']
    before=struct.unpack('<512I',(n/(stem+'.out')).read_bytes())
    assert model(size,{})==before
    q=bytearray(x);locs=[]
    maps={tag:valid_map(x,tag) for tag in 'wr'}
    for v in (a1,b1):
        assert maps['w'][v][0]+8<maps['r'][v][0]
    assert max(maps['w'][v][0]+8 for v in (a1,b1))<min(maps['r'][v][0] for v in (a1,b1))
    for tag in ('r' if action=='dup' else action):
        (i,k),(j,h)=maps[tag][a1],maps[tag][b1]
        assert abs(i-j)>=8 and k==h
        q[i:i+8]=x[j:j+8]
        if action!='dup':q[j:j+8]=x[i:i+8]
        locs.extend([i,j])
    arc=m/(name+'.archive');log=n/(name+'.log');out=n/(name+'.out')
    image=source.replace(x,q)
    assert 0<sum(i!=j for i,j in zip(image,source))<=8*len(locs)
    if mode=='run' and not out.exists():
        arc.write_bytes(image);assert extract(arc)==q
        with log.open('w') as err,out.open('wb') as f:
            sp.run([m/'host',lib,'test','0',arc,'load'],check=True,stdout=f,stderr=err,timeout=60)
    assert arc.read_bytes()==image and arc.with_suffix('.bin').read_bytes()==q
    got=struct.unpack('<512I',out.read_bytes())
    assert all(x==0xcccccccc for i,x in enumerate(got) if i%8)
    perm={} if action=='wr' else {a1:b1} if action=='dup' else {a1:b1,b1:a1}
    pred=model(size,perm)
    return [size,a1,b1,action,'+'.join(map(str,locs)),sum(i!=j for i,j in zip(before,got)),
            sum(i!=j for i,j in zip(pred,got)),sha(out),sha(arc)]
def plan(group):
    if group=='pilot':
        for a1,b1,t in [(0,1,'dup'),(0,7,'r'),(0,7,'w'),(0,7,'wr')]:
            yield 144,a1,b1,t
    if group=='round':
        for size in [132,144,160,192,224,320]:
            x=body(size);w1=valid_map(x,'w');r1=valid_map(x,'r')
            allowed=sorted(k for k in r1 if k>0 and k in w1 and r1[k][1]==r1[0][1])
            for j in sorted(set([1,2,3,4,5,6,7,10,12,15,16,31,32,48,64,89,allowed[-1]])&set(allowed)):
                if size==144 and j==7:continue
                yield size,0,j,'r'
                if w1[j][1]==w1[0][1]:
                    yield size,0,j,'w'
                    yield size,0,j,'wr'
        for a1,b1 in [(10,52),(11,53),(12,54)]:
            for t in ['w','r','wr']:yield 192,a1,b1,t
def probe(mode,group):
    data=[]
    for args in plan(group):
        row=trial(mode,*args);data.append(row)
        print(*row[:7],flush=True)
    assert data
    save(n/('spill-'+group+'.csv'),'count a b action pc changed wrong output archive',data,mode)
if __name__=='__main__':probe(*sys.argv[1:])
