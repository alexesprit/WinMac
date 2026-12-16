"""Compare the complete recorded-order schedules against both CPU models."""
from matrix_inputs import *
from matrix_vector_rdna import executable
def model(task,tag,runs):
    executable('audit','vsource1')
    out=data/tag;log=raw/tag
    if task=='run':
        for x in (out,log):x.mkdir(exist_ok=True)
    stem=(data/'vsource1/wave.c').read_text().split('int main(')[0]
    f=out/'model.c';exe=out/'model'
    assign(task,f,stem+(src/'matrix_vector_model.inc').read_text())
    cmd=['xcrun','clang','-O3','-ffp-contract=off',str(f),'-o',str(exe)]
    if task=='run' and not exe.exists():sp.run(cmd,check=True)
    assign(task,log/'build.json',json.dumps(dict(cmd=cmd,program=sha(f),binary=sha(exe)),indent=2))
    output=[];avg=[]
    for name in runs:
        path=raw/name
        with tempfile.TemporaryDirectory(dir=out)as tmp:
            a=Path(tmp)/'host';b=Path(tmp)/'source'
            sp.run([exe,path/'plan.txt',a,b],check=True)
            for p in [a,b]:assign(task,out/(name+'-'+p.name+'.bin'),p.read_bytes())
            refs=[memoryview(x.read_bytes()).cast('H')for x in (a,b)]
        assert len(refs[0])==len(refs[1])==35792
        with (data/name/'actual.bin').open('rb')as fd:
            for r in rows(path/'summary.csv'):
                k=r['name']
                got=memoryview(fd.read(len(refs[0])*2)).cast('H')
                errs=[sum(x!=y for x,y in zip(got,w,strict=True))for w in refs]
                output.append([name,k,len(got),*errs,errs[int(k in ('mxsource','sgoriginal','mporiginal'))]])
                avg.append([name,k,r['us'],r['samples'],errs[0],errs[1]])
            assert not fd.read(1)
    save(log/'diff.csv','profile path n host tree intended',output,task)
    save(log/'schedule.csv','profile path us trials host tree',avg,task)
    print('words',sum(r[2]for r in output),'disagree',sum(r[-1]for r in output))
    for row in [r for r in output if r[-1]][:9]:print(*row)
if __name__=='__main__':
    task,tag,*rest=sys.argv[1:];locations(task)
    model(task,tag,rest or ['vsBatch32','vsBatch128','vsBatch256','vsBatchRev','vsBatchSync'])
