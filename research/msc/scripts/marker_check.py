"""Check all markers across the decoded operands, DXIL, AIR and native bodies."""
from markers import *
from bisect import bisect_left
import re
def read(k,ext):return (marker/(k+ext)).read_bytes()
def digest(k,ext):return hashlib.sha256(read(k,ext)).hexdigest()
def pipeline(key,air):
    text=read(key,'-typed.original.ll' if air else '.dxil.dis').decode()
    function=text[text.index('define void @main'):].split('\n}')[0]
    neg=re.compile(r'^  %(\d+) = '+(r'fneg float ' if air else r'fsub float -0\.000000e\+00, ')+r'%(\d+)$')
    needle='float @air.fma.f32(' if air else 'float @dx.op.tertiary.f32(i32 46,'
    replacements={};seen=set();mask=0
    kept=[];ids=[]
    for line in function.splitlines():
        line=line.split(';',1)[0].rstrip()
        if not line:continue
        if m:=neg.match(line):
            replacements[int(m[1])]=int(m[2])
            continue
        if needle in line:
            args=re.findall(r'%(\d+)',line)
            assert len(args)==4
            if int(args[-1]) in replacements:
                mask|=1<<len(ids)
                seen.add(int(args[-1]))
            ids.append('%'+args[0])
        kept.append(line)
    assert len(ids)==64 and set(replacements)==seen
    remove=sorted(replacements)
    def norm(m):
        n=int(m[2])
        n=replacements.get(n,n)
        return m[1]+str(n-bisect_left(remove,n))
    s=re.sub(r'(%|^)(\d+)(?=\b)',norm,'\n'.join(kept),flags=re.M)
    return s,mask,ids
def verify(full=True):
    loc=list(csv.DictReader((results/'marker-pcs.csv').open()))
    packed=[x for x in loc if x['operation']=='v_pk_fma_f16']
    assert len(packed)==32 and all((x['bytes'],x['neg'],x['neg_hi'],x['opsel'],x['opsel_hi'])==('8','0','0','0','7') for x in packed)
    prev=list(csv.DictReader((root/'agx/raw/fma-site-map.csv').open()))
    assert len(prev)==64 and all(i==int(x['site']) for i,x in enumerate(prev))
    b=read('base','.metallib.archive.bin')
    assert b==(out/'demand.metallib.archive.bin').read_bytes() and read('base','.dxil')==(out/'demand.dxil').read_bytes()
    ctrl=(out/'stock-exact.metallib.archive.bin').read_bytes()
    delta=[i for i,(x,y) in enumerate(zip(b,ctrl)) if x!=y]
    print('separate optimized builds',len(b),len(ctrl),'differences',len(delta),min(delta),max(delta))
    assert b[:8000]==ctrl[:8000]
    dx,_,dids=pipeline('base',False)
    air,_,aids=pipeline('base',True)
    fields=[int(x['addend_sign_offset']) for x in prev]
    assert len(set(fields))==64
    with (results/'marker-map.csv').open('w') as f:
        w=csv.writer(f);w.writerow('position gfx_pc half dxil_fmad air_fma archive_addend_sign_byte bit pair row_mod4 col_mod4'.split())
        for i,q in enumerate(prev):
            w.writerow([i,packed[i//2]['pc'],['low','high'][i%2],dids[i],aids[i],fields[i],4,q['k_pair'],q['row_mod4'],q['col_mod4']])
    total=0
    with (results/('marker-proof.csv' if full else 'marker-pilot.csv')).open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name selected mask dxil metallib native'.split())
        for key,mask in keys(full):
            expected=bytearray(b)
            for i,j in enumerate(fields):
                if mask>>i&1:expected[j]^=16
            assert read(key,'.metallib.archive.bin')==expected,key
            for is_air,reference in [(False,dx),(True,air)]:
                normalized,observed,_=pipeline(key,is_air)
                assert observed==mask,(key,is_air,hex(mask),hex(observed))
                if normalized!=reference:
                    diff=next((i,x,y) for i,(x,y) in enumerate(zip(normalized.splitlines(),reference.splitlines())) if x!=y)
                    raise AssertionError((key,is_air,diff))
            w.writerow([key,mask.bit_count(),hex(mask),*[digest(key,ext) for ext in ['.dxil','.metallib','.metallib.archive.bin']]])
            total+=1
    print(total,'DXIL and AIR bodies normalized exactly, whole main reconstructions passed')
if __name__=='__main__':verify('pilot' not in sys.argv)
