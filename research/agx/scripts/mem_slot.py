"""Test a buffer number without altering the program. Every donor buffer is bound."""
from mem_bind import *
def test(task):
    data=[]
    for k in slots:
        for pos,n in [(8,2),(9,2),(398,1),(460,2),(460,4)]:
            e=record(k,pos,n)
            src=record(2,pos,n)
            it,val=literal(sections(e)['__GPU_METADATA'])
            assert val==(5,k,n+pos%2,4,pos&~1)
            if k in (0,2):continue
            m=sections(src)['__GPU_METADATA'];r,_=literal(m)
            q=bytearray(m);struct.pack_into('<I',q,r[1],k)
            data.append(substitute(task,'binding',src,e,'__GPU_METADATA',m,bytes(q),['__GPU_METADATA']))
    save(logs/'patched-bindings.csv',spec,data,task)
if __name__=='__main__':test(sys.argv[1])
