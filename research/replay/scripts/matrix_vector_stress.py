"""Expose additional limits of numerical equivalence on vector kernels."""
from matrix_vector_guard import *
labels=['signedzero','small','underflow','overflow','overflow_cancel','adjacent','distant','across',
        'subnormal','boundary','finitebits','allbits','midpoint','clamp']
def stress_source():
    t=once(mirrored(),'static uint32_t seed;','static uint32_t seed;\nstatic int testH,testK,testN;')
    t=once(t,'    seed=365+index;','    seed=365+index;testH=h;testN=n;testK=k;')
    return once(t,'      default:abort();',(src/'matrix_vector_stress.inc').read_text()+'      default:abort();')
def stress(task,metal,tag,build,keys=guarded,lib=None):
    if lib is None:lib=version(task,metal,'26.2','matrix_vector_guard.metal',('matrix_vector_diag.metal','matrix_vector.metal'))[0]/'shader.metallib'
    cases=[[h,256*(s+1),32,s,m,13,f,0,1]for h in range(3) for s in (0,1)for f in range(3)for m in range(18,18+len(labels))]
    result=run_fixtures(task,tag,cases,keys,lib,build,'vectorStress1',stress_source)
    if build:return
    rows0=result[0]
    summary=[]
    with (data/tag/'records.bin').open('rb')as stream:
        for index,(h,k,n,s,mode,slot,flag,*_)in enumerate(cases):
            arrays=[memoryview(stream.read(n*2)).cast('H')for j in range(3+len(keys))]
            assert all(len(r)==n for r in arrays)
            ref=arrays[3]
            for j,key in enumerate(keys):
                a=arrays[j+3];bad=0
                c=Counter()
                for x,y in zip(a,ref,strict=True):
                    if x==y:continue
                    bad+=1
                    if (x|y)&0x7fff==0:c['zero']+=1
                    elif (x&0x7fff)>0x7c00 and (y&0x7fff)>0x7c00:c['nan']+=1
                    elif max(x&0x7fff,y&0x7fff)>=0x7c00:c['special']+=1
                    else:c['other']+=1
                assert bad==rows0[index*len(keys)+j][12]
                summary.append([index,key,h,k,mode,labels[mode-18],flag,n,bad,c['zero'],c['nan'],c['special'],c['other']])
    save(raw/tag/'extremes.csv','case path h k mode stimulus flag n different zero nan special finite',summary,task)
    for key in keys:
        q=[r for r in summary if r[1]==key]
        print(key,*[sum(r[i]for r in q)for i in range(7,13)])
if __name__=='__main__':
    task,metal,tag,*args=sys.argv[1:];locations(task);stress(task,metal,tag,bool(args))
