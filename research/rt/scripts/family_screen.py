"""Screen candidate store pairs and the proposed scratch ABI independently."""
from queue_promote import *
from depth_replay import store_table
family=[h for h,d in rows.items() if d['family']=='Gather']
fa=samples.parent/'family';fr=stats.parent/'family'
for p in fa,fr:p.mkdir(exist_ok=True)
def raw(h,route):
    return (file(h,'-typed.original.ll') if route=='msc' else direct/(h+'-rt-final.ll')).read_text()
def heap(s,route):
    return one(s,r'^define void @main\(.*?%struct.res_desc_heap_ab addrspace\(2\)\* (%\d+)') if route=='msc' else '%heap'
def stores(p):
    return [(k,q) for k,q in p.d.items() if q[2:3]==['dx.op.textureStore.f32'] and q[7].startswith('v')]
def screen():
    for h in family:
        p=Program(h);b=p.handles();z=stores(p)
        assert len(z)==4
        ids=[b[q[4]] for k,q in z]
        assert ids==[('heap',284,4100,1033),('heap',283,4100,1033)]*2
        assert len({tuple(q[5:7]) for k,q in z})==1
        assert len({(p.at[k],q[7]) for k,q in z})==2
        for route in ('msc','direct'):
            s=raw(h,route);c=Column(s);test=rewrite(c,route,6)
            actual=heap(s,route)
            expected=one(test,r'^  %before.raw = bitcast .*?\* (%\w+) to i8 addrspace')
            yield [h,route,rows[h]['profile_ms'],len(p.br),p.at[z[0][0]],p.at[z[2][0]],
                   c.start,s.count('call void @air.write_texture_3d'),actual,expected,int(actual!=expected),
                   s.count('call i32 @air.simd_or'),hashlib.sha256(s.encode()).hexdigest()]
if __name__=='__main__':
    found=list(screen())
    store_table(fr/'screen.csv','hash route prior_ms blocks early late late_air stores heap previous wrong_heap simd_or sha',found,sys.argv[1])
    print('loop matches',len(found),'would use wrong heap',[(q[0][:4],q[1]) for q in found if q[10]])
