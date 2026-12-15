"""Independent fixture model. Predict coordinates, mips, sampler outcomes and stores."""
from pathlib import Path
import struct,sys,math,csv,collections
from rt_graph import a,r,root,sha
def bits(x):
    return struct.unpack('I',struct.pack('f',x))[0]
def image(tex,u,v,w,lod,linear):
    n=[0,16,16,8,4,0,0,16][tex]>>lod
    sizes=[n,1 if tex==7 else n,n if tex==3 else 1]
    data=tex*128+lod*256
    scale=1
    for coord,extent in zip((u,v,w),sizes):
        # The texel test pattern is affine, so linear filtering returns the
        # center-indexed coordinate directly after clamping.
        pos=coord*extent
        data+=min(max(pos-0.5 if linear else math.floor(pos),0),extent-1)*scale
        scale*=extent
    if linear:
        # All operands are positive, normal and bounded. The earlier Gather
        # texture experiment established half precision and ties away for
        # these half-volume samples. Also check this on 2D mipmaps here.
        step=math.ldexp(1.0,math.frexp(data)[1]-11)
        data=math.floor(data/step+0.5)*step
    return data
def expected(tag,profile,tid,g,bug):
    vertical=tag=='rtquad'
    explicit=tag=='rtlevel'
    level=g%4
    x=tid%8;y=tid//8
    # For a 2D group every physical SIMD quartet covers one logical quad.
    lane=tid if bug or tag in ('rtline','rtlevel') else 4*((y//2)*4+x//2)+2*(y%2)+x%2
    u=(1+(0 if vertical else tid%2)*(1<<level))/16
    v=(1+((y if vertical else tid//2)%2)*(1<<level))/16
    linear=profile==2
    # A horizontal gradient exists even though the first case uses two
    # x bits. The other uses only y. Consecutive misassigned lanes in the
    # negative control then have identical coordinates and use LOD zero.
    effective=0 if bug and vertical else level
    l2=max(effective,2 if profile==1 else 0)
    l3=max(effective-1,1 if profile==1 else 0)
    if explicit:l2=l3=level
    idx=g*32+tid
    floats=[128*(1+tid%2)+16*y+x,image(1,u,v,0,0,False),image(1,u,v,0,l2,linear),
        image(3,u,v,0.5,0,linear),image(3,u,v,0.5,l3,linear),image(7,u,0.5,0,0,linear),
        image(4,.5,.5,0,0,linear)]
    position=128+16*(16*v-1)+(16*u-1)
    floats.extend([position+16,position+17,position+1,position])
    words=[0x5281,0x3f765432,idx,*map(bits,floats),16,16,5,8,8,8,4,16,5,1024,
         0x3f700000+idx*5+(tid%2),0xb400+idx,0xffffffff,31-lane if level else 0xffffffff,
         256,bits(image(1,u,v,0,0,not linear)),0xd417,lane]
    assert len(words)==32
    return dict(main=words,typed=[idx,x,y,0x5281],atom=[tid],volume=list(map(bits,[u,v,.5,1])))
def audit(label,tags,variants):
    d=root/'direct/raw'/label
    samples=list(csv.DictReader((d/'runs.csv').open()))
    assert len(samples)==3*len(tags)*len(variants)
    with (r/(label+'-audit.csv')).open('w') as out:
        w=csv.writer(out);w.writerow('program profile plane words cpu_mismatch msc_mismatch sha lib'.split())
        fail=0
        for tag in tags:
            for profile in range(3):
                for suffix in variants:
                    name=tag+suffix
                    assert any(q['name']==name and int(q['case'])==profile for q in samples)
                    negative=suffix=='-rt' and tag in ('rtcase','rtquad')
                    data=collections.defaultdict(list)
                    for gid in range(32):
                        for tid in range(32):
                            for plane,values in expected(tag,profile,tid,gid,negative).items():
                                data[plane].extend(values)
                    diff={}
                    for plane,words in data.items():
                        def load(n):return d/f'{profile}-{n}.{plane}'
                        path=load(name)
                        buf=path.read_bytes()
                        if plane!='volume':
                            assert buf[len(words)*4:]==bytes([{'atom':0xe3,'typed':0xc9,'main':0xa5}[plane]])*256
                        vals=memoryview(buf).cast('I')[:len(words)]
                        ref=memoryview(load(tag).read_bytes()).cast('I')
                        assert len(vals)==len(words)
                        errors=[i for i in range(len(words)) if words[i]!=vals[i]]
                        delta=sum(x!=y for x,y in zip(vals,ref))
                        w.writerow([name,profile,plane,len(words),len(errors),delta,sha(path),sha(a/(name+'.metallib'))])
                        if errors:
                            fail+=len(errors)
                            pos=errors[0]
                            print(name,profile,plane,len(errors),collections.Counter(i%32 for i in errors).most_common(5),pos,hex(words[pos]),hex(vals[pos]))
                        if delta:diff[plane]=delta
                    if not negative:assert not diff,diff
                    else:assert set(diff)=={'main'},diff
        print(label,'compared',len(samples),'runs','CPU mismatch',fail)
        assert not fail
if __name__=='__main__':
    audit('rtbind1',['rtcase'],['','-rt'])
    audit('rtbind2',['rtcase','rtquad'],['','-rt','-fixed'])
    for tag in ('rtline','rtlevel'):audit(tag+'1',[tag],['','-rt'])
