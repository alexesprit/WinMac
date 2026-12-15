"""Executable address-level negative controls. Keep generated C files private."""
from matrix_route import *
def controls(task,label):
    dest=raw/label;out=data/label
    if task=='run':
        for a in (dest,out):a.mkdir(exist_ok=True)
    table=[]
    for i in range(3):
        f=study/f'h{i}-fp16.ssa'
        text=f.read_text()
        x=Pattern(text);x.identify()
        for name,want,patch in mutations(x):
            if name not in ('read-index-zero','write-zero','barrier-disabled'):continue
            g=Route(change(text,patch),i)
            target=out/f'{i}-{name}.c';exe=target.with_suffix('')
            assign(task,target,g.emit())
            cmd=['xcrun','clang','-std=c11','-O0','-I',str(src),str(target),'-o',str(exe)]
            if task=='run' and not exe.exists():
                with (dest/(target.stem+'.log')).open('x')as log:sp.run(cmd,stdout=log,stderr=log,check=True)
            inputs=plan(task,i,False)
            sample=' '.join(map(str,inputs[0]))+'\n'
            run=sp.run([exe],input=sample.encode(),capture_output=True,timeout=30)
            assign(task,dest/(target.stem+'.out'),run.stdout+run.stderr)
            msg=run.stderr.decode().splitlines()[-1]if run.stderr else 'accepted'
            print(i,name,run.returncode,msg,flush=True)
            table.append([i,name,run.returncode,msg,sha(target),sha(exe)])
    save(dest/'checks.csv','program mutation status outcome source executable',table,task)
    assert len(table)==9 and all(r[2]==2 for r in table)
if __name__=='__main__':
    task,label=sys.argv[1:];locations(task);controls(task,label)
