"""Run existing control archives on bit patterns, keeping NaNs out of Python conversions."""
from cv_vector import *
from collections import Counter
half_set=[0,1,2,0x03ff,0x0400,0x0401,0x3555,0x3c00,0x3fff,0x4000,0x7bff,0x7c00,0x7c01,0x7d55,0x7e00,0x7fff]
f_set=[0,1,0x7fffff,0x800000,0x32ffffff,0x33000000,0x33000001,0x33800000,
       0x38000000,0x387fc000,0x387fe000,0x387fffff,0x38800000,0x3f800fff,0x3f801000,
       0x3f801001,0x3f803000,0x3f805000,0x40000000,0x477fe000,0x477fefff,0x477ff000,
       0x477ff001,0x47800000,0x7f7fffff,0x7f800000,0x7f800001,0x7f812345,0x7fa55555,0x7fc00000,0x7fc0d00d,0x7fffffff]
floats=f_set+[x|1<<31 for x in f_set]
halves=half_set+[x|1<<15 for x in half_set]
def reference(op,flags,src):
    if op in 'nr':
        isnan=(src&0x7fffffff)>0x7f800000
        v=to_half(src)
    else:
        v=(src&65535) if op=='l' else (src>>16)
        isnan=(v&0x7fff)>0x7c00
    if flags&2:v&=0x7fff
    if flags&1:v^=0x8000
    # Report all actual NaN encodings separately, regardless of sign flags.
    return isnan,v if op=='n' else from_half(v)
def inputs(layout,op):
    vec=layout in 'ab'
    stride=4 if vec else 3
    n=32 if vec else 64
    values=floats if op in 'nr' else [v|(v<<16) for v in halves]*2
    for k in range(0,64,n):
        words=[]
        for v in values[k:k+n]:words.extend([v]*stride)
        yield k//n,values[k:k+n],words+[0]*(192-len(words))
def run(execute=False):
    with (base/'raw/cv-edge.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name op flags numeric different_nan_inputs numeric_bad nan_bits'.split())
        for layout,op,flags in itertools.product('dsab','nlur',range(4)):
            prefix='cv' if layout in 'ds' else 'vv'
            name=prefix+layout+op+'0'+str(flags)
            bad=0;nan=Counter();ordinary=0
            for k,values,words in inputs(layout,op):
                p=out/(name+f'.edge{k}')
                fixture=struct.pack('<192I',*words)
                if execute:
                    p.with_suffix('.edge'+str(k)+'.input').write_bytes(fixture)
                    got=sp.check_output([exe,out/(name+'.metal'),'test','0',out/(name+'.archive'),'load'],input=fixture)
                    p.write_bytes(got)
                else:
                    assert p.with_suffix('.edge'+str(k)+'.input').read_bytes()==fixture
                    got=p.read_bytes()
                u=memoryview(got).cast('I')
                assert len(u)==512
                for i in range(64):
                    src=values[i%len(values)]
                    echo={'s':(1,2,3),'a':(4,5,6,7),'b':(4,5,6,7),'d':()}[layout]
                    assert all(u[8*i+j]==(src if j in echo else 0xcccccccc) for j in range(1,8)),(name,i)
                    isnan,expect=reference(op,flags,src)
                    if isnan:nan[u[8*i]]+=1
                    else:
                        ordinary+=1
                        if u[8*i]!=expect:bad+=1
            w.writerow([name,op,flags,ordinary,sum(nan.values()),bad,' '.join(f'{v:x}={n}' for v,n in sorted(nan.items()))])
    print('Recorded 64 bit-pattern controls')
if __name__=='__main__':run('run' in sys.argv)
