"""Stage attribution for redundant, changed and unchanged main bodies.
Compare complete typed AIR and independently simplified copies of the same lines.
"""
from lds_panel import *
import itertools
def review():
    tool=Path(sp.check_output(['xcrun','-f','metal-as'],text=True).strip()).parent/'metal-opt'
    def simplify(s,pipeline):
        return sp.check_output([tool,'-passes=function('+pipeline+')','-S','-o','-','-'],input=s)
    stats=collections.Counter()
    totals=collections.Counter()
    with (r/'lds-stage.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp)
        w.writerow('hash tests same_main same_ir always_before always_after same_cfg same_opt'.split())
        for x in csv.DictReader((r/'lds-impact.csv').open()):
            h=x['hash']
            u,v=[(panel/(h+'-'+k+'-typed.original.ll')).read_bytes() for k in ['off','on']]
            before,after=(len(re.findall(br'^  br i1 (true|false),',s,re.M)) for s in [u,v])
            simple=(u==v or simplify(u,'simplifycfg')==simplify(v,'simplifycfg'))
            opt=(u==v or simplify(u,'instcombine,simplifycfg,dce')==simplify(v,'instcombine,simplifycfg,dce'))
            w.writerow([h,x['proved'],x['equal'],int(u==v),before,after,int(simple),int(opt)])
            key=(int(x['equal']),int(u==v),int(simple),int(opt))
            stats[key]+=1;totals[key]+=int(x['proved'])
    for k,v in stats.items():print(*k,'modules',v,'proofs',totals[k])
    with (r/'lds-r16.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow(['path','offset','src_u16','air_u16'])
        for n,m in [('srctag','bound'),('srcsrv','srvbound')]:
            a,b=[(work/f'h1-{v}.metallib.archive.bin').read_bytes() for v in [n,m]]
            assert len(a)==len(b)
            delta=[i for i in range(0,len(a),2) if a[i:i+2]!=b[i:i+2]]
            assert len(delta)==4
            for i,j in zip(delta[::2],delta[1::2]):
                assert j-i==4 and a[i:i+2]==b[j:j+2] and a[j:j+2]==b[i:i+2]
            for i in delta:w.writerow([n,i,a[i:i+2].hex(),b[i:i+2].hex()])
if __name__=='__main__':review()
