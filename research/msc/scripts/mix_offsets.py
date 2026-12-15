"""Compare symbolic relocations at their address relative to the extracted main."""
from mix_compile import *
def compare(task,h):
    data=[]
    for stage in compilers:
        for diag,fn in enumerate([member,diagnostic]):
            for b in range(4):
                p=fn(h,stage,b)
                z=pg.sections(p)
                n=len(z['prefix'])
                normalized=[(off-n,flags,name.decode()) for off,flags,name in z['relocs']]
                assert all(0<=off<len(z['main']) for off,_,_ in normalized)
                if not b:prior=normalized
                assert normalized==prior
                data.append([h,stage,diag,b,sha(p),n,len(z['main']),len(normalized),
                            json.dumps([row[0]for row in z['relocs']]),json.dumps(normalized)])
    write(rawmix/(h+'-offsets.csv'),'hash stage diag key lib pre main count positions normalized',data,task)
    print(h[:4],len(data),sum(t[7]for t in data),'relocation positions checked',flush=True)
if __name__=='__main__':
    task,*ids=sys.argv[1:]
    assert task in ('run','audit')
    for h in subset(ids):compare(task,h)
