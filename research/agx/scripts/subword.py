"""Use the private-array controls with narrow elements, retaining all 64 lane oracles."""
from private_fields import *
import itertools
sub=n/'subword'
sub.mkdir(exist_ok=True)
def cases(group):
    # Separate calibration and test sets. The dynamic index of slab writes
    # keeps Apple's compiler from removing the local array.
    if group in ('half','byte'):
        typ={'half':'ushort','byte':'uchar'}[group]
        step=2 if typ=='ushort' else 4
        indices=sorted({0,1,2,3,4,5,6,7,8,31,60,61,62,63,64,65,127,128,1023}|
                       {(1<<j)-step for j in range(2,11)}|
                       {(1<<j)+1-step for j in range(3,10)})
        for store,k in itertools.product([False,True],indices):
            yield k,store,1024,typ
    elif group=='held':
        for typ in ('ushort','uchar'):
            known={t[0] for t in cases('half' if typ=='ushort' else 'byte')}
            test=[k for k in (9,10,11,12,14,17,18,19,25,29,33,39,47,56,57,58,59,66,67,69,72,75,86,92,
                              115,122,123,125,150,161,213,244,253,254,255,256,257,258,259,275,333,384,471,509,514,647,701,767,819,
                              918,962,989,1013,1019,1021,1022) if k not in known]
            for store,k in itertools.product([False,True],test):yield k,store,1024,typ
    else:raise ValueError(group)

def job(mode,group):
    data=[]
    for spec in cases(group):
        row=dispatch(mode,*access(*spec))
        data.append(row)
        if mode=='run':print(*row[:9],flush=True)
    assert data
    save(sub/(group+'.csv'),header,data,mode)
    print(group,len(data),'full checks',collections.Counter((q[4],q[8]) for q in data))
if __name__=='__main__':
    for group in sys.argv[2:]:job(sys.argv[1],group)
