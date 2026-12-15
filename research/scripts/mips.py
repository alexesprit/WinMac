"""Independent mip reference using normalized coordinates and 32-bit outputs."""
from texture_audit import *
import math
def mip_test():
    known=set()
    for label in ['inner-lod1','inner-lod2']:
        p=raw/label;summary=rows(p/'summary.csv')
        assert len(summary)==36
        for entry in summary:
            case,v=entry['case'],entry['variant']
            name='tex_'+case.split('_')[0]+'_'+v
            samples=rows(p/(case+'.csv'))
            sel=[s for s in samples if s['name']==name]
            assert len(sel)==16 and all(x['guards']==x['errors']=='0' for x in sel)
            assert abs(statistics.median(float(s['us']) for s in sel if int(s['trial'])>1)-float(entry['median_us']))<=0.0001
            assert (d/(name+'.metallib.archive.bin')).stat().st_size==int(entry['main_B'])
            y=(p/(case+'.expected')).read_bytes()
            assert (p/(case+'.'+name+'.out')).read_bytes()==y+b'\xcc'*256
            x=(p/(case+'.inputs')).read_bytes()
            key=(hashlib.sha256(x).digest(),hashlib.sha256(y).digest())
            if key in known:continue
            known.add(key)
            assert len(x)==len(y)==1<<20
            active=0;steps=set()
            def coord(t,mode,dim):
                if mode==0:return max(0,min(dim-1,math.floor(t*dim)))
                if mode==2:t=1-abs((t%2)-1)
                return math.floor((t%1)*dim)
            for (k,u,t,lod),got in zip(struct.iter_unpack('<Ifff',x),struct.iter_unpack('<ffff',y)):
                if not k&128:
                    assert got==(0,0,0,0)
                    continue
                active+=1;steps.add(lod)
                tex=k&31;s=(k>>5)&3
                def at(l):
                    n=8>>l
                    return (tex+1,1+16*l+coord(u,s,n),1+16*l+coord(t,int(s==3),n),1+128*l+tex)
                assert got==tuple((a+b)/2 for a,b in zip(at(math.floor(lod)),at(math.ceil(lod))))
            assert active==int(entry['active']) and steps=={k/2 for k in range(7)}
    for name in ('levels','maskedlevels'):
        assert len({sha(d/f'tex_{name}_{v}.gfx') for v in ('base','inner','branch')})==1
    print('Explicit LOD checks passed over 1,152 translated dispatches')
if __name__=='__main__':mip_test()
