"""Independent byte and guard checks for valid and invalid class lists."""
from many_model import *
import random
d=ma/'rank-data';d.mkdir(exist_ok=True)
r=mr/'rank';r.mkdir(exist_ok=True)
def build():
    using(compile_msl,samples=ma)(code/'many_rank.metal','many_rank')
    sp.run(['xcrun','clang++','-fobjc-arc','-std=c++17','-O2','-framework','Metal','-framework','Foundation',code/'many_rank.mm','-o',ma/'rank'],check=True)
def words(words):return struct.pack(f'<{len(words)}I',*words)
def guarded(data,byte):return bytes([byte])*4096+data+bytes([byte])*4096
def check_rank(i,case,mode):
    w,h,m,t=case;cap=w*h
    dest=d/str(i);rng=random.Random(840912+i)
    if mode=='run':dest.mkdir(exist_ok=True)
    labels=list(range(32));rng.shuffle(labels)
    headers=[0xafe01234]*256;keys=[];output=[];status=[]
    for bucket in range(32):
        count=[0,1,2,cap,cap-1,cap+1,255,256,257,32][bucket] if bucket<10 else rng.randrange(2,cap+1)
        headers[bucket*8]=count
        coords=[x+256*y for x in range(w) for y in range(h)]
        rng.shuffle(coords)
        if bucket in (10,11):
            count=cap;headers[bucket*8]=count
            coords[-1]=coords[0] if bucket==10 else 0xff
        packed=[p|(rng.getrandbits(16)<<16) for p in coords]
        keys.extend(packed)
        ordered=packed[:count]
        if not count:result=0
        elif count>cap:result=4;ordered=[]
        elif not m or count<t:result=1
        elif bucket in (10,11):result=3
        else:result=2;ordered.sort(key=lambda k:priority('xmajor' if m==2 else 'ymajor',k&65535))
        output.extend(ordered+[0xabababab]*(cap-len(ordered)));status.append(result)
    contents={'input':guarded(words(keys),0x67),'headers':guarded(words(headers),0x44),'config':words([w,h,m,t,*labels])}
    for name,data in contents.items():
        if mode=='run':(dest/name).write_bytes(data)
        assert data==(dest/name).read_bytes()
    return dest,{'input.out':contents['input'],'headers.out':contents['headers'],
         'output':guarded(words(output),0xab),'status':guarded(words(status),0x7b)},Counter(status)
def verify(mode):
    cases=[(w,h,method,t) for w,h in [(32,32),(31,17),(19,21)] for method,t in [(0,0),(1,0),(2,0),(2,256),(2,512)]]
    records=[check_rank(i,case,mode) for i,case in enumerate(cases)]
    lib=ma/'many_rank.metallib';exe=ma/'rank'
    if mode=='run' and not (r/'result.csv').exists():
        with (r/'device.log').open('w') as f,(r/'errors.log').open('w') as e:
            sp.run([exe,lib,*[q[0] for q in records]],stdout=f,stderr=e,check=True)
        with (r/'extract.log').open('w') as f:sp.run([root/'agx/scripts/extract',str(lib)+'.archive'],stdout=f,check=True)
    native=sha(Path(str(lib)+'.archive.bin'));results=[];checks=Counter()
    for case,(dest,expected,counts) in zip(cases,records):
        for k,b in expected.items():assert (dest/k).read_bytes()==b,(case,k)
        results.append([*case,*[counts[i] for i in range(5)],sha(dest/'output'),sha(dest/'status'),sha(exe),sha(lib),native])
        checks.update(counts)
    store_table(r/'result.csv','w h mode threshold empty copied ranked rejected overfull output status host library native',results,mode)
    print('cases',len(records),'buckets',sum(checks.values()),checks)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:verify(sys.argv[1])
