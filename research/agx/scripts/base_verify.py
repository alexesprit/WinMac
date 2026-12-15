"""Compare precompiled sparse-rank assignments. Require an emitted donor for each executed substitution."""
from base_hold import *
def late(task):
    data=[];changes=[]
    for rec,(layout,unused,j,e) in zip(read(logs/'base-plan.csv'),jobs(),strict=True):
        _,body,_,_=predict(e,layout)
        pattern=bytes.fromhex('0f6900060000')
        assert body.count(pattern)==1
        k=body.index(pattern)+len(pattern)
        lo,hi=int(rec['read']),int(rec['write'])
        expected=bytearray.fromhex('0f000300180210c04100800000000f000302010610c000200e000000')
        expected[1]=lo;expected[15]=hi
        assert body[k:]==expected and rec['name']==e.name
        data.append([e.name,k,lo,hi,body[k:].hex()])
        if len(layout)>1:
            next_slot=layout[(layout.index(j)+1)%len(layout)]
            donor=sample(layout,next_slot,unused)
            rank=sorted([*layout,1]).index(next_slot)
            tail=body[:k+1]+bytes([4*rank])+body[k+2:]
            changes.append(substitute(task,'rank',e,donor,'main',body,tail,['main','__TEXT']))
    save(logs/'base-check.csv','name offset input output bytes',data,task)
    save(logs/'base-hold-swaps.csv',spec,changes,task)
    print(len(data),'predictions',len(changes),'substitutions')
if __name__=='__main__':late(sys.argv[1])
