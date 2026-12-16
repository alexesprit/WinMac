"""Sensitivity to effective K at the recorded vector grid widths.

The archived parameters do not give the actual K histogram for this family.
Test whole hardware SIMD groups of quartets. The incoming DXIL can branch to
exit before its workgroup barriers on the short cases.
"""
from matrix_vector_guard import *
def short_plan(label):
    if label=='pilot':return [[h,k,32,0,1,7,0,0,1]for h in [0,2]for k in [128,32,224]]
    if label=='check':
        return [[h,k,n,0,m,128,flag,0,1]for h,n in [(0,32),(0,1936),(2,1952)]
                for k in (32,64,96,128,192,224) for m in (0,1,4,5,7,8,10)
                for flag in (0,1,2)]
    if label=='time':
        return [[int(q['i']),k,int(q['groups'])*16,0,0,39,0,len(guarded)*2,24 if int(q['groups'])<20 else 8]
                for q in rows(raw/'vector-profile.csv')if q['i']!='1' for k in [32,128,256]]
    raise ValueError(label)
def short(task,metal,tag,label,build=False):
    cases=short_plan(label)
    lib,_=version(task,metal,'26.2','matrix_vector_guard.metal',('matrix_vector_diag.metal','matrix_vector.metal'))
    assert all(k%32==n%16==s==0 for h,k,n,s,*_ in cases)
    result=run_fixtures(task,tag,cases,guarded,lib/'shader.metallib',build,'vectorStudy2',mirrored)
    if build:return
    checks,timing=result
    stats(task,tag,guarded,cases,checks)
if __name__=='__main__':
    task,metal,tag,label,*rest=sys.argv[1:];locations(task);short(task,metal,tag,label,bool(rest))
