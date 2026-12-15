"""The published selection and order of direct-backend replay experiments."""
from module_build import *
from shape_bench import diag,run as bench,inputs
from shape_check import audit
pilot='current tagged srctag srv srcsrv ssa ssaB ssaR ssaBR ssaC ssaBC ssaRC ssaBRC msl texture'
main='current tagged ssa srcsrv ssaBR ssaBRC msl texture'
numeric='layout-64-128-128 wide-64-520-128 wide-64-1536-128 layout-128-256-64 layout-8-32-8 wide-80-264-72'.split()
edges=['layout-edge-'+s for s in ['initial','multiply','add','random','zero']]
pr=root/'replay'
def long(label,first,other,edge=False):
    env=dict(os.environ,STUDY_DIRECT=str(root/'direct/artifacts/gemm.metallib'))
    with (pr/'raw'/(label+'.log')).open('x') as out:
        sp.run([sys.executable,pr/'artifacts/run_scoped.py',label,first,other,'16' if edge else '64',*(edges if edge else numeric)],
               env=env,stdout=out,stderr=sp.STDOUT,check=True)
def shapes(label,variants,which,**kw):
    bench(label,variants.split(),which,**kw)
    audit(label)
def run(cmd):
    if cmd=='pilot':shapes('ssaPilot',pilot,diag(),trials=7,modes=(0,1,5),split=True,chains=(1,3))
    elif cmd=='full':
        for label,rev in [('ssaFull',False),('ssaReverse',True)]:
            shapes(label,main,sorted(inputs(),reverse=rev),trials=7,split=True,reverse=rev)
    elif cmd=='long':
        long('ssaLong','shapes/h0-srcsrv','shapes/h0-ssaBR')
        long('ssaEdge','scope-off','shapes/h0-ssaBR',True)
    else:raise ValueError(cmd)
if __name__=='__main__':
    for cmd in sys.argv[1:]:run(cmd)
