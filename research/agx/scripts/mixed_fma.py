"""Which rounding happens at the f32 producer -> half consumer boundary?
Use normal values that distinguish 32→16 from 16 rounding on every lane."""
from conversions import *
import random
from collections import Counter
def triplets():
    for i in range(64):
        k=2*(i%16)+1
        exponent=11+(i//16)
        neg=sign(i&8)
        x=neg*1.5*2**exponent
        y=1+k/1024
        z=neg*sign(k%4==1)*2.**(exponent-25)
        assert all(abs(q)>=2**-14 and from_half(bits(q,True))==bits(q) for q in (x,y,z))
        yield x,y,z
def reference(row):
    # For these scaled triplets the product and addition are exact as binary64.
    x,y,z=row
    s=math.fma(x,y,z)
    double=to_half(bits(s))
    single=bits(s,True)
    assert double!=single
    return {'packed':double,'native':single,'separate':bits(f32(from_half(bits(x*y,True)))+z,True),
            'float':bits(s),'extend':from_half(double),'short':from_half(single)}
def variants():
    for kind in ['low','high','cast']:
        for order in ['012','120','201']:
            get=lambda j:('half('+j+')' if kind=='cast' else
                          'as_type<half>(ushort(as_type<uint>('+j+')'+('>>16' if kind=='high' else '')+'))')
            names=['abc'[int(i)] for i in order]
            args=list(map(get,names))
            floats=['float('+k+')' for k in args]
            f='fma('+','.join(floats)+')'
            h='fma('+','.join(args)+')'
            expressions={'packed':'half('+f+')','native':h,'float':f,'extend':'float(half('+f+'))',
                         'short':'float('+h+')','separate':'half('+args[0]+'*'+args[1]+')+'+args[2]}
            for op,expr in expressions.items():
                word='uint' if op in ('float','extend','short') else 'ushort'
                name='mf_'+kind+'_'+order+'_'+op
                yield name,kind,order,op,'out[8*i]=as_type<'+word+'>('+expr+');'
def fixture(rows,kind,order):
    words=[]
    for row in rows:
        v=[0]*3
        for ix,x in zip(order,row):
            h=bits(x,True)
            v[int(ix)]={'low':h|(0x3c00<<16),'high':(h<<16)|0x4000,'cast':bits(x)}[kind]
        words.extend(v)
    return struct.pack('<192I',*words)
def run(execute):
    rows=list(triplets())
    obs=[reference(row) for row in rows]
    with (base/'raw/mixed-fma.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name inputs order op bytes sha errors different_from_alternate'.split())
        for n,kind,order,op,code in variants():
            src=out/(n+'.metal');archive=out/(n+'.archive')
            data=fixture(rows,kind,order)
            inp=out/(n+'.input');output=out/(n+'.out')
            if execute:
                src.write_text(template.replace('// BODY',code));inp.write_bytes(data)
                result=sp.check_output([exe,src,'test','0',archive,'write'],input=data)
                repeat=sp.check_output([exe,src,'test','0',archive,'load'],input=data)
                output.write_bytes(result)
                assert repeat==result
                body=extract(archive)
            else:
                assert inp.read_bytes()==data and src.read_text()==template.replace('// BODY',code)
                body=raw(n)
            u=memoryview(output.read_bytes()).cast('I')
            assert len(u)==512 and all(x==0xcccccccc for i,x in enumerate(u) if i%8)
            other={'packed':'native','native':'packed','short':'extend','extend':'short','separate':'native'}.get(op)
            err=sum(t[op]!=x for t,x in zip(obs,u[::8]))
            diff=sum(t[other]!=x for t,x in zip(obs,u[::8])) if other else ''
            w.writerow([n,kind,order,op,len(body),hashlib.sha256(body).hexdigest(),err,diff])
    print('54 programs')
if __name__=='__main__':run('run' in sys.argv)
