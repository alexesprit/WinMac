"""High-half reference parents below the original pressure range."""
from upper_air import *
import subword_hold as old
from archive_ir import ir
from types import FunctionType
small=(32,64,96,124,128,144,192)
def parents(mode):
    cases=FunctionType(old.cases_for.__code__,dict(vars(old),tags=lambda _:small))
    data=[]
    for c,k,s,f in cases('high'):
        assert not set(small)&set(old.alternate) and k==base(c).name
        row=dispatch(mode,k,s,f)
        p=base(c).with_suffix('.ll')
        if mode=='run' and not p.exists():ir(base(c).with_suffix('.archive'))
        t=p.read_text()
        assert order(t)==[64*i for i in range(c)]
        assert t.count('lshr i32')==c
        data.append([*row,sha(p),sha(p.with_suffix('.metallib'))])
        print(c,row[5],row[8],flush=True)
    save(raw/'parents.csv',header+' ir library',data,mode)
if __name__=='__main__':parents(sys.argv[1])
