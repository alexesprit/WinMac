"""Price the zero-sign repair on the later segment that activates it."""
from matrix_vector_signed import *
from matrix_vector_stress import stress_source
from types import FunctionType
def driver():
    base=mirrored()
    extra=stress_source()
    s=make_source()
    s=once(s,base.split('static void experiment(')[0],extra.split('static void experiment(')[0])
    s=once(s,'    seed=365+index;','    seed=365+index;testH=h;testN=n;testK=k;')
    return once(s,'count<89&&s==0','count<89&&s==1&&k==512')
def late(task,tag,mode,build=False):
    def later_plan(k,cohort,only):
        assert k==256 and mode in (0,18)
        return [[h,k+256,n,1,mode,slot,integer] for h,k,n,s,m,slot,integer in grid(256,cohort,only)]
    compare=FunctionType(schedule.__code__,dict(schedule.__globals__,grid=later_plan),argdefs=schedule.__defaults__)
    inc=('matrix_vector_guard.metal','matrix_vector_diag.metal','matrix_vector.metal')
    lib=version(task,'vsign1','26.2','matrix_vector_signed.metal',inc)[0]/'shader.metallib'
    keys=timed if not mode else [x for x in timed if x not in ('sgsafe','mpsafe')]
    result=compare(task,tag,256,0,0,-1,3,build,keys,'vectorSeq2',driver,lib)
    if build:return
    if mode==18:
        first=(data/tag/'actual.bin').read_bytes()[:35792*2]
        assert first==b'\x00\x80'*35792
if __name__=='__main__':
    task,tag,mode,*rest=sys.argv[1:];locations(task)
    late(task,tag,int(mode),bool(rest))
