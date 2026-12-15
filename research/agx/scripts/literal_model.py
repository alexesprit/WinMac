"""Find independent wide uint stores with the same fixed bits as the two typed sampler sites."""
from literal_codec import *
from types import FunctionType
import re
nums=[seed,0xd6139079,0xac22b6aa,0x921b0273,0xc5334726,0x8cf60702,0x953f122d,0xeaf03765]
def wide_source(op,k):
    n=int(op[4:]);assert 3<=n<=8
    emit=nums[:n].copy();emit[0]=k
    src=corpus.template.replace('// BODY','\n'.join(f'    out[8*i+{j}]=0x{v:08x}u;' for j,v in enumerate(emit)))
    return src,struct.pack('<512I',*((emit+[0xcccccccc]*(8-n))*64))
more=FunctionType(run_case.__code__,dict(run_case.__globals__,program=wide_source))
def train(task):
    data=[];hits=[]
    for n in range(3,9):
        key='wide'+str(n)
        for v in [seed,0x7254bd08]:
            r=more(task,key,v)
            data.append(r)
            main=from_case(key,v)['main']
            for pc in range(0,len(main)-7,2):
                word=readword(main,pc)
                if word&0x8f!=0x0c:continue
                expected=[v,*nums[1:n]]
                if decode(word) not in expected:continue
                j=expected.index(decode(word))
                hits.append([key,v,pc,j,hex(word&~mask),decode(word)])
    print(Counter(v[4] for v in hits))
    save(reports/'wide-stores.csv','key op value source archive result pre bytes prefix main found window',data,task)
    save(reports/'wide-hits.csv','op seed pc component fixed value',hits,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    train(task)
