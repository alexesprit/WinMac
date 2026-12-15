"""Probe each input and destination's coordinates independently of arithmetic."""
from matrix_device import *
from matrix_version import version
def layout_host():
    text=(src/'matrix_lane.m').read_text()
    assert text.count('1024')==2
    text=text.replace('1024','(6*32*65+32)*4')
    return text.split('    float *a=result.contents;')[0].replace('#include "archive.h"','#include "'+str(src/'archive.h')+'"')+'''
    for(int i=6*32*65;i<6*32*65+32;i++)assert(((uint32_t*)result.contents)[i]==0xfefefefe);
    assert(fwrite(result.contents,4,6*32*65,stdout)==6*32*65);
}}
'''
def probe(task,tag,target,run):
    out,dest=version(task,tag,target,'matrix_coordinates.metal')
    _,exe=host(task,'coordinatesHost',layout_host())
    if not run:return
    f=dest/'map.bin'
    if task=='run'and not f.exists():
        held=view_combo.lock()
        res=sp.check_output([exe,out/'shader.metallib'])
        assert len(res)==6*32*65*4
        assign(task,f,res)
    buf=memoryview(f.read_bytes()).cast('i')
    summary=[];slots=[]
    for j in range(6):
        kind='left right out'.split()[j%3]
        dst=['float','half'][j//3]
        nx,ny=[(32,16),(16,32),(16,16)][j%3]
        coords=Counter();caps=set()
        for lane in range(32):
            off=(j*32+lane)*65
            n=buf[off];assert 0<=n<=32
            caps.add(n)
            for t in range(n):
                x,y=buf[off+1+2*t:off+3+2*t]
                if (x,y)!=(-1,-1):coords[x,y]+=1
                slots.append([target,dst,kind,lane,t,x,y])
        want={(x,y)for x in range(nx)for y in range(ny)}
        summary.append([target,dst,kind,len(want),min(caps),max(caps),sum(coords.values()),len(coords),len(want-set(coords)),len(set(coords)-want)])
        print(*summary[-1])
        if target=='26.2':assert not summary[-1][-2] and not summary[-1][-1]
    save(dest/'summary.csv','target type tensor positions mincap maxcap valid unique missing outside',summary,task)
    save(dest/'locations.csv','target type tensor lane slot x y',slots,task)
    assign(task,dest/'map.sha256',sha(f)+'\n'+sha(out/'shader.metallib.archive')+'\n')
if __name__=='__main__':
    task,phase=sys.argv[1:];locations(task)
    assert phase in ['build','probe']
    for target,tag in [('26.0','coords0'),('26.2','coords2')]:
        probe(task,tag,target,phase=='probe')
