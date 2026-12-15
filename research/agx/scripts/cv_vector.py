"""Single vector loads with observable input bits on each output lane."""
from conversions import *
from cv_view import view
def cases_vec():
    # 48 complete float4 inputs in the three-float-per-thread fixture. Use the first 32 twice.
    for mode,op,j,flags in itertools.product('ba','nlur',range(4),range(4)):
        n='vv'+mode+op+str(j)+str(flags)
        single=case('cvd'+op+'0'+str(flags))
        body=single[1]
        import re
        body=re.sub(r'\ba\b','v4['+str(j)+']',body)
        inputs='float4 v4=reinterpret_cast<device const float4*>(x)[i&31];'
        extra='reinterpret_cast<device uint4*>(out)[2*i+1]=as_type<uint4>(v4);'
        forw=inputs+(extra+body if mode=='b' else body+extra)
        yield n,forw,j,single[2]
def answer(k,j,fn):
    floats=struct.unpack('<192f',packed(k))
    def f(i,*args):
        rel=4*(i&31)
        v=floats[rel:rel+4]
        return fn(i,v[j],0,0)+[0xcccccccc]*3+[bits(x) for x in v]
    return f
def run():
    with (base/'raw/cv-vec.csv').open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('name size main cast0 cast1 matches'.split())
        for n,code,j,fn in cases_vec():
            (out/(n+'.metal')).write_text(template.replace('// BODY',code))
            arc=out/(n+'.archive')
            digests=[check(n,arc,k,answer(k,j,fn),mode,out/(n+'.'+k+'.out')) for k,mode in [('cast0','write'),('cast1','load')]]
            b=extract(arc)
            w.writerow([n,len(b),hashlib.sha256(b).hexdigest(),*digests,len(view(b))])
if __name__=='__main__':run()
