"""Compare single-call MPP and SIMD-group alternatives using the archived vector fixture."""
from matrix_vectors import *
from matrix_vector_capture import plan
from matrix_vector_rdna import compare

ordinary=['current','fp16','mxwave','mxsource','sgone','mpone','sgfull','mpfull']
def variant_driver():
    return once(source(),'entry=@(names[v]);','entry=[NSString stringWithFormat:@"%s%d",names[v],h];')
def vector_plan(label,nv):
    if label=='pilot':return fixtures('pilot')
    if label=='sweep':return plan()
    if label=='edges':
        return [[h,256,n,0,m,31,flag,0,1]for h,n in [(0,1936),(1,1936),(2,1952)]
                for flag in [0,1]for m in [0,1,7,8,10,11]]
    if label=='timing':
        return [[int(q['i']),k,int(q['groups'])*16,0,0,39,0,nv*3,32 if int(q['groups'])<20 else 8]
                for q in rows(raw/'vector-profile.csv')for k in ([32,128,256]if q['i']=='1'else [256])]
    raise ValueError(label)

def stats(task,tag,keys,inputs,checks):
    # Independently compare the generated data with the finite model. The GPU
    # result is always preserved, even for deliberately non-equivalent versions.
    compare(task,'vsource1',tag)
    lines=[];out=data/tag;logs=raw/tag
    with (data/'vsource1'/(tag+'.bin')).open('rb')as src0,(out/'records.bin').open('rb')as f:
        for j,(h,k,n,s,m,slot,flag,trials,reps) in enumerate(inputs):
            arrays=[memoryview(f.read(n*2)).cast('H')for _ in range(3+len(keys))]
            predicted=arrays[0]
            if h==1 and m!=11:predicted=memoryview(src0.read(n*2)).cast('H')
            assert len(predicted)==n
            for i,key in enumerate(keys):
                actual=arrays[i+3];base=arrays[3]
                comp=sum(x!=y for x,y in zip(actual,predicted,strict=True)) if m!=11 else ''
                err=sum(x!=y for x,y in zip(actual,base,strict=True))
                assert err==checks[j*len(keys)+i][12]
                category={1:'integer',0:'fraction',10:'range',7:'tiny',8:'rounding',11:'nonfinite'}.get(m,'pulse')
                lines.append([j,h,k,n,s,m,flag,key,category,err,comp])
        assert not f.read(1)and not src0.read(1)
    save(logs/'fidelity.csv','case h k n segment mode uint path kind host source',lines,task)
    results=[]
    for h in range(3):
        for key in keys:
            sel=[r for r in lines if r[1]==h and r[7]==key and r[5]in (0,10)]
            if not sel:continue
            results.append([h,key,*[sum(row[c]for row in sel)for c in (3,9,10)]])
    save(logs/'fraction.csv','h path words host source',results,task)
    for q in results:print(*q)
def execute(task,metal,tag,label,build=False,keys=ordinary,inputs=None,sourcefile='matrix_vector.metal',includes=()):
    out,_=version(task,metal,'26.2',sourcefile,includes)
    if inputs is None:inputs=vector_plan(label,len(keys))
    for h,k,n,s,*_ in inputs:assert n%16==k%4==0 and s*256<k and (h==1 or k-s*256==256)
    result=run_fixtures(task,tag,inputs,keys,out/'shader.metallib',build,'vectorStudy1',variant_driver)
    if build:return
    checks,times=result
    stats(task,tag,keys,inputs,checks)
    return checks,times
if __name__=='__main__':
    task,metal,tag,label,*extra=sys.argv[1:];locations(task);execute(task,metal,tag,label,bool(extra))
