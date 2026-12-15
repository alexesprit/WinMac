"""Use a fresh LLVM context when exposing typed bitcode from the saved library."""
from corpus_make import *
import llvmlite.binding as ll
def render(task):
    summary=[]
    data=rows(record/'libraries.csv')
    assert len(data)==770
    for i,row in enumerate(data):
        h=row['hash']
        p=local/(h+'.ll')
        b=unwrap((local/(h+'.metallib')).read_bytes())
        assert sha(b)==row['air']
        if task=='run' and not p.exists():
            with ll.create_context() as ctx:
                with ll.parse_bitcode(b,context=ctx) as m:
                    m.verify()
                    t=str(m)
                    assert t.count('define void @main(')==1 and t.count('\ndefine ')==1
                    p.write_text(t)
        t=p.read_text()
        summary.append([h,row['air'],sha(p),len(t),t.count(' = load '),t.count('call void @air.wg.barrier(')])
        if (i+1)%64==0:print('libraries',i+1,flush=True)
    write(record/'texts.csv','hash bitcode text bytes loads barriers',summary,task)
    print(len(summary),'loads',sum(z[-2] for z in summary),'barriers',sum(z[-1] for z in summary))
if __name__=='__main__':
    guard=lock()
    task=sys.argv[1];assert task in ('run','audit')
    render(task)
