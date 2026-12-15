"""Re-use the 48 existing three-distinct-input half FMA binaries and probe prefixes.
Emit the packed counterpart and test a rounding-bit substitution if it is exact."""
from mixed_fma import *
from fpview import regions
import re
def comparisons():
    for extra in [False,True]:
        for n,body,fn in cases(extra):
            s=n[-4:-1]
            if n[0]!='h' or len(set(s))<3:continue
            m=re.search(r'fma\(([^)]+)\)',body)
            args=m[1].split(',')
            other=body.replace(m[0],'half(fma('+','.join('float('+x+')' for x in args)+'))')
            flags=int(n[-1])
            rows=[]
            for x,y,z in triplets():
                values=[0,0,0]
                for idx,v in zip(s,[x*sign(flags&1),y,z*sign(flags&2)]):
                    values[int(idx)]=v
                rows.append(values)
            data=b''.join(struct.pack('<3f',*v) for v in rows)
            yield n,body,other,rows,data
def encode(n,code):
    return template.replace('// BODY',code)
def run(execute):
    tally=Counter()
    with (base/'raw/mixed-pairs.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name start width native packed edits predicted executed distinct packed_sha'.split())
        for n,body,other,vals,fixture in comparisons():
            name='packed_'+n
            assert (out/(n+'.metal')).read_text()==encode(n,body)
            arc=out/(name+'.archive')
            src=out/(name+'.metal')
            src0=out/(n+'.metal')
            original=out/(n+'.archive')
            if execute:
                src.write_text(encode(n,other))
                (out/(name+'.input')).write_bytes(fixture)
                for suffix,source,archive,mode in [('native',src0,original,'load'),('packed',src,arc,'write')]:
                    got=sp.check_output([exe,source,'test','0',archive,mode],input=fixture)
                    (out/(name+'.'+suffix)).write_bytes(got)
                extract(arc)
            assert src.read_text()==encode(n,other) and (out/(name+'.input')).read_bytes()==fixture
            for op in ['native','packed']:
                target=bytearray()
                for row,triple in zip(vals,triplets()):
                    words=[reference(triple)[op]]+([bits(t) for t in row] if n[1]=='s' else [])
                    target+=struct.pack('<8I',*(words+[0xcccccccc]*(8-len(words))))
                assert target==(out/(name+'.'+op)).read_bytes(),(n,op)
            b=raw(n);p=raw(name)
            region,=regions(b)
            pred=bytearray(b)
            assert not pred[region.offset]&1
            pred[region.offset]|=1
            success=pred==p
            hit=False
            if success:
                x=original.read_bytes()
                assert x.count(b)==1 and len(pred)==len(b)
                edited=out/(name+'.swap.archive')
                if execute:
                    edited.write_bytes(x.replace(b,pred))
                    patched=sp.check_output([exe,src0,'test','0',edited,'load'],input=fixture)
                    (out/(name+'.swap.out')).write_bytes(patched)
                assert edited.read_bytes()==x.replace(b,pred)
                assert (out/(name+'.swap.out')).read_bytes()==(out/(name+'.packed')).read_bytes()
                hit=True
            w.writerow([n,region.offset,region.length,len(b),len(p),len(changes(b,p)),success,hit,64,hashlib.sha256(p).hexdigest()])
            tally[region.form,region.length,hit]+=1
    print(tally)
if __name__=='__main__':run('run' in sys.argv)
